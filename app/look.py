"""Choose how the dashboard looks: a ready-made look, a highlight colour, and optionally your own background picture.
Run:  python -m app.look      Setup runs it with --offer, which lets you skip.
The answers go into config.local.toml under [look]. docs/dashboard-look.md explains each one."""
import re
import shutil
import sys
import tomllib
import webbrowser
from datetime import date
from pathlib import Path

from app import dashboard, run, store
from app.priorities import LOCAL, upsert, yes
from app.run import ROOT

LAUNCHER = "Choose Dashboard Look (optional).bat"
LOOKS = {"night": "dark grey, blue highlight (the standard look)", "midnight": "dark blue, mint highlight",
         "day": "light and clean, blue highlight", "sand": "warm light paper, terracotta highlight"}
COLOURS = {"blue": "#6B93FF", "green": "#3DBE8B", "orange": "#FF8A4C", "pink": "#FF6FA5", "purple": "#A98BFF", "yellow": "#F2C94C"}


def choose(question, options, current):
    """A numbered menu. -> the chosen name; Enter keeps `current`."""
    names = list(options)
    for i, name in enumerate(names, 1):
        print(f"   {i}  {name:<9} {options[name]}")
    while True:
        answer = input(f"{question} (1-{len(names)}, Enter = {current}): ").strip().lower()
        if not answer:
            return current
        if answer in names or answer.isdigit() and 1 <= int(answer) <= len(names):
            return answer if answer in names else names[int(answer) - 1]
        print(f"  Please type a number from 1 to {len(names)}.")


def colour(current, has_picture):
    auto = "taken from your picture" if has_picture else "the look's own colour"
    print(f"   0  auto      {auto}")
    for i, (name, code) in enumerate(COLOURS.items(), 1):
        print(f"   {i}  {name:<9} {code}")
    while True:
        answer = input(f"3. Highlight colour? A number, or a colour code like #FF8A4C (Enter = {current or 'auto'}): ").strip()
        if not answer:
            return current
        if answer in ("0", "auto"):
            return ""
        if answer.isdigit() and 1 <= int(answer) <= len(COLOURS):
            return list(COLOURS.values())[int(answer) - 1]
        if re.fullmatch(r"#?[0-9a-fA-F]{6}", answer):
            return "#" + answer.lstrip("#").upper()
        print("  Please type a number from the list, or a colour code: # followed by six characters, 0-9 and A-F.")


def picture(current):
    """-> the picture's path inside this folder, or "" for none. A chosen file is copied in, so the original can move."""
    print("   Drag a picture file into this window and press Enter. JPG, PNG or WebP, under "
          f"{dashboard.PICTURE_LIMIT // 1_000_000} MB.\n   A wide photo that is not too busy works best.")
    while True:
        answer = input(f"2. Your own background picture? (Enter = {'keep the one you have, none = remove it' if current else 'no picture'}): ").strip().strip('"\'')
        if not answer:
            return current
        if answer.lower() == "none":
            return ""
        source = Path(answer).expanduser()
        if not source.is_file() or source.suffix.lower() not in dashboard.PICTURES:
            print("  That isn't a JPG, PNG or WebP file I can find. Try dragging the file in again.")
        elif source.stat().st_size > dashboard.PICTURE_LIMIT:
            print(f"  That file is over {dashboard.PICTURE_LIMIT // 1_000_000} MB. Save a smaller copy (about 2000 pixels wide is plenty) and try again.")
        else:
            target = ROOT / "profile" / f"dashboard-background{source.suffix.lower()}"  # the profile folder is never published
            if source.resolve() != target.resolve():
                target.parent.mkdir(exist_ok=True)
                shutil.copyfile(source, target)
            return target.relative_to(ROOT).as_posix()


def preview():
    """The chosen look on made-up data, written next to the real dashboard without replacing it."""
    from app.sources import sample
    cfg = run.settings()
    cfg["ai"]["mode"], cfg["device"], cfg["load"] = "off", "Sample data", "Strain"
    (ROOT / "data").mkdir(exist_ok=True)
    db = store.connect(ROOT / "data" / "sample.db")
    store.save(db, sample.fetch(store.last_date(db)))
    page = ROOT / "data" / "look-preview.html"
    page.write_text(dashboard.render(run.build(db, cfg, date.today().isoformat(), "waiting", [])), encoding="utf-8")
    db.close()
    return page


def main(offer=False):
    text = LOCAL.read_text(encoding="utf-8") if LOCAL.exists() else \
        "# Personal settings for this computer. They override config.toml and are never published.\n"
    if offer and "look" in tomllib.loads(text):  # Setup run again: don't ask twice
        print(f"\nYour dashboard look is already chosen. To change it, double-click '{LAUNCHER}'.")
        return
    print("\nDASHBOARD LOOK (optional)\n\nPick how your dashboard looks: one of four ready-made looks, a highlight colour,\n"
          "and, if you like, your own picture as the background.\n")
    if offer and not yes("Choose a look now? Three short questions. Without them you get the standard dark look", False):
        print(f"\nSkipped. To do it later, double-click '{LAUNCHER}'.")
        return
    now = {"theme": "night", "accent": "", "picture": "", **run.settings().get("look", {})}
    print()
    look = {"theme": choose("1. Which look?", LOOKS, now["theme"] if now["theme"] in LOOKS else "night")}
    print()
    look["picture"] = picture(now["picture"])  # asked before the colour, because a picture can supply the colour
    print()
    look["accent"] = colour(now["accent"], bool(look["picture"]))
    text = upsert(text, "look", look)
    if tomllib.loads(text)["look"] != look:
        raise SystemExit("\nCouldn't update config.local.toml safely, so nothing was changed. See docs/dashboard-look.md to set it by hand.")
    LOCAL.write_text(text, encoding="utf-8")
    print(f"\nSaved. Your dashboard uses this look from its next run. To change it, double-click '{LAUNCHER}' again.")
    if yes("Open a preview now, with made-up data?", True):
        webbrowser.open(preview().as_uri())


if __name__ == "__main__":
    try:
        main("--offer" in sys.argv)
    except (EOFError, KeyboardInterrupt):
        print("\nStopped.")
