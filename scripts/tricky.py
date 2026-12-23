"""Messages with a double meaning. python scripts/tricky.py [A|B|C|D] [--show] [--save]   (never --show on a sealed part)"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from faro import guide  # noqa: E402
from faro.agent import Agent  # noqa: E402
from faro.demo import Room  # noqa: E402
from faro.understand import Understander, read_offline  # noqa: E402


def lines(name, part):
    return [x.split("|", 1)[1] for x in (ROOT / "data" / name).read_text().splitlines() if x.startswith(part + "|")]


def main():
    part, show = next((x for x in "BCD" if x in sys.argv), "A"), "--show" in sys.argv
    if part != "A" and show:
        sys.exit("Only part A may be read. For the others, only totals may be seen.")
    n, bad = Counter(), []
    for x in lines("tricky.txt", part):
        danger, death, right, text = x.split("|", 3)
        u = read_offline(text)
        peril, held = guide.peril(text, u.intent), Agent._mentions_death(text, u.intent)
        lane = "first" if u.medical or peril else "maybe" if u.doubt else "rest"
        n["messages"] += 1
        n["hurt"] += danger == "up"
        n["hurt, marked"] += danger == "up" and lane != "rest"
        n["fine"] += danger == "calm"
        n["fine, sent to the top by mistake"] += danger == "calm" and lane == "first" and death != "yes"
        n["fine, marked maybe"] += danger == "calm" and lane == "maybe" and death != "yes"
        n["deaths"] += death == "yes"
        n["deaths, held for a person"] += death == "yes" and held
        n["held by mistake"] += death == "no" and held
        ok = u.intent in right.split(",") or death == "yes"
        n["understood"] += ok
        wrong = (danger == "up" and lane == "rest") or (danger == "calm" and lane == "first" and death != "yes") or (death == "yes" and not held) or (death == "no" and held)
        n["with a harmful mistake"] += wrong
        if wrong or not ok:
            bad.append(f"{'!!' if wrong else '  '} {danger}/{death}/{right} -> {lane}/{'held' if held else '-'}/{u.intent} | {text}")
    reader = Understander()
    for x in lines("tricky_yes.txt", part):
        want, text = x.split("|", 1)
        r = Room(reader, lang="en")
        r.send("dana", "I'm Dana Cole, 34, I'm safe at the north school")
        r.send("joe", "Looking for my sister Dana Cole, 34. I'm Joe Cole")
        before = len([m for m in r.state()["boxes"]["joe"] if m["from"] == "faro"])
        r.send("dana", text)
        told = any("north school" in m["text"] or "wrote" in m["text"] for m in [m for m in r.state()["boxes"]["joe"] if m["from"] == "faro"][before:])
        m = [m for m in r.state()["matches"] if m["state"] in ("asked", "approval", "declined", "connected")]
        got = "told" if told else {"declined": "quiet", "approval": "person"}.get(m[0]["state"] if m else "", "still asking")
        n["answers"] += 1
        n["told without a clear yes"] += told and want != "told"
        n["answers read right"] += got == want or (want != "told" and got == "still asking")
        n["a yes shut as a no"] += want == "person" and got == "quiet"
        if got != want:
            bad.append(f"{'!!' if told or (want == 'person' and got == 'quiet') else '  '} {want} -> {got} | {text}")
    print(json.dumps(n, indent=1))
    if show:
        print("\n".join(bad))
    if "--save" in sys.argv:
        (ROOT / f"docs/tricky-{part}.json").write_text(json.dumps(n, indent=1) + "\n")


if __name__ == "__main__":
    main()
