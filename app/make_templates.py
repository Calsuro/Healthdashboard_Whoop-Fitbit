"""Writes the example files in templates/. Run:  python -m app.make_templates"""
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Font

from app.run import ROOT

SESSIONS = [  # Week, Day, Session, Priority, Exercise, Sets, Reps, Load, Swap, Notes
    ("all", "Mon", "Lower strength", 1, "Back squat", 5, "5", "100 kg", "Goblet squat", "Swap is used on light days"),
    ("all", "Mon", "Lower strength", 1, "Romanian deadlift", 3, "8", "80 kg", "Hip bridge", None),
    ("all", "Mon", "Lower strength", 1, "Walking lunge", 3, "10 each", "20 kg", "Bodyweight split squat", None),
    ("all", "Mon", "Lower strength", 1, "Plank", 3, "45 s", None, None, None),
    ("all", "Tue", "Upper push", 2, "Bench press", 5, "5", "80 kg", "Push-up", None),
    ("all", "Tue", "Upper push", 2, "Overhead press", 4, "6", "50 kg", "Landmine press", None),
    ("all", "Tue", "Upper push", 2, "Dips", 3, "10", "bodyweight", "Bench dip", None),
    ("all", "Thu", "Lower power", 2, "Deadlift", 4, "3", "140 kg", "Kettlebell swing", None),
    ("all", "Thu", "Lower power", 2, "Box jump", 4, "5", None, "Step-up", None),
    ("all", "Thu", "Lower power", 2, "Front squat", 3, "6", "RPE 7", "Goblet squat", "Loads can be kg, lb, % or RPE"),
    ("all", "Fri", "Upper pull", 3, "Pull-up", 5, "6", "bodyweight", "Lat pulldown", None),
    ("all", "Fri", "Upper pull", 3, "Barbell row", 4, "8", "70 kg", "Chest-supported row", None),
    ("all", "Fri", "Upper pull", 3, "Face pull", 3, "15", "20 kg", None, None),
    ("all", "Sat", "Conditioning", 4, "Row intervals", 6, "500 m", "RPE 8", "Easy bike", "Highest priority number drops first"),
    (4, "Sat", "Conditioning", 4, "Farmer carry", 4, "40 m", "30 kg", None, "Week 4 only: a number in Week limits a row to that week"),
]
REHAB = [  # Exercise, Sets, Reps, Notes
    ("Easy walk or bike", 1, "15 min", "Conversational pace"),
    ("Cat-cow", 2, "10", None),
    ("World's greatest stretch", 2, "5 each side", None),
    ("90/90 hip switches", 2, "8 each side", None),
    ("Thoracic rotations", 2, "8 each side", None),
    ("Dead hang", 3, "30 s", None),
]
GOALS = [  # Goal, Type, Horizon, Metric, Start, Target, Target date, Current, Notes
    ("Finish Hyrox in under 90 minutes", "event", "current", "manual", 105, 90, "2027-04-18", 105, "Open singles. Time in minutes"),
    ("Lose fat: 82 kg down to 76 kg", "personal", "current", "weight", 82, 76, "2027-06-30", None, "Carries on after the Hyrox"),
    ("Resting heart rate of 50", "personal", "long-term", "resting heart rate", 56, 50, "2027-12-31", None, None),
    ("Back squat 140 kg", "personal", "long-term", "manual", 100, 140, "2028-06-30", 105, "Keep ticking over before the race"),
]


def _sheet(wb, title, head, rows, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    ws.append(head)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for r in rows:
        ws.append(r)
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = max(12, max(len(str(c.value or "")) for c in col) + 2)
    return ws


def main():
    out = ROOT / "templates"
    out.mkdir(exist_ok=True)
    wb = Workbook()
    ws = _sheet(wb, "Block", ["Block name", "Example strength block"], [["Start date", date(2026, 11, 30)], ["Weeks", 4]], first=True)
    ws["A1"].font = ws["B1"].font = Font(bold=False)
    _sheet(wb, "Sessions", ["Week", "Day", "Session", "Priority", "Exercise", "Sets", "Reps", "Load", "Swap", "Notes"], SESSIONS)
    _sheet(wb, "Rehab", ["Exercise", "Sets", "Reps", "Notes"], REHAB)
    wb.save(out / "workout-template.xlsx")

    wb = Workbook()
    _sheet(wb, "Goals", ["Goal", "Type", "Horizon", "Metric", "Start", "Target", "Target date", "Current", "Notes"], GOALS, first=True)
    wb.save(out / "goals-template.xlsx")
    print(f"Templates written to {out}")


if __name__ == "__main__":
    main()
