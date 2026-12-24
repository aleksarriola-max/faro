"""Four gaps we found on December 23 and the exams that say if they are closed. Only totals; nobody reads the misses.

  python scripts/gap_test.py --posts CRISISLEX_FOLDER --ud UNIVERSAL_DEPENDENCIES_FOLDER [--save]

Deaths: posts of CrisisLexT26 (MIT). Places: data/places_test.txt (its misses were read at the end) and data/not_there_test.txt and data/not_there_test2.txt, written by us. Language: up to 500 short sentences for each language from the
test files of Universal Dependencies (several free licences; https://github.com/UniversalDependencies), which nobody here wrote.
"""
import argparse
import csv
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from faro.agent import Agent  # noqa: E402
from faro.understand import detect_language, fold, read_offline  # noqa: E402
from tweets_test import clean  # noqa: E402

BOOKS = {"en": ["English-EWT"], "es": ["Spanish-GSD", "Spanish-AnCora"], "pt": ["Portuguese-GSD", "Portuguese-DANTEStocks"], "fr": ["French-GSD", "French-ParisStories"]}


def words(v):
    return re.sub(r"^(?:la|el|las|los|the|a|o|as|os|le|les|l|chez) ", "", " ".join(re.findall(r"\w+", fold(v or ""))))


def deaths(folder: Path) -> dict:
    label = dict(x.split() for x in (ROOT / "data/deaths_test_labels.txt").read_text().splitlines() if x[0] != "#")
    n = Counter()
    for f in sorted((folder / "data/CrisisLexT26").glob("*/*labeled.csv")):
        for r in csv.DictReader(open(f, encoding="utf-8", errors="replace"), skipinitialspace=True):
            code = label.pop(r["Tweet ID"], "~")
            if code == "~":
                continue
            text = clean(r[next(k for k in r if k.strip() == "Tweet Text")])
            held = Agent._mentions_death(text, read_offline(text).intent)
            n["say that someone died" if code == "D" else "do not"] += 1
            n["held" if code == "D" else "held by mistake"] += held
    return dict(n)


def places(name: str) -> dict:
    n = Counter()
    for x in (ROOT / "data" / name).read_text().splitlines():
        if x[0] == "#":
            continue
        lang, want, text = x.split("|", 2)
        u = read_offline(text)
        got = words(u.location)
        n["messages"] += 1
        n["language right"] += detect_language(text) == lang
        n["with a place" if want else "with no place to save"] += 1
        if want:
            n["exact"] += got == words(want)
            n["another place"] += bool(got) and got != words(want)
            n["none found"] += not got
        else:
            n["a place saved by mistake"] += bool(got)
            n["of them, where a family could be sent"] += bool(got) and u.intent == "safe"
    tp, bad = n["exact"], n["another place"]
    n["F1"] = round(2 * tp / (2 * tp + bad + n["a place saved by mistake"] + n["with a place"] - tp), 3)
    return dict(n)


def sentences(folder: Path, lang: str, part: str = "test") -> list[str]:
    out = [x[9:].strip() for b in BOOKS[lang] for f in sorted((folder / f"UD_{b}").glob(f"*{part}.conllu")) for x in f.read_text().splitlines() if x.startswith("# text = ")]
    out = sorted({x for x in out if 3 <= len(re.findall(r"[^\W\d_]{2,}", x)) <= 12})
    random.Random(3).shuffle(out)
    return out[:500]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--posts", type=Path)
    ap.add_argument("--ud", type=Path)
    ap.add_argument("--save", action="store_true")
    a = ap.parse_args()
    out = {"places": places("places_test.txt"), "not there": places("not_there_test.txt"), "not there, second": places("not_there_test2.txt")}
    if a.posts:
        out["deaths"] = deaths(a.posts)
    if a.ud:
        out["language"] = {k: {"sentences": len(x), "right": sum(detect_language(t) == k for t in x)} for k in BOOKS for x in [sentences(a.ud, k)]}
    print(json.dumps(out, indent=1))
    if a.save:
        (ROOT / "docs/gaps.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
