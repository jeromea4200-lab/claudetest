"""Soft curved arrow (white with a dark outline) pointing from `start` to `end`, drawn up to progress p (0..1).
Used to point at TikTok's product link at the bottom-left."""
import math
from PIL import Image, ImageDraw

def draw_arrow(base, start, end, p=1.0, bend=(-40, -10), width=10):
    W, H = base.size; S = 2
    (x0, y0), (x1, y1) = start, end
    cx, cy = x0 + bend[0], y1 + bend[1]
    pts = []
    for i in range(41):
        t = i / 40 * p
        pts.append(((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1))
    big = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
    P2 = [(x * S, y * S) for x, y in pts]
    if len(P2) > 1:
        d.line(P2, fill=(20, 20, 26, 255), width=2 * width * S, joint="curve")
        d.line(P2, fill=(255, 255, 255, 255), width=width * S, joint="curve")
        if p > 0.95:
            ex, ey = pts[-1]; px, py = pts[-4]
            ang = math.atan2(ey - py, ex - px)
            hd = [(ex + math.cos(ang) * 18, ey + math.sin(ang) * 18), (ex + math.cos(ang + 2.4) * 34, ey + math.sin(ang + 2.4) * 34),
                  (ex + math.cos(ang - 2.4) * 34, ey + math.sin(ang - 2.4) * 34)]
            d.polygon([(x * S, y * S) for x, y in hd], fill=(255, 255, 255, 255), outline=(20, 20, 26, 255), width=5 * S)
    base.alpha_composite(big.resize((W, H), Image.LANCZOS))

def demo():
    base = Image.new("RGBA", (420, 420), (40, 60, 100, 255))
    draw_arrow(base, (360, 80), (60, 360))
    return base.convert("RGB")
