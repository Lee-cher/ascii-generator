"""Turn a video into animated ASCII art (WebP). Needs ffmpeg."""
import argparse, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("video")
p.add_argument("output", help="e.g. out.webp")
p.add_argument("--start", type=float, default=0, help="start in seconds")
p.add_argument("--end", type=float, default=5, help="end in seconds")
p.add_argument("--fps", type=float, default=10)
p.add_argument("--width", type=int, default=120, help="characters per line")
p.add_argument("--crop-top", type=int, default=0, help="pixels to cut off the top")
p.add_argument("--crop-bottom", type=int, default=0, help="pixels to cut off the bottom")
p.add_argument("--font", help="path to a monospace .ttf/.ttc font")
a = p.parse_args()
if a.end <= a.start:
    p.error("--end must be after --start")
src, out, start, end, fps, W = a.video, a.output, a.start, a.end, a.fps, a.width


def load_font():
    for name, index in [(a.font, 0)] if a.font else [("Menlo.ttc", 1), ("consolab.ttf", 0), ("DejaVuSansMono-Bold.ttf", 0)]:
        try:
            return ImageFont.truetype(name, 10, index=index)
        except OSError:
            pass
    p.error("no monospace font found, pass one with --font")


CW, CH, S = 6, 10, 4                      # cell size in pixels, samples per cell
RAMP = " .:-=+*#%@"
w, h = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
    "stream=width,height", "-of", "csv=p=0:s=x", src], text=True).strip().split("x")[:2])
top_cut, bot_cut = a.crop_top, a.crop_bottom
h -= top_cut + bot_cut
H = round(W * CW * h / w / CH)
raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(end - start), "-i", src,
    "-vf", f"fps={fps},crop={w}:{h}:0:{top_cut},scale={W*S}:{H*S}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
if not raw:
    p.error("no frames in this time range")
vid = np.frombuffer(raw, np.uint8).reshape(-1, H*S, W*S, 3)
font = load_font()
atlas = []
for c in RAMP:
    g = Image.new("L", (CW, CH)); ImageDraw.Draw(g).text((0, -1), c, 255, font=font); atlas.append(np.asarray(g) / 255)
atlas = np.array(atlas)
BG = np.array([13, 17, 23.])
frames, gain = [], None
for f in vid:
    c = f.reshape(H, S, W, S, 3).astype(float).mean((1, 3)) / 255
    lum = .45 * (c @ [.299, .587, .114]) + .55 * c.max(2)   # keep blue and red visible
    top = max(np.percentile(lum, 98), .25)              # lift dark scenes without pumping
    gain = top if gain is None or abs(top - gain) > .35 else gain * .7 + top * .3
    n = np.clip(lum / gain, 0, 1)
    soft = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), float) / 255
    n = np.clip(n + (n - soft) * .9, 0, 1)              # sharpen edges
    v = n ** .75 * (1 - .22 * n * (lum.mean() > .45))    # tone down bright areas
    idx = np.clip((v - .08) / .92 * 10, 0, 9).astype(int)
    peak = c.max(2, keepdims=True)
    col = c / np.maximum(peak, .04) * np.clip(.35 + .65 * (peak / gain) ** .7, 0, 1)
    col = (np.clip(col, 0, 1) * 255) // 32 * 32 + 16
    m = atlas[idx].transpose(0, 2, 1, 3).reshape(H*CH, W*CW, 1)
    full = col.repeat(CH, 0).repeat(CW, 1)
    frames.append(Image.fromarray((BG + (full - BG) * m).clip(0, 255).astype(np.uint8)))
kw = dict(lossless=True, quality=80, method=4)
frames[0].save(out, save_all=True, append_images=frames[1:], duration=round(1000 / fps), loop=0, minimize_size=False, **kw)
print(len(frames), "frames", frames[0].size, round(Path(out).stat().st_size / 1e6, 2), "MB")
