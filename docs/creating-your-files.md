# Creating your files in a separate chat

The dashboard reads three things you write: your **goals**, your **profile**, and your **workout block**. Each section below tells you what the file is, where to save it, and gives a set of instructions to paste into a new chat with an AI assistant, which will interview you and produce the file.

Do them in this order. The workout block is built from the other two.

## 1. Goals (save in `goals/`, for example `goals/goals.md`)

One table, one row per goal, most important first. Each goal is an **event** (a race on a date; it ends that day) or **personal** (fat loss, a lift; it stays until you remove it), and either **current** (what this block is for) or **long-term** (the direction you're heading). `templates/goals-template.md` is a filled-in example.

```
I need a goals file in an exact layout that a script will read. Interview me about what I'm
working towards, then produce one Markdown file containing one table with this header:

| Goal | Type | Horizon | Metric | Start | Target | Target date | Current | Notes |

One row per goal, most important first (when goals conflict, the higher row wins).
  - Goal: a short description, including the unit ("in minutes", "kg").
  - Type: exactly "event" or "personal".
      event    = something that happens on a date (a race, a competition). It ends on that date.
      personal = something about me (fat loss, a lift, resting heart rate). It carries on until
                 I remove it, through and after any events.
  - Horizon: exactly "current" or "long-term".
      current   = what my training right now is for.
      long-term = where I'm heading over the next few years; protected, not chased day to day.
  - Metric: exactly one of: weight, resting heart rate, hrv, sleep hours, recovery,
    workouts per week, manual. The first six are read from my wearable automatically.
    Use "manual" for anything else, such as a lift or a race time.
  - Start and Target: numbers only, no units.
  - Target date: YYYY-MM-DD. Required for an event (the event date); optional otherwise.
  - Current: empty unless Metric is "manual", in which case my latest number.
  - Notes: anything a coach should know about this goal, or empty.

Make sure I end up with at least one current goal and one long-term goal, and ask whether I
have an event coming up. If two goals pull against each other (for example fat loss and a
strength target), point it out and ask me which comes first. Help me choose realistic targets
and dates, and tell me if a goal I describe can't be expressed as a single number.
```

## 2. Profile (save as `profile/profile.md`)

Who you are as an athlete. The AI coach reads all of it every morning, and the app itself reads the three "Weekly patterns" lines and enforces them. `templates/profile-template.md` is the layout; you can also just copy that file and fill it in by hand.

```
Help me write a profile file for an AI training coach that will read it every morning.
Interview me one section at a time, then write it as one Markdown file with exactly these
headings, in this order:

## About me
   Age, sex, height, job and daily life, usual sleep window.
## Sport background
   What I have played or trained in the past, roughly when and to what level.
## Current training
   What a normal week looks like now, and current benchmarks (lifts, paces) with dates.
## Long-term direction
   Where I want to be in two to five years, in my own words.
## Injuries and limits
   Current and past. For each: what it is, what aggravates it, what is fine.
## Equipment and time
   Where I train, equipment I don't have, longest session I can fit on a weekday and at the weekend.
## Weekly patterns
   This section must begin with these three lines, worded exactly like this, with my values:
     - Rest days per week: 1
     - Max training days in a row: 3
     - Never train on: (none)
   "Never train on" takes day names such as Sun, or Wed, Sun, or (none).
   A script reads these three lines, so keep the wording and the colon. Explain to me that
   rest days per week is the number of full rest days, that the coach chooses which day and
   can move it, and that once they're used any other day off becomes a rehab day.
   After those lines, add anything else about my week in my own words.
## Anything else

Write short, specific bullet points ("right shoulder: no overhead pressing above 40 kg;
landmine press is fine", not "be careful with shoulders"). Keep the whole file under two pages.
```

## 3. Workout block (save in `workouts/`)

Give an AI assistant three things: the file `docs/workout-builder-guide.md`, your goals file, and your profile file. Then say:

```
Read the guide and build my next training block from my goals and profile.
Ask me anything you need first.
```

The guide tells it the exact layout, how the dashboard uses the file, and the training principles to follow. Save what it gives you in the `workouts` folder.

If you already have a plan in a spreadsheet or a document, attach that too and say "convert this plan into the layout in the guide".
