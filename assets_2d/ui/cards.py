"""Product photo card: a cropped listing photo on a white rounded card (radius 28, 16 px padding). Draw it with
core.shadowed(...) for the soft shadow; slide it in with an 8-frame ease-out."""
from functools import lru_cache
from PIL import Image, ImageDraw

@lru_cache(maxsize=16)
def card_img(path, cw, pad=16, radius=28):
    """path: image file (a crop of a listing photo); cw: content width in px"""
    src = Image.open(path).convert("RGBA")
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

def demo():
    import os
    from ..core import shadowed
    base = Image.new("RGBA", (420, 420), (40, 60, 100, 255))
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "heated_jacket_ad/assets/listing/back_view.png")
    if os.path.exists(p): shadowed(base, card_img(p, 268), (60, 20), blur=18, off=(0, 10), alpha=85)
    return base.convert("RGB")
