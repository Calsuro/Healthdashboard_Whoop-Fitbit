# Dashboard look

An optional setup step. It changes how your dashboard looks. It changes nothing about your data or your training.

You can pick three things:

1. **A look**: one of four ready-made colour sets.
2. **Your own picture** as the background.
3. **A highlight colour**: the colour of the headline, the selected tab and the main chart lines.

## How to set it

| When | What to do |
|---|---|
| During setup | `1 Setup.bat` asks at the end. Type `y`, or press Enter to skip. |
| Any time later | Double-click `Choose Dashboard Look (optional).bat`. |
| Mac or Linux | `python3 -m app.look` |

It is three short questions. At the end it offers a preview with made-up data, so you see the result at once. Your real dashboard picks the look up at its next run.

## 1. The four looks

| Name | What it looks like | Its own highlight colour |
|---|---|---|
| `night` | Dark grey. The standard look. | Blue |
| `midnight` | Dark blue. | Mint |
| `day` | Light and clean, white cards. | Blue |
| `sand` | Warm, light paper tones. | Terracotta |

## 2. Your own picture

When asked, **drag the picture file into the window** and press Enter. Windows types the file's location for you.

- JPG, PNG or WebP, under 4 MB.
- A wide photo that is not too busy works best: a landscape, a track, a gym wall. About 2000 pixels wide is plenty.
- The picture sits behind the page under a veil of the look's colour, and the cards become frosted glass, so the text stays readable. A dark look darkens the picture; a light look lightens it.
- The file is copied to `profile/dashboard-background.jpg` (or `.png`, `.webp`). You can move or delete the original.
- To swap it, run the step again. To remove it, run the step again and type `none`.

The picture never leaves your computer. It is packed into the dashboard file itself, and the `profile` folder is never published if you share your copy of the code.

## 3. The highlight colour

| Answer | What you get |
|---|---|
| Enter, or `0` | Automatic. Without a picture: the look's own colour. **With a picture: a colour taken from the picture**, its most vivid colour family. |
| `1` to `6` | Blue, green, orange, pink, purple or yellow. |
| A colour code | Any colour, written as `#` and six characters, for example `#FF8A4C`. Search the web for "colour picker" to find the code of a colour you like. |

If a colour would be too dark to read on a dark look, or too pale on a light one, the dashboard adjusts it a little by itself.

## Setting it by hand

The step writes these lines into `config.local.toml`. You can also type them yourself.

```toml
[look]
theme = "night"          # night, midnight, day or sand
picture = "profile/dashboard-background.jpg"   # "" for no picture
accent = ""              # "" for automatic, or a colour code such as "#FF8A4C"
```

To go back to the standard look, delete those lines.

## Making a look of your own

For the curious. Every look is one line of colours near the top of `app/dashboard.html`, starting `[data-theme=...]`.

1. Copy the `midnight` line (for a dark look) or the `day` line (for a light one) and give it a new name.
2. Change the colour codes: `--page` is the background, `--card` the cards, `--ink` the text, `--accent` the highlight.
3. Add the name to `THEMES` in `app/dashboard.py`, and to `LOOKS` in `app/look.py` so the step offers it.
