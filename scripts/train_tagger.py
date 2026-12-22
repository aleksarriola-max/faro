"""Train faro/tagger.json.gz on data/train.jsonl; pick the number of passes on data/dev.txt with data/dev_entities.txt."""
import gzip
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from faro import tagger  # noqa: E402
from faro.tagger import PATH, TAGS, allowed, features, prepare, tokens  # noqa: E402
from faro.understand import fold, read_offline  # noqa: E402

rnd = random.Random(5)


def example(row):
    text, g = row["prompt"].split("Email:\n", 1)[1], json.loads(row["completion"])
    toks = tokens(text)
    tags = ["O"] * len(toks)
    values = [("R", g["reporter"])] + [("P", p["name"]) for p in g["people"] if p["name"] != g["reporter"]] + [("L", g["location"])]
    for kind, v in values:
        if not v:
            continue
        i = text.find(v)
        inside = [k for k, (_, a, b) in enumerate(toks) if a >= i and b <= i + len(v)] if i >= 0 else []
        for n, k in enumerate(inside):
            if tags[k] == "O":
                tags[k] = ("B-" if n == 0 else "I-") + kind
    return toks, tags


def dev_score():
    texts = [x.split("|", 1)[1] for x in (ROOT / "data/dev.txt").read_text().splitlines() if x and x[0] != "#"]
    gold = [x.split("|") for x in (ROOT / "data/dev_entities.txt").read_text().splitlines()[1:]]
    assert len(texts) == len(gold), (len(texts), len(gold))
    c = {k: [0, 0, 0] for k in ("person", "place", "reporter")}
    for t, (ppl, loc, rep) in zip(texts, gold):
        u = read_offline(t)
        for k, want, got in (("person", {fold(p.split(":")[0]) for p in ppl.split(";") if p.split(":")[0]}, {fold(p["name"]) for p in u.people if p["name"]}),
                             ("place", {fold(loc)} - {""}, {fold(u.location or "")} - {""}), ("reporter", {fold(rep)} - {""}, {fold(u.reporter or "")} - {""})):
            c[k][0] += len(want & got); c[k][1] += len(got - want); c[k][2] += len(want - got)
    return {k: round(2 * a / max(1, 2 * a + b + d), 3) for k, (a, b, d) in c.items()}


data = [example(json.loads(x)) for x in (ROOT / "data/train.jsonl").read_text().splitlines()]
data = [(t, g, prepare(t)) for t, g in data if t]
W, S, step = defaultdict(lambda: [0.0] * len(TAGS)), defaultdict(lambda: [0.0] * len(TAGS)), 1
best = None
for epoch in range(1, 9):
    rnd.shuffle(data)
    wrong = 0
    for toks, gold, prep in data:
        prev = prev2 = "<"
        for i, g in enumerate(gold):
            fs = features(i, *prep, prev, prev2)
            score = [0.0] * len(TAGS)
            for f in fs:
                if f in W:
                    for t, v in enumerate(W[f]):
                        score[t] += v
            guess = max((t for t in range(len(TAGS)) if allowed(TAGS[t], prev)), key=lambda t: score[t])
            truth = TAGS.index(g)
            if guess != truth:
                wrong += 1
                for f in fs:
                    W[f][truth] += 1; S[f][truth] += step
                    W[f][guess] -= 1; S[f][guess] -= step
            step += 1
            prev2, prev = prev, g if rnd.random() < 0.8 else TAGS[guess] if allowed(TAGS[guess], prev) else g
    avg = {}
    for f, row in W.items():
        r = [(t, round(v - S[f][t] / step, 2)) for t, v in enumerate(row)]
        r = [(t, v) for t, v in r if abs(v) >= 0.15]
        if r:
            avg[f] = r
    tagger._weights = avg
    d = dev_score()
    total = sum(d.values())
    print(f"pass {epoch}: {wrong} corrections, {len(avg)} features, development F1 {d}", flush=True)
    if best is None or total > best[0]:
        best = total, avg
PATH.write_bytes(gzip.compress(json.dumps(best[1], ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0))
print("wrote", PATH.name, PATH.stat().st_size // 1024, "KB")
