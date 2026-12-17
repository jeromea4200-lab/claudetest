"""Balance-scale icon (cream, flat) that tips by angle a (radians). Returns an RGBA image (1.32*size wide x size)."""
import math
from PIL import Image, ImageDraw
from ..core import with_alpha

def scale_icon(a, alpha=1.0, size=460, color=(255, 246, 228, 255)):
    S = 2; sz = size; k = size / 460
    pad = int(sz * 0.16)                    # side room so tilted pans are never clipped
    im = Image.new("RGBA", ((sz + 2 * pad) * S, sz * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = color; cx = (sz / 2 + pad) * S; M = S * k
    d.polygon([(cx - 80 * M, 420 * M), (cx + 80 * M, 420 * M), (cx + 50 * M, 392 * M), (cx - 50 * M, 392 * M)], fill=c)
    d.rectangle((cx - 9 * M, 120 * M, cx + 9 * M, 396 * M), fill=c)
    py = 120 * M; L_ = 180 * M
    ends = [(cx + sd * L_ * math.cos(a), py + sd * L_ * math.sin(a)) for sd in (-1, 1)]
    d.line(ends, fill=c, width=int(14 * M)); d.ellipse((cx - 18 * M, py - 18 * M, cx + 18 * M, py + 18 * M), fill=c)
    for ex, ey in ends:
        pan_y = ey + 150 * M
        d.line([(ex, ey), (ex - 62 * M, pan_y)], fill=c, width=int(4 * M)); d.line([(ex, ey), (ex + 62 * M, pan_y)], fill=c, width=int(4 * M))
        d.chord((ex - 76 * M, pan_y - 40 * M, ex + 76 * M, pan_y + 40 * M), 0, 180, fill=c)
    im = im.resize((sz + 2 * pad, sz), Image.LANCZOS)
    return with_alpha(im, alpha)

def demo():
    base = Image.new("RGBA", (420, 420), (20, 24, 40, 255))
    ic = scale_icon(0.12, size=300); base.alpha_composite(ic, ((420 - ic.width) // 2, 60))
    return base.convert("RGB")
