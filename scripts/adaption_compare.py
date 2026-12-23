"""The model trained with Adaption, the same model untrained and FARO's own reader, on exactly the same messages. Totals only.

  python scripts/adaption_compare.py REAL_FOLDER trained=DIR base=DIR      each DIR holds answers-*.jsonl from adaption_exam.py

It also asks what happens if they work together, because two readers that fail on different messages are worth more than one.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from adaption_exam import exam, read  # noqa: E402
from faro import guide  # noqa: E402
from faro.agent import Agent  # noqa: E402
from faro.understand import read_offline  # noqa: E402


def ours(text):
    u = read_offline(text)
    top = bool(u.medical or guide.peril(text, u.intent))
    return {"intent": u.intent, "hurt": top or bool(u.doubt), "top": top, "death": bool(Agent._mentions_death(text, u.intent)), "unsure": bool(u.unsure)}


def tally(rows):
    n = Counter()
    for q, g in rows:
        n["messages"] += 1
        n["invalid"] += g is None
        g = g or {"intent": "", "hurt": False, "death": False}
        n["hurt"] += q["hurt"]
        n["hurt marked"] += q["hurt"] and g["hurt"]
        n["fine marked as hurt"] += not q["hurt"] and g["hurt"]
        if q["death"] is not None:
            n["deaths"] += q["death"]
            n["deaths seen"] += q["death"] and g["death"]
            n["death by mistake"] += not q["death"] and g["death"]
        if q["right"]:
            n["with intent"] += 1
            n["understood"] += g["intent"] in q["right"] or bool(q["death"])
            n["pleas"] += "help" in q["right"]
            n["pleas lost"] += "help" in q["right"] and g["intent"] not in ("help", "medical", "search")
    return dict(n)


def main():
    folder, sets = Path(sys.argv[1]), dict(x.split("=", 1) for x in sys.argv[2:])
    got = {k: {r["id"]: read(r["answer"]) for f in Path(d).rglob("answers-*.jsonl") for r in map(json.loads, open(f))} for k, d in sets.items()}
    got = {k: v for k, v in got.items() if v}
    asked = [q for q in exam(folder) if all(q["id"] in v for v in got.values())]
    got["FARO today"] = {q["id"]: ours(q["text"]) for q in asked}
    if "trained" in got:
        both = {}
        for q in asked:
            a, b = got["FARO today"][q["id"]], got["trained"][q["id"]]
            b = b or a
            both[q["id"]] = {"intent": b["intent"] if a["unsure"] else a["intent"], "hurt": a["hurt"] or b["hurt"], "death": a["death"] or b["death"]}
        got["FARO, and the trained one when it doubts"] = both
    out = {}
    for name, part in (("double meaning, part D", "D"), ("real messages", "R")):
        out[name] = {k: tally([(q, v[q["id"]]) for q in asked if q["id"][0] == part]) for k, v in got.items()}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
