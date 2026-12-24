"""Download FARO's reader into model/e5 and check every byte.

It is multilingual-e5-small (MIT, by intfloat) after we taught it with scripts/finetune.py. GitHub's machines trained it and published it as a
release of this repository (.github/workflows/reader.yml). A file is kept only if its SHA-256 is the one written here.
"""
import hashlib
import os
import sys
import time
import urllib.request

from .semantic import folder

URL = "https://github.com/aleksarriola-max/faro/releases/download/reader-3/"
FILES = {"model_quantized.onnx": "9600f323f31003bd60755a77d6439d431b7562606901c957efcdfe45ed371aed",
         "tokenizer.json": "41621bfd5ef0f4b2914cb0224f08a63a208ff71283fee803bfd251e2e2b7388d"}


def ok(path, digest):
    return path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == digest


def fetch(url: str) -> bytes:
    for wait in (2, 8, 0):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return r.read()
        except OSError:
            if not wait:
                raise
            time.sleep(wait)


def main() -> int:
    d = folder()
    d.mkdir(parents=True, exist_ok=True)
    for name, digest in FILES.items():
        if ok(d / name, digest):
            print("already there and intact:", name)
            continue
        data = fetch(URL + name)
        if hashlib.sha256(data).hexdigest() != digest:
            print("refused, not the expected file:", name)
            return 1
        tmp = d / (name + ".part")
        tmp.write_bytes(data)
        os.replace(tmp, d / name)
        print(f"{name}: {len(data) / 1e6:.0f} MB, checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
