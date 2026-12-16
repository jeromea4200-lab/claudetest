# Projects 3D anchor empties to screen pixels for every frame -> anchors.json
import bpy, sys, json
from bpy_extras.object_utils import world_to_camera_view
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); sc = bpy.context.scene; cam = sc.camera
names = [o.name for o in bpy.data.objects if o.name.startswith("A_")]
extra = {"scraper": "ArmR_SBlade", "lens": "LensRing", "carroot": "Car_Root"}
out = {}
for f in range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(f); d = {}
    for n in names:
        p = world_to_camera_view(sc, cam, bpy.data.objects[n].matrix_world.translation)
        d[n[2:]] = [round(p.x * 1080, 1), round((1 - p.y) * 1920, 1), round(p.z, 2)]
    for k, n in extra.items():
        p = world_to_camera_view(sc, cam, bpy.data.objects[n].matrix_world.translation)
        d[k] = [round(p.x * 1080, 1), round((1 - p.y) * 1920, 1), round(p.z, 2)]
    out[f] = d
json.dump(out, open(sys.argv[2], "w"))
print("anchors", len(out))
