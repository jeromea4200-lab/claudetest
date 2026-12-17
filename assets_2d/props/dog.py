"""Dog (side view, walking right) and a sagging lead from a hand to its collar."""
import math
from ..core import hexc
from ..characters.ik import limb_dir
from ..effects.thermal import th

DOG_FLAT = dict(dog=hexc("c98a4b"), dog2=hexc("a86f39"), dognose=hexc("2b2222"), collar=hexc("d0483f"))
DOG_TH = dict(dog=th(0.74), dog2=th(0.66), dognose=th(0.5), collar=th(0.3))

def dog_side(cv, x, y, s, pal, phase):
    """x, y = ground point under the body; phase advances ~0.5 per frame. Returns {collar, body}."""
    u = s
    bob = abs(math.sin(phase)) * 6 * u
    body = (x, y - 128 * u - bob)
    for k, (dx, ph) in enumerate(((-62, phase + math.pi), (54, phase), (-48, phase), (68, phase + math.pi))):
        col = pal["dog2"] if k < 2 else pal["dog"]
        top = (body[0] + dx * u, body[1] + 18 * u)
        a = 0.45 * math.sin(ph)
        kn = limb_dir(top, a, 55 * u); ft = limb_dir(kn, a * 0.4 - 0.1, 55 * u)
        cv.line([top, kn, ft], col, 22 * u)
    tail = math.sin(phase * 2.2) * 0.35
    cv.line([(x - 84 * u, body[1] - 14 * u), (x - 120 * u, body[1] - 60 * u + tail * 30 * u), (x - 128 * u + tail * 20 * u, body[1] - 96 * u)], pal["dog"], 16 * u)
    cv.ell(body[0], body[1], 96 * u, 44 * u, pal["dog"])
    head = (x + 100 * u, body[1] - 52 * u)
    cv.ell(head[0], head[1], 42 * u, 40 * u, pal["dog"])
    cv.ell(head[0] + 40 * u, head[1] + 12 * u, 30 * u, 18 * u, pal["dog"])
    cv.ell(head[0] + 66 * u, head[1] + 6 * u, 9 * u, 8 * u, pal["dognose"])
    cv.poly([(head[0] - 24 * u, head[1] - 26 * u), (head[0] - 8 * u, head[1] - 30 * u), (head[0] - 22 * u, head[1] + 24 * u + bob), (head[0] - 36 * u, head[1] + 10 * u + bob)], pal["dog2"])
    cv.ell(head[0] + 14 * u, head[1] - 8 * u, 6 * u, 7 * u, pal["dognose"])
    collar = (head[0] - 30 * u, head[1] + 30 * u)
    cv.ell(collar[0], collar[1], 12 * u, 22 * u, pal["collar"])
    return dict(collar=collar, body=body)

def lead(cv, hand, collar, t, fill, width=5, sag=40):
    """dog lead from the hand to the collar, sagging and swaying gently"""
    mid = ((hand[0] + collar[0]) / 2, max(hand[1], collar[1]) + sag + 10 * math.sin(t * 0.3))
    cv.line([hand, mid, collar], fill, width)

def demo():
    from ..core import Cv
    from ..characters.house import person_side, flat_pal
    cv = Cv(420, 420, 2, "RGB", (238, 242, 248))
    P = person_side(cv, 130, 410, 0.4, flat_pal(), 1.0, 0.85, dict(leash_hand=True))
    D = dog_side(cv, 300, 410, 0.55, DOG_FLAT, 2.0)
    lead(cv, P["hand"], D["collar"], 0, hexc("2d3142"), 3, 20)
    return cv.out()
