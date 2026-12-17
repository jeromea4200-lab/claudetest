"""Heat wisps (thermal): soft blobs that leave warm from given points and fade cold as they rise."""
import math, random
from .thermal import add_heat, th

def wisps(cv, sources, t, strength=1.0, seed=1, rate=1.0):
    """sources: [(x, y, spread)], t: frame number (loops every 34/rate frames)"""
    def dr(c):
        for si, (sx, sy, spread) in enumerate(sources):
            for k in range(7):
                per = 34 / rate
                age = ((t + k * per / 7 + si * 5) % per) / per
                rnd = random.Random(seed * 1000 + si * 50 + k + int((t + k * per / 7 + si * 5) // per) * 7)
                x = sx + rnd.uniform(-spread, spread) + math.sin(age * 5 + k) * 18 * age
                y = sy - age * 300 - 10
                r = 10 + 34 * age
                v = (0.58 - 0.46 * age) * strength
                c.ell(x, y, r, r * 1.2, th(v))
    add_heat(cv, dr, 9)

def demo():
    from ..core import Cv
    from .thermal import thermal_rgb
    cv = Cv(420, 420, 1, "L", th(0.05))
    cv.ell(210, 380, 90, 60, th(0.7))
    wisps(cv, [(170, 340, 20), (250, 340, 20)], 12)
    return thermal_rgb(cv.im)
