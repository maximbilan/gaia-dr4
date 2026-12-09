"""Original soundtrack for the map film: a slow pad, airy swells on each zoom, a soft click per card.

    uv run src/film_sound.py        # → out/film/sound.wav (48 kHz stereo)

Everything is synthesized here with numpy; no samples. Times match STOPS and HOVERS in
src/map_template.html.
"""
from pathlib import Path
import wave

import numpy as np

SR = 48000
LEN = 29.4
MOVES = [(2.6, 7.6), (13.6, 17.6), (20.4, 24.0), (25.6, 28.4)]   # camera zooms
CARDS = [9.9, 23.7]                                               # hover cards appear
OUT = Path(__file__).resolve().parent.parent / "out" / "film" / "sound.wav"
rng = np.random.default_rng(14)
t = np.arange(int(SR * LEN)) / SR


def hz(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def smooth(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def band_noise(lo: float, hi: float) -> np.ndarray:
    spec = np.fft.rfft(rng.standard_normal(t.size))
    f = np.fft.rfftfreq(t.size, 1 / SR)
    spec *= (f > lo) & (f < hi)
    x = np.fft.irfft(spec, t.size)
    return x / np.abs(x).max()


def pad() -> np.ndarray:
    # D major add9, spread wide; each note is two slightly detuned sines with a slow swell.
    out = np.zeros((t.size, 2))
    for i, m in enumerate([38, 45, 50, 54, 57, 64, 66]):
        f = hz(m)
        lfo = 0.6 + 0.4 * np.sin(2 * np.pi * (0.05 + 0.013 * i) * t + i)
        for side, det in ((0, -0.18), (1, 0.18)):
            out[:, side] += np.sin(2 * np.pi * (f + det) * t + i) * lfo / (1 + 0.35 * i)
    return out / np.abs(out).max()


def swells() -> np.ndarray:
    air = band_noise(250, 2400)
    env = np.zeros(t.size)
    for a, b in MOVES:
        mid = (a + b) / 2
        env += smooth(a, mid, t) * (1 - smooth(mid, b + 0.4, t))
    return np.stack([air * env, np.roll(air, 977) * env], axis=1)


def clicks() -> np.ndarray:
    out = np.zeros((t.size, 2))
    for c in CARDS:
        k = t >= c
        d = t[k] - c
        blip = (np.sin(2 * np.pi * 1320 * d) + 0.5 * np.sin(2 * np.pi * 1980 * d)) * np.exp(-d * 38)
        out[k, 0] += blip
        out[k, 1] += blip
    return out


def main() -> None:
    mix = 0.30 * pad() + 0.16 * swells() + 0.12 * clicks()
    mix *= smooth(0, 1.2, t)[:, None] * (1 - smooth(LEN - 1.4, LEN, t))[:, None]
    mix *= 0.7 / np.abs(mix).max()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype("<i2").tobytes())
    print("wrote", OUT)


if __name__ == "__main__":
    main()
