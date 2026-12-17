"""Coats and layers for the house character (front view): torso layers (hoodies under a coat, each peeking out),
plain zip coat details, quilted puffer details (optional chest button), hood up / hood down.
All functions draw on a core.Cv; u = character scale; pal = character palette (see characters.house)."""

# ordinary coat colours used so far (flat): teal-blue parka; layer stack: green, purple, orange hoodies + coat
ORDINARY_COAT = dict(coat=(61, 111, 143), line=(47, 88, 115), zip=(42, 74, 96), button=(47, 88, 115), hood=(53, 98, 127))
LAYER_STACK = [(76, 175, 122), (138, 99, 201), (240, 138, 60), (61, 111, 143)]   # 3 hoodies + the coat

def hood_behind(cv, x, hy, sy, u, pal, up=False, down=False):
    """drawn before the torso: hood up (behind the head) or hood down (bunched behind the neck)"""
    if up:
        cv.ell(x, hy - 6 * u, 86 * u, 94 * u, pal["hood"])
    if down:
        cv.ell(x, sy - 4 * u, 100 * u, 44 * u, pal["hood"])
        cv.arc(x, sy - 4 * u, 100 * u, 44 * u, 190, 350, pal["line"], 4 * u)

def hood_front(cv, x, hy, u, pal):
    """drawn after the head: the hood rim framing the face"""
    cv.arc(x, hy - 4 * u, 74 * u, 84 * u, 200, 340, pal["hood"], 16 * u)

def torso_layers(cv, x, sy, hem, u, g, layers):
    """one torso shape per layer, innermost first; girth g grows across layers and inner ones hang lower"""
    n = len(layers)
    for i, col in enumerate(layers):
        gi = 1 + (g - 1) * (i + 1) / n if n > 1 else g
        swi, hwi = 118 * u * gi, 108 * u * gi
        hemi = hem + (n - 1 - i) * 16 * u
        cv.poly([(x - swi + 30 * u, sy - 10 * u), (x + swi - 30 * u, sy - 10 * u), (x + swi, sy + 28 * u),
                 (x + hwi + 6 * u, hemi), (x - hwi - 6 * u, hemi), (x - swi, sy + 28 * u)], col)
        for sd in (-1, 1): cv.ell(x + sd * (swi - 30 * u), sy + 24 * u, 32 * u, 36 * u, col)

def layer_collars(cv, x, sy, u, layers):
    """stacked collars of inner layers at the neck (only when there is more than one layer)"""
    n = len(layers)
    if n > 1:
        for i, col in enumerate(layers):
            w_ = (60 + 12 * (n - 1 - i)) * u
            cv.ell(x, sy - 6 * u, w_, 20 * u, col)

def plain_details(cv, x, sy, hem, u, pal):
    cv.line([(x, sy - 4 * u), (x, hem - 2 * u)], pal["zip"], 5 * u, caps=False)
    for sd in (-1, 1):
        cv.rect(x + sd * 82 * u - 26 * u, hem - 92 * u, x + sd * 82 * u + 26 * u, hem - 84 * u, pal["line"], r=3 * u)

def puffer_details(cv, x, sy, hem, sw, u, pal, chest_button=True):
    """quilting arcs, full zip, zipped side pockets and (optional) small square logo button on the left chest"""
    for k in range(1, 7):
        yy = sy + 30 * u + k * 50 * u
        if yy > hem - 8 * u: break
        cv.arc(x, yy - 26 * u, sw * 0.98, 30 * u, 20, 160, pal["line"], 4 * u)
    cv.line([(x, sy - 4 * u), (x, hem - 2 * u)], pal["zip"], 5 * u, caps=False)
    if chest_button:
        cv.rect(x + 46 * u, sy + 84 * u, x + 68 * u, sy + 106 * u, pal["button"], r=4 * u)
    for sd in (-1, 1):
        cv.line([(x + sd * 74 * u, hem - 120 * u), (x + sd * 84 * u, hem - 50 * u)], pal["line"], 4 * u, caps=False)

def puffer_side_details(cv, x, top, bottom, u, pal):
    """quilting lines on the side-view torso"""
    for k in range(1, 7):
        yy = top + 18 * u + k * 50 * u
        if yy > bottom - 10 * u: break
        cv.line([(x - 58 * u, yy), (x + 62 * u, yy)], pal["line"], 4 * u, caps=False)

COAT_DETAILS = {"plain": plain_details, "puffer": puffer_details, "layers": None}

def demo():
    from ..characters.house import person_front, flat_pal
    from ..core import Cv
    cv = Cv(420, 420, 2, "RGB", (238, 242, 248))
    pal = flat_pal()
    person_front(cv, 110, 410, 0.42, pal, dict(coat="plain"))
    person_front(cv, 310, 410, 0.42, pal, dict(layers=LAYER_STACK, girth=1.42, arms="stiff", arm_out=0.58, coat="layers"))
    return cv.out()
