"""Link hand-timed delivery to the animation clock, chapters, and score."""

from pathlib import Path
import numpy as np
from scipy import signal
import soundfile as sf
import math, json

FPS = 30
SR = 24000
Path("build").mkdir(exist_ok=True)
n = round(5.2 * SR)
lines = {}
clips = []
for raw in open("story.txt"):
    if not raw.strip() or raw.startswith("#"):
        continue
    key, speaker, gap, seed, cap = raw.strip().split(maxsplit=4)
    y, sr = sf.read(f"voices/{key}.flac", dtype="float32")
    assert sr == SR and y.ndim == 1 and key not in lines
    y = signal.sosfilt(signal.butter(2, 62, fs=SR, btype="highpass", output="sos"), y)
    # Normalize voiced windows only, preserving spaces and emphasis within a take.
    rms = np.sqrt(np.mean(y[: len(y) // 480 * 480].reshape(-1, 480) ** 2, axis=1))
    y *= 0.102 / max(0.001, np.sqrt(np.mean(rms[rms > 0.065 * rms.max()] ** 2)))
    y *= dict(wish=0.9, failure=0.86, sad=0.92, end=0.81, answer1=0.92, answer2=0.94, answer3=0.92).get(
        key, 1.0
    )
    clips.append((n, y))
    pause = float(gap) + dict(dream=0.54, loft=0.48, flight=0.84, jump=0.27, saved=0.48, lower=0.3).get(
        key, 0
    )
    lines[key] = dict(
        k=key, cap=cap.replace("'", "’"), who=speaker, t=n / SR, stop=(n + len(y)) / SR, p=pause
    )
    n += len(y) + round(SR * pause)
F = math.ceil(n / SR * FPS / 3) * 3
dry = np.zeros(F * SR // FPS, dtype="f")
for offset, y in clips:
    dry[offset : offset + len(y)] = y
sf.write("build/dry.wav", dry, SR, subtype="FLOAT")
shots = [dict(k="title", a=0)]
pause = 0.6
for q in lines.values():
    start = round((q["t"] - min(0.48, pause * 0.53)) * FPS)
    shots.append(dict(k=q["k"], a=start))
    pause = q["p"]
for i, s in enumerate(shots):
    s["b"] = shots[i + 1]["a"] if i + 1 < len(shots) else F
    s["d"] = (s["b"] - s["a"]) / FPS
    print("%-12s %6.2f + %.2f" % (s["k"], s["a"] / FPS, s["d"]))
with open("build/plan.json", "w") as f:
    json.dump(dict(lines=lines, shots=shots, F=F, fps=FPS), f, ensure_ascii=False, indent=1)
chapters = {
    "title": "The Dog and the Dragon",
    "plan": "Three tasks",
    "seeds": "Scales",
    "toddle": "A voice",
    "hope": "Flight",
    "startle": "The well",
    "dinner": "By the fire",
}
marks = [(round(s["a"] / FPS * 1000), chapters[s["k"]]) for s in shots if s["k"] in chapters]
with open("build/chapters.txt", "w") as f:
    print(
        ";FFMETADATA1\ntitle=The Dog and the Dragon\nartist=An animated adaptation of the story by Brandon Sanderson\ncomment=Second cut. Synthetic voices and original score.",
        file=f,
    )
    for (a, title), (b, _) in zip(marks, marks[1:] + [(round(F / FPS * 1000), "")]):
        print(f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={a}\nEND={b}\ntitle={title}", file=f)
print("Frames", F, "duration", F / FPS)
