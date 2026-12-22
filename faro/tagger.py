"""Finds names and places by context: who writes (R), who the message is about (P) and where (L).

An averaged perceptron that tags one word at a time, standard library only. It learns from invented names on purpose,
so it reads "busco a Trelo Vamín" as well as "busco a Ana López". Weights: faro/tagger.json.gz, from scripts/train_tagger.py.
"""
import gzip
import json
import re
from pathlib import Path

from .understand import _RELATION, _STOP, fold

TAGS = ("O", "B-R", "I-R", "B-P", "I-P", "B-L", "I-L")
PATH = Path(__file__).parent / "tagger.json.gz"
_TOKEN = re.compile(r"[^\W_]+(?:['’.-][^\W_]+)*|\n|[^\w\s]")
_REL = re.compile(_RELATION + r"s?$", re.I)
_PLACE = set("refugio albergue escuela mercado iglesia hospital parque puente colonia barrio zona estadio terminal calle avenida shelter school market "
             "church park bridge stadium station street library gym centro edificio building road lane avenue hill farm hotel fabrica factory finca aldea "
             "casa house sotano basement techo roof cancha salon hall apartment unit km kilometro mile exit playa beach universidad college bodega cerro "
             "gimnasio sector clinica clinic asilo home depot motel canton segundo nivel floor piso".split())
_weights = None


def tokens(text: str) -> list[tuple[str, int, int]]:
    return [(m.group(), m.start(), m.end()) for m in _TOKEN.finditer(text)]


def _shape(w: str) -> str:
    return "9" if w.isdigit() else "9x" if any(c.isdigit() for c in w) else "XX" if len(w) > 1 and w.isupper() else "Xx" if w[:1].isupper() else "x" if w.isalpha() else w


def prepare(toks):
    from .match import GIVEN, NICKNAMES
    words = [fold(t[0]) for t in toks]
    lower = not any(t[0][:1].isupper() for t in toks[1:])
    kinds = []
    for (raw, *_), w in zip(toks, words):
        kinds.append("name" if w in GIVEN or w in NICKNAMES else "rel" if _REL.match(raw) else "place" if w in _PLACE else "stop" if w in _STOP else "-")
    return words, [_shape(t[0]) for t in toks], kinds, lower


def features(i, words, shapes, kinds, lower, prev, prev2):
    n = len(words)
    def at(seq, j, edge):
        return seq[j] if 0 <= j < n else edge
    w, w1, w2, x1, x2 = words[i], at(words, i - 1, "<"), at(words, i - 2, "<"), at(words, i + 1, ">"), at(words, i + 2, ">")
    k, k1, kx, s, s1, sx = kinds[i], at(kinds, i - 1, "<"), at(kinds, i + 1, ">"), shapes[i], at(shapes, i - 1, "<"), at(shapes, i + 1, ">")
    low = "l" if lower else "c"
    return (
        "b", f"w {w}", f"p {w1}", f"pp {w2} {w1}", f"n {x1}", f"nn {x1} {x2}", f"pw {w1} {k} {s}", f"ppk {w2} {w1} {k}", f"suf {w[-3:]}", f"suf2 {w[-2:]}", f"pre {w[:3]}",
        f"s {s} {low}", f"ss {s1} {s} {sx}", f"k {k}", f"kk {k1} {k} {kx}", f"k2 {at(kinds, i - 2, '<')} {k1} {k}", f"t {prev}", f"tt {prev2} {prev}",
        f"tk {prev} {k} {s}", f"tw {prev} {w}", f"tn {prev} {x1}", f"tp {prev} {w1}", f"e {min(i, 3)} {s} {k}", f"z {min(n - i, 3)} {s} {k} {prev}", f"len {min(len(w), 4)} {k}")


def allowed(tag: str, prev: str) -> bool:
    return not tag.startswith("I-") or prev[2:] == tag[2:]


def predict(weights, toks) -> list[str]:
    prep = prepare(toks)
    out, prev, prev2 = [], "<", "<"
    for i in range(len(toks)):
        score = [0.0] * len(TAGS)
        for f in features(i, *prep, prev, prev2):
            row = weights.get(f)
            if row:
                for t, v in row:
                    score[t] += v
        best = max((t for t in range(len(TAGS)) if allowed(TAGS[t], prev)), key=lambda t: score[t])
        prev2, prev = prev, TAGS[best]
        out.append(prev)
    return out


def load():
    global _weights
    if _weights is None and PATH.exists():
        _weights = json.loads(gzip.decompress(PATH.read_bytes()))
    return _weights


def spans(text: str) -> dict[str, list[tuple[str, int, int]]] | None:
    """{"R": [...], "P": [...], "L": [...]} with each value exactly as written, or None without weights."""
    w = load()
    if not w:
        return None
    toks = tokens(text[:1500])
    found, cur = {"R": [], "P": [], "L": []}, None
    for (raw, a, b), tag in zip(toks, predict(w, toks)):
        if tag.startswith("I-") and cur:
            cur[2] = b
        else:
            if cur:
                found[cur[0]].append((text[cur[1]:cur[2]], cur[1], cur[2]))
            cur = [tag[2:], a, b] if tag != "O" else None
    if cur:
        found[cur[0]].append((text[cur[1]:cur[2]], cur[1], cur[2]))
    return found
