"""Core helpers: frame constants, colours, easing, noise, the supersampled canvas, gradients, shadows and fonts."""
import math, os, random
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter

LIB = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30                      # TikTok 9:16 frame
SAFE = (54, 130, 940, 1590)                     # x0, y0, x1, y1 of the TikTok safe area
FONT_XB = f"{LIB}/fonts/Poppins-ExtraBold.ttf"
FONT_B = f"{LIB}/fonts/Poppins-Bold.ttf"
FONT_BLACK = f"{LIB}/fonts/Poppins-Black.ttf"
YEL = (255, 212, 31); WHITE = (255, 255, 255); INK = (22, 24, 30)


def hexc(s): s = s.lstrip("#"); return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def lerpc(a, b, t): return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(len(a)))
def darker(c, k=0.85):
    """darken an RGB tuple, or a heat value (int) for thermal drawing"""
    return tuple(int(v * k) for v in c) if isinstance(c, tuple) else int(c * k)

# easing (all clamp t to 0..1)
def ease_io(t): t = clamp(t); return t * t * (3 - 2 * t)
def ease_out(t): t = clamp(t); return 1 - (1 - t) ** 3
def ease_in(t): t = clamp(t); return t ** 3
def ease_out_back(t, s=1.7): t = clamp(t) - 1; return t * t * ((s + 1) * t + s) + 1

# deterministic noise
def noise1(i, seed=0): return random.Random(i * 7919 + seed * 104729).uniform(-1, 1)
def smooth_noise(x, seed=0):
    i = math.floor(x); f = x - i; f = f * f * (3 - 2 * f)
    return lerp(noise1(i, seed), noise1(i + 1, seed), f)


class Cv:
    """Canvas that draws in output-pixel units. k>1 supersamples (out() downsamples with LANCZOS for smooth edges).
    mode "RGB" for flat colour art, "L" for thermal heat maps (fills are 0..255 heat values)."""
    def __init__(s, w, h, k=1, mode="L", bg=0):
        s.w, s.h, s.k, s.mode = w, h, k, mode
        s.im = Image.new(mode, (int(w * k), int(h * k)), bg)
        s.d = ImageDraw.Draw(s.im)
    def P(s, pts): return [(x * s.k, y * s.k) for x, y in pts]
    def poly(s, pts, fill): s.d.polygon(s.P(pts), fill=fill)
    def ell(s, cx, cy, rx, ry, fill, outline=None, width=0):
        k = s.k; s.d.ellipse(((cx - rx) * k, (cy - ry) * k, (cx + rx) * k, (cy + ry) * k), fill=fill,
                             outline=outline, width=int(width * k))
    def circ(s, c, r, fill): s.ell(c[0], c[1], r, r, fill)
    def rect(s, x0, y0, x1, y1, fill, r=0):
        k = s.k; box = (x0 * k, y0 * k, x1 * k, y1 * k)
        if r: s.d.rounded_rectangle(box, radius=r * k, fill=fill)
        else: s.d.rectangle(box, fill=fill)
    def line(s, pts, fill, w, caps=True):
        s.d.line(s.P(pts), fill=fill, width=max(1, int(round(w * s.k))), joint="curve")
        if caps:
            for p in (pts[0], pts[-1]): s.ell(p[0], p[1], w / 2, w / 2, fill)
    def arc(s, cx, cy, rx, ry, a0, a1, fill, w):
        k = s.k; s.d.arc(((cx - rx) * k, (cy - ry) * k, (cx + rx) * k, (cy + ry) * k), a0, a1, fill=fill, width=max(1, int(w * k)))
    def chord(s, cx, cy, rx, ry, a0, a1, fill):
        k = s.k; s.d.chord(((cx - rx) * k, (cy - ry) * k, (cx + rx) * k, (cy + ry) * k), a0, a1, fill=fill)
    def out(s): return s.im if s.k == 1 else s.im.resize((s.w, s.h), Image.LANCZOS)


@lru_cache(maxsize=8)
def vgrad(w, h, c0, c1, mode):
    """vertical gradient image (cached). mode "L" takes heat ints, "RGB" takes colour tuples."""
    g = Image.linear_gradient("L").resize((w, h))
    if mode == "L":
        return g.point(lambda v: int(c0 + (c1 - c0) * v / 255))
    a = Image.new("RGB", (w, h), c0); b = Image.new("RGB", (w, h), c1)
    return Image.composite(b, a, g)


def shadowed(base, layer, xy, blur=10, off=(0, 6), alpha=90):
    """paste an RGBA layer onto base with a soft single-tone drop shadow"""
    a = layer.split()[3].point(lambda v: v * alpha // 255)
    pad = blur * 3
    sh = Image.new("RGBA", (layer.width + 2 * pad, layer.height + 2 * pad), (0, 0, 0, 0))
    sh.paste((0, 0, 0, 255), (pad, pad), a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(sh, (int(round(xy[0] - pad + off[0])), int(round(xy[1] - pad + off[1]))))
    base.alpha_composite(layer, (int(round(xy[0])), int(round(xy[1]))))

def with_alpha(im, a):
    if a >= 0.999: return im
    im = im.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * a))); return im

def scaled(im, s):
    if abs(s - 1) < 1e-3: return im
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)

def font(path, sz): return _font(path, int(sz))
@lru_cache(maxsize=64)
def _font(path, sz): return ImageFont.truetype(path, sz)


def demo():
    """easing curves + palette swatches"""
    im = Image.new("RGB", (420, 420), (245, 246, 250)); d = ImageDraw.Draw(im)
    for i, (fn, c) in enumerate(((ease_io, (60, 120, 220)), (ease_out, (230, 120, 40)), (ease_out_back, (40, 170, 90)))):
        pts = [(30 + 360 * t / 60, 300 - 220 * fn(t / 60)) for t in range(61)]
        d.line(pts, fill=c, width=5)
    for i, c in enumerate((YEL, INK, hexc("1b2a4a"), hexc("eef3fa"), hexc("ff7a1a"), hexc("ffb347"))):
        d.rounded_rectangle((30 + i * 62, 340, 80 + i * 62, 390), radius=10, fill=c, outline=(200, 200, 210))
    return im
