# Text Reel Maker

Type a few short lines. Get a vertical video for Instagram, TikTok, Facebook or YouTube Shorts.

![Five frames from a sample reel](preview.jpg)

It runs on your own computer. No account, no API key, and no cost per video. I use it to make reels for Bad MoFo University.

## What you need

- Python 3.9 or newer
- [ffmpeg](https://ffmpeg.org/download.html), a free video tool

On a Mac with [Homebrew](https://brew.sh):

```
brew install ffmpeg
```

## Make your first reel

```
git clone https://github.com/BadMofoRuben/text-reel-maker.git
cd text-reel-maker
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 reel.py examples/first_reel.json
```

On Windows, use `.venv\Scripts\activate` instead of the `source` line and `python` instead of `python3`.

Your video is saved at `output/first_reel.mp4`. It's 10 seconds long. When you come back later, run the `activate` line again first.

## Make your own

Copy `examples/first_reel.json`, change the words, and run it again:

```json
{
  "lines": [
    "STOP COLLECTING TOOLS.",
    "PICK ONE.",
    "USE IT EVERY DAY."
  ],
  "footer": "YOUR BRAND",
  "handle": "@yourhandle"
}
```

Four to six short lines work best. The last line shows in red.

## Settings

Only `lines` is required.

| Setting | What it does | If you leave it out |
|---|---|---|
| `lines` | The words, one screen each | Required |
| `seconds_per_line` | How long each line stays up (0.5 to 10) | 2 |
| `backgrounds` | Your own pictures, like `["shop.jpg", "desk.jpg"]` | A dark glow is drawn for you |
| `music` | Your own sound file, like `"beat.mp3"` | A simple built-in beat |
| `footer` | Small text near the bottom | Nothing |
| `handle` | Your @name, under the footer | Nothing |
| `text_color` | Color of the lines | `#F5F5F5` |
| `last_line_color` | Color of the last line and the glow | `#C81E1E` |
| `accent_color` | Color of the bar above the first line | `#D4AF37` |
| `font` | A font file, like `"MyFont.ttf"` | Impact, or DejaVu Sans Bold on Linux |

Picture, music and font files are looked up next to your reel file. Only use music and pictures you have the right to use.

## Good to know

- Tested on a Mac. Windows and Linux should work but haven't been tested yet. If something breaks, open an issue.
- The built-in font doesn't include emoji.

## License

[MIT](LICENSE). Use it, change it, sell what you make with it.
