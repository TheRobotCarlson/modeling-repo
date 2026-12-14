"""Render independent frame ranges. Cached chunks permit fast selective re-renders."""

import os, sys, subprocess, time
from pathlib import Path
import cv2 as cv
from cels import W, H, ease
from film import S, F, FPS, start, pasture, garden, hayloft, finale
import bisect
from multiprocessing import Pool

fade_frames = dict(
    sky=16,
    awe=7,
    small=9,
    resolve=10,
    dream=8,
    dusk=15,
    home=12,
    alone=10,
    plan=8,
    three=6,
    third=7,
    seeds=11,
    water=9,
    sprout=9,
    roll=8,
    show=9,
    slump=12,
    rebound=9,
    toddle=10,
    lesson=8,
    learn=9,
    trace=7,
    rain=12,
    hope=14,
    barn=10,
    harness=7,
    loft=8,
    glide=7,
    land=9,
    lost=11,
    down=8,
    peer=7,
    waterline=9,
    command=6,
    hook=6,
    descend=6,
    rise=6,
    saved=10,
    dinner=21,
    outside=12,
    hearth=16,
    sad=11,
    end=20,
)
times = [s["a"] for s in S]


def shot(i, frame):
    s = S[i]
    n = s["k"]
    d = s["d"]
    t = min(d - 1 / FPS, max(0, (frame - s["a"]) / FPS))
    p = t / d
    if start[n] < start["seeds"]:
        return pasture(n, t, p, d)
    if start[n] < start["hope"]:
        return garden(n, t, p, d)
    if start[n] < start["well"]:
        return hayloft(n, t, p, d)
    return finale(n, t, p, d)


def at(frame):
    i = bisect.bisect_right(times, frame) - 1
    b = shot(i, frame)
    for j in [i, i + 1]:
        if not 0 < j < len(S):
            continue
        s = S[j]
        f = fade_frames.get(s["k"], 0)
        if f and abs(frame - s["a"]) < f * 0.5:
            a = ease(0.5 + (frame - s["a"]) / f)
            nxt = shot(j if j > i else j - 1, frame)
            b = cv.addWeighted(b, 1 - a if j > i else a, nxt, a if j > i else 1 - a, 0)
    if frame < 20 or F - frame <= 33:
        b = cv.convertScaleAbs(b, alpha=min(ease(frame / 20), ease((F - frame) / 33)))
    return b


def render(pair):
    a, b = pair
    dst = f"build/part-{a:05}-{b:05}.mp4"
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-filter_threads",
        "1",
        "-vf",
        "scale=in_range=full:out_range=limited:out_color_matrix=bt709,format=yuv420p",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "veryfast",
        "-crf",
        "18.5",
        "-tune",
        "animation",
        "-g",
        "90",
        "-bf",
        "3",
        "-maxrate",
        "1950k",
        "-bufsize",
        "3000k",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-video_track_timescale",
        "30000",
        dst,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    try:
        for f in range(a, b):
            proc.stdin.write(memoryview(at(f)))
    finally:
        proc.stdin.close()
        assert proc.wait() == 0
    print(
        dst,
        round((b - a) / (time.time() - t0), 2),
        "fps",
        round(os.stat(dst).st_size / 1e6, 2),
        "MB",
        flush=True,
    )


def jobs():
    marks = (
        [0]
        + [
            s["a"]
            for s in S
            if s["k"]
            in "boast dream plan plant mock1 howl read barn flight lost well command saved hearth".split()
        ]
        + [F]
    )
    return list(zip(marks, marks[1:]))


if __name__ == "__main__":
    path = Path("build")
    queue = jobs()
    if "frames" in sys.argv:
        for k in sys.argv[2:]:
            frame = int(k) if k.isnumeric() else round(start[k] * FPS + 16)
            cv.imwrite(f"build/view-{k}.jpg", at(frame), [cv.IMWRITE_JPEG_QUALITY, 96])
    else:
        if len(sys.argv) > 1:
            queue = [queue[int(k)] for k in sys.argv[1:]]
        with Pool(int(os.getenv("JOBS", 4))) as pool:
            pool.map(render, queue, chunksize=1)
        with open(path / "files.txt", "w") as f:
            for a, b in jobs():
                print(f"file 'part-{a:05}-{b:05}.mp4'", file=f)
        cv.imwrite("build/title.jpg", at(65), [cv.IMWRITE_JPEG_QUALITY, 96])
