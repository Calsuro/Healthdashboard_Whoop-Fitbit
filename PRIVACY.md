# Privacy policy

This policy covers the Recovery Dashboard, a personal tool that runs on the computer of the person using it. There is no company, server or shared service behind it. The person who runs it is its only user.

## What it collects

With your permission through your device maker's own login screen (WHOOP, or Google for Fitbit and Pixel Watch), it reads from your own account:

- recovery, HRV and resting heart rate
- sleep duration, sleep stages and respiratory rate
- day strain or active zone minutes, and logged workouts
- body weight (and, on WHOOP, the height and maximum heart rate in your profile)

It only reads. It never writes to or changes anything in your WHOOP or Google account.

## Where it is kept

- Your data is stored in a database file on your own computer, inside the tool's `data` folder.
- Your device login token, your device app's ID and secret, and any AI key you add are stored in your operating system's credential store (Windows Credential Manager or macOS Keychain).
- A background picture you choose for the dashboard is copied into the tool's `profile` folder and packed into the dashboard file. It is not sent anywhere.
- Nothing is sent to the author of this tool or to any analytics service.

## When data leaves your computer

Only if you switch on one of these optional features, and only to accounts you own:

- **Phone page:** each morning's readout (the workout and that morning's recovery numbers) is pushed to a private GitHub repository that you created.
- **AI coach:** a briefing with your recent recovery numbers, logged workouts, goals, profile and the week's sessions is sent once each morning to the AI provider you chose (Anthropic, OpenAI, Google, or another you set up), under that provider's own terms. `data/briefing.md` always holds exactly what was sent.

One request happens without you switching anything on. **The dashboard's font:** when the dashboard opens with an internet connection, your browser fetches the Manrope typeface from Google Fonts. Google sees an ordinary web request (your IP address and browser), and none of your data. Offline, the page uses a font already on your computer.

The phone page is off until you set it up. The AI coach does nothing until you add a key for it, and `mode = "off"` in `config.toml` switches it off completely.

## How it is used

To adjust your planned workout to your recovery, and to show your trends and goal progress to you. It is not sold, shared or used for advertising.

## Your control

- Delete the `data` folder to erase everything the tool has stored.
- Revoke the tool's access at any time: in the WHOOP app or WHOOP developer dashboard, or for Fitbit at myaccount.google.com under "Third-party apps and services".
- Remove the stored login from your operating system's credential store.

This tool is a training aid and does not give medical advice.
