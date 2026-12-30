"""Fitbit and Pixel Watch plug-in: reads the Google Health API (v4) and maps it into the common day format.

Google switched the old Fitbit Web API off on 2 November 2026; this is its replacement. It needs a personal
Google account (not a work or school one) with your Fitbit data already moved to it.

What Fitbit doesn't have: a recovery score through the API, so the app works one out from HRV and resting
heart rate; a sleep need, so your own usual sleep is used; and strain, so Active Zone Minutes stand in for it.
"""
import time
import urllib.parse
from datetime import date, datetime, timedelta

from app import vault
from app.web import call

NAME = "Fitbit"
SETUP = ("In Google Cloud, create an OAuth client of type 'Desktop app' with the Google Health API enabled\n"
         "(the README has the steps). This app then signs you in through this address on your own computer:")
LOAD = "Active zone minutes"  # what fills the 'strain' slot for this device
BASE = "https://health.googleapis.com/v4/users/me/dataTypes/"
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
SCOPES = " ".join("https://www.googleapis.com/auth/googlehealth." + s for s in (
    "health_metrics_and_measurements.readonly", "sleep.readonly", "activity_and_fitness.readonly"))
AUTH_EXTRA = {"access_type": "offline", "prompt": "consent"}  # without these Google gives no lasting login
PKCE = True  # Google asks desktop apps to prove the login and the token request come from the same place

_access = {"token": None, "until": 0}  # reused while the morning run keeps checking


def token_request(fields):
    """Exchange a login code or a refresh token for tokens. Google keeps the same refresh token between uses."""
    fields = {**fields, "client_id": vault.get("fitbit_client_id"), "client_secret": vault.get("fitbit_client_secret")}
    tokens = call(TOKEN_URL, urllib.parse.urlencode(fields).encode())
    if tokens.get("refresh_token"):
        vault.put("fitbit_refresh_token", tokens["refresh_token"])
    _access.update(token=tokens["access_token"], until=time.time() + tokens.get("expires_in", 3600) - 120)
    return tokens["access_token"]


def _token():
    if time.time() < _access["until"]:
        return _access["token"]
    refresh = vault.get("fitbit_refresh_token")
    if not refresh:
        raise RuntimeError("Fitbit isn't connected yet - run 'Connect Device' first.")
    try:
        return token_request({"grant_type": "refresh_token", "refresh_token": refresh})
    except RuntimeError as err:
        if "invalid_grant" not in str(err):
            raise
        raise RuntimeError("your Fitbit login has run out (Google ends a login after 7 days while your Google Cloud "
                           "app is in 'Testing'; see the README). Run 'Connect Device' again.") from err


def _points(kind, token, since, field, method="", size=10000):
    """Every data point of one type from a date on, following the pages to the end."""
    params, out = {"pageSize": size, "filter": f'{kind.replace("-", "_")}.{field} >= "{since}"'}, []
    while True:
        url = f"{BASE}{kind}/dataPoints{method}?{urllib.parse.urlencode(params)}"
        for wait in (5, 30, 60, None):
            try:
                page = call(url, headers={"Authorization": f"Bearer {token}"})
                break
            except RuntimeError as err:  # asked too fast, or Google was busy: wait and try again
                if wait is None or getattr(err.__cause__, "code", 0) not in (429, 504):
                    raise
                time.sleep(wait)
        out += page.get("dataPoints", [])
        if not page.get("nextPageToken"):
            return out
        params["pageToken"] = page["nextPageToken"]


def _iso(d):
    return f"{d['year']:04}-{d['month']:02}-{d['day']:02}"


def _when(civil, stamp, offset):
    """The local calendar day of a reading: Google's own local date when it gives one, else worked out
    from the UTC time and the offset (a text like '-14400s')."""
    if civil and civil.get("date"):
        return _iso(civil["date"])
    shift = timedelta(seconds=float(str(offset or "0s").rstrip("s") or 0))
    return (datetime.fromisoformat(stamp.replace("Z", "+00:00")) + shift).date().isoformat()


def _num(v):
    return None if v is None else float(v)  # Google sends whole numbers as text


def fetch(since):
    token = _token()
    # First run (since is None) pulls everything; later runs re-pull the last two days for late updates.
    start = str(date.fromisoformat(since) - timedelta(days=2)) if since else "2009-01-01"
    days, workouts, warnings = {}, [], []
    day = lambda d: days.setdefault(d, {"date": d})

    def each(what, kind, field, method="", size=10000):
        """One kind of data. If Google refuses it, say so on the dashboard and carry on with the rest."""
        first, *rest = kind.split("-")
        key = first + "".join(w.capitalize() for w in rest)  # "daily-resting-heart-rate" arrives as "dailyRestingHeartRate"
        try:
            return [p.get(key) or {} for p in _points(kind, token, start, field, method, size)]
        except Exception as err:
            warnings.append(f"Fitbit: couldn't read your {what} ({err}).")
            return []

    for p in each("HRV", "daily-heart-rate-variability", "date"):
        day(_iso(p["date"]))["hrv"] = _num(p.get("averageHeartRateVariabilityMilliseconds"))
    for p in each("resting heart rate", "daily-resting-heart-rate", "date"):
        day(_iso(p["date"]))["rhr"] = _num(p.get("beatsPerMinute"))
    for p in each("breathing rate", "daily-respiratory-rate", "date"):
        day(_iso(p["date"]))["resp"] = _num(p.get("breathsPerMinute"))

    # Sleep: the night belongs to the day you woke up. Naps are left out; of several sleeps the longest counts.
    for p in each("sleep", "sleep", "interval.civil_end_time", ":reconcile", 25):
        io, summary = p.get("interval") or {}, p.get("summary") or {}
        asleep = _num(summary.get("minutesAsleep"))
        if (p.get("metadata") or {}).get("nap") or not asleep or not io.get("endTime"):
            continue
        d = day(_when(io.get("civilEndTime"), io["endTime"], io.get("endUtcOffset")))
        if asleep / 60 > (d.get("sleep_h") or 0):
            stages = {s.get("type"): _num(s.get("minutes")) for s in summary.get("stagesSummary") or []}
            d.update(sleep_h=asleep / 60,  # an older tracker without sleep stages leaves deep and REM empty
                     deep_h=stages["DEEP"] / 60 if stages.get("DEEP") is not None else None,
                     rem_h=stages["REM"] / 60 if stages.get("REM") is not None else None)

    weights = each("weight", "weight", "sample_time.civil_time")
    for p in sorted(weights, key=lambda p: (p.get("sampleTime") or {}).get("physicalTime") or ""):  # the day's last wins
        t = p.get("sampleTime") or {}
        if p.get("weightGrams") is not None and t.get("physicalTime"):
            day(_when(t.get("civilTime"), t["physicalTime"], t.get("utcOffset")))["weight"] = p["weightGrams"] / 1000

    zone = {}
    for p in each("active zone minutes", "active-zone-minutes", "interval.civil_start_time"):
        io = p.get("interval") or {}
        if io.get("startTime"):
            d = _when(io.get("civilStartTime"), io["startTime"], io.get("startUtcOffset"))
            zone[d] = zone.get(d, 0) + (_num(p.get("activeZoneMinutes")) or 0)
    for d, row in days.items():
        row["strain"] = zone.get(d, 0.0)  # a day with readings but no zone minutes was simply an easy day

    for p in each("workouts", "exercise", "interval.civil_start_time", size=25):
        io = p.get("interval") or {}
        if not io.get("startTime") or not io.get("endTime"):  # still being recorded
            continue
        begin, end = (datetime.fromisoformat(io[k].replace("Z", "+00:00")) for k in ("startTime", "endTime"))
        active = _num(str(p.get("activeDuration") or "").rstrip("s") or None)
        workouts.append({
            "id": f"fitbit-{io['startTime']}",
            "date": _when(io.get("civilStartTime"), io["startTime"], io.get("startUtcOffset")),
            "sport": (p.get("displayName") or p.get("exerciseType") or "activity").lower(),
            "strain": _num((p.get("metricsSummary") or {}).get("activeZoneMinutes")),
            "minutes": (active if active else (end - begin).total_seconds()) / 60,
        })
    return {"days": list(days.values()), "workouts": workouts, "warnings": warnings}
