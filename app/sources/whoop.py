"""WHOOP plug-in: reads the official WHOOP API (v2) and maps it into the common day format.

A plug-in is any module in this folder with fetch(since) -> {"days": [...], "workouts": [...]}.
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta

from app import vault
from app.web import TLS, call

NAME = "WHOOP"
SETUP = "In your WHOOP developer app (developer.whoop.com) the Redirect URL must be exactly:"
BASE = "https://api.prod.whoop.com/developer"
AUTH_URL = "https://api.prod.whoop.com/oauth/oauth2/auth"
TOKEN_URL = "https://api.prod.whoop.com/oauth/oauth2/token"
SCOPES = "offline read:recovery read:cycles read:sleep read:workout read:body_measurement"
UA = {"User-Agent": "recovery-dashboard"}
HOUR = 3_600_000  # milliseconds


def token_request(fields):
    """Exchange a login code or a refresh token for tokens, and store the new refresh token."""
    fields = {**fields, "client_id": vault.get("whoop_client_id"), "client_secret": vault.get("whoop_client_secret")}
    tokens = call(TOKEN_URL, urllib.parse.urlencode(fields).encode())
    vault.put("whoop_refresh_token", tokens["refresh_token"])  # WHOOP replaces it on every use
    _access.update(token=tokens["access_token"], until=time.time() + tokens.get("expires_in", 3600) - 120)
    return tokens["access_token"]


_access = {"token": None, "until": 0}  # reused while the morning run keeps checking


def _token():
    if time.time() < _access["until"]:
        return _access["token"]
    refresh = vault.get("whoop_refresh_token")
    if not refresh:
        raise RuntimeError("WHOOP isn't connected yet - run 'Connect WHOOP' first.")
    return token_request({"grant_type": "refresh_token", "refresh_token": refresh, "scope": "offline"})


def _get(path, token, params=None):
    url = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={**UA, "Authorization": f"Bearer {token}"})
    while True:
        try:
            with urllib.request.urlopen(req, timeout=30, context=TLS) as r:
                return json.load(r)
        except urllib.error.HTTPError as err:
            if err.code != 429:
                raise
            time.sleep(int(err.headers.get("X-RateLimit-Reset") or 60))  # rate limited: wait it out


def _all(path, token, start):
    records, params = [], {"limit": 25, **({"start": start} if start else {})}
    while True:
        page = _get(path, token, params)
        records += page.get("records", [])
        if not page.get("next_token"):
            return records
        params["nextToken"] = page["next_token"]


def _local(stamp, offset):
    """WHOOP times are UTC plus a separate offset like '-05:00'; return the local time."""
    try:
        shift = datetime.strptime(offset or "Z", "%z").utcoffset()  # reads +08:00, +0800 and Z
    except ValueError:
        shift = timedelta(0)  # shortcut: an unreadable offset is treated as UTC, so that day may be off by one
    return datetime.fromisoformat(stamp) + shift


def fetch(since):
    token = _token()
    # First run (since is None) pulls everything; later runs re-pull the last two days for late updates.
    start = f"{date.fromisoformat(since) - timedelta(days=2)}T00:00:00Z" if since else None

    days, day_of_cycle = {}, {}
    for c in _all("/v2/cycle", token, start):
        # shortcut: a WHOOP cycle starts at bedtime, so start + 12 h falls on the day it covers.
        # Wrong for night-shift sleepers; upgrade by keying days on the sleep's end time.
        day = (_local(c["start"], c["timezone_offset"]) + timedelta(hours=12)).date().isoformat()
        day_of_cycle[c["id"]] = day
        days[day] = {"date": day, "strain": (c.get("score") or {}).get("strain")}

    sleeps = {s["id"]: s for s in _all("/v2/activity/sleep", token, start)}
    for r in _all("/v2/recovery", token, start):
        day = days.get(day_of_cycle.get(r["cycle_id"]))
        if not day or r.get("score_state") != "SCORED":
            continue
        s = r["score"]
        day.update(recovery=s.get("recovery_score"), hrv=s.get("hrv_rmssd_milli"), rhr=s.get("resting_heart_rate"))
        sleep = (sleeps.get(r["sleep_id"]) or {}).get("score")
        if sleep:
            st, need = sleep["stage_summary"], sleep.get("sleep_needed") or {}
            day.update(
                resp=sleep.get("respiratory_rate"),
                sleep_h=(st["total_in_bed_time_milli"] - st["total_awake_time_milli"]) / HOUR,
                deep_h=st["total_slow_wave_sleep_time_milli"] / HOUR,
                rem_h=st["total_rem_sleep_time_milli"] / HOUR,
                need_h=sum(v for v in need.values() if v) / HOUR or None,
            )

    workouts = []
    for w in _all("/v2/activity/workout", token, start):
        if not w.get("end"):  # still being recorded
            continue
        begin, end = datetime.fromisoformat(w["start"]), datetime.fromisoformat(w["end"])
        workouts.append({
            "id": str(w["id"]),
            "date": _local(w["start"], w["timezone_offset"]).date().isoformat(),
            "sport": w.get("sport_name"),
            "strain": (w.get("score") or {}).get("strain"),
            "minutes": (end - begin).total_seconds() / 60,
        })

    # WHOOP only has the weight typed into your profile, so it is recorded against today.
    weight = _get("/v2/user/measurement/body", token).get("weight_kilogram")
    today = date.today().isoformat()
    days.setdefault(today, {"date": today})["weight"] = weight
    return {"days": list(days.values()), "workouts": workouts}
