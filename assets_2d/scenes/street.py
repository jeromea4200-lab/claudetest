"""Night city street: environment palette (flat / thermal / dusk), sky + snowy ground with a curb, road and
snowbanks in the foreground, and a scrolling row of buildings with lit windows (off = horizontal scroll in px)."""
import random
from ..core import Cv, vgrad, hexc
from ..effects.thermal import th

def env_pal(thermal, dusk=False):
    if thermal:
        return dict(sky0=th(0.02), sky1=th(0.09), ground=th(0.15), drift=th(0.19), build=th(0.13), build2=th(0.17),
                    win=th(0.46), shelter=th(0.22), glass=th(0.10), bench=th(0.2), pole=th(0.21), sign=th(0.24),
                    signmark=th(0.3), lamp=th(0.86), lamp_glow=th(0.36), tree=th(0.11), tree2=th(0.14), snowcap=th(0.17),
                    bleach=th(0.2), bleach2=th(0.16), crowd=th(0.66), crowd2=th(0.5), fence=th(0.2), pile=th(0.18),
                    shovel=th(0.2), blade=th(0.22), road=th(0.09), curb=th(0.2), dash=th(0.16))
    sky0, sky1 = (hexc("1b2a4a"), hexc("cf7f6b")) if dusk else (hexc("1b2a4a"), hexc("3c5079"))
    return dict(sky0=sky0, sky1=sky1, ground=hexc("eef3fa"), drift=hexc("dbe4f1"), build=hexc("2a3a5e"), build2=hexc("324570"),
                win=hexc("ffcf73"), shelter=hexc("44556f"), glass=hexc("9fb9d6"), bench=hexc("6b4f3a"), pole=hexc("56657d"),
                sign=hexc("2f8f6a"), signmark=(255, 255, 255), lamp=hexc("ffd98a"), lamp_glow=hexc("ffcf73"),
                tree=hexc("2f5a4f"), tree2=hexc("3b6d5f"), snowcap=hexc("eef3fa"), bleach=hexc("8a9bb5"), bleach2=hexc("6d7f9c"),
                crowd=hexc("c0607a"), crowd2=hexc("e0a040"), fence=hexc("7d8aa3"), pile=hexc("e3eaf5"), shovel=hexc("8a5a3c"),
                blade=hexc("9aa7b8"), road=hexc("3e4a63"), curb=hexc("9aa8bf"), dash=hexc("d9e2ef"))

GROUND = 1010
CURB = 1420
def sky_ground(cv, e, ground=GROUND, off=0.0):
    g = vgrad(cv.im.width, int(ground * cv.k), e["sky0"], e["sky1"], cv.mode)
    cv.im.paste(g, (0, 0))
    cv.rect(0, ground, cv.w, cv.h, e["ground"])
    for k in range(6):
        cx = (k * 397 + 120) % (cv.w + 300) - 150
        cv.ell(cx, ground + 40 + (k % 3) * 70, 260, 26, e["drift"])
    # foreground: curb, road with lane dashes, snowbanks along the curb
    cv.rect(0, CURB, cv.w, cv.h, e["road"])
    cv.rect(0, CURB - 6, cv.w, CURB + 14, e["curb"])
    for k in range(-1, int(cv.w / 220) + 2):
        x = k * 220 - (off * 1.6) % 220
        cv.rect(x, 1690, x + 120, 1706, e["dash"], r=6)
    for k in range(-1, int(cv.w / 300) + 3):
        x = k * 300 - (off * 1.25) % 300 + 60
        cv.ell(x, CURB - 4, 120 + 30 * (k % 2), 30, e["ground"])

def buildings(cv, e, off=0.0, ground=GROUND):
    rnd = random.Random(11)
    blocks = []
    x = -200
    while x < 2400:
        bw = rnd.randint(170, 280); bh = rnd.randint(260, 470); blocks.append((x, bw, bh, rnd.random())); x += bw + rnd.randint(16, 50)
    span = 2600
    for bx, bw, bh, r in blocks:
        xx = (bx - off) % span - 300
        if xx > cv.w + 50 or xx + bw < -50: continue
        top = ground - bh
        cv.rect(xx, top, xx + bw, ground, e["build"] if r < 0.5 else e["build2"])
        # lit windows are chosen per building/row/column (not by screen position), so they stay steady while scrolling
        for i, wy in enumerate(range(int(top) + 36, ground - 60, 74)):
            for j, dx in enumerate(range(26, bw - 40, 64)):
                if random.Random(bx * 7919 + i * 131 + j).random() < 0.55:
                    cv.rect(xx + dx, wy, xx + dx + 30, wy + 40, e["win"], r=4)


def demo():
    cv = Cv(1080, 1920, 1, "RGB"); e = env_pal(False)
    sky_ground(cv, e); buildings(cv, e)
    return cv.out().crop((0, 300, 1080, 1620)).resize((420, 513)).crop((0, 0, 420, 420))
