# Crops only the relevant parts of the listing photos (never whole images).
# usage: python crop_listing.py <listing_dir> <out_dir>
import sys, os
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
L = lambda n: Image.open(f"{src}/{n}.png").convert("RGB")
CROPS = {
    # photo 00: back view of the jacket with glowing pads (right half)
    "back_view.png": ("00", (496, 8, 796, 372)),
    # photo 01: man in front view (left part), head to the glowing pockets
    "man_front.png": ("01", (8, 20, 470, 660)),
}
for name, (n, box) in CROPS.items():
    im = L(n).crop(box)
    im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)   # 2x so cards stay sharp when scaled
    im.save(f"{out}/{name}")
    print(name, box, im.size)
