"""The house character: a simple flat geometric person (round head, beanie + scarf, rounded body) built from separate
parts with fixed-length two-segment limbs. Front view (stand / shiver / relaxed / pockets / hug / stiff arms /
holding a prop) and side view (walk / jog / leash hand). Works in flat colour (Cv "RGB", supersampled) and in thermal
(Cv "L" with th_pal heat values). Anchors are returned so clothing, products, props and effects can attach:
head, mouth, neck, chest, core, hands, shoulders, pockets, sy (shoulder line), hem, top."""
import math
from ..core import lerp, hexc, darker
from ..effects.thermal import th
from .ik import ik, limb_dir
from ..clothing import coats, hats, scarves

HEIGHT = 925   # character height in px at scale 1 (feet to pom-pom)

def flat_pal(kind="hero_coat"):
    """flat colours. kinds: hero_coat (ordinary teal coat), hero_heated (black heated jacket)"""
    p = dict(skin=hexc("f2c29b"), cheek=hexc("ee9c86"), nose=hexc("e7a385"), eye_w=(255, 255, 255), pupil=hexc("1d1f24"),
             mouth=hexc("7a3b34"), beanie=hexc("e3a72f"), beanie2=hexc("c98d1c"), pom=hexc("f7dc8f"),
             scarf=hexc("d0483f"), scarf2=hexc("b63a33"), hand=hexc("3b3f4a"), pants=hexc("2d3142"), boot=hexc("5a3b2a"),
             coat=hexc("3d6f8f"), line=hexc("2f5873"), zip=hexc("2a4a60"), button=hexc("2f5873"), hood=hexc("35627f"),
             hair=hexc("4a3426"), glow=None)
    if kind == "hero_heated":
        from ..products.heated_jacket import FLAT
        p.update(FLAT)
    return p

def th_pal(coat=0.3, face=0.85, hand=0.4, legs=None, head=None, scarf=None, boot=None):
    """thermal palette from body-part temperatures (0 = coldest, 1 = hottest)"""
    legs = coat * 0.85 + 0.03 if legs is None else legs
    head = coat * 0.9 + 0.05 if head is None else head
    scarf = coat * 0.9 + 0.08 if scarf is None else scarf
    boot = 0.24 if boot is None else boot
    return dict(skin=th(face), cheek=th(face), nose=th(face - 0.12), eye_w=th(face + 0.08), pupil=th(face + 0.1),
                mouth=th(face + 0.05), beanie=th(head), beanie2=th(head - 0.03), pom=th(head - 0.04), scarf=th(scarf),
                scarf2=th(scarf - 0.03), hand=th(hand), pants=th(legs), boot=th(boot), coat=th(coat), line=th(coat - 0.04),
                zip=th(coat - 0.03), button=th(coat + 0.02), hood=th(coat - 0.04), hair=th(head))

def person_bbox(x, y, s, girth=1.0, arm_out=0.0):
    """generous bounding box of a front-view character (for overlap checks)"""
    half = (118 * girth + 30 + 300 * math.sin(arm_out)) * s + 20
    return (x - max(half, 150 * s), y - 930 * s, x + max(half, 150 * s), y + 4)


def person_front(cv, x, y, s, pal, pose=None):
    """Front-facing whole person. (x, y) = ground point between the feet, s = scale (1.0 = 925 px tall).
    pose keys: hunch 0..1, girth, arms ("hang" | "hug" | "pockets" | "stiff"), arm_out (rad, for "stiff"),
    hands=(left_target, right_target) + bend to hold something, coat ("plain" | "puffer" | "layers"), layers [colours],
    chest_button, beanie, scarf, hood_up, hood_down, look (dx, dy), mouth ("flat" | "smile" | "shiver"), blink,
    breath (-1..1), shoulder_drop 0..1, prop (callable(cv) drawn in front of the torso, behind the hands)."""
    p = dict(hunch=0.0, girth=1.0, arms="hang", arm_out=0.0, coat="plain", layers=None, beanie=True, scarf=True,
             hood_up=False, hood_down=False, look=(0, 0), mouth="flat", blink=False, breath=0.0, hands=None,
             shoulder_drop=0.0, chest_button=True)
    if pose: p.update(pose)
    u = s; g = p["girth"]; hn = p["hunch"]
    br = p["breath"] * 3 * u
    sy = y - (690 + 16 * hn - 10 * p["shoulder_drop"]) * u - br     # shoulder line
    hy = y - (800 - 6 * hn) * u - br * 1.2                            # head centre
    hem = y - 372 * u
    sw = 118 * u * g
    # legs + boots
    for sd in (-1, 1):
        hip = (x + sd * 48 * u, y - 430 * u); knee = (x + sd * 52 * u, y - 232 * u); ank = (x + sd * 55 * u, y - 36 * u)
        cv.line([hip, knee, ank], pal["pants"], 64 * u)
        cv.ell(ank[0] + sd * 6 * u, y - 20 * u, 46 * u, 24 * u, pal["boot"])
    coats.hood_behind(cv, x, hy, sy, u, pal, up=p["hood_up"], down=p["hood_down"])
    layers = p["layers"] or [pal["coat"]]
    n = len(layers)
    coats.torso_layers(cv, x, sy, hem, u, g, layers)
    if p["coat"] == "puffer": coats.puffer_details(cv, x, sy, hem, sw, u, pal, p["chest_button"])
    elif p["coat"] == "plain": coats.plain_details(cv, x, sy, hem, u, pal)
    coats.layer_collars(cv, x, sy, u, layers)
    # neck + head
    cv.rect(x - 24 * u, hy + 40 * u, x + 24 * u, sy + 6 * u, pal["skin"])
    if p["scarf"]: scarves.scarf_front(cv, x, sy, u, pal)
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
    if p["beanie"]: hats.beanie_front(cv, x, hy, u, pal)
    if p["hood_up"]: coats.hood_front(cv, x, hy, u, pal)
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
        else:
            # gloved hand tucked into the pocket: the glove shows above a crisp pocket opening
            cv.circ((h[0], h[1] - 4 * u), 24 * u, pal["hand"])
            cv.rect(h[0] - 36 * u, h[1] + 2 * u, h[0] + 36 * u, h[1] + 34 * u, layers[-1], r=6 * u)
            cv.line([(h[0] - 36 * u, h[1] + 3 * u), (h[0] + 36 * u, h[1] + 3 * u)], pal["line"], 5 * u)
        hands.append(h)
    return dict(head=(x, hy, 72 * u), mouth=(x, hy + 46 * u), neck=(x, sy - 10 * u), chest=(x, sy + 120 * u),
                core=(x, (sy + hem) / 2), hands=hands, shoulders=[(x - sw, sy + 20 * u), (x + sw, sy + 20 * u)],
                pockets=[(x - 70 * u * g, hem - 70 * u), (x + 70 * u * g, hem - 70 * u)], sy=sy, hem=hem, sw=sw,
                top=hy - 108 * u)


def person_side(cv, x, y, s, pal, phase, amp=1.0, pose=None):
    """Side view walking (amp ~0.85-1.0) or jogging (amp ~1.3) to the right. phase advances ~0.3-0.4 per frame.
    pose keys: beanie, scarf, leash_hand (near hand held forward, e.g. holding a dog lead), coat ("plain" | "puffer")."""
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
        cv.line([sh, e, h], col, 54 * u); cv.circ(h, 24 * u, pal["hand"])
        return h
    # far limbs (darker)
    arm(phase, darker(pal["coat"]))
    leg(phase + math.pi, darker(pal["pants"]), darker(pal["boot"]))
    # torso
    cv.rect(x - 62 * u, sh[1] - 18 * u, x + 66 * u, y - 360 * u + bob, pal["coat"], r=36 * u)
    if p["coat"] == "puffer": coats.puffer_side_details(cv, x, sh[1] - 18 * u, y - 360 * u + bob, u, pal)
    leg(phase, pal["pants"], pal["boot"])
    # head
    cv.rect(x - 4 * u, hy + 30 * u, x + 40 * u, sh[1] + 4 * u, pal["skin"])
    if p["scarf"]: scarves.scarf_side(cv, x, sh[1], u, pal, phase)
    cv.ell(x + 14 * u, hy, 62 * u, 70 * u, pal["skin"])
    cv.ell(x + 72 * u, hy + 12 * u, 12 * u, 10 * u, pal["nose"])
    cv.ell(x + 40 * u, hy + 2 * u, 9 * u, 12 * u, pal["eye_w"]); cv.ell(x + 44 * u, hy + 4 * u, 6 * u, 7 * u, pal["pupil"])
    cv.ell(x + 26 * u, hy + 30 * u, 11 * u, 7 * u, pal["cheek"])
    cv.arc(x + 44 * u, hy + 34 * u, 14 * u, 8 * u, 20, 150, pal["mouth"], 4 * u)
    if p["beanie"]: hats.beanie_side(cv, x, hy, u, pal)
    h = arm(phase + math.pi, pal["coat"], leash=p["leash_hand"])
    return dict(head=(x + 14 * u, hy, 70 * u), mouth=(x + 60 * u, hy + 34 * u), hand=h, sh=sh, hip=hip,
                core=(x, (sh[1] + y - 360 * u) / 2), top=hy - 105 * u)


def demo():
    from ..core import Cv
    from .poses import shiver_pose, relaxed_pose
    cv = Cv(420, 420, 2, "RGB", (238, 242, 248))
    person_front(cv, 80, 410, 0.4, flat_pal(), shiver_pose(1.0)[0])
    person_front(cv, 210, 410, 0.4, flat_pal("hero_heated"), relaxed_pose(0))
    person_side(cv, 330, 410, 0.4, flat_pal(), 1.2, 1.0)
    return cv.out()
