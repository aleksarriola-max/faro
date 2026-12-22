"""Train the backup classifier on data/train.jsonl, choose its strength on data/dev.txt, write faro/reader.bin. Needs scikit-learn."""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from faro.local_reader import BITS, PATH, features  # noqa: E402
from faro.understand import INTENTS  # noqa: E402


def matrix(texts):
    r, c, v = [], [], []
    for i, t in enumerate(texts):
        for k, x in features(t).items():
            r.append(i), c.append(k), v.append(x)
    return csr_matrix((v, (r, c)), shape=(len(texts), 1 << BITS))


train = [json.loads(x) for x in (ROOT / "data/train.jsonl").read_text().splitlines()]
X = matrix([r["prompt"].split("Email:\n", 1)[1] for r in train])
y = [INTENTS.index(json.loads(r["completion"])["intent"]) for r in train]
dev = [x.split("|", 1) for x in (ROOT / "data/dev.txt").read_text().splitlines() if x and x[0] != "#"]
Xd, yd = matrix([t for _, t in dev]), np.array([INTENTS.index(i) for i, _ in dev])
best = None
for C in (0.3, 1, 3, 10, 30):
    m = LogisticRegression(C=C, max_iter=3000, class_weight="balanced").fit(X, y)
    score = (m.predict(Xd) == yd).mean()
    print(f"C={C}: development accuracy {score:.3f}")
    if best is None or score > best[0]:
        best = score, m
m = best[1]
scale = np.abs(m.coef_).max() / 127
table = np.round(m.coef_.T / scale).astype(np.int8)
PATH.write_bytes(struct.pack(f"<{len(INTENTS) + 1}f", scale, *m.intercept_) + table.tobytes())
print(f"wrote {PATH.name}, {PATH.stat().st_size // 1024} KB")
