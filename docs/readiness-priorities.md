# Readiness priorities

An optional setup step. It tells the app how **you** should be judged each morning, instead of using the same yardstick for everyone.

Nothing is preset. This repo ships with no readiness priorities; each person answers for themselves, and the answers stay on their own computer.

## Why you might want it

Recovery scores lean on sleep. Your device compares last night with the sleep it thinks you need, and marks you down when you fall short.

That is fair for most people. It is a problem if your job leaves you short on sleep most nights and that is not going to change.

This project was built by someone in consulting with exactly that problem. Six hours was a normal night, the device called every one of them a bad night, and the plan kept getting scaled back. Train like that for months and you arrive at your event undertrained.

Readiness priorities fix the yardstick:

- A short night counts for **less**, as long as it is above a floor you choose.
- HRV, resting heart rate and breathing rate count for **more**. They show how your body actually coped.
- A score with **no sleep in it** can decide your day, instead of your device's score.
- An odd stretch (a holiday, an illness) can be left out of "your usual".

**Skip it** if you usually get the sleep your device asks for. The standard settings already suit you.

## How to set it

| When | What to do |
|---|---|
| During setup | `1 Setup.bat` asks at the end. Type `y`, or press Enter to skip. |
| Any time later | Double-click `Set Readiness Priorities (optional).bat`. |
| Mac or Linux | `python3 -m app.priorities` |

It is six short questions. Press Enter to take the answer shown. Nothing is saved until the last one is answered, and closing the window part-way changes nothing.

## The questions

| # | Question | What your answer changes |
|---|---|---|
| 1 | Do you often sleep less than your device says you need, and still train fine? | **Yes:** the app stops comparing your sleep with your device's sleep need, and stops checking your deep and REM sleep. Questions 2 and 3 replace them. **No:** sleep is judged the standard way and questions 2 to 4 are skipped. |
| 2 | Under how many hours is a night too short to train hard? | Your **floor**. A night under it drops the day one level, for example from a full session to a reduced one. The built-in suggestion is 5.5. |
| 3 | From how many hours is a night simply fine? | A night at or above this changes nothing. A night between your floor and this number only takes the **last one or two sets** off an otherwise full session. The built-in suggestion is 7. |
| 4 | Should the app's own score decide your day, instead of your device's score? | Your device's recovery score has sleep built into it. The app also works out its own score from HRV and resting heart rate only. **Yes:** the app's score sets the day and your device's score stays on the page for comparison. **No** (the built-in suggestion): the other way round. See [The two scores](#the-two-scores). |
| 5 | Should a clear drop in HRV, or rise in resting heart rate or breathing rate, count for more? | **Yes:** each becomes a warning sign of its own when it moves clearly away from your usual, and the breathing-rate check gets a little more sensitive. |
| 6 | Has there been an odd stretch lately to leave out of "your usual"? | **Yes:** you give its first and last day. Those days are left out of your averages. For two weeks after it, your averages stay on what came before, so they don't swing while you settle back in. |

"Clearly" in question 5 means more than your normal day-to-day wobble (one standard deviation, for the technically minded).

## The two scores

On WHOOP you see two numbers on the dashboard.

| Score | Made from | Sleep inside it? |
|---|---|---|
| Your device's recovery % | The device's own formula | Yes |
| The app's own score | Your HRV and resting heart rate against your usual. 58 means a day exactly at your usual. | No |

One of them sets the day and the other is shown next to it. Question 4 picks which.

- **Say no** if you mostly trust your device and only want short nights to stop costing you extra. This is the gentler change.
- **Say yes** if your device's score is low most mornings because of sleep alone, while your HRV and resting heart rate look normal.

When the app's own score sets the day, HRV and resting heart rate are already inside it, so question 5 does not count them a second time. Breathing rate still counts.

Fitbit and Pixel Watch have no recovery score, so the app's own score always sets the day there.

## Where your answers go

Two files, both on your computer only. Git ignores both, so they are never published if you share your copy.

| File | Who reads it | What is in it |
|---|---|---|
| `profile/readiness-priorities.md` | The AI coach, every morning | Your answers in plain words, as instructions |
| `config.local.toml` | The rules | Your answers as numbers |

The step writes both from the same answers, so the coach and the rules always agree. You can open and edit `profile/readiness-priorities.md` in Notepad to add anything else the coach should know.

With the AI coach switched off, the first file does nothing and the numbers still apply.

## What it does not do

Read this part. It matters.

- **It does not make short sleep harmless.** It moves the safety net from hours slept to what your body shows the next morning. That is why there is always a floor, and why question 5 exists. If you say yes to question 1, say yes to question 5 too.
- **It does not change your device's own score.** WHOOP still builds sleep into its recovery %. Unless you say yes to question 4, that number still decides the starting point for the day, and this step only changes what the app adds on top.
- **On Fitbit and Pixel Watch** the starting score is already the app's own, with no sleep in it. This step then only changes the warning signs.
- **It can never make a session harder than your plan.** Like everything else here, it only decides how much to hold back.
- **It is not medical advice.** If you feel ill or run down, rest, whatever the numbers say.

## Change it or undo it

- **Change it:** run the step again. It asks before replacing your file.
- **Undo it:** delete `profile/readiness-priorities.md`. Then open `config.local.toml` in Notepad and delete the lines under `[readiness]` and `[baseline]`. If nothing else is in that file, delete the whole file.

## Setting it by hand

These are the lines the step writes into `config.local.toml`. The values shown are what you get by pressing Enter at every question. Every setting is explained in `config.toml`.

```toml
[readiness]
sleep_ratio = 0          # 0 = don't compare sleep with the device's sleep need
stage_ratio = 0          # 0 = don't check deep and REM sleep
sleep_floor_hours = 5.5  # question 2
sleep_trim_hours = 7.0   # question 3
sleep_trim_sets = 2      # sets taken off a full session after a night between the two
own_score_decides = false  # question 4
hrv_drop_sd = 1.0        # question 5
rhr_rise_sd = 1.0        # question 5
resp_rise = 0.8          # question 5 (the standard value is 1.0)

[baseline]               # question 6, only if you answered yes
skip_from = "2026-12-20"
skip_to = "2027-01-03"
hold_until = "2027-01-18"
```
