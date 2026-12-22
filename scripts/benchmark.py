"""Score a reader on the 200-message benchmark and write docs/benchmark-<name>.json.

  python scripts/benchmark.py                 rules only
  python scripts/benchmark.py --builtin       the reader FARO ships with
  python scripts/benchmark.py --model NAME    the model at FARO_MODEL_URL, without the rules helping
  python scripts/benchmark.py --full NAME     the whole system as deployed (model + safety net + fallback)
"""
import argparse
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from faro.understand import INTENTS, Understander, Understanding, by_rules, fold, read_offline  # noqa: E402


def words(v):
    return " ".join(re.findall(r"\w+", fold(str(v or ""))))


def f1(tp, fp, fn):
    return round(2 * tp / (2 * tp + fp + fn), 3) if tp + fp + fn else None


def score(read, rows):
    hit, total, confusion = Counter(), Counter(), Counter()
    ex, med, wrong, seconds, broken = defaultdict(lambda: [0, 0, 0]), [0, 0, 0], [], [], 0
    for r in rows:
        g, t0 = r["gold"], time.time()
        try:
            u = read(r["text"])
        except Exception:
            u, broken = Understanding(intent="invalid"), broken + 1
        seconds.append(time.time() - t0)
        total[g["intent"]] += 1
        confusion[(g["intent"], u.intent)] += 1
        if u.intent == g["intent"]:
            hit[g["intent"]] += 1
        else:
            wrong.append({"id": r["id"], "text": r["text"], "expected": g["intent"], "got": u.intent})
        med[0] += g["medical"] and u.medical
        med[1] += u.medical and not g["medical"]
        med[2] += g["medical"] and not u.medical
        fields = {
            "person name": ({words(p["name"]) for p in g["people"] if p["name"]}, {words(p["name"]) for p in u.people if p["name"]}),
            "age": ({p["age"] for p in g["people"] if p["age"] is not None}, {p["age"] for p in u.people if p["age"] is not None}),
            **{k: ({words(g[k])} - {""}, {words(getattr(u, k))} - {""}) for k in ("reporter", "location", "contact")},
        }
        for k, (want, got) in fields.items():
            ex[k][0] += len(want & got)
            ex[k][1] += len(got - want)
            ex[k][2] += len(want - got)
    n = len(rows)
    return {
        "messages": n, "intent_accuracy": round(sum(hit.values()) / n, 3),
        "intent_recall": {i: f"{hit[i]}/{total[i]}" for i in INTENTS},
        "medical_recall": f"{med[0]}/{med[0] + med[2]}", "medical_false_alarms": med[1],
        "extraction_f1_exact": {k: f1(*v) for k, v in ex.items()}, "invalid_outputs": broken,
        "seconds_per_message": round(sum(seconds) / n, 3),
        "confusions": {f"{a} read as {b}": c for (a, b), c in confusion.most_common() if a != b}, "errors": wrong,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--full")
    ap.add_argument("--builtin", action="store_true", help="the reader FARO ships with: open multilingual model plus our heads")
    ap.add_argument("--small", action="store_true", help="the fallback when the language model file is missing")
    a = ap.parse_args()
    if a.small:
        os.environ["FARO_E5_DIR"] = "/none"
    rows = [json.loads(x) for x in (ROOT / "data/benchmark.jsonl").read_text().splitlines()]
    from faro import semantic
    if a.builtin and not semantic.ready():
        sys.exit("Get the language model first: python -m faro.get_model  (or use --small)")
    name = a.model or a.full or ("multilingual reader" if a.builtin else "small reader" if a.small else "rules")
    reader = read_offline if a.builtin or a.small else by_rules
    if a.model or a.full:
        u = Understander(os.environ["FARO_MODEL_URL"], name, os.getenv("FARO_MODEL_KEY", ""))
        reader = u.ask_model if a.model else u
    out = {"reader": name + (" (full system)" if a.full else ""), "date": time.strftime("%Y-%m-%d"), **score(reader, rows)}
    slug = re.sub(r"\W+", "-", name).strip("-").lower() + ("-full" if a.full else "")
    (ROOT / "docs" / f"benchmark-{slug}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "errors"}, ensure_ascii=False, indent=1))
