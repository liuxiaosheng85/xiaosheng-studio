# -*- coding: utf-8 -*-
"""Compose a launch-keynote style underscore for the FreeMind 1.07 film.

Deliberately restrained: warm pad, felt-piano motif, sub pulse, soft kick,
string swell and one resolving impact. No cheesy EDM arpeggio.

Usage:
    python scripts/make_keynote_bgm.py [--total 42.4] [--hit 37.4] [--out path.wav]
"""
import argparse
import os

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, lfilter

SR = 48000
BPM = 96.0
BEAT = 60.0 / BPM
BAR = BEAT * 4


def f(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def lowpass(x, hz, order=2):
    b, a = butter(order, hz / (SR / 2.0), btype="low")
    return lfilter(b, a, x)


def highpass(x, hz, order=2):
    b, a = butter(order, hz / (SR / 2.0), btype="high")
    return lfilter(b, a, x)


def env(n, attack, decay, sustain, release, curve=2.0):
    """ADSR over n samples (times in seconds)."""
    a = max(1, int(attack * SR))
    d = max(1, int(decay * SR))
    r = max(1, int(release * SR))
    out = np.zeros(n, dtype=np.float64)
    a = min(a, n)
    out[:a] = np.linspace(0, 1, a) ** (1.0 / curve)
    ds = min(d, n - a)
    if ds > 0:
        out[a:a + ds] = np.linspace(1, sustain, ds)
    ss = n - a - ds - r
    if ss > 0:
        out[a + ds:a + ds + ss] = sustain
    rs = min(r, n - a - ds)
    if rs > 0:
        start = 1.0 if ss <= 0 else sustain
        out[n - rs:] = np.linspace(start, 0, rs) ** curve
    return out


def piano(freq, dur, amp=0.3, detune=0.0, bright=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    e = np.exp(-t * 3.1) * (1 - np.exp(-t * 320))
    s = np.zeros(n)
    for k, w in ((1, 1.0), (2, 0.34 * bright), (3, 0.16 * bright), (4, 0.07 * bright), (6, 0.03 * bright)):
        s += w * np.sin(2 * np.pi * freq * k * (1 + detune) * t)
    # gentle hammer noise
    noise = np.random.RandomState(int(freq) % 9973).normal(0, 1, n) * np.exp(-t * 90) * 0.05 * bright
    return (s * e + noise) * amp


def pad_layer(freqs, dur, amp=0.12, cutoff=1500, attack=0.9, release=1.4, detune=0.004):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for fr in freqs:
        for d in (-detune, 0.0, detune):
            ph = np.random.RandomState(int(fr * 7 + d * 10000) % 2 ** 31).rand() * 2 * np.pi
            s += np.sin(2 * np.pi * fr * (1 + d) * t + ph)
            s += 0.35 * np.sin(2 * np.pi * fr * 2 * (1 + d) * t + ph)
    s /= (len(freqs) * 3)
    s = lowpass(s, cutoff, 2)
    e = env(n, attack, 0.1, 1.0, release, curve=1.6)
    return s * e * amp


def string_swell(freqs, dur, amp=0.1, attack=1.8, release=1.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for i, fr in enumerate(freqs):
        vib = 1 + 0.0032 * np.sin(2 * np.pi * (4.6 + 0.3 * i) * t)
        s += np.sin(2 * np.pi * fr * t * vib)
        s += 0.3 * np.sin(2 * np.pi * fr * 2 * t * vib)
        s += 0.12 * np.sin(2 * np.pi * fr * 3 * t * vib)
    s /= len(freqs)
    s = lowpass(s, 2600, 2)
    e = env(n, attack, 0.2, 1.0, release, curve=1.8)
    return s * e * amp


def sub_pulse(freq, dur, amp=0.3, decay=0.45):
    n = int(dur * SR)
    t = np.arange(n) / SR
    e = np.exp(-t / decay) * (1 - np.exp(-t * 180))
    return np.sin(2 * np.pi * freq * t) * e * amp


def kick(dur=0.5, amp=0.55):
    n = int(dur * SR)
    t = np.arange(n) / SR
    fr = 52 + 62 * np.exp(-t * 22)
    ph = 2 * np.pi * np.cumsum(fr) / SR
    e = np.exp(-t * 7.5) * (1 - np.exp(-t * 900))
    return np.sin(ph) * e * amp


def tick(dur=0.09, amp=0.05, seed=1):
    n = int(dur * SR)
    t = np.arange(n) / SR
    nz = np.random.RandomState(seed).normal(0, 1, n)
    nz = highpass(nz, 7200, 2)
    e = np.exp(-t * 95)
    return nz * e * amp


def riser(dur, amp=0.16):
    n = int(dur * SR)
    t = np.arange(n) / SR
    nz = np.random.RandomState(7).normal(0, 1, n)
    # sweeping band: mix of lowpass with rising cutoff approximated by two layers
    lo = lowpass(nz, 900, 2)
    hi = highpass(nz, 2200, 2)
    w = np.linspace(0, 1, n) ** 2
    tone = np.sin(2 * np.pi * (180 + 520 * w) * t) * 0.25
    e = np.linspace(0, 1, n) ** 2.4
    return ((lo * (1 - w) + hi * w) + tone) * e * amp


def impact(dur=3.2, amp=0.85):
    n = int(dur * SR)
    t = np.arange(n) / SR
    fr = 34 + 46 * np.exp(-t * 6)
    ph = 2 * np.pi * np.cumsum(fr) / SR
    boom = np.sin(ph) * np.exp(-t * 1.5)
    nz = lowpass(np.random.RandomState(11).normal(0, 1, n), 1800, 2) * np.exp(-t * 5)
    return (boom + 0.35 * nz) * amp


def reverb(x, seconds=2.4, mix=0.34, seed=3):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = np.random.RandomState(seed).normal(0, 1, n) * np.exp(-t * 2.6)
    ir = lowpass(ir, 5200, 2)
    ir[: int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))
    ir /= np.abs(ir).sum() ** 0.5
    wet = fftconvolve(x, ir, mode="full")[: len(x)]
    wet /= max(1e-9, np.abs(wet).max())
    wet *= np.abs(x).max() if np.abs(x).max() > 0 else 1.0
    return x * (1 - mix) + wet * mix


# --------------------------------------------------------------- composition
# chord voicings (MIDI): bass, then upper tones
CH = {
    "C":  (36, [60, 64, 67, 72]),
    "G":  (31, [59, 62, 67, 71]),
    "Am": (33, [57, 60, 64, 69]),
    "F":  (29, [57, 60, 65, 69]),
}
PROG = ["C", "G", "Am", "F", "C", "G", "F", "C", "Am", "F", "G", "C"]


def build(total, hit):
    n = int(total * SR)
    music = np.zeros(n)
    piano_bus = np.zeros(n)
    pad_bus = np.zeros(n)
    str_bus = np.zeros(n)
    drum_bus = np.zeros(n)
    bass_bus = np.zeros(n)
    fx_bus = np.zeros(n)

    def add(bus, sig, at):
        i = int(at * SR)
        if i >= n:
            return
        seg = sig[: n - i]
        bus[i:i + len(seg)] += seg

    groove_start = hit - 12 * BAR          # 12 bars of groove before the resolve
    groove_start = max(groove_start, 0.0)

    # ---- intro: sparse, expectant
    add(pad_bus, pad_layer([f(m) for m in [48, 60, 64, 67]], groove_start + 1.6, amp=0.16, cutoff=1200), 0.0)
    for k, m in enumerate([72, 76, 79]):
        add(piano_bus, piano(f(m), 2.6, amp=0.16), 0.35 + k * 0.85)
    add(bass_bus, sub_pulse(f(36), 3.0, amp=0.22, decay=1.4), 0.2)

    # ---- groove: 12 bars, building
    for bar in range(12):
        t0 = groove_start + bar * BAR
        name = PROG[bar % len(PROG)]
        bass, tones = CH[name]
        build_p = bar / 11.0

        # pad chord for the bar
        add(pad_bus, pad_layer([f(m) for m in tones], BAR + 0.9, amp=0.10 + 0.03 * build_p,
                              cutoff=1300 + 500 * build_p), t0)

        # sub pulse on every beat, accents on 1 and 3
        for b in range(4):
            amp = 0.30 if b in (0, 2) else 0.19
            add(bass_bus, sub_pulse(f(bass), BEAT * 0.95, amp=amp + 0.05 * build_p, decay=0.30), t0 + b * BEAT)

        # felt-piano motif: rising arpeggio then settle
        pattern = [0, 2, 1, 3, 2, 1, 3, 2]
        for s in range(8):
            if bar < 2 and s > 5:
                continue
            m = tones[pattern[s] % len(tones)]
            vel = (0.17 if s % 4 == 0 else 0.11) * (0.85 + 0.5 * build_p)
            add(piano_bus, piano(f(m + 12), 1.5, amp=vel, bright=1.0 + 0.3 * build_p), t0 + s * BEAT * 0.5)

        # drums: kick on 1 & 3, light tick on offbeats
        if bar >= 1:
            add(drum_bus, kick(), t0)
            add(drum_bus, kick(amp=0.42), t0 + 2 * BEAT)
        if bar >= 3:
            for s in range(8):
                if s % 2 == 1:
                    add(drum_bus, tick(amp=0.035 + 0.02 * build_p, seed=bar * 17 + s), t0 + s * BEAT * 0.5)

        # strings enter late and swell
        if bar >= 5:
            add(str_bus, string_swell([f(m) for m in tones[:3]], BAR + 0.5,
                                      amp=0.05 + 0.09 * build_p, attack=1.1, release=0.9), t0)

    # ---- riser into the resolve
    add(fx_bus, riser(1.9, amp=0.18), hit - 1.9)

    # ---- resolve + outro
    full = CH["F"]
    add(fx_bus, impact(), hit)
    add(pad_bus, pad_layer([f(m) for m in [41, 60, 65, 69, 72, 77]], total - hit, amp=0.20,
                           cutoff=2000, attack=0.15, release=2.2), hit)
    add(str_bus, string_swell([f(m) for m in [65, 69, 72, 77]], total - hit, amp=0.16,
                              attack=0.5, release=2.4), hit)
    add(bass_bus, sub_pulse(f(29), 3.4, amp=0.34, decay=1.8), hit)
    for k, m in enumerate([84, 88, 91, 96]):
        add(piano_bus, piano(f(m), 2.4, amp=0.10 - 0.015 * k), hit + 0.28 + k * 0.30)

    # ---- mix
    piano_bus = reverb(piano_bus, 2.6, mix=0.38)
    pad_bus = reverb(pad_bus, 3.0, mix=0.42)
    str_bus = reverb(str_bus, 2.8, mix=0.36)
    fx_bus = reverb(fx_bus, 3.2, mix=0.30)

    mixd = pad_bus * 0.95 + piano_bus * 1.0 + str_bus * 0.9 + bass_bus * 1.05 + drum_bus * 1.0 + fx_bus * 0.95

    # gentle glue + tails
    mixd = np.tanh(mixd * 1.05) * 0.94
    fade = int(0.25 * SR)
    mixd[:fade] *= np.linspace(0, 1, fade)
    tail = int(1.6 * SR)
    if tail < len(mixd):
        mixd[-tail:] *= np.linspace(1, 0, tail) ** 1.5
    return mixd


def stereo(x):
    n = len(x)
    d = int(0.011 * SR)
    l = np.concatenate([x, np.zeros(d)])
    r = np.concatenate([np.zeros(d), x])
    st = np.stack([l[:n], r[:n]], axis=1)
    st /= max(1e-9, np.abs(st).max())
    return st * 0.89


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--total", type=float, default=42.4)
    ap.add_argument("--hit", type=float, default=37.4)
    ap.add_argument("--out", default=os.path.join("assets", "media", "audio", "suixin-launch.wav"))
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    mono = build(a.total, a.hit)
    st = stereo(mono)
    wavfile.write(a.out, SR, (st * 32767).astype(np.int16))
    print("wrote", a.out, "%.2fs" % (len(mono) / SR), "%.2f MB" % (os.path.getsize(a.out) / 1e6))


if __name__ == "__main__":
    main()
