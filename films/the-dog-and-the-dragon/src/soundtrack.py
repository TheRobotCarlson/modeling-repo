import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import scipy.signal as ss
import scipy.ndimage as nd
import numpy as np
import soundfile as sf
import json, math, random
from math import sin, cos, pi, sqrt

sr = 24000
v, _ = sf.read("build/dry.wav", dtype="f")
mus = sf.read("build/music.wav", dtype="f")[0].T.copy()
N = len(v)
foley = np.zeros_like(mus)
R = random.Random(67703)
generator = np.random.default_rng(5701)


def fl(x, hz, mode="lowpass", o=2):
    return ss.sosfilt(ss.butter(o, hz, btype=mode, fs=sr, output="sos"), x).astype("f")


def tt(dt):
    return np.arange(round(sr * dt), dtype="f") / sr


def fade(x, front, tail):
    y = x.copy()
    p = min(len(x) // 2, max(1, round(front * sr)))
    q = min(len(x) // 2, max(1, round(tail * sr)))
    y[:p] *= np.sin(np.linspace(0, pi / 2, p)) ** 2
    y[-q:] *= np.cos(np.linspace(0, pi / 2, q)) ** 2
    return y


def place(t, x, g, pan=0):
    a = round(t * sr)
    b = a + len(x)
    if b > N:
        x = x[: N - a]
        b = N
    foley[0, a:b] += x * (g * sqrt(1 - pan))
    foley[1, a:b] += x * (g * sqrt(1 + pan))


def noise(d, lo, hi):
    x = fl(generator.standard_normal(round(sr * d), dtype="f"), [lo, hi], "bandpass")
    x /= max(0.0001, np.std(x))
    return x


def texture(a, b, lo, hi, g, vol=1, ramp=1):
    for c in range(2):
        d = (round(b * sr) - round(a * sr)) / sr
        x = noise(d, lo, hi)
        mod = np.interp(
            np.arange(len(x)),
            np.arange(0, len(x) + 9000, 9000),
            generator.uniform(0.4, 1.06, len(np.arange(0, len(x) + 9000, 9000))),
        )
        x *= mod
        foley[c, round(a * sr) : round(b * sr)] += fade(x, ramp, ramp) * g * vol


def bell(t, f, g, d=2, side=0.06):
    a = tt(d)
    y = np.zeros_like(a)
    for n, lev in [(1, 1), (2.002, 0.38), (3.012, 0.19), (5.054, 0.061)]:
        y += lev * np.sin(2 * pi * f * n * a) * np.exp(-a * (4 + 1.55 * n) / d)
    place(t, fade(y, 0.002, 0.1), g, side)


def swish(t, d, lo, hi, g, pan=0):
    x = noise(d, lo, hi)
    u = tt(d)
    x *= np.sin(np.pi * u / d) ** 2
    place(t, x, g, pan)


def taps(t, g, pan=0, bass=160):
    d = 0.16
    u = tt(d)
    y = noise(d, 340, 2200) * np.exp(-u * 87) * 0.54 + np.sin(2 * pi * bass * u) * np.exp(-u * 33)
    place(t, fade(y, 0.002, 0.04), g, pan)


def fire(a, b, g):
    texture(a, b, 110, 550, g * 0.69, ramp=0.6)
    texture(a, b, 1600, 5700, g * 0.28, ramp=0.6)
    t = a + 0.47
    while t < b:
        for _ in range(1 if R.random() < 0.73 else 4):
            d = R.uniform(0.019, 0.084)
            u = tt(d)
            y = noise(d, 660, 4900) * np.exp(-u * 6 / d)
            place(
                t + R.uniform(0, 0.13),
                fade(y, 0.001, 0.015),
                g * R.uniform(0.84, 3.52),
                R.uniform(-0.56, 0.63),
            )
        t += R.expovariate(2.42)


def bird(t, base=2190, pan=0.4, level=0.0055):
    for k in range(R.choice([2, 3, 4])):
        d = R.uniform(0.081, 0.149)
        a = tt(d)
        u = a / d
        x = base * R.uniform(0.85, 1.20) + 361 * np.sin(4.15 * u) - 384 * u
        y = np.sin(2 * pi * np.cumsum(x.astype("float64")) / sr) * np.sin(pi * u) ** 2
        place(t, y, level * R.uniform(0.6, 1.06), pan)
        t += d * R.uniform(1.25, 1.88)


def drips(t, base, g, pan):
    a = tt(0.158)
    f = base * (1 + 1.4 * (1 - np.exp(-a * 54)))
    y = (np.sin(2 * pi * np.cumsum(f) / sr) + noise(0.158, 200, 3800) * 0.35) * np.exp(-a * 39)
    place(t, fade(y, 0.002, 0.02), g, pan)


def shower(t, d, g):
    texture(t, t + d, 2100, 8600, 0.6 * g, ramp=0.52)
    texture(t, t + d, 330, 1100, 0.71 * g, ramp=0.66)
    for j in range(int(d * 8)):
        start = R.uniform(t + 0.28, t + d - 0.3)
        pan = R.uniform(-0.92, 0.92)
        a = tt(0.049)
        x = noise(0.049, 900, 4800) * np.exp(-a * 97)
        place(start, fade(x, 0.002, 0.014), R.uniform(0.28, 1.6) * g, pan)


def splash(t, g, pan=0):
    for k in range(31):
        d = R.uniform(0.11, 0.35)
        a = tt(d)
        start = t + 0.62 * R.random() ** 2
        f = R.uniform(243, 2520)
        x = noise(d, f, f * 1.91) * np.exp(-a * 5 / d)
        place(start, fade(x, 0.018, 0.02), R.uniform(0.12, 0.39) * g, pan + R.uniform(-0.26, 0.26))
    for k in range(12):
        drips(
            t + R.uniform(0.13, 1.1), R.uniform(290, 980), g * R.uniform(0.26, 0.74), R.uniform(-0.6, 0.6)
        )


def creak(t, d, g):
    a = tt(d)
    f = 163 + 36 * np.sin(a * 12) + 14 * np.sin(a * 23) + R.random() * 83
    q = 2 * pi * np.cumsum(f.astype("float64")) / sr
    y = noise(d, 560, 1300) * 0.32 + (np.sin(q) + 0.29 * np.sin(2 * q) + 0.22 * np.sin(3 * q)) * (
        0.46 + 0.5 * (np.cos(71 * a) ** 2)
    )
    place(t, fade(y, 0.061, 0.178), g, 0.14)


def rustle(t, d, g, side):
    u = tt(d)
    y = noise(d, 1210, 4470) * (0.5 + 0.31 * np.sin(u * 118) + 0.22 * np.cos(u * 79))
    place(t, fade(y, 0.037, 0.071), g, side)


T = {s["k"]: s["a"] / 30 for s in json.load(open("build/plan.json"))["shots"]}


def duration(a, b):
    return T[b] - T[a]


texture(0.02, T["seeds"], 70, 415, 0.0022)
for scene in ["title", "sky", "boast", "third", "flight", "glide", "jump", "descend"]:
    swish(T[scene] + 0.05, 1.75, 124, 1980, 0.0057, -0.09)
for i in range(5):
    swish(T["boast"] + i * 1.38, 1.31, 72, 480, 0.004 + i * 0.0008, 0.62 - 0.29 * i)
for scene in [
    "small",
    "jog",
    "home",
    "plan",
    "water",
    "sprout",
    "rebound",
    "toddle",
    "lesson",
    "learn",
    "read",
]:
    bird(T[scene] + 0.58, R.randrange(1600, 2530), R.uniform(-0.7, 0.66), 0.0046)
for scene, until, level in [
    ("jog", "resolve", 0.007),
    ("home", "herd", 0.009),
    ("herd", "idle", 0.009),
    ("rush", "well", 0.014),
]:
    for j, t in enumerate(np.arange(T[scene] + 0.13, T[until] - 0.12, 0.56)):
        p = -0.46 + 0.95 * (t - T[scene]) / duration(scene, until)
        taps(t, level, p, 163)
        taps(t + 0.186, level * 0.77, p, 206)
for j in range(12):
    rustle(T["plant"] + j * 0.59, 0.41, 0.0048, j * 0.04 - 0.23)
for j in range(24):
    drips(T["water"] + 1.16 + R.uniform(0, 3.6), R.uniform(410, 1100), 0.0045, 0.35)
for j in range(5):
    rustle(T["roll"] + 0.38 + j * 0.92, 0.86, 0.0045, j * 0.08 - 0.25)
for a, b in [("trace", "read"), ("command", "lower")]:
    for j, t in enumerate(np.arange(T[a] + 0.29, T[b] - 0.37, 0.21)):
        rustle(t, R.uniform(0.1, 0.23), R.uniform(0.003, 0.006), 0.21 * sin(j * 0.5))
shower(T["rain"] - 0.48, duration("rain", "hope") + 0.91, 0.005)
for key in ["barn", "bales", "pull", "balance", "loft", "hook", "descend", "rise"]:
    creak(T[key] + 0.26, 0.85, 0.005)
taps(T["land"] + 0.87, 0.021, -0.04, 122)
texture(T["well"], T["saved"], 122, 497, 0.004)
for key in ["peer", "waterline", "dive", "rise"]:
    splash(T[key] + 0.4, 0.008 if key != "dive" else 0.018)
for i in range(29):
    drips(R.uniform(T["peer"], T["saved"]), R.randrange(246, 680), 0.005, R.uniform(-0.56, 0.43))
bell(T["dinner"] + 0.42, 1280, 0.006, 0.4)
shower(T["outside"] - 0.2, duration("outside", "hearth") + 0.42, 0.0045)
for j in range(6):
    drips(T["outside"] + 0.38 + 0.55 * j, 576, 0.01, 0.12)
fire(T["hearth"] - 0.28, N / sr - 0.56, 0.0035)
rustle(T["hearth"] + 1.8, 0.9, 0.0038, -0.08)
# De-ess gently and add a short room around the centered voice.
bright = fl(v, 5790, "highpass")
v -= 0.106 * bright


def room(x, length, weight):
    n = generator.normal(0, 1, int(length * sr))
    a = np.arange(len(n)) / sr
    n *= np.exp(-6.9 * a / length) * np.minimum(a / 0.02, 1) ** 3
    n = fl(n, 4870)
    n = n / np.linalg.norm(n)
    return ss.oaconvolve(x, n)[:N] * weight


# Precision sidechain rides. Leave the wide dynamics intact between lines.
env = np.sqrt(np.mean(v.reshape(-1, 240) ** 2, axis=1))
env = nd.gaussian_filter1d(nd.maximum_filter1d(env, 22), 9)
gain = np.clip(1.51 - 3.2 * env, 1.09, 1.51)
gain[:132] *= np.linspace(0.12, 1, 132)
gain[-149:] *= np.linspace(1, 0, 149)
g2 = np.interp(np.arange(N), np.arange(len(gain)) * 240, gain).astype("f")
out = np.zeros_like(foley)
for i in [0, 1]:
    out[i] = v + room(v, 0.61, 0.074) + foley[i] + room(foley[i], 1.1, 0.115) + mus[i] * g2
    # Transparent peak control
    out[i] *= 1.52
    p = np.maximum(abs(out[i]) - 0.76, 0)
    out[i] -= np.sign(out[i]) * (p - 0.127 * np.tanh(p / 0.127))
out[:, -sr:] *= np.linspace(1, 0, sr)
out[:, : round(sr * 0.31)] *= np.linspace(0, 1, round(sr * 0.31))
print("rms", np.std(out), "peak", np.max(abs(out)), "fx", np.std(foley), np.max(abs(foley)), flush=True)
sf.write("build/mix.wav", out.T, sr, subtype="PCM_24")
