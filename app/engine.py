"""The adjustment rules: readiness -> tier -> adjusted session, plus the weekly reshuffle.
Plain rules, no AI, no network. Thresholds come from config.toml."""
import re
from statistics import mean, pstdev

TIERS = ["full", "reduced", "light", "rehab"]


def baseline(past, key, n=30):
    """Your usual value: (average, spread) over the last n days that have one."""
    vals = [d[key] for d in past[-n:] if d.get(key) is not None]
    return (mean(vals), pstdev(vals)) if len(vals) >= 5 else (None, None)


def usual_days(past, today, b):
    """The days that count as 'your usual'. [baseline] in the settings can leave out an unusual stretch
    (a holiday, an illness) and, until hold_until, everything after it, so the baseline stays on what came before."""
    if not b.get("skip_from"):
        return past
    end = str(b.get("skip_to", "9999")) if today >= str(b.get("hold_until", "")) else "9999"
    return [d for d in past if not str(b["skip_from"]) <= d["date"] <= end]


def sleep_trim(row, tier, r):
    """A shortish night that isn't short enough to change the day: how many sets come off the end of a full day."""
    sleep = row.get("sleep_h")
    if tier == "full" and sleep is not None and r.get("sleep_floor_hours", 0) <= sleep < r.get("sleep_trim_hours", 0):
        return r.get("sleep_trim_sets", 0)
    return 0


def day_type(score, r):
    """Which of the four kinds of day a score means on its own, as a position in TIERS."""
    return 0 if score >= r["full"] else 1 if score >= r["reduced"] else 2 if score >= r["light"] else 3


def own_score(row, usual):
    """Our own recovery-style score (1-99) from HRV and resting heart rate against your usual; 58 is a day exactly
    at your usual, and sleep plays no part. It is the score for a device that has none, and a second opinion
    next to a device's own."""
    hrv_avg, hrv_sd = baseline(usual, "hrv")
    if row.get("hrv") is None or hrv_avg is None:
        return None
    score = 58 + 15 * (row["hrv"] - hrv_avg) / (hrv_sd or 1)
    rhr_avg, rhr_sd = baseline(usual, "rhr")
    if row.get("rhr") is not None and rhr_avg is not None:
        score -= 10 * (row["rhr"] - rhr_avg) / (rhr_sd or 1)
    return max(1, min(99, score))


def readiness(row, past, r, usual=None):
    """-> (score 0-100 or None, tier name, reasons in plain English).
    usual: the days baselines are taken from (see usual_days); training load always uses the real recent days."""
    usual = past if usual is None else usual
    own = own_score(row, usual)
    # Our own score sets the day for a device that has none, and when you chose that (own_score_decides).
    ours = own is not None and (row.get("recovery") is None or bool(r.get("own_score_decides")))
    score = own if ours else row.get("recovery")
    if score is None:
        return None, "full", ["Not enough data for a readiness score yet, so the planned session is unchanged."]
    tier = day_type(score, r)
    reasons = [f"Recovery is {score:.0f}%, which on its own means a {TIERS[tier]} day." if not ours else
               f"Your readiness score is {score:.0f}, which on its own means a {TIERS[tier]} day. " +
               ("Your device has no recovery score, so this one is worked out from HRV and resting heart rate against your usual."
                if row.get("recovery") is None else
                "You chose to let this app's own score set the day: it is worked out from HRV and resting heart rate "
                "against your usual, with no sleep in it.")]

    signs = []
    need = row.get("need_h") or baseline(usual, "sleep_h")[0]
    if row.get("sleep_h") is not None and need and row["sleep_h"] < r["sleep_ratio"] * need:
        signs.append(f"You slept {row['sleep_h']:.1f} h against a need of {need:.1f} h.")
    if row.get("sleep_h") is not None and row["sleep_h"] < r.get("sleep_floor_hours", 0):
        signs.append(f"You slept {row['sleep_h']:.1f} h, under your floor of {r['sleep_floor_hours']:g} h.")
    # HRV and resting heart rate are what our own score is made of, so when it sets the day they aren't counted twice.
    for key, name, unit, way, k in (("hrv", "HRV", " ms", -1, 0 if ours else r.get("hrv_drop_sd", 0)),
                                    ("rhr", "Resting heart rate", " bpm", 1, 0 if ours else r.get("rhr_rise_sd", 0))):
        avg, sd = baseline(usual, key)
        if k and row.get(key) is not None and avg is not None and way * (row[key] - avg) > k * sd:
            signs.append(f"{name} is {row[key]:.0f}{unit}, well {'above' if way > 0 else 'below'} your usual {avg:.0f}.")
    stages = [d["deep_h"] + d["rem_h"] for d in usual[-30:] if d.get("deep_h") is not None and d.get("rem_h") is not None]
    if row.get("deep_h") is not None and row.get("rem_h") is not None and len(stages) >= 5:
        got = row["deep_h"] + row["rem_h"]
        if got < r["stage_ratio"] * mean(stages):
            signs.append(f"Deep + REM sleep was {got:.1f} h; you usually get {mean(stages):.1f} h.")
    strains = [d["strain"] for d in past if d.get("strain") is not None]
    if len(strains) >= 14:
        norm, week = mean(strains[-28:]), mean(strains[-7:])
        if week > r["load_ratio"] * norm:
            signs.append(f"Training load is climbing: it averaged {week:.1f} a day this week against {norm:.1f} usually.")
        elif strains[-1] > norm + pstdev(strains[-28:]):
            signs.append(f"Yesterday's training load of {strains[-1]:.1f} was well above your usual {norm:.1f}.")
    if signs:
        tier += 1
        reasons += signs
    resp_avg, _ = baseline(usual, "resp")
    if row.get("resp") is not None and resp_avg is not None and row["resp"] > resp_avg + r["resp_rise"]:
        tier += 1
        reasons.append(f"Respiratory rate is {row['resp']:.1f}, up from your usual {resp_avg:.1f}: "
                       "possible illness or deep fatigue.")
    tier = min(tier, 3)
    if len(reasons) > 1:
        reasons.append(f"Together that makes today a {TIERS[tier]} day.")
    return score, TIERS[tier], reasons


def scale_load(text, k, step):
    """'100 kg' -> '95 kg', 'RPE 8' -> 'RPE 7.5'. Anything else is left alone."""
    text = "" if text is None else str(text)
    if k == 1 or not text:
        return text
    rpe = re.search(r"(?i)(rpe\s*)(\d+(?:\.\d+)?)", text)
    if rpe:
        return f"{text[:rpe.start()]}{rpe[1]}{float(rpe[2]) - round((1 - k) * 20) / 2:g}{text[rpe.end():]}"
    num = re.match(r"\s*(\d+(?:\.\d+)?)(.*)", text)
    if num:
        return f"{round(float(num[1]) * k / step) * step:g}{num[2]}"
    return text


def rehab_session(rehab, replaces=None):
    """The rehab / mobility session: the block's Rehab table, or a plain default if it has none."""
    moves = rehab or [{"exercise": "Easy walk and full-body stretching", "sets": 1, "reps": "20-30 min"}]
    session = {"name": "Rehab and mobility", "exercises": [{**m, "changed": {}} for m in moves]}
    return {**session, "replaces": replaces} if replaces else session


def adjust(session, tier, tiers, rehab, step=2.5, trim=0):
    """Apply a tier to a planned session. The lowest tier swaps it for the rehab / mobility session.
    trim: sets to shave off the end (see sleep_trim): one each from the last exercises, never an exercise's only set."""
    if tier == "rehab":
        return rehab_session(rehab, session["name"])
    t, out = tiers[tier], []
    for ex in session["exercises"]:
        new, changed = dict(ex), {}
        if t["swap"] and ex.get("swap"):
            new.update(exercise=ex["swap"], load="")  # the planned load doesn't apply to the easier move
            changed["exercise"] = ex["exercise"]
        else:
            new["load"] = scale_load(ex.get("load"), t["intensity"], step)
        if isinstance(ex.get("sets"), (int, float)):
            new["sets"] = max(1, round(ex["sets"] * t["volume"]))
        for field in ("sets", "load"):
            if str(new.get(field) or "") != str(ex.get(field) or ""):
                changed[field] = ex.get(field)
        out.append({**new, "changed": changed})
    for x in reversed(out):
        if trim and isinstance(x.get("sets"), (int, float)) and x["sets"] >= 2:
            x["changed"].setdefault("sets", x["sets"])
            x["sets"], trim = x["sets"] - 1, trim - 1
    return {"name": session["name"], "exercises": out}


def week_plan(planned, done, rehab_days, today, picks=None, skip_today=False):
    """Reshuffle inside one block week, without touching the block itself.

    planned: {iso date: session} as the workout file has it. done: dates with a logged workout.
    rehab_days: past dates that were downgraded to rehab (their session still needs doing).
    picks: {iso date: session name} for days where a particular session was prescribed; this is how
    a session lands on a day the file had as a day off. skip_today: today is a rest or rehab day.
    A session that wasn't done slides to the next training day; if the week runs out of
    training days, the lowest-priority sessions drop off. Nothing crosses the week boundary.
    -> ({iso date: (session, status)}, [dropped sessions])
    """
    picks = picks or {}
    dates = sorted(planned)
    queue = [planned[d] for d in dates]
    out = {}

    def take(d):  # the session prescribed for that day, else the next one in line
        s = next((s for s in queue if s["name"] == picks.get(d)), queue[0])
        queue.remove(s)
        return s

    for d in sorted(set(dates) | set(picks)):
        if d >= today or not queue:
            break
        if d in done and d not in rehab_days:
            out[d] = (take(d), "done")
        elif d in planned:
            out[d] = (queue[0], "rehab day" if d in rehab_days else "missed")
    if picks.get(today) and queue and not skip_today:
        s = take(today)
        out[today] = (s, "planned" if planned.get(today) is s else "moved")
    left = [d for d in dates if d > today or (d == today and today not in out and not skip_today)]
    dropped = []
    while len(queue) > len(left):
        # shortcut: a workout logged on a day off with no session prescribed isn't matched to a session.
        worst = max(queue, key=lambda s: s["priority"])  # highest number = least important
        queue.remove(worst)
        dropped.append(worst)
    for d, s in zip(left, queue):
        out[d] = (s, "planned" if s is planned[d] else "moved")
    return out, dropped
