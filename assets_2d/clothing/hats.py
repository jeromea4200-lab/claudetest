"""Knit beanie with pom-pom (the house character's signature hat), front and side views."""

def beanie_front(cv, x, hy, u, pal):
    cv.chord(x, hy - 18 * u, 68 * u, 64 * u, 180, 360, pal["beanie"])
    cv.rect(x - 70 * u, hy - 40 * u, x + 70 * u, hy - 12 * u, pal["beanie2"], r=12 * u)
    cv.ell(x, hy - 88 * u, 20 * u, 19 * u, pal["pom"])

def beanie_side(cv, x, hy, u, pal):
    """x = body centre line of the side-view character (facing right)"""
    cv.chord(x + 10 * u, hy - 18 * u, 68 * u, 62 * u, 180, 360, pal["beanie"])
    cv.rect(x - 58 * u, hy - 40 * u, x + 80 * u, hy - 12 * u, pal["beanie2"], r=12 * u)
    cv.ell(x - 8 * u, hy - 86 * u, 19 * u, 18 * u, pal["pom"])

def demo():
    from ..core import Cv
    from ..characters.house import flat_pal
    cv = Cv(420, 420, 2, "RGB", (238, 242, 248)); p = flat_pal()
    cv.ell(130, 250, 64 * 1.3, 72 * 1.3, p["skin"]); beanie_front(cv, 130, 250, 1.3, p)
    cv.ell(310, 250, 62 * 1.1, 70 * 1.1, p["skin"]); beanie_side(cv, 296, 250, 1.1, p)
    return cv.out()
