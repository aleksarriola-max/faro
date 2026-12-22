"""Cheap check before spending Adaption credits: can anything learn intent from the synthetic training set?

Trains a small word and character classifier on train.jsonl and scores it on the hand-written benchmark.
"""
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline, make_union

D = Path(__file__).resolve().parent.parent / "data"
train = [json.loads(x) for x in (D / "train.jsonl").read_text().splitlines()]
bench = [json.loads(x) for x in (D / "benchmark.jsonl").read_text().splitlines()]
x = [r["prompt"].split("Email:\n", 1)[1] for r in train]
y = [json.loads(r["completion"])["intent"] for r in train]
clf = make_pipeline(make_union(TfidfVectorizer(strip_accents="unicode"), TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), strip_accents="unicode")),
                    LogisticRegression(C=10, max_iter=2000, class_weight="balanced"))
clf.fit(x, y)
ok = sum(clf.predict([b["text"]])[0] == b["gold"]["intent"] for b in bench)
print(f"small classifier trained on the synthetic set: {ok}/{len(bench)} = {ok / len(bench):.3f} intent accuracy on the benchmark")
