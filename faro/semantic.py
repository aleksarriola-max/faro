"""The multilingual reader: an open language model (multilingual-e5-small, MIT) that FARO taught to read emails after a disaster.

The language model knows that "se le pusieron morados los labios" and "his lips went purple" mean the same. Three copies of it learned from
our lessons (scripts/finetune.py); each says what the message wants, if someone may be hurt and if someone died, and FARO takes the middle
of the three. The untouched copy marks names and places word by word. All of them share one word table in one file.
Files: model_quantized.onnx and tokenizer.json.gz in FARO_E5_DIR (python -m faro.get_model), and faro/heads.npz in this repository.
"""
from __future__ import annotations

import functools
import gzip
import logging
import os
import re
import threading
from pathlib import Path

log = logging.getLogger("faro.semantic")
HEADS = Path(__file__).parent / "heads.npz"
WHERE = Path(__file__).parent / "where.npz"
LOST = Path(__file__).parent / "lost.npz"
TAGS = ("O", "B-R", "I-R", "B-P", "I-P", "B-L", "I-L")
WORD = re.compile(r"[^\W_]+(?:['’.-][^\W_]+)*")
_lock = threading.Lock()
_state: dict = {}


def folder() -> Path:
    return Path(os.environ.get("FARO_E5_DIR") or Path(__file__).parent.parent / "model/e5")


def roomy(limit: Path = Path("/sys/fs/cgroup/memory.max")) -> bool:
    """A small machine that runs out of memory answers nobody: below 900 MB the small reader does the work."""
    try:
        return int(limit.read_text()) >= 900 * 2 ** 20
    except (OSError, ValueError):  # no container, or no limit
        return True


def encoder():
    """(tokenizer, session) or None. Loaded once; about 500 MB of memory."""
    with _lock:
        if "enc" not in _state:
            _state["enc"] = None
            d = folder()
            if (d / "model_quantized.onnx").exists() and roomy():
                try:
                    import onnxruntime as ort
                    from tokenizers import Tokenizer
                    tok = Tokenizer.from_str(gzip.decompress((d / "tokenizer.json.gz").read_bytes()).decode())
                    tok.enable_truncation(256)
                    getattr(tok, "no_padding", lambda: None)()
                    o = ort.SessionOptions()
                    o.intra_op_num_threads = int(os.environ.get("FARO_THREADS", "2"))
                    _state["enc"] = tok, ort.InferenceSession(str(d / "model_quantized.onnx"), o, providers=["CPUExecutionProvider"])
                except Exception as e:
                    log.warning("language model not loaded: %s", type(e).__name__)
        return _state["enc"]


@functools.lru_cache(maxsize=16)
def encode(text: str):
    """One vector of the whole message per voter, and one vector per word with its place in the text. All from a single pass."""
    import numpy as np
    tok, net = encoder()
    prefix = "query: "
    e = tok.encode(prefix + text)
    ids = np.array([e.ids], dtype=np.int64)
    feed = {"input_ids": ids, "attention_mask": np.ones_like(ids), "token_type_ids": np.zeros_like(ids)}
    names = {i.name for i in net.get_inputs()}
    h, votes = (net.run(["last_hidden_state", "votes"], {k: v for k, v in feed.items() if k in names}))
    h, sent = h[0].astype(np.float32), votes[0].astype(np.float32)
    words = []
    spans = [(a - len(prefix), b - len(prefix), i) for i, (a, b) in enumerate(e.offsets) if b > len(prefix)]
    for m in WORD.finditer(text):
        inside = [i for a, b, i in spans if a < m.end() and b > m.start()]
        if inside:
            v = h[inside].mean(0)
            words.append((m.group(), m.start(), m.end(), v / (np.linalg.norm(v) + 1e-9)))
    return sent, words


def shape(text: str, words, i: int) -> list[float]:
    """What the language model cannot see well: capitals, digits, the punctuation before a word, and family words nearby."""
    from .tagger import _PLACE, _REL
    from .understand import _STOP, fold
    w, a, _, _ = words[i]
    gap = text[words[i - 1][2]:a] if i else "^"
    lower = not any(x[0][:1].isupper() for x in words[1:])
    prev, nxt = fold(words[i - 1][0]) if i else "", fold(words[i + 1][0]) if i + 1 < len(words) else ""
    f = fold(w)
    return [float(x) for x in (w[:1].isupper(), w.isupper() and len(w) > 1, w.isdigit(), any(c.isdigit() for c in w), lower, i == 0, i == len(words) - 1,
                               "\n" in gap, any(c in gap for c in ".!?"), "," in gap, "(" in gap or ":" in gap, f in _STOP, f in _PLACE, bool(_REL.match(w)),
                               prev in _STOP, bool(_REL.match(prev)), prev in _PLACE, nxt in _STOP, nxt in _PLACE, len(w) <= 2)]


def tag_scores(h: dict, x):
    """Three layers that look 1, 2 and 4 words to each side, and at the whole message (scripts/train_tags.py). One row of seven scores per word.
    Several copies vote: their weights are stacked in the first axis."""
    import numpy as np
    v = np.maximum(x @ h["tags_first_w"] + h["tags_first_b"][:, None], 0)  # copy, word, number
    for i, d in enumerate((1, 2, 4)):
        empty = np.zeros((v.shape[0], min(d, v.shape[1]), v.shape[2]), np.float32)
        left, right = np.concatenate([empty, v[:, :-d]], 1)[:, :v.shape[1]], np.concatenate([v[:, d:], empty], 1)[:, :v.shape[1]]
        v = v + np.maximum(np.concatenate([v, left, right], 2) @ h[f"tags_look{i}_w"] + h[f"tags_look{i}_b"][:, None], 0)
    out = np.concatenate([v, np.repeat(v.mean(1, keepdims=True), v.shape[1], 1)], 2) @ h["tags_last_w"] + h["tags_last_b"][:, None]
    return np.log(_soft(out) + 1e-6).mean(0)


def tag_input(text: str, words):
    import numpy as np
    return np.concatenate([np.stack([w[3] for w in words]) * 10, np.array([shape(text, words, i) for i in range(len(words))], np.float32) * 0.5], 1).astype(np.float32)


def heads():
    if "heads" not in _state:
        _state["heads"] = None
        if HEADS.exists():
            import numpy as np
            with np.load(HEADS) as z:
                _state["heads"] = {k: z[k].astype(np.float32) for k in z.files}
    return _state["heads"]


def sentence(text: str):
    """One vector per voter."""
    return encode(text)[0] * 10


def where(text: str) -> float:
    """How sure the reader is that this sentence says where somebody is, or how to reach them. None without the reader."""
    import numpy as np
    if "where" not in _state:
        _state["where"] = None
        if WHERE.exists():
            with np.load(WHERE) as z:
                _state["where"] = {k: z[k].astype(np.float32) for k in z.files}
    h = _state["where"]
    if h is None or encoder() is None:
        return 0.0
    return float((1 / (1 + np.exp(-((sentence(text) * h["w"]).sum(1) + h["b"])))).mean())


def lost_input(text: str, sent, words):
    """What the lost-person reader sees of each word: its vector, its shape, and the whole message as the three voters see it."""
    import numpy as np
    return np.concatenate([tag_input(text, words), np.repeat(sent.reshape(1, -1) * 6, len(words), 0)], 1).astype(np.float32)


@functools.lru_cache(maxsize=16)
def lost_people(text: str):
    """(who writes: found, lost, self, other), [(word, start, end, {tag: how sure})]. Tags: w the lost one, f their family, o somebody else, a the age. None without the reader."""
    import numpy as np
    if "lost" not in _state:
        _state["lost"] = None
        if LOST.exists():
            with np.load(LOST) as z:
                _state["lost"] = {k: z[k].astype(np.float32) for k in z.files}
    h = _state["lost"]
    if h is None or encoder() is None:
        return None
    sent, words = encode(text)
    if not words:
        return None
    v = np.maximum(lost_input(text, sent, words) @ h["first_w"] + h["first_b"][:, None], 0)
    for i, d in enumerate((1, 2, 4, 8)):
        empty = np.zeros((v.shape[0], min(d, v.shape[1]), v.shape[2]), np.float32)
        left, right = np.concatenate([empty, v[:, :-d]], 1)[:, :v.shape[1]], np.concatenate([v[:, d:], empty], 1)[:, :v.shape[1]]
        v = v + np.maximum(np.concatenate([v, left, right], 2) @ h[f"look{i}_w"] + h[f"look{i}_b"][:, None], 0)
    pool = np.concatenate([v.mean(1), v.max(1)], 1)
    side = _soft(np.einsum("cv,cvk->ck", pool, h["side_w"]) + h["side_b"]).mean(0)
    tags = _soft(np.concatenate([v, np.repeat(pool[:, None], v.shape[1], 1)], 2) @ h["last_w"] + h["last_b"][:, None]).mean(0)
    return dict(zip(("found", "lost", "self", "other"), map(float, side))), [(w, a, b, dict(zip("Owfoa", map(float, p)))) for (w, a, b, _), p in zip(words, tags)]


def ready() -> bool:
    return encoder() is not None and heads() is not None


def _soft(z):
    import numpy as np
    z = np.exp(z - z.max(-1, keepdims=True))
    return z / z.sum(-1, keepdims=True)


def read(text: str) -> dict:
    """{"intent": probabilities, "risk": probability, "death": probability, "spans": {"R": [...], "P": [...], "L": [...]}}"""
    import numpy as np
    h = heads()
    sent, words = encode(text)
    says = {k: np.einsum("vd,vdk->vk", sent, h[k + "_w"]) + h[k + "_b"] for k in ("intent", "risk", "death")}  # one row per voter
    intent = _soft(np.log(_soft(says["intent"]) + 1e-4).mean(0))
    risk, death = (float(1 / (1 + np.exp(-np.clip(says[k], -9.2, 9.2).mean()))) for k in ("risk", "death"))  # a voter alone can be sure, not absolute
    found = {"R": [], "P": [], "L": []}
    if words:
        logp = np.log(_soft(tag_scores(h, tag_input(text, words))) + 1e-9)
        best, back = logp[0] + h["start"], []
        for row in logp[1:]:  # Viterbi: the best whole sentence of tags, not the best tag at each word
            step = best[:, None] + h["trans"]
            back.append(step.argmax(0))
            best = step.max(0) + row
        path = [int(best.argmax())]
        for b in reversed(back):
            path.append(int(b[path[-1]]))
        cur = None
        for (w, a, b, _), t in zip(words, reversed(path)):
            tag = TAGS[t]
            if tag[0] == "I" and cur and cur[0] == tag[2:]:
                cur[2] = b
                continue
            if cur:
                found[cur[0]].append((text[cur[1]:cur[2]], cur[1], cur[2]))
            cur = [tag[2:], a, b] if tag != "O" else None
        if cur:
            found[cur[0]].append((text[cur[1]:cur[2]], cur[1], cur[2]))
    return {"intent": intent, "risk": risk, "death": death, "spans": found}
