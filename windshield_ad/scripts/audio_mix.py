# Synthesizes music bed + SFX and mixes with the narration -> audio/final_mix.wav (48k stereo)
import numpy as np, soundfile as sf, json, os
from scipy.signal import butter, sosfilt, resample_poly

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000; FPS = 30
DUR = 793 / FPS
N = int(DUR * SR)
rng = np.random.default_rng(5)

def t_(sec): return int(sec * SR)
def fr(f): return f / FPS
def lp(x, fc, o=2): return sosfilt(butter(o, fc, 'low', fs=SR, output='sos'), x)
def hp(x, fc, o=2): return sosfilt(butter(o, fc, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)
def env(n, a, r, curve=3):
    e = np.ones(n); A = max(1, int(a * SR)); R = max(1, int(r * SR))
    e[:A] = np.linspace(0, 1, A); e[-R:] *= np.linspace(1, 0, R) ** curve
    return e
def add(buf, x, at, gain=1.0):
    i = t_(at)
    if i >= len(buf): return
    x = x[:len(buf) - i]; buf[i:i + len(x)] += x * gain
def noise(sec): return rng.standard_normal(int(sec * SR))
def tone(freq, sec, kind='sine'):
    t = np.arange(int(sec * SR)) / SR
    if kind == 'sine': return np.sin(2 * np.pi * freq * t)
    if kind == 'tri': return 2 / np.pi * np.arcsin(np.sin(2 * np.pi * freq * t))
    if kind == 'saw': return 2 * (t * freq % 1) - 1
def sweep(f0, f1, sec):
    t = np.arange(int(sec * SR)) / SR
    f = np.geomspace(f0, f1, len(t)); return np.sin(2 * np.pi * np.cumsum(f) / SR)

SHOT_START = [0, 51, 104, 137, 191, 234, 296, 359, 423, 468, 515, 570, 633, 688, 734]

# ------------------------------------------------------------------ SFX
sfx = np.zeros(N)
def whoosh(at, sec=0.32, g=0.35, up=True):
    x = noise(sec); n = len(x); k = np.linspace(0, 1, n)
    lo = bp(x, 300, 1500, 2); hi = bp(x, 2000, 9000, 2)
    w = k if up else 1 - k
    out = lo * (1 - w) + hi * w
    e = np.sin(np.pi * k) ** 2
    add(sfx, out * e, at - sec * 0.6, g)
def scrape(at, sec, g=0.5):
    x = noise(sec)
    x = bp(x, 1800, 7000, 2) + 0.5 * bp(noise(sec), 400, 1200, 2)
    t = np.arange(len(x)) / SR
    am = 0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 13 * t)) * (0.6 + 0.4 * rng.random(len(x)) ** 4)
    add(sfx, x * am * env(len(x), 0.03, 0.08), at, g)
def tick(at, g=0.25):
    x = tone(3200, 0.03) * np.exp(-np.linspace(0, 8, int(0.03 * SR))) + hp(noise(0.03), 3000)[:int(0.03 * SR)] * 0.3
    add(sfx, x, at, g)
def idle(at, sec, g=0.35):
    t = np.arange(int(sec * SR)) / SR
    x = np.sin(2 * np.pi * 38 * t + 0.6 * np.sin(2 * np.pi * 19 * t)) * (0.7 + 0.3 * np.sin(2 * np.pi * 9.5 * t))
    x += 0.3 * lp(noise(sec), 300)
    add(sfx, lp(x, 400) * env(len(x), 0.15, 0.25), at, g)
def clack(at, g=0.5, pitch=1.0):
    n = int(0.09 * SR); t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * 1700 * pitch * t) * 0.6 + np.sin(2 * np.pi * 3100 * pitch * t) * 0.4) * np.exp(-t * 70)
    x += bp(noise(0.09), 2000, 9000) * np.exp(-t * 90) * 0.8
    x += np.sin(2 * np.pi * 180 * t) * np.exp(-t * 40) * 0.6
    add(sfx, x, at, g)
def thunk(at, g=0.7):
    n = int(0.35 * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * (70 + 60 * np.exp(-t * 20)) * t) * np.exp(-t * 14)
    x += lp(noise(0.35), 900) * np.exp(-t * 30) * 0.7
    add(sfx, x, at, g)
def pop(at, g=0.35, f0=500, f1=1400):
    x = sweep(f0, f1, 0.09) * np.exp(-np.linspace(0, 6, int(0.09 * SR)))
    add(sfx, x, at, g)
def shimmer(at, sec, g=0.18):
    out = np.zeros(int(sec * SR))
    for k in range(int(sec * 22)):
        f = rng.uniform(2500, 7000); s = int(rng.uniform(0, sec - 0.15) * SR)
        n = int(0.15 * SR); tt = np.arange(n) / SR
        out[s:s + n] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 30) * rng.uniform(0.3, 1)
    add(sfx, out * env(len(out), 0.2, 0.3, 1), at, g)
def crackle(at, sec, g=0.25):
    x = np.zeros(int(sec * SR))
    for k in range(int(sec * 60)):
        s = int(rng.uniform(0, sec - 0.01) * SR); n = int(0.004 * SR)
        x[s:s + n] += rng.standard_normal(n) * rng.uniform(0.2, 1)
    add(sfx, hp(x, 2500) * env(len(x), 0.3, 0.3, 1), at, g)
def ding(at, g=0.35):
    n = int(1.2 * SR); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((1318.5, 1), (1975.5, 0.5), (2637, 0.25))) * np.exp(-t * 4)
    add(sfx, x, at, g)
def chirp(at, g=0.3):
    for k in range(2):
        n = int(0.09 * SR); t = np.arange(n) / SR
        x = np.sign(np.sin(2 * np.pi * 2400 * t)) * 0.3 * np.exp(-t * 10)
        add(sfx, lp(x, 5000), at + k * 0.14, g)
def drive(at, sec, g=0.4):
    t = np.arange(int(sec * SR)) / SR
    f = 45 + 50 * (t / sec)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * lp(noise(sec), 500)
    e = env(len(x), 0.1, 0.5, 1) * np.linspace(1, 0.4, len(x))
    add(sfx, lp(x, 600) * e, at, g)

# MINIMAL SFX (v2): only sounds tied to an action you can see. No per-cut whooshes, clock ticks, shimmer,
# crackle, chirp, engine idle or drive-off: they were distracting. Everything is low-passed and kept quiet.
import importlib.util
_sp = importlib.util.spec_from_file_location("snow_opts", f"{ROOT}/scripts/snow_scrape_options.py"); _so = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_so)
add(sfx, _so.make("fwump_and_slide"), 0.0, 0.9)                      # user's pick: snow option 6, timed to the 3 strokes
for k in range(4): clack(fr(423 + 14 + k * 2), 0.30, 1.0 + 0.08 * k)   # magnets snapping on
thunk(fr(468 + 22), 0.6)                                               # door closing on the flap
whoosh(fr(633 + 8), 0.55, 0.28)                                        # cover pulled off
pop(fr(734), 0.25)                                                     # product card
sfx = lp(sfx, 5000, 4)
# caption pops (very soft)
T = json.load(open(f"{ROOT}/audio/timing.json"))

# ------------------------------------------------------------------ MUSIC (105 bpm upbeat lo-fi/pop bed)
BPM = 104; beat = 60 / BPM
mus = np.zeros(N)
chords = [(57, 60, 64, 69), (53, 57, 60, 65), (48, 52, 55, 60), (55, 59, 62, 67)]  # Am F C G
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
nb = int(DUR / beat) + 2
for b in range(nb):
    at = b * beat
    ch = chords[(b // 4) % 4]
    # kick on 1 & 3, snare-ish clap on 2 & 4, hats on 8ths
    if b % 2 == 0:
        n = int(0.25 * SR); t = np.arange(n) / SR
        add(mus, np.sin(2 * np.pi * (50 + 90 * np.exp(-t * 30)) * t) * np.exp(-t * 9), at, 0.55)
    else:
        add(mus, bp(noise(0.15), 900, 5000) * np.exp(-np.linspace(0, 9, int(0.15 * SR))), at, 0.22)
    for h in (0, 0.5):
        add(mus, hp(noise(0.04), 7000) * np.exp(-np.linspace(0, 10, int(0.04 * SR))), at + h * beat, 0.12)
    # bass
    if b % 2 == 0:
        x = tone(mtof(ch[0] - 24), beat * 1.8, 'tri') * env(int(beat * 1.8 * SR), 0.01, 0.3, 1)
        add(mus, lp(x, 300), at, 0.35)
    # pluck arp 8ths
    for k, h in enumerate((0, 0.5)):
        nt = ch[(b * 2 + k) % 4] + 12
        x = tone(mtof(nt), 0.3, 'saw') * np.exp(-np.linspace(0, 12, int(0.3 * SR)))
        add(mus, lp(x, 2600), at + h * beat, 0.08)
    # pad every bar
    if b % 4 == 0:
        sec = beat * 4
        x = sum(tone(mtof(m), sec, 'saw') for m in ch)
        add(mus, lp(x, 900) * env(int(sec * SR), 0.3, 0.6, 1), at, 0.05)
# music duck during night section a bit, and fade out end
mus = mus / (np.abs(mus).max() + 1e-9)

# ------------------------------------------------------------------ NARRATION
nar, nsr = sf.read(f"{ROOT}/audio/narration_raw.wav")
nar = resample_poly(nar, SR, nsr)
# voice mastering: HP, presence lift, compression-ish soft clip
nar = hp(nar, 80)
nar = nar + 0.25 * bp(nar, 2500, 5000)
nar = nar / np.abs(nar).max()
nar = np.tanh(nar * 1.8) / np.tanh(1.8)
voice = np.zeros(N); voice[:min(N, len(nar))] = nar[:N]

# sidechain duck music under voice
venv = np.abs(voice); venv = lp(venv, 8)
duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.25), 0, 1)
mix_m = mus * 0.2 * duck
fade = np.ones(N); fade[-t_(0.8):] = np.linspace(1, 0, t_(0.8))
mix = voice * 0.95 + mix_m * fade + sfx * 0.55
mix = mix / np.abs(mix).max() * 0.89
st = np.stack([mix, mix], 1)
# slight stereo width on music/sfx
st[:, 0] += (mix_m * 0.04 * fade); st[:, 1] -= (mix_m * 0.04 * fade)
sf.write(f"{ROOT}/audio/final_mix.wav", st, SR)
vm = voice * 0.95 + mix_m * fade; vm = vm / np.abs(vm).max() * 0.89
sf.write(f"{ROOT}/audio/voice_music_only.wav", np.stack([vm, vm], 1), SR)   # for adding your own SFX in an editor
sf.write(f"{ROOT}/audio/sfx_only.wav", sfx / (np.abs(sfx).max() + 1e-9) * 0.8, SR)
print("mixed", DUR)
