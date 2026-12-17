"""Snowy yard for outdoor work: street backdrop with a heap of shovelled snow on the left."""
from .street import sky_ground, buildings

def snowy_yard(cv, e, build_off=500, pile_x=130, pile_y=1150):
    sky_ground(cv, e); buildings(cv, e, off=build_off)
    snow_pile(cv, e, pile_x, pile_y)

def snow_pile(cv, e, x, y):
    cv.ell(x, y, 150, 70, e["pile"]); cv.ell(x + 20, y - 40, 90, 50, e["pile"])

def demo():
    from ..core import Cv
    from .street import env_pal
    cv = Cv(1080, 1920, 1, "RGB"); snowy_yard(cv, env_pal(False))
    return cv.out().crop((0, 300, 1080, 1620)).resize((420, 513)).crop((0, 0, 420, 420))
