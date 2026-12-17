"""Thermal-camera look: draw a heat map (Cv mode "L", values 0..255) then colour it with the thermal palette.
Cold #2a1b6b -> #3d5bd9 -> #7fd3ff -> purple -> warm #ff3d00 -> #ff8a00 -> #ffd23f (hottest = pale yellow)."""
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from ..core import Cv, clamp, hexc, lerpc

STOPS = [(0.0, "#100a28"), (0.12, "#2a1b6b"), (0.28, "#3d5bd9"), (0.41, "#7fd3ff"), (0.49, "#a94bc9"),
         (0.57, "#ff3d00"), (0.70, "#ff8a00"), (0.85, "#ffd23f"), (1.0, "#fff3c2")]

def _lut(stops):
    st = [(v, hexc(c)) for v, c in stops]; out = []
    for i in range(256):
        v = i / 255
        for (v0, c0), (v1, c1) in zip(st, st[1:]):
            if v0 <= v <= v1: out.append(lerpc(c0, c1, (v - v0) / (v1 - v0))); break
    return out
LUT = _lut(STOPS)
LUT_R, LUT_G, LUT_B = [c[0] for c in LUT], [c[1] for c in LUT], [c[2] for c in LUT]

def th(v):
    """heat 0..1 -> heat-map value 0..255"""
    return int(round(clamp(v) * 255))

def thermal_rgb(heat, blur=2.6):
    """colour an "L" heat map with the thermal palette (soft blur first, like a real thermal camera)"""
    if blur: heat = heat.filter(ImageFilter.GaussianBlur(blur))
    return Image.merge("RGB", (heat.point(LUT_R), heat.point(LUT_G), heat.point(LUT_B)))

def thermal_color(v): return LUT[th(v)]

def add_heat(cv, draw_fn, blur):
    """draw extra heat on a separate layer, blur it, and merge with 'lighter' (max) into cv"""
    lay = Cv(cv.w, cv.h, 1, "L", 0); draw_fn(lay)
    im = lay.im.filter(ImageFilter.GaussianBlur(blur)) if blur else lay.im
    cv.im = ImageChops.lighter(cv.im, im); cv.d = ImageDraw.Draw(cv.im)

def demo():
    cv = Cv(420, 420, 1, "L")
    for x in range(420): cv.rect(x, 0, x + 1, 120, int(x * 255 / 419))
    add_heat(cv, lambda c: c.ell(210, 280, 110, 110, th(0.95)), 40)
    return thermal_rgb(cv.im, blur=0)
