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

def hand_warmer_glow_flat(base, pockets, t, s=1.0, amount=1.0, hands=None):
    """flat colour, hands in pockets: warm light spilling out around each pocket opening (never over the glove,
    so the hands stay sharp), a warm rim on the pocket edge, and smooth little heat lines rising.
    base = RGBA frame; hands = hand points from person_front (default: the pocket anchors)."""
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
    import math
    pts = hands or pockets
    pulse = 0.85 + 0.15 * math.sin(t * 0.2)
    W_, H_ = base.size
    gl = Image.new("RGBA", base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(gl)
    for px, py in pts:
        d.ellipse((px - 52 * s, py - 30 * s, px + 52 * s, py + 40 * s), fill=(255, 150, 50, int(120 * pulse * amount)))
    gl = gl.filter(ImageFilter.GaussianBlur(10 * s))
    # keep the gloves clean: no glow over the hand circles (crisp mask, drawn at 2x)
    S = 2
    hole = Image.new("L", (W_ * S, H_ * S), 255); dh = ImageDraw.Draw(hole)
    for px, py in pts:
        r = 25 * s; cy = py - 4 * s
        dh.ellipse(((px - r) * S, (cy - r) * S, (px + r) * S, (cy + r) * S), fill=0)
        dh.rectangle(((px - r - 2) * S, (py + 2 * s) * S, (px + r + 2) * S, (py + 30 * s) * S), fill=255)   # pocket stays lit
    hole = hole.resize((W_, H_), Image.LANCZOS)
    gl.putalpha(ImageChops.multiply(gl.split()[3], hole))
    base.alpha_composite(gl)
    # warm rim on the pocket opening + smooth heat lines (2x for smooth edges)
    hl = Image.new("RGBA", (W_ * S, H_ * S), (0, 0, 0, 0)); d = ImageDraw.Draw(hl)
    for px, py in pts:
        d.line([((px - 34 * s) * S, (py + 3 * s) * S), ((px + 34 * s) * S, (py + 3 * s) * S)], fill=(255, 170, 70, int(230 * amount)), width=int(4 * s * S))
        for k in (-1, 0, 1):
            ph = (t * 0.05 + (k + 1) * 0.33) % 1.0
            x0 = px + k * 22 * s; y0 = py - 34 * s - ph * 30 * s
            a = int(220 * amount * math.sin(math.pi * ph))
            wave = [(x0 + 4 * s * math.sin(q * 0.55 + t * 0.25 + k), y0 - q * 2.2 * s) for q in range(14)]
            d.line([(x * S, y * S) for x, y in wave], fill=(255, 150, 50, a), width=int(3.5 * s * S), joint="curve")
    base.alpha_composite(hl.resize((W_, H_), Image.LANCZOS))

def demo():
    from ..core import Cv
    from ..characters.house import person_front, flat_pal
    from ..characters.poses import pockets_pose
    cv = Cv(420, 420, 2, "RGB", (27, 42, 74))
    A = person_front(cv, 210, 760, 0.85, flat_pal(), pockets_pose())
    base = cv.out().convert("RGBA"); hand_warmer_glow_flat(base, A["pockets"], 0, 0.85, hands=A["hands"])
    return base.convert("RGB")
