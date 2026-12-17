"""Pose presets for the house character. Front-view presets return pose dicts for person_front; walk/jog return
(phase, amp) for person_side. t = frame number (for idle motion)."""
import math
from ..core import noise1

def blink(t, period=67, off=0):
    """True on 3 frames every `period` frames"""
    return (t + off) % period in (0, 1, 2)

def shiver_offset(t, amp=2.0, seed=0):
    """small random body jitter (about +-2 px) for shivering"""
    return (amp * noise1(t, seed), amp * 0.5 * noise1(t, seed + 9))

def stand_pose(t=0):
    return dict(arms="hang", blink=blink(t))

def shiver_pose(k=1.0, t=0, seed=0):
    """cold: shoulders hunched, arms hugging the chest, chattering mouth. Returns (pose, (dx, dy) jitter)."""
    return (dict(hunch=0.7 + 0.3 * k, arms="hug", mouth="shiver", blink=blink(t, 60, 20)), shiver_offset(t, 2.0 * k, seed))

def relaxed_pose(t=0, hood_down=True):
    """warm and comfortable: shoulders dropped, slow breathing, smile"""
    return dict(shoulder_drop=1.0, breath=math.sin(t * 0.12), mouth="smile", blink=blink(t, 70, 25), hood_down=hood_down)

def pockets_pose(t=0):
    return dict(arms="pockets", hunch=0.6, blink=blink(t, 58, 30))

def holding_pose(left_target, right_target, prop=None, bend=1):
    """both hands reach (fixed-length arms) to grip points; prop(cv) is drawn between torso and hands"""
    return dict(hands=(left_target, right_target), bend=bend, prop=prop)

def stiff_arms_pose(arm_out, layers, girth):
    """too many layers: arms stick out stiffly"""
    return dict(layers=layers, girth=girth, arms="stiff", arm_out=arm_out, coat="layers")

def walk(t, speed=0.36): return (t * speed, 1.0)
def jog(t, speed=0.5): return (t * speed, 1.3)

def demo():
    from ..core import Cv
    from .house import person_front, person_side, flat_pal
    from ..clothing.coats import LAYER_STACK
    cv = Cv(420, 420, 2, "RGB", (238, 242, 248)); p = flat_pal()
    for i, pose in enumerate((stand_pose(), shiver_pose()[0], pockets_pose(), stiff_arms_pose(0.5, LAYER_STACK, 1.4))):
        person_front(cv, 55 + i * 92, 260, 0.26, p, pose)
    for i, (ph, amp) in enumerate((walk(3), jog(3))):
        person_side(cv, 130 + i * 160, 412, 0.15, p, ph, amp)
    return cv.out()
