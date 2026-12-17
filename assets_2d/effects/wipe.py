"""Soft left-to-right wipe between two images of the same size (p = 0 shows a, p = 1 shows b)."""
from PIL import Image

def soft_wipe(a, b, p, softness=0.18):
    w, h = a.size
    g = Image.linear_gradient("L").rotate(90, expand=True).resize((w, 1))   # 0 at left -> 255 at right
    # edge position moves from -softness to 1 + softness
    e = -softness + p * (1 + 2 * softness)
    lut = []
    for v in range(256):
        x = v / 255
        t = (e - x) / softness + 0.5
        lut.append(int(255 * max(0.0, min(1.0, t))))
    m = g.point(lut).resize((w, h))
    return Image.composite(b, a, m)

def demo():
    a = Image.new("RGB", (420, 420), (60, 40, 140)); b = Image.new("RGB", (420, 420), (238, 242, 248))
    return soft_wipe(a, b, 0.5)
