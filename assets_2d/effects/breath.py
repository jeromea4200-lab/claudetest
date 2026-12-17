"""Breath puffs in cold air (flat colour art): soft white clouds leaving the mouth and drifting up-forward."""
from PIL import Image, ImageDraw, ImageFilter

def breath_puffs(base, mouth, t, direction=1, period=42, count=3, amount=1.0, scale=1.0):
    """base: RGBA image; mouth: (x, y); t: frame number; direction: +1 drifts right, -1 left; amount 0..1 fades them"""
    if amount <= 0.01: return
    bp = Image.new("RGBA", base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(bp)
    mx, my = mouth
    for k in range(count):
        age = ((t + k * 14) % period) / period
        if age > 0.85: continue
        r = (10 + 34 * age) * scale
        cx = mx + direction * (18 + 70 * age) * scale; cy = my - 60 * age * scale
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, int(150 * (1 - age) * amount)))
    base.alpha_composite(bp.filter(ImageFilter.GaussianBlur(6 * scale)))

def demo():
    base = Image.new("RGBA", (420, 420), (27, 42, 74, 255))
    ImageDraw.Draw(base).ellipse((120, 200, 200, 290), fill=(242, 194, 155, 255))
    for t in (0, 14, 28): breath_puffs(base, (190, 260), t)
    return base.convert("RGB")
