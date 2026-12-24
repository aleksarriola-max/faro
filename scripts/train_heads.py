"""Write faro/heads.npz after scripts/finetune.py merge:

  python scripts/train_heads.py model/tuned/sentence_heads.npz      with that ONNX file already in place (FARO_E5_DIR)

The voters bring their own answers for what the message wants, danger and death. Here we only learn to mark names and places, word by word,
over the untouched copy of the language model, from our synthetic messages and scripts/place_lessons.py.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from faro.semantic import HEADS, TAGS, encode, word_matrix  # noqa: E402
from place_lessons import make  # noqa: E402

t0 = time.time()
rows = [json.loads(x) for x in (ROOT / "data/train.jsonl").read_text().splitlines()]
W, yt, seqs = [], [], []
lessons = []
for r in rows[::2]:
    text, g = r["prompt"].split("Email:\n", 1)[1], json.loads(r["completion"])
    found = {"R": [], "P": [], "L": []}
    for kind, v in [("R", g["reporter"])] + [("P", p["name"]) for p in g["people"] if p["name"] != g["reporter"]] + [("L", g["location"])]:
        i = text.find(v) if v else -1
        if i >= 0:
            found[kind].append((i, i + len(v)))
    lessons.append((text, found))
for text, found in lessons + make(int(sys.argv[2]) if len(sys.argv) > 2 else 6000):
    _, words = encode(text)
    if not words:
        continue
    tags = ["O"] * len(words)
    for kind, places in found.items():
        for x, y in places:
            k = 0
            for j, (_, a, b, _) in enumerate(words):
                if a >= x and b <= y and tags[j] == "O":
                    tags[j] = ("B-" if k == 0 else "I-") + kind
                    k += 1
    W.append(word_matrix(text, words).astype(np.float16)), yt.extend(TAGS.index(t) for t in tags), seqs.append([TAGS.index(t) for t in tags])
print(f"read {len(seqs)} messages in {time.time() - t0:.0f} s", flush=True)
W, yt = np.concatenate(W).astype(np.float32), np.array(yt)
tag = LogisticRegression(C=1, max_iter=300).fit(W, yt)
trans, start = np.ones((7, 7)), np.ones(7)
for q in seqs:
    start[q[0]] += 1
    for a, b in zip(q, q[1:]):
        trans[a, b] += 1
trans = np.log(trans / trans.sum(1, keepdims=True))
for b, t in enumerate(TAGS):
    if t[0] == "I":
        start_ok = [a for a, u in enumerate(TAGS) if u[2:] == t[2:]]
        trans[[a for a in range(7) if a not in start_ok], b] = -99
prior = np.log(np.bincount(yt, minlength=7) / len(yt))
sentence = dict(np.load(sys.argv[1]))
np.savez_compressed(HEADS, **{k: v.astype(np.float16 if k[-1] == "w" else np.float32) for k, v in sentence.items()},
                    tag_w=tag.coef_.T.astype(np.float16), tag_b=(tag.intercept_ - 0.5 * prior).astype(np.float32), trans=(0.5 * trans).astype(np.float32),
                    start=np.where([t[0] == "I" for t in TAGS], -99, 0.5 * np.log(start / start.sum())).astype(np.float32))
print(f"wrote {HEADS.name}, {HEADS.stat().st_size // 1024} KB, {time.time() - t0:.0f} s")
