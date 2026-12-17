# Builds assets_2d/catalog.png from every module's demo() (420x420 previews with their names).
# usage: python assets_2d/make_catalog.py
import os, sys, importlib, pkgutil, traceback
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import assets_2d
from assets_2d.core import font, FONT_B

TW, LH, COLS = 420, 46, 5
mods = []
for m in sorted(pkgutil.walk_packages(assets_2d.__path__, "assets_2d."), key=lambda m: m.name):
    if m.ispkg or m.name.endswith("make_catalog"): continue
    mod = importlib.import_module(m.name)
    if hasattr(mod, "demo"): mods.append((m.name.replace("assets_2d.", ""), mod))
tiles, fails = [], []
for name, mod in mods:
    try:
        im = mod.demo().convert("RGB")
        im.thumbnail((TW, TW), Image.LANCZOS)
        t = Image.new("RGB", (TW, TW), (238, 240, 245)); t.paste(im, ((TW - im.width) // 2, (TW - im.height) // 2))
        tiles.append((name, t))
    except Exception:
        fails.append(name); traceback.print_exc()
rows = (len(tiles) + COLS - 1) // COLS
sheet = Image.new("RGB", (COLS * (TW + 16) + 16, rows * (TW + LH + 16) + 16 + 70), (24, 26, 34))
d = ImageDraw.Draw(sheet)
d.text((16, 18), f"assets_2d catalog — {len(tiles)} modules", font=font(FONT_B, 34), fill=(255, 255, 255))
for i, (name, t) in enumerate(tiles):
    x = 16 + (i % COLS) * (TW + 16); y = 86 + (i // COLS) * (TW + LH + 16)
    sheet.paste(t, (x, y)); d.text((x + 4, y + TW + 8), name, font=font(FONT_B, 24), fill=(235, 235, 240))
sheet.save(f"{HERE}/catalog.png")
print(f"catalog.png: {len(tiles)} demos, failed: {fails or 'none'}", sheet.size)
