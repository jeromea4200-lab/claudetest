"""Bleachers at a kids' game: five tiers with a small crowd (gently bobbing with t) and a front railing."""
import math, random
from .street import GROUND

def bleachers(cv, e, ground=GROUND, t=0.0):
    top = 520; tiers = 5; th_ = (ground - 40 - top) / tiers
    for i in range(tiers):
        y0 = top + i * th_
        cv.rect(-20, y0, cv.w + 20, y0 + th_, e["bleach2"])
        cv.rect(-20, y0, cv.w + 20, y0 + 16, e["bleach"])
        rnd = random.Random(i * 13)
        for k in range(16):
            sx = rnd.uniform(-20, cv.w + 20)
            if rnd.random() < 0.55:
                bobv = math.sin(t * 0.3 + k + i) * 2
                cv.rect(sx - 20, y0 - 44 + bobv, sx + 20, y0 + 4, e["crowd2"], r=12)
                cv.ell(sx, y0 - 58 + bobv, 15, 16, e["crowd"])
    cv.rect(-20, ground - 46, cv.w + 20, ground, e["bleach"])
    # railing in front
    cv.rect(-20, ground - 120, cv.w + 20, ground - 110, e["fence"])
    for k in range(0, cv.w + 80, 90): cv.rect(k, ground - 120, k + 8, ground - 40, e["fence"])


def demo():
    from ..core import Cv
    from .street import env_pal, sky_ground
    cv = Cv(1080, 1920, 1, "RGB"); e = env_pal(False)
    sky_ground(cv, e); bleachers(cv, e)
    return cv.out().crop((0, 300, 1080, 1620)).resize((420, 513)).crop((0, 0, 420, 420))
