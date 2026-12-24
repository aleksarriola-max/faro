"""Build data/adaption.jsonl: the lessons for the model we train with Adaption.

  python scripts/adaption_data.py ../disaster_response_messages

One short question: what does the writer want, is someone hurt, did someone die? Names and places stay with our own reader.
It mixes invented emails, sayings, pairs that differ by a word or two, double meanings (parts A, B and C) and real disaster messages with our labels (Robert Munro, CC BY 4.0).
Part D of data/tricky.txt and every message of data/real_test_labels.txt are exams: the script stops if one of them gets in.
"""
import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from faro.guide import peril  # noqa: E402
from faro.understand import death_signal, fold, read_offline  # noqa: E402

QUESTION = (
    "You read one email sent after a disaster. People write in Spanish, English, Portuguese or French, with typos, jokes, sarcasm and sayings. "
    "Judge what they mean, not the words. Return only JSON with three keys.\n"
    "intent: safe (tells that someone is fine, or where someone is), help (needs something), medical (needs care), search (looks for a person), offer (gives help), other.\n"
    "hurt: true if anyone may be hurt, sick, trapped, in danger now or thinking of suicide, even if the writer plays it down.\n"
    "death: true if a person has died, whatever the words."
)


def prompt(text: str) -> str:
    return f"{QUESTION}\n\nEmail:\n{text}"


def lines(name: str) -> list[str]:
    return [x for x in (ROOT / "data" / name).read_text().splitlines() if x and x[0] != "#"]


def rows(folder: Path):
    """(text, intent, hurt, death, how many times it is repeated)"""
    synthetic = [json.loads(x) for x in lines("train.jsonl")]
    random.shuffle(synthetic)
    for r in synthetic[:2400]:
        text, g = r["prompt"].split("Email:\n", 1)[1], json.loads(r["completion"])
        yield text, g["intent"], g["medical"] or bool(peril(text, g["intent"])), death_signal(text), 1
    for x in lines("figurative.txt"):
        intent, hurt, text = x.split("|", 2)
        yield text, intent, hurt == "+", False, 3
    for x in lines("deaths.txt"):
        if x[0] == "1":
            yield x[2:], "other", False, True, 3
        else:
            u = read_offline(x[2:])  # sounds like a death and is not; our reader says what it is, when it is sure
            yield x[2:], None if u.unsure else u.intent, u.medical or u.doubt, False, 3
    for x in lines("pairs.txt"):
        intent, hurt, death, text = x.split("|", 3)
        yield text, None if intent == "-" else intent, hurt == "+", death == "1", 3
    for x in lines("tricky.txt"):
        part, danger, death, right, text = x.split("|", 4)
        if part in "ABC":
            yield text, "other" if death == "yes" else right.split(",")[0], danger == "up", death == "yes", 3
    kind = {"H": "help", "M": "medical", "S": "search", "O": "offer", "X": "other", "A": "safe"}
    own = dict(x.split() for x in lines("real_labels.txt"))
    for split in ("training", "validation"):
        for r in csv.DictReader(open(folder / f"disaster_response_{split}.csv", encoding="utf-8-sig")):
            code = own.pop(r["id"], None)
            if code and code[0] in kind:
                yield " ".join(r["message"].split()), kind[code[0]], "+" in code, "D" in code or death_signal(r["message"]), 2


def main():
    random.seed(12)
    folder = Path(sys.argv[1])
    exams = {fold(x.split("|", 4)[4]) for x in lines("tricky.txt") if x[0] == "D"} | {fold(x.split("|", 1)[1]) for x in lines("benchmark.txt") + lines("blind.txt") if "|" in x}
    test = {x.split()[0] for x in lines("real_test_labels.txt")}
    exams |= {fold(" ".join(r["message"].split())) for r in csv.DictReader(open(folder / "disaster_response_test.csv", encoding="utf-8-sig")) if r["id"] in test}
    out, n, dropped = [], Counter(), 0
    for text, intent, hurt, death, times in rows(folder):
        if fold(text) in exams:
            dropped += 1
            continue
        if intent is None:
            continue
        answer = json.dumps({"intent": intent, "hurt": bool(hurt), "death": bool(death)})
        out += [{"prompt": prompt(text), "completion": answer}] * times
        n[intent] += times
        n["hurt"] += times * bool(hurt)
        n["death"] += times * bool(death)
    random.shuffle(out)
    assert not {fold(r["prompt"].split("Email:\n", 1)[1]) for r in out} & exams, "an exam got into the lessons"
    (ROOT / "data/adaption.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
    print(len(out), "rows,", len({r["prompt"] for r in out}), "different,", dropped, "left out because they are in an exam;", dict(n))
    print("about", sum(len(r["prompt"]) + len(r["completion"]) for r in out) // 4, "tokens")


if __name__ == "__main__":
    main()
