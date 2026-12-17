"""Pills: rounded labels with equal padding on all sides, text centred on the visual centre of the capitals.
Optional icons: "check" (green tick) and "thermo" (thermometer). Style presets below cover the tag, white labels,
small yellow tags, quiet dark chips, the check pill and the link pill."""
from functools import lru_cache
from PIL import Image, ImageDraw
from ..core import font, hexc, FONT_B, INK, WHITE, YEL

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

# ---- style presets (keyword dicts for pill_img / pill_size)
def tag_kw(text): return dict(text=text, size=34, fg=WHITE, bg=(17, 17, 20), pad=16, fontpath=FONT_B)        # e.g. GOOD TO KNOW
def label_kw(text, minw=0): return dict(text=text, size=34, fg=INK, bg=WHITE, pad=16, fontpath=FONT_B, minw=minw)
def small_kw(text, minw=0): return dict(text=text, size=28, fg=INK, bg=YEL, pad=16, fontpath=FONT_B, minw=minw)
def chip_kw(text): return dict(text=text, size=28, fg=WHITE, bg=(14, 16, 26, 200), pad=16, fontpath=FONT_B)
def check_kw(text): return dict(text=text, size=34, fg=INK, bg=WHITE, pad=16, fontpath=FONT_B, icon="check")
def link_kw(text): return dict(text=text, size=30, fg=INK, bg=WHITE, pad=16, fontpath=FONT_B)
def temp_chip_kw(value_f, minw=168):
    return dict(text=f"{value_f}°F", size=40, fg=WHITE, bg=(14, 16, 26, 200), pad=16, fontpath=FONT_B, minw=minw, icon="thermo")

def demo():
    base = Image.new("RGBA", (560, 560), (40, 60, 100, 255)); y = 24
    for kw in (tag_kw("GOOD TO KNOW"), label_kw("STANDING STILL"), small_kw("BULKY"), chip_kw("UP TO 4 HRS"),
               check_kw("GOOD COAT = ENOUGH"), link_kw("LINKED ON THIS VIDEO"), temp_chip_kw(92)):
        im = pill_img(**kw); base.alpha_composite(im, (24, y)); y += im.height + 12
    return base.convert("RGB")
