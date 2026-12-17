# Shot logic for the heated-jacket explainer (brief v3: thermal only in the hook, no split screens, one label at a time): scenes, overlay layout data and frame compositing.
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
from assets_2d.effects.frost import frost
from assets_2d.effects.wipe import soft_wipe
from assets_2d.characters.house import person_front, person_side, person_bbox, flat_pal, th_pal
from assets_2d.characters.poses import blink, shiver_offset as shiver
from assets_2d.clothing.coats import LAYER_STACK
from assets_2d.products import heated_jacket as HJ
from assets_2d.props.dog import dog_side, lead, DOG_TH
from assets_2d.props.shovel import shovel_geo, draw_shovel, stuck_shovel
from assets_2d.props.hand_warmers import hand_warmer_glow_flat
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


# ------------------------------------------------------------------ timing anchors (from the real audio)
CUT_GAMES = word_frame("games"); CUT_COMMUTE = word_frame("commutes"); CUT_WORK = word_frame("outdoor")
HOLD = word_frame("real") - 3                     # "a real difference": hold the last vignette and push in
LAYER_EVENTS = [word_frame("pile"), word_frame("pile") + 12, word_frame("pile") + 24]   # 3 puffs on "pile on layers"
CUT_POCKETS = word_frame("hand")                  # close-up of hands in pockets on "(or use) hand warmers"
ONE_SPOT = word_frame("that", after=8.5)          # "that heat one spot"
S2_STOP = word_frame("but", after=4.9)            # stops at the bus stop on "but freezing"
S2_LABEL = word_frame("freezing") + 2
S4_THIN = word_frame("thin"); S4_CORE = word_frame("your", after=12.0)
S4_CARD_IN = word_frame("work", after=10.0); S4_CARD_OUT = S4_THIN + 16
S4_CHIP1 = S4_CORE + 2; S4_CHIP2 = word_frame("no", after=13.0) + 6
WIPE = 6                                          # last frames of shot 1: thermal -> normal colours

# ------------------------------------------------------------------ characters (flat)
HERO = flat_pal("hero_coat")
HERO_JACKET = flat_pal("hero_heated")
BYSTANDER = dict(flat_pal("hero_coat"), coat=hexc("8a7f74"), line=hexc("6f665d"), zip=hexc("5e564f"), hood=hexc("7c7268"),
                 button=hexc("6f665d"), pants=hexc("3a3440"))
BYSTANDER_POSE = dict(beanie=False, scarf=False, hood_up=True, arms="hug", hunch=1.0, mouth="shiver")

def cold_pose(k, lt, seed=0):
    """k: 0 = fine, 1 = freezing (hunched, hugging, chattering)"""
    p = dict(hunch=k, arms="hug" if k > 0.3 else "hang", mouth="shiver" if k > 0.45 else "flat", blink=blink(lt, 55, 10 + seed))
    return p, shiver(lt, 2.0 * k, seed)

def cold_fx(base, A, s, lt, k_breath, k_frost, seed=5):
    breath_puffs(base, A["mouth"], lt, amount=k_breath, scale=s / 0.85)
    frost(base, A, s, k_frost, seed)

def flat_bus_stop(cx=540, build_off=0.0, dusk=False, lamp_x=None):
    cv = Cv(W, H, 2, "RGB"); e = env_pal(False, dusk=dusk)
    sky_ground(cv, e); buildings(cv, e, off=build_off); bus_stop(cv, e, cx)
    if lamp_x is not None: street_lamp(cv, e, lamp_x)
    return cv, e

# ------------------------------------------------------------------ shot 1: thermal hook, soft wipe to normal colours
def s1_thermal(lt, n):
    cv = Cv(W, H, 1, "L"); e = env_pal(True)
    sky_ground(cv, e); buildings(cv, e); bus_stop(cv, e, 520); street_lamp(cv, e, 70, thermal=True)
    k = ease_io(lt / n)
    dx, dy = shiver(lt)
    A = person_front(cv, 540 + dx, 1190 + dy, 0.95, th_pal(coat=lerp(0.50, 0.26, k), face=lerp(0.88, 0.8, k), hand=lerp(0.42, 0.33, k)),
                     dict(hunch=0.7 + 0.3 * k, arms="hug", mouth="shiver", blink=blink(lt, 60, 20)))
    wisps(cv, [(A["head"][0], A["top"] + 40, 36), (A["shoulders"][0][0] + 30, A["sy"], 26), (A["shoulders"][1][0] - 30, A["sy"], 26),
               (A["neck"][0], A["neck"][1] - 10, 20)], lt + 30, strength=1.15)
    return thermal_rgb(cv.im)

def s1_flat(lt):
    cv, e = flat_bus_stop(520, lamp_x=70)
    dx, dy = shiver(lt)
    A = person_front(cv, 540 + dx, 1190 + dy, 0.95, HERO, dict(hunch=1.0, arms="hug", mouth="shiver", blink=blink(lt, 60, 20)))
    base = cv.out().convert("RGBA"); cold_fx(base, A, 0.95, lt, 1.0, 0.7)
    return base.convert("RGB")

def s1_scene(lt, n):
    th_im = s1_thermal(lt, n)
    if lt < n - WIPE: return th_im
    p = ease_io((lt - (n - WIPE) + 1) / WIPE)
    return soft_wipe(th_im, s1_flat(lt), p)

# ------------------------------------------------------------------ shot 2: walking briskly, then stopping and freezing
S2_WALK0 = SHOTS[1][1]; S2_DIST = 900.0
def s2_cam(f):
    u = clamp((f - S2_WALK0) / (S2_STOP - 2 - S2_WALK0))
    V = S2_DIST / 0.9
    return V * (u if u <= 0.8 else 0.8 + (u - 0.8) - (u - 0.8) ** 2 / 0.4)

def s2_scene(lt, n, f):
    cam = s2_cam(f)
    cv = Cv(W, H, 2, "RGB"); e = env_pal(False)
    sky_ground(cv, e, off=cam); buildings(cv, e, off=cam * 0.5)
    for lx in (260, 1180): street_lamp(cv, e, lx - cam)
    bus_stop(cv, e, 1500 - cam)
    if f < S2_STOP - 2:
        u = clamp((f - S2_WALK0) / (S2_STOP - 2 - S2_WALK0))
        amp = 1.0 if u < 0.8 else lerp(1.0, 0.35, (u - 0.8) / 0.2)
        A = person_side(cv, 420, 1190, 0.85, HERO, cam * 0.045, amp)
        base = cv.out().convert("RGBA")
    else:
        k = ease_io((f - S2_STOP) / 30)
        pose, (dx, dy) = cold_pose(k, lt)
        A = person_front(cv, 420 + dx, 1190 + dy, 0.85, HERO, pose)
        base = cv.out().convert("RGBA")
        cold_fx(base, A, 0.85, lt, ease_io((f - S2_STOP - 6) / 12), ease_io((f - S2_STOP - 6) / 30))
    return base.convert("RGB")

# ------------------------------------------------------------------ shot 3: layers, then hands-in-pockets close-up
def s3_layers_state(f):
    nl = 1 + sum(1 for ev in LAYER_EVENTS if f >= ev)
    g_t = [1.0, 1.14, 1.28, 1.42]; a_t = [0.10, 0.28, 0.44, 0.58]
    g = g_t[nl - 1]; a = a_t[nl - 1]; pop = 0.0
    if nl > 1:
        ev = LAYER_EVENTS[nl - 2]; t = (f - ev) / 7
        g = lerp(g_t[nl - 2], g_t[nl - 1], ease_out_back(t, 2.2)); a = lerp(a_t[nl - 2], a_t[nl - 1], ease_out_back(t, 2.2))
        pop = 1 - clamp((f - ev) / 9)
    if nl == 4:   # tries to lower the arms, they spring back up
        tt = f - LAYER_EVENTS[2] - 7
        if tt > 0: a -= 0.12 * math.sin(tt * 0.45) * math.exp(-tt * 0.05)
    return nl, g, a, pop

def s3_scene(lt, n, f):
    if f < CUT_POCKETS:
        cv, e = flat_bus_stop(560, build_off=300)
        nl, g, a, pop = s3_layers_state(f)
        A = person_front(cv, 540, 1190, 0.85, HERO, dict(layers=LAYER_STACK[:nl], girth=g, arms="stiff", arm_out=a, coat="layers",
                                                        look=(0, -0.3) if nl == 4 else (0, 0), blink=blink(lt, 50, 5)))
        base = cv.out().convert("RGBA")
        if pop > 0:   # soft fabric "poof" clouds as a layer lands
            lay = Image.new("RGBA", base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            for k in range(8):
                ang = k / 8 * math.tau + 0.3
                r = 200 + 110 * (1 - pop)
                cx, cy = 540 + math.cos(ang) * r, A["core"][1] + math.sin(ang) * r * 1.15
                rr = 20 + 16 * (1 - pop)
                d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(255, 255, 255, int(200 * pop)))
            base.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2)))
        return base.convert("RGB")
    # medium close-up: background softly out of focus, hands in pockets, warm only at the hands, frosty shoulders
    bg, e = flat_bus_stop(700, build_off=300)
    base = bg.out().filter(ImageFilter.GaussianBlur(6)).convert("RGBA")
    pc = Cv(W, H, 2, "RGBA", (0, 0, 0, 0))
    dx, dy = shiver(lt, 2.4, 3)
    A = person_front(pc, 540 + dx, CU_Y + dy, CU_S, HERO, dict(arms="pockets", hunch=0.8, mouth="shiver", blink=blink(lt, 58, 30)))
    base.alpha_composite(pc.out())
    hand_warmer_glow_flat(base, A["pockets"], lt, CU_S, hands=A["hands"])
    cold_fx(base, A, CU_S, lt, 1.0, 1.0, seed=8)
    return base.convert("RGB")
CU_S = 1.5; CU_Y = 300 + 925 * CU_S

# ------------------------------------------------------------------ shot 4: the heated jacket warms up, frost melts
S4_X, S4_Y, S4_S = 360, 1100, 0.92
def s4_state(f):
    ramp = lambda f0, d=8: ease_io((f - f0) / d)
    zones = dict(collar=ramp(S4_THIN), back=ramp(S4_THIN + 7), pockets=ramp(S4_THIN + 14), core=ramp(S4_CORE, 18))
    warm = ramp(S4_CORE, 16)
    return zones, warm

def s4_scene(lt, n, f=None):
    f = SHOTS[3][1] + lt if f is None else f
    cv, e = flat_bus_stop(700, build_off=200)
    zones, warm = s4_state(f)
    k = 0.7 * (1 - warm)
    pose, (dx, dy) = cold_pose(k, lt, 2)
    pose.update(HJ.wear())
    if warm > 0.5: pose.update(shoulder_drop=1.0, breath=math.sin(lt * 0.12), mouth="smile")
    A = person_front(cv, S4_X + dx, S4_Y + dy, S4_S, HERO_JACKET, pose)
    base = cv.out().convert("RGBA")
    HJ.zone_glow_flat(base, A, lt, "high", scale=S4_S, zones=zones)
    cold_fx(base, A, S4_S, lt, 1 - warm, 0.8 * (1 - warm), seed=6)
    return base.convert("RGB")

# ------------------------------------------------------------------ shot 5: the question
def s5_scene(lt, n, f):
    base = s4_scene(f - SHOTS[3][1], SHOTS[3][2] - SHOTS[3][1], f=SHOTS[3][2] - 1 + 0 * lt)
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

# ------------------------------------------------------------------ shot 6: walking the dog, a good coat is enough
from assets_2d.props.dog import DOG_FLAT
def s6_scene(lt, n):
    cv = Cv(W, H, 2, "RGB"); e = env_pal(False)
    sky_ground(cv, e, off=lt * 10); buildings(cv, e, off=lt * 4 + 400); park(cv, e, off=lt * 10)
    D = dog_side(cv, 735, 1160, 0.9, DOG_FLAT, lt * 0.5)
    P_ = person_side(cv, 400, 1160, 0.82, HERO, lt * 0.34, 0.85, dict(leash_hand=True))
    lead(cv, P_["hand"], D["collar"], lt, hexc("2d3142"), 5, 40)
    return cv.out()

# ------------------------------------------------------------------ shot 7: full-frame vignettes in sequence
from assets_2d.props.shovel import SHOVEL_FLAT
def vignette(kind, lt, f):
    cv = Cv(W, H, 2, "RGB"); e = env_pal(False)
    sky_ground(cv, e)
    if kind == "games": bleachers(cv, e, t=lt)
    elif kind == "commute": buildings(cv, e, off=1300); bus_stop(cv, e, 540)
    elif kind == "work": buildings(cv, e, off=500); snow_pile(cv, e, 130, 1150)
    else: park(cv, e, off=200)
    hx, bx, yy, s = 360, 735, 1170, 0.82
    dx, dy = shiver(lt, 2.0, 7)
    if kind == "work": stuck_shovel(cv, bx + 150, 1170, e)
    B = person_front(cv, bx + dx, yy + dy, s, BYSTANDER, dict(BYSTANDER_POSE, blink=blink(lt, 45, 9)))
    pose = dict(HJ.wear(), shoulder_drop=1.0, mouth="smile", breath=math.sin(lt * 0.12), blink=blink(lt, 64, 33))
    if kind == "work":
        G, Bl, lo, p = shovel_geo(hx, yy, s, lt / 26)
        pose.update(hands=(G, lo), bend=1, prop=lambda c: draw_shovel(c, G, Bl, p, e))
    A = person_front(cv, hx, yy, s, HERO_JACKET, pose)
    base = cv.out().convert("RGBA")
    HJ.zone_glow_flat(base, A, lt, "low", scale=s)
    cold_fx(base, B, s, lt + 9, 1.0, 1.0, seed=11)
    return base.convert("RGB")

def s7_scene(lt, n, f):
    if f < CUT_GAMES: return vignette("intro", lt, f)
    if f < CUT_COMMUTE: return vignette("games", lt, f)
    if f < CUT_WORK: return vignette("commute", lt, f)
    return vignette("work", lt, f)

# ------------------------------------------------------------------ shot 8: soft close (dusk, normal colours)
S8_X, S8_Y, S8_S = 190, 1180, 0.72
def s8_scene(lt, n):
    cv, e = flat_bus_stop(820, build_off=1700, dusk=True)
    A = person_front(cv, S8_X, S8_Y, S8_S, HERO_JACKET, dict(HJ.wear(), shoulder_drop=1.0, mouth="smile",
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
    if n == 7 and f >= HOLD: return 1.0 + 0.22 * ease_io((f - HOLD) / (b - HOLD)), (360, 960)
    return 1.0, (540, 760)

def zoom_box(bx, z, c):
    if z == 1.0: return bx
    return (c[0] + (bx[0] - c[0]) * z, c[1] + (bx[1] - c[1]) * z, c[0] + (bx[2] - c[0]) * z, c[1] + (bx[3] - c[1]) * z)

def fade_window(f, f0, f1, d=6):
    """alpha for an element shown from f0 to f1 (fade in and out over d frames)"""
    return min(ease_out((f - f0) / d), ease_out((f1 - f) / d))

def layout(f):
    n, a, b = shot_of(f); lt = f - a
    O, SUB = [], []
    O.append(P("tag", tag_kw("GOOD TO KNOW"), 54, 150))
    z, zc = zoom_of(f)
    if n == 1:
        O.append(temp_chip(f, 92, 71, a, b - 6))
        SUB.append(person_bbox(540, 1190, 0.95))
    elif n == 2:
        if f >= S2_LABEL:
            O.append(P("label", label_kw("STANDING STILL"), 600, 470, pop((f - S2_LABEL) / 7)))
        SUB.append(person_bbox(420, 1190, 0.85))
    elif n == 3:
        if f < CUT_POCKETS:
            _, g, ao, _ = s3_layers_state(f)
            SUB.append(person_bbox(540, 1190, 0.85, g, ao))
        else:
            if f >= ONE_SPOT:
                O.append(P("small", small_kw("ONE SPOT"), 540, 1176, pop((f - ONE_SPOT) / 7), anchor="c"))
            SUB.append((540 - 300, 280, 540 + 300, 1120))          # head to the hands in the pockets
    elif n == 4:
        cw = 268; card = card_img("back_view.png", cw)
        if S4_CARD_IN <= f < S4_CARD_OUT + 8:
            p = ease_out((f - S4_CARD_IN) / 8) if f < S4_CARD_OUT else 1 - ease_in((f - S4_CARD_OUT) / 8)
            x = lerp(W + 20, 640, p)
            O.append(dict(kind="card", name="back_view.png", cw=cw, box=(x, 300, x + card.width, 300 + card.height), sliding=p < 1, alpha=1, scale=1, group=None))
        for txt, f0, f1 in (("3 HEAT LEVELS", S4_CHIP1, S4_CHIP2 - 2), ("UP TO 4 HRS", S4_CHIP2, b)):
            if f0 <= f < f1:
                al = fade_window(f, f0, f1) if f1 != b else ease_out((f - f0) / 6)
                O.append(P("chip", chip_kw(txt), 540, 1172 + 10 * (1 - ease_out((f - f0) / 8)), alpha=al, anchor="c"))
        SUB.append(zoom_box(person_bbox(S4_X, S4_Y, S4_S), z, zc))
    elif n == 5:
        SUB.append((310, 490, 770, 950))
    elif n == 6:
        t = word_frame("good") - a
        if lt >= t:
            O.append(P("check", check_kw("GOOD COAT = ENOUGH"), 540, 230 + 28, pop((lt - t) / 7), anchor="c"))
        SUB += [zoom_box((290, 1160 - 905 * 0.82, 540, 1160), z, zc), zoom_box((600, 900, 880, 1160), z, zc)]
    elif n == 7:
        SUB += [zoom_box(person_bbox(360, 1170, 0.82), z, zc)]
    elif n == 8:
        cs = 6
        if lt >= cs:
            cw = 388; card = card_img("man_front.png", cw)
            p = ease_out((lt - cs) / 8); x = lerp(W + 20, 540 - card.width / 2, p)
            O.append(dict(kind="card", name="man_front.png", cw=cw, box=(x, 560, x + card.width, 560 + card.height), sliding=p < 1, alpha=1, scale=1, group=None))
        if lt >= 14:
            O.append(P("link", link_kw("LINKED ON THIS VIDEO"), 540, CAP_Y + 64 + 32 + 26, pop((lt - 14) / 7), anchor="c", group="link"))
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
def scene(f):
    n, a, b = shot_of(f); lt = f - a; dur = b - a
    if n == 1: return s1_scene(lt, dur)
    if n == 2: return s2_scene(lt, dur, f)
    if n == 3: return s3_scene(lt, dur, f)
    if n == 4: return s4_scene(lt, dur, f)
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
    if n == 1:
        a, b = SHOTS[0][1], SHOTS[0][2]
        snow(base, f, avoid=capbox, color=THERMAL_SNOW if f < b - WIPE else (255, 255, 255), alpha=0.8)
    elif n != 5:
        snow(base, f, avoid=capbox)
    for o in L["overlays"]:
        k = o["kind"]
        if k in ("tag", "label", "small", "chip", "check", "link"):
            if o["scale"] <= 0.02 or o["alpha"] <= 0.01: continue
            im_ = with_alpha(scaled(pill_img(**o["kw"]), o["scale"]), o["alpha"])
            shadowed(base, im_, (o["box"][0], o["box"][1]), blur=8, off=(0, 4), alpha=int((70 if k != "chip" else 40) * o["alpha"]))
        elif k == "card":
            shadowed(base, card_img(o["name"], o["cw"]), (o["box"][0], o["box"][1]), blur=18, off=(0, 10), alpha=85)
        elif k == "arrow":
            draw_arrow(base, o)
        elif k == "caption":
            draw_caption(base, o["cap"])
    return base.convert("RGB")
