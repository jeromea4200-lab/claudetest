"""Light snowfall overlay (60 flakes drifting), fading flakes out inside a rectangle (e.g. the caption box)."""
import math, random
from PIL import Image, ImageDraw, ImageFilter
from ..core import W, H, clamp

_rnd = random.Random(3)
FLAKES = [(_rnd.uniform(0, W), _rnd.uniform(0, H), _rnd.uniform(0.3, 1.0), _rnd.uniform(0, 6.28)) for _ in range(60)]
THERMAL_SNOW = (176, 222, 255)

def snow(base, f, avoid=None, color=(255, 255, 255), alpha=1.0, n=60):
    """base: RGBA frame (W x H); f: frame number; avoid: (x0, y0, x1, y1) where flakes fade out"""
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    bw, bh = base.size
    for (x0, y0, z, ph) in FLAKES[:n]:
        sp = 1.4 + 2.6 * z
        y = (y0 * bh / H + f * sp) % (bh + 40) - 20
        x = (x0 * bw / W + 26 * math.sin(f * 0.04 + ph) * z) % bw
        r = 2.2 + 4.2 * z
        a = (120 + 110 * z) * alpha
        if avoid:
            ax0, ay0, ax1, ay1 = avoid
            dx = max(ax0 - x, 0, x - ax1); dy = max(ay0 - y, 0, y - ay1)
            a *= clamp(max(dx, dy) / 40.0)
        if a < 4: continue
        d.ellipse((x - r, y - r, x + r, y + r), fill=color + (int(a),))
    lay = lay.filter(ImageFilter.GaussianBlur(1.0))
    base.alpha_composite(lay)

def demo():
    base = Image.new("RGBA", (420, 420), (27, 42, 74, 255))
    snow(base, 40, avoid=(60, 180, 360, 240))
    return base.convert("RGB")
