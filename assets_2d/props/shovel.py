"""Snow shovel: a held shovel with a scoop-and-toss cycle (grip points for both hands) and a shovel stuck in snow."""
import math
from ..core import lerp, hexc

SHOVEL_FLAT = dict(shovel=hexc("8a5a3c"), blade=hexc("9aa7b8"), pile=hexc("e3eaf5"))

def shovel_geo(x, y, s, t):
    """character at ground point (x, y), scale s; t in cycles (0..1 repeats). Returns grip G, blade B, lower-hand
    grip, and p (0 = scoop, 1 = toss). Hands: left hand at G, right hand at the lower grip (both within reach)."""
    p = 0.5 - 0.5 * math.cos(t * math.tau)
    G = (x + lerp(18, -22, p) * s, y - lerp(500, 610, p) * s)
    B = (x + lerp(200, 150, p) * s, y - lerp(70, 400, p) * s)
    lo = (lerp(G[0], B[0], 0.3), lerp(G[1], B[1], 0.3))
    return G, B, lo, p

def draw_shovel(c, G, B, p, pal):
    """handle from G to B, blade at B, snow tossed off the blade near the top of the swing"""
    c.line([G, B], pal["shovel"], 11)
    ang = math.atan2(B[1] - G[1], B[0] - G[0]); nx, ny = -math.sin(ang), math.cos(ang)
    c.poly([(B[0] + nx * 40, B[1] + ny * 40), (B[0] - nx * 40, B[1] - ny * 40),
            (B[0] - nx * 34 + math.cos(ang) * 60, B[1] - ny * 34 + math.sin(ang) * 60),
            (B[0] + nx * 34 + math.cos(ang) * 60, B[1] + ny * 34 + math.sin(ang) * 60)], pal["blade"])
    if p > 0.6:
        for k in range(5):
            c.ell(B[0] + 20 + k * 22 * p, B[1] - 40 - k * 18 * p, 12, 10, pal["pile"])

def stuck_shovel(cv, x, ground, pal):
    """a shovel standing upright in the snow"""
    cv.line([(x, ground + 10), (x, ground - 470)], pal["shovel"], 12)
    cv.poly([(x - 30, ground + 10), (x + 30, ground + 10), (x + 26, ground - 60), (x - 26, ground - 60)], pal["blade"])

def demo():
    from ..core import Cv
    from ..characters.house import person_front, flat_pal
    from ..products.heated_jacket import wear
    cv = Cv(420, 420, 2, "RGB", (238, 242, 248))
    G, B, lo, p = shovel_geo(150, 410, 0.42, 0.45)
    person_front(cv, 150, 410, 0.42, flat_pal("hero_heated"), dict(wear(), hands=(G, lo), bend=1, prop=lambda c: draw_shovel(c, G, B, p, SHOVEL_FLAT)))
    stuck_shovel(cv, 340, 410, SHOVEL_FLAT)
    return cv.out()
