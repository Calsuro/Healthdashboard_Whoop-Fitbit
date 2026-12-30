"""Reads workout blocks from Excel or Markdown files. The files are only ever read, never written."""
from datetime import date, datetime, timedelta

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def _table(rows):
    """Rows -> list of dicts keyed by lower-case header, so column order doesn't matter."""
    head = [str(h or "").strip().lower() for h in (rows[0] if rows else [])]
    return [dict(zip(head, r)) for r in rows[1:] if any(c is not None for c in r)]


def _markdown(path):
    """Markdown block file -> {heading: rows}: the same three tables as the Excel sheets, one under each heading."""
    tables, name = {}, ""
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("#"):
            name = line.lstrip("#").strip().lower()
        elif line.startswith("|") and not set(line) <= set("|-: "):
            cells = [c.strip() for c in line.strip("|").split("|")]
            tables.setdefault(name, []).append([int(c) if c.isdigit() else c or None for c in cells])
    return tables


def read_block(path):
    if path.suffix == ".md":
        t = _markdown(path)
    else:
        import openpyxl  # loaded only for Excel files, so the demo runs before Setup has installed it
        t = {ws.title.strip().lower(): [list(r) for r in ws.iter_rows(values_only=True)]
             for ws in openpyxl.load_workbook(path, data_only=True)}
    for sheet in ("block", "sessions"):
        if sheet not in t:
            raise ValueError(f"it has no '{sheet.title()}' table - start from templates/workout-template")
    info = {str(r[0]).strip().lower(): r[1] for r in t["block"] if r and r[0] and len(r) > 1}
    start = info.get("start date")
    if isinstance(start, datetime):
        start = start.date()
    elif not isinstance(start, date):
        start = date.fromisoformat(str(start).strip())  # raises a clear error if it isn't a date
    rows = [r for r in _table(t["sessions"]) if r.get("exercise")]
    for r in rows:
        if str(r.get("day") or "").strip().lower()[:3] not in DAYS:
            raise ValueError(f"the Day for '{r['exercise']}' should be Mon, Tue, Wed, Thu, Fri, Sat or Sun")
    return {
        "name": str(info.get("block name") or path.stem), "start": start, "weeks": max(1, int(info.get("weeks") or 1)),
        "rows": rows, "rehab": [r for r in _table(t.get("rehab", [])) if r.get("exercise")],
        "file": path.name, "mtime": path.stat().st_mtime,
    }


def load_block(folder, template, today):
    """Pick the block that covers today (the most recently saved if several do)."""
    blocks, warnings = [], []
    for f in sorted(folder.glob("*")):
        if f.suffix not in (".xlsx", ".md") or f.name.startswith("~$"):  # ~$ = Excel's lock file while it's open
            continue
        try:
            blocks.append(read_block(f))
        except Exception as err:  # a bad file must not stop the morning run
            warnings.append(f"Couldn't read {f.name}: {err}")
    covering = [b for b in blocks if b["start"] <= today < b["start"] + timedelta(weeks=b["weeks"])]
    if covering:
        block = max(covering, key=lambda b: b["mtime"])
    elif any(b["start"] <= today for b in blocks):
        block = max((b for b in blocks if b["start"] <= today), key=lambda b: b["mtime"])
        warnings.append(f"No workout file covers today, so '{block['name']}' ({block['file']}) is being repeated.")
    elif blocks:
        block = min(blocks, key=lambda b: b["start"])
        warnings.append(f"'{block['name']}' starts on {block['start']:%a %d %b}. Nothing is planned until then.")
    else:
        block = read_block(template)
        warnings.append("No workout files in the workouts folder yet - showing the example block.")
    return block, warnings


def week_sessions(block, today):
    """-> (week number, {iso date: session}) for the block week containing today."""
    index = (today - block["start"]).days // 7
    if index < 0:
        return 0, {}  # the block hasn't started yet
    week = index % block["weeks"] + 1  # past the end of the block, its weeks repeat
    week_start = block["start"] + timedelta(weeks=index)
    sessions = {}
    for r in block["rows"]:
        wk = str(r.get("week") or "all").strip().lower()
        if wk != "all" and int(float(wk)) != week:
            continue
        offset = (DAYS.index(str(r["day"]).strip().lower()[:3]) - week_start.weekday()) % 7
        day = (week_start + timedelta(days=offset)).isoformat()
        s = sessions.setdefault(day, {"name": str(r.get("session") or "Session"),
                                      "priority": int(r.get("priority") or 1), "exercises": []})
        s["exercises"].append({k: r.get(k) for k in ("exercise", "sets", "reps", "load", "swap", "notes")})
    return week, dict(sorted(sessions.items()))
