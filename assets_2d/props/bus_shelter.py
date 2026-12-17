"""Bus-stop shelter (glass back panel, roof with snow, posts, bench) plus the bus-stop sign pole, and a street lamp.
e = environment palette from scenes.street.env_pal (flat or thermal)."""
from ..effects.thermal import add_heat

def bus_shelter(cv, e, cx, ground=1010, sign=True):
    roof = 430
    cv.rect(cx - 310, roof + 40, cx + 310, ground - 40, e["glass"])
    for k in range(-2, 3):
        cv.line([(cx + k * 124, roof + 40), (cx + k * 124, ground - 40)], e["shelter"], 6, caps=False)
    bench(cv, e, cx, ground)
    cv.rect(cx - 340, roof, cx + 340, roof + 44, e["shelter"], r=10)
    cv.rect(cx - 340, roof - 12, cx + 340, roof + 6, e["snowcap"], r=8)
    for sd in (-1, 1): cv.rect(cx + sd * 322 - 12, roof, cx + sd * 322 + 12, ground, e["shelter"])
    if sign: sign_pole(cv, e, cx + 420, ground)

def bench(cv, e, cx, ground=1010):
    cv.rect(cx - 230, ground - 190, cx + 230, ground - 168, e["bench"], r=6)
    for sd in (-1, 1): cv.rect(cx + sd * 190 - 8, ground - 170, cx + sd * 190 + 8, ground - 40, e["shelter"])

def sign_pole(cv, e, px, ground=1010):
    cv.rect(px - 8, 340, px + 8, ground + 10, e["pole"])
    cv.rect(px - 52, 330, px + 52, 446, e["sign"], r=16)
    cv.rect(px - 30, 360, px + 30, 400, e["signmark"], r=8)
    cv.ell(px - 18, 404, 8, 8, e["signmark"]); cv.ell(px + 18, 404, 8, 8, e["signmark"])

def street_lamp(cv, e, x, ground=1010, thermal=False):
    cv.rect(x - 9, 300, x + 9, ground + 6, e["pole"])
    cv.line([(x, 304), (x + 60, 290)], e["pole"], 12)
    if thermal:
        add_heat(cv, lambda c: c.ell(x + 66, 316, 70, 60, e["lamp_glow"]), 24)
    cv.ell(x + 66, 306, 30, 18, e["lamp"])

def demo():
    from ..core import Cv
    from ..scenes.street import env_pal
    cv = Cv(1080, 1080, 1, "RGB", (238, 242, 248)); e = env_pal(False)
    bus_shelter(cv, e, 440, 1000); street_lamp(cv, e, 60, 1000)
    return cv.out().resize((420, 420))
