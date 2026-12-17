# Renders frames in 4 parallel processes. usage: python render.py <out_dir> [first last | list f1,f2,..] [--skip] [--half]
import sys, os, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shots

def job(a):
    f, out, half, skip = a
    p = f"{out}/f{f:04d}.png"
    if skip and os.path.exists(p): return 0
    t = time.time(); im = shots.render(f)
    if half: im = im.resize((540, 960))
    im.save(p, compress_level=1); return time.time() - t

if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    args = [x for x in sys.argv[2:] if not x.startswith("--")]
    if args and args[0] == "list": frames = [int(v) for v in args[1].split(",")]
    elif len(args) >= 2: frames = list(range(int(args[0]), int(args[1]) + 1))
    else: frames = list(range(shots.NFR))
    t0 = time.time()
    with Pool(4) as p:
        ts = p.map(job, [(f, out, "--half" in sys.argv, "--skip" in sys.argv) for f in frames], chunksize=4)
    done = [t for t in ts if t > 0]
    print(f"rendered {len(done)} frames in {time.time()-t0:.1f}s wall, {sum(done)/max(1,len(done)):.2f}s/frame per process")
