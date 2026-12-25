"""The ladder: five levels of messages, each harder than the one before. No button was pressed: only the words.

Right: FARO knows who writes and gets nothing wrong. Asks: it is not sure, and it asks. Wrong: it believes something false, or tells everyone something private.
A name or an age it did not catch counts as "asks", because FARO asks for it. Part A is for learning. Part B is only counted.
Usage: python scripts/ladder.py [level or part] [--show]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from faro import lost  # noqa: E402
from faro.understand import Understander, fold  # noqa: E402

FILE = Path(__file__).parent.parent / "data/ladder.txt"


def rows():
    part = ""
    for line in FILE.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            part = line[3:].split()[0]
        elif line and not line.startswith("#"):
            yield part, *(None if x.strip() == "-" else x.strip() for x in line.split(" | ", 4))


def grade(understand, who, name, age, family, text) -> tuple[str, str]:
    p = lost.Place(understand)
    p.write("x", text)
    n = lost.read(text, understand)
    if "x" in p.asked or n["kind"] in ("found", "lost") and not n["sure"]:
        return "asks", "who"
    if n["kind"] != who:
        return "wrong", f"{who} was read as {n['kind']}"
    if who == "other":
        return ("wrong", "it posted") if p.board("es") else ("right", "")
    got = {"name": n["name"], "age": n["age"], "family": n["kin"] if who == "found" else n["me"]}
    want = {"name": name, "age": int(age) if age else None, "family": family}
    if who == "self":
        got.pop("family"), want.pop("family")
    bad = [f"{k}: {got[k]}" for k in got if got[k] is not None and fold(str(got[k])) != fold(str(want[k]))]
    said = " ".join(b["text"] for b in p.board("es"))
    if family and family in said or lost.wearing(said):
        bad.append("private: " + said)
    if bad:
        return "wrong", "; ".join(bad)
    miss = [k for k in got if got[k] is None and want[k] is not None]
    return ("asks", ", ".join(miss)) if miss else ("right", "")


if __name__ == "__main__":
    want, show = [a for a in sys.argv[1:] if a[0] != "-"], "--show" in sys.argv
    understand, count = Understander("", "", ""), {}
    for part, *row in rows():
        if want and not any(part.startswith(w) or part.endswith(w) for w in want):
            continue
        result, why = grade(understand, *row)
        count.setdefault(part, {"right": 0, "asks": 0, "wrong": 0})[result] += 1
        if show and result != "right":
            print(f"  {part} {result}: {why} | {row[-1][:130]}")
    for part, c in count.items():
        print(part, c)
