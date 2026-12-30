"""Made-up data, so the dashboard can be tried (and tested) without a device or an account."""
import os
import random
from datetime import date, timedelta

TRAINING_WEEKDAYS = {0, 1, 3, 4, 5}  # matches the example block: Mon Tue Thu Fri Sat


def fetch(since):
    rng, today = random.Random(7), date.today()
    past = [today - timedelta(days=n) for n in range(60, 0, -1)]
    # Skip the most recent training day so the demo shows a missed session being moved.
    skipped = next((d for d in reversed(past) if d.weekday() in TRAINING_WEEKDAYS), None)
    days, workouts = [], []
    for d in past + [today]:
        trained = d.weekday() in TRAINING_WEEKDAYS and d not in (skipped, today)
        sleep = rng.gauss(7.2, 0.7)
        days.append({
            "date": d.isoformat(), "recovery": max(5, min(99, rng.gauss(62, 18))), "hrv": rng.gauss(64, 8),
            "rhr": rng.gauss(52, 2.5), "resp": rng.gauss(14.8, 0.3), "sleep_h": sleep, "need_h": 8.1,
            "deep_h": sleep * 0.2, "rem_h": sleep * 0.23,
            "strain": rng.gauss(14, 2) if trained else rng.gauss(7, 1.5), "weight": 82.0 - 0.02 * len(days),
        })
        if trained:
            workouts.append({"id": f"sample-{d}", "date": d.isoformat(), "sport": "weightlifting",
                             "strain": rng.gauss(11, 2), "minutes": 65})
    # Today: a below-par morning, so the demo shows an adjusted session.
    days[-1].update(recovery=58, hrv=55, rhr=56, sleep_h=5.7, deep_h=1.0, rem_h=1.2, strain=None)
    if os.environ.get("SAMPLE_PENDING"):  # test hook: pretend last night hasn't been scored yet
        days[-1] = {"date": today.isoformat()}
    return {"days": days, "workouts": workouts}
