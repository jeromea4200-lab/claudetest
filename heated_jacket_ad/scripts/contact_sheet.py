# Contact sheet: usage python contact_sheet.py <frames_dir> <out.png> f1,f2,... [cols] [thumb_w]
import sys
from PIL import Image, ImageDraw, ImageFont
d, out, fl = sys.argv[1], sys.argv[2], [int(v) for v in sys.argv[3].split(",")]
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 6; tw = int(sys.argv[5]) if len(sys.argv) > 5 else 270
th = tw * 16 // 9; rows = (len(fl) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (tw + 8) + 8, rows * (th + 34) + 8), (30, 30, 36)); dr = ImageDraw.Draw(sheet)
for i, f in enumerate(fl):
    im = Image.open(f"{d}/f{f:04d}.png").convert("RGB").resize((tw, th), Image.LANCZOS)
    x = 8 + (i % cols) * (tw + 8); y = 8 + (i // cols) * (th + 34)
    sheet.paste(im, (x, y)); dr.text((x + 4, y + th + 6), f"f{f}", fill=(230, 230, 230))
sheet.save(out); print(out, sheet.size)
