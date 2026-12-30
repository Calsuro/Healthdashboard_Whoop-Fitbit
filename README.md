# Recovery dashboard

Each morning this reads last night's recovery data from your wearable, decides what you should do today from your own training block, and shows it on a dashboard with your trends and goal progress.

- **Devices:** WHOOP, and Fitbit or Pixel Watch (through Google). Others can be added as plug-ins.
- **AI coach (optional):** Claude, ChatGPT or Gemini, or any chat you paste into by hand.
- **Where it runs:** on your own computer. Your data stays there unless you switch on the AI coach or the phone page.
- **Cost:** free. The automatic AI coach costs a few cents a day at most, and there are free ways to run it.

Two things make the decision:

1. **The rules.** Plain arithmetic on your recovery data. Always on, free, and the safety net.
2. **The AI coach.** It reads your recent data, goals, profile and the sessions left this week, then chooses the day: train, rehab or rest, which session, scaled how. It works inside limits the rules and your weekly pattern set, and it can only make a session easier than your plan, never harder.

This is a training aid, not medical advice.

---

## Quick start

About 30 minutes, most of it creating the device login. You do this once.

| Step | What to do |
|---|---|
| 1 | **Get the code.** On GitHub press **Code**, then **Download ZIP**, and unzip it somewhere you'll find again. (Or `git clone` it.) |
| 2 | **Install Python** 3.11 or newer from [python.org](https://www.python.org/downloads/). On Windows, tick **Add python.exe to PATH** in the installer. |
| 3 | **See the demo.** Double-click `Try Demo.bat`. A dashboard opens with made-up data. |
| 4 | **Install.** Double-click `1 Setup.bat`. It should say "All checks passed." It then offers two optional extras: your [readiness priorities](docs/readiness-priorities.md) (how much a short night should count for you) and your [dashboard look](docs/dashboard-look.md) (colours, or your own background picture). Press Enter to skip either; you can do them later. |
| 5 | **Pick your device.** Open `config.toml` in Notepad. Line 4 says `source = "whoop"`. Leave it, or change it to `"fitbit"`. Save. |
| 6 | **Connect your device.** Follow [WHOOP](#connect-whoop) or [Fitbit](#connect-fitbit-or-pixel-watch-through-google) below, then double-click `2 Connect Device.bat`. |
| 7 | **Add your three files:** goals, profile and a training block. See [Your three files](#your-three-files). |
| 8 | **Connect an AI coach.** See [The AI coach](#the-ai-coach), then double-click `3 Connect AI.bat`. To skip the AI, set `mode = "off"` in `config.toml`. |
| 9 | **Run it once.** Double-click `Start Morning Run.bat`. The first run downloads your whole history, which can take a few minutes. |
| 10 | **Make it automatic.** Double-click `4 Run Every Morning.bat` and give it a time. See [Run it by itself every morning](#run-it-by-itself-every-morning). |

**On a Mac or Linux**, open Terminal in the folder and use these instead of the `.bat` files:

| Instead of | Type |
|---|---|
| `Try Demo.bat` | `python3 -m app.run --sample --once` |
| `1 Setup.bat` | `python3 -m pip install -r requirements.txt anthropic && python3 -m app.test_engine` |
| `Set Readiness Priorities (optional).bat` | `python3 -m app.priorities` |
| `Choose Dashboard Look (optional).bat` | `python3 -m app.look` |
| `2 Connect Device.bat` | `python3 -m app.connect` |
| `3 Connect AI.bat` | `python3 -m app.connect ai` |
| `Start Morning Run.bat` | `python3 -m app.run` |
| `Apply Coach Reply.bat` | `python3 -m app.run --reply --no-open` |

---

## Connect WHOOP

You create a free "developer app" in your own WHOOP account. It is only a login for this program.

1. Go to [developer.whoop.com](https://developer.whoop.com) and sign in with your normal WHOOP login.
2. Open the **Developer Dashboard** and press **Create App** (create a team first if it asks; any name will do).
3. Fill in the form:
   - **Name:** anything, for example `My recovery dashboard`.
   - **Redirect URL:** `http://localhost:8765/callback` (exactly this).
   - **Scopes:** tick `read:recovery`, `read:cycles`, `read:sleep`, `read:workout`, `read:body_measurement` and `offline`.
   - **Privacy policy:** if it asks for a link, use the web address of `PRIVACY.md` in your copy of this project on GitHub.
   - **Webhooks:** leave empty.
4. Save. Keep the page open: it shows your **Client ID** and **Client Secret**.
5. Check `config.toml` says `source = "whoop"`.
6. Double-click `2 Connect Device.bat`. Paste the Client ID, press Enter, paste the Client Secret once (it stays hidden as you paste, so nothing appears), press Enter.
7. Your browser opens WHOOP. Log in and press **Allow**.

Done when the black window says "WHOOP is connected."

If it says the login was refused, the ID or secret was copied wrong. Use the copy buttons on the WHOOP page and run step 6 again.

---

## Connect Fitbit or Pixel Watch (through Google)

Fitbit data now comes from Google's **Google Health API**. Google switched the old Fitbit API off on 2 November 2026, so older Fitbit guides no longer work.

**Before you start**

- You need a **personal** Google account. Work and school (Google Workspace) accounts are not accepted for health data.
- Your Fitbit must already be signed in with that Google account. If you still log in to Fitbit with an old email and password, move it first: in the Fitbit app, go to your account settings and choose to move to a Google account.

**Create your own Google login for this program (free)**

1. Go to [console.cloud.google.com](https://console.cloud.google.com) and sign in with the same personal Google account.
2. At the top, open the project list and press **New project**. Name it anything, for example `recovery-dashboard`, and press **Create**. Make sure it is selected.
3. **Switch on the API.** Open [this page](https://console.cloud.google.com/apis/library/health.googleapis.com) ("Google Health API") and press **Enable**.
4. **Describe the app.** In the left menu go to **APIs & Services**, then **OAuth consent screen** (Google also calls this "Google Auth Platform"). Press **Get started** and fill in:
   - App name: anything. Support email: yours.
   - Audience: **External**.
   - Contact email: yours. Agree and press **Create**.
5. **Add yourself as a tester.** Open the **Audience** page. Under **Test users** press **Add users**, type your own Google email, and save.
6. **Choose what it may read.** Open the **Data Access** page and press **Add or remove scopes**. Search for `Google Health API` and tick these three, then **Update** and **Save**:
   - `.../auth/googlehealth.health_metrics_and_measurements.readonly`
   - `.../auth/googlehealth.sleep.readonly`
   - `.../auth/googlehealth.activity_and_fitness.readonly`
7. **Create the login.** Open the **Clients** page, press **Create client**, choose application type **Desktop app**, and press **Create**. Copy the **Client ID** and **Client secret**.

**Connect**

8. Open `config.toml` in Notepad and change line 4 to `source = "fitbit"`. Save.
9. Double-click `2 Connect Device.bat`. Paste the Client ID, press Enter, paste the Client secret, press Enter.
10. Your browser opens Google. Choose your account. It will warn that "Google hasn't verified this app": that is expected, because the app is your own. Press **Continue**, tick every box, and press **Continue** again.

Done when the black window says "Fitbit is connected."

**Read this: the login runs out after 7 days at first**

While your Google app is in **Testing**, Google ends every login after 7 days. The dashboard will then say "your Fitbit login has run out", and you run `2 Connect Device.bat` again. Google describes two ways to stop that:

- On the **Audience** page, press **Publish app** to move it to **In production**. You do not need to complete Google's verification for your own use; you keep seeing the "hasn't verified" warning when you log in. Then run `2 Connect Device.bat` once more.
- If your Audience page offers a **Personal** user type, Google says apps of that type have no 7-day limit and are only usable by you.

These come from Google's general sign-in documentation. They have not been tested with the Google Health API by the author of this project.

**If Google shows `redirect_uri_mismatch`:** create the client as **Web application** instead of Desktop app, and under **Authorised redirect URIs** add `http://localhost:8765/callback`.

**What is different on Fitbit**

| | WHOOP | Fitbit |
|---|---|---|
| Recovery score | WHOOP's own | Worked out by this app from your HRV and resting heart rate against your usual |
| Training load | Strain | Active Zone Minutes |
| Sleep need | WHOOP's own | Your own usual sleep |
| Body weight | The number in your profile | Each weigh-in you log |

The app's own score needs about a week of nights before it appears. If it reads too harsh or too soft for you, move the `full`, `reduced` and `light` numbers in `config.toml`.

---

## Your three files

The app reads three things you write. Templates are in the `templates` folder.

| # | What | Do this |
|---|---|---|
| 1 | **Goals** | Copy `templates/goals-template.md` into the `goals` folder and rename it `goals.md`. Replace the example rows with yours. |
| 2 | **Profile** | Copy `templates/profile-template.md` into the `profile` folder and rename it `profile.md`. Fill in each heading. |
| 3 | **Training block** | Save a block file into the `workouts` folder. `templates/workout-template.md` is a complete example. |

Easier ways to write them:

- **Goals and profile:** `docs/creating-your-files.md` has a prompt to paste into any AI chat. It interviews you and writes the file.
- **Training block:** give an AI chat `docs/workout-builder-guide.md` together with your goals and profile files, and ask it to build your next block. Save what it gives you into `workouts`.

Each folder has a `READ ME.txt` that explains its columns. Until you add a block, the dashboard shows the example one.

---

## The AI coach

All settings are under `[ai]` at the bottom of `config.toml`.

### Fully automatic: pick one provider

| You want to use | Set in `config.toml` | Where the key comes from | Rough cost |
|---|---|---|---|
| **Claude**, with an API key | `provider = "claude"` | [platform.claude.com](https://platform.claude.com), then **API keys**, then **Create key** | A few cents a day |
| **Claude**, with your Claude subscription | `provider = "claude-code"` | No key. Install [Claude Code](https://claude.com/claude-code), run `claude` once in a terminal and sign in. | Included in the subscription |
| **ChatGPT** (OpenAI) | `provider = "openai"` | [platform.openai.com/api-keys](https://platform.openai.com/api-keys), then **Create new secret key** | A few cents a day or less |
| **Gemini** (Google) | `provider = "gemini"` | [aistudio.google.com/apikey](https://aistudio.google.com/apikey), then **Create API key** | Has a free tier |

Then:

1. Make sure `mode = "api"` (it is by default).
2. Set the `provider` line from the table. Save.
3. Double-click `3 Connect AI.bat` and paste your key. It is stored in your computer's password store (Windows Credential Manager or macOS Keychain), not in this folder.
4. It asks the AI one test question and says "The AI coach is connected."

Things to know:

- **A chat subscription is not an API key.** ChatGPT Plus and Claude Pro or Max do not include API use; the API is billed separately, as you go. The exception is the `claude-code` row above, which runs on your Claude subscription.
- **Gemini's free tier** lets Google use what you send to improve its products. The paid tier does not.
- If you already keep a key in `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` or `GEMINI_API_KEY`, that is used and you can press Enter at the key question.

### If the Claude package will not install

Setup may say the optional Claude package "could not be added on this computer". Only the `provider = "claude"` row needs that package; everything else works without it.

It happens on Windows when Python came from the Microsoft Store: its folder names are so long that Windows refuses some of the package's files. Pick one:

1. Uninstall that Python, install Python from [python.org](https://www.python.org/downloads/) instead, and run `1 Setup.bat` again.
2. Or use another row of the table above: `claude-code`, `openai` or `gemini`.
3. Or use `mode = "manual"` below, which needs no package and no key.

### Choosing a model

Leave `model = ""` to use the default. To choose, put the model's name between the quotes.

| Provider | Default | Cheaper | Strongest |
|---|---|---|---|
| `claude` | `claude-opus-5-5` | `claude-haiku-5-5` | `claude-opus-5-5` |
| `openai` | `gpt-6.2-sol` | `gpt-6-luna` | `gpt-6.3-astra` |
| `gemini` | `gemini-4-hydrogen` | | `gemini-4-carbon` (no free tier) |

These names were current in December 2026. Providers rename models often. If `3 Connect AI.bat` says a model wasn't found, look up the current name on the provider's models page ([Claude](https://platform.claude.com/docs/en/about-claude/models/overview), [OpenAI](https://platform.openai.com/docs/models), [Gemini](https://ai.google.dev/gemini-api/docs/models)) and put it in `model`.

### Any other AI, or one running on your own computer

Most AI services, and local runners such as Ollama, accept the same request format as ChatGPT. Set:

```toml
provider = "local"        # any name you like
model = "the-model-name"
base_url = "http://localhost:11434/v1/chat/completions"
```

If the service needs a key, run `3 Connect AI.bat` and paste it. For a local model, press Enter at the key question.

### Free, with one manual step: `mode = "manual"`

Works with any chat you already have, including the free versions of ChatGPT, Gemini and Claude.

1. `Start Morning Run.bat` writes the briefing to `data/briefing.md` and copies it to your clipboard.
2. Paste it into a new chat.
3. Copy the whole reply.
4. Double-click `Apply Coach Reply.bat`. The dashboard updates.

If you use Claude Code, open this folder in it and type `/coach`: it reads the briefing, decides, and applies the plan in one go.

### No AI: `mode = "off"`

The rules decide alone.

### What is sent

The briefing holds your recent recovery numbers, logged workouts, goals and profile. In automatic mode it goes to the provider you chose, under that provider's terms. In manual mode it goes wherever you paste it. `data/briefing.md` always holds exactly what was sent, so you can read it.

If the AI can't be reached, or its reply breaks a limit, the dashboard shows the rules-based plan and says why.

---

## Run it by itself every morning

**Windows:** double-click `4 Run Every Morning.bat` and type a time such as `06:45`. Windows then starts the morning run at that time every day and opens the dashboard.

- Your computer must be on and awake at that time.
- To change the time, run it again. To stop it, type this in a terminal: `schtasks /Delete /TN "Recovery Dashboard" /F`

**Mac or Linux:** type `crontab -e` in Terminal and add one line (change the folder path and the time; this is 06:45):

```
45 6 * * * cd /path/to/this/folder && python3 -m app.run --no-open
```

**What happens each morning**

1. Your phone's WHOOP or Fitbit app has to sync first. Opening the app is usually enough.
2. The run opens the dashboard with the planned session and checks your device every minute.
3. When last night's data arrives, the day is decided (by the rules, then by the AI coach if it is on), the page updates, and the run ends.
4. If no data has arrived after 15 minutes, the session is marked "NOT YET ADJUSTED". It keeps checking for four hours.

---

## The dashboard

One page with seven screens. Pick one from the icons on the left (along the bottom on a phone).

| Screen | What it shows |
|---|---|
| Today | Your readiness score and what is driving it, today's session as a tick list, this week so far, your last workout, the countdown to your event, your weight trend |
| Health | Last night's sleep, then 30 days of HRV, resting heart rate, breathing rate and recovery against your usual range |
| Workouts | The last two weeks of sessions, training load by day, the split between sports |
| Plan | The month's calendar, this week, the next session, the weeks left to your event |
| Coach | The coach's note, your goals, your hard limits, and everything the coach is handed each morning |
| Year in review | Every day of the year at a glance, hours by month and by sport |
| Devices | What your device sends and how complete it is |

Hover over any chart (or tap it) to read its values. Ticks on today's session are remembered by your browser until tomorrow. Every card names where its numbers came from, and a card with no data is left out.

The page is one file, `data/dashboard.html`, with all its numbers in one block at the top. To change its look, double-click `Choose Dashboard Look (optional).bat`: four ready-made looks, a highlight colour of your choice, and your own picture as the background if you want one. [Dashboard look](docs/dashboard-look.md) has the details, including how to add a look of your own.

## Make it yours

Everything you might change is in a text file. Open it in Notepad, change it, save. The next run picks it up.

| I want to... | Do this |
|---|---|
| Change my goals | Edit `goals/goals.md`. Most important goal first. |
| Put my initials on the dashboard | In `config.toml`, set `initials = "AB"`. |
| Change the dashboard's colours, or put my own picture behind it | Double-click `Choose Dashboard Look (optional).bat`. See [Dashboard look](docs/dashboard-look.md). |
| Change my injuries, equipment or training background | Edit `profile/profile.md`. |
| Change how many rest days I get | In `profile/profile.md`, change `Rest days per week: 1`. |
| Never train on certain days | In `profile/profile.md`, set `Never train on: Sun`. |
| Limit training days in a row | In `profile/profile.md`, change `Max training days in a row: 3`. |
| Start a new training block | Save a new block file into `workouts`. The one whose dates cover today is used. |
| Make the app stricter or softer | In `config.toml` under `[readiness]`, raise or lower `full`, `reduced` and `light`. |
| Change what a "reduced" or "light" day does | In `config.toml` under `[tiers]`, change `volume` (sets) and `intensity` (load). |
| Stop short sleep from toning my training down | Double-click `Set Readiness Priorities (optional).bat` and answer six questions. See [Readiness priorities](docs/readiness-priorities.md). |
| Ignore a holiday or illness in "my usual" | In `config.toml` under `[baseline]`, fill in `skip_from` and `skip_to`. |
| Change how the AI coach thinks | Edit `coach-playbook.md`. It is sent to the coach every morning. |
| Tell the AI coach something personal | Add any `.md` file to the `profile` folder. Every file there is sent to the coach. |
| Switch AI provider or model | In `config.toml` under `[ai]`, change `provider` and `model`, then run `3 Connect AI.bat`. |
| Switch device | Change `source` in `config.toml`, then run `2 Connect Device.bat`. |
| Use kg or lb plates | In `config.toml` under `[workouts]`, change `load_step`. |
| Keep a setting private to this computer | Put it in a file called `config.local.toml` next to `config.toml` (same layout, only the lines you change). It is never published. |

Every line in `config.toml` has a comment saying what it does.

---

## How the day is decided

### Step 1: the rules

Your recovery score picks one of four kinds of day. With the default settings:

| Recovery | Day | What changes |
|---|---|---|
| 67 or more | Full | Nothing |
| 50 to 66 | Reduced | About 20% fewer sets, loads 5% lighter |
| 34 to 49 | Light | About 40% fewer sets, loads 15% lighter, exercises swapped for the easier alternative in your file |
| Below 34 | Rehab | No training today |

Warning signs then lower the day further:

- **One tier lower** if you slept under 75% of your sleep need, got under 75% of your usual deep + REM sleep, or your training load has been climbing. Several of these together still count once.
- **A further tier lower** if your respiratory rate is at least one breath per minute above your usual, which can signal illness.

If your device has no recovery score of its own (Fitbit), one is worked out from your HRV and resting heart rate against your 30-day averages.

**Tuning it to you.** If you routinely sleep less than your device wants, `Set Readiness Priorities (optional).bat` asks six questions and sets these extras for you; [Readiness priorities](docs/readiness-priorities.md) explains why and what each answer does. They are also listed in `config.toml`:

- Judge sleep in hours instead of against your device's sleep need: a floor below which the day drops a tier, and a band above it where a full day only loses its last set or two.
- Count a clear drop in HRV or rise in resting heart rate as warning signs of their own.
- Leave an unusual stretch (a holiday, an illness) out of "your usual", and hold the baseline on what came before it until a date you choose.

**A second opinion.** On WHOOP, the dashboard shows the app's own score next to WHOOP's, built only from HRV and resting heart rate with no sleep in it. It is there for comparison; WHOOP's score still sets the day. To swap them, so the app's own score sets the day and WHOOP's is the comparison, answer yes to question 4 of [Readiness priorities](docs/readiness-priorities.md).

### Step 2: your weekly pattern

Three lines in `profile/profile.md` are hard limits that both the rules and the coach must keep to:

- **Rest days per week.** The number of full rest days in each block week. Which day is not fixed: it can move to wherever it is most useful. Once they are used, any other day off training becomes a rehab and mobility day.
- **Max training days in a row.** After that many, the next day is rehab or rest.
- **Never train on.** Days that are always off.

With no profile file there is no pattern: a very low day becomes a rehab day, and days your block leaves empty are rest days.

### Step 3: the AI coach (if switched on)

The coach gets a briefing: the rules' verdict, what the pattern allows today, two weeks of daily data, eight weeks of weekly averages, the sessions left this week, your goals, your profile, and the playbook. It replies with the day. The app then checks the reply:

- The day must be one the pattern allows, and not training if the rules say rehab.
- A training session must be one of this week's remaining sessions.
- Sets and loads above your plan are pulled back to the plan.
- More total sets than the plan, or anything unreadable, and the reply is thrown away.

When there is no usable reply, the rules-based plan is shown and the dashboard says so. When the coach's plan is used, the dashboard also shows what the rules alone would have prescribed, so you can compare.

### Missed sessions

A training day with no workout logged on your device counts as missed. That session slides to your next training day, and the rest of the week shifts along. If the week runs out of training days, the session with the highest Priority number is dropped. Nothing carries over into the next week, so your block stays on schedule and your workout file is never changed.

---

## Extras

### Reading it on your phone

The phone page is today's readout pushed to a private GitHub repo, which you read in the GitHub mobile app.

1. On github.com, create a new **private** repository, for example `my-training-today`.
2. Clone it to a folder outside this one: `git clone https://github.com/YOUR-NAME/my-training-today.git`
3. Create `config.local.toml` next to `config.toml` with two lines: `[phone]` and `repo_folder = "C:/Users/you/my-training-today"` (forward slashes).
4. Install the GitHub app on your phone and open the repository. The readout is its front page.

The first push asks you to sign in to GitHub in the browser. Your daily readout, including health numbers, is stored in that private repo.

### Post-workout note

Double-click `Log Workout (optional).bat` to record how hard the session felt. It appears in the "Last 14 days" table and the coach sees it. Nothing depends on it.

### Moving to another computer

Copy this whole folder, then repeat Quick start steps 4, 6 and 8 there. Your history is in `data/`, so it comes along. Passwords and keys don't: they stay in the old computer's password store.

### Adding another device

A device plug-in is one file in `app/sources/` with one function, `fetch(since)`, that returns days and workouts in the common format listed at the top of `app/store.py`. `app/sources/sample.py` is the shortest example, and `app/sources/fitbit.py` shows a full one with its login details. Set `source` in `config.toml` to the file's name.

### Publishing your own copy

`.gitignore` keeps `data/`, `config.local.toml`, and the contents of `goals/`, `workouts/` and `profile/` out of Git, so you can share your copy of the code without your health data, plans or personal settings. Keys and logins are never in the folder at all. Each person who uses it creates their own device login and brings their own AI access.

### Privacy

`PRIVACY.md` says what the app reads, where it is kept, and when anything leaves your computer.

### License

MIT. See `LICENSE`. Use it, change it and share it freely.
