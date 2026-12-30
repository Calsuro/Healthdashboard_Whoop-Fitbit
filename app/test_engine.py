"""Self-check for the rules. Run:  python -m app.test_engine"""
from datetime import date, timedelta

from pathlib import Path

from app import coach, engine, goals, plan

R = {"full": 67, "reduced": 50, "light": 34, "sleep_ratio": 0.75, "stage_ratio": 0.75, "load_ratio": 1.3, "resp_rise": 1.0}
TIERS = {"full": {"volume": 1, "intensity": 1, "swap": False},
         "reduced": {"volume": 0.8, "intensity": 0.95, "swap": False},
         "light": {"volume": 0.6, "intensity": 0.85, "swap": True}}
PAST = [{"date": f"d{i}", "recovery": 60, "hrv": 60 + i % 3, "rhr": 52, "resp": 15.0, "sleep_h": 7.5,
         "need_h": 8, "deep_h": 1.5, "rem_h": 1.7, "strain": 10 + i % 2} for i in range(30)]
GOOD = {"recovery": 80, "hrv": 62, "rhr": 52, "resp": 15.0, "sleep_h": 7.6, "need_h": 8, "deep_h": 1.5, "rem_h": 1.7}


def tier(**over):
    return engine.readiness({**GOOD, **over}, PAST, R)[1]


# Recovery score sets the tier.
assert [tier(recovery=x) for x in (80, 60, 40, 20)] == ["full", "reduced", "light", "rehab"]
# Warning signs drop one tier, once, however many fire; respiratory rate drops one more.
assert tier(sleep_h=5) == "reduced"
assert tier(sleep_h=5, deep_h=0.5, rem_h=0.5) == "reduced"
assert tier(sleep_h=5, resp=16.5) == "light"
assert tier(recovery=20, sleep_h=5, resp=16.5) == "rehab"  # never past the floor
# No recovery score: one is built from HRV and resting HR; no data at all leaves the plan alone.
assert engine.readiness({"hrv": 40, "rhr": 60}, PAST, R)[1] == "rehab"
assert engine.readiness({}, PAST, R)[:2] == (None, "full")

# Our own score: 58 is a day exactly at your usual; HRV above usual lifts it, a raised heart rate lowers it.
flat = [{"hrv": 60 + i % 2 * 4, "rhr": 50 + i % 2 * 2} for i in range(30)]  # usual HRV 62 (SD 2), heart rate 51 (SD 1)
assert engine.own_score({"hrv": 62, "rhr": 51}, flat) == 58 and engine.own_score({"hrv": 64, "rhr": 52}, flat) == 63
assert engine.own_score({"hrv": 62}, flat) == 58 and engine.own_score({}, flat) is None and engine.own_score({"hrv": 0, "rhr": 99}, flat) == 1

# Personal tuning (all off by default). Sleep judged in hours instead of against sleep need:
# under the floor drops a tier; between floor and trim line only shaves sets off a full day; above it, nothing.
MINE = {**R, "sleep_ratio": 0, "stage_ratio": 0, "sleep_floor_hours": 5.5, "sleep_trim_hours": 7.0, "sleep_trim_sets": 2,
        "hrv_drop_sd": 1.0, "rhr_rise_sd": 1.0, "resp_rise": 0.8}
mine = lambda **over: engine.readiness({**GOOD, **over}, PAST, MINE)[1]
assert mine(sleep_h=6.0, deep_h=0.5, rem_h=0.5) == "full" and tier(sleep_h=5.9) == "reduced"  # 6 h is fine for me, not by default
assert mine(sleep_h=5.4) == "reduced" and mine(sleep_h=5.4, hrv=40) == "reduced"            # signs still count once
assert mine(hrv=58) == "reduced" and mine(rhr=53) == "reduced" and tier(hrv=58, rhr=53) == "full"  # HRV / RHR now count
assert mine(resp=15.9) == "reduced" and tier(resp=15.9) == "full"                           # 0.9 over: my line is 0.8
trim = lambda s, t="full": engine.sleep_trim({"sleep_h": s}, t, MINE)
assert [trim(5.4), trim(5.5), trim(6.9), trim(7.0), trim(6.0, "reduced")] == [0, 2, 2, 0, 0] and engine.sleep_trim({"sleep_h": 6}, "full", R) == 0
# Baselines can leave out an unusual stretch, and hold on what came before it until a set date.
DAYS = [{"date": d} for d in ("2026-11-29", "2026-11-30", "2026-12-01", "2026-12-25", "2027-01-03", "2027-01-04", "2027-01-17")]
B = {"skip_from": "2026-12-01", "skip_to": "2027-01-03", "hold_until": "2027-01-18"}
dates = lambda today: [d["date"] for d in engine.usual_days(DAYS, today, B)]
assert dates("2027-01-10") == ["2026-11-29", "2026-11-30"]                                   # November only
assert dates("2027-01-18") == ["2026-11-29", "2026-11-30", "2027-01-04", "2027-01-17"]       # January joins, December never
assert engine.usual_days(DAYS, "2027-01-10", {}) == DAYS

# Loads and sets scale; odd text is left alone.
assert engine.scale_load("100 kg", 0.95, 2.5) == "95 kg"
assert engine.scale_load("RPE 8", 0.85, 2.5) == "RPE 6.5"
assert engine.scale_load("bodyweight", 0.85, 2.5) == "bodyweight"
session = {"name": "Lower", "priority": 1, "exercises": [
    {"exercise": "Back squat", "sets": 5, "reps": "5", "load": "100 kg", "swap": "Goblet squat"},
    {"exercise": "Plank", "sets": 3, "reps": "45 s", "load": None, "swap": None}]}
light = engine.adjust(session, "light", TIERS, [])["exercises"]
assert (light[0]["exercise"], light[0]["sets"], light[0]["changed"]["exercise"]) == ("Goblet squat", 3, "Back squat")
assert light[1]["exercise"] == "Plank" and light[1]["sets"] == 2
assert engine.adjust(session, "full", TIERS, [])["exercises"][0]["changed"] == {}
# A mild trim takes one set off each of the last exercises and leaves the rest of the session alone.
trimmed = engine.adjust(session, "full", TIERS, [], trim=2)["exercises"]
assert [(x["sets"], x["changed"]) for x in trimmed] == [(4, {"sets": 5}), (2, {"sets": 3})] and trimmed[0]["load"] == "100 kg"
one_set = {"name": "Run", "exercises": [{"exercise": "Squat", "sets": 3}, {"exercise": "Cool-down", "sets": 1}]}
assert [x["sets"] for x in engine.adjust(one_set, "full", TIERS, [], trim=2)["exercises"]] == [2, 1]  # never an only set
# The floor of the rules is a rehab session with something in it.
rehab = engine.adjust(session, "rehab", TIERS, [])
assert rehab["replaces"] == "Lower" and rehab["exercises"]

# Reshuffle: a missed session slides forward; overflow drops the lowest priority; week stays intact.
A, B, C = ({"name": n, "priority": p} for n, p in (("A", 1), ("B", 3), ("C", 2)))
planned = {"2026-01-05": A, "2026-01-07": B, "2026-01-09": C}
out, dropped = engine.week_plan(planned, done=set(), rehab_days=set(), today="2026-01-07")
assert out["2026-01-05"] == (A, "missed") and out["2026-01-07"] == (A, "moved") and out["2026-01-09"] == (C, "planned")
assert dropped == [B] and set(out) == set(planned)
out, dropped = engine.week_plan(planned, done={"2026-01-05"}, rehab_days=set(), today="2026-01-07")
assert out["2026-01-07"] == (B, "planned") and not dropped
out, _ = engine.week_plan(planned, done={"2026-01-05"}, rehab_days={"2026-01-05"}, today="2026-01-07")
assert out["2026-01-07"][0] is A  # a rehab day doesn't count as doing the session

# Excel block: week numbering, day mapping, repeat past the end.
block = {"start": date(2026, 1, 5), "weeks": 2, "rows": [
    {"week": None, "day": "Mon", "session": "A", "priority": 1, "exercise": "Squat"},
    {"week": 2, "day": "Thursday", "session": "B", "priority": 2, "exercise": "Row"}]}
assert plan.week_sessions(block, date(2026, 1, 6)) == (1, {"2026-01-05": {"name": "A", "priority": 1, "exercises": [
    {"exercise": "Squat", "sets": None, "reps": None, "load": None, "swap": None, "notes": None}]}})
week, sessions = plan.week_sessions(block, date(2026, 1, 5) + timedelta(weeks=3))
assert week == 2 and list(sessions) == ["2026-01-26", "2026-01-29"]

# A session prescribed on a day off (Tue) counts when it is done; today's pick moves the rest along.
out, dropped = engine.week_plan(planned, done={"2026-01-06"}, rehab_days=set(), today="2026-01-07", picks={"2026-01-06": "C"})
assert out["2026-01-06"] == (C, "done") and out["2026-01-05"] == (A, "missed") and out["2026-01-07"][0] is A and dropped == []
out, dropped = engine.week_plan(planned, {"2026-01-05"}, set(), "2026-01-06", picks={"2026-01-06": "C"})
assert out["2026-01-06"] == (C, "moved") and out["2026-01-07"] == (B, "planned") and "2026-01-09" not in out
out, dropped = engine.week_plan(planned, {"2026-01-05"}, set(), "2026-01-07", skip_today=True)  # rest or rehab today
assert "2026-01-07" not in out and out["2026-01-09"] == (C, "planned") and dropped == [B]

# Markdown block: same tables as Excel, numbers read as numbers, a week-only row picked per week.
md = plan.read_block(Path(__file__).parent.parent / "templates" / "workout-template.md")
assert md["start"] == date(2027, 1, 4) and md["weeks"] == 4 and len(md["rehab"]) == 6
_, wk3 = plan.week_sessions(md, date(2027, 1, 20))
squat = next(x for x in wk3["2027-01-18"]["exercises"] if x["exercise"] == "Back squat")
assert (squat["sets"], squat["load"]) == (5, "100 kg") and len(wk3) == 5

# Goals: event / personal and current / long-term are read; old files without those columns still work.
g = goals.load(Path(__file__).parent.parent / "templates", [{"weight": 79.0}], 3)
hyrox = next(x for x in g if "Hyrox" in x.get("goal", ""))
assert (hyrox["type"], hyrox["horizon"], hyrox["by"], hyrox["pct"]) == ("event", "current", "2027-04-18", 0.0)
assert next(x for x in g if x.get("metric") == "weight")["pct"] == 0.5

# Weekly pattern from the profile, and what it allows today.
pat = coach.pattern("- Rest days per week: 1\n- Max training days in a row: 2\n- Never train on: Sun, wednesday\n")
assert pat == {"rest": 1, "row": 2, "never": {2, 6}} and coach.pattern("no rules here") == {}
WEEK = [f"2026-01-{d:02}" for d in range(5, 12)]  # Mon 5 .. Sun 11
allow = lambda pat, done, today, rehab=(): coach.allowed(pat, WEEK, set(done), set(rehab), today)[0]
assert allow({}, [], "2026-01-07") == {"train", "rehab", "rest"}
assert allow({"rest": 1}, ["2026-01-05"], "2026-01-06") == {"train", "rehab", "rest"}       # rest day still to come
assert allow({"rest": 1}, ["2026-01-05"], "2026-01-07") == {"train", "rehab"}               # Tue was the rest day
assert allow({"rest": 1}, WEEK[:6], "2026-01-11") == {"rest"}                               # last day, rest still owed
assert allow({"rest": 1}, WEEK[:6], "2026-01-11", rehab=["2026-01-07"]) == {"rest"}         # a rehab day isn't a rest day
assert allow({"row": 2}, ["2026-01-05", "2026-01-06"], "2026-01-07") == {"rehab", "rest"}   # two in a row is the limit
assert allow({"never": {2}}, [], "2026-01-07") == {"rehab", "rest"}

# The coach's reply is held to the plan: anything above it is pulled back, anything outside it is refused.
MENU = [session]
kind, got = coach.check({"action": "train", "session": "lower", "exercises": [
    {"exercise": "Back squat", "sets": 6, "reps": "5", "load": "110 kg"},
    {"exercise": "Side plank", "sets": 2, "reps": "30 s", "replaces": "Plank"}]}, {"train", "rehab"}, MENU, [])
assert kind == "train" and got["name"] == "Lower"
assert (got["exercises"][0]["sets"], got["exercises"][0]["load"], got["exercises"][0]["changed"]) == (5, "100 kg", {})
assert got["exercises"][1]["changed"] == {"exercise": "Plank", "sets": 3}
lighter = coach.check({"action": "train", "session": "Lower", "exercises": [
    {"exercise": "Back squat", "sets": 3, "reps": "5", "load": "90 kg"}]}, {"train"}, MENU, [])[1]["exercises"][0]
assert lighter["changed"] == {"sets": 5, "load": "100 kg"}


def refused(reply, ok=("train", "rehab", "rest")):
    try:
        coach.check(reply, set(ok), MENU, [])
    except ValueError:
        return True


assert refused({"action": "train", "session": "Lower", "exercises": [{"exercise": "Back squat", "sets": 3}]}, ok=["rehab"])
assert refused({"action": "train", "session": "Upper", "exercises": [{"exercise": "Bench", "sets": 3}]})
assert refused({"action": "train", "session": "Lower", "exercises": []})
assert refused({"action": "train", "session": "Lower", "exercises": [{"exercise": "New move", "sets": 9}]})  # more total sets
assert refused({"action": "party"})
assert coach.check({"action": "rest"}, {"rest"}, MENU, []) == ("rest", None)
assert coach.check({"action": "rehab"}, {"rehab"}, MENU, [])[1]["exercises"]  # empty list -> the default rehab session
assert coach.parse('Here you go:\n```json\n{"action": "rest"}\n```') == {"action": "rest"}
try:
    coach.parse("no reply here")
    raise AssertionError("should have refused")
except ValueError:
    pass

# Fully automatic mode: ChatGPT, Gemini and any look-alike get the same chat request, each at its own address.
import os

from app import vault, web

sent, answer = [], {"choices": [{"message": {"content": '```json\n{"action": "rest"}\n```'}}]}
vault.get = lambda name: "made-up-key"
web.call = lambda url, body=None, headers=None, timeout=60: sent.append((url, body, headers)) or answer
for name in ("OPENAI_API_KEY", "GEMINI_API_KEY", "LOCAL_API_KEY"):
    os.environ.pop(name, None)
assert coach.ask({"provider": "gemini", "model": ""}, "hi") == {"action": "rest"}
assert "generativelanguage.googleapis.com" in sent[0][0] and sent[0][1]["model"] == coach.PROVIDERS["gemini"][0]
assert sent[0][2] == {"Authorization": "Bearer made-up-key"} and sent[0][1]["messages"][0]["content"] == "hi"
coach.ask({"provider": "openai", "model": "some-model"}, "hi")
assert sent[1][0].startswith("https://api.openai.com/") and sent[1][1]["model"] == "some-model"
coach.ask({"provider": "local", "model": "m", "base_url": "http://localhost:11434/v1/chat/completions"}, "hi")
assert sent[2][0].startswith("http://localhost:11434/")
try:
    coach.ask({"provider": "nobody"}, "hi")
    raise AssertionError("should have refused")
except ValueError:
    pass

# Fitbit plug-in: Google's replies (shapes as in the Google Health API reference) become the common day format.
import urllib.parse

from app.sources import fitbit

on = lambda day: {"year": 2026, "month": 11, "day": day}
GOOGLE = {
    "daily-heart-rate-variability": [{"dailyHeartRateVariability": {"date": on(24), "averageHeartRateVariabilityMilliseconds": 44.2}}],
    "daily-resting-heart-rate": [{"dailyRestingHeartRate": {"date": on(24), "beatsPerMinute": "58"}}],
    "daily-respiratory-rate": [{"dailyRespiratoryRate": {"date": on(24), "breathsPerMinute": 14.5}}],
    "sleep": [
        {"dataPointName": "x", "sleep": {"interval": {"endTime": "2026-11-24T11:00:00Z", "civilEndTime": {"date": on(24)}},
                                         "metadata": {"mainSleep": True}, "summary": {"minutesAsleep": "420", "stagesSummary": [
                                             {"type": "DEEP", "minutes": "80"}, {"type": "REM", "minutes": "95"}]}}},
        {"sleep": {"interval": {"endTime": "2026-11-24T19:00:00Z", "civilEndTime": {"date": on(24)}},
                   "metadata": {"nap": True}, "summary": {"minutesAsleep": "500"}}}],
    # no local date given: 02:30 UTC with a -4 h offset is still the evening of the 23rd
    "weight": [{"weight": {"sampleTime": {"physicalTime": "2026-11-24T02:30:00Z", "utcOffset": "-14400s"}, "weightGrams": 81500}}],
    "active-zone-minutes": [{"activeZoneMinutes": {"interval": {"startTime": "2026-11-24T10:05:00Z", "civilStartTime": {"date": on(24)}},
                                                   "activeZoneMinutes": n}} for n in ("1", "2")],
    "exercise": [{"exercise": {"interval": {"startTime": "2026-11-24T10:00:00Z", "endTime": "2026-11-24T11:00:00Z",
                                            "civilStartTime": {"date": on(24)}}, "displayName": "Run", "activeDuration": "3000s",
                               "metricsSummary": {"activeZoneMinutes": "40"}}}],
}
asked = []


def google(url, body=None, headers=None, timeout=60):
    asked.append(urllib.parse.unquote_plus(url))
    kind = url.split("/dataTypes/")[1].split("/")[0]
    if kind == "exercise" and len(asked) > 7:  # second pass: Google refuses one kind of data
        raise RuntimeError("health.googleapis.com answered 403: no permission")
    return {"dataPoints": GOOGLE[kind]}


fitbit.call, fitbit._token = google, lambda: "made-up-token"
got = fitbit.fetch("2026-11-22")
by_day = {d["date"]: d for d in got["days"]}
assert by_day["2026-11-24"] == {"date": "2026-11-24", "hrv": 44.2, "rhr": 58.0, "resp": 14.5, "sleep_h": 7.0,
                                "deep_h": 80 / 60, "rem_h": 95 / 60, "strain": 3.0}  # the nap is left out
assert by_day["2026-11-23"] == {"date": "2026-11-23", "weight": 81.5, "strain": 0.0}
assert got["workouts"] == [{"id": "fitbit-2026-11-24T10:00:00Z", "date": "2026-11-24", "sport": "run", "strain": 40.0, "minutes": 50.0}]
assert any('sleep/dataPoints:reconcile' in u and 'sleep.interval.civil_end_time >= "2026-11-20"' in u for u in asked)
assert any('daily_resting_heart_rate.date >= "2026-11-20"' in u for u in asked) and not got["warnings"]
again = fitbit.fetch(None)  # one refused kind is reported, and everything else still arrives
assert len(again["warnings"]) == 1 and "workouts" in again["warnings"][0] and len(again["days"]) == 2 and not again["workouts"]
assert 'date >= "2009-01-01"' in asked[7]

# Connect Device: an empty Client ID stops before anything is stored, so it can't replace a login that works.
import builtins, contextlib, io
from app import connect
stored, builtins_input = [], builtins.input
connect.vault.put, builtins.input = (lambda name, value: stored.append(name)), (lambda prompt="": "  ")
try:
    with contextlib.redirect_stdout(io.StringIO()):  # the setup instructions it prints are not part of this check
        connect.device("whoop")
    raise AssertionError("an empty Client ID was accepted")
except SystemExit:
    assert not stored
finally:
    builtins.input = builtins_input

# The dashboard page gets its data, and no text in the data (a warning, a coach note) can end the script block early.
import json, re, tempfile, tomllib
from app import dashboard, run, store
from app.sources import sample
with tempfile.TemporaryDirectory() as tmp:
    db = store.connect(Path(tmp) / "check.db")
    store.save(db, sample.fetch(None))
    cfg = tomllib.loads((run.ROOT / "config.toml").read_text(encoding="utf-8"))
    cfg["ai"]["mode"] = "off"
    page = dashboard.render(run.build(db, cfg, date.today().isoformat(), "waiting", ["</script><b>"]))
    db.close()
assert page.count("</script>") == 2 and "/*DATA*/null" not in page
shown = json.loads(re.search(r"const DATA = (.*?);</script>", page, re.S).group(1))
assert "</script><b>" in shown["warnings"] and shown["status"] == "adjusted" and len(shown["days"]) > 30

# Readiness priorities: answers reach the settings without disturbing other lines, and the coach's note matches them.
from app import engine, priorities
mine = '# my notes\n[ai]\nmode = "manual"  # keep\n\n[readiness]\nsleep_ratio = 0.75  # old\nfull = 70\n'
out = priorities.upsert(priorities.upsert(mine, "readiness", {"sleep_ratio": 0, "sleep_floor_hours": 5.5}), "baseline", {"skip_from": "2026-12-01"})
assert tomllib.loads(out) == {"ai": {"mode": "manual"}, "readiness": {"sleep_ratio": 0, "full": 70, "sleep_floor_hours": 5.5},
                              "baseline": {"skip_from": "2026-12-01"}}
assert "# my notes" in out and 'mode = "manual"  # keep' in out and priorities.upsert(out, "readiness", {"full": 70}) == out
with tempfile.TemporaryDirectory() as tmp:
    priorities.NOTE, priorities.LOCAL = Path(tmp) / "note.md", Path(tmp) / "local.toml"
    # yes to the offer, yes, 4.5 h floor, 6 h fine, own score decides, Enter (= yes), yes, then a bad date and a last day before the first
    answers = iter(["y", "y", "4,5", "6", "y", "", "y", "2026-13-01", "2026-12-20", "2026-12-01", "2026-12-27"])
    builtins.input = lambda prompt="": next(answers)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            priorities.main(offer=True)
            priorities.main(offer=True)  # Setup run again: the file exists, so no question is asked and nothing is replaced
    finally:
        builtins.input = builtins_input
    saved, said = tomllib.loads(priorities.LOCAL.read_text(encoding="utf-8")), priorities.NOTE.read_text(encoding="utf-8")
assert saved["baseline"] == {"skip_from": "2026-12-20", "skip_to": "2026-12-27", "hold_until": "2027-01-11"}
assert saved["readiness"] == {"sleep_ratio": 0, "stage_ratio": 0, "sleep_floor_hours": 4.5, "sleep_trim_hours": 6.0,
                              "sleep_trim_sets": 2, "hrv_drop_sd": 1.0, "rhr_rise_sd": 1.0, "resp_rise": 0.8, "own_score_decides": True}
assert engine.sleep_trim({"sleep_h": 5.0}, "full", saved["readiness"]) == 2 and engine.sleep_trim({"sleep_h": 4.0}, "full", saved["readiness"]) == 0
assert all(words in said for words in ("Under 4 h 30", "6 hours or more", "2026-12-20 to 2026-12-27", "until 2027-01-11", "own score set the day"))

# Own score decides: on a device with its own recovery score, the sleep-free score can set the day instead, and the
# HRV and resting-heart-rate warning signs then stay quiet, because they are what that score is made of.
steady = [{"date": f"2026-11-{d:02d}", "hrv": 50 + d % 3, "rhr": 55 + d % 2} for d in range(1, 21)]
chosen = {**cfg["readiness"], "own_score_decides": True, "hrv_drop_sd": 1.0, "rhr_rise_sd": 1.0}
strong, weak = {"recovery": 30, "hrv": 70, "rhr": 50}, {"recovery": 90, "hrv": 45, "rhr": 55}
assert engine.readiness(strong, steady, cfg["readiness"])[1] == "rehab" and engine.readiness(strong, steady, chosen)[1] == "full"
score, tier, why = engine.readiness(weak, steady, chosen)
assert score < 34 and tier == "rehab" and not any("well below" in w for w in why) and "no sleep in it" in why[0]
assert engine.readiness(weak, steady, {**chosen, "own_score_decides": False})[1] == "reduced"  # device score, plus the HRV sign

# Dashboard look: bad settings fall back with a note each, a picture is packed into the page, and the step saves the choices.
from app import look
notes = []
assert dashboard.look({"theme": "neon", "accent": "red", "picture": "nope.jpg"}, notes) == {"theme": "night", "accent": "", "image": None}
assert len(notes) == 3 and shown["look"] == {"theme": "night", "accent": "", "image": None}
with tempfile.TemporaryDirectory() as tmp:
    photo = Path(tmp) / "My Photo.PNG"
    photo.write_bytes(b"\x89PNG stand-in for a picture")
    look.ROOT, look.LOCAL = Path(tmp), Path(tmp) / "local.toml"
    # yes to the offer, look 3 (day), the picture dragged in (Windows adds the quotes), a colour code, no preview
    answers = iter(["y", "3", f'"{photo}"', "ff8a4c", "n"])
    builtins.input = lambda prompt="": next(answers)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            look.main(offer=True)
            look.main(offer=True)  # Setup run again: a look is already chosen, so nothing is asked
    finally:
        builtins.input = builtins_input
    chosen = tomllib.loads(look.LOCAL.read_text(encoding="utf-8"))["look"]
    packed = dashboard.look(chosen, notes, Path(tmp))
assert chosen == {"theme": "day", "picture": "profile/dashboard-background.png", "accent": "#FF8A4C"}
assert packed["image"].startswith("data:image/png;base64,") and packed["accent"] == "#FF8A4C" and len(notes) == 3

print("All checks passed.")
