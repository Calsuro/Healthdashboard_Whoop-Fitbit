"""Builds the dashboard (one self-contained HTML file) and the phone page (Markdown, readable in the
GitHub mobile app).

The dashboard's look and behaviour live in dashboard.html next to this file. That page never changes from
day to day: everything it shows comes from one DATA object, which data() below fills in each morning."""
import base64
import json
import re
from datetime import date
from pathlib import Path

from app.engine import baseline

STATUS = {
    "adjusted": "Adjusted to this morning's recovery data.",
    "waiting": "Waiting for last night's data. Showing the planned session; this page refreshes itself.",
    "unadjusted": "NOT YET ADJUSTED: your device hasn't synced. This is the planned session; "
                  "it will update when data arrives.",
}
METRICS = ("recovery", "hrv", "rhr", "resp", "sleep_h", "deep_h", "strain", "weight")


def _n(v, digits=0, unit=""):
    return "-" if v is None else f"{v:.{digits}f}{unit}"


def _day(iso, fmt="%a %d %b"):
    return date.fromisoformat(iso).strftime(fmt)


THEMES = ("night", "midnight", "day", "sand")
PICTURES = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".webp": "webp"}
PICTURE_LIMIT = 4_000_000  # bytes: the picture is packed into the page, which is rewritten every minute while it waits for data


def look(cfg, warnings, root=Path(__file__).resolve().parent.parent):
    """The [look] settings, checked. A background picture is packed into the page so the dashboard stays one file."""
    theme, accent, image = str(cfg.get("theme") or "night").lower(), str(cfg.get("accent") or ""), None
    if theme not in THEMES:
        warnings.append(f'The look "{theme}" isn\'t one of: {", ".join(THEMES)}. Showing night.')
        theme = "night"
    if accent and not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
        warnings.append(f'The highlight colour "{accent}" isn\'t a colour code like #6B93FF, so the look\'s own colour is used.')
        accent = ""
    if cfg.get("picture"):
        path = root / str(cfg["picture"])
        if not path.is_file() or path.suffix.lower() not in PICTURES:
            warnings.append(f"The background picture {cfg['picture']} wasn't found, or isn't a JPG, PNG or WebP file.")
        elif path.stat().st_size > PICTURE_LIMIT:
            warnings.append(f"The background picture is over {PICTURE_LIMIT // 1_000_000} MB, so it is left out. Save a smaller copy.")
        else:
            image = f"data:image/{PICTURES[path.suffix.lower()]};base64,{base64.b64encode(path.read_bytes()).decode()}"
    return {"theme": theme, "accent": accent, "image": image}


def data(c):
    """Everything the page shows, as one object."""
    hist = c["hist"]
    seen = [d["date"] for d in hist if d.get("hrv") is not None or d.get("recovery") is not None]
    return {
        "today": c["today"], "pulled": c["now"], "status": c["status"], "statusText": STATUS[c["status"]],
        "warnings": c["warnings"], "device": c.get("device", "your device"), "load": c.get("load", "Strain"),
        "initials": c.get("initials") or "RD", "ai": c.get("ai", {}), "look": c.get("look") or {"theme": "night"},
        "score": c["score"], "tier": c["tier"], "kind": c["kind"], "own": c.get("own"), "ownDay": c.get("own_day"), "ownDecides": bool(c.get("own_decides")),
        "zones": {k: c["zones"][k] for k in ("full", "reduced", "light")},
        "reasons": c["reasons"], "session": c["session"], "dayStatus": c["day_status"],
        "rules": c["rules"], "aiNote": c["ai_note"], "aiWeek": c["ai_week"],
        "row": c["row"], "usual": {k: baseline(c["usual"], k) for k in ("hrv", "rhr", "resp", "sleep_h", "strain")},
        "days": hist[-120:], "weights": [[d["date"], d["weight"]] for d in hist if d.get("weight")][-180:],
        "week": c["week"], "dropped": c["dropped"], "block": c["block"], "calendar": c.get("calendar", {}),
        "next": c.get("next"), "goals": c["goals"], "workouts": c.get("workouts", []), "plans": c.get("plans", {}),
        "notes": c["notes"], "pattern": c.get("pattern", []), "why": c.get("why", []), "profile": c.get("profile_heads", []),
        "cover": {"days": len(hist), "first": hist[0]["date"] if hist else None, "last": seen[-1] if seen else None,
                  "counts": {k: sum(d.get(k) is not None for d in hist) for k in METRICS}},
    }


def render(c):
    page = (Path(__file__).parent / "dashboard.html").read_text(encoding="utf-8")
    # "</" is escaped so no text in the data (a coach note, a workout name) can end the script block early.
    return page.replace("/*DATA*/null", json.dumps(data(c), default=str).replace("</", "<\\/"))


def phone(c):
    """Today's readout as Markdown, for a private GitHub repo read in the GitHub mobile app."""
    s, row = c["session"], c["row"]
    out = [f"# {_day(c['today'], '%A %d %B')}", "", f"**{STATUS[c['status']]}**", ""]
    out += [f"> {w}\n" for w in c["warnings"]]
    if not s:
        out += ["## Rest day", "", "A full day off." if c.get("rules") else f"Nothing to do today in {c['block']['name']}."]
    else:
        out += [f"## {s['name']} ({c['tier'] if c['kind'] == 'train' else 'rehab'} day)", ""]
        if s.get("replaces"):
            out += [f"Replaces {s['replaces']}, which moves to your next training day this week.", ""]
        if c["day_status"] == "moved":
            out += ["This session moved here from another day this week.", ""]
        out += ["| Exercise | Sets | Reps | Load |", "|---|---|---|---|"]
        for x in s["exercises"]:
            was = "; ".join(f"{k} was {v}" for k, v in x["changed"].items())
            cells = [f"{x.get('exercise') or ''}{f' ({was})' if was else ''}", x.get("sets"), x.get("reps"), x.get("load")]
            out.append("| " + " | ".join(str(v if v is not None else "").replace("|", "/") for v in cells) + " |")
    out += ["", "### Why", ""] + [f"- {r}" for r in c["reasons"]]
    if c.get("rules"):
        out += ["", "### Coach note (AI)", "", c["ai_note"], "", f"Rest of the week: {c['ai_week']}", "",
                f"The rules alone would have prescribed {c['rules']}."]
    out += ["", "### This morning", "",
            (f"- Readiness {_n(c['score'], 0)} (device recovery {c['own']:.0f}%)" if c.get("own_decides") else
             f"- Recovery {_n(c['score'], 0, '%')}{'' if c.get('own') is None else ' (own score %.0f)' % c['own']}") +
            f", HRV {_n(row.get('hrv'), 0, ' ms')}, resting HR {_n(row.get('rhr'), 0, ' bpm')}",
            f"- Sleep {_n(row.get('sleep_h'), 1, ' h')} (deep {_n(row.get('deep_h'), 1)}, REM {_n(row.get('rem_h'), 1)}), "
            f"respiratory rate {_n(row.get('resp'), 1)}",
            "", "### This week", ""]
    out += [f"- {_day(d)}: {name} ({status}){' **today**' if d == c['today'] else ''}" for d, name, status in c["week"]]
    out += [f"- Dropped: {n}" for n in c["dropped"]]
    goals = [g for g in c["goals"] if g["pct"] is not None]
    if goals:
        out += ["", "### Goals", ""] + [f"- {g['goal']}: {g['pct']:.0%} of the way" for g in goals]
    return "\n".join(out + ["", f"_Updated {c['now']}. A training aid, not medical advice._", ""])
