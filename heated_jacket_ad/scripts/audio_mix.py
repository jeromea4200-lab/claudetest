# Calm warm lo-fi bed + minimal SFX (3 fabric puffs in shot 3) + voice 29E -> audio/final_mix.wav (48 kHz stereo).
# Also writes audio/voice_music_only.wav (no SFX) and audio/sfx_only.wav.
import os, sys, json, math
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shots

ROOT = shots.ROOT; SR = 48000; FPS = 30
DUR = shots.NFR / FPS; N = int(round(DUR * SR))
rng = np.random.default_rng(7)
T = shots.T

def lp(x, fc, o=2): return sosfilt(butter(o, fc, "low", fs=SR, output="sos"), x)
def hp(x, fc, o=2): return sosfilt(butter(o, fc, "high", fs=SR, output="sos"), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], "band", fs=SR, output="sos"), x)
def add(buf, x, at, g=1.0):
    i = int(round(at * SR))
    if i >= len(buf) or i + len(x) <= 0: return
    if i < 0: x = x[-i:]; i = 0
    x = x[:len(buf) - i]; buf[i:i + len(x)] += x * g
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
def adsr(n, a, r):
    e = np.ones(n); A = max(1, int(a * SR)); e[:A] = np.linspace(0, 1, A)
    e *= np.exp(-np.arange(n) / SR / r); return e

# ------------------------------------------------------------------ music: 76 bpm, Fmaj7 Em7 Dm7 Cmaj7
BPM = 76; beat = 60 / BPM
mus = np.zeros(N)
CH = [(53, 57, 60, 64), (52, 55, 59, 62), (50, 53, 57, 60), (48, 52, 55, 59)]
def epiano(m, sec):
    t = np.arange(int(sec * SR)) / SR; f = mtof(m)
    x = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 3) + 0.08 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 6)
    x *= 1 + 0.12 * np.sin(2 * np.pi * 4.5 * t)
    return x * adsr(len(t), 0.012, 1.4)
nb = int(DUR / beat) + 2
for b in range(nb):
    at = b * beat; ch = CH[(b // 4) % 4]
    if b % 4 == 0:
        for k, m in enumerate(ch): add(mus, epiano(m + 12, beat * 4), at + k * 0.018, 0.11)
    if b % 4 == 2:
        add(mus, epiano(ch[(b // 4) % 4] + 24, beat * 2), at + beat * 0.5, 0.05)
    # soft bass
    if b % 2 == 0:
        t = np.arange(int(beat * 1.9 * SR)) / SR
        add(mus, lp(np.sin(2 * np.pi * mtof(ch[0] - 12) * t) * adsr(len(t), 0.02, 0.9), 250), at, 0.22)
    # soft kick on 1 and 3, brushed snare on 2 and 4, quiet shaker 8ths
    if b % 2 == 0:
        t = np.arange(int(0.3 * SR)) / SR
        add(mus, np.sin(2 * np.pi * (48 + 50 * np.exp(-t * 28)) * t) * np.exp(-t * 11), at, 0.32)
    else:
        n_ = rng.standard_normal(int(0.22 * SR)); add(mus, lp(bp(n_, 400, 2600), 2600) * np.exp(-np.linspace(0, 7, len(n_))), at, 0.06)
    for h in (0, 0.5):
        n_ = rng.standard_normal(int(0.05 * SR)); add(mus, bp(n_, 2500, 4800) * np.exp(-np.linspace(0, 9, len(n_))), at + h * beat, 0.018)
mus = lp(mus, 4500, 4)
mus /= np.abs(mus).max() + 1e-9

# ------------------------------------------------------------------ SFX: 3 soft fabric puffs as layers land (shot 3)
sfx = np.zeros(N)
def puff(at, g):
    n = int(0.28 * SR); t = np.arange(n) / SR
    x = bp(rng.standard_normal(n), 180, 1800) * (1 - np.exp(-t * 120)) * np.exp(-t * 16)
    x += np.sin(2 * np.pi * (95 + 40 * np.exp(-t * 30)) * t) * np.exp(-t * 22) * 0.5
    add(sfx, lp(x, 2500), at, g)
for k, ev in enumerate(shots.LAYER_EVENTS): puff(ev / FPS, 0.5 + 0.08 * k)
sfx = lp(sfx, 4000, 4)

# ------------------------------------------------------------------ voice
nar, nsr = sf.read(f"{ROOT}/audio/narration_raw.wav")
nar = resample_poly(nar, SR, nsr)
nar = hp(nar, 80); nar = nar + 0.2 * bp(nar, 2500, 4800)
nar = nar / np.abs(nar).max(); nar = np.tanh(nar * 1.6) / np.tanh(1.6)
voice = np.zeros(N); voice[:min(N, len(nar))] = nar[:N]

# sidechain duck (about -6 dB under the voice), gentle dip under "Are they worth it?", fade out at the end
env = lp(np.abs(voice), 6); env = np.clip(env / (np.percentile(env[env > 1e-4], 60) + 1e-9), 0, 1)
duck = 1 - 0.5 * env
s5 = T["sentences"][4]
dip = np.ones(N); tt = np.arange(N) / SR
dip -= 0.45 * np.clip(np.minimum((tt - (s5["t0"] - 0.35)) / 0.3, ((s5["t1"] + 0.35) - tt) / 0.4), 0, 1)
fade = np.ones(N); fl = int(0.9 * SR); fade[-fl:] = np.linspace(1, 0, fl) ** 1.5
music = mus * 0.30 * duck * dip * fade

mix = voice * 0.9 + music + sfx * 0.45
peak = np.abs(mix).max(); mix = mix / peak * 0.89
vm = voice * 0.9 + music; vm = vm / np.abs(vm).max() * 0.89
os.makedirs(f"{ROOT}/audio", exist_ok=True)
st = lambda x, w=0.0: np.stack([x + w, x - w], 1)
sf.write(f"{ROOT}/audio/final_mix.wav", st(mix, music / peak * 0.89 * 0.05), SR)
sf.write(f"{ROOT}/audio/voice_music_only.wav", st(vm), SR)
sf.write(f"{ROOT}/audio/sfx_only.wav", st(sfx / (np.abs(sfx).max() + 1e-9) * 0.7), SR)
print("mixed", round(DUR, 3), "s; puffs at frames", shots.LAYER_EVENTS)
