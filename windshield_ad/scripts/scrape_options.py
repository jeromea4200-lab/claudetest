# Gentle scraping-sound candidates (all soft: no content above ~4.5 kHz, peaks limited).
import numpy as np, soundfile as sf, os, sys
from scipy.signal import butter, sosfilt
SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def lp(x, fc, o=4): return sosfilt(butter(o, fc, 'low', fs=SR, output='sos'), x)
def hp(x, fc, o=2): return sosfilt(butter(o, fc, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)
def stroke_env(n, a=0.25, r=0.45):
    k = np.linspace(0, 1, n)
    return np.clip(k / a, 0, 1) ** 1.5 * np.clip((1 - k) / r, 0, 1) ** 1.2
def make(kind, sec=1.7, seed=1):
    rng = np.random.default_rng(seed); n = int(sec * SR); out = np.zeros(n)
    def strokes(rate, dur, band, grit=0.0, level=1.0, jitter=0.03):
        t = 0.02
        while t < sec - dur:
            m = int(dur * SR); x = rng.standard_normal(m)
            x = bp(x, *band)
            if grit:  # irregular crunch: random amplitude grains
                g = np.repeat(rng.random(m // 96 + 1) ** 3, 96)[:m]; x *= (1 - grit) + grit * 2.2 * g
            i = int(t * SR); out[i:i + m] += x * stroke_env(m) * level * rng.uniform(0.8, 1.0)
            t += 1.0 / rate + rng.uniform(-jitter, jitter)
    if kind == "soft_brush":      strokes(2.6, 0.30, (500, 2600), 0.15)
    elif kind == "crunchy_ice":   strokes(2.4, 0.32, (700, 3800), 0.75)
    elif kind == "deep_rasp":     strokes(2.0, 0.40, (250, 1500), 0.35)
    elif kind == "light_scratch": strokes(3.2, 0.20, (1200, 3600), 0.3, 0.7)
    elif kind == "slow_push":     strokes(1.3, 0.62, (400, 2400), 0.45)
    elif kind == "ice_chips_only":
        for k in range(int(sec * 9)):   # tiny soft ticks, like chips falling
            i = int(rng.uniform(0.02, sec - 0.05) * SR); m = int(0.02 * SR)
            f = rng.uniform(1500, 3200); tt = np.arange(m) / SR
            out[i:i + m] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 260) * rng.uniform(0.3, 1)
    out = lp(hp(out, 180), 4500)
    out = out / (np.abs(out).max() + 1e-9)
    return np.tanh(out * 1.3) * 0.5        # soft-limited, well below full scale
KINDS = ["soft_brush", "crunchy_ice", "deep_rasp", "light_scratch", "slow_push", "ice_chips_only"]
if __name__ == "__main__":
    for i, k in enumerate(KINDS, 1):
        sf.write(f"{ROOT}/audio/scrape_options/scrape_{i}_{k}.wav", make(k), SR)
    print("ok")
