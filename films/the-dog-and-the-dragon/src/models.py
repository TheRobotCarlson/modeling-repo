"""Fetch the three stock English presets used for this cut. Only for new voice takes."""

from pathlib import Path
import hashlib, shutil
from huggingface_hub import hf_hub_download

base = Path("assets/pocket")


def fetch(name, revision, checksum):
    dest = base / name.replace("embeddings/", "voices/")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        p = hf_hub_download(
            "kyutai/pocket-tts-without-voice-cloning", "languages/english/" + name, revision=revision
        )
        shutil.copyfile(p, dest)
    with dest.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != checksum:
            raise ValueError(f"Unexpected checksum for {dest}. Check the file before recording.")
    print("Verified", dest)


rev = "0fc18535ef60b43603130f82832a2b6dbbe6b04b"
fetch(
    "model.safetensors",
    "a7056f505a4a8ca72d8b5fb1440071d6f1a35739",
    "4c56cbd171c63e8a26ea61f5d48b8a0cd8f3c51f4652c0ab9a19bfcced8c931d",
)
fetch(
    "tokenizer.json",
    "00eac05ed3d16bdc3f6b5d598874019c34a89214",
    "f498428e1eafee50492f7be13dc9bfafcfc12e508cd0eb1b01c92ecd5d8c6687",
)
fetch(
    "embeddings/bill_boerst.safetensors",
    rev,
    "a4510681c5ca6ac978b9fee83fc8a0d6569f7627b380caab0c5d23c53e4c0607",
)
fetch(
    "embeddings/george.safetensors", rev, "566330f66e20f95efd4fbea1e399e26dd84cf8e3ab1606e0114604e473dbc9fd"
)
fetch(
    "embeddings/jean.safetensors", rev, "61a8e5b72bdffc69d58b6dc070e0b2e46ad9fc70c420916ab19f40fe111287ec"
)
