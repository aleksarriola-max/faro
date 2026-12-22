"""Score the built-in reader on data/blind.txt. Prints totals only: looking at the errors would end its use as a blind test."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from benchmark import score  # noqa: E402
from faro.understand import read_offline  # noqa: E402

rows = []
for n, line in enumerate(x for x in (ROOT / "data/blind.txt").read_text().splitlines() if x and x[0] != "#"):
    intent, people, place, reporter, text = [p.strip() for p in line.split("|", 4)]
    ppl = [{"name": p.split(":")[0] or None, "age": int(p.split(":")[1]) if ":" in p else None} for p in people.split(";") if p]
    rows.append({"id": n, "text": text.strip("| "), "gold": {"intent": intent.rstrip("+"), "medical": intent.endswith("+"), "people": ppl,
                 "location": place or None, "reporter": reporter or None, "contact": None}})
r = score(read_offline, rows)
out = {k: r[k] for k in ("messages", "intent_accuracy", "intent_recall", "medical_recall", "medical_false_alarms", "extraction_f1_exact")}
if "--save" in sys.argv:
    (ROOT / "docs/blind-test.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out))
