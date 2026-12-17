"""Hand warmers in the pockets, thermal view: one small hot dot per pocket with a soft halo (rest stays cold)."""
from ..effects.thermal import add_heat, th

def hand_warmer_heat(cv, pockets, r=24, halo=44, dy=6):
    """pockets: [(x, y)] pocket anchors from person_front"""
    def dots(c):
        for px, py in pockets: c.ell(px, py + dy, r, r, th(0.98))
    def hal(c):
        for px, py in pockets: c.ell(px, py + dy, halo, halo, th(0.62))
    add_heat(cv, hal, 10); add_heat(cv, dots, 3)

def demo():
    from ..core import Cv
    from ..effects.thermal import thermal_rgb
    from ..characters.house import person_front, th_pal
    from ..characters.poses import pockets_pose
    cv = Cv(420, 420, 1, "L", th(0.08))
    A = person_front(cv, 210, 410, 0.42, th_pal(coat=0.29, face=0.84, hand=0.34), pockets_pose())
    hand_warmer_heat(cv, A["pockets"], 12, 22, 3)
    return thermal_rgb(cv.im)
