import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
import numpy as np
import scipy.signal as signal
import fluidsynth as fl
import soundfile as sf
import json, math, random
from functools import lru_cache
from math import sin, pi, cos, sqrt

SR = 24000
plan = json.load(open("build/plan.json"))
dur = plan["F"] / plan["fps"]
N = round(dur * SR)
R = random.Random(19763)
A = np.zeros((2, N), dtype="f")
s = fl.Synth(samplerate=SR, gain=0.78, **{"synth.chorus.active": False, "synth.reverb.active": False})
sfid = s.sfload(os.getenv("SOUNDFONT", "/usr/share/sounds/sf2/TimGM6mb.sf2"))
assert sfid >= 0, "Set SOUNDFONT to a General MIDI bank"


def filt(x, hz, how="lowpass", order=2):
    return signal.sosfilt(signal.butter(order, hz, fs=SR, btype=how, output="sos"), x).astype("f")


def normal(y, l=0.08):
    # Reference moving rms. Preserve the hammer transients.
    m = max(1, int(SR * l))
    ind = int(len(y) // m) * m
    rms = np.sqrt(np.max(np.mean(y[:ind].reshape(-1, m) ** 2, axis=1)))
    return y / (0.0000001 + rms)


def put(buf, t, sample, gain, pan):
    i0 = round(t * SR)
    start = max(0, i0)
    end = min(buf.shape[1], i0 + len(sample))
    if end <= start:
        return
    buf[0, start:end] += sample[start - i0 : end - i0] * (gain * math.sqrt(1 - pan))
    buf[1, start:end] += sample[start - i0 : end - i0] * (gain * math.sqrt(1 + pan))


P, H, CE, V, PI, CL, FL, ST, VI, CB, OR, GT, BL = 0, 46, 8, 11, 45, 71, 73, 49, 48, 42, 60, 24, 9


@lru_cache(maxsize=450)
def instrument(inst, n):
    s.all_sounds_off(0)
    s.get_samples(400)
    s.program_select(0, sfid, 0, inst)
    s.noteon(0, n, 56 if inst == P else 71)
    x = (
        s.get_samples(int(SR * (7.5 if inst in [ST, VI, FL, CL, CB, OR] else 2.7 if inst == PI else 5.6)))
        .astype("f")
        .reshape(-1, 2)
        .mean(axis=1)
        / 32768
    )
    s.noteoff(0, n)
    x = filt(x, 42, "highpass")
    x = filt(
        x,
        {
            P: 3650,
            H: 4900,
            CE: 4650,
            ST: 4700,
            FL: 4500,
            CL: 2800,
            VI: 3600,
            PI: 4300,
            GT: 2900,
            CB: 2300,
            OR: 1900,
        }.get(inst, 4400),
    )
    if inst == P:
        # A warm, lightly detuned second string on the lower piano notes
        a = np.arange(len(x), dtype="f") / SR
        f = 440 * 2 ** ((n - 69) / 12)
        x = 0.88 * normal(x) + 0.36 * (1 - np.exp(-a * 60)) * np.exp(-a * (1.8 + n / 135)) * (
            np.sin(2 * pi * f * 1.0008 * a) + 0.3 * np.sin(2 * pi * f * 2.002 * a)
        )
    return normal(x, 0.13 if inst in [ST, VI, CB] else 0.075)


def note(t, n, length, gain, inst=P, pan=0, drift=True):
    if n == 0 or length <= 0:
        return
    if drift:
        t += R.uniform(-0.012, 0.012)
    tail = {
        P: 1.4,
        H: 1.04,
        CE: 1.1,
        V: 1.1,
        PI: 0.23,
        ST: 0.86,
        VI: 0.44,
        CB: 0.53,
        GT: 0.47,
        OR: 0.4,
    }.get(inst, 0.26)
    a = instrument(inst, n)
    ln = min(len(a), int((length + tail) * SR))
    y = a[:ln].copy()
    attack = {ST: 0.63, VI: 0.29, CL: 0.080, FL: 0.136, CB: 0.30, OR: 0.28}.get(inst, 0.0011)
    aux = min(ln // 2, int(SR * attack))
    y[:aux] *= np.sin(np.linspace(0, pi / 2, aux, dtype="f")) ** 1.35
    aux = min(ln // 2, int(tail * SR))
    y[-aux:] *= np.cos(np.linspace(0, pi / 2, aux, dtype="f")) ** 2
    if inst in [ST, VI, CL, CB, FL, OR]:
        y *= 0.79 + 0.21 * np.sin(np.arange(ln, dtype="f") * pi / ln)
    g = gain * (0.85 if n >= 80 else 0.94 if n >= 73 else 1.03 if n < 51 else 1.0)
    put(A, t, y, g * R.uniform(0.93, 1.07), pan)


# Root, open fifth and upper chord voicings. A D-major theme and its minor responses.
ch = {
    "D": [38, 45, 54, 57, 62, 66, 69],
    "D9": [38, 45, 52, 57, 62, 66, 76],
    "G": [43, 50, 55, 59, 62, 67, 71],
    "G7": [43, 50, 54, 59, 62, 66, 71],
    "A": [45, 52, 57, 61, 64, 69, 73],
    "As": [45, 52, 55, 59, 62, 64, 69],
    "B": [35, 42, 50, 54, 59, 62, 71],
    "B9": [35, 42, 50, 54, 61, 62, 69],
    "F": [42, 49, 54, 57, 61, 66, 69],
    "E": [40, 47, 52, 55, 59, 64, 67],
    "E9": [40, 47, 54, 55, 59, 64, 71],
    "C": [36, 43, 52, 55, 60, 64, 67],
    "Ds": [42, 45, 50, 57, 62, 64, 69],
    "D6": [38, 45, 54, 59, 62, 66, 69],
    "EmA": [33, 45, 52, 55, 59, 64, 67],
    "Ba": [33, 45, 50, 54, 59, 62, 66],
    "F7": [42, 49, 52, 58, 61, 64, 70],
    "Bb": [34, 41, 50, 53, 58, 62, 65],
    "Cs": [37, 44, 52, 55, 59, 64, 67],
    "A7": [33, 45, 52, 55, 61, 64, 69],
    "Gm": [43, 50, 55, 58, 62, 67, 70],
    "Ca": [36, 43, 54, 55, 59, 64, 66],
}


def chords(start, bars, seql, kind, g=0.01, phase=0):
    seq = seql.split()
    print("Music cue", start, kind, len(seq), flush=True)
    for i, x in enumerate(seq):
        if x == "_":
            continue
        bar = bars if isinstance(bars, (float, int)) else bars[i % len(bars)]
        t = start + (
            bar * i if isinstance(bars, (float, int)) else sum(bars[k % len(bars)] for k in range(i))
        )
        c = ch[x]
        u = bar / 6
        j = i + phase

        def sound(inst, tones, level=1.0, side=-0.2):
            for pos, m, dur, vel in tones:
                note(t + pos * u, c[m], dur * u, g * vel * level, inst, side + (m % 3 - 1) * 0.11)

        if kind in ("sky", "rise", "calm", "dim", "rush", "pad"):
            st = VI if kind in ("rise", "rush") else ST
            level = {"rise": 0.59, "sky": 0.56, "dim": 0.34, "calm": 0.36, "pad": 0.45, "rush": 0.48}[kind]
            sound(st, [(0, 0, 5.8, 0.74), (0.16, 2, 5.78, 0.76), (0.26, 4, 5.92, 0.82)], level, 0.08)
            if kind == "rise" or kind == "sky":
                sound(ST, [(0.21, 5, 5.7, 0.66), (0, 1, 6, 0.64)], level, 0.33)
        if kind in ("calm", "night", "sky", "dim"):
            if i % 2 == 0 or kind in ("sky", "night"):
                sound(P, [(0, 0, 4.1, 0.88), (0.12, 1, 3.6, 0.49)], 1, -0.26)
            if kind == "dim":
                if j % 2 == 0:
                    sound(P, [(1.5, 3, 3, 0.5), (3.8, 5, 1, 0.43)])
            elif kind == "night":
                sound(H if j % 3 != 2 else P, [(1, 2, 2.5, 0.55), (2, 3, 2.1, 0.63), (4.5, 4, 1.7, 0.4)])
            elif kind == "calm":
                sound(
                    P,
                    [
                        (0, 2, 2.7, 0.58),
                        (2 if j % 2 == 1 else 1, 3, 2.45, 0.44),
                        (3, 4, 2.4, 0.78),
                        (4, 5, 1.95, 0.48),
                    ],
                )
            else:
                sound(
                    H,
                    [
                        (0, 1, 3, 0.76),
                        (1, 2, 2.2, 0.66),
                        (2, 3, 2.9, 0.52),
                        (3, 5, 2.7, 0.64),
                        (4.5, 4, 2, 0.42),
                        (5, 3, 1.2, 0.44),
                    ],
                    0.91,
                    -0.32,
                )
        elif kind in ("dance", "plucks", "walk"):
            sound(PI, [(0, 0, 1.58, 1), (3, 1, 1.42, 0.86)], 0.98, -0.34)
            if kind == "plucks":
                pat = (
                    [(1.52, 2, 0.82, 0.69), (2.98, 3, 0.8, 0.72), (4.53, 4, 0.84, 0.71)]
                    if j % 2 == 0
                    else [(1.03, 3, 0.79, 0.6), (2.03, 4, 0.95, 0.7), (4, 2, 1.23, 0.62)]
                )
                sound(PI, pat, 1, 0.28)
                if j % 4 == 3:
                    sound(CE, [(4, 5, 0.67, 0.52), (5.04, 6, 0.4, 0.59)], 1, 0.34)
            if kind == "dance":
                sound(
                    P,
                    [
                        (1, 2, 1, 0.57),
                        (1.08, 3, 1.2, 0.52),
                        (2, 4, 1, 0.42),
                        (4, 2, 1.5, 0.58),
                        (4.08, 3, 1.6, 0.49),
                    ],
                    0.87,
                    -0.23,
                )
                if j % 4 < 2:
                    sound(ST, [(0, 3, 5, 0.32), (0, 4, 5, 0.24)], 1, 0.21)
            if kind == "walk":
                sound(
                    GT,
                    [
                        (0, 1, 1.5, 0.89),
                        (1, 2, 1.6, 0.7),
                        (2, 4, 1.4, 0.61),
                        (3, 3, 1.7, 0.7),
                        (4, 4, 1.75, 0.55),
                        (5, 2, 1.1, 0.58),
                    ],
                    0.92,
                    -0.13,
                )
        elif kind in ("rise", "rush"):
            pat = [0, 1, 2, 3, 4, 5] if j % 2 == 0 else [1, 2, 4, 5, 3, 2]
            if kind == "rise":
                sound(H, [(b, m, 2.4, 0.95 - 0.06 * b) for b, m in enumerate(pat)], 1, -0.31)
                sound(P, [(0, 0, 4, 0.94), (3, 3, 2.72, 0.61)])
            else:
                sound(
                    PI,
                    [
                        (0, 0, 1, 0.89),
                        (1, 1, 0.66, 0.41),
                        (2, 2, 0.66, 0.41),
                        (3, 0, 1, 0.95),
                        (4, 1, 1, 0.47),
                        (5, 2, 0.66, 0.36),
                    ],
                    1,
                    -0.25,
                )
                if j % 2:
                    sound(P, [(0, 3, 2, 0.5), (3, 4, 1.5, 0.58)], 1, 0.28)


def line(t, u, inst, mel, g=0.008, pan=0.18):
    # Each entry is a pitch followed by its duration in eighths, with 0 a rest.
    for a in mel.split():
        parts = a.split("/")
        n = int(parts[0])
        b = float(parts[1]) if len(parts) > 1 else 1.0
        if n:
            note(
                t,
                n,
                b * u * (0.84 if inst in [CL, FL, OR] else 1.13),
                g * (1.11 if b >= 2 else 0.95 if b < 1 else 1),
                inst,
                pan,
            )
        t += b * u


def harp(t, notes, g=0.008, interval=0.08):
    for m, n in enumerate(notes):
        note(t + m * interval, n, 1.43, g * (0.95**m), H, -0.34 + 0.08 * m)


M = "66/2 69 71/3 69/2 64 66/3 62/4 0/2"
W = "69/3 74/2 73 71/3 66/2 64 62/4 0/2"
Q = "64 66 69/2 66 62 64/3 0/3"
# The same melody takes wing over the hill, in the hayloft and in the well.
t = {s["k"]: s["a"] / plan["fps"] for s in plan["shots"]}


def cue(a, b, seq, style, g, melody="", instrument=P, voice=0.007, entry=0):
    start = t[a]
    step = (t[b] - start) / len(seq.split())
    chords(start, step, seq, style, g)
    if melody:
        line(start + entry * step, step / 6, instrument, melody, voice)


cue("title", "sky", "D9 G7", "calm", 0.014)
harp(0.36, [50, 54, 57, 62, 66, 69, 74, 76, 81], 0.012, 0.102)
cue("sky", "small", "D9 Ds G7 D6 E9 As", "sky", 0.012, W, FL, 0.008)
line(t["awe"], 0.55, P, "66 69 74/3 73 71/3 69/2 66 64/3", 0.0087)
cue("small", "resolve", "D G7 Ds A", "walk", 0.011, Q, CL, 0.006)
cue("resolve", "dusk", "D9 G7 As", "sky", 0.012, M, P, 0.009)
harp(t["dream"] + 0.3, [38, 45, 54, 57, 62, 66, 69, 74, 81], 0.012, 0.104)
cue("dusk", "home", "G7 As", "night", 0.012, "81/3 78/2 74 69/4", CE)
cue(
    "home",
    "alone",
    "G A D F B9 EmA",
    "dance",
    0.011,
    "57 62 66/3 64 61/2 62/2 64 0/4 62 59 57/3",
    CL,
    0.006,
)
cue("alone", "plan", "B9", "dim", 0.009)
cue("plan", "seeds", "D D6 E9 G A", "plucks", 0.012)
for i, start in enumerate([t["three"], (t["three"] + t["third"]) / 2, t["third"]]):
    note(start, 62 + [0, 4, 7][i], 1, 0.008, V, 0.04)
    harp(start + 0.24, [[50, 54, 57, 62], [45, 52, 57, 61], [50, 54, 57, 62, 69, 74]][i], 0.01, 0.08)
cue("seeds", "water", "D G A D B F", "plucks", 0.012, Q + " 0/6 61/2 62 66/2 64 62/3", CL)
cue("water", "roll", "E A D G B A", "walk", 0.011, M, P, 0.008)
cue(
    "roll", "mock1", "D Ds G A", "dance", 0.011, "66/2 69 71/3 69/2 66 62/3 64/2 66 62/2 59 57/3", FL, 0.006
)
harp(t["show"] - 0.52, [43, 50, 55, 59, 62, 67, 71, 74], 0.011, 0.082)
cue("mock1", "slump", "G Gm", "plucks", 0.01)
cue("slump", "toddle", "B9 Gm D9", "dim", 0.011, "71/2 69 66/3 62/4", P, 0.0085)
cue("toddle", "lesson", "D A G D B9 EmA", "dance", 0.011, Q, CL, 0.006, 0.7)
cue("lesson", "read", "G D A B9 G As", "walk", 0.011, "69/2 71 74/2 73 71/3 66/2 64 62/4 0/2", P, 0.009)
cue("read", "rain", "G A Gm _", "plucks", 0.011)
cue("rain", "hope", "B9 G7", "dim", 0.013, "62 66 69/2 0/3 71/3", P)
cue("hope", "balance", "D G A D B F", "walk", 0.012, M, CL, 0.006)
cue("balance", "loft", "E G D A", "dance", 0.012, Q, PI, 0.008)
cue("loft", "flight", "As A", "rise", 0.012)
harp(t["flight"] - 1.33, [45, 52, 57, 61, 64, 69, 76, 81], 0.013, 0.113)
cue("flight", "mock3", "D9 Ds G7 D6", "sky", 0.013, W, FL, 0.008)
cue("mock3", "lost", "C Gm _", "plucks", 0.009)
cue("lost", "startle", "B9 F", "dim", 0.011, "71/2 69 66/3 62/4", P, 0.0085)
cue("startle", "waterline", "F B E F7 B9 Gm", "rush", 0.011)
cue("waterline", "still", "B9", "pad", 0.013)
note(t["idea"] + 0.82, 69, 1.3, 0.009, P)
cue("command", "jump", "B F G B9 E A", "rush", 0.013, Q, PI, 0.007)
cue("jump", "rise", "B9 F G As", "rise", 0.012, "59/3 62/2 64 66/4 0/2", OR, 0.006)
cue("rise", "dinner", "D9 G7 D6", "sky", 0.014, M, FL, 0.008)
harp(t["saved"] - 0.76, [38, 45, 54, 57, 62, 66, 69, 74, 81], 0.013, 0.108)
cue("dinner", "outside", "D6 G7 F B9 E A", "calm", 0.012, M, P, 0.008)
cue("outside", "hearth", "C Gm", "night", 0.01)
cue("hearth", "wish", "G7 D6 E9 B9", "calm", 0.011, "62/2 66 69/3 0/3 64 66/2 69/3 71/2 73 74/5", P, 0.008)
cue("wish", "end", "Gm B9", "dim", 0.01)
note(t["end"] - 0.3, 47, 2.2, 0.011, P, -0.1)
note(t["end"] + 0.05, 62, 2.2, 0.012, P)
note(t["end"] + 0.26, 66, 2.2, 0.009, V, 0.23)
s.delete()


def reverb(samples, rt, level, seed):
    rng = np.random.default_rng(seed)
    imp = rng.normal(0, 1, int(SR * rt)).astype("f")
    ramp = np.arange(len(imp)) / SR
    imp *= np.exp(-6.92 * ramp / rt) * np.minimum(1.0, ramp * 50) ** 2
    imp = filt(imp, 5200.0)
    imp /= np.linalg.norm(imp)
    return signal.oaconvolve(samples, imp)[: len(samples)] * level


mono = (A[0] + A[1]) * 0.5
for i in range(2):
    A[i] += reverb(mono, 2.5, 0.21, 1293 + i)
A[:, -SR * 2 :] *= np.linspace(1, 0, SR * 2) ** 1.5
sf.write("build/music.wav", A.T, SR, subtype="FLOAT")
