"""TikTok captions: Poppins ExtraBold, white with a dark outline and soft shadow, the active word in yellow.
One line per chunk, shrinks to fit CAP_MAXW, fixed baseline CAP_Y, centred on x = 540.
T = timing dict with T["captions"] = [{"words": [{"w", "t0", "t1"}], "t0", "t1"}] (see narration.py)."""
from PIL import Image, ImageDraw
from ..core import font, FONT_XB, FPS, YEL, WHITE, ease_out, scaled, shadowed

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


def demo():
    T = {"captions": [{"t0": 0.0, "t1": 1.0, "words": [{"w": "Your", "t0": 0.0}, {"w": "winter", "t0": 0.3}, {"w": "coat", "t0": 0.6}]}]}
    base = Image.new("RGBA", (1080, 1920), (40, 60, 100, 255))
    draw_caption(base, caption_layout(T, 12))
    strip = base.crop((60, 1140, 1020, 1440)).resize((420, 131)).convert("RGB")
    out = Image.new("RGB", (420, 420), (40, 60, 100)); out.paste(strip, (0, 144)); return out
