"""Turn an image into ASCII art (plain .txt and coloured .svg)."""
import argparse
from html import escape
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("image")
p.add_argument("name", help="output name without extension")
p.add_argument("--width", type=int, default=80, help="characters per line")
a = p.parse_args()
src, name, W = a.image, a.name, a.width
RAMP = " .:-=+*#%@"
im = Image.open(src).convert("RGB")
H = round(W * im.height / im.width * .6)
S = 8
big = im.resize((W*S, H*S), Image.LANCZOS)
g = np.asarray(big.convert("L"), float) / 255
bl = np.asarray(big.convert("L").filter(ImageFilter.GaussianBlur(S*1.3)), float) / 255
cell = lambda a: a.reshape(H, S, W, S).transpose(0, 2, 1, 3).reshape(H, W, S*S)
tone = cell(g).mean(2)
line = (cell(np.clip(bl - g, 0, 1)) > .16).mean(2)      # share of dark line per cell
v = np.clip((tone - .12) / .8, 0, 1) ** 1.25
v = np.clip(v - line * 2.4, 0, 1)
rgb = np.asarray(im.resize((W, H), Image.LANCZOS))
rows = [[RAMP[min(9, int(v[y, x] * 10))] for x in range(W)] for y in range(H)]
Path(name + ".txt").write_text("\n".join("".join(r).rstrip() for r in rows) + "\n")
def col(p):
    p = np.clip(p.astype(float) * 1.05 + 22, 0, 255).astype(int) // 24 * 24
    return "#%02x%02x%02x" % tuple(p)
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W*6} {H*10}" width="{W*6}" height="{H*10}" role="img" aria-label="ASCII art"><rect width="100%" height="100%" rx="10" fill="#0d1117"/><style>text{{font:700 10px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre}}</style>']
for y, r in enumerate(rows):
    x = 0
    while x < W:
        if r[x] == " ": x += 1; continue
        c, e = col(rgb[y, x]), x
        while e < W and r[e] != " " and col(rgb[y, e]) == c: e += 1
        o.append(f'<text x="{x*6}" y="{y*10+8}" fill="{c}" textLength="{(e-x)*6}">{escape("".join(r[x:e]))}</text>'); x = e
Path(name + ".svg").write_text("".join(o) + "</svg>")
print(W, H, Path(name + ".svg").stat().st_size)
