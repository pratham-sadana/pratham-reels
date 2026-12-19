#!/usr/bin/env python3
"""Synthesize the Reel's own background beat and sound effects (no samples, no licence needed).

    python3 pipeline/make_sounds.py

Writes engine/music/lofi-default.wav (a seamless lo-fi loop) and engine/sfx/pop.wav, tick.wav, ding.wav.
Everything is generated from sine waves and noise, so there is nothing to credit and nothing for
Instagram's audio matching to claim. Drop real tracks (mp3/wav) into engine/music/ to use those instead.
"""
import os, wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
rng = np.random.default_rng(42)

def write(path, x, stereo=True):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1 and stereo: x = np.stack([x, x], axis=1)
    peak = np.max(np.abs(x)) or 1.0
    x = np.clip(x / peak * 0.89, -1, 1)
    data = (x * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2 if x.ndim == 2 else 1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())

def t_(sec): return np.arange(int(sec * SR)) / SR
def onepole_lp(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x): s = (1 - a) * v + a * s; y[i] = s
    return y
def hp(x, fc): return x - onepole_lp(x, fc)
def midi(n): return 440.0 * 2 ** ((n - 69) / 12)

# ---------- sound effects ----------
def pop():
    t = t_(0.09); f = 1100 * np.exp(-t * 28) + 380
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 45)
def tick():
    t = t_(0.04); n = rng.standard_normal(len(t))
    return (hp(n, 3000) * 0.6 + np.sin(2 * np.pi * 2400 * t) * 0.5) * np.exp(-t * 120)
def ding():
    t = t_(1.2); x = 0
    for k, a in [(1, 1.0), (2.76, 0.35), (5.4, 0.12)]: x = x + a * np.sin(2 * np.pi * 1320 * k * t) * np.exp(-t * (3 + k * 2))
    return x

# ---------- lo-fi loop: 84 BPM, 4 bars, Am9 - Fmaj7 - Cmaj7 - G6 ----------
BPM = 84; BEAT = 60 / BPM; BAR = 4 * BEAT; BARS = 4; L = int(BARS * BAR * SR)
CHORDS = [[57, 60, 64, 67, 71], [53, 57, 60, 64], [48, 55, 59, 64], [43, 50, 59, 64]]

def keys_note(freq, sec, vel):
    t = t_(sec)
    trem = 1 + 0.08 * np.sin(2 * np.pi * 4.5 * t)
    x = (np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 3)
         + 0.08 * np.sin(2 * np.pi * 3 * freq * t) * np.exp(-t * 6))
    env = (1 - np.exp(-t * 120)) * np.exp(-t * 0.9)
    return x * env * trem * vel

def kick():
    t = t_(0.45); f = 48 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)
def snare():
    t = t_(0.3); n = hp(onepole_lp(rng.standard_normal(len(t)), 5000), 900)
    return (n * 0.8 + np.sin(2 * np.pi * 190 * t) * 0.3) * np.exp(-t * 16)
def hat(open_=False):
    t = t_(0.18 if open_ else 0.05); n = hp(rng.standard_normal(len(t)), 7000)
    return n * np.exp(-t * (18 if open_ else 70))

def place(buf, x, at, gain):
    i = int(at * SR) % L; n = len(x)
    end = min(L, i + n); buf[i:end] += x[: end - i] * gain
    if i + n > L: buf[: i + n - L] += x[end - i:] * gain  # wrap so the loop is seamless

def beat():
    keys, drums, bass = np.zeros(L), np.zeros(L), np.zeros(L)
    for b, ch in enumerate(CHORDS):
        start = b * BAR
        for j, n in enumerate(ch):  # slightly strummed
            place(keys, keys_note(midi(n), BAR * 1.05, 0.30), start + j * 0.018 + 0.01 * rng.random(), 1)
        place(keys, keys_note(midi(ch[-1] + 2), BEAT * 1.4, 0.14), start + 2.5 * BEAT, 1)
        root = midi(ch[0] - 12 if ch[0] > 50 else ch[0])
        for at, ln in [(0, 1.6), (2.5, 0.9), (3.25, 0.6)]:
            t = t_(ln * BEAT); place(bass, np.sin(2 * np.pi * root * t) * (1 - np.exp(-t * 60)) * np.exp(-t * 2.2), start + at * BEAT, 0.26)
        for s in range(8):  # swung 8ths
            at = start + s * BEAT / 2 + (0.055 if s % 2 else 0)
            place(drums, hat(open_=(s == 7 and b % 2)), at, 0.09 if s % 2 else 0.13)
        for at in [0, 1.75, 2.5]: place(drums, kick(), start + at * BEAT, 0.42)
        for at in [1, 3]: place(drums, snare(), start + at * BEAT + 0.012, 0.26)
    keys = onepole_lp(keys, 2600)
    crackle = np.zeros(L); idx = rng.integers(0, L, 900); crackle[idx] = rng.standard_normal(900) * 0.25
    hiss = onepole_lp(rng.standard_normal(L), 6000) * 0.006
    mono = keys + bass + onepole_lp(drums, 9000) * 0.9 + onepole_lp(crackle, 4000) + hiss
    # gentle stereo: keys slightly delayed on the right
    d = int(0.012 * SR)
    left, right = mono, mono.copy(); right += np.roll(keys, d) * 0.25 - keys * 0.25
    return np.tanh(np.stack([left, right], axis=1) * 1.1)

if __name__ == "__main__":
    write(f"{ROOT}/engine/sfx/pop.wav", pop()); write(f"{ROOT}/engine/sfx/tick.wav", tick()); write(f"{ROOT}/engine/sfx/ding.wav", ding())
    write(f"{ROOT}/engine/music/lofi-default.wav", beat())
    print("sounds written to engine/music and engine/sfx")
