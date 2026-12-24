"""Write faro/heads.npz after scripts/finetune.py merge:

  python scripts/train_heads.py model/tuned/sentence_heads.npz ../disaster_response_messages     needs torch; the ONNX file already in place (FARO_E5_DIR)

The voters bring their own answers for what the message wants, danger and death. Here three small copies of scripts/train_tags.py learn to mark names
and places, word by word, over the untouched copy of the language model. Their lessons: our synthetic messages, scripts/place_lessons.py, and 4,000 real
messages of the training split (Robert Munro, CC BY 4.0) marked by FARO itself, rules included. The messages are not kept here.
"""
import csv
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from faro.semantic import HEADS, TAGS, encode, shape  # noqa: E402
from faro.understand import fold, read_offline  # noqa: E402
from place_lessons import make  # noqa: E402
from train_tags import train  # noqa: E402


def lesson(text, found, weight):
    _, words = encode(text)
    if not words:
        return []
    tags = ["O"] * len(words)
    for kind, places in found.items():
        for x, y in places:
            k = 0
            for j, (_, a, b, _) in enumerate(words):
                if a >= x and b <= y and tags[j] == "O":
                    tags[j] = ("B-" if k == 0 else "I-") + kind
                    k += 1
    return [(np.stack([w[3] for w in words]).astype(np.float16), np.array([shape(text, words, i) for i in range(len(words))], np.float16), [TAGS.index(t) for t in tags], weight)]


def at(text, value):
    i = text.find(value) if value else -1
    return [(i, i + len(value))] if i >= 0 else []


def ours():
    for r in list(map(json.loads, (ROOT / "data/train.jsonl").read_text().splitlines()))[::2]:
        text, g = r["prompt"].split("Email:\n", 1)[1], json.loads(r["completion"])
        yield text, {"R": at(text, g["reporter"]), "P": [s for p in g["people"] if p["name"] != g["reporter"] for s in at(text, p["name"])], "L": at(text, g["location"])}


def real(folder: Path):
    read = lambda part: [" ".join(r["message"].split()) for r in csv.DictReader(open(folder / f"disaster_response_{part}.csv", encoding="utf-8-sig")) if r["genre"] == "direct"]  # noqa: E731
    exams = {fold(t) for part in ("test", "validation") for t in read(part)}
    rows = [t for t in dict.fromkeys(read("training")) if 3 < len(t.split()) < 50 and fold(t) not in exams]
    random.Random(9).shuffle(rows)
    for text in rows[:4000]:
        u = read_offline(text)
        yield text, {"L": at(text, u.location), "R": at(text, u.reporter), "P": [s for p in u.people if p["name"] != u.reporter for s in at(text, p["name"])]}


t0 = time.time()
data = [x for rows, weight in ((ours(), 1.0), (make(12000), 1.0), (real(Path(sys.argv[2])), 0.7)) for text, found in rows for x in lesson(text, found, weight)]
print(f"read {len(data)} messages in {time.time() - t0:.0f} s", flush=True)
copies = [train(data, seed=k, epochs=6) for k in range(3)]
trans = np.zeros((7, 7), np.float32)
for b, t in enumerate(TAGS):  # the inside of a name only follows a name
    if t[0] == "I":
        trans[[a for a, u in enumerate(TAGS) if u[2:] != t[2:]], b] = -99
np.savez_compressed(HEADS, **{k: v.astype(np.float16 if k[-1] == "w" else np.float32) for k, v in np.load(sys.argv[1]).items()},
                    **{k: np.stack([c[k] for c in copies]).astype(np.float16) for k in copies[0]}, trans=trans, start=np.where([t[0] == "I" for t in TAGS], -99, 0).astype(np.float32))
print(f"wrote {HEADS.name}, {HEADS.stat().st_size // 1024} KB, {time.time() - t0:.0f} s")
