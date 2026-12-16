# usage: python render_frames.py blend outdir pct frames(comma or a-b) [skip_existing]
import bpy, sys, os, time
blend, outdir, pct, frames = sys.argv[1:5]
skip = len(sys.argv) > 5
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
sc.render.resolution_percentage = int(pct)
fl = []
for part in frames.split(','):
    if '-' in part:
        a, b = map(int, part.split('-')); fl += list(range(a, b + 1))
    else: fl.append(int(part))
os.makedirs(outdir, exist_ok=True)
for f in fl:
    out = os.path.join(outdir, "f%04d.png" % f)
    if skip and os.path.exists(out) and os.path.getsize(out) > 10000: continue
    sc.frame_set(f); sc.render.filepath = out
    t = time.time(); bpy.ops.render.render(write_still=True)
    print("FRAME", f, round(time.time() - t, 1), flush=True)
