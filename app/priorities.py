"""Asks how your readiness should be judged, then writes the answers where the app reads them:
profile/readiness-priorities.md (your instructions to the AI coach) and config.local.toml (the rules).
Run:  python -m app.priorities      Setup runs it with --offer, which explains it and lets you skip.
Nothing is written until every question is answered. docs/readiness-priorities.md explains each one."""
import json
import re
import sys
import tomllib
from datetime import date, timedelta

from app.run import ROOT

NOTE = ROOT / "profile" / "readiness-priorities.md"
LOCAL = ROOT / "config.local.toml"
LAUNCHER = "Set Readiness Priorities (optional).bat"
WHY = """
READINESS PRIORITIES (optional)

Your device scores your recovery partly on how much you slept against the sleep it thinks you need.
If your work leaves you short on sleep most nights, that marks you down day after day. Your sessions
then get scaled back so often that you never train hard enough for your event.

This was built by someone in consulting with exactly that problem. This step lets you tell the app
how YOU should be judged:
  - how much a short night should count,
  - whether a score with no sleep in it should decide your day, instead of your device's score,
  - whether HRV, resting heart rate and breathing rate should count for more instead,
  - whether an odd stretch (a holiday, an illness) should be left out of "your usual".

It does not make short sleep harmless. It moves the safety net from hours slept to what your body
shows the next morning, and it keeps a floor below which a night always counts as too short.
"""


def yes(question, default):
    while True:
        answer = input(f"{question} (y/n, Enter = {'y' if default else 'n'}): ").strip().lower()
        if answer in ("", "y", "yes", "n", "no"):
            return default if not answer else answer[0] == "y"
        print("  Please type y or n.")


def number(question, default, low, high):
    while True:
        answer = input(f"{question} (Enter = {default:g}): ").strip().replace(",", ".")
        try:
            value = float(answer or default)
        except ValueError:
            value = None
        if value is not None and low <= value <= high:
            return value
        print(f"  Please type a number of hours from {low:g} to {high:g}, for example {default:g}.")


def day(question, not_before=None):
    while True:
        try:
            value = date.fromisoformat(input(f"{question} (like 2026-12-24): ").strip())
        except ValueError:
            value = None
        if value and (not_before is None or value >= not_before):
            return value
        print("  Please type a date as year-month-day, for example 2026-12-24" + (", on or after the first day." if not_before else "."))


def upsert(text, table, values):
    """Sets keys in one [table] of a TOML text. Every other line, and its comment, stays as it was."""
    lines = text.splitlines()
    head = next((i for i, line in enumerate(lines) if line.strip() == f"[{table}]"), None)
    if head is None:
        lines += ([""] if lines else []) + [f"[{table}]"]
        head = len(lines) - 1
    end = next((i for i in range(head + 1, len(lines)) if lines[i].startswith("[")), len(lines))
    while end > head + 1 and not lines[end - 1].strip():
        end -= 1  # new keys go above the blank lines that close the table
    for key, value in values.items():
        at = next((i for i in range(head + 1, end) if re.match(rf"\s*{key}\s*=", lines[i])), None)
        if at is None:
            lines.insert(end, f"{key} = {json.dumps(value)}")
            end += 1
        elif tomllib.loads(lines[at])[key] != value:
            lines[at] = f"{key} = {json.dumps(value)}"
    return "\n".join(lines) + "\n"


def hours(h):
    whole, minutes = divmod(round(h * 60), 60)
    return f"{whole} h {minutes:02d}" if minutes else f"{whole} hours"


def note(r, b, today):
    """The file the AI coach reads, written from the settings so the coach and the rules always agree."""
    out = ["# How to weigh my readiness", "",
           f"Set on {today.day} {today:%B %Y} with the readiness priorities step. These are my instructions to the coach "
           "and take priority over the general playbook where they differ."]
    less_sleep, more_signs = not r["sleep_ratio"] and r["sleep_floor_hours"], r["hrv_drop_sd"] or r["rhr_rise_sd"]
    if less_sleep:
        out += ["", "## Sleep counts for less", "",
                'My work means I routinely sleep well under the "sleep need" my device reports. That is normal for me and I '
                "function fine on it. Do not treat sleep debt against that need as a reason to cut or cancel a session.", "",
                f"- **{hours(r['sleep_trim_hours']).capitalize()} or more:** no change for sleep.",
                f"- **{hours(r['sleep_floor_hours']).capitalize()} to {hours(r['sleep_trim_hours'])}:** a mild trim only. Take one or two "
                "sets off the end of the session and leave everything else as planned. Do not reduce the whole session.",
                f"- **Under {hours(r['sleep_floor_hours'])}:** a genuinely short night for me. Scale the day down as you normally "
                "would for poor sleep."]
    if more_signs:
        out += ["", "## HRV, resting heart rate and breathing rate count for more", "",
                "When judging the day, give extra weight to HRV, resting heart rate and respiratory rate against my usual. " +
                ("A clear move in any of them matters more than a short night." if less_sleep else
                 "A clear move in any of them is a reason to hold back, even on a day my device scores well.")]
    if b.get("skip_from"):
        out += ["", "## Which baseline to trust", "",
                f"{b['skip_from']} to {b['skip_to']} was not representative of me (a holiday, an illness or similar). In the "
                'briefing, the "Usual average" and "Usual spread" columns leave those days out' +
                (f", and until {b['hold_until']} they leave out the days after them too" if b.get("hold_until") else "") +
                ". Judge me against those columns.", "",
                "The 7-day averages are always the real last seven days, so they can still contain days from that stretch. "
                "Read them with that in mind and lean on the latest value against my usual."]
    if r.get("own_score_decides"):
        out += ["", "## Two scores", "",
                "I chose to let the app's own score set the day. It is built only from HRV and resting heart rate against my "
                "usual, with no sleep in it. If the briefing also gives my device's own recovery score, that one is there for "
                "comparison only: do not scale a session down because of it alone. When the two point to different kinds of "
                "day, tell me so in your note."]
    elif less_sleep or more_signs:
        out += ["", "## Two scores", "",
                "If the briefing gives you two readiness scores (my device's own, and the app's own score built only from HRV "
                "and resting heart rate with no sleep in it), use the app's own score as a comparison point. When the two point "
                "to different kinds of day, tell me so in your note and say which you leaned on and why; the own score is the one "
                "built the way I asked to be judged, so give it real weight."]
    return "\n".join(out) + "\n"


def main(offer=False):
    if offer and NOTE.exists():  # Setup is run again after an update: don't ask twice, and never replace a file by surprise
        print(f"\nYour readiness priorities are already set. To change them, double-click '{LAUNCHER}'.")
        return
    print(WHY)
    if offer and not yes("Set this up now? It is six short questions, and you can do it later instead", False):
        print(f"\nSkipped. To do it later, double-click '{LAUNCHER}'.")
        return
    if NOTE.exists() and not yes("You already have a readiness priorities file. Replace it with new answers?", False):
        print("\nNothing was changed.")
        return

    standard = tomllib.loads((ROOT / "config.toml").read_text(encoding="utf-8"))["readiness"]
    keys = ("sleep_ratio", "stage_ratio", "sleep_floor_hours", "sleep_trim_hours", "sleep_trim_sets", "hrv_drop_sd", "rhr_rise_sd", "resp_rise", "own_score_decides")
    r = {k: standard[k] for k in keys}  # a "no" puts that part back to the standard setting
    print()
    if yes("1. Do you often sleep less than your device says you need, and still train fine?", True):
        floor = number("2. Under how many hours is a night too short for you to train hard?", 5.5, 3, 8)
        fine = number("3. From how many hours is a night simply fine, with no change at all?", max(7, floor + 1), floor + 0.5, 12)
        r.update(sleep_ratio=0, stage_ratio=0, sleep_floor_hours=floor, sleep_trim_hours=fine, sleep_trim_sets=2)
        print("\n   Your device's recovery score has sleep built into it. This app also works out its own score from HRV\n"
              "   and resting heart rate only. (On Fitbit and Pixel Watch that score already decides, so either answer is fine.)")
        r.update(own_score_decides=yes("4. Should the app's own score decide your day, instead of your device's score?", False))
    if yes("5. Should a clear drop in HRV, or a clear rise in resting heart rate or breathing rate, count for more?", True):
        r.update(hrv_drop_sd=1.0, rhr_rise_sd=1.0, resp_rise=0.8)
    text = LOCAL.read_text(encoding="utf-8") if LOCAL.exists() else \
        "# Personal settings for this computer. They override config.toml and are never published.\n"
    b = dict(tomllib.loads(text).get("baseline", {}))  # a stretch set earlier stays unless new dates replace it
    stretch = yes("6. Has there been an odd stretch lately (a holiday, an illness) to leave out of \"your usual\"?", False)
    if stretch:
        first = day("   First day of that stretch")
        last = day("   Last day of that stretch", first)
        # The two weeks after it are left out too, so "your usual" doesn't swing while you settle back in.
        b = {"skip_from": first.isoformat(), "skip_to": last.isoformat(), "hold_until": (last + timedelta(days=15)).isoformat()}
    if not stretch and r == {k: standard[k] for k in keys}:
        print("\nYou answered no to everything, so nothing was changed. To undo earlier answers, see docs/readiness-priorities.md.")
        return

    text = upsert(text, "readiness", r)
    if b:
        text = upsert(text, "baseline", b)
    saved = tomllib.loads(text)  # proves the settings file is still readable before anything is written
    if any(saved["readiness"][k] != v for k, v in r.items()):
        raise SystemExit("\nCouldn't update config.local.toml safely, so nothing was changed. See docs/readiness-priorities.md to set it by hand.")
    NOTE.parent.mkdir(exist_ok=True)
    NOTE.write_text(note(r, b, date.today()), encoding="utf-8")
    LOCAL.write_text(text, encoding="utf-8")
    print(f"\nDone. Your answers are saved in two places on this computer only:\n"
          f"  profile/readiness-priorities.md   what the AI coach is told\n"
          f"  config.local.toml                 the numbers the rules use\n"
          f"They apply from the next morning run. To change them, double-click '{LAUNCHER}' again.")


if __name__ == "__main__":
    try:
        main("--offer" in sys.argv)
    except (EOFError, KeyboardInterrupt):
        print("\nStopped. Nothing was changed.")
