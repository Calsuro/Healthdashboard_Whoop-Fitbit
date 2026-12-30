# Building a training block for the recovery dashboard

This is a brief for an AI assistant. Give it this whole file together with the person's goals file and profile file, and ask it to build their next training block.

## What you are making

One Markdown file holding one training block (usually 3 to 6 weeks). The person saves it in the `workouts` folder of their recovery dashboard. Every morning the dashboard reads the block, reads their recovery data from a wearable, and decides what they do that day. You write the plan; the dashboard and its AI coach handle the day-to-day adjusting.

That split matters for how you write. Write the block for a normal, well-recovered week. Don't build in "if tired, do less" options: the dashboard does that. What it needs from you is a clear plan, an honest ranking of which sessions matter most, and an easier alternative for each demanding exercise.

## What the dashboard does with your file

Knowing this explains every format rule below.

- **It can only reduce.** On a below-par morning it cuts sets, lowers loads, swaps exercises for the easier alternative you supplied, or replaces the day with the rehab session. It never adds sets or load above what you wrote. So write the full session you want on a good day.
- **It moves sessions around inside a week.** A missed session slides to the next training day. The coach can also put a session on a day you left free, and decides where rest days fall, following the weekly pattern in the person's profile. Nothing ever moves between weeks.
- **It drops the least important session** when a week runs out of days. Your Priority column decides which.
- **It scales numbers it can read.** Sets must be whole numbers. Loads are scaled only when they start with a number and a unit, or are an RPE.

## Before you write: what to ask

Read the goals file and profile file first, then ask only for what is missing:

1. The start date (a Monday is simplest) and how many weeks.
2. Which days they can train and for how long, and the weekly pattern in their profile (rest days per week, longest run of training days, days they never train).
3. Current numbers for the main lifts and runs, so loads are real. If they don't know, use RPE instead of guessing a weight.
4. Equipment, and any exercise their injuries rule out.
5. Any date in the block that matters: a race, a test, travel.

## The file format

Three headings, each followed by one table. Use exactly these heading names and column names. The example at the end is a complete, valid file.

### `# Block`

A two-column table with three rows:

| Row | Value |
|---|---|
| Block name | A short name |
| Start date | The first day of week 1, as YYYY-MM-DD |
| Weeks | A whole number |

### `# Sessions`

One row per exercise, in the order the exercises are done.

| Column | What goes in it |
|---|---|
| Week | `all` if the row applies every week, or a single week number. To progress an exercise, give it one row per week (see Back squat in the example). |
| Day | `Mon`, `Tue`, `Wed`, `Thu`, `Fri`, `Sat` or `Sun`. |
| Session | The session's name, identical on every row of that session. Say what it is and how hard, for example `Lower strength (heavy)` or `Easy run (easy)`: the coach uses the name to space hard days apart. |
| Priority | A whole number, identical on every row of that session. 1 is the session that matters most for the main goal. Give every session in a week a different number. |
| Exercise | The exercise name. Keep the same name for the same exercise throughout. |
| Sets | A whole number. |
| Reps | Free text: `5`, `8-10`, `45 s`, `1 km`, `10 min`, `20 m`. |
| Load | See below. May be empty. |
| Swap | An easier exercise that trains the same movement, for low-recovery days. Leave empty if there isn't a sensible one. |
| Notes | Optional. Rest periods, tempo, cues. |

### `# Rehab`

The session done instead of training on a very low day, and on rehab days. Columns: `Exercise`, `Sets`, `Reps`, `Notes`. Keep it to 20 to 30 minutes of easy movement and mobility that suits the person's injuries. It must not be tiring.

### Rules that break the file if ignored

- **One session per day.** Two sessions on the same day are merged into one. If the person trains twice a day, write it as one session.
- **Every row needs Day, Session, Exercise.** Sets must be a whole number, not `3-4`.
- **Load must start with the number that should scale.** `100 kg`, `45 lb`, `80%` and `RPE 8` are scaled on reduced days. Write a pair of dumbbells as `16 kg each hand`, never `2 x 16 kg` (the 2 would be scaled). Words such as `bodyweight` or `easy` are left alone.
- **Put distance and time in Reps, effort in Load:** `4` sets of `1 km` at `RPE 7`.
- **Split long steady efforts into sets** where it makes sense: `4` sets of `10 min` rather than `1` set of `40 min`. The dashboard shortens a session by removing sets, and it cannot shorten a single set.
- **No `|` characters inside a cell,** and no merged or empty header cells.
- **Leave rest days out.** A day with no rows is a day off. Don't add "Rest" rows.
- **Weeks beyond the last one repeat the block,** so a block should end on a week that is safe to repeat (a deload week is ideal).

## How to programme it

These are the principles the dashboard's coach works from, with how solid the evidence is. Where the evidence is thin, prefer the simple option.

**Structure of the block**

- Plan the weeks so load builds and then eases: for example three building weeks and one lighter week. Periodised plans beat unvarying ones for strength. *Moderate.*
- A deload week keeps the same main lifts and the same loads but cuts sets, and drops accessories. There is no agreed formula for how often; every 4 to 6 weeks for about a week is common practice. *Weak: expert consensus.*
- Raise a load by 2 to 10% once the person can do one or two reps more than the target. Small steps. *Moderate.*
- Avoid week-to-week jumps in total work of more than about 30%. The "10% rule" has no support, but large jumps are where problems show up. *Weak.*

**Structure of the week**

- Give each hard session about 48 hours before the same muscles are trained hard again, and nearer 72 after heavy deadlifts or bench press. Hard intervals also need about 48 hours. Easy aerobic work can sit on any day. *Moderate.*
- Fit the person's weekly pattern: leave at least as many free days as their rest days per week, and don't schedule more training days in a row than their limit.
- Put the highest-priority session on a day that follows an easy day or a day off.

**Inside a session**

- The lift that matters most goes first. Strength improves most in whatever is trained first. *Moderate.*
- When strength and conditioning share a session, lift first, then run. Explosive work (jumps, sprints, Olympic lifts) suffers most from being combined with endurance work, so give it its own slot. *Moderate.*
- Weekly volume: around 10 or more hard sets per muscle group a week builds muscle better than 5 or fewer, with diminishing returns somewhere past 12 to 20. Strength needs fewer sets than size. Start at the low end for someone returning or dieting. *Moderate to strong.*
- Most sets should stop two to three reps short of failure. Training to failure adds recovery time without adding much strength. *Moderate.*
- Size each session to the time the profile says they have, warm-up included.

**By goal**

- **Hyrox and similar events.** Running is about 60% of race time, and aerobic fitness and weekly running volume predict finish time far better than strength. A typical week has two strength sessions, two runs (one threshold or interval, one easy) and one session that alternates running with stations. Give the run-and-stations session and the hard run the top priorities. *Weak: one small study plus coaching practice.*
- **Before an event:** taper over the last 8 to 14 days. Cut volume by 40 to 60%, keep intensity and the number of sessions, and keep the final two or three days light. Write the taper into the block's last weeks. *Moderate.*
- **Fat loss alongside training.** A calorie deficit blunts muscle gain but not strength. Keep loads heavy, keep volume moderate rather than high, and don't add conditioning to "burn more". *Moderate.*
- **Coming back after two or more weeks off:** start the first week at about half the usual volume and build back over three to four weeks. *Weak.*

**Injuries**

- Treat the limits in the profile as fixed. Don't programme anything it rules out, and choose Swaps that also respect it.
- Work around a problem area rather than dropping the whole movement pattern: change the exercise, the range or the load.

## Check before you hand it over

- Three headings (`# Block`, `# Sessions`, `# Rehab`), each with one table, column names exactly as above.
- Start date is a real date in YYYY-MM-DD; Weeks matches the highest week number used.
- Every session has one name, one day and one priority, and no two sessions share a day.
- Every exercise that changes week to week has a row for every week of the block (a week with no row means the exercise is missing that week).
- Sets are whole numbers; loads start with the number to scale.
- Demanding exercises have a Swap; the Rehab table respects the injuries.
- The week fits the person's rest days, longest training run and never-train days.
- The last week is safe to repeat.

Give the person the finished file as a single Markdown file, named with the start month and a short name, for example `2027-01-hyrox-base.md`, and tell them to save it in the `workouts` folder. Then give them a five-line summary of the block in plain words.

## Example file

```markdown
# Block

| Block name | Example hybrid block |
|---|---|
| Start date | 2027-01-04 |
| Weeks | 4 |

# Sessions

| Week | Day | Session | Priority | Exercise | Sets | Reps | Load | Swap | Notes |
|---|---|---|---|---|---|---|---|---|---|
| all | Mon | Lower strength (heavy) | 3 | Warm-up: bike and leg swings | 1 | 8 min | easy | | |
| 1 | Mon | Lower strength (heavy) | 3 | Back squat | 4 | 5 | 95 kg | Goblet squat | |
| 2 | Mon | Lower strength (heavy) | 3 | Back squat | 4 | 5 | 97.5 kg | Goblet squat | |
| 3 | Mon | Lower strength (heavy) | 3 | Back squat | 5 | 5 | 100 kg | Goblet squat | Top week |
| 4 | Mon | Lower strength (heavy) | 3 | Back squat | 2 | 5 | 95 kg | Goblet squat | Deload: same lift, fewer sets |
| all | Mon | Lower strength (heavy) | 3 | Romanian deadlift | 3 | 8 | 80 kg | Hip bridge | |
| all | Mon | Lower strength (heavy) | 3 | Walking lunge | 3 | 20 m | 16 kg each hand | Bodyweight lunge | |
| all | Mon | Lower strength (heavy) | 3 | Plank | 3 | 45 s | | | |
| all | Tue | Threshold run (hard) | 2 | Easy jog | 1 | 10 min | RPE 3 | | Warm-up |
| all | Tue | Threshold run (hard) | 2 | Run intervals | 4 | 1 km | RPE 7 | Easy run | 2 min walk between |
| all | Tue | Threshold run (hard) | 2 | Easy jog | 1 | 5 min | RPE 3 | | Cool-down |
| all | Thu | Upper strength | 4 | Bench press | 4 | 6 | 70 kg | Push-up | |
| all | Thu | Upper strength | 4 | Pull-up | 4 | 6 | bodyweight | Lat pulldown | |
| all | Thu | Upper strength | 4 | Overhead press | 3 | 8 | 40 kg | Landmine press | |
| all | Thu | Upper strength | 4 | Farmer carry | 4 | 40 m | 24 kg each hand | | |
| all | Fri | Easy run (easy) | 5 | Zone 2 run | 4 | 10 min | RPE 4 | Brisk walk | Continuous; split into sets so it can be shortened |
| all | Sat | Run and stations (hard) | 1 | Run | 4 | 1 km | RPE 7 | Easy run | Alternate with the stations below |
| all | Sat | Run and stations (hard) | 1 | SkiErg | 2 | 500 m | RPE 7 | | |
| all | Sat | Run and stations (hard) | 1 | Sled push | 2 | 25 m | 100 kg | | |
| all | Sat | Run and stations (hard) | 1 | Wall balls | 2 | 25 | 6 kg | Air squat | |

# Rehab

| Exercise | Sets | Reps | Notes |
|---|---|---|---|
| Easy walk or bike | 1 | 15 min | Conversational pace |
| Cat-cow | 2 | 10 | |
| World's greatest stretch | 2 | 5 each side | |
| 90/90 hip switches | 2 | 8 each side | |
| Thoracic rotations | 2 | 8 each side | |
| Dead hang | 3 | 30 s | |
```
