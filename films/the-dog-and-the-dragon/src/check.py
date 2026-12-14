"""Optional quality control: transcribe each voice take and compare with the script."""

import sys, os, re
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
from rapidfuzz import fuzz
from pathlib import Path


def norm(t):
    return re.sub("[^a-z]", "", t.lower())


m = WhisperModel(os.getenv("ASR_MODEL", "base.en"), device="cpu", compute_type="int8", cpu_threads=4)
takes = [
    ("voices/" + l.split()[0] + ".flac", l.split(maxsplit=4)[4].strip())
    for l in open("story.txt")
    if l.strip() and not l.startswith("#") and (len(sys.argv) == 1 or l.split()[0] in sys.argv[1:])
]
for s, text in takes:
    if not Path(s).is_file():
        continue
    y, sr = sf.read(s, dtype="float32")
    rec = "".join(
        seg.text
        for seg in m.transcribe(
            resample_poly(y, 16000, sr), language="en", beam_size=3, condition_on_previous_text=False
        )[0]
    )
    print(Path(s).stem, int(fuzz.ratio(norm(text), norm(rec))), rec, flush=True)
