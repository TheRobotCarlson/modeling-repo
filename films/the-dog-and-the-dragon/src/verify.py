"""Check the exported MP4 against the current edit and decode every audio and video frame."""

import json, subprocess
from pathlib import Path

movie = Path("output/The-Dog-and-the-Dragon-v2.mp4")
plan = json.loads(Path("build/plan.json").read_text())
info = json.loads(
    subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-show_chapters", "-of", "json", movie]
    )
)
v, a, s = info["streams"][:3]
assert v["codec_name"] == "h264" and v["width"] == 1280 and v["height"] == 720
assert int(v["nb_frames"]) == plan["F"]
assert v["r_frame_rate"] == str(plan["fps"]) + "/1"
assert abs(float(a["duration"]) - float(v["duration"])) < 1 / plan["fps"]
assert a["codec_name"] == "aac" and s["codec_name"] == "mov_text"
assert len(info["chapters"]) == 7
subprocess.run(
    [
        "ffmpeg",
        "-nostdin",
        "-xerror",
        "-v",
        "error",
        "-i",
        movie,
        "-map",
        "0:v:0",
        "-map",
        "0:a:0",
        "-f",
        "null",
        "-",
    ],
    check=True,
)
print("Decoded", movie, v["nb_frames"], "frames,", a["duration"], "seconds of audio")
