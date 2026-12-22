"""A small intent classifier that ships with FARO: 6 classes over hashed words and letter groups, standard library only.

It steps in when the trained Adaption model is not connected or does not answer. Names, places and ages still come from the rules.
Weights: faro/reader.bin, made by scripts/train_local_reader.py.
"""
import math
import re
import struct
import zlib
from pathlib import Path

from .understand import INTENTS, by_rules, fold

BITS = 16
PATH = Path(__file__).parent / "reader.bin"
_weights = None


def features(text: str) -> dict[int, float]:
    t = " ".join(re.findall(r"[\w']+|[?!]", fold(text)[:1500]))
    words = t.split()
    names = [f"w:{w}" for w in words] + [f"b:{a} {b}" for a, b in zip(words, words[1:])]
    for w in words:
        w = f" {w} "
        names += [f"c:{w[i:i + n]}" for n in (3, 4, 5) for i in range(len(w) - n + 1)]
    rule = by_rules(text)
    names += [f"rule:{rule.intent}"] * 3 + [f"med:{rule.medical}"] * 3
    counts: dict[int, float] = {}
    for n in names:
        k = zlib.crc32(n.encode()) & ((1 << BITS) - 1)
        counts[k] = counts.get(k, 0) + 1
    out = {k: 1 + math.log(v) for k, v in counts.items()}
    norm = math.sqrt(sum(v * v for v in out.values())) or 1
    return {k: v / norm for k, v in out.items()}


def load():
    global _weights
    if _weights is None and PATH.exists():
        raw = PATH.read_bytes()
        n = len(INTENTS)
        head = struct.unpack(f"<{n + 1}f", raw[:4 * (n + 1)])
        _weights = head[0], head[1:], memoryview(raw)[4 * (n + 1):].cast("b")
    return _weights


def probabilities(text: str) -> list[float] | None:
    w = load()
    if not w:
        return None
    scale, bias, table = w
    n, f = len(INTENTS), features(text)
    z = [bias[c] + scale * sum(v * table[k * n + c] for k, v in f.items()) for c in range(n)]
    top = max(z)
    p = [math.exp(x - top) for x in z]
    return [x / sum(p) for x in p]


def classify(text: str) -> tuple[str, float, float] | None:
    """Best intent, how sure, and the chance that it is medical."""
    p = probabilities(text)
    if not p:
        return None
    best = max(range(len(p)), key=lambda c: p[c])
    return INTENTS[best], p[best], p[INTENTS.index("medical")]
