"""Does FARO find the place in messages that real people wrote? python scripts/real_places.py ../disaster_response_messages [--save]

The answer is right if it names one of the places we marked and adds little else. Labels: data/real_places_labels.txt.
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from faro.understand import fold, read_offline  # noqa: E402

words = lambda v: re.findall(r"\w+", fold(v or ""))  # noqa: E731


def main():
    label = dict(x.split() for x in (ROOT / "data/real_places_labels.txt").read_text().splitlines() if x[0] != "#")
    right = other = none = extra = clean = 0
    for r in csv.DictReader(open(Path(sys.argv[1]) / "disaster_response_validation.csv", encoding="utf-8-sig")):
        code, text = label.pop(r["id"], "~"), " ".join(r["message"].split())
        if code == "~":
            continue
        got = words(read_offline(text).location)
        if code == "-":
            extra += bool(got)
            clean += not got
            continue
        good = [words(text[a:b]) for a, b in (map(int, x.split("-")) for x in code.split(","))]
        named = set().union(*map(set, good))
        ok = any(" ".join(g) in " ".join(got) for g in good) and len([w for w in got if w not in named and len(w) > 3]) <= 3
        right += ok
        other += bool(got) and not ok
        none += not got
    n = {"with a place": right + other + none, "right": right, "another": other, "none found": none, "without a place": extra + clean, "a place saved by mistake": extra,
         "F1": round(2 * right / (2 * right + 2 * other + none + extra), 3)}
    print(json.dumps(n))
    if "--save" in sys.argv:
        (ROOT / "docs/real-places.json").write_text(json.dumps(n) + "\n")


if __name__ == "__main__":
    main()
