"""Red scarf (the house character's signature), front view with hanging tail and side view with a flapping tail."""
import math

def scarf_front(cv, x, sy, u, pal):
    cv.rect(x - 66 * u, sy - 28 * u, x + 66 * u, sy + 10 * u, pal["scarf"], r=18 * u)
    cv.rect(x - 46 * u, sy - 4 * u, x - 16 * u, sy + 120 * u, pal["scarf2"], r=10 * u)

def scarf_side(cv, x, shy, u, pal, phase=0.0):
    """x = body centre line, shy = shoulder y; the tail flaps behind with the walk phase"""
    cv.rect(x - 40 * u, shy - 36 * u, x + 56 * u, shy + 2 * u, pal["scarf"], r=16 * u)
    sw_ = math.sin(phase * 1.3) * 10 * u
    cv.poly([(x - 36 * u, shy - 28 * u), (x - 70 * u, shy + 30 * u + sw_), (x - 46 * u, shy + 40 * u + sw_), (x - 20 * u, shy - 10 * u)], pal["scarf2"])

def demo():
    from ..core import Cv
    from ..characters.house import flat_pal
    cv = Cv(420, 420, 2, "RGB", (238, 242, 248)); p = flat_pal()
    scarf_front(cv, 130, 180, 1.3, p); scarf_side(cv, 300, 200, 1.3, p, 1.0)
    return cv.out()
