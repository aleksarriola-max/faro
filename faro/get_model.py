"""Download FARO's reader into model/e5 and check every byte.

It is multilingual-e5-small (MIT, by intfloat) after we taught it with scripts/finetune.py. GitHub's machines trained it and published it as a
release of this repository (.github/workflows/reader.yml); A file is kept only if its SHA-256 is the one written here. Then it is made to
fit the server: the word table goes from 8 bits to 4 (faro/reader.recipe, written by scripts/shrink.py) and the tokenizer is stored compressed.
The result is checked too.
"""
import base64
import gzip
import hashlib
import json
import os
import sys
import time
import urllib.request
import zlib
from pathlib import Path

from .semantic import folder

URL = "https://github.com/aleksarriola-max/faro/releases/download/reader-3/"
FILES = {"model_quantized.onnx": "9600f323f31003bd60755a77d6439d431b7562606901c957efcdfe45ed371aed",
         "tokenizer.json": "41621bfd5ef0f4b2914cb0224f08a63a208ff71283fee803bfd251e2e2b7388d"}

SMALL = "5330a78d5ead2ed372a891e37e616648272bf5910b1c134da743ea05fe1018da"  # model_quantized.onnx once it is made small


def small(data: bytes) -> bytes:
    """The same file with its word table in 4 bits. Each block of 32 numbers keeps its own lowest point and step."""
    import numpy as np
    r = json.loads(zlib.decompress((Path(__file__).parent / "reader.recipe").read_bytes()))
    at, rows, width = r["table"]
    whole = np.frombuffer(data, np.uint8, rows * width, at).reshape(rows, width // 32, 32)
    numbers, steps, zeros = [], [], []
    for i in range(0, rows, 20000):  # in pieces, to use little memory
        b = (whole[i:i + 20000].astype(np.float32) - np.float32(r["zero"][0])) * np.float32(r["scale"][0])
        low, high = np.minimum(b.min(-1), 0), np.maximum(b.max(-1), 0)
        step = np.maximum((high - low) / 15, 1e-9).astype(np.float32)
        zero = np.clip(np.round(-low / step), 0, 15).astype(np.uint8)
        numbers.append(np.clip(np.round(b / step[..., None]) + zero[..., None], 0, 15).astype(np.uint8).reshape(-1)), steps.append(step), zeros.append(zero.reshape(-1))
    pack = lambda x: (x[::2] | (x[1::2] << 4)).tobytes()  # noqa: E731
    made = {"numbers": pack(np.concatenate(numbers)), "step": np.concatenate(steps).tobytes(), "zero": pack(np.concatenate(zeros))}
    return b"".join(base64.b64decode(x) if what == "bytes" else made[what] if what in made else data[what:what + x] for what, x in r["parts"])


def ok(path, digest):
    if not path.exists():
        return False
    data = path.read_bytes()
    try:
        return hashlib.sha256(gzip.decompress(data) if path.suffix == ".gz" else data).hexdigest() == digest
    except (OSError, EOFError):
        return False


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
        place = d / (name + ".gz" if name.endswith(".json") else name)
        if ok(place, SMALL if name.endswith(".onnx") else digest):
            print("already there and intact:", name)
            continue
        data = fetch(URL + name)
        if hashlib.sha256(data).hexdigest() != digest:
            print("refused, not the expected file:", name)
            return 1
        if name.endswith(".onnx"):
            data = small(data)
            if hashlib.sha256(data).hexdigest() != SMALL:
                print("refused, the small file is not the expected one:", name)
                return 1
        tmp = d / (name + ".part")
        tmp.write_bytes(gzip.compress(data, 9, mtime=0) if place.suffix == ".gz" else data)
        os.replace(tmp, place)
        if place.name != name:
            (d / name).unlink(missing_ok=True)
        print(f"{name}: {place.stat().st_size / 1e6:.0f} MB, checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
