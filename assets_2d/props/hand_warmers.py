"""Hand warmers in the pockets: thermal view (hot dot + halo per pocket) or flat colour (small soft orange glow
at each pocket, pulsing gently). Only the hands get warm; the rest stays cold."""
from ..effects.thermal import add_heat, th

def hand_warmer_heat(cv, pockets, r=24, halo=44, dy=6):
    """pockets: [(x, y)] pocket anchors from person_front"""
    def dots(c):
        for px, py in pockets: c.ell(px, py + dy, r, r, th(0.98))
    def hal(c):
        for px, py in pockets: c.ell(px, py + dy, halo, halo, th(0.62))
    add_heat(cv, hal, 10); add_heat(cv, dots, 3)

def hand_warmer_glow_flat(base, pockets, t, s=1.0, amount=1.0):
    """flat colour: soft warm glow at the hands in the pockets (base = RGBA frame)"""
    from PIL import Image, ImageDraw, ImageFilter
    import math
    gl = Image.new("RGBA", base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(gl)
    pulse = 0.85 + 0.15 * math.sin(t * 0.2)
    for px, py in pockets:
        r = 40 * s
        d.ellipse((px - r, py - r * 0.8, px + r, py + r * 0.8), fill=(255, 140, 40, int(170 * pulse * amount)))
        r2 = 16 * s
        d.ellipse((px - r2, py - r2 * 0.7, px + r2, py + r2 * 0.7), fill=(255, 210, 120, int(220 * pulse * amount)))
    base.alpha_composite(gl.filter(ImageFilter.GaussianBlur(14 * s)))

def demo():
    from ..core import Cv
    from ..characters.house import person_front, flat_pal
    from ..characters.poses import pockets_pose
    cv = Cv(420, 420, 2, "RGB", (27, 42, 74))
    A = person_front(cv, 210, 760, 0.85, flat_pal(), pockets_pose())
    base = cv.out().convert("RGBA"); hand_warmer_glow_flat(base, A["pockets"], 0, 0.85)
    return base.convert("RGB")
