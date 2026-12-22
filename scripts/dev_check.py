"""Development scores (data/dev.txt), for choosing settings. Never report these as results."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from faro import semantic, tagger, understand  # noqa: E402
from faro.understand import fold, read_offline  # noqa: E402

dev = [x.split("|", 1) for x in (ROOT / "data/dev.txt").read_text().splitlines() if x and x[0] != "#"]
gold = [x.split("|") for x in (ROOT / "data/dev_entities.txt").read_text().splitlines()[1:]]


def fields(read):
    c = {k: [0, 0, 0] for k in ("person", "place", "reporter")}
    for (_, t), (ppl, loc, rep) in zip(dev, gold):
        u = read(t)
        for k, want, got in (("person", {fold(p.split(":")[0]) for p in ppl.split(";") if p.split(":")[0]}, {fold(p["name"]) for p in u.people if p["name"]}),
                             ("place", {fold(loc)} - {""}, {fold(u.location or "")} - {""}), ("reporter", {fold(rep)} - {""}, {fold(u.reporter or "")} - {""})):
            c[k][0] += len(want & got); c[k][1] += len(got - want); c[k][2] += len(want - got)
    return {k: round(2 * a / max(1, 2 * a + b + d), 3) for k, (a, b, d) in c.items()}


if __name__ == "__main__":
    print("deep reader ready:", semantic.ready())
    print("intent", sum(read_offline(t).intent == i for i, t in dev), "of", len(dev), fields(read_offline))
    if semantic.ready():
        real = semantic.read
        semantic.read = lambda t: {**real(t), "spans": tagger.spans(t)}
        print("deep intent + word tagger", fields(read_offline))
        semantic.read = real
    for i, t in dev:
        u = read_offline(t)
        if u.intent != i or (u.medical and i != "medical"):
            d = semantic.read(t) if semantic.ready() else {"risk": 0}
            print(f"  {i:7} -> {u.intent:7} {'MED' if u.medical else '   '} risk {d['risk']:.2f} rule {understand.medical_signal(t)}  {t[:120]}")
