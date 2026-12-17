"""Fixed-length two-segment limbs: 2-bone IK and forward limb helpers. Never stretches a limb: if the target is
out of reach, the hand stops at 98.5% reach and the clamp is logged in CLAMPS (move the body instead)."""
import math
from ..core import clamp

CLAMPS = []

def ik(a, t, l1, l2, bend):
    """a: shoulder/hip, t: target, l1/l2: segment lengths, bend: +1/-1 picks the elbow side. Returns (elbow, hand)."""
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

def limb_dir(a, ang, l):
    """end point of a segment of length l from a, at angle ang from straight down (positive = +x)"""
    return (a[0] + l * math.sin(ang), a[1] + l * math.cos(ang))

def demo():
    from PIL import Image
    from ..core import Cv
    cv = Cv(420, 420, 2, "RGB", (245, 246, 250))
    sh = (210, 120)
    for k, tgt in enumerate(((330, 260), (120, 300), (260, 380), (400, 120))):
        e, h = ik(sh, tgt, 120, 110, 1)
        cv.line([sh, e, h], (60 + 40 * k, 110, 200 - 30 * k), 18)
        cv.circ(tgt, 6, (230, 60, 60))
    return cv.out()
