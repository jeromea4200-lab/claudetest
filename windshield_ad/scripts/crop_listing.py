# Crops only the relevant parts of the listing photos (no full images used).
import sys
from PIL import Image,ImageDraw,ImageFilter,ImageOps
import numpy as np
src,out=sys.argv[1],sys.argv[2]
L=lambda n:Image.open(f"{src}/{n}.png").convert("RGB")
i00=L("00_5a00a42504af4bfc8246c9e80f3459ed");i03=L("03_ba13cb7ffc544d36b16c0fc132f3386f");i05=L("05_7d5a9a30686d4c388a4d8468a05d5e9f")
# A: cover product cutout (alpha) from top of img05
a=i05.crop((55,15,750,425)); arr=np.array(a).astype(int)
white=(arr.min(axis=2)>236)
from scipy import ndimage
lab,_=ndimage.label(white); border=set(lab[0,:])|set(lab[-1,:])|set(lab[:,0])|set(lab[:,-1]); border.discard(0)
bg=np.isin(lab,list(border))
alpha=Image.fromarray((~bg*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
a=a.convert("RGBA");a.putalpha(alpha);a=a.crop(a.getbbox());a=a.resize((a.width*2,a.height*2),Image.LANCZOS);a.save(f"{out}/cover_cutout.png")
# B: cover-on-blue-car photo, bottom of img05
i05.crop((0,455,800,800)).resize((1600,690),Image.LANCZOS).save(f"{out}/cover_on_car.png")
# C: mirror cover photo (no text banner)
i03.crop((8,432,398,700)).resize((780,536),Image.LANCZOS).save(f"{out}/mirror_cover.png")
# D: door flap close-up (circle detail) and E: magnet close-up circle
def circ(im,cx,cy,r,name,scale=4):
    c=im.crop((cx-r,cy-r,cx+r,cy+r)).resize((2*r*scale,2*r*scale),Image.LANCZOS).convert("RGBA")
    m=Image.new("L",c.size,0);ImageDraw.Draw(m).ellipse((0,0,c.width-1,c.height-1),fill=255)
    c.putalpha(m.filter(ImageFilter.GaussianBlur(1)));c.save(f"{out}/{name}.png")
circ(i03,478,655,62,"door_flap_circle")
circ(i00,500,522,66,"magnet_circle")
# door flap square detail (A-pillar area with flap tucked)
i03.crop((408,432,560,600)).resize((608,672),Image.LANCZOS).save(f"{out}/door_flap_photo.png")
print("ok")
