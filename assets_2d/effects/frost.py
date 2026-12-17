"""Light frost on the house character (flat art): icy speckles and a soft white rim on the beanie top and the
shoulders, growing with `amount` (0..1). A = anchors from person_front, s = character scale."""
import random
from PIL import Image, ImageDraw, ImageFilter

ICE = (236, 246, 255); ICE2 = (200, 225, 250)

def frost(base, A, s, amount, seed=5):
    if amount <= 0.01: return
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    rnd = random.Random(seed)
    hx, hy, _ = A["head"]
    spots = []
    # beanie crown: a cap of frost along the top curve of the hat
    for k in range(16):
        a = rnd.uniform(-1, 1)
        spots.append((hx + a * 60 * s, hy - 70 * s + abs(a) ** 2 * 36 * s + rnd.uniform(-6, 6) * s, rnd.uniform(5, 11) * s))
    # shoulders: along the top of each shoulder
    for (sx, sy) in A["shoulders"]:
        cx = (sx + hx) / 2 if abs(sx - hx) > 1 else sx
        for k in range(14):
            t = rnd.uniform(0, 1)
            x = hx + (sx - hx) * (0.35 + 0.65 * t); y = sy - 26 * s + (t ** 2) * 18 * s + rnd.uniform(-5, 4) * s
            spots.append((x, y, rnd.uniform(5, 12) * s))
    n = int(len(spots) * min(1.0, 0.25 + amount))
    for i, (x, y, r) in enumerate(spots[:n]):
        a = int(230 * amount)
        col = ICE if i % 3 else ICE2
        d.ellipse((x - r, y - r * 0.7, x + r, y + r * 0.7), fill=col + (a,))
    base.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2 * s + 0.4)))
    # a few tiny sparkles
    sp = ImageDraw.Draw(base)
    for (x, y, r) in spots[:n:4]:
        sp.ellipse((x - 1.6, y - 1.6, x + 1.6, y + 1.6), fill=(255, 255, 255, int(255 * amount)))

def demo():
    from ..core import Cv
    from ..characters.house import person_front, flat_pal
    from ..characters.poses import shiver_pose
    cv = Cv(420, 420, 2, "RGB", (27, 42, 74))
    A = person_front(cv, 210, 700, 0.85, flat_pal(), shiver_pose(1.0)[0])
    base = cv.out().convert("RGBA"); frost(base, A, 0.85, 1.0)
    return base.convert("RGB")
