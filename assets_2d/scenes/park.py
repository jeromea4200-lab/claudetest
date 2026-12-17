"""Snowy park path: snow-capped pine trees, street lamps and a low fence, scrolling with off (for walking shots)."""
from ..props.bus_shelter import street_lamp
from .street import GROUND

def pine(cv, e, x, base, sc=1.0):
    cv.rect(x - 10 * sc, base - 60 * sc, x + 10 * sc, base, e["fence"])
    for k in range(3):
        w_ = (120 - 28 * k) * sc; y0 = base - 50 * sc - k * 90 * sc
        cv.poly([(x - w_, y0), (x + w_, y0), (x, y0 - 150 * sc)], e["tree"] if k % 2 == 0 else e["tree2"])
        cv.poly([(x - w_ * 0.5, y0 - 75 * sc), (x + w_ * 0.5, y0 - 75 * sc), (x, y0 - 150 * sc)], e["snowcap"])

def park(cv, e, off=0.0, ground=GROUND, thermal=False):
    span = 1500
    for k, bx in enumerate((80, 420, 760, 1120, 1380)):
        xx = (bx - off) % span - 150
        if -200 < xx < cv.w + 200: pine(cv, e, xx, ground - 6, 0.9 + 0.25 * ((k * 7) % 3) / 2)
    for bx in (300, 1050):
        xx = (bx - off * 1.0) % span - 150
        if -100 < xx < cv.w + 100: street_lamp(cv, e, xx, ground, thermal)
    # low fence along the path
    for k in range(-1, int(cv.w / 60) + 3):
        xx = k * 60 - (off % 60)
        cv.rect(xx, ground - 70, xx + 10, ground, e["fence"])
    cv.rect(-10, ground - 60, cv.w + 10, ground - 50, e["fence"])


def demo():
    from ..core import Cv
    from .street import env_pal, sky_ground
    cv = Cv(1080, 1920, 1, "RGB"); e = env_pal(False)
    sky_ground(cv, e); park(cv, e)
    return cv.out().crop((0, 300, 1080, 1620)).resize((420, 513)).crop((0, 0, 420, 420))
