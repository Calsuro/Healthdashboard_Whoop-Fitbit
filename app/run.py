"""The morning run: pull data, adjust today's session, write the dashboard, and keep
checking until last night's data arrives. The rules decide the day; if [ai] mode in config.toml is on,
the AI coach (app/coach.py) then makes the call inside the limits the rules and your weekly pattern set."""
import argparse
import importlib
import json
import re
import subprocess
import time
import tomllib
import webbrowser
from datetime import date, datetime, timedelta
from pathlib import Path

from app import coach, dashboard, engine, goals, plan, store

ROOT = Path(__file__).resolve().parent.parent


def _text(path):
    return path.read_text(encoding="utf-8") if path.exists() else ""


def build(db, cfg, today, status_without_data, warnings, reply_text=None):
    hist = store.history(db, today)
    row = hist[-1] if hist and hist[-1]["date"] == today else {"date": today}
    past = [d for d in hist if d["date"] < today]
    has_data = row.get("recovery") is not None or row.get("hrv") is not None
    status = "adjusted" if has_data else status_without_data
    usual = engine.usual_days(past, today, cfg.get("baseline", {}))  # the days "your usual" is measured from
    score, tier, reasons = engine.readiness(row, past, cfg["readiness"], usual) if has_data else (None, "full", [])
    trim = engine.sleep_trim(row, tier, cfg["readiness"])
    # A device with its own recovery score gives two scores. One sets the day (the device's, unless you chose
    # own_score_decides); the other, kept here as "own", sits next to it as a comparison.
    ours = engine.own_score(row, usual) if row.get("recovery") is not None else None
    own_decides = ours is not None and bool(cfg["readiness"].get("own_score_decides"))
    own = row["recovery"] if own_decides else ours
    own_day = engine.TIERS[engine.day_type(own, cfg["readiness"])] if own is not None else None
    if own_decides:
        reasons.insert(1, f"Your device's own recovery score is {own:.0f}%. On its own that would be a {own_day} day. "
                          "It is shown for comparison only.")
    elif own is not None:
        reasons.insert(1, f"Our own score, from HRV and resting heart rate against your usual with no sleep in it, "
                          f"is {own:.0f}. On its own that would be a {own_day} day.")

    day = date.fromisoformat(today)
    block, block_warnings = plan.load_block(ROOT / "workouts", ROOT / "templates" / "workout-template.md", day)
    week_no, planned = plan.week_sessions(block, day)
    week_start = block["start"] + timedelta(weeks=(day - block["start"]).days // 7)
    week_days = [(week_start + timedelta(days=i)).isoformat() for i in range(7)]
    w, sports, done = cfg["workouts"], {}, set()
    for r in db.execute("SELECT date, sport, minutes FROM workouts"):
        sports.setdefault(r["date"], []).append(r["sport"] or "activity")
        if (r["minutes"] or 0) >= w["min_minutes"] and (r["sport"] or "").lower() not in w["ignore_sports"]:
            done.add(r["date"])
    plans = {r["date"]: (r["tier"], r["session"], r["ai"]) for r in db.execute("SELECT * FROM plans")}
    rehab_days = {d for d, p in plans.items() if p[0] == "rehab"}
    picks = {d: p[1] for d, p in plans.items() if d < today and p[0] not in ("rehab", "rest")}
    week, dropped = engine.week_plan(planned, done, rehab_days, today, picks)
    notes = {r["date"]: f"{r['effort'] or '-'}/10 {r['note'] or ''}".strip() for r in db.execute("SELECT * FROM notes")}
    goal_list = goals.load(ROOT / "goals", hist, len([d for d in done if d > (day - timedelta(days=7)).isoformat()]))

    # What the weekly pattern in the profile allows today, then what the rules alone would do with it.
    profile = "\n\n".join(_text(f) for f in sorted((ROOT / "profile").glob("*.md")))
    pat = coach.pattern(profile) if week_no else {}  # before the block starts there is no week to hold a pattern to
    ok, why = coach.allowed(pat, week_days, done, rehab_days, today)
    if tier == "rehab":
        ok.discard("train")
    kind = "train" if today in week else "rest"
    if kind not in ok:
        kind = next(k for k in (("rest", "rehab") if "rest" in pat else ("rehab", "rest")) if k in ok)
    session = pick = None
    if kind == "train":
        session = engine.adjust(week[today][0], tier, cfg["tiers"], block["rehab"], w["load_step"], trim)
        pick = week[today][0]["name"]
        if trim:
            reasons.append(f"You slept {row['sleep_h']:.1f} h: short of {cfg['readiness']['sleep_trim_hours']:g} h but not "
                           f"a short night for you, so only the last {trim} set(s) come off.")
    elif kind == "rehab":
        session = engine.rehab_session(block["rehab"], week[today][0]["name"] if today in week else None)

    mode, note, outlook, rules = cfg["ai"]["mode"] if has_data and week_no else "off", None, None, None
    if mode != "off":
        menu = [(s, f"planned for {dashboard._day(d)}") for d, (s, _) in sorted(week.items()) if d >= today]
        menu += [(s, "no day left for it") for s in dropped]
        if not menu:
            ok.discard("train")
            why.append("Every session of this block week is done, so there is nothing left to train.")
        rules_text = "a rest day" if kind == "rest" else f"{session['name']}" + (f", as a {tier} day" if kind == "train" else "")
        text = coach.briefing({
            "today": today, "row": row, "past": past, "usual": usual, "tier": tier, "reasons": reasons, "ok": ok, "why": why,
            "rules": rules_text, "playbook": _text(ROOT / "coach-playbook.md"), "profile": profile, "goals": goal_list,
            "menu": menu, "rehab": block["rehab"], "done": done, "load": cfg.get("load", "Strain"),
            "sports": sports, "notes": notes, "plans": plans, "block": {"name": block["name"], "week": week_no, "weeks": block["weeks"]},
            "week_log": [(d, f"{s['name']}: {st}") for d, (s, st) in sorted(week.items()) if d < today]})
        (ROOT / "data" / "briefing.md").write_text(text, encoding="utf-8")
        saved = plans.get(today, (None, None, None))[2]
        # A reply just handed in comes first; failing that, the one already stored for today; failing that, ask.
        sources = ([lambda: coach.parse(reply_text)] if reply_text else []) + (
            [lambda: json.loads(saved)] if saved else [lambda: coach.ask(cfg["ai"], text)] if mode == "api" else [])
        for source in sources:
            try:  # the coach is optional: a bad reply or no connection never stops the morning run
                reply = source()
                if reply is None:
                    warnings.append("The AI coach declined to answer today.")
                    continue
                kind, session = coach.check(reply, ok, [s for s, _ in menu], block["rehab"])
                pick, rules = session["name"] if kind == "train" else None, rules_text
                note, outlook = str(reply.get("note") or "")[:1500], str(reply.get("week") or "")[:600]
                saved = json.dumps(reply)
                break
            except Exception as err:
                warnings.append(f"The AI coach's plan wasn't used ({err}).")
        if not rules:
            saved = None  # a stored reply that no longer fits today is dropped
            if mode == "manual":
                if not reply_text:
                    coach.copy(text)
                warnings.append("COACH: today's briefing is in data/briefing.md and on your clipboard. Paste it into your AI "
                                "chat, copy the reply, then double-click 'Apply Coach Reply'. Until then this is the rules-based plan.")
            else:
                warnings.append("Showing the rules-based plan.")
    else:
        saved = None

    if pick or kind != "train":
        week, dropped = engine.week_plan(planned, done, rehab_days, today, {**picks, today: pick}, kind != "train")
    if kind != "train" and (has_data or today in planned):
        week[today] = ({"name": "Rehab and mobility" if kind == "rehab" else "Rest"}, f"{kind} day")
    if has_data:
        db.execute("INSERT OR REPLACE INTO plans VALUES (?, ?, ?, ?)",
                   [today, tier if kind == "train" else kind, session["name"] if session else "Rest", saved])
        db.commit()

    # For the dashboard's Plan screen: what the block has on each day around this month, and the next session to come.
    calendar, monday = {}, day.replace(day=1) - timedelta(days=7)
    while monday <= day.replace(day=1) + timedelta(days=45):
        calendar.update({d: s["name"] for d, s in plan.week_sessions(block, monday)[1].items()})
        monday += timedelta(days=7)
    ahead = [(d, s) for d, (s, _) in sorted(week.items()) if d > today and s.get("exercises")]
    ahead += [(d, s) for i in range(1, 14) for d, s in plan.week_sessions(block, week_start + timedelta(weeks=i))[1].items()]
    rules_lines = ([f"Rest days per week: {pat['rest']}"] if "rest" in pat else []) + (
        [f"Max training days in a row: {pat['row']}"] if "row" in pat else []) + (
        [f"Never train on: {', '.join(plan.DAYS[i].capitalize() for i in sorted(pat['never']))}"] if pat.get("never") else [])

    look = dashboard.look(cfg.get("look", {}), warnings)  # can add a note, so it runs before the notes are gathered below
    return {
        "workouts": [dict(r) for r in db.execute("SELECT date, sport, minutes, strain FROM workouts ORDER BY date")],
        "plans": {d: p[:2] for d, p in plans.items()}, "calendar": calendar,
        "next": {"date": ahead[0][0], "name": ahead[0][1]["name"], "exercises": ahead[0][1]["exercises"]} if ahead else None,
        "pattern": rules_lines, "why": why, "profile_heads": re.findall(r"(?m)^#{1,3}\s+(.+)$", profile),
        "ai": {"mode": cfg["ai"]["mode"], "provider": cfg["ai"].get("provider", "claude")},
        "device": cfg.get("device", "your device"), "initials": cfg.get("initials", ""), "look": look,
        "today": today, "now": datetime.now().strftime("%H:%M on %d %b"), "status": status, "row": row, "past": past, "usual": usual,
        "hist": hist, "score": score, "tier": tier, "reasons": reasons + (why if "rest" in pat or kind != "train" else []),
        "own": own, "own_day": own_day, "own_decides": own_decides, "kind": kind, "session": session, "day_status": week[today][1] if today in week else None,
        "week": [(d, s["name"], status_) for d, (s, status_) in sorted(week.items())],
        "dropped": [s["name"] for s in dropped],
        "block": {"name": block["name"], "week": week_no, "weeks": block["weeks"], "file": block["file"],
                  "week_start": week_start.isoformat(), "start": block["start"].isoformat(),
                  "end": (block["start"] + timedelta(weeks=block["weeks"])).isoformat()},
        "zones": cfg["readiness"],
        "warnings": warnings + block_warnings, "ai_note": note, "ai_week": outlook, "rules": rules, "sports": sports,
        "goals": goal_list, "notes": notes, "load": cfg.get("load", "Strain"),
    }


def publish(cfg, text):
    """Phone page: write README.md into the private repo folder and push it."""
    folder = cfg["phone"]["repo_folder"]
    if not folder:
        return
    try:
        Path(folder, "README.md").write_text(text, encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=folder, check=True, capture_output=True, timeout=60)
        # commit exits non-zero when nothing changed, which is fine
        subprocess.run(["git", "commit", "-m", "Update today's workout"], cwd=folder, capture_output=True, timeout=60)
        subprocess.run(["git", "push"], cwd=folder, check=True, capture_output=True, timeout=120)
        print("Phone page updated.")
    except (OSError, subprocess.SubprocessError) as err:
        print(f"Phone page NOT updated: {err}")


def settings():
    """config.toml, with this computer's own config.local.toml laid over it."""
    cfg = tomllib.loads(_text(ROOT / "config.toml"))
    # Personal overrides (same layout, only the lines you want to change). Never published: it is in .gitignore.
    for key, value in tomllib.loads(_text(ROOT / "config.local.toml")).items():
        cfg[key] = {**cfg.get(key, {}), **value} if isinstance(value, dict) else value
    return cfg


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--sample", action="store_true", help="use made-up demo data instead of your device")
    args.add_argument("--once", action="store_true", help="check once and stop, without waiting for data")
    args.add_argument("--no-open", action="store_true", help="don't open the dashboard in the browser")
    args.add_argument("--reply", nargs="?", const="clipboard", metavar="FILE",
                      help="apply the AI coach's reply, from a file or (with no file named) from the clipboard")
    args = args.parse_args()

    cfg = settings()
    if args.sample:
        cfg["ai"]["mode"] = "off"  # the demo shows the rules only: it never calls an AI or touches the clipboard
    reply = None
    if args.reply:
        try:
            reply = coach.paste() if args.reply == "clipboard" else _text(Path(args.reply))
        except Exception:  # an empty clipboard, or one holding a picture
            reply = ""
        if not reply.strip():
            raise SystemExit("Nothing to apply: copy the AI's whole reply first, then run this again.")
    name = "sample" if args.sample else cfg["source"]
    source = importlib.import_module(f"app.sources.{name}")
    cfg["load"] = getattr(source, "LOAD", "Strain")  # what this device's daily training-load number is called
    cfg["device"] = getattr(source, "NAME", "Sample data")
    db = store.connect(ROOT / "data" / f"{name}.db")
    page, wait = ROOT / "data" / "dashboard.html", cfg["morning"]
    if store.last_date(db) is None:
        print("First run: downloading your full history. This can take a few minutes.")
    started, opened, published = time.monotonic(), False, None
    while True:
        waited, warnings = (time.monotonic() - started) / 60, []
        try:
            data = source.fetch(store.last_date(db))
            store.save(db, data)
            warnings += data.get("warnings", [])  # a plug-in can say which part of the data it couldn't get
        except Exception as err:  # offline or device API down: still show the plan from stored data
            warnings.append(f"Couldn't get new data from {name}: {err}")
        late = waited >= wait["mark_unadjusted_after_minutes"]
        c = build(db, cfg, date.today().isoformat(), "unadjusted" if late else "waiting", warnings, reply)
        page.write_text(dashboard.render(c), encoding="utf-8")
        if not opened and not args.no_open:
            webbrowser.open(page.as_uri())
            opened = True
        if c["status"] != "waiting" and c["status"] != published:
            publish(cfg, dashboard.phone(c))
            published = c["status"]
        print(f"{c['now']}: {c['status']}" + "".join(f"\n  note: {w}" for w in c["warnings"]))
        if c["status"] == "adjusted" or args.once or args.reply or waited > wait["give_up_after_hours"] * 60:
            break
        time.sleep(wait["check_every_seconds"])
    if args.reply:
        print(f"Coach plan applied: {c['session']['name'] if c['session'] else 'Rest day'}." if c["rules"]
              else "Coach plan NOT applied - see the note above.")
    print(f"Dashboard: {page}")


if __name__ == "__main__":
    main()
