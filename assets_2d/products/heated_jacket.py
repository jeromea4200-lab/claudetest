"""Black quilted hooded heated puffer jacket (from the heated jacket listing: hood, quilting, full zip, small square
logo button on the left chest, carbon-fibre pads at the collar, back and both front pockets).
- wear(): pose keys that dress the house character in it (front or side view)
- FLAT colours / thermal_palette(): how it looks in flat colour and in the thermal-camera view
- zone_glow_thermal() / zone_glow_flat(): the heated zones glowing, at a heat level (low / medium / high)
LEVELS mirror the listing: LOW blue light 95 F, MEDIUM white light 113 F, HIGH red light 131 F."""
import math
from PIL import Image, ImageDraw, ImageFilter
from ..core import hexc
from ..effects.thermal import th, add_heat

FLAT = dict(coat=hexc("1d1f24"), line=hexc("2b2e35"), zip=hexc("3a3d45"), button=hexc("3a3d45"), hood=hexc("24262c"))
LEVELS = {"low": dict(temp_f=95, light=(70, 90, 255), k=0.5), "medium": dict(temp_f=113, light=(245, 245, 245), k=0.75),
          "high": dict(temp_f=131, light=(255, 50, 40), k=1.0)}
GLOW = hexc("ff7a1a"); GLOW2 = hexc("ffb347")

def wear(hood_down=True):
    """pose keys for person_front / person_side"""
    return dict(coat="puffer", hood_down=hood_down, chest_button=True)

def thermal_palette(level="high"):
    """thermal palette of the house character wearing the jacket switched on (warm core, cooler legs)"""
    from ..characters.house import th_pal
    d = (1 - LEVELS[level]["k"]) * 0.16
    return th_pal(coat=0.70 - d, face=0.88, hand=0.60 - d * 0.5, legs=0.36, head=0.48, scarf=0.62 - d)

def zone_glow_thermal(cv, A, s, t, level="high", rings=True):
    """thermal: even warm core, brightest at the pads (pockets, collar), optional warm rings flowing outward.
    A = anchors from person_front, s = character scale, t = frame number."""
    u = s; d = (1 - LEVELS[level]["k"]) * 0.2
    def core(c):
        cx, cy = A["core"]
        c.ell(cx, cy, 104 * u, 170 * u, th(0.80 - d))
    add_heat(cv, core, 26)
    def pads(c):
        for px, py in A["pockets"]:
            c.rect(px - 30 * u, py - 64 * u, px + 30 * u, py + 34 * u, th(0.95 - d), r=10 * u)
        c.rect(A["neck"][0] - 40 * u, A["neck"][1] - 8 * u, A["neck"][0] + 40 * u, A["neck"][1] + 8 * u, th(0.9 - d), r=6 * u)
    add_heat(cv, pads, 5)
    if rings:
        def rg(c):
            cx, cy = A["core"]
            for k in range(3):
                fr_ = ((t * 3.2 + k * 70) % 210) / 210
                r = 150 * u + 230 * u * fr_
                c.arc(cx, cy, r, r * 1.45, 0, 360, th((0.42 - d) * (1 - fr_) ** 1.5), 22 * u)
        add_heat(cv, rg, 12)

def zone_glow_flat(base, A, t, level="high", scale=1.0, button_light=False, chest=None, zones=None):
    """flat colour: soft pulsing orange glow at the pads, seen through the jacket (base = RGBA frame).
    zones: dict of 0..1 strengths for "collar", "back" (rim glow around the torso), "pockets", "core" (warm glow
    spreading over the torso); default = collar + pockets at full strength.
    button_light draws the level LED on the chest button (chest = button centre)."""
    z = dict(collar=1.0, back=0.0, pockets=1.0, core=0.0)
    if zones: z.update(zones)
    k = LEVELS[level]["k"]; u = scale / 0.72
    pulse = 0.8 + 0.2 * math.sin(t * 0.15)
    if z["back"] > 0.01 or z["core"] > 0.01:
        gb = Image.new("RGBA", base.size, (0, 0, 0, 0)); db = ImageDraw.Draw(gb)
        cx, cy = A["core"]
        if z["back"] > 0.01:
            db.ellipse((cx - 150 * u, cy - 210 * u, cx + 150 * u, cy + 190 * u), fill=GLOW + (int(70 * z["back"] * pulse * k),))
        if z["core"] > 0.01:
            db.ellipse((cx - 95 * u, cy - 150 * u, cx + 95 * u, cy + 150 * u), fill=GLOW2 + (int(95 * z["core"] * pulse * k),))
        base.alpha_composite(gb.filter(ImageFilter.GaussianBlur(34 * u)))
    gl = Image.new("RGBA", base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(gl)
    for px, py in A["pockets"]:
        d.rounded_rectangle((px - 22 * u, py - 46 * u, px + 22 * u, py + 24 * u), radius=10 * u, fill=GLOW + (int(150 * pulse * k * z["pockets"]),))
    d.rounded_rectangle((A["neck"][0] - 28 * u, A["neck"][1] - 6 * u, A["neck"][0] + 28 * u, A["neck"][1] + 6 * u), radius=5 * u,
                        fill=GLOW2 + (int(120 * pulse * k * z["collar"]),))
    base.alpha_composite(gl.filter(ImageFilter.GaussianBlur(10 * u)))
    if button_light and chest:
        c = LEVELS[level]["light"]; r = 5 * u
        ImageDraw.Draw(base).ellipse((chest[0] - r, chest[1] - r, chest[0] + r, chest[1] + r), fill=c + (255,))

def button_center(A, s):
    """centre of the chest logo button from person_front anchors"""
    return (A["neck"][0] + 57 * s, A["sy"] + 95 * s)

def demo():
    from ..core import Cv
    from ..characters.house import person_front, flat_pal
    from ..effects.thermal import thermal_rgb
    cv = Cv(210, 420, 2, "RGB", (238, 242, 248))
    A = person_front(cv, 105, 410, 0.42, flat_pal("hero_heated"), dict(wear(), mouth="smile", shoulder_drop=1))
    left = cv.out().convert("RGBA"); zone_glow_flat(left, A, 0, scale=0.42, button_light=True, chest=button_center(A, 0.42))
    tc = Cv(210, 420, 1, "L", th(0.08))
    B = person_front(tc, 105, 410, 0.42, thermal_palette(), dict(wear(), mouth="smile", shoulder_drop=1))
    zone_glow_thermal(tc, B, 0.42, 10)
    out = Image.new("RGB", (420, 420)); out.paste(left.convert("RGB"), (0, 0)); out.paste(thermal_rgb(tc.im), (210, 0))
    return out
