"""Download multilingual-e5-small (MIT, by intfloat; int8 ONNX build by Xenova) into model/e5 and check every byte.

It comes from the npm registry, where dsh-plugin-discover-model carries the unmodified files. Nothing from that package is run:
only two data files are read out of the archive, and they are kept only if their SHA-256 is the one written here.
"""
import hashlib
import io
import os
import sys
import tarfile
import urllib.request

from .semantic import folder

URL = "https://registry.npmjs.org/dsh-plugin-discover-model/-/dsh-plugin-discover-model-0.1.0.tgz"
FILES = {"model_quantized.onnx": "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193",
         "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39"}


def ok(path, digest):
    return path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == digest


def main() -> int:
    d = folder()
    if all(ok(d / f, h) for f, h in FILES.items()):
        print("already there and intact:", d)
        return 0
    d.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(URL, timeout=120) as r:
        raw = r.read()
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        for name, digest in FILES.items():
            data = tar.extractfile(f"package/{name}").read()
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
