# Shared 2D drawing helpers: canvas with supersampling, thermal colour map, whole-body characters with
# fixed-length two-segment limbs (2-bone IK), scenery, snow, and TikTok overlays (pills, cards, captions).
import math, os, random
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
FONT_XB = f"{ROOT}/assets/fonts/Poppins-ExtraBold.ttf"
FONT_B = f"{ROOT}/assets/fonts/Poppins-Bold.ttf"
LST = f"{ROOT}/assets/listing"
YEL = (255, 212, 31); WHITE = (255, 255, 255); INK = (22, 24, 30)
SAFE = (54, 130, 940, 1590)          # x0, y0, x1, y1 of the TikTok safe area


def hexc(s): s = s.lstrip("#"); return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def lerpc(a, b, t): return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(len(a)))
def ease_io(t): t = clamp(t); return t * t * (3 - 2 * t)
def ease_out(t): t = clamp(t); return 1 - (1 - t) ** 3
def ease_in(t): t = clamp(t); return t ** 3
def ease_out_back(t, s=1.7): t = clamp(t) - 1; return t * t * ((s + 1) * t + s) + 1
def noise1(i, seed=0): return random.Random(i * 7919 + seed * 104729).uniform(-1, 1)
def smooth_noise(x, seed=0):
    i = math.floor(x); f = x - i; f = f * f * (3 - 2 * f)
    return lerp(noise1(i, seed), noise1(i + 1, seed), f)


# ------------------------------------------------------------------ canvas
class Cv:
    """Draw in output pixel units; k>1 supersamples (call out() to get the smooth image)."""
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


# ------------------------------------------------------------------ thermal colour map
# cold #2a1b6b -> #3d5bd9 -> #7fd3ff, warm #ff3d00 -> #ff8a00 -> #ffd23f (hottest = pale yellow)
STOPS = [(0.0, "#100a28"), (0.12, "#2a1b6b"), (0.28, "#3d5bd9"), (0.41, "#7fd3ff"), (0.49, "#a94bc9"),
         (0.57, "#ff3d00"), (0.70, "#ff8a00"), (0.85, "#ffd23f"), (1.0, "#fff3c2")]
def _lut():
    st = [(v, hexc(c)) for v, c in STOPS]; out = []
    for i in range(256):
        v = i / 255
        for (v0, c0), (v1, c1) in zip(st, st[1:]):
            if v0 <= v <= v1: out.append(lerpc(c0, c1, (v - v0) / (v1 - v0))); break
    return out
LUT = _lut()
LUT_R, LUT_G, LUT_B = [c[0] for c in LUT], [c[1] for c in LUT], [c[2] for c in LUT]
def th(v): return int(round(clamp(v) * 255))
def thermal_rgb(heat, blur=2.6):
    if blur: heat = heat.filter(ImageFilter.GaussianBlur(blur))
    return Image.merge("RGB", (heat.point(LUT_R), heat.point(LUT_G), heat.point(LUT_B)))
def thermal_color(v): return LUT[th(v)]

def add_heat(cv, draw_fn, blur):
    """draw extra heat on a separate layer, blur it, and merge with 'lighter' (max)."""
    lay = Cv(cv.w, cv.h, 1, "L", 0); draw_fn(lay)
    im = lay.im.filter(ImageFilter.GaussianBlur(blur)) if blur else lay.im
    cv.im = ImageChops.lighter(cv.im, im); cv.d = ImageDraw.Draw(cv.im)


# ------------------------------------------------------------------ 2-bone IK (fixed limb lengths)
CLAMPS = []
def ik(a, t, l1, l2, bend):
    dx, dy = t[0] - a[0], t[1] - a[1]; d = math.hypot(dx, dy)
    reach = (l1 + l2) * 0.985
    if d > reach: CLAMPS.append(d / reach); d = reach
    d = max(d, abs(l1 - l2) + 1)
    base = math.atan2(dy, dx)
    A = math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1))
    ang = base - bend * A
    e = (a[0] + l1 * math.cos(ang), a[1] + l1 * math.sin(ang))
    b2 = math.atan2(t[1] - e[1], t[0] - e[0])
    h = (e[0] + l2 * math.cos(b2), e[1] + l2 * math.sin(b2))
    return e, h
def limb_dir(a, ang, l): return (a[0] + l * math.sin(ang), a[1] + l * math.cos(ang))


# ------------------------------------------------------------------ palettes
def flat_pal(kind="hero_coat"):
    p = dict(skin=hexc("f2c29b"), cheek=hexc("ee9c86"), nose=hexc("e7a385"), eye_w=(255, 255, 255), pupil=hexc("1d1f24"),
             mouth=hexc("7a3b34"), beanie=hexc("e3a72f"), beanie2=hexc("c98d1c"), pom=hexc("f7dc8f"),
             scarf=hexc("d0483f"), scarf2=hexc("b63a33"), hand=hexc("3b3f4a"), pants=hexc("2d3142"), boot=hexc("5a3b2a"),
             coat=hexc("3d6f8f"), line=hexc("2f5873"), zip=hexc("2a4a60"), button=hexc("2f5873"), hood=hexc("35627f"),
             hair=hexc("4a3426"), glow=None)
    if kind == "hero_heated":
        p.update(coat=hexc("1d1f24"), line=hexc("2b2e35"), zip=hexc("3a3d45"), button=hexc("3a3d45"), hood=hexc("24262c"))
    return p

def th_pal(coat=0.3, face=0.85, hand=0.4, legs=None, head=None, scarf=None, boot=None):
    legs = coat * 0.85 + 0.03 if legs is None else legs
    head = coat * 0.9 + 0.05 if head is None else head
    scarf = coat * 0.9 + 0.08 if scarf is None else scarf
    boot = 0.24 if boot is None else boot
    return dict(skin=th(face), cheek=th(face), nose=th(face - 0.12), eye_w=th(face + 0.08), pupil=th(face + 0.1),
                mouth=th(face + 0.05), beanie=th(head), beanie2=th(head - 0.03), pom=th(head - 0.04), scarf=th(scarf),
                scarf2=th(scarf - 0.03), hand=th(hand), pants=th(legs), boot=th(boot), coat=th(coat), line=th(coat - 0.04),
                zip=th(coat - 0.03), button=th(coat + 0.02), hood=th(coat - 0.04), hair=th(head))


def darker(c, k=0.85):
    return tuple(int(v * k) for v in c) if isinstance(c, tuple) else int(c * k)


# ------------------------------------------------------------------ characters
def person_bbox(x, y, s, girth=1.0, arm_out=0.0):
    half = (118 * girth + 30 + 300 * math.sin(arm_out)) * s + 20
    return (x - max(half, 150 * s), y - 930 * s, x + max(half, 150 * s), y + 4)

def person_front(cv, x, y, s, pal, pose=None):
    """Front-facing whole person. (x, y) = point between the feet on the ground. Returns anchors."""
    p = dict(hunch=0.0, girth=1.0, arms="hang", arm_out=0.0, coat="plain", layers=None, beanie=True, scarf=True,
             hood_up=False, hood_down=False, look=(0, 0), mouth="flat", blink=False, breath=0.0, hands=None, shoulder_drop=0.0)
    if pose: p.update(pose)
    u = s; g = p["girth"]; hn = p["hunch"]
    br = p["breath"] * 3 * u
    sy = y - (690 + 16 * hn - 10 * p["shoulder_drop"]) * u - br     # shoulder line
    hy = y - (800 - 6 * hn) * u - br * 1.2                            # head centre
    hem = y - 372 * u
    sw, hw = 118 * u * g, 108 * u * g
    A = {}
    # legs
    for sd in (-1, 1):
        hip = (x + sd * 48 * u, y - 430 * u); knee = (x + sd * 52 * u, y - 232 * u); ank = (x + sd * 55 * u, y - 36 * u)
        cv.line([hip, knee, ank], pal["pants"], 64 * u)
        cv.ell(ank[0] + sd * 6 * u, y - 20 * u, 46 * u, 24 * u, pal["boot"])
    # hood hanging behind the neck / hood up behind head
    if p["hood_up"]:
        cv.ell(x, hy - 6 * u, 86 * u, 94 * u, pal["hood"])
    if p["hood_down"]:
        cv.ell(x, sy - 4 * u, 100 * u, 44 * u, pal["hood"])
        cv.arc(x, sy - 4 * u, 100 * u, 44 * u, 190, 350, pal["line"], 4 * u)
    # torso layers (innermost first, each a bit longer so the stack peeks out at the hem)
    layers = p["layers"] or [pal["coat"]]
    n = len(layers)
    for i, col in enumerate(layers):
        gi = 1 + (g - 1) * (i + 1) / n if n > 1 else g
        swi, hwi = 118 * u * gi, 108 * u * gi
        hemi = hem + (n - 1 - i) * 16 * u
        cv.poly([(x - swi + 30 * u, sy - 10 * u), (x + swi - 30 * u, sy - 10 * u), (x + swi, sy + 28 * u),
                 (x + hwi + 6 * u, hemi), (x - hwi - 6 * u, hemi), (x - swi, sy + 28 * u)], col)
        for sd in (-1, 1): cv.ell(x + sd * (swi - 30 * u), sy + 24 * u, 32 * u, 36 * u, col)
    coat = layers[-1]
    if p["coat"] == "puffer":
        for k in range(1, 7):
            yy = sy + 30 * u + k * 50 * u
            if yy > hem - 8 * u: break
            cv.arc(x, yy - 26 * u, sw * 0.98, 30 * u, 20, 160, pal["line"], 4 * u)
        cv.line([(x, sy - 4 * u), (x, hem - 2 * u)], pal["zip"], 5 * u, caps=False)
        cv.rect(x + 46 * u, sy + 84 * u, x + 68 * u, sy + 106 * u, pal["button"], r=4 * u)
        for sd in (-1, 1):
            cv.line([(x + sd * 74 * u, hem - 120 * u), (x + sd * 84 * u, hem - 50 * u)], pal["line"], 4 * u, caps=False)
    elif p["coat"] == "plain":
        cv.line([(x, sy - 4 * u), (x, hem - 2 * u)], pal["zip"], 5 * u, caps=False)
        for sd in (-1, 1):
            cv.rect(x + sd * 82 * u - 26 * u, hem - 92 * u, x + sd * 82 * u + 26 * u, hem - 84 * u, pal["line"], r=3 * u)
    # collars of inner layers
    if n > 1:
        for i, col in enumerate(layers):
            w_ = (60 + 12 * (n - 1 - i)) * u
            cv.ell(x, sy - 6 * u, w_, 20 * u, col)
    # neck + head
    cv.rect(x - 24 * u, hy + 40 * u, x + 24 * u, sy + 6 * u, pal["skin"])
    if p["scarf"]:
        cv.rect(x - 66 * u, sy - 28 * u, x + 66 * u, sy + 10 * u, pal["scarf"], r=18 * u)
        cv.rect(x - 46 * u, sy - 4 * u, x - 16 * u, sy + 120 * u, pal["scarf2"], r=10 * u)
    cv.ell(x, hy, 64 * u, 72 * u, pal["skin"])
    if p["coat"] != "puffer" and not p["beanie"] and not p["hood_up"]:
        cv.chord(x, hy - 12 * u, 66 * u, 62 * u, 180, 360, pal["hair"])
    lx, ly = p["look"]
    for sd in (-1, 1):
        ex, ey = x + sd * 23 * u, hy + 4 * u
        if p["blink"]:
            cv.line([(ex - 10 * u, ey), (ex + 10 * u, ey)], pal["pupil"], 4 * u)
        else:
            cv.ell(ex, ey, 11 * u, 13 * u, pal["eye_w"])
            cv.ell(ex + lx * 4 * u, ey + 2 * u + ly * 4 * u, 6.5 * u, 7.5 * u, pal["pupil"])
        cv.ell(x + sd * 38 * u, hy + 30 * u, 11 * u, 7 * u, pal["cheek"])
    cv.ell(x, hy + 22 * u, 8 * u, 7 * u, pal["nose"])
    if p["mouth"] == "smile": cv.arc(x, hy + 36 * u, 16 * u, 10 * u, 20, 160, pal["mouth"], 4 * u)
    elif p["mouth"] == "shiver":
        pts = [(x - 16 * u + i * 8 * u, hy + 46 * u + (3 * u if i % 2 else -3 * u)) for i in range(5)]
        cv.line(pts, pal["mouth"], 3.5 * u)
    else: cv.line([(x - 12 * u, hy + 46 * u), (x + 12 * u, hy + 46 * u)], pal["mouth"], 4 * u)
    if p["beanie"]:
        cv.chord(x, hy - 18 * u, 68 * u, 64 * u, 180, 360, pal["beanie"])
        cv.rect(x - 70 * u, hy - 40 * u, x + 70 * u, hy - 12 * u, pal["beanie2"], r=12 * u)
        cv.ell(x, hy - 88 * u, 20 * u, 19 * u, pal["pom"])
    if p["hood_up"]:
        cv.arc(x, hy - 4 * u, 74 * u, 84 * u, 200, 340, pal["hood"], 16 * u)
    if p.get("prop"): p["prop"](cv)      # held props sit in front of the torso, behind the hands
    # arms (fixed lengths, 2-bone)
    L1, L2 = 165 * u, 150 * u
    ga = 1 + 0.55 * (g - 1)
    hands = []
    for sd in (-1, 1):
        sh = (x + sd * (sw - 26 * u), sy + 30 * u)
        mode = p["arms"]
        if p["hands"] is not None:
            tgt = p["hands"][0 if sd < 0 else 1]; e, h = ik(sh, tgt, L1, L2, sd * p.get("bend", 1))
        elif mode == "stiff":
            a = p["arm_out"]; e = limb_dir(sh, sd * a, L1); h = limb_dir(e, sd * (a - 0.1), L2)
        elif mode == "pockets":
            e, h = ik(sh, (x + sd * 70 * u * g, hem - 62 * u), L1, L2, sd)
        elif mode == "hug":
            e, h = ik(sh, (x - sd * 46 * u, sy + 118 * u + (6 * u if sd > 0 else 0)), L1, L2, sd)
        else:
            e, h = ik(sh, (x + sd * 30 * u, sh[1] + 296 * u), L1, L2, sd)
        cv.line([sh, e, h], layers[-1], 56 * u * ga)
        if n > 1:
            for i, col in enumerate(layers[:-1]):
                # inner sleeve cuffs peek out at the wrist
                cf = (lerp(e[0], h[0], 0.86 - 0.05 * i), lerp(e[1], h[1], 0.86 - 0.05 * i))
                cv.circ(cf, 26 * u * ga * (1 - 0.06 * i), col)
            cv.circ((lerp(e[0], h[0], 0.72), lerp(e[1], h[1], 0.72)), 27 * u * ga, layers[-1])
        if mode != "pockets" or p["hands"] is not None:
            cv.circ(h, 25 * u, pal["hand"])
        hands.append(h)
    A.update(head=(x, hy, 72 * u), mouth=(x, hy + 46 * u), neck=(x, sy - 10 * u), chest=(x, sy + 120 * u),
             core=(x, (sy + hem) / 2), hands=hands, shoulders=[(x - sw, sy + 20 * u), (x + sw, sy + 20 * u)],
             pockets=[(x - 70 * u * g, hem - 70 * u), (x + 70 * u * g, hem - 70 * u)], sy=sy, hem=hem, sw=sw,
             top=hy - 108 * u)
    return A


def person_side(cv, x, y, s, pal, phase, amp=1.0, pose=None):
    """Side view walking/jogging to the right (whole body, fixed-length limbs)."""
    p = dict(beanie=True, scarf=True, leash_hand=False, coat="plain")
    if pose: p.update(pose)
    u = s
    bob = abs(math.sin(phase)) * 10 * u * amp
    hip = (x, y - 432 * u + bob)
    sh = (x + 12 * u, y - 680 * u + bob)
    hy = y - 795 * u + bob
    L = 200 * u
    def leg(ph, col_p, col_b):
        th_ = 0.42 * amp * math.sin(ph)
        kb = 0.85 * amp * max(0.0, math.sin(ph + 1.9)) + 0.08
        knee = limb_dir(hip, th_, L); ank = limb_dir(knee, th_ - kb, L)
        cv.line([hip, knee, ank], col_p, 62 * u)
        cv.ell(ank[0] + 22 * u, ank[1] + 12 * u, 44 * u, 22 * u, col_b)
    def arm(ph, col, leash=False):
        a = (0.62 if leash else -0.45 * amp * math.sin(ph))
        e = limb_dir(sh, a, 160 * u); h = limb_dir(e, a + (0.25 if leash else 0.3 + 0.12 * amp), 145 * u)
        cv.line([sh, e, h], col, 54 * u); cv.circ(h, 24 * u, pal["hand"] if not isinstance(col, tuple) else pal["hand"])
        return h
    # far limbs (darker)
    arm(phase, darker(pal["coat"]))
    leg(phase + math.pi, darker(pal["pants"]), darker(pal["boot"]))
    # torso
    cv.rect(x - 62 * u, sh[1] - 18 * u, x + 66 * u, y - 360 * u + bob, pal["coat"], r=36 * u)
    if p["coat"] == "puffer":
        for k in range(1, 7):
            yy = sh[1] + k * 50 * u
            if yy > y - 370 * u + bob: break
            cv.line([(x - 58 * u, yy), (x + 62 * u, yy)], pal["line"], 4 * u, caps=False)
    leg(phase, pal["pants"], pal["boot"])
    # head
    cv.rect(x - 4 * u, hy + 30 * u, x + 40 * u, sh[1] + 4 * u, pal["skin"])
    if p["scarf"]:
        cv.rect(x - 40 * u, sh[1] - 36 * u, x + 56 * u, sh[1] + 2 * u, pal["scarf"], r=16 * u)
        sw_ = math.sin(phase * 1.3) * 10 * u
        cv.poly([(x - 36 * u, sh[1] - 28 * u), (x - 70 * u, sh[1] + 30 * u + sw_), (x - 46 * u, sh[1] + 40 * u + sw_), (x - 20 * u, sh[1] - 10 * u)], pal["scarf2"])
    cv.ell(x + 14 * u, hy, 62 * u, 70 * u, pal["skin"])
    cv.ell(x + 72 * u, hy + 12 * u, 12 * u, 10 * u, pal["nose"])
    cv.ell(x + 40 * u, hy + 2 * u, 9 * u, 12 * u, pal["eye_w"]); cv.ell(x + 44 * u, hy + 4 * u, 6 * u, 7 * u, pal["pupil"])
    cv.ell(x + 26 * u, hy + 30 * u, 11 * u, 7 * u, pal["cheek"])
    cv.arc(x + 44 * u, hy + 34 * u, 14 * u, 8 * u, 20, 150, pal["mouth"], 4 * u)
    if p["beanie"]:
        cv.chord(x + 10 * u, hy - 18 * u, 68 * u, 62 * u, 180, 360, pal["beanie"])
        cv.rect(x - 58 * u, hy - 40 * u, x + 80 * u, hy - 12 * u, pal["beanie2"], r=12 * u)
        cv.ell(x - 8 * u, hy - 86 * u, 19 * u, 18 * u, pal["pom"])
    h = arm(phase + math.pi, pal["coat"], leash=p["leash_hand"])
    return dict(head=(x + 14 * u, hy, 70 * u), mouth=(x + 60 * u, hy + 34 * u), hand=h, sh=sh, hip=hip,
                core=(x, (sh[1] + y - 360 * u) / 2), top=hy - 105 * u)


def dog_side(cv, x, y, s, pal, phase):
    u = s
    bob = abs(math.sin(phase)) * 6 * u
    body = (x, y - 128 * u - bob)
    for k, (dx, ph) in enumerate(((-62, phase + math.pi), (54, phase), (-48, phase), (68, phase + math.pi))):
        col = pal["dog2"] if k < 2 else pal["dog"]
        top = (body[0] + dx * u, body[1] + 18 * u)
        a = 0.45 * math.sin(ph)
        kn = limb_dir(top, a, 55 * u); ft = limb_dir(kn, a * 0.4 - 0.1, 55 * u)
        cv.line([top, kn, ft], col, 22 * u)
    tail = math.sin(phase * 2.2) * 0.35
    cv.line([(x - 84 * u, body[1] - 14 * u), (x - 120 * u, body[1] - 60 * u + tail * 30 * u), (x - 128 * u + tail * 20 * u, body[1] - 96 * u)], pal["dog"], 16 * u)
    cv.ell(body[0], body[1], 96 * u, 44 * u, pal["dog"])
    head = (x + 100 * u, body[1] - 52 * u)
    cv.ell(head[0], head[1], 42 * u, 40 * u, pal["dog"])
    cv.ell(head[0] + 40 * u, head[1] + 12 * u, 30 * u, 18 * u, pal["dog"])
    cv.ell(head[0] + 66 * u, head[1] + 6 * u, 9 * u, 8 * u, pal["dognose"])
    cv.poly([(head[0] - 24 * u, head[1] - 26 * u), (head[0] - 8 * u, head[1] - 30 * u), (head[0] - 22 * u, head[1] + 24 * u + bob), (head[0] - 36 * u, head[1] + 10 * u + bob)], pal["dog2"])
    cv.ell(head[0] + 14 * u, head[1] - 8 * u, 6 * u, 7 * u, pal["dognose"])
    collar = (head[0] - 30 * u, head[1] + 30 * u)
    cv.ell(collar[0], collar[1], 12 * u, 22 * u, pal["collar"])
    return dict(collar=collar, body=body)


# ------------------------------------------------------------------ scenery
@lru_cache(maxsize=8)
def vgrad(w, h, c0, c1, mode):
    g = Image.linear_gradient("L").resize((w, h))
    if mode == "L":
        return g.point(lambda v: int(c0 + (c1 - c0) * v / 255))
    a = Image.new("RGB", (w, h), c0); b = Image.new("RGB", (w, h), c1)
    return Image.composite(b, a, g)

def env_pal(thermal, dusk=False):
    if thermal:
        return dict(sky0=th(0.02), sky1=th(0.09), ground=th(0.15), drift=th(0.19), build=th(0.13), build2=th(0.17),
                    win=th(0.46), shelter=th(0.22), glass=th(0.10), bench=th(0.2), pole=th(0.21), sign=th(0.24),
                    signmark=th(0.3), lamp=th(0.86), lamp_glow=th(0.36), tree=th(0.11), tree2=th(0.14), snowcap=th(0.17),
                    bleach=th(0.2), bleach2=th(0.16), crowd=th(0.66), crowd2=th(0.5), fence=th(0.2), pile=th(0.18),
                    shovel=th(0.2), blade=th(0.22), road=th(0.09), curb=th(0.2), dash=th(0.16))
    sky0, sky1 = (hexc("1b2a4a"), hexc("cf7f6b")) if dusk else (hexc("1b2a4a"), hexc("3c5079"))
    return dict(sky0=sky0, sky1=sky1, ground=hexc("eef3fa"), drift=hexc("dbe4f1"), build=hexc("2a3a5e"), build2=hexc("324570"),
                win=hexc("ffcf73"), shelter=hexc("44556f"), glass=hexc("9fb9d6"), bench=hexc("6b4f3a"), pole=hexc("56657d"),
                sign=hexc("2f8f6a"), signmark=(255, 255, 255), lamp=hexc("ffd98a"), lamp_glow=hexc("ffcf73"),
                tree=hexc("2f5a4f"), tree2=hexc("3b6d5f"), snowcap=hexc("eef3fa"), bleach=hexc("8a9bb5"), bleach2=hexc("6d7f9c"),
                crowd=hexc("c0607a"), crowd2=hexc("e0a040"), fence=hexc("7d8aa3"), pile=hexc("e3eaf5"), shovel=hexc("8a5a3c"),
                blade=hexc("9aa7b8"), road=hexc("3e4a63"), curb=hexc("9aa8bf"), dash=hexc("d9e2ef"))

GROUND = 1010
CURB = 1420
def sky_ground(cv, e, ground=GROUND, off=0.0):
    g = vgrad(cv.im.width, int(ground * cv.k), e["sky0"], e["sky1"], cv.mode)
    cv.im.paste(g, (0, 0))
    cv.rect(0, ground, cv.w, cv.h, e["ground"])
    for k in range(6):
        cx = (k * 397 + 120) % (cv.w + 300) - 150
        cv.ell(cx, ground + 40 + (k % 3) * 70, 260, 26, e["drift"])
    # foreground: curb, road with lane dashes, snowbanks along the curb
    cv.rect(0, CURB, cv.w, cv.h, e["road"])
    cv.rect(0, CURB - 6, cv.w, CURB + 14, e["curb"])
    for k in range(-1, int(cv.w / 220) + 2):
        x = k * 220 - (off * 1.6) % 220
        cv.rect(x, 1690, x + 120, 1706, e["dash"], r=6)
    for k in range(-1, int(cv.w / 300) + 3):
        x = k * 300 - (off * 1.25) % 300 + 60
        cv.ell(x, CURB - 4, 120 + 30 * (k % 2), 30, e["ground"])

def buildings(cv, e, off=0.0, ground=GROUND):
    rnd = random.Random(11)
    blocks = []
    x = -200
    while x < 2400:
        bw = rnd.randint(170, 280); bh = rnd.randint(260, 470); blocks.append((x, bw, bh, rnd.random())); x += bw + rnd.randint(16, 50)
    span = 2600
    for bx, bw, bh, r in blocks:
        xx = (bx - off) % span - 300
        if xx > cv.w + 50 or xx + bw < -50: continue
        top = ground - bh
        cv.rect(xx, top, xx + bw, ground, e["build"] if r < 0.5 else e["build2"])
        for wy in range(int(top) + 36, ground - 60, 74):
            for wx in range(int(xx) + 26, int(xx + bw) - 40, 64):
                if random.Random(wx * 31 + wy).random() < 0.55:
                    cv.rect(wx, wy, wx + 30, wy + 40, e["win"], r=4)

def bus_stop(cv, e, cx, ground=GROUND):
    roof = 430
    cv.rect(cx - 310, roof + 40, cx + 310, ground - 40, e["glass"])
    for k in range(-2, 3):
        cv.line([(cx + k * 124, roof + 40), (cx + k * 124, ground - 40)], e["shelter"], 6, caps=False)
    cv.rect(cx - 230, ground - 190, cx + 230, ground - 168, e["bench"], r=6)
    for sd in (-1, 1): cv.rect(cx + sd * 190 - 8, ground - 170, cx + sd * 190 + 8, ground - 40, e["shelter"])
    cv.rect(cx - 340, roof, cx + 340, roof + 44, e["shelter"], r=10)
    cv.rect(cx - 340, roof - 12, cx + 340, roof + 6, e["snowcap"], r=8)
    for sd in (-1, 1): cv.rect(cx + sd * 322 - 12, roof, cx + sd * 322 + 12, ground, e["shelter"])
    # sign pole
    px = cx + 420
    cv.rect(px - 8, 340, px + 8, ground + 10, e["pole"])
    cv.rect(px - 52, 330, px + 52, 446, e["sign"], r=16)
    cv.rect(px - 30, 360, px + 30, 400, e["signmark"], r=8)
    cv.ell(px - 18, 404, 8, 8, e["signmark"]); cv.ell(px + 18, 404, 8, 8, e["signmark"])

def street_lamp(cv, e, x, ground=GROUND, thermal=False):
    cv.rect(x - 9, 300, x + 9, ground + 6, e["pole"])
    cv.line([(x, 304), (x + 60, 290)], e["pole"], 12)
    if thermal:
        add_heat(cv, lambda c: c.ell(x + 66, 316, 70, 60, e["lamp_glow"]), 24)
    cv.ell(x + 66, 306, 30, 18, e["lamp"])

def pine(cv, e, x, base, sc=1.0):
    cv.rect(x - 10 * sc, base - 60 * sc, x + 10 * sc, base, e["fence"])
    for k in range(3):
        w_ = (120 - 28 * k) * sc; y0 = base - 50 * sc - k * 90 * sc
        cv.poly([(x - w_, y0), (x + w_, y0), (x, y0 - 150 * sc)], e["tree"] if k % 2 == 0 else e["tree2"])
        cv.poly([(x - w_ * 0.5, y0 - 75 * sc), (x + w_ * 0.5, y0 - 75 * sc), (x, y0 - 150 * sc)], e["snowcap"])

def park(cv, e, off=0.0, ground=GROUND, thermal=False):
    span = 1500
    for k, bx in enumerate((80, 420, 760, 1120, 1380)):
        xx = (bx - off) % span - 150
        if -200 < xx < cv.w + 200: pine(cv, e, xx, ground - 6, 0.9 + 0.25 * ((k * 7) % 3) / 2)
    for bx in (300, 1050):
        xx = (bx - off * 1.0) % span - 150
        if -100 < xx < cv.w + 100: street_lamp(cv, e, xx, ground, thermal)
    # low fence along the path
    for k in range(-1, int(cv.w / 60) + 3):
        xx = k * 60 - (off % 60)
        cv.rect(xx, ground - 70, xx + 10, ground, e["fence"])
    cv.rect(-10, ground - 60, cv.w + 10, ground - 50, e["fence"])

def bleachers(cv, e, ground=GROUND, t=0.0):
    top = 520; tiers = 5; th_ = (ground - 40 - top) / tiers
    for i in range(tiers):
        y0 = top + i * th_
        cv.rect(-20, y0, cv.w + 20, y0 + th_, e["bleach2"])
        cv.rect(-20, y0, cv.w + 20, y0 + 16, e["bleach"])
        rnd = random.Random(i * 13)
        for k in range(16):
            sx = rnd.uniform(-20, cv.w + 20)
            if rnd.random() < 0.55:
                bobv = math.sin(t * 0.3 + k + i) * 2
                cv.rect(sx - 20, y0 - 44 + bobv, sx + 20, y0 + 4, e["crowd2"], r=12)
                cv.ell(sx, y0 - 58 + bobv, 15, 16, e["crowd"])
    cv.rect(-20, ground - 46, cv.w + 20, ground, e["bleach"])
    # railing in front
    cv.rect(-20, ground - 120, cv.w + 20, ground - 110, e["fence"])
    for k in range(0, cv.w + 80, 90): cv.rect(k, ground - 120, k + 8, ground - 40, e["fence"])


def wisps(cv, sources, lt, strength=1.0, seed=1, rate=1.0):
    """rising heat wisps (thermal): soft blobs leaving the given points, fading as they rise."""
    def dr(c):
        for si, (sx, sy, spread) in enumerate(sources):
            for k in range(7):
                per = 34 / rate
                age = ((lt + k * per / 7 + si * 5) % per) / per
                rnd = random.Random(seed * 1000 + si * 50 + k + int((lt + k * per / 7 + si * 5) // per) * 7)
                x = sx + rnd.uniform(-spread, spread) + math.sin(age * 5 + k) * 18 * age
                y = sy - age * 300 - 10
                r = 10 + 34 * age
                v = (0.58 - 0.46 * age) * strength
                c.ell(x, y, r, r * 1.2, th(v))
    add_heat(cv, dr, 9)


# ------------------------------------------------------------------ snow overlay
_rnd = random.Random(3)
FLAKES = [(_rnd.uniform(0, W), _rnd.uniform(0, H), _rnd.uniform(0.3, 1.0), _rnd.uniform(0, 6.28)) for _ in range(60)]
def snow(base, f, avoid=None, color=(255, 255, 255), alpha=1.0, n=60, clip=None):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for (x0, y0, z, ph) in FLAKES[:n]:
        sp = 1.4 + 2.6 * z
        y = (y0 + f * sp) % (H + 40) - 20
        x = (x0 + 26 * math.sin(f * 0.04 + ph) * z) % W
        r = 2.2 + 4.2 * z
        a = (120 + 110 * z) * alpha
        if avoid:
            ax0, ay0, ax1, ay1 = avoid
            dx = max(ax0 - x, 0, x - ax1); dy = max(ay0 - y, 0, y - ay1)
            a *= clamp(max(dx, dy) / 40.0)
        if a < 4: continue
        d.ellipse((x - r, y - r, x + r, y + r), fill=color + (int(a),))
    lay = lay.filter(ImageFilter.GaussianBlur(1.0))
    base.alpha_composite(lay)


# ------------------------------------------------------------------ overlays
def font(path, sz): return _font(path, int(sz))
@lru_cache(maxsize=64)
def _font(path, sz): return ImageFont.truetype(path, sz)

@lru_cache(maxsize=128)
def pill_img(text, size=34, fg=INK, bg=WHITE, pad=16, fontpath=FONT_B, minw=0, icon=None):
    """Rounded pill, equal padding on all sides, text centred on the visual centre of the capitals."""
    S = 3
    f = font(fontpath, size * S)
    bb = f.getbbox(text); cap = f.getbbox("H")
    tw = bb[2] - bb[0]; ch = cap[3] - cap[1]
    iw = 0
    if icon: iw = int(ch * 1.35) + 12 * S
    w = max(minw * S, tw + iw + 2 * pad * S); h = ch + 2 * pad * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=bg)
    x0 = (w - (tw + iw)) / 2
    if icon == "check":
        r = ch * 0.675; cx, cy = x0 + r, h / 2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=hexc("2fae60"))
        d.line([(cx - r * 0.45, cy + r * 0.02), (cx - r * 0.1, cy + r * 0.38), (cx + r * 0.5, cy - r * 0.35)], fill=WHITE, width=int(r * 0.28), joint="curve")
    if icon == "thermo":
        cx = x0 + iw / 2 - 6 * S; r = ch * 0.32
        d.rounded_rectangle((cx - r * 0.55, h / 2 - ch * 0.7, cx + r * 0.55, h / 2 + ch * 0.3), radius=r, fill=WHITE)
        d.ellipse((cx - r, h / 2 + ch * 0.1, cx + r, h / 2 + ch * 0.1 + 2 * r), fill=WHITE)
    d.text((x0 + iw - bb[0], pad * S - cap[1]), text, font=f, fill=fg)
    return im.resize((w // S, h // S), Image.LANCZOS)

def pill_size(text, **kw): im = pill_img(text, **kw); return im.size

def shadowed(base, layer, xy, blur=10, off=(0, 6), alpha=90):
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

@lru_cache(maxsize=8)
def card_img(name, cw, pad=16, radius=28):
    src = Image.open(f"{LST}/{name}").convert("RGBA")
    ch = int(round(src.height * cw / src.width))
    c = src.resize((cw, ch), Image.LANCZOS)
    S = 3
    w, h = cw + 2 * pad, ch + 2 * pad
    m = Image.new("L", (w * S, h * S), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w * S - 1, h * S - 1), radius=radius * S, fill=255)
    m = m.resize((w, h), Image.LANCZOS)
    card = Image.new("RGBA", (w, h), (255, 255, 255, 0)); card.putalpha(m)
    cm = Image.new("L", (cw * S, ch * S), 0); ImageDraw.Draw(cm).rounded_rectangle((0, 0, cw * S - 1, ch * S - 1), radius=(radius - pad) * S, fill=255)
    cm = cm.resize((cw, ch), Image.LANCZOS)
    card.paste(c, (pad, pad), cm)
    return card

# ------------------------------------------------------------------ captions
CAP_Y = 1300; CAP_MAXW = 786          # centred on x=540, so 800 px incl. outline keeps it left of the 140 px right UI zone
def caption_layout(T, f):
    t = f / FPS
    caps = T["captions"]
    idx = 0
    for i, c in enumerate(caps):
        if t >= c["t0"] - 0.03: idx = i
    cur = caps[idx]
    act = 0
    for i, w in enumerate(cur["words"]):
        if t >= w["t0"] - 0.02: act = i
    if t < cur["words"][0]["t0"] - 0.03: act = 0
    words = [w["w"] for w in cur["words"]]
    fs = 84
    while True:
        fnt = font(FONT_XB, fs); sp = int(fs * 0.24)
        ws = [fnt.getbbox(w)[2] - fnt.getbbox(w)[0] for w in words]
        tot = sum(ws) + sp * (len(words) - 1)
        if tot <= CAP_MAXW or fs <= 60: break
        fs -= 2
    asc = fnt.getbbox("Hd", anchor="ls")[1]; desc = fnt.getbbox("gy", anchor="ls")[3]
    st = 7
    box = (540 - tot / 2 - st, CAP_Y + asc - st, 540 + tot / 2 + st, CAP_Y + desc + st)
    age = (t - cur["t0"]) * FPS if idx > 0 else 99
    return dict(idx=idx, words=words, act=act, fs=fs, ws=ws, sp=sp, tot=tot, box=box, age=age)

def draw_caption(base, L):
    fnt = font(FONT_XB, L["fs"]); st = 7
    pad = 30
    bx0, by0, bx1, by1 = L["box"]
    lay = Image.new("RGBA", (int(bx1 - bx0) + 2 * pad, int(by1 - by0) + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x = pad + st; yb = pad + (CAP_Y - by0)
    for i, w in enumerate(L["words"]):
        bb = fnt.getbbox(w)
        d.text((x - bb[0], yb), w, font=fnt, anchor="ls", fill=(YEL if i == L["act"] else WHITE) + (255,),
               stroke_width=st, stroke_fill=(14, 15, 20, 255))
        x += L["ws"][i] + L["sp"]
    s = 0.9 + 0.1 * ease_out(L["age"] / 4.0)
    if s < 0.999:
        lay2 = scaled(lay, s)
        ox = (lay.width - lay2.width) / 2; oy = (lay.height - lay2.height) / 2; lay = lay2
    else: ox = oy = 0
    shadowed(base, lay, (bx0 - pad + ox, by0 - pad + oy), blur=9, off=(0, 6), alpha=120)
