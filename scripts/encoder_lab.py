"""Would a stronger language model under our heads read people better? Chosen without touching any exam.

  python scripts/encoder_lab.py REAL_FOLDER MODEL [PREFIX]

Five-fold cross-validation on our own 1,085 labels of real messages and on the opened double meanings (parts A, B and C).
Each message is judged by heads that never saw it, nor any copy of it. Part D and data/real_test_labels.txt are not read here.
"""
import csv
import json
import random
import sys
import time
import zlib
from pathlib import Path

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from transformers import AutoModel, AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from faro.understand import INTENTS, fold  # noqa: E402

KIND = {"H": "help", "M": "medical", "S": "search", "O": "offer", "X": "other", "A": "safe"}
SAME = {"medical": "help"}  # both go to the team


def load(folder):
    """(text, intent or None, hurt or None, death or None, weight, group)"""
    rows = []
    synthetic = [json.loads(x) for x in (ROOT / "data/train.jsonl").read_text().splitlines()]
    random.Random(3).shuffle(synthetic)
    for r in synthetic[:3000]:
        g = json.loads(r["completion"])
        rows.append((r["prompt"].split("Email:\n", 1)[1], g["intent"], g["medical"], False, 1, "synthetic"))
    for x in (ROOT / "data/figurative.txt").read_text().splitlines():
        if x and x[0] != "#":
            i, h, t = x.split("|", 2)
            rows.append((t, i, h == "+", False, 4, "saying"))
    for x in (ROOT / "data/deaths.txt").read_text().splitlines():
        if x[:2] in ("0|", "1|"):
            rows.append((x[2:], None, None, x[0] == "1", 4, "saying"))
    for x in (ROOT / "data/tricky.txt").read_text().splitlines():
        if x[:2] in ("A|", "B|", "C|"):
            _, danger, death, right, t = x.split("|", 4)
            rows.append((t, None if "," in right or death == "yes" else right, danger == "up", death == "yes", 6, "tricky"))
    own = dict(x.split() for x in (ROOT / "data/real_labels.txt").read_text().splitlines() if x and x[0] != "#")
    weak = []
    for part in ("training", "validation"):
        for r in csv.DictReader(open(folder / f"disaster_response_{part}.csv", encoding="utf-8-sig")):
            t, c = " ".join(r["message"].split()), own.pop(r["id"], None)
            if c:
                rows.append((t, KIND.get(c[0]), "+" in c, "D" in c, 10, "real"))
            elif part == "training" and r["genre"] == "direct" and t:
                crowd = "1" in (r["medical_help"], r["search_and_rescue"])
                weak.append((t, "help" if r["request"] == "1" else "other" if r["related"] == "0" else None, crowd, r["death"] == "1", 0.3, "crowd"))
    random.Random(4).shuffle(weak)
    return rows + weak[:3000]


def vectors(texts, name, prefix):
    tok, net = AutoTokenizer.from_pretrained(name), AutoModel.from_pretrained(name).eval()
    order, out = sorted(range(len(texts)), key=lambda i: len(texts[i])), [None] * len(texts)
    with torch.inference_mode():
        for k in range(0, len(order), 32):
            part = order[k:k + 32]
            e = tok([prefix + texts[i] for i in part], padding=True, truncation=True, max_length=192, return_tensors="pt")
            h, m = net(**e).last_hidden_state, e["attention_mask"].unsqueeze(-1)
            for i, v in zip(part, torch.nn.functional.normalize((h * m).sum(1) / m.sum(1), dim=-1).float().numpy()):
                out[i] = v
    return np.stack(out)


def main():
    folder, name, prefix = Path(sys.argv[1]), sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else ""
    rows, t0 = load(folder), time.time()
    X = vectors([r[0] for r in rows], name, prefix)
    speed = (time.time() - t0) / len(rows)
    part = np.array([zlib.crc32(fold(r[0]).encode()) % 5 for r in rows])  # copies fall together
    group, w = np.array([r[5] for r in rows]), np.array([r[4] for r in rows], float)
    best = {}
    for C in (1, 3, 10, 30):
        res = {}
        for head, col in (("intent", 1), ("hurt", 2), ("death", 3)):
            known = np.array([r[col] is not None for r in rows])
            y = np.array([(INTENTS.index(r[1]) if col == 1 else int(r[col])) if r[col] is not None else -1 for r in rows])
            p = np.zeros((len(rows), len(INTENTS) if col == 1 else 2))
            for k in range(5):
                tr, te = known & (part != k), part == k
                m = LogisticRegression(C=C, max_iter=3000, class_weight="balanced").fit(X[tr], y[tr], sample_weight=w[tr])
                p[np.ix_(te, m.classes_)] = m.predict_proba(X[te])
            for g in ("real", "tricky"):
                at = known & (group == g)
                if col == 1:
                    say = [SAME.get(INTENTS[i], INTENTS[i]) for i in p[at].argmax(1)]
                    res[f"{g} intent"] = round(100 * np.mean([a == SAME.get(INTENTS[b], INTENTS[b]) for a, b in zip(say, y[at])]), 1)
                else:
                    s, truth = p[at][:, 1], y[at] == 1
                    res[f"{g} {head} AP"] = round(100 * average_precision_score(truth, s), 1)
                    top = np.argsort(-s)[: int(round((0.2 if g == "real" else 0.45) * len(s)))] if head == "hurt" else None
                    if top is not None:
                        res[f"{g} hurt found reading the first {20 if g == 'real' else 45}%"] = f"{int(truth[top].sum())} of {int(truth.sum())}"
        best[C] = res
    print(json.dumps({"model": name, "size": X.shape[1], "ms per message, in batches": round(1000 * speed, 1), "messages": {g: int((group == g).sum()) for g in set(group)}, "by C": best}, indent=1))


main()
