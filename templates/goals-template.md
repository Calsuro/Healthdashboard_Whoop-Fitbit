# My goals

Copy this file into the `goals` folder and edit the table. One row per goal, **most important first**: when two goals pull in different directions, the coach favours the one higher up.

| Goal | Type | Horizon | Metric | Start | Target | Target date | Current | Notes |
|---|---|---|---|---|---|---|---|---|
| Finish Hyrox in under 90 minutes | event | current | manual | 105 | 90 | 2027-04-18 | 105 | Open singles. Time in minutes |
| Lose fat: 82 kg down to 76 kg | personal | current | weight | 82 | 76 | 2027-06-30 | | Carries on after the Hyrox |
| Resting heart rate of 50 | personal | long-term | resting heart rate | 56 | 50 | 2027-12-31 | | |
| Back squat 140 kg | personal | long-term | manual | 100 | 140 | 2028-06-30 | 105 | Keep ticking over, don't chase it before the race |

## How to fill it in

- **Goal**: any words you like. Put the unit here ("in minutes", "kg").
- **Type**: `event` or `personal`.
  - `event`: something that happens on a date, such as a race or a competition. The date goes in **Target date**. Once the date has passed the goal is finished and the coach stops training for it.
  - `personal`: something about you, such as fat loss or a lift. It stays until you delete the row, whatever events come and go.
- **Horizon**: `current` or `long-term`.
  - `current`: what this training block is for. The coach shapes each day around these.
  - `long-term`: the direction you're heading in. The coach protects it (it won't trade it away) but doesn't push it day to day.
- **Metric**: where the progress number comes from. Use one of:
  - `weight`, `resting heart rate`, `hrv`, `sleep hours`, `recovery`, `workouts per week`: read from your device automatically. Leave **Current** empty.
  - `manual`: anything the device doesn't know, such as a lift or a race time. Type the latest number into **Current** whenever it changes.
- **Start** and **Target**: numbers only, no units.
- **Target date**: YYYY-MM-DD. Needed for an event; optional otherwise.
- **Notes**: optional. Anything the coach should know about this goal.

Progress is how far Current has moved from Start towards Target. It works in either direction, so a target below the start (losing weight, a faster time) is fine.

## Example: an event goal and a personal goal together

Hyrox training and fat loss can run side by side. The Hyrox row is an `event`: it ends on race day. The fat-loss row is `personal`: it is still there the day after the race, and stays while you train for whatever comes next. When the race is done, add a row for the next event and leave the fat-loss row alone.
