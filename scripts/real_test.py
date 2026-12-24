"""Test the reader on real messages that people wrote in real disasters (Haiti 2010, Pakistan 2010, Sandy 2012).

  git clone https://github.com/rmunro/disaster_response_messages
  python scripts/real_test.py ../disaster_response_messages --ours --save      1,030 messages, labelled by us without seeing the answers
  python scripts/real_test.py ../disaster_response_messages --ours --own-words  the same people in their own language, never translated
  python scripts/real_test.py ../disaster_response_messages --split test       all of them, with the labels volunteers gave in 2010

The messages are not ours and are not in this repository: Robert Munro, "Disaster Response Messages", CC BY 4.0, already stripped of
personal data by its author. We publish only totals. Volunteers gave the labels in the middle of the emergency, for another purpose than ours.
Errors may be read only on the training split (--errors FILE). The test split is only for totals.
"""
import argparse
import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from faro import guide, semantic  # noqa: E402
from faro.agent import Agent  # noqa: E402
from faro.understand import by_rules, fold, read_offline  # noqa: E402


def between(k: int, n: int):
    """Wilson 95% interval: how much this share could move with other messages of the same kind."""
    if not n:
        return None
    p, z = k / n, 1.96
    mid, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(100 * (mid - half)), round(100 * (mid + half))]


def ours(folder: Path, read, own_words: bool = False) -> dict:
    """The same questions FARO has to answer, on a random sample. Help and health count as the same intent: both go to the team."""
    label = dict(x.split() for x in (ROOT / "data/real_test_labels.txt").read_text().splitlines() if x and x[0] != "#")
    kind = {"H": "help", "M": "help", "S": "search", "O": "offer", "X": "other"}
    n = Counter()
    for r in csv.DictReader(open(folder / "disaster_response_test.csv", encoding="utf-8-sig")):
        code = label.pop(r["id"], None)  # a few messages come twice in the file
        if not code:
            continue
        text = r["original"] if own_words else r["message"]
        if own_words and (len(text.split()) < 3 or fold(text) == fold(r["message"])):
            continue  # no original kept, or it was already in English
        u, hurt = read(text), "+" in code
        lane = "first" if u.medical or guide.peril(text, u.intent) else "maybe" if u.doubt else "rest"
        n["all"] += 1
        n[lane] += 1
        n["hurt"] += hurt
        n["hurt " + lane] += hurt
        if code[0] == "?":  # labelled only for danger
            continue
        want, got = kind[code[0]], "help" if u.intent == "medical" else u.intent
        n["n"] += 1
        n["right"] += want == got
        n["pleas lost"] += want == "help" and got in ("offer", "other", "safe") and not u.unsure and lane == "rest"
        n["unsure"] += u.unsure
        n["pleas"] += want == "help"
        n["pleas read as an offer"] += want == "help" and got == "offer"
        n["death"] += "D" in code
        n["death held"] += "D" in code and Agent._mentions_death(text, u.intent)
    marked = n["hurt first"] + n["hurt maybe"]
    return {"messages": n["all"], "hurt, sick or trapped": n["hurt"], "marked by FARO": marked, "marked, 95% between": between(marked, n["hurt"]),
            "in danger": n["hurt first"], "maybe hurt": n["hurt maybe"], "not marked, only asked": n["hurt rest"],
            "messages the team reads first": n["first"] + n["maybe"],
            "messages with every label": n["n"], "understood": n["right"], "understood, 95% between": between(n["right"], n["n"]),
            "pleas for help": n["pleas"], "pleas read as an offer": n["pleas read as an offer"], "pleas lost: read as something else, and FARO did not doubt": n["pleas lost"], "messages FARO doubts": n["unsure"], "speak of a death": n["death"], "held for a person": n["death held"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--split", choices=("training", "validation", "test"), default="validation")
    ap.add_argument("--ours", action="store_true")
    ap.add_argument("--rules", action="store_true", help="the plain rules, to compare")
    ap.add_argument("--own-words", action="store_true", help="with --ours: the message as the person wrote it, mostly Haitian Creole and French, not the translation")
    ap.add_argument("--errors", type=Path, help="write the misses to a file; training split only")
    ap.add_argument("--save", action="store_true")
    a = ap.parse_args()
    if a.errors and a.split != "training":
        sys.exit("Errors may be read only on the training split.")
    if not a.rules and not semantic.ready():
        sys.exit("The reader is missing: python -m faro.get_model")
    if a.ours:
        out = ours(a.folder, by_rules if a.rules else read_offline, a.own_words)
        print(json.dumps(out, indent=1))
        if a.save:
            (ROOT / f"docs/real-messages{'-own-words' if a.own_words else ''}{'-rules' if a.rules else ''}.json").write_text(json.dumps(out, indent=1) + "\n")
        return
    rows = [r for r in csv.DictReader(open(a.folder / f"disaster_response_{a.split}.csv", encoding="utf-8-sig")) if r["genre"] == "direct" and r["message"].strip()]
    read = by_rules if a.rules else read_offline
    yes = lambda r, *ks: any(r[k] == "1" for k in ks)  # noqa: E731
    marks = {k: [0, 0, 0] for k in ("hurt, sick or trapped: goes to the top", "looks for someone: read as a search", "speaks of a death: held for a person", "asks for something: read as a request")}
    misses = []
    for r in rows:
        u = read(r["message"])
        top = bool(u.medical or u.intent == "medical" or guide.peril(r["message"], u.intent))
        pairs = zip(marks, ((yes(r, "medical_help", "search_and_rescue"), top), (yes(r, "missing_people"), u.intent == "search"),
                            (yes(r, "death"), Agent._mentions_death(r["message"], u.intent)), (yes(r, "request"), u.intent in ("help", "medical", "search"))))
        for k, (gold, got) in pairs:
            m = marks[k]
            m[0] += gold and got
            m[1] += gold
            m[2] += got
            if gold != got:
                misses.append({"what": k.split(":")[0], "kind": "missed" if gold else "extra", "got": u.intent, "text": r["message"], "labels": [x for x in r if r[x] == "1"]})
    out = {"messages": len(rows), "split": a.split, "reader": "rules" if a.rules else "FARO",
           **{k: {"caught": f"{hit} of {gold}", "share": round(100 * hit / gold) if gold else None, "95% between": between(hit, gold),
                  "flagged": got, "of the flagged, right": round(100 * hit / got) if got else None} for k, (hit, gold, got) in marks.items()}}
    print(json.dumps(out, indent=1))
    if a.errors:
        a.errors.write_text("\n".join(json.dumps(m, ensure_ascii=False) for m in misses))
    if a.save:
        (ROOT / f"docs/real-messages-volunteers-{a.split}.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
