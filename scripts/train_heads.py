"""Train faro/heads.npz: small linear heads over multilingual-e5-small.

  python scripts/train_heads.py ../disaster_response_messages

The folder holds real messages from real disasters (Robert Munro, CC BY 4.0, personal data already removed by the author; see scripts/real_test.py).
We learn from its training split and keep none of the messages: only the weights are in this repository. Without the folder, only our synthetic
messages are used. Settings for names and places are chosen on data/dev.txt; how much the real messages count, on our labels in data/real_labels.txt.

  FARO_E5_DIR=model/tuned python scripts/train_heads.py --tuned model/tuned     after scripts/finetune.py final: that file already brings its own
                                                                               answers for intent, danger and death; only names and places are learned here
"""
import csv
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from faro import semantic  # noqa: E402
from faro.semantic import HEADS, TAGS, encode, word_matrix  # noqa: E402
from faro.understand import DEATH, INTENTS, MEDICAL, OFFER, SEARCH, fold  # noqa: E402

HURT = re.compile(MEDICAL.pattern + r"|\bsick|\bill\b|medic|medec|disease|hospital|infect|pneumon|diarr|first aid|health|clinic|rub+l|debris|rescue|buried|trapped|hurt|pain")


def with_real_messages(folder: Path, S, yi, yr):
    """Our own labels count 10, the volunteers' labels 0.3 because they were given in a hurry and for another purpose, a synthetic message 1."""
    own = dict(x.split() for x in (ROOT / "data/real_labels.txt").read_text().splitlines() if x and x[0] != "#")
    kind = {"H": "help", "M": "medical", "S": "search", "O": "offer", "X": "other"}
    a, b = ([], [], []), ([], [], [])  # vectors, answers and weights for the intent and for the danger
    rows = [r for part in ("training", "validation") for r in csv.DictReader(open(folder / f"disaster_response_{part}.csv", encoding="utf-8-sig")) if part == "training" or r["id"] in own]
    for r in rows:
        if r["genre"] != "direct" or not r["message"].strip():
            continue
        v, t, mine = encode(r["message"])[0], fold(r["message"]), own.get(r["id"])
        crowd = "1" in (r["medical_help"], r["medical_products"], r["search_and_rescue"])
        intent = kind.get(mine[0]) if mine else None if SEARCH.search(t) else "help" if r["request"] == "1" else "other" if r["related"] == "0" and not OFFER.search(t) else None
        hurt = "+" in mine if mine else crowd if crowd == bool(HURT.search(t)) else None  # volunteers and words must agree
        for part, answer in ((a, None if intent is None else INTENTS.index(intent)), (b, hurt)):
            x, y, w = part
            if answer is not None:
                x.append(v), y.append(int(answer)), w.append(10 if mine else 0.3)
    lessons = (ROOT / "data/figurative.txt").read_text().splitlines()
    for line in (ROOT / "data/tricky.txt").read_text().splitlines():  # parts that were already opened teach; the last one stays sealed
        if line[:2] in ("A|", "B|", "C|"):
            _, danger, death, right, text = line.split("|", 4)
            lessons.append(f"{right if ',' not in right else '-'}|{'+' if danger == 'up' else '-'}|{text}")
    for line in lessons:  # sayings, jokes and danger said by halves
        if line and line[0] != "#":
            intent, hurt, text = line.split("|", 2)
            v = encode(text)[0]
            if intent != "-":
                a[0].append(v), a[1].append(INTENTS.index(intent)), a[2].append(3)
            b[0].append(v), b[1].append(int(hurt == "+")), b[2].append(6)
    out = []
    for (x, y, w), old, balance in ((a, yi, len(yi) / (6 * np.bincount(yi))[yi]), (b, yr, np.ones(len(yr)))):
        X, Y, weight = np.vstack([S, *x]), np.concatenate([old, y]).astype(int), np.concatenate([balance, w])
        if old is yr:
            weight[:len(old)] *= 0.3  # for the danger, real people teach more than our own sentences
            weight *= len(Y) / (2 * np.bincount(Y))[Y]
        out.append(LogisticRegression(C=1 if old is yr else 3, max_iter=4000).fit(X, Y, sample_weight=weight))
    print(f"with {len(a[1])} real messages for the intent and {len(b[1])} for the danger", flush=True)
    return out


def death_head(folder: Path | None, S):
    """A death told in other words. Rules know the usual ones; this knows the meaning."""
    x, y, w = [], [], []
    for line in (ROOT / "data/deaths.txt").read_text().splitlines():
        if line[:2] in ("0|", "1|"):
            x.append(encode(line[2:])[0]), y.append(int(line[0])), w.append(3)
    for name in ("tricky.txt", "figurative.txt"):
        for line in (ROOT / "data" / name).read_text().splitlines():
            if name == "tricky.txt" and line[:2] in ("A|", "B|", "C|"):
                _, _, death, _, text = line.split("|", 4)
                x.append(encode(text)[0]), y.append(int(death == "yes")), w.append(3)
            elif name == "figurative.txt" and line[:1] not in ("#", ""):
                x.append(encode(line.split("|", 2)[2])[0]), y.append(0), w.append(3)
    own = dict(l.split() for l in (ROOT / "data/real_labels.txt").read_text().splitlines() if l and l[0] != "#")
    if folder:
        for r in csv.DictReader(open(folder / "disaster_response_training.csv", encoding="utf-8-sig")):
            if r["genre"] == "direct" and r["message"].strip() and (r["id"] in own or r["death"] == "0"):
                if r["id"] not in own and hash(int(r["id"])) % 3:
                    continue
                dead = "D" in own.get(r["id"], "") or (r["death"] == "1" and bool(DEATH.search(fold(r["message"]))))
                x.append(encode(r["message"])[0]), y.append(int(dead)), w.append(1)
    X, Y = np.vstack([S[::4], *x]), np.concatenate([np.zeros(len(S[::4]), int), y])
    weight = np.concatenate([np.full(len(S[::4]), 0.3), w]) * (len(Y) / (2 * np.bincount(Y)))[Y]
    fold5 = np.arange(len(Y)) % 5
    guess = np.zeros(len(Y))
    for k in range(5):
        guess[fold5 == k] = LogisticRegression(C=3, max_iter=4000).fit(X[fold5 != k], Y[fold5 != k], sample_weight=weight[fold5 != k]).predict_proba(X[fold5 == k])[:, 1]
    own_part = slice(len(S[::4]), len(S[::4]) + sum(1 for q in w if q == 3))
    for t in (0.5, 0.7, 0.8, 0.9):
        print(f"death, cross-validated at {t}: written {int(((guess >= t) & (Y == 1))[own_part].sum())} of {int(Y[own_part].sum())}, false {int(((guess >= t) & (Y == 0))[own_part].sum())}; all false {int(((guess >= t) & (Y == 0)).sum())} of {int((Y == 0).sum())}", flush=True)
    return LogisticRegression(C=3, max_iter=4000).fit(X, Y, sample_weight=weight)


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
tuned = Path(sys.argv[2]) if sys.argv[1:2] == ["--tuned"] else None
dev = [x.split("|", 1) for x in (ROOT / "data/dev.txt").read_text().splitlines() if x and x[0] != "#"]
D = np.stack([encode(t)[0] for _, t in dev])
yd = np.array([INTENTS.index(i) for i, _ in dev])
best = None
for C in (1,) if tuned else (1, 3, 10, 30, 100, 300):
    m = LogisticRegression(C=C, max_iter=4000, class_weight="balanced").fit(S, yi)
    s = (m.predict(D) == yd).mean()
    print(f"intent C={C}: development {s:.3f}", flush=True)
    if best is None or s > best[0]:
        best = s, m
m = best[1]
risk = LogisticRegression(C=10, max_iter=4000, class_weight="balanced").fit(S, yr)
if len(sys.argv) > 1 and not tuned:
    m, risk = with_real_messages(Path(sys.argv[1]), S, np.array(yi), np.array(yr))
death = None if tuned else death_head(Path(sys.argv[1]) if len(sys.argv) > 1 else None, S)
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
sentence = dict(np.load(tuned / "sentence_heads.npz")) if tuned else {f"{n}_{k}": v for n, x in (("intent", m), ("risk", risk), ("death", death)) for k, v in (("w", x.coef_.T), ("b", x.intercept_))}
np.savez_compressed(HEADS, **{k: v.astype(np.float16 if k[-1] == "w" else np.float32) for k, v in sentence.items()},
                    tag_w=tag.coef_.T.astype(np.float16), tag_b=(tag.intercept_ - 0.5 * prior).astype(np.float32), trans=(0.5 * trans).astype(np.float32),
                    start=np.where([t[0] == "I" for t in TAGS], -99, 0.5 * np.log(start / start.sum())).astype(np.float32))
print(f"wrote {HEADS.name}, {HEADS.stat().st_size // 1024} KB, {time.time() - t0:.0f} s")
