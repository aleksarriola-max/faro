"""Train faro/heads.npz: small linear heads over multilingual-e5-small. Settings are chosen on data/dev.txt only."""
import json
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from faro import semantic  # noqa: E402
from faro.semantic import HEADS, TAGS, encode, word_matrix  # noqa: E402
from faro.understand import INTENTS  # noqa: E402

t0 = time.time()
rows = [json.loads(x) for x in (ROOT / "data/train.jsonl").read_text().splitlines()]
S, yi, yr, W, yt, seqs = [], [], [], [], [], []
for n, r in enumerate(rows):
    text, g = r["prompt"].split("Email:\n", 1)[1], json.loads(r["completion"])
    sent, words = encode(text)
    S.append(sent), yi.append(INTENTS.index(g["intent"])), yr.append(int(g["medical"]))
    if n % 2 or not words:
        continue
    tags = ["O"] * len(words)
    for kind, v in [("R", g["reporter"])] + [("P", p["name"]) for p in g["people"] if p["name"] != g["reporter"]] + [("L", g["location"])]:
        i = text.find(v) if v else -1
        k = 0
        for j, (_, a, b, _) in enumerate(words):
            if i >= 0 and a >= i and b <= i + len(v) and tags[j] == "O":
                tags[j] = ("B-" if k == 0 else "I-") + kind
                k += 1
    W.append(word_matrix(text, words).astype(np.float16)), yt.extend(TAGS.index(t) for t in tags), seqs.append([TAGS.index(t) for t in tags])
print(f"encoded {len(rows)} messages in {time.time() - t0:.0f} s", flush=True)
S, W, yt = np.stack(S), np.concatenate(W).astype(np.float32), np.array(yt)
dev = [x.split("|", 1) for x in (ROOT / "data/dev.txt").read_text().splitlines() if x and x[0] != "#"]
D = np.stack([encode(t)[0] for _, t in dev])
yd = np.array([INTENTS.index(i) for i, _ in dev])
best = None
for C in (1, 3, 10, 30, 100, 300):
    m = LogisticRegression(C=C, max_iter=4000, class_weight="balanced").fit(S, yi)
    s = (m.predict(D) == yd).mean()
    print(f"intent C={C}: development {s:.3f}", flush=True)
    if best is None or s > best[0]:
        best = s, m
m = best[1]
risk = LogisticRegression(C=10, max_iter=4000, class_weight="balanced").fit(S, yr)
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
np.savez_compressed(HEADS, intent_w=m.coef_.T.astype(np.float16), intent_b=m.intercept_.astype(np.float32), risk_w=risk.coef_.T.astype(np.float16), risk_b=risk.intercept_.astype(np.float32),
                    tag_w=tag.coef_.T.astype(np.float16), tag_b=(tag.intercept_ - 0.5 * prior).astype(np.float32), trans=(0.5 * trans).astype(np.float32),
                    start=np.where([t[0] == "I" for t in TAGS], -99, 0.5 * np.log(start / start.sum())).astype(np.float32))
print(f"wrote {HEADS.name}, {HEADS.stat().st_size // 1024} KB, {time.time() - t0:.0f} s")
