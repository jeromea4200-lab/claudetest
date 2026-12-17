"""Snowy bus stop scene: street sky/ground + buildings + shelter with bench and sign (+ optional street lamp)."""
from .street import sky_ground, buildings, GROUND
from ..props.bus_shelter import bus_shelter, street_lamp

def bus_stop_scene(cv, e, cx=540, build_off=0.0, lamp_x=None, thermal=False):
    sky_ground(cv, e); buildings(cv, e, off=build_off); bus_shelter(cv, e, cx)
    if lamp_x is not None: street_lamp(cv, e, lamp_x, thermal=thermal)

def demo():
    from ..core import Cv
    from ..effects.thermal import thermal_rgb
    from .street import env_pal
    from PIL import Image
    a = Cv(1080, 1920, 1, "RGB"); bus_stop_scene(a, env_pal(False, dusk=True), 540, lamp_x=60)
    b = Cv(1080, 1920, 1, "L"); bus_stop_scene(b, env_pal(True), 540, lamp_x=60, thermal=True)
    out = Image.new("RGB", (420, 420), (238, 240, 245))
    out.paste(a.out().crop((0, 250, 1080, 1330)).resize((210, 210)), (0, 105))
    out.paste(thermal_rgb(b.im).crop((0, 250, 1080, 1330)).resize((210, 210)), (210, 105))
    return out
