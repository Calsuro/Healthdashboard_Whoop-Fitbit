"""The AI coach. Each morning it is handed a briefing (one Markdown text: instructions, your recent data,
goals, profile and the sessions left this week) and replies with today's decision: train, rehab or rest.

The same briefing works three ways, chosen by [ai] mode in config.toml:
  "api"     the briefing is sent by itself to the AI provider named in [ai]: Claude, ChatGPT, Gemini, or
            any service that speaks the same chat format. See ask().
  "manual"  the briefing is saved to data/briefing.md and copied to the clipboard; you paste it into any
            AI chat and hand the reply back with "Apply Coach Reply" (or type /coach in Claude Code).
  "off"     no AI: the rules in engine.py decide alone.

Whatever comes back is held to hard limits in check() before it reaches the dashboard, and the rules-based
plan is the fallback whenever there is no usable reply.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date, timedelta
from statistics import mean, pstdev

from app.dashboard import _day, _n
from app.engine import baseline, rehab_session
from app.plan import DAYS

REPLY = """```json
{
  "action": "train",
  "session": "the exact name of one session left this week (null for rehab or rest)",
  "exercises": [
    {"exercise": "Back squat", "sets": 4, "reps": "5", "load": "95 kg", "replaces": null,
     "note": "a short reason, only if you changed something"}
  ],
  "note": "Two to four plain sentences: what today is, why, and how to approach it.",
  "week": "One or two sentences on how the rest of this week should run after today."
}
```"""


def pattern(text):
    """The 'Weekly patterns' lines of the profile -> {"rest": n, "row": n, "never": {weekday numbers}}."""
    out = {}
    for key, rx in (("rest", r"rest days per week:\s*(\d+)"), ("row", r"max training days in a row:\s*(\d+)")):
        found = re.search(rx, text, re.I)
        if found:
            out[key] = int(found[1])
    found = re.search(r"never train on:(.*)", text, re.I)
    if found:
        out["never"] = {i for i, d in enumerate(DAYS) if re.search(rf"\b{d}", found[1], re.I)}
    return out


def allowed(pat, week_days, done, rehab_days, today):
    """Which kinds of day the weekly pattern permits today. -> (some of {"train", "rehab", "rest"}, [why])"""
    ok, why = {"train", "rehab", "rest"}, []
    if "rest" in pat:
        taken = sum(d not in done and d not in rehab_days for d in week_days if d < today)
        why.append(f"Days off so far this week: {taken}. Your pattern is {pat['rest']} a week.")
        if taken >= pat["rest"]:
            ok.discard("rest")
            why.append("The week's rest days are used, so a day off training is a rehab day, not another rest day.")
        elif pat["rest"] - taken >= sum(d >= today for d in week_days):
            ok = {"rest"}
            why.append("Every day left this week has to be a rest day to keep to the pattern.")
    run, d = 0, date.fromisoformat(today) - timedelta(days=1)
    while d.isoformat() in done and d.isoformat() not in rehab_days:
        run, d = run + 1, d - timedelta(days=1)
    if run >= pat.get("row", 99):
        ok.discard("train")
        why.append(f"{run} training days in a row (the limit is {pat['row']}), so no training today.")
    if date.fromisoformat(today).weekday() in pat.get("never", ()):
        ok.discard("train")
        why.append("The profile says never to train on this weekday.")
    return ok, why


def _table(head, rows):
    cells = lambda r: "| " + " | ".join(str("" if v is None else v).replace("|", "/") for v in r) + " |"
    return [cells(head), "|" + "---|" * len(head), *map(cells, rows)]


def _moves(session, cols=("exercise", "sets", "reps", "load", "swap", "notes")):
    return _table([c.capitalize() for c in cols], [[x.get(c) for c in cols] for x in session["exercises"]])


def briefing(f):
    """Everything the coach needs for today, as one Markdown text."""
    row, past, today = f["row"], f["past"], f["today"]
    out = [f"# Coach briefing for {_day(today, '%A %d %B %Y')}", "",
           "You are my strength and conditioning coach. Decide what I should do today, using the data, goals, "
           "profile and training block below, and the playbook for how to weigh them. I follow a written block; "
           "your job is the daily judgement call: which of this week's remaining sessions to do today (if any), "
           "how to scale it, and where the week's rest and rehab days should fall. Choose from the block rather "
           "than writing a new programme.", "",
           "## Hard limits", "",
           "The app checks your reply against these and discards it if they are broken.", "",
           f"- **Allowed today: {', '.join(k for k in ('train', 'rehab', 'rest') if k in f['ok'])}.**",
           *[f"- {w}" for w in f["why"]],
           "- `train`: the session must be one of those under \"Sessions left this week\", by its exact name. You "
           "may cut sets, lower loads, drop, reorder or swap exercises (name the one a swap replaces). You may "
           "not exceed the planned sets or load of an exercise, or the session's total sets.",
           "- `rehab`: 20 to 30 minutes of easy movement and mobility. List exercises to fit my limits, or leave "
           "the list empty to use the rehab menu below.",
           "- `rest`: a full day off. No exercises.", ""]
    out += ["## Coach playbook", "", f["playbook"].strip() or "(none)", ""]

    stage = lambda d: None if d.get("deep_h") is None or d.get("rem_h") is None else d["deep_h"] + d["rem_h"]
    days = [{**d, "stage": stage(d)} for d in past + [row]]
    usual = [{**d, "stage": stage(d)} for d in f["usual"]][-30:]  # the baseline days: normally just the last 30
    lines = []
    for label, key, digits, src in (("Recovery %", "recovery", 0, days), ("HRV ms", "hrv", 0, days),
                                    ("Resting HR bpm", "rhr", 0, days), ("Respiratory rate /min", "resp", 1, days),
                                    ("Sleep h", "sleep_h", 1, days), ("Deep + REM h", "stage", 1, days),
                                    (f"{f.get('load', 'Strain')} (yesterday)", "strain", 1, days[:-1])):
        week = [d[key] for d in src[-7:] if d.get(key) is not None]
        avg, sd = baseline(src[:-1] if key == "strain" else usual, key)
        lines.append([label, _n(src[-1].get(key) if src else None, digits), _n(mean(week) if week else None, digits),
                      _n(avg, digits), _n(sd, digits)])
    out += ["## Today against my normal", "",
            *_table(["Metric", "Latest", "7-day average", "Usual average", "Usual spread (SD)"], lines), "",
            ("\"Usual\" is my baseline: " + (f"{len(usual)} days from {_day(usual[0]['date'])} to {_day(usual[-1]['date'])}."
                                           if usual else "not enough days yet.")
             + (" Some more recent days are left out of it on purpose because they were not typical; the 7-day "
                "average is always the real last 7 days." if len(f["usual"]) != len(past) else "")),
            f"Sleep need last night, according to the device: {_n(row.get('need_h'), 1)} h."]
    strain = [d["strain"] for d in past if d.get("strain") is not None]
    if len(strain) >= 14:
        seven = strain[-7:]
        out.append(f"Training load ({f.get('load', 'Strain').lower()}): last 7 days average {mean(seven):.1f} against {mean(strain[-28:]):.1f} over the last 28 "
                   f"(ratio {mean(seven) / mean(strain[-28:]):.2f}); monotony (7-day mean / SD) "
                   f"{mean(seven) / (pstdev(seven) or 1):.1f}.")
    out += ["", f"The app's own rules read today as a **{f['tier']} day**:", *[f"- {r}" for r in f["reasons"]],
            f"- On their own the rules would prescribe: {f['rules']}", ""]

    kind = lambda d: {"rehab": "rehab day", "rest": "rest day"}.get(f["plans"].get(d, ("",))[0], "")
    out += ["## Last 14 days", "", *_table(
        ["Day", "Recovery", "HRV", "RHR", "Sleep h", "Deep+REM h", "Resp", f.get("load", "Strain"), "Logged on device", "Prescribed", "My note"],
        [[_day(d["date"]), _n(d.get("recovery")), _n(d.get("hrv")), _n(d.get("rhr")), _n(d.get("sleep_h"), 1),
          _n(d.get("stage"), 1), _n(d.get("resp"), 1), _n(d.get("strain"), 1), ", ".join(f["sports"].get(d["date"], [])),
          kind(d["date"]) or f["plans"].get(d["date"], ("", ""))[1], f["notes"].get(d["date"], "")]
         for d in days[-15:-1]]), ""]

    weeks = {}
    for d in days[:-1]:
        monday = date.fromisoformat(d["date"]) - timedelta(days=date.fromisoformat(d["date"]).weekday())
        weeks.setdefault(monday.isoformat(), []).append(d)
    avg = lambda rows, key, digits: _n(mean(v) if (v := [r[key] for r in rows if r.get(key) is not None]) else None, digits)
    out += ["## Last 8 weeks", "", *_table(
        ["Week of", "Recovery", "HRV", "RHR", "Sleep h", f.get("load", "Strain"), "Sessions logged"],
        [[_day(w), avg(rows, "recovery", 0), avg(rows, "hrv", 0), avg(rows, "rhr", 0), avg(rows, "sleep_h", 1),
          avg(rows, "strain", 1), sum(r["date"] in f["done"] for r in rows)] for w, rows in sorted(weeks.items())[-8:]]), ""]

    out += [f"## This week so far ({f['block']['name']}, week {f['block']['week']} of {f['block']['weeks']})", "",
            *([f"- {_day(d)}: {what}" for d, what in f["week_log"]] or ["- Nothing planned before today."]), "",
            "## Sessions left this week", "",
            "In planned order. A lower priority number is a more important session; if the week runs short of days, "
            "the highest number is dropped first.", ""]
    for session, when in f["menu"]:
        out += [f"### {session['name']} (priority {session['priority']}, {when})", "", *_moves(session), ""]
    if not f["menu"]:
        out += ["None: every session of this block week is done.", ""]
    out += ["## Rehab menu", "", *_moves(rehab_session(f["rehab"]), ("exercise", "sets", "reps", "notes")), ""]

    until = lambda g: (date.fromisoformat(g["by"]) - date.fromisoformat(today)).days if re.fullmatch(r"\d{4}-\d\d-\d\d", g["by"]) else None
    out += ["## My goals", "", "Most important first.", "", *(_table(
        ["Goal", "Type", "Horizon", "Start", "Now", "Target", "Target date", "Days away", "Progress", "Notes"],
        [[g["goal"], g.get("type"), g.get("horizon"), _n(g.get("start"), 1), _n(g.get("current"), 1), _n(g.get("target"), 1),
          g.get("by"), until(g), "" if g["pct"] is None else f"{g['pct']:.0%}", g.get("notes")]
         for g in f["goals"] if "by" in g]) if f["goals"] else ["(no goals file yet)"]), "",
            "## My profile", "", f["profile"].strip() or "(no profile file yet)", "",
            "## Your reply", "",
            "Reply with this JSON block and nothing else. `action` is `train`, `rehab` or `rest`. For `train`, list "
            "every exercise I should do, in order, with the sets, reps and load you want today.", "", REPLY, ""]
    return "\n".join(out)


def parse(text):
    """Pull the JSON reply out of whatever surrounds it (a code fence, a sentence of preamble)."""
    try:
        reply = json.loads(text[text.index("{"): text.rindex("}") + 1])
    except ValueError:
        raise ValueError("couldn't find the coach's reply in that text - copy the whole reply and try again") from None
    if not isinstance(reply, dict):
        raise ValueError("the reply isn't in the expected shape")
    return reply


def _load(text):
    """'100 kg' -> (100.0, 'kg'); 'RPE 8' -> (8.0, 'rpe'); words -> None."""
    found = re.match(r"(?i)\s*(rpe)?\s*(\d+(?:\.\d+)?)\s*(.*)", str(text or ""))
    return (float(found[2]), (found[1] or found[3]).strip().lower()) if found else None


def check(reply, ok, menu, rehab):
    """Hold the coach's reply to the hard limits. -> (kind, session or None). ValueError says what was wrong.
    A set count or load above the plan is pulled back to the plan rather than refused."""
    kind = str(reply.get("action") or "").strip().lower()
    if kind not in ok:
        raise ValueError(f"it chose '{kind}', but today only allows: {', '.join(sorted(ok))}")
    if kind == "rest":
        return kind, None
    moves = [m for m in reply.get("exercises") or [] if isinstance(m, dict) and m.get("exercise")]
    if kind == "rehab":
        return kind, rehab_session([{"exercise": str(m["exercise"]), "sets": m.get("sets"), "reps": m.get("reps"),
                                     "notes": m.get("note")} for m in moves] or rehab)
    name = lambda v: str(v or "").strip().lower()
    base = next((s for s in menu if name(s["name"]) == name(reply.get("session"))), None)
    if not base:
        raise ValueError(f"it chose a session that isn't left this week: {reply.get('session')!r}")
    if not moves:
        raise ValueError("it listed no exercises")
    planned, out = {name(x["exercise"]): x for x in base["exercises"]}, []
    number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    for m in moves:
        same, swapped = planned.get(name(m["exercise"])), planned.get(name(m.get("replaces")))
        old = same or swapped or {}
        new = {"exercise": str(m["exercise"]), "sets": m.get("sets"), "reps": m.get("reps"), "load": m.get("load"),
               "notes": m.get("note") or (same or {}).get("notes"), "changed": {}}
        if number(new["sets"]) and number(old.get("sets")) and new["sets"] > old["sets"]:
            new["sets"] = old["sets"]
        a, b = _load(new["load"]), _load((same or {}).get("load"))
        if a and b and a[1] == b[1] and a[0] > b[0]:
            new["load"] = same["load"]
        if swapped and not same:
            new["changed"]["exercise"] = swapped["exercise"]
        elif not same:
            new["notes"] = f"Added by the coach. {new['notes'] or ''}".strip()
        for field in ("sets", "load") if old else ():
            if str(new[field] if new[field] is not None else "") != str(old.get(field) if old.get(field) is not None else ""):
                new["changed"][field] = old.get(field) if old.get(field) is not None else "-"
        out.append(new)
    total = lambda rows: sum(x["sets"] for x in rows if number(x.get("sets")))
    if total(out) > total(base["exercises"]):
        raise ValueError(f"it asked for {total(out)} sets in total; the plan has {total(base['exercises'])}")
    # shortcut: reps aren't limited (they are free text such as "8-10" or "45 s"); add a cap if a coach abuses it.
    return kind, {"name": base["name"], "exercises": out}


# Fully automatic mode. provider in [ai]: (model used when the settings name none, where its chat requests go).
# ChatGPT and Gemini both accept the same "chat completions" request, and so do most other AI services and
# local runners: for those, set base_url in [ai] to their .../chat/completions address.
PROVIDERS = {
    "claude": ("claude-opus-5-5", None),
    "claude-code": ("", None),
    "openai": ("gpt-6.2-sol", "https://api.openai.com/v1/chat/completions"),
    "gemini": ("gemini-4-hydrogen", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"),
}


def ask(ai, text):
    """Send the briefing to the AI provider named in [ai]. -> the reply, or None if the model declined."""
    from app import vault, web  # imported here so the demo runs before anything is installed

    provider = ai.get("provider", "claude")
    if provider not in PROVIDERS and not ai.get("base_url"):
        raise ValueError(f"the settings name an AI provider this doesn't know: '{provider}'")
    default, url = PROVIDERS.get(provider, ("", None))
    model, url = ai.get("model") or default, ai.get("base_url") or url
    key = os.environ.get(f"{provider.upper()}_API_KEY") or vault.get(f"{provider}_api_key")

    if provider == "claude":
        try:
            import anthropic
        except ImportError:  # not installed, or half-installed (Windows path-length limit with Microsoft Store Python)
            raise RuntimeError("the Claude package isn't installed on this computer: see 'If the Claude package will "
                               "not install' in README.md, or pick another provider under [ai] in config.toml") from None

        # With no stored key the SDK looks for ANTHROPIC_API_KEY, then an `ant auth login` sign-in.
        response = anthropic.Anthropic(api_key=key).messages.create(
            model=model, max_tokens=16000, messages=[{"role": "user", "content": text}])
        if response.stop_reason == "refusal":
            return None
        return parse("".join(b.text for b in response.content if b.type == "text"))

    if provider == "claude-code":  # the Claude Code command-line tool, signed in with a Claude subscription
        tool = shutil.which("claude")
        if not tool:
            raise RuntimeError("Claude Code isn't installed: the 'claude' command wasn't found")
        done = subprocess.run([tool, "-p", "Follow the briefing given as input. Reply with the JSON block only.",
                               *(["--model", model] if model else [])],
                              input=text, capture_output=True, text=True, encoding="utf-8", timeout=600)
        if done.returncode:
            raise RuntimeError(done.stderr.strip()[:300] or "Claude Code stopped with an error")
        return parse(done.stdout)

    if not key and not ai.get("base_url"):  # a local runner behind base_url needs no key
        raise RuntimeError(f"no API key stored for {provider}: run 'Connect AI' first")
    reply = web.call(url, {"model": model, "messages": [{"role": "user", "content": text}]},
                     {"Authorization": f"Bearer {key}"} if key else None, timeout=600)
    return parse(reply["choices"][0]["message"]["content"] or "")


def copy(text):
    """Put the briefing on the clipboard, ready to paste into a chat. Best effort: the file is always there."""
    tool = {"win32": "clip", "darwin": "pbcopy"}.get(sys.platform)
    if tool:
        subprocess.run([tool], input=text.encode("utf-16-le" if tool == "clip" else "utf-8"), check=False)


def paste():
    """The text currently on the clipboard."""
    import tkinter

    window = tkinter.Tk()
    window.withdraw()
    try:
        return window.clipboard_get()
    finally:
        window.destroy()
