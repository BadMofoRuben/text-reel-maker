#!/usr/bin/env python3
"""Turn a few short lines of text into a vertical video (1080x1920) with moving backgrounds and a beat.

Runs on your own computer. No account, no API key, no cost per video.

    python3 reel.py examples/first_reel.json
    python3 reel.py my_reel.json -o my_reel.mp4
"""
import argparse
import json
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont
except ImportError:
    sys.exit("Pillow is missing. Run: python3 -m pip install -r requirements.txt")

W, H, FPS = 1080, 1920, 30
FONTS = [
    "/System/Library/Fonts/Supplemental/Impact.ttf",
    "C:/Windows/Fonts/impact.ttf",
    "/usr/share/fonts/truetype/msttcorefonts/Impact.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
]
DEFAULTS = {
    "seconds_per_line": 2.0,
    "text_color": "#F5F5F5",
    "last_line_color": "#C81E1E",
    "accent_color": "#D4AF37",
    "footer": "",
    "handle": "",
    "backgrounds": [],
    "music": "",
    "font": "",
}


def fail(message):
    sys.exit("Error: " + message)


def load(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        fail(f"can't find {path}")
    except json.JSONDecodeError as e:
        fail(f"{path} isn't valid JSON (line {e.lineno}): {e.msg}")
    if not isinstance(data, dict):
        fail(f"{path} must contain one JSON object")
    unknown = set(data) - set(DEFAULTS) - {"lines"}
    if unknown:
        fail("unknown setting: " + ", ".join(sorted(unknown)))
    reel = {**DEFAULTS, **data}
    lines = reel.get("lines")
    if not isinstance(lines, list) or not lines or not all(isinstance(s, str) and s.strip() for s in lines):
        fail('"lines" must be a list of short sentences, like ["FIRST LINE.", "SECOND LINE."]')
    seconds = reel["seconds_per_line"]
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not 0.5 <= seconds <= 10:
        fail('"seconds_per_line" must be a number from 0.5 to 10')
    for key in ("text_color", "last_line_color", "accent_color"):
        try:
            reel[key] = ImageColor.getrgb(reel[key])[:3]
        except (ValueError, AttributeError):
            fail(f'"{key}" must be a color like "#C81E1E"')
    base = Path(path).resolve().parent
    if not isinstance(reel["backgrounds"], list):
        fail('"backgrounds" must be a list of image files')
    reel["backgrounds"] = [resolve(base, p, "background") for p in reel["backgrounds"]]
    reel["music"] = resolve(base, reel["music"], "music") if reel["music"] else None
    reel["font"] = resolve(base, reel["font"], "font") if reel["font"] else default_font()
    return reel


def resolve(base, name, kind):
    path = Path(name).expanduser()
    path = path if path.is_absolute() else base / path
    if not path.is_file():
        fail(f"{kind} file not found: {path}")
    return path


def default_font():
    for name in FONTS:
        if Path(name).is_file():
            return Path(name)
    fail('no font found. Add "font": "path/to/a/font.ttf" to your reel file')


def wrap(text, font, width, draw):
    lines, current = [], ""
    for word in text.split():
        trial = (current + " " + word).strip()
        if not current or draw.textlength(trial, font=font) <= width:
            current = trial
        else:
            lines.append(current)
            current = word
    return lines + [current]


def fit(text, draw, face, start, width=W - 150, smallest=40, most_lines=4):
    """Biggest font size where the text fits the width in at most `most_lines` lines."""
    for size in range(start, smallest - 1, -4):
        font = ImageFont.truetype(str(face), size)
        lines = wrap(text, font, width, draw)
        if len(lines) <= most_lines and all(draw.textlength(s, font=font) <= width for s in lines):
            return font, lines
    fail(f'this line is too long for one screen, split it up: "{text}"')


def text_layer(reel, index, path):
    first, last = index == 0, index == len(reel["lines"]) - 1
    image = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shade = Image.new("L", (W, H), 0)
    ImageDraw.Draw(shade).rectangle([0, 620, W, 1300], fill=175)
    image.putalpha(shade.filter(ImageFilter.GaussianBlur(90)))
    draw = ImageDraw.Draw(image)
    font, lines = fit(reel["lines"][index], draw, reel["font"], 150 if first else 120)
    boxes = [draw.textbbox((0, 0), s, font=font) for s in lines]
    y = H // 2 - sum(b[3] - b[1] + 16 for b in boxes) // 2
    if first:
        draw.rectangle([W // 2 - 70, y - 60, W // 2 + 70, y - 52], fill=reel["accent_color"])
    color = reel["last_line_color"] if last and not first else reel["text_color"]
    for line, box in zip(lines, boxes):
        x = (W - draw.textlength(line, font=font)) / 2
        for dx, dy in ((5, 5), (-2, -2), (2, -2), (-2, 2)):
            draw.text((x + dx, y + dy - box[1]), line, font=font, fill=(0, 0, 0, 255))
        draw.text((x, y - box[1]), line, font=font, fill=color)
        y += box[3] - box[1] + 16
    # Kept above the bottom fifth of the screen, where apps put captions and buttons.
    for text, size, top in ((reel["footer"], 36, 1440), (reel["handle"], 30, 1490)):
        if text:
            small = ImageFont.truetype(str(reel["font"]), size)
            draw.text(((W - draw.textlength(text, font=small)) / 2, top), text, font=small, fill=(220, 220, 220, 230))
    image.save(path)


def background(reel, index, path):
    pictures = reel["backgrounds"]
    if pictures:
        source = Image.open(pictures[index * len(pictures) // len(reel["lines"])]).convert("RGB")
        scale = max(W / source.width, H / source.height)
        source = source.resize((max(W, round(source.width * scale)), max(H, round(source.height * scale))))
        left, top = (source.width - W) // 2, (source.height - H) // 2
        image = source.crop((left, top, left + W, top + H))
        image = Image.blend(image, Image.new("RGB", (W, H)), 0.35)
    else:  # no pictures given: draw a dark glow in the last-line color
        rng = random.Random(index // 2)
        image = Image.new("RGB", (W, H), (10, 10, 12))
        glow = Image.new("L", (W, H), 0)
        x, y, r = rng.randint(100, W - 100), rng.randint(300, H - 300), rng.randint(350, 600)
        ImageDraw.Draw(glow).ellipse([x - r, y - r, x + r, y + r], fill=130)
        image.paste(Image.new("RGB", (W, H), reel["last_line_color"]), (0, 0), glow.filter(ImageFilter.GaussianBlur(220)))
    image.save(path, quality=92)


def ffmpeg(*args):
    result = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, args)], capture_output=True, text=True)
    if result.returncode:
        fail("ffmpeg failed:\n" + result.stderr.strip()[-1500:])


def render(reel, out):
    seconds = round(reel["seconds_per_line"] * FPS) / FPS
    frames, total = round(seconds * FPS), seconds * len(reel["lines"])
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="reel_") as folder:
        folder = Path(folder)
        for i in range(len(reel["lines"])):
            print(f"  line {i + 1} of {len(reel['lines'])}")
            text_layer(reel, i, folder / f"text{i}.png")
            background(reel, i, folder / f"back{i}.jpg")
            zoom = "min(zoom+0.0009,1.25)" if i % 2 == 0 else "if(eq(on,0),1.22,max(zoom-0.0009,1.0))"
            graph = (f"[0:v]scale=2160:3840,zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                     f":d={frames}:s={W}x{H}:fps={FPS},eq=contrast=1.08:saturation=1.1[bg];"
                     "[1:v]format=rgba,fade=t=in:st=0:d=0.18:alpha=1[tx];"
                     "[bg][tx]overlay=0:0,format=yuv420p[v]")
            ffmpeg("-i", folder / f"back{i}.jpg", "-loop", 1, "-framerate", FPS, "-i", folder / f"text{i}.png",
                   "-filter_complex", graph, "-map", "[v]", "-frames:v", frames, "-r", FPS,
                   "-c:v", "libx264", "-preset", "medium", "-crf", 20, folder / f"part{i}.mp4")
        (folder / "parts.txt").write_text("".join(f"file 'part{i}.mp4'\n" for i in range(len(reel["lines"]))))
        if reel["music"]:
            sound = ["-stream_loop", -1, "-i", reel["music"]]
        else:  # built-in beat: 90 bpm kick, light hat and a low hum, made by ffmpeg itself
            sound = ["-f", "lavfi", "-i",
                     "aevalsrc='0.55*sin(2*PI*(45+40*exp(-18*mod(t,0.6667)))*t)*exp(-7*mod(t,0.6667))"
                     "+0.04*(random(0)-0.5)*exp(-40*mod(t+0.3333,0.6667))"
                     f"+0.07*sin(2*PI*55*t)*(0.6+0.4*sin(2*PI*0.25*t))':s=44100:d={total}"]
        fade = min(0.8, total / 2)
        ffmpeg("-f", "concat", "-safe", 0, "-i", folder / "parts.txt", *sound, "-filter_complex",
               f"[1:a]atrim=0:{total},asetpts=PTS-STARTPTS,afade=t=out:st={total - fade}:d={fade},"
               "volume=0.85,aformat=channel_layouts=stereo[a]",
               "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", total,
               "-movflags", "+faststart", out)
    print(f"Done: {out} ({total:.1f} seconds)")


def main():
    parser = argparse.ArgumentParser(description="Turn short lines of text into a vertical video.")
    parser.add_argument("reel", help="your reel file, for example examples/first_reel.json")
    parser.add_argument("-o", "--out", help="where to save the video (default: output/<name>.mp4)")
    args = parser.parse_args()
    if not shutil.which("ffmpeg"):
        fail("ffmpeg is missing. Mac: brew install ffmpeg. Windows: winget install ffmpeg. Linux: apt install ffmpeg")
    render(load(args.reel), Path(args.out) if args.out else Path("output") / (Path(args.reel).stem + ".mp4"))


if __name__ == "__main__":
    main()
