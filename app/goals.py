"""Reads goal files (Markdown or Excel, same columns) from the goals folder and measures progress."""

# Metric names you can use in a goal file -> where the number comes from.
AUTO = {"weight": "weight", "resting heart rate": "rhr", "hrv": "hrv", "sleep hours": "sleep_h", "recovery": "recovery"}


def _rows(path):
    if path.suffix == ".xlsx":
        import openpyxl  # loaded only for Excel files, so the demo runs before Setup has installed it
        rows = [[c for c in r] for r in openpyxl.load_workbook(path, data_only=True).worksheets[0].iter_rows(values_only=True)]
    else:
        lines = [l.strip() for l in path.read_text(encoding="utf-8").splitlines() if l.strip().startswith("|")]
        rows = [[c.strip() for c in l.strip("|").split("|")] for l in lines if not set(l) <= set("|-: ")]
    head = next((i for i, r in enumerate(rows) if {"goal", "metric"} <= {str(c or "").strip().lower() for c in r}), None)
    if head is None:
        return []  # not a goals table (a note, a read-me): ignore it
    keys = [str(c or "").strip().lower() for c in rows[head]]
    return [dict(zip(keys, r)) for r in rows[head + 1:] if r and r[0]]


def _num(v):
    try:
        return float(str(v).strip())
    except ValueError:
        return None


def load(folder, hist, workouts_last_7):
    """-> [{goal, type, horizon, metric, start, current, target, by, pct, notes}], in file order (most important
    first); pct is None when the numbers can't be read."""
    out = []
    for f in sorted(folder.glob("*")):
        if f.suffix not in (".md", ".xlsx") or f.name.startswith("~$"):
            continue
        try:
            rows = _rows(f)
        except Exception as err:  # a bad file must not stop the morning run
            out.append({"goal": f"Couldn't read {f.name}: {err}", "pct": None})
            continue
        for r in rows:
            metric = str(r.get("metric") or "").strip().lower()
            if not metric:
                continue  # a line of notes under the table, not a goal
            start, target, current = _num(r.get("start")), _num(r.get("target")), _num(r.get("current"))
            if metric == "workouts per week":
                current = workouts_last_7
            elif metric in AUTO:
                vals = [d[AUTO[metric]] for d in hist if d.get(AUTO[metric]) is not None]
                # weight is whatever was last typed into the device app; the rest use a 7-day average
                current = (vals[-1] if metric == "weight" else sum(vals[-7:]) / len(vals[-7:])) if vals else None
            pct = None
            if None not in (start, target, current) and target != start:
                pct = max(0.0, min(1.0, (current - start) / (target - start)))
            out.append({"goal": str(r["goal"]), "current": current, "target": target, "start": start, "metric": metric,
                        "by": str(r.get("target date") or "")[:10], "pct": pct, "notes": str(r.get("notes") or ""),
                        # event = happens on a date; personal = ongoing. current = this block; long-term = direction.
                        "type": str(r.get("type") or "").strip().lower(), "horizon": str(r.get("horizon") or "").strip().lower()})
    return out
