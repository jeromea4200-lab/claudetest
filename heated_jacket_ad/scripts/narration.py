# Voice 29E narration, sentence by sentence, with per-word timing taken from the model's own
# predicted phoneme durations (no guessing).
# usage: python narration.py <kokoro_dir> <audio_out_dir> [speed]
# <kokoro_dir> holds kokoro-v1.0.onnx and voices-v1.0.bin. A copy of the model that also outputs the
# duration tensor (/encoder/Round_output_0) is written next to it on first run (kokoro-dur.onnx).
import sys, os, json, numpy as np, soundfile as sf, onnxruntime as ort
from kokoro_onnx import Kokoro

KD, OUT = sys.argv[1], sys.argv[2]
SPEED = float(sys.argv[3]) if len(sys.argv) > 3 else 1.16
SR = 24000; UNIT = 600          # one predicted duration unit = 600 samples (25 ms), checked empirically

DUR_MODEL = f"{KD}/kokoro-dur.onnx"
if not os.path.exists(DUR_MODEL):
    import onnx
    m = onnx.load(f"{KD}/kokoro-v1.0.onnx")
    m.graph.output.append(onnx.helper.make_tensor_value_info("/encoder/Round_output_0", onnx.TensorProto.FLOAT, None))
    onnx.save(m, DUR_MODEL)

k = Kokoro(f"{KD}/kokoro-v1.0.onnx", f"{KD}/voices-v1.0.bin")
sess = ort.InferenceSession(DUR_MODEL)
g = k.get_voice_style
VOICE = g("am_onyx") * .45 + g("am_adam") * .40 + g("am_fenrir") * .15

# (spoken text, caption chunks, pause after)
S = [("Your winter coat doesn't actually make any heat.", ["Your winter coat", "doesn't actually", "make any heat"], 0.12),
     ("It only traps the heat you make, so you're fine walking, but freezing at a bus stop.",
      ["It only traps", "the heat you make", "so you're fine walking", "but freezing", "at a bus stop"], 0.12),
     ("So people pile on layers, or use hand warmers that heat one spot.",
      ["So people", "pile on layers", "or use hand warmers", "that heat one spot"], 0.12),
     ("Heated jackets work differently: thin pads warm your back and core, no extra layers.",
      ["Heated jackets", "work differently", "thin pads warm", "your back and core", "no extra layers"], 0.12),
     ("Are they worth it?", ["Are they worth it?"], 0.30),
     ("If you're always moving, a good coat is enough.", ["If you're always moving", "a good coat", "is enough"], 0.12),
     ("But if you stand still in the cold, at games, commutes or outdoor work, they make a real difference.",
      ["But if you stand still", "in the cold", "at games", "commutes", "or outdoor work", "they make", "a real difference"], 0.12),
     ("There's one linked on this video.", ["There's one linked", "on this video"], 0.6)]

vocab = k.tokenizer.vocab
full, words, sents = [], [], []
t = 0.0
for si, (text, chunks, pause) in enumerate(S):
    ph = k.tokenizer.phonemize(text, "en-us")
    chars = [c for c in ph if c in vocab]
    tok = [vocab[c] for c in chars]
    audio, dur = sess.run(None, {"tokens": [[0, *tok, 0]], "style": VOICE[len(tok)],
                                 "speed": np.array([SPEED], dtype=np.float32)})
    dur = np.maximum(dur[0], 1.0)                       # model clips to >= 1
    cum = np.concatenate([[0], np.cumsum(dur)]) * UNIT  # sample offset of token i is cum[i]
    # phoneme words = runs of non-space chars; token index = char index + 1 (leading pad)
    pw, cur = [], None
    for i, c in enumerate(chars):
        if c == " ":
            if cur: pw.append(cur); cur = None
        else:
            cur = [i + 1, i + 1] if cur is None else [cur[0], i + 1]
    if cur: pw.append(cur)
    tw = text.split()
    cw = [w for c in chunks for w in c.split()]
    assert len(cw) == len(tw), (cw, tw)
    # Kokoro sometimes merges short words ("in the" -> one phoneme word). Align text words to phoneme
    # words with a tiny DP on phoneme lengths, then split merged words by each word's own phoneme length.
    strip = lambda s: "".join(c for c in s if c in vocab and c not in " ˈˌ,.!?")
    tl = [max(1, len(strip(k.tokenizer.phonemize(w.strip(",.!?"), "en-us")))) for w in tw]
    pl = [len(strip("".join(chars[i0 - 1:i1]))) for i0, i1 in pw]
    P, T_ = len(pw), len(tw); INF = 1e9
    D = [[INF] * (T_ + 1) for _ in range(P + 1)]; B = [[0] * (T_ + 1) for _ in range(P + 1)]; D[0][0] = 0
    for i in range(1, P + 1):
        for j in range(1, T_ + 1):
            for n in range(1, 4):
                if j - n >= 0 and D[i - 1][j - n] < INF:
                    c = D[i - 1][j - n] + abs(pl[i - 1] - sum(tl[j - n:j])) + (n - 1) * 0.5
                    if c < D[i][j]: D[i][j] = c; B[i][j] = n
    spans, j = [], T_
    for i in range(P, 0, -1):
        n = B[i][j]; spans.append((i - 1, j - n, j)); j -= n
    spans.reverse()
    split = []
    for pi, j0, j1 in spans:
        i0, i1 = pw[pi]
        if j1 - j0 == 1: split.append((i0, i1)); continue
        tot = sum(tl[j0:j1]); cpos = i0
        for jj in range(j0, j1):
            n = max(1, round((i1 - i0 + 1) * tl[jj] / tot)) if jj < j1 - 1 else i1 - cpos + 1
            split.append((cpos, cpos + n - 1)); cpos += n
    if len(split) != len(tw):
        raise SystemExit(f"word mismatch in sentence {si}: {ph}")
    pw = split
    # trim leading / trailing silence
    env = np.abs(audio) > 0.01; idx = np.where(env)[0]
    a0 = max(0, idx[0] - 120); a1 = min(len(audio), idx[-1] + 600)
    a = audio[a0:a1]
    for w, (i0, i1) in zip(cw, pw):
        s0 = cum[i0] - a0; s1 = cum[i1 + 1] - a0
        # punctuation tokens (,.) belong to the word but are silent: end the word at its last letter
        if chars[i1 - 1] in ",.!?;:—" : s1 = cum[i1] - a0
        s0 = max(0, s0); s1 = min(len(a), s1)
        words.append({"w": w, "t0": round(t + s0 / SR, 3), "t1": round(t + s1 / SR, 3), "s": si})
    sents.append({"i": si, "t0": round(t, 3), "t1": round(t + len(a) / SR, 3), "text": text})
    full.append(a); full.append(np.zeros(int(pause * SR), np.float32))
    t += len(a) / SR + pause

audio = np.concatenate(full)
os.makedirs(OUT, exist_ok=True)
sf.write(f"{OUT}/narration_raw.wav", audio, SR)
caps, wi = [], 0
for text, chunks, _ in S:
    for c in chunks:
        n = len(c.split()); ww = words[wi:wi + n]; wi += n
        caps.append({"text": c, "words": ww, "t0": ww[0]["t0"], "t1": ww[-1]["t1"]})
json.dump({"duration": round(len(audio) / SR, 3), "speed": SPEED, "sentences": sents, "captions": caps},
          open(f"{OUT}/timing.json", "w"), indent=1)
print("duration", round(len(audio) / SR, 2), "s,", len(caps), "chunks, speed", SPEED)
for s in sents: print(f"  S{s['i']+1} {s['t0']:6.2f}-{s['t1']:6.2f}  {s['text']}")
