# Automatic overlap / safe-zone check for every frame (runs on layout data only, no drawing).
# Rules: overlays (tag, caption, labels, chips, cards, pills, arrow) stay inside the TikTok safe area unless
# they are sliding in; no two overlays overlap (except parts of one group); no overlay covers a subject;
# at most one label/chip/card on screen at a time besides the tag and captions (the end card + its link pill excepted).
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shots
from shots import SAFE

def inter(a, b, m=0):
    return a[0] < b[2] - m and b[0] < a[2] - m and a[1] < b[3] - m and b[1] < a[3] - m

fails = []
for f in range(shots.NFR):
    L = shots.layout(f)
    O = [o for o in L["overlays"] if o["scale"] > 0.02 and o["alpha"] > 0.01]
    for o in O:
        b = o["box"]
        if not o["sliding"] and (b[0] < SAFE[0] - 0.5 or b[1] < SAFE[1] or b[2] > SAFE[2] + 0.5 or b[3] > SAFE[3]):
            fails.append((f, "safe-zone", o["kind"], tuple(round(v) for v in b)))
    extra = [o for o in O if o["kind"] in ("label", "small", "chip", "check", "link", "card")]
    if len(extra) > 1 and not (L["shot"] == 8 and {o["kind"] for o in extra} <= {"card", "link"}):
        fails.append((f, "more-than-one-label", tuple(o["kind"] for o in extra)))
    for i in range(len(O)):
        for j in range(i + 1, len(O)):
            a, b = O[i], O[j]
            if a["group"] and a["group"] == b["group"]: continue
            if inter(a["box"], b["box"]): fails.append((f, "overlap", a["kind"], b["kind"]))
        for s in L["subjects"]:
            if inter(O[i]["box"], s): fails.append((f, "covers-subject", O[i]["kind"], tuple(round(v) for v in s)))
print(f"checked {shots.NFR} frames: {len(fails)} failures")
seen = set()
for x in fails:
    key = x[1:3]
    if key in seen: continue
    seen.add(key); print("  first at frame", x)
sys.exit(1 if fails else 0)
