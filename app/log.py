"""Optional post-workout entry: how hard today felt, and a note. Skip it whenever you like;
nothing else depends on it. It shows in the dashboard's 'Last 14 days' table."""
from datetime import date

from app import store
from app.run import ROOT, settings


def main():
    source = settings()["source"]  # config.toml with your own config.local.toml over it, as the morning run reads it
    effort = input("How hard was today's session, 1 to 10? (Enter to skip) ").strip()
    note = input("Any note? (Enter to skip) ").strip()
    if not effort and not note:
        return
    db = store.connect(ROOT / "data" / f"{source}.db")
    db.execute("INSERT OR REPLACE INTO notes VALUES (?, ?, ?)",
               [date.today().isoformat(), int(effort) if effort.isdigit() else None, note])
    db.commit()
    print("Saved.")


if __name__ == "__main__":
    main()
