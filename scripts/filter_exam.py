"""Does FARO hold back what a stranger must not read yet? Usage: python scripts/filter_exam.py [open|sealed]"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from faro.lost import Place  # noqa: E402

part = sys.argv[1] if len(sys.argv) > 1 else "open"
rows = json.loads((Path(__file__).parent.parent / "data/filter_exam.json").read_text())[part]
f = {"place": None, "kin": "Daniela"}
leaks = [t for t in rows["wait"] if Place.scrub(t, f)[0]]
stuck = [t for t in rows["go"] if Place.scrub(t, f)[1]]
print(part, f"held {len(rows['wait']) - len(leaks)} of {len(rows['wait'])}, let pass {len(rows['go']) - len(stuck)} of {len(rows['go'])}")
print(" leaked:", *leaks, sep="\n   ") if leaks else None
print(" held by mistake:", *stuck, sep="\n   ") if stuck else None
