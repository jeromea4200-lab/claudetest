# Shot logic for the heated-jacket explainer (brief v2): scenes, overlay layout data and frame compositing.
# layout(f) returns overlay boxes + subject boxes without drawing, so check_layout.py can test every frame fast.
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # heated_jacket_ad/
sys.path.insert(0, os.path.dirname(ROOT))                                     # repo root, for the assets_2d library
from assets_2d.core import *
from assets_2d.effects.thermal import th, thermal_rgb, add_heat
from assets_2d.effects.wisps import wisps
from assets_2d.effects.snow import snow, THERMAL_SNOW
from assets_2d.effects.breath import breath_puffs
from assets_2d.characters.house import person_front, person_side, person_bbox, flat_pal, th_pal
from assets_2d.characters.poses import blink, shiver_offset as shiver
from assets_2d.clothing.coats import LAYER_STACK
from assets_2d.products import heated_jacket as HJ
from assets_2d.props.dog import dog_side, lead, DOG_TH
from assets_2d.props.shovel import shovel_geo, draw_shovel, stuck_shovel
from assets_2d.props.hand_warmers import hand_warmer_heat
from assets_2d.props.scale_icon import scale_icon
from assets_2d.props.bus_shelter import bus_shelter as bus_stop, street_lamp
from assets_2d.scenes.street import env_pal, sky_ground, buildings
from assets_2d.scenes.park import park
from assets_2d.scenes.bleachers import bleachers
from assets_2d.scenes.snowy_yard import snow_pile
from assets_2d.ui.pills import pill_img, pill_size, tag_kw, label_kw, small_kw, chip_kw, check_kw, link_kw, temp_chip_kw
from assets_2d.ui.cards import card_img as _card_img
from assets_2d.ui.captions import caption_layout, draw_caption, CAP_Y
from assets_2d.ui.arrow import draw_arrow as _draw_arrow
LST = f"{ROOT}/assets/listing"
def card_img(name, cw): return _card_img(f"{LST}/{name}", cw)

T = json.load(open(f"{ROOT}/audio/timing.json"))
NFR = int(math.ceil(T["duration"] * FPS))
_st = [0] + [int(math.floor(s["t0"] * FPS + 0.5)) for s in T["sentences"][1:]]
SHOTS = [(i + 1, _st[i], (_st[i + 1] if i + 1 < len(_st) else NFR)) for i in range(len(_st))]
def shot_of(f):
    for n, a, b in SHOTS:
        if a <= f < b: return n, a, b
    return SHOTS[-1]
def word_frame(word, after=0.0):
    for c in T["captions"]:
        for w in c["words"]:
            if w["w"].strip("?,.").lower() == word and w["t0"] >= after: return int(math.floor(w["t0"] * FPS + 0.5))
    raise KeyError(word)

S7 = SHOTS[6][1]
CUT_GAMES = word_frame("games"); CUT_COMMUTE = word_frame("commutes"); CUT_WORK = word_frame("outdoor")
CUT_TILES = word_frame("real") - 3                # starts on "a real difference"
LAYER_EVENTS = [word_frame("pile"), word_frame("pile") + 12, word_frame("pile") + 24]   # 3 puffs on "pile on layers"
HALF = 532; GAP = 16; RX0 = HALF + GAP


# ------------------------------------------------------------------ palettes in thermal
def hero_heated_th(): return HJ.thermal_palette("high")
def bystander_th(k=1.0): return th_pal(coat=lerp(0.36, 0.27, k), face=lerp(0.74, 0.62, k), hand=lerp(0.40, 0.31, k), head=0.3)
BYSTANDER_POSE = dict(beanie=False, scarf=False, hood_up=True, arms="hug", hunch=1.0, mouth="shiver")

# ------------------------------------------------------------------ shot scenes (return RGB 1080x1920)
def s1_scene(lt, n):
    cv = Cv(W, H, 1, "L"); e = env_pal(True)
    sky_ground(cv, e); buildings(cv, e); bus_stop(cv, e, 520); street_lamp(cv, e, 70, thermal=True)
    k = ease_io(lt / n)
    dx, dy = shiver(lt)
    A = person_front(cv, 540 + dx, 1190 + dy, 0.95, th_pal(coat=lerp(0.50, 0.26, k), face=lerp(0.88, 0.8, k), hand=lerp(0.42, 0.33, k)),
                     dict(hunch=0.7 + 0.3 * k, arms="hug", mouth="shiver", blink=blink(lt, 60, 20)))
    wisps(cv, [(A["head"][0], A["top"] + 40, 36), (A["shoulders"][0][0] + 30, A["sy"], 26), (A["shoulders"][1][0] - 30, A["sy"], 26),
               (A["neck"][0], A["neck"][1] - 10, 20)], lt + 30, strength=1.15)
    return thermal_rgb(cv.im)

def s2_scene(lt, n):
    L = Cv(HALF, H, 1, "L"); e = env_pal(True)
    sky_ground(L, e, off=lt * 9); buildings(L, e, off=lt * 4); park(L, e, off=lt * 9, thermal=True)
    person_side(L, 260, 1170, 0.78, th_pal(coat=0.68, face=0.88, hand=0.62, head=0.55), lt * 0.36, 1.0)
    R = Cv(HALF, H, 1, "L")
    sky_ground(R, e); buildings(R, e, off=700); bus_stop(R, e, 236)
    k = ease_io(lt / n)
    dx, dy = shiver(lt, 2.0 * k)
    A = person_front(R, 252 + dx, 1170 + dy, 0.78, th_pal(coat=lerp(0.6, 0.27, k), face=lerp(0.88, 0.8, k), hand=lerp(0.55, 0.33, k)),
                     dict(hunch=k, arms="hug" if k > 0.35 else "hang", mouth="shiver" if k > 0.5 else "flat", blink=blink(lt, 55, 10)))
    wisps(R, [(A["head"][0], A["top"] + 30, 30), (A["shoulders"][0][0] + 24, A["sy"], 22), (A["shoulders"][1][0] - 24, A["sy"], 22)],
          lt, strength=0.6 + 0.6 * k)
    return split(thermal_rgb(L.im), thermal_rgb(R.im))

def split(left, right):
    base = Image.new("RGB", (W, H), (10, 12, 22))
    base.paste(left, (0, 0)); base.paste(right, (RX0, 0))
    ImageDraw.Draw(base).rectangle((HALF + GAP // 2 - 1, 0, HALF + GAP // 2, H), fill=(120, 132, 168))
    return base

LAYER_COLS = LAYER_STACK
def s3_layers_state(f):
    nl = 1 + sum(1 for ev in LAYER_EVENTS if f >= ev)
    g_t = [1.0, 1.14, 1.28, 1.42]; a_t = [0.10, 0.28, 0.44, 0.58]
    g = g_t[nl - 1]; a = a_t[nl - 1]; pop = 0.0
    if nl > 1:
        ev = LAYER_EVENTS[nl - 2]; t = (f - ev) / 7
        g = lerp(g_t[nl - 2], g_t[nl - 1], ease_out_back(t, 2.2)); a = lerp(a_t[nl - 2], a_t[nl - 1], ease_out_back(t, 2.2))
        pop = 1 - clamp((f - ev) / 9)
    if nl == 4:   # tries to lower the arms, they spring back up
        tt = f - LAYER_EVENTS[2] - 14
        if tt > 0: a -= 0.10 * math.sin(tt * 0.35) * math.exp(-tt * 0.04) * (1 if tt < 60 else 0)
    return nl, g, a, pop

def s3_scene(lt, n, f):
    L = Cv(HALF, H, 2, "RGB"); e = env_pal(False)
    sky_ground(L, e); buildings(L, e, off=300)
    nl, g, a, pop = s3_layers_state(f)
    pal = flat_pal("hero_coat")
    A = person_front(L, 266, 1170, 0.72, pal, dict(layers=LAYER_COLS[:nl], girth=g, arms="stiff", arm_out=a, coat="layers",
                                                  look=(0, -0.3) if nl == 4 else (0, 0), blink=blink(lt, 50, 5)))
    left = L.out().convert("RGBA")
    if pop > 0:   # little fabric "poof" clouds as a layer lands
        lay = Image.new("RGBA", left.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for k in range(8):
            ang = k / 8 * math.tau + 0.3
            r = 150 + 90 * (1 - pop)
            cx, cy = 266 + math.cos(ang) * r, A["core"][1] + math.sin(ang) * r * 1.2
            rr = 16 + 14 * (1 - pop)
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(255, 255, 255, int(200 * pop)))
        left.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2)))
    R = Cv(HALF, H, 1, "L"); et = env_pal(True)
    sky_ground(R, et); buildings(R, et, off=900)
    dx, dy = shiver(lt, 1.6, 4)
    B = person_front(R, 252 + dx, 1170 + dy, 0.72, th_pal(coat=0.29, face=0.84, hand=0.34), dict(arms="pockets", hunch=0.6, blink=blink(lt, 58, 30)))
    hand_warmer_heat(R, B["pockets"])
    return split(left.convert("RGB"), thermal_rgb(R.im))

S4_X, S4_Y, S4_S = 360, 1100, 0.92
def s4_scene(lt, n):
    cv = Cv(W, H, 1, "L"); e = env_pal(True)
    sky_ground(cv, e); buildings(cv, e, off=200); bus_stop(cv, e, 700)
    br = math.sin(lt * 0.12)
    A = person_front(cv, S4_X, S4_Y, S4_S, hero_heated_th(), dict(coat="puffer", hood_down=True, shoulder_drop=1.0, breath=br,
                                                                  mouth="smile", blink=blink(lt, 70, 25)))
    HJ.zone_glow_thermal(cv, A, S4_S, lt)
    return thermal_rgb(cv.im)

def s5_scene(lt, n, f):
    s4n, s4a, _ = SHOTS[3]
    base = s4_scene(f - s4a, SHOTS[3][2] - s4a)
    k = ease_io(lt / 10)
    base = base.filter(ImageFilter.GaussianBlur(5 * k)) if k > 0.05 else base
    base = Image.blend(base, Image.new("RGB", (W, H), (8, 10, 20)), 0.66 * k)
    b = base.convert("RGBA")
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse((300, 470, 780, 950), fill=(255, 170, 80, int(60 * k)))
    b.alpha_composite(glow.filter(ImageFilter.GaussianBlur(60)))
    a = 0.13 * math.sin(lt * 0.2) * ease_io(lt / 6)
    ic = scale_icon(a, ease_io((lt - 2) / 8))
    b.alpha_composite(ic, (540 - ic.width // 2, 720 - ic.height // 2))
    return b.convert("RGB")

def s6_scene(lt, n):
    cv = Cv(W, H, 1, "L"); e = env_pal(True)
    sky_ground(cv, e, off=lt * 10); buildings(cv, e, off=lt * 4 + 400); park(cv, e, off=lt * 10, thermal=True)
    ph = lt * 0.34
    D = dog_side(cv, 735, 1160, 0.9, DOG_TH, lt * 0.5)
    P = person_side(cv, 400, 1160, 0.82, th_pal(coat=0.66, face=0.88, hand=0.6, head=0.52), ph, 0.85, dict(leash_hand=True))
    lead(cv, P["hand"], D["collar"], lt, th(0.3), 5, 40)
    return thermal_rgb(cv.im)

# --- shot 7 vignettes
def vignette(kind, lt, f):
    cv = Cv(W, H, 1, "L"); e = env_pal(True)
    sky_ground(cv, e)
    if kind == "games": bleachers(cv, e, t=lt)
    elif kind == "commute": buildings(cv, e, off=1300); bus_stop(cv, e, 540)
    elif kind == "work":
        buildings(cv, e, off=500)
        snow_pile(cv, e, 130, 1150)
    else: park(cv, e, off=200, thermal=True)
    hx, bx, yy, s = 360, 735, 1170, 0.82
    # bystander (ordinary coat, cold, shivering)
    dx, dy = shiver(lt, 2.0, 7)
    if kind == "work":
        stuck_shovel(cv, bx + 150, 1170, e)
    Bp = person_front(cv, bx + dx, yy + dy, s, bystander_th(), dict(BYSTANDER_POSE, blink=blink(lt, 45, 9)))
    wisps(cv, [(Bp["head"][0], Bp["top"] + 30, 28), (Bp["shoulders"][0][0] + 20, Bp["sy"], 20), (Bp["shoulders"][1][0] - 20, Bp["sy"], 20)], lt + 11, 0.9, seed=3)
    # hero in the heated jacket (warm)
    pose = dict(coat="puffer", hood_down=True, shoulder_drop=1.0, mouth="smile", breath=math.sin(lt * 0.12), blink=blink(lt, 64, 33))
    if kind == "work":
        G, Bl, lo, p = shovel_geo(hx, yy, s, lt / 26)
        shovel = lambda c: draw_shovel(c, G, Bl, p, e)
        pose.update(hands=(G, lo), bend=1, prop=shovel)
    A = person_front(cv, hx, yy, s, hero_heated_th(), pose)
    HJ.zone_glow_thermal(cv, A, s, lt, rings=False)
    return thermal_rgb(cv.im)

TILE_W, TILE_H = 244, 288
TILE_SRC = (140, 236, 940, 1180)
def tile_rects():
    x0 = 540 - (3 * TILE_W + 64) / 2; y0 = 600
    return [(x0 + i * (TILE_W + 32), y0, x0 + i * (TILE_W + 32) + TILE_W, y0 + TILE_H) for i in range(3)]

def s7_scene(lt, n, f):
    if f < CUT_GAMES: return vignette("intro", lt, f)
    if f < CUT_COMMUTE: return vignette("games", lt, f)
    if f < CUT_WORK: return vignette("commute", lt, f)
    if f < CUT_TILES: return vignette("work", lt, f)
    base = vgrad(W, H, hexc("1b2a4a"), hexc("2c3d63"), "RGB").copy().convert("RGBA")
    rects = tile_rects()
    for i, kind in enumerate(("games", "commute", "work")):
        st = CUT_TILES + (2 - i) * 2
        p = ease_io((f - st) / 12)
        src = tuple(lerp(a, b, p) for a, b in zip((0, 0, W, H), TILE_SRC))
        dst = tuple(lerp(a, b, p) for a, b in zip((0, 0, W, H), rects[i]))
        im = vignette(kind, lt, f).crop(tuple(int(v) for v in src))
        dw, dh = int(dst[2] - dst[0]), int(dst[3] - dst[1])
        im = im.resize((dw, dh), Image.LANCZOS).convert("RGBA")
        rad = int(lerp(0, 24, p)); bd = int(lerp(0, 6, p))
        if rad:
            m = Image.new("L", (dw * 2, dh * 2), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, dw * 2 - 1, dh * 2 - 1), radius=rad * 2, fill=255)
            m = m.resize((dw, dh), Image.LANCZOS)
            fr_ = Image.new("RGBA", (dw + 2 * bd, dh + 2 * bd), (0, 0, 0, 0))
            ImageDraw.Draw(fr_).rounded_rectangle((0, 0, dw + 2 * bd - 1, dh + 2 * bd - 1), radius=rad + bd, fill=(255, 255, 255, 255))
            fr_.paste(im, (bd, bd), m)
            shadowed(base, fr_, (dst[0] - bd, dst[1] - bd), blur=14, off=(0, 10), alpha=int(110 * p))
        else:
            base.alpha_composite(im, (int(dst[0]), int(dst[1])))
    return base.convert("RGB")

S8_X, S8_Y, S8_S = 190, 1180, 0.72
def s8_scene(lt, n):
    cv = Cv(W, H, 2, "RGB"); e = env_pal(False, dusk=True)
    sky_ground(cv, e); buildings(cv, e, off=1700); bus_stop(cv, e, 820)
    pal = flat_pal("hero_heated")
    A = person_front(cv, S8_X, S8_Y, S8_S, pal, dict(coat="puffer", hood_down=True, shoulder_drop=1.0, mouth="smile",
                                                    breath=math.sin(lt * 0.12), blink=blink(lt, 52, 30)))
    base = cv.out().convert("RGBA")
    HJ.zone_glow_flat(base, A, lt, "high", scale=S8_S)
    breath_puffs(base, A["mouth"], lt)
    return base.convert("RGB")


# ------------------------------------------------------------------ overlay layout (data only)
def P(kind, kw, x, y, scale=1.0, alpha=1.0, sliding=False, group=None, anchor="tl"):
    w, h = pill_size(**kw)
    if anchor == "c": x, y = x - w / 2, y - h / 2
    if anchor == "tr": x = x - w
    cx, cy = x + w / 2, y + h / 2
    box = (cx - w * scale / 2, cy - h * scale / 2, cx + w * scale / 2, cy + h * scale / 2)
    return dict(kind=kind, kw=kw, box=box, scale=scale, alpha=alpha, sliding=sliding, group=group)

def pop(t): return ease_out(t)          # no overshoot: pills never poke past the margins

def temp_chip(f, n0, n1, a, b):
    v = int(round(lerp(n0, n1, ease_io((f - a) / (b - a)))))
    return P("chip", temp_chip_kw(v), 940, 230, anchor="tr")

def zoom_of(f):
    n, a, b = shot_of(f); lt = f - a
    if n == 1: return 1.08 - 0.08 * ease_out(lt / 8), (540, 760)
    if n in (4, 6): return 1.0 + 0.025 * ease_io(lt / (b - a)), (540, 760)
    return 1.0, (540, 760)

def zoom_box(bx, z, c):
    if z == 1.0: return bx
    return (c[0] + (bx[0] - c[0]) * z, c[1] + (bx[1] - c[1]) * z, c[0] + (bx[2] - c[0]) * z, c[1] + (bx[3] - c[1]) * z)

def layout(f):
    n, a, b = shot_of(f); lt = f - a
    O, SUB = [], []
    O.append(P("tag", tag_kw("GOOD TO KNOW"), 54, 150))
    z, zc = zoom_of(f)
    if n == 1:
        O.append(temp_chip(f, 92, 71, a, b - 6))
        SUB.append(person_bbox(540, 1190, 0.95))
    elif n == 2:
        mw = max(pill_size(**label_kw("WALKING"))[0], pill_size(**label_kw("STANDING STILL"))[0])
        s_ = pop((lt - 2) / 7)
        O.append(P("label", label_kw("WALKING", mw), 54, 230, s_))
        O.append(P("label", label_kw("STANDING STILL", mw), RX0 + 54, 230, s_))
        SUB += [(140, 1170 - 900 * 0.78, 400, 1170), person_bbox(RX0 + 252, 1170, 0.78)]
    elif n == 3:
        mw = max(pill_size(**label_kw("LAYERS"))[0], pill_size(**label_kw("HAND WARMERS"))[0])
        s_ = pop((lt - 2) / 7)
        O.append(P("label", label_kw("LAYERS", mw), 54, 230, s_))
        O.append(P("label", label_kw("HAND WARMERS", mw), RX0 + 54, 230, s_))
        sw = max(pill_size(**small_kw("BULKY"))[0], pill_size(**small_kw("ONE SPOT"))[0])
        hand_f = word_frame("hand")
        if f >= LAYER_EVENTS[2] + 4: O.append(P("small", small_kw("BULKY", sw), 54, 310, pop((f - LAYER_EVENTS[2] - 4) / 7)))
        if f >= hand_f: O.append(P("small", small_kw("ONE SPOT", sw), RX0 + 54, 310, pop((f - hand_f) / 7)))
        _, g, ao, _ = s3_layers_state(f)
        SUB += [person_bbox(266, 1170, 0.72, g, ao), person_bbox(RX0 + 252, 1170, 0.72)]
    elif n == 4:
        w1 = pill_size(**chip_kw("3 HEAT LEVELS"))[0]; w2 = pill_size(**chip_kw("UP TO 4 HRS"))[0]
        x0 = 540 - (w1 + w2 + 16) / 2; y = 1146
        t1 = word_frame("thin") - a; t2 = t1 + 10
        if lt >= t1: O.append(P("chip", chip_kw("3 HEAT LEVELS"), x0, y + 12 * (1 - ease_out((lt - t1) / 8)), alpha=ease_out((lt - t1) / 8)))
        if lt >= t2: O.append(P("chip", chip_kw("UP TO 4 HRS"), x0 + w1 + 16, y + 12 * (1 - ease_out((lt - t2) / 8)), alpha=ease_out((lt - t2) / 8)))
        cs = 14
        if lt >= cs:
            cw = 268; card = card_img("back_view.png", cw)
            p = ease_out((lt - cs) / 8); x = lerp(W + 20, 640, p)
            O.append(dict(kind="card", name="back_view.png", cw=cw, box=(x, 300, x + card.width, 300 + card.height), sliding=p < 1, alpha=1, scale=1, group=None))
        SUB.append(zoom_box(person_bbox(S4_X, S4_Y, S4_S), z, zc))
    elif n == 5:
        SUB.append((310, 490, 770, 950))
    elif n == 6:
        t = word_frame("good") - a
        if lt >= t:
            O.append(P("check", check_kw("GOOD COAT = ENOUGH"),
                       540, 230 + 28, pop((lt - t) / 7), anchor="c"))
        SUB += [zoom_box((290, 1160 - 905 * 0.82, 540, 1160), z, zc), zoom_box((600, 900, 880, 1160), z, zc)]
    elif n == 7:
        if f < CUT_TILES: SUB += [person_bbox(360, 1170, 0.82), person_bbox(735, 1170, 0.82)]
        else: SUB += [tuple(r) for r in tile_rects()]
    elif n == 8:
        cs = 6
        if lt >= cs:
            cw = 388; card = card_img("man_front.png", cw)
            p = ease_out((lt - cs) / 8); x = lerp(W + 20, 540 - card.width / 2, p)
            O.append(dict(kind="card", name="man_front.png", cw=cw, box=(x, 560, x + card.width, 560 + card.height), sliding=p < 1, alpha=1, scale=1, group=None))
        if lt >= 14:
            cap = caption_layout(T, f)["box"]
            O.append(P("link", link_kw("LINKED ON THIS VIDEO"), 540, CAP_Y + 64 + 32 + 26,
                       pop((lt - 14) / 7), anchor="c", group="link"))
            pb = O[-1]["box"]
            if lt >= 18:
                bob = 6 * math.sin((lt - 18) * 0.25)
                ax0, ay0 = pb[0] - 16, (pb[1] + pb[3]) / 2
                O.append(dict(kind="arrow", box=(124 + bob, ay0 - 10, ax0, 1560 + bob), p=ease_out((lt - 18) / 8), bob=bob,
                              start=(ax0, ay0), end=(132 + bob, 1546 + bob), sliding=False, alpha=1, scale=1, group="link"))
        SUB.append(person_bbox(S8_X, S8_Y, S8_S))
    cap = caption_layout(T, f)
    O.append(dict(kind="caption", box=cap["box"], cap=cap, sliding=False, group=None, alpha=1, scale=1))
    return dict(shot=n, lt=lt, overlays=O, subjects=SUB, zoom=(z, zc))


# ------------------------------------------------------------------ rendering
OUTDOOR_THERMAL = {1, 2, 4, 6, 7}
def scene(f):
    n, a, b = shot_of(f); lt = f - a; dur = b - a
    if n == 1: return s1_scene(lt, dur)
    if n == 2: return s2_scene(lt, dur)
    if n == 3: return s3_scene(lt, dur, f)
    if n == 4: return s4_scene(lt, dur)
    if n == 5: return s5_scene(lt, dur, f)
    if n == 6: return s6_scene(lt, dur)
    if n == 7: return s7_scene(lt, dur, f)
    return s8_scene(lt, dur)

def draw_arrow(base, o): _draw_arrow(base, o["start"], o["end"], o["p"])

def render(f):
    L = layout(f)
    im = scene(f)
    z, zc = L["zoom"]
    if z > 1.0005:
        bw, bh = int(round(W * z)), int(round(H * z))
        im = im.resize((bw, bh), Image.BICUBIC)
        ox, oy = int(round(zc[0] * z - zc[0])), int(round(zc[1] * z - zc[1]))
        im = im.crop((ox, oy, ox + W, oy + H))
    base = im.convert("RGBA")
    capbox = L["overlays"][-1]["box"]
    n = L["shot"]
    if n in OUTDOOR_THERMAL and not (n == 7 and f >= CUT_TILES): snow(base, f, avoid=capbox, color=THERMAL_SNOW, alpha=0.8)
    elif n in (3, 8) or (n == 7 and f >= CUT_TILES): snow(base, f, avoid=capbox)
    for o in L["overlays"]:
        k = o["kind"]
        if k in ("tag", "label", "small", "chip", "check", "link"):
            im_ = with_alpha(scaled(pill_img(**o["kw"]), o["scale"]), o["alpha"])
            if o["scale"] <= 0.02 or o["alpha"] <= 0.01: continue
            shadowed(base, im_, (o["box"][0], o["box"][1]), blur=8, off=(0, 4), alpha=70 if k != "chip" else 40)
        elif k == "card":
            shadowed(base, card_img(o["name"], o["cw"]), (o["box"][0], o["box"][1]), blur=18, off=(0, 10), alpha=85)
        elif k == "arrow":
            draw_arrow(base, o)
        elif k == "caption":
            draw_caption(base, o["cap"])
    return base.convert("RGB")
