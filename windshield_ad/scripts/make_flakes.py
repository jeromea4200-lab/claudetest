"""Generates assets/frost_flakes.png: R = snowflake/frost-crystal mask, G = growth order (flake birth + distance from its centre)."""
import math, random, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, SS = 2048, 1024, 2
random.seed(7)
R = np.zeros((H, W), np.float32); G = np.ones((H, W), np.float32)
def arm(d, x, y, ang, ln, w, depth):
    x2, y2 = x + math.cos(ang) * ln, y + math.sin(ang) * ln
    d.line([(x, y), (x2, y2)], fill=255, width=max(1, int(w)))
    if depth == 0: return
    for t in (0.38, 0.62, 0.84):
        bx, by = x + (x2 - x) * t, y + (y2 - y) * t
        bl = ln * (0.42 - 0.22 * t) * random.uniform(0.8, 1.15)
        for s in (-1, 1):
            arm(d, bx, by, ang + s * math.radians(60), bl, w * 0.75, depth - 1)
placed = []
def flake(cx, cy, rad, birth):
    pad = int(rad * 1.25) + 4
    im = Image.new("L", (pad * 2 * SS, pad * 2 * SS), 0); d = ImageDraw.Draw(im)
    a0 = random.uniform(0, math.pi / 3); n = 6
    for k in range(n):
        arm(d, pad * SS, pad * SS, a0 + k * math.tau / n, rad * SS * random.uniform(0.85, 1.0), max(2.2, rad * 0.075) * SS, 2 if rad > 26 else 1)
    d.ellipse([pad * SS - rad * 0.12 * SS, pad * SS - rad * 0.12 * SS, pad * SS + rad * 0.12 * SS, pad * SS + rad * 0.12 * SS], fill=255)
    im = im.resize((pad * 2, pad * 2), Image.LANCZOS)
    m = np.asarray(im, np.float32) / 255
    yy, xx = np.mgrid[0:pad * 2, 0:pad * 2]
    g = birth * 0.72 + np.clip(np.hypot(xx - pad, yy - pad) / rad, 0, 1) * 0.28
    x0, y0 = int(cx) - pad, int(cy) - pad
    sx0, sy0 = max(0, -x0), max(0, -y0); ex, ey = min(W, x0 + pad * 2), min(H, y0 + pad * 2)
    if ex <= max(0, x0) or ey <= max(0, y0): return
    ms = m[sy0:sy0 + ey - max(0, y0), sx0:sx0 + ex - max(0, x0)]; gs = g[sy0:sy0 + ey - max(0, y0), sx0:sx0 + ex - max(0, x0)]
    rv = R[max(0, y0):ey, max(0, x0):ex]; gv = G[max(0, y0):ey, max(0, x0):ex]
    new = ms > rv
    gv[new] = gs[new]; np.maximum(rv, ms, out=rv)
def edge_bias():   # frost starts at the glass edges and corners, then fills the middle
    for _ in range(200):
        x, y = random.uniform(0, W), random.uniform(0, H)
        e = min(x, W - x) / (W / 2) * 0.5 + min(y, H - y) / (H / 2) * 0.5
        return x, y, e
for size, count, rr in (("big", 13, (95, 150)), ("mid", 22, (50, 80)), ("small", 44, (16, 30))):
    tries = 0; made = 0
    while made < count and tries < 6000:
        tries += 1
        x, y, e = edge_bias(); rad = random.uniform(*rr)
        if any(math.hypot(x - px, y - py) < (rad + pr) * (0.80 if size != "small" else 0.6) for px, py, pr in placed): continue
        placed.append((x, y, rad)); made += 1
        flake(x, y, rad, min(1.0, e * 0.8 + random.uniform(0, 0.35)))
out = np.zeros((H, W, 3), np.uint8)
out[..., 0] = np.clip(R * 255, 0, 255); out[..., 1] = np.clip(G * 255, 0, 255)
os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
Image.fromarray(out).save(os.path.join(ROOT, "assets", "frost_flakes.png"))
Image.fromarray(out[..., 0]).resize((1024, 512)).save("/tmp/claude-0/s/158087004248/scratchpad/flakes_preview.png")
print("flakes", len(placed), "coverage %.2f" % (R > 0.5).mean())
