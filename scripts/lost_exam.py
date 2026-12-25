"""How well FARO reads the messages about someone lost. Usage: python scripts/lost_exam.py [open|sealed]"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from faro.lost import _first_same, read  # noqa: E402
from faro.understand import Understander  # noqa: E402

part = sys.argv[1] if len(sys.argv) > 1 else "open"
U = Understander("", "", "")
rows = json.loads((Path(__file__).parent.parent / "data/lost_exam.json").read_text())[part]
right = {"kind": 0, "name": 0, "age": 0, "family": 0}
for kind, name, age, kin, text in rows:
    r = read(text, U)
    ok = {"kind": r["kind"] == kind, "name": r["name"] == name or _first_same(r["name"], name), "age": r["age"] == age, "family": (not kin and not r["kin"]) or _first_same(r["kin"], kin)}
    if kind == "other":
        ok.update(name=True, age=True, family=True)
    for k, v in ok.items():
        right[k] += v
    if not all(ok.values()):
        print(" x", [k for k, v in ok.items() if not v], "got", r["kind"], r["name"], r["age"], r["kin"], "|", text)
print(part, {k: f"{v}/{len(rows)}" for k, v in right.items()})
