"""Real Spanish, Portuguese and French: what people posted during six disasters (CrisisLexT26; Olteanu, Vieweg and Castillo 2015; MIT).

  git clone https://github.com/sajao/CrisisLex
  python scripts/tweets_test.py ../CrisisLex [--save]

They are not letters to FARO: most are news and comments, so this mainly asks if noise climbs to the top of the list and if a death goes past.
Labels: data/tweets_test_labels.txt, given before running the reader. Only totals are printed. The texts are not in this repository.
"""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from faro import guide  # noqa: E402
from faro.agent import Agent  # noqa: E402
from faro.understand import read_offline  # noqa: E402

KIND = {"A": ("safe",), "H": ("help", "medical"), "S": ("search",), "O": ("offer",), "X": ("other",)}


def clean(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"^RT @\w+:? ?|https?:\S*", "", t)).strip()


def main():
    label = dict(x.split() for x in (ROOT / "data/tweets_test_labels.txt").read_text().splitlines() if x and x[0] != "#")
    n = Counter()
    for f in sorted((Path(sys.argv[1]) / "data/CrisisLexT26").glob("*/*labeled.csv")):
        for r in csv.DictReader(open(f, encoding="utf-8", errors="replace"), skipinitialspace=True):
            code = label.pop(r["Tweet ID"], None)
            if not code:
                continue
            text = clean(r[next(k for k in r if k.strip() == "Tweet Text")])
            u = read_offline(text)
            lane = "first" if u.medical or guide.peril(text, u.intent) else "maybe" if u.doubt else "rest"
            held = Agent._mentions_death(text, u.intent)
            n["messages"] += 1
            if "+" in code:
                n["someone hurt or trapped now"] += 1
                n["- marked"] += lane != "rest"
            if "D" in code:
                n["say that people died"] += 1
                n["- held for a person"] += held
            if not set(code) & set("+D~"):
                n["nobody hurt, nobody dead"] += 1
                n["- sent to the top by mistake"] += lane == "first"
                n["- marked maybe"] += lane == "maybe"
                n["- held as a death by mistake"] += held
            if code[0] != "?" and "D" not in code:
                n["with an intent"] += 1
                n["- understood"] += u.intent in KIND[code[0]]
                if code[0] != "X":
                    n["someone who writes for a reason: safe, needs, looks for, offers"] += 1
                    n["-- understood"] += u.intent in KIND[code[0]]
    print(json.dumps(n, indent=1))
    if "--save" in sys.argv:
        (ROOT / "docs/tweets.json").write_text(json.dumps(n, indent=1) + "\n")


if __name__ == "__main__":
    main()
