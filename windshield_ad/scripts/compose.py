# 2D compositing pass: TikTok overlays on top of Blender frames (and fully-2D product shots).
# usage: python compose.py frames_dir out_dir [first last]
import sys, os, json, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FR, OUT = sys.argv[1], sys.argv[2]
F0 = int(sys.argv[3]) if len(sys.argv) > 3 else 0
F1 = int(sys.argv[4]) if len(sys.argv) > 4 else 792
os.makedirs(OUT, exist_ok=True)
W, H, FPS = 1080, 1920, 30
T = json.load(open(f"{ROOT}/audio/timing.json"))
A = json.load(open(f"{ROOT}/audio/anchors.json"))
FONT = f"{ROOT}/assets/fonts/Poppins-ExtraBold.ttf"
FONTB = f"{ROOT}/assets/fonts/Poppins-Black.ttf"
LST = f"{ROOT}/assets/listing"
YEL = (255, 212, 31); WHITE = (255, 255, 255); INK = (22, 24, 30)

SHOTS = {"S1": (0, 51), "S2": (51, 104), "S3": (104, 137), "S4": (137, 191), "S5": (191, 234), "S6": (234, 296),
         "S7": (296, 359), "S8": (359, 423), "S9": (423, 468), "S10": (468, 515), "S11": (515, 570), "S12": (570, 633),
         "S13": (633, 688), "S14": (688, 734), "S15": (734, 793)}
def shot_of(f):
    for k, (a, b) in SHOTS.items():
        if a <= f < b: return k, a, b
    return "S15", 734, 793

def font(sz, black=False): return ImageFont.truetype(FONTB if black else FONT, sz)
def clamp(x, a=0, b=1): return max(a, min(b, x))
def ease_out_back(t, s=1.9):
    t = clamp(t); t -= 1; return t * t * ((s + 1) * t + s) + 1
def ease_out(t): t = clamp(t); return 1 - (1 - t) ** 3
def ease_io(t): t = clamp(t); return t * t * (3 - 2 * t)

_cache = {}
def img(name):
    if name not in _cache: _cache[name] = Image.open(f"{LST}/{name}").convert("RGBA")
    return _cache[name]

# ------------------------------------------------------------------ primitives
def shadowed(layer, base, xy, blur=14, off=(0, 10), alpha=110):
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, alpha), (0, 0), layer.split()[3])
    pad = blur * 3
    big = Image.new("RGBA", (layer.width + 2 * pad, layer.height + 2 * pad), (0, 0, 0, 0))
    big.paste(sh, (pad, pad)); big = big.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(big, (int(xy[0] - pad + off[0]), int(xy[1] - pad + off[1])))
    base.alpha_composite(layer, (int(xy[0]), int(xy[1])))

def scaled(im, s):
    s = max(0.01, s)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)

def pill(text, size=34, fg=INK, bg=WHITE, padx=22, pady=10, border=None):
    f = font(size, True)
    bb = f.getbbox(text); tw, th = bb[2] - bb[0], bb[3] - bb[1]
    w, h = tw + 2 * padx, th + 2 * pady
    im = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if border: d.rounded_rectangle((0, 0, w + 7, h + 7), radius=(h + 8) // 2, fill=border)
    d.rounded_rectangle((4, 4, w + 3, h + 3), radius=h // 2, fill=bg)
    d.text((4 + padx - bb[0], 4 + pady - bb[1]), text, font=f, fill=fg)
    return im

def label(base, text, anchor, f, t_in, side=(0, -170), size=34):
    """white pill + yellow leader line + dot, pops in at frame t_in"""
    t = (f - t_in) / 7.0
    if t < 0 or anchor is None: return
    ax, ay = anchor[0], anchor[1]
    p = pill(text, size, border=(0, 0, 0, 40))
    s = ease_out_back(t)
    px, py = ax + side[0], ay + side[1]
    px = clamp(px, p.width / 2 + 30, W - p.width / 2 - 150)
    py = clamp(py, 260, H - 500)
    d = ImageDraw.Draw(base)
    lt = ease_out(t * 1.3)
    ex, ey = px + (ax - px) * lt, py + (ay - py) * lt
    d.line([(px, py), (ex, ey)], fill=YEL + (255,), width=5)
    r = 9 * ease_out_back(t * 1.2)
    if lt > 0.95:
        d.ellipse((ax - r - 3, ay - r - 3, ax + r + 3, ay + r + 3), fill=(255, 255, 255, 255))
        d.ellipse((ax - r, ay - r, ax + r, ay + r), fill=YEL + (255,))
    ps = scaled(p, s)
    shadowed(ps, base, (px - ps.width / 2, py - ps.height / 2), blur=8, off=(0, 5), alpha=90)

def try_this(base):
    p = pill("TRY THIS", 36, fg=INK, bg=YEL, padx=20, pady=9)
    shadowed(p, base, (54, 150), blur=6, off=(0, 4), alpha=80)

# ------------------------------------------------------------------ captions
def caption(base, f):
    t = f / FPS
    cur = None
    for c in T["captions"]:
        if c["t0"] - 0.03 <= t < c["t1"] + 0.12: cur = c
    if cur is None:
        # hold previous caption in tiny gaps
        prev = [c for c in T["captions"] if c["t1"] <= t]
        if prev and t - prev[-1]["t1"] < 0.25: cur = prev[-1]
        else: return
    words = cur["words"]
    # active word = latest started
    act = 0
    for i, w in enumerate(words):
        if t >= w["t0"] - 0.02: act = i
    fs = 84
    fnt = font(fs)
    spacing = 20
    widths = [fnt.getbbox(w["w"])[2] - fnt.getbbox(w["w"])[0] for w in words]
    tot = sum(widths) + spacing * (len(words) - 1)
    while tot > 900 and fs > 56:
        fs -= 4; fnt = font(fs)
        widths = [fnt.getbbox(w["w"])[2] - fnt.getbbox(w["w"])[0] for w in words]
        tot = sum(widths) + spacing * (len(words) - 1)
    lay = Image.new("RGBA", (tot + 80, fs + 90), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x = 40
    for i, w in enumerate(words):
        col = YEL if i == act else WHITE
        bb = fnt.getbbox(w["w"])
        d.text((x - bb[0], 30), w["w"], font=fnt, fill=col + (255,), stroke_width=9, stroke_fill=(15, 15, 20, 255))
        x += widths[i] + spacing
    # pop-in per chunk
    age = (t - cur["t0"]) * FPS
    s = 0.82 + 0.18 * ease_out_back(age / 5.0, 2.4)
    ls = scaled(lay, s)
    cx, cy = 520, 1300
    shadowed(ls, base, (cx - ls.width / 2, cy - ls.height / 2), blur=10, off=(0, 8), alpha=120)

# ------------------------------------------------------------------ snow
random.seed(3)
FLAKES = [(random.uniform(0, W), random.uniform(0, H), random.uniform(0.35, 1.0), random.uniform(0, 6.28)) for _ in range(170)]
def snow(base, f, density=1.0, night=False):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    n = int(len(FLAKES) * density)
    for (x0, y0, z, ph) in FLAKES[:n]:
        sp = 2.2 + 4.5 * z
        y = (y0 + f * sp) % (H + 40) - 20
        x = (x0 + 28 * math.sin(f * 0.05 + ph) * z) % W
        r = 2.0 + 5.0 * z
        a = int(150 + 100 * z) if not night else int(170 + 80 * z)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, a))
    lay = lay.filter(ImageFilter.GaussianBlur(1.1))
    base.alpha_composite(lay)

# ------------------------------------------------------------------ ice chips (scrape)
def chips(base, f, src, seed):
    if src is None: return
    d = ImageDraw.Draw(base)
    rnd = random.Random(seed)
    for k in range(14):
        birth = f - rnd.randint(0, 9)
        age = f - birth
        ang = rnd.uniform(-2.6, -0.5); sp = rnd.uniform(9, 22)
        x = src[0] + math.cos(ang) * sp * age + rnd.uniform(-10, 10)
        y = src[1] + math.sin(ang) * sp * age + 1.1 * age * age
        r = rnd.uniform(3, 8) * (1 - age / 12)
        if r <= 0.5: continue
        d.ellipse([x - r, y - r * 0.85, x + r, y + r * 0.85], fill=(248, 251, 255, 235))      # soft snow puffs, not ice shards

# ------------------------------------------------------------------ clock (S2)
def clock(base, f, a, b):
    t = (f - a) / (b - a)
    s = ease_out_back((f - a) / 6)
    R = 120
    im = Image.new("RGBA", (2 * R + 20, 2 * R + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = R + 10
    d.ellipse((c - R - 8, c - R - 8, c + R + 8, c + R + 8), fill=(30, 32, 38, 255))
    d.ellipse((c - R, c - R, c + R, c + R), fill=(255, 253, 245, 255))
    ang = 360 * (0.08 + 0.85 * ease_io(t))
    d.pieslice((c - R + 8, c - R + 8, c + R - 8, c + R - 8), -90, -90 + ang, fill=(255, 205, 40, 255))
    for k in range(12):
        aa = math.radians(k * 30)
        r0 = R - 18 if k % 3 else R - 28
        d.line([(c + r0 * math.sin(aa), c - r0 * math.cos(aa)), (c + (R - 6) * math.sin(aa), c - (R - 6) * math.cos(aa))], fill=(40, 40, 46, 255), width=5)
    mh = math.radians(ang); hh = math.radians(ang / 12 + 120)
    d.line([(c, c), (c + 92 * math.sin(mh * 6), c - 92 * math.cos(mh * 6))], fill=(30, 30, 36, 255), width=7)
    d.line([(c, c), (c + 60 * math.sin(mh), c - 60 * math.cos(mh))], fill=(30, 30, 36, 255), width=10)
    d.ellipse((c - 11, c - 11, c + 11, c + 11), fill=(30, 30, 36, 255))
    ims = scaled(im, s)
    shadowed(ims, base, (840 - ims.width / 2, 330 - ims.height / 2), blur=12, off=(0, 8))

# ------------------------------------------------------------------ thermometers + heat chevrons (S6)
def thermometer(level, col, icon):
    w, h = 110, 420
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = w // 2
    d.rounded_rectangle((cx - 22, 70, cx + 22, h - 70), radius=22, fill=(255, 255, 255, 255), outline=(30, 32, 38, 255), width=5)
    d.ellipse((cx - 42, h - 112, cx + 42, h - 28), fill=(255, 255, 255, 255), outline=(30, 32, 38, 255), width=5)
    d.ellipse((cx - 30, h - 100, cx + 30, h - 40), fill=col)
    top = (h - 80) - level * (h - 80 - 90)
    d.rounded_rectangle((cx - 11, top, cx + 11, h - 70), radius=11, fill=col)
    for k in range(6):
        y = 100 + k * 42; d.line([(cx + 24, y), (cx + 38, y)], fill=(30, 32, 38, 255), width=4)
    # icon badge on top
    d.ellipse((cx - 32, 0, cx + 32, 64), fill=(255, 255, 255, 255), outline=(30, 32, 38, 255), width=4)
    if icon == "air":
        for k, yy in enumerate((20, 32, 44)):
            d.arc((cx - 20, yy - 8, cx + 4, yy + 8), 200, 360, fill=(30, 32, 38, 255), width=4)
            d.line([(cx - 20 + 4 * k, yy), (cx + 18, yy)], fill=(30, 32, 38, 255), width=4)
    else:
        d.polygon([(cx - 18, 46), (cx - 10, 18), (cx + 18, 18), (cx + 18, 46)], fill=(120, 190, 240, 255), outline=(30, 32, 38, 255))
        d.line([(cx - 4, 24), (cx - 9, 40)], fill=(255, 255, 255, 255), width=4)
    return im

def lerpc(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)

def thermos(base, f, a, b):
    t = (f - a) / (b - a)
    s1 = ease_out_back((f - a) / 7)
    air = thermometer(0.55, (232, 60, 50, 255), "air")
    gt = ease_io((t - 0.12) / 0.5)
    glass = thermometer(0.55 - 0.42 * gt, lerpc((232, 60, 50), (60, 140, 235), gt), "glass")
    for im, x in ((air, 95), (glass, 905)):
        ims = scaled(im, s1 * 0.85)
        shadowed(ims, base, (x - ims.width / 2, 560 - ims.height / 2), blur=10, off=(0, 6))
    # heat leaving the glass: orange chevrons rising
    d = ImageDraw.Draw(base)
    gl = A[str(f)]["glass"]
    for k in range(9):
        ph = ((f - a) * 0.035 + k / 9.0) % 1.0
        x = 300 + (k * 61) % 480
        y0 = gl[1] + 40
        y = y0 - ph * 520
        al = int(255 * math.sin(math.pi * ph))
        sz = 22
        d.line([(x - sz, y + sz * 0.6), (x, y - sz * 0.2), (x + sz, y + sz * 0.6)], fill=(255, 150, 40, al), width=7, joint="curve")

# ------------------------------------------------------------------ product cards (S8 / S15)
def cream_bg(f):
    bg = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    top, bot = (250, 244, 232), (236, 226, 206)
    d = ImageDraw.Draw(bg)
    for y in range(0, H, 4):
        t = y / H
        d.rectangle((0, y, W, y + 4), fill=lerpc(top, bot, t))
    # soft radial glow
    glow = Image.new("L", (W, H), 0); gd = ImageDraw.Draw(glow)
    gd.ellipse((-200, 300, W + 200, 1500), fill=90)
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    bg.paste((255, 255, 250, 255), (0, 0), glow)
    return bg

def card(content, pad=30, radius=34):
    w, h = content.width + 2 * pad, content.height + 2 * pad
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=(255, 255, 255, 255))
    c.alpha_composite(content, (pad, pad))
    return c

def round_img(im, radius=26, border=8, bcol=(255, 255, 255, 255)):
    w, h = im.size
    out = Image.new("RGBA", (w + 2 * border, h + 2 * border), (0, 0, 0, 0)); d = ImageDraw.Draw(out)
    d.rounded_rectangle((0, 0, out.width - 1, out.height - 1), radius=radius + border, fill=bcol)
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
    out.paste(im, (border, border), m)
    return out

def circle_inset(name, size, border=9):
    im = img(name).resize((size, size), Image.LANCZOS)
    out = Image.new("RGBA", (size + 2 * border, size + 2 * border), (0, 0, 0, 0)); d = ImageDraw.Draw(out)
    d.ellipse((0, 0, out.width - 1, out.height - 1), fill=(255, 255, 255, 255))
    out.alpha_composite(im, (border, border))
    d.ellipse((border - 2, border - 2, out.width - border + 1, out.height - border + 1), outline=YEL + (255,), width=5)
    return out

def shot8(f, a, b):
    base = cream_bg(f)
    snow(base, f, 0.35)
    t = (f - a)
    cov = img("cover_cutout.png")
    cw = 820; cov_s = cov.resize((cw, int(cov.height * cw / cov.width)), Image.LANCZOS)
    c = card(cov_s, pad=46)
    s = ease_out_back(t / 9) * (1 + 0.025 * t / (b - a))
    cs = scaled(c, s)
    y = 820 + 40 * (1 - ease_out(t / 9))
    shadowed(cs, base, (540 - cs.width / 2, y - cs.height / 2), blur=26, off=(0, 22), alpha=70)
    if t > 12:
        p = pill("WINDSHIELD COVER", 40, border=(0, 0, 0, 40))
        ps = scaled(p, ease_out_back((t - 12) / 7))
        shadowed(ps, base, (540 - ps.width / 2, y - cs.height / 2 - 40 - ps.height / 2), blur=8, off=(0, 5), alpha=80)
    # sparkle on the cover
    if 18 < t < 40:
        sp = (t - 18) / 22
        d = ImageDraw.Draw(base)
        sx, sy = 540 - 260 + 520 * sp, y - 120 + 60 * sp
        r = 34 * math.sin(math.pi * sp)
        d.polygon([(sx, sy - r), (sx + r * 0.22, sy - r * 0.22), (sx + r, sy), (sx + r * 0.22, sy + r * 0.22), (sx, sy + r),
                   (sx - r * 0.22, sy + r * 0.22), (sx - r, sy), (sx - r * 0.22, sy - r * 0.22)], fill=(255, 255, 255, 230))
    return base

def shot15(f, a, b):
    base = cream_bg(f)
    snow(base, f, 0.3)
    t = f - a
    cov = img("cover_cutout.png"); car = img("cover_on_car.png")
    iw = 680
    c1 = cov.resize((iw, int(cov.height * iw / cov.width)), Image.LANCZOS)
    c2 = round_img(car.resize((iw, int(car.height * iw / car.width)), Image.LANCZOS), 24, 0)
    content = Image.new("RGBA", (iw, c1.height + 40 + c2.height), (0, 0, 0, 0))
    content.alpha_composite(c1, (0, 0)); content.alpha_composite(c2, (0, c1.height + 40))
    c = card(content, pad=40)
    s = ease_out_back(t / 9) * (1 + 0.02 * t / (b - a))
    cs = scaled(c, s)
    y = 690
    shadowed(cs, base, (540 - cs.width / 2, y - cs.height / 2), blur=26, off=(0, 22), alpha=70)
    # PRODUCT LINK pill + bouncing arrow toward bottom-left product link
    if t > 16:
        pt = t - 16
        p = pill("PRODUCT LINK", 38, border=(0, 0, 0, 40))
        ps = scaled(p, ease_out_back(pt / 7))
        shadowed(ps, base, (720 - ps.width / 2, 1430 - ps.height / 2), blur=8, off=(0, 5), alpha=80)
        bob = 18 * math.sin(pt * 0.45)
        ar = Image.new("RGBA", (300, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(ar)
        d.line([(280, 30), (60, 100)], fill=YEL + (255,), width=22)
        d.polygon([(20, 112), (95, 56), (112, 128)], fill=YEL + (255,))
        ar2 = Image.new("RGBA", ar.size, (0, 0, 0, 0)); ar2.paste((25, 25, 30, 255), (0, 0), ar.split()[3])
        ar2 = ar2.filter(ImageFilter.MaxFilter(9)); ar2.alpha_composite(ar)
        ars = scaled(ar2, ease_out_back(pt / 6))
        shadowed(ars, base, (300 - ars.width / 2 + bob * 0.6, 1545 - ars.height / 2 + bob * 0.4), blur=8, off=(0, 6), alpha=90)
    return base

# ------------------------------------------------------------------ per-frame
NIGHT = {"S5", "S6", "S12"}
def compose(f):
    sh, a, b = shot_of(f)
    if sh == "S8": base = shot8(f, a, b)
    elif sh == "S15": base = shot15(f, a, b)
    else:
        base = Image.open(f"{FR}/f{f:04d}.png").convert("RGBA")
        # cut punch-in (subtle zoom that settles) - hook gets a stronger one
        k = f - a
        z = (1.10 if sh == "S1" else 1.035) - ((1.10 if sh == "S1" else 1.035) - 1) * ease_out(k / (8 if sh == "S1" else 5))
        if z > 1.001:
            bw, bh = int(W * z), int(H * z)
            base = base.resize((bw, bh), Image.LANCZOS).crop(((bw - W) // 2, (bh - H) // 2, (bw - W) // 2 + W, (bh - H) // 2 + H))
        an = A[str(f)]
        if sh in ("S1", "S2", "S3"):
            sc_ = an.get("scraper")
            if sc_ and 0 <= sc_[0] <= W and any(f0 + 3 <= f <= f1 for f0, f1 in ((-14, 30), (38, 74), (82, 136))): chips(base, f, (sc_[0], sc_[1]), f)   # only while the blade is pushing
        snow(base, f, 1.0 if sh in NIGHT else 0.6, sh in NIGHT)
        if sh == "S2": clock(base, f, a, b)
        if sh == "S5":
            t = f - a
            if t > 6:
                p = pill("OVERNIGHT", 38, border=(0, 0, 0, 40)); ps = scaled(p, ease_out_back((t - 6) / 7))
                shadowed(ps, base, (760 - ps.width / 2, 300 - ps.height / 2), blur=8, off=(0, 5), alpha=90)
        if sh == "S6":
            thermos(base, f, a, b)
            label(base, "GLASS", an["glass"], f, a + 10, side=(90, -170))
        if sh == "S7": label(base, "OLD TOWEL", an["towel"], f, a + 26, side=(0, -330))
        if sh == "S9":
            label(base, "MAGNETS", an["magnet"], f, a + 16, side=(150, -180))
            t = f - (a + 18)
            if t > 0:
                ci = scaled(circle_inset("magnet_circle.png", 230), ease_out_back(t / 7))
                shadowed(ci, base, (200 - ci.width / 2, 420 - ci.height / 2), blur=10, off=(0, 8))
        if sh == "S10":
            label(base, "DOOR FLAP", an["doorflap"], f, a + 20, side=(-120, -320))
            t = f - (a + 4)
            if t > 0:
                ci = scaled(circle_inset("door_flap_circle.png", 230), ease_out_back(t / 7))
                shadowed(ci, base, (190 - ci.width / 2, 940 - ci.height / 2), blur=10, off=(0, 8))
        if sh == "S11":
            label(base, "MIRROR COVER", an["mirror"], f, a + 24, side=(250, -260))
            t = f - (a + 6)
            if t > 0:
                ph = round_img(img("mirror_cover.png").resize((330, 227), Image.LANCZOS), 22, 8)
                ps = scaled(ph, ease_out_back(t / 7))
                shadowed(ps, base, (760 - ps.width / 2, 360 - ps.height / 2), blur=10, off=(0, 8))
    try_this(base)
    caption(base, f)
    return base.convert("RGB")

if __name__ == "__main__":
    for f in range(F0, F1 + 1):
        out = f"{OUT}/c{f:04d}.png"
        sh, a, b = shot_of(f)
        if sh not in ("S8", "S15") and not os.path.exists(f"{FR}/f{f:04d}.png"):
            continue
        compose(f).save(out, compress_level=1)
    print("composed", F0, F1)
