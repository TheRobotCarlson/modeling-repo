"""Reassemble and verify the exact exported cut with standard Python."""

from pathlib import Path
from hashlib import sha256
from tempfile import NamedTemporaryFile
import shutil

archive = Path("output/master")
checksum, default_path = (archive / "SHA256SUMS").read_text().split()
target = Path(default_path)


def digest(path):
    h = sha256()
    with path.open("rb") as f:
        for buf in iter(lambda: f.read(1 << 20), b""):
            h.update(buf)
    return h.hexdigest()


if target.exists():
    if digest(target) != checksum:
        raise SystemExit(f"Move your local edit at {target} before restoring the saved cut.")
    print(f"{target} already matches the archived master.")
else:
    with NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
        for part in sorted(archive.glob(target.name + ".part*")):
            with part.open("rb") as src:
                shutil.copyfileobj(src, tmp)
    temp = Path(tmp.name)
    if digest(temp) != checksum:
        temp.unlink()
        raise SystemExit("Master checksum failed. Check that all archive parts are present.")
    temp.replace(target)
    print("Verified", target, checksum)
