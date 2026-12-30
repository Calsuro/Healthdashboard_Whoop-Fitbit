"""Local SQLite store. One row per day in a device-neutral format, so any device plug-in can fill it."""
import sqlite3

# The common format every device plug-in maps into. All optional; hours for sleep, ms for HRV.
DAY_FIELDS = ["recovery", "hrv", "rhr", "resp", "sleep_h", "need_h", "deep_h", "rem_h", "strain", "weight"]


def connect(path):
    path.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    cols = ", ".join(f"{f} REAL" for f in DAY_FIELDS)
    db.executescript(f"""
        CREATE TABLE IF NOT EXISTS days (date TEXT PRIMARY KEY, {cols});
        CREATE TABLE IF NOT EXISTS workouts (id TEXT PRIMARY KEY, date TEXT, sport TEXT, strain REAL, minutes REAL);
        CREATE TABLE IF NOT EXISTS plans (date TEXT PRIMARY KEY, tier TEXT, session TEXT, ai TEXT);
        CREATE TABLE IF NOT EXISTS notes (date TEXT PRIMARY KEY, effort INTEGER, note TEXT);
    """)
    return db


def save(db, data):
    """Upsert what a plug-in returned. A missing value never overwrites a stored one."""
    keep = ", ".join(f"{f}=COALESCE(excluded.{f}, {f})" for f in DAY_FIELDS)
    for d in data.get("days", []):
        db.execute(
            f"INSERT INTO days (date, {', '.join(DAY_FIELDS)}) VALUES (?{', ?' * len(DAY_FIELDS)}) "
            f"ON CONFLICT(date) DO UPDATE SET {keep}",
            [d["date"], *(d.get(f) for f in DAY_FIELDS)],
        )
    for w in data.get("workouts", []):
        db.execute("INSERT OR REPLACE INTO workouts VALUES (?, ?, ?, ?, ?)",
                   [w["id"], w["date"], w.get("sport"), w.get("strain"), w.get("minutes")])
    db.commit()


def history(db, today):
    """All stored days up to today, oldest first, as plain dicts."""
    return [dict(r) for r in db.execute("SELECT * FROM days WHERE date <= ? ORDER BY date", [today])]


def last_date(db):
    return db.execute("SELECT MAX(date) FROM days").fetchone()[0]
