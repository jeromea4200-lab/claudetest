# Soft "scraping SNOW off the windshield" candidates for the opening clip.
# Each file is 4.6 s and already timed to the three strokes in the video (drop it at 0:00).
# All gentle: nothing above ~3.5 kHz, soft-limited, peaks around -8 dB.
import numpy as np, soundfile as sf, os
from scipy.signal import butter, sosfilt
SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STROKES = [(0.00, 1.00), (1.27, 2.47), (2.73, 4.53)]          # seconds, from build_scene.STROKES
def lp(x, fc, o=4): return sosfilt(butter(o, fc, 'low', fs=SR, output='sos'), x)
def hp(x, fc, o=2): return sosfilt(butter(o, fc, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)
def env(n, a=0.18, r=0.35):
    k = np.linspace(0, 1, n); return np.clip(k / a, 0, 1) ** 1.6 * np.clip((1 - k) / r, 0, 1) ** 1.4
def grains(rng, m, size, power):                              # irregular crunch amplitude
    return np.repeat(rng.random(m // size + 1) ** power, size)[:m]
def make(kind, seed=3):
    rng = np.random.default_rng(seed); n = int(4.6 * SR); out = np.zeros(n)
    for a, b in STROKES:
        i = int(a * SR); m = int((b - a) * SR); t = np.arange(m) / SR; x = rng.standard_normal(m)
        if kind == "soft_powder_swish":   y = bp(x, 300, 1800) * env(m)
        elif kind == "wet_slush_push":    y = bp(x, 150, 1100) * env(m, 0.25, 0.3) * (0.75 + 0.25 * np.sin(2 * np.pi * 5 * t))
        elif kind == "packed_snow_crunch":y = bp(x, 400, 2500) * env(m) * (0.35 + 1.5 * lp(grains(rng, m, 420, 3), 60, 1))
        elif kind == "brush_sweep":       y = bp(x, 800, 3200) * env(m, 0.12, 0.4) * (0.7 + 0.3 * np.sin(2 * np.pi * 32 * t)) * 0.8
        elif kind == "rubber_squeegee":   y = (bp(x, 250, 1400) * 0.7 + 0.25 * np.sin(2 * np.pi * (190 + 25 * t / t[-1]) * t)) * env(m, 0.2, 0.3)
        elif kind == "fwump_and_slide":
            y = bp(x, 250, 1500) * env(m) * 0.55
            k = int(0.16 * SR); tt = np.arange(k) / SR
            y[:k] += lp(rng.standard_normal(k), 260) * np.exp(-tt * 22) * 3.0       # soft low push at the start of each stroke
        elif kind == "airy_whisper":      y = bp(x, 1000, 3000) * env(m, 0.3, 0.5) * 0.6
        elif kind == "snow_falling_off":
            y = bp(x, 300, 1600) * env(m) * 0.5
            for _ in range(int((b - a) * 7)):                                        # little clumps sliding off and landing
                j = int(rng.uniform(0.3, 1.0) * (m - 3000)); k = 2600; tt = np.arange(k) / SR
                y[j:j + k] += lp(rng.standard_normal(k), 500) * np.exp(-tt * 70) * rng.uniform(0.6, 1.6)
        out[i:i + m] += y * rng.uniform(0.85, 1.0)
    out = lp(hp(out, 110), 3500)
    out = out / (np.abs(out).max() + 1e-9)
    return np.tanh(out * 1.2) * 0.42
KINDS = ["soft_powder_swish", "wet_slush_push", "packed_snow_crunch", "brush_sweep", "rubber_squeegee", "fwump_and_slide", "airy_whisper", "snow_falling_off"]
if __name__ == "__main__":
    d = f"{ROOT}/audio/snow_scrape_options"; os.makedirs(d, exist_ok=True)
    for i, k in enumerate(KINDS, 1): sf.write(f"{d}/snow_{i}_{k}.wav", make(k), SR)
    print("ok")
