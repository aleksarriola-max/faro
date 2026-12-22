"""Show the words behind each fact, so a coordinator checks a reading in a glance instead of trusting it."""
from __future__ import annotations

import re

from .understand import MEDICAL, SELF_HARM, _DENIED, fold


def marks(text: str, facts: dict) -> list[list]:
    """[[start, end, kind]] over the text, in order and without overlaps. Kinds: person, place, health."""
    flat = "".join(fold(c) or " " for c in text)
    if len(flat) != len(text):  # rare letters that change length: no marks is better than wrong marks
        return []
    spans = []
    for kind, value in [("person", p.get("name")) for p in facts["people"]] + [("person", facts.get("reporter")), ("place", facts.get("location"))]:
        words = re.findall(r"\w+", fold(value or ""))
        if words:
            spans += [(m.start(), m.end(), kind) for m in re.finditer(r"\b" + r"\W+".join(map(re.escape, words)) + r"\b", flat)]
    if facts["medical"]:
        calm = _DENIED.sub(lambda m: " " * len(m.group()), flat)
        for rule in (MEDICAL, SELF_HARM):
            for m in rule.finditer(calm):
                end = m.end()
                while end < len(text) and text[end].isalnum():
                    end += 1
                spans.append((m.start(), end, "health"))
    out, last = [], 0
    for a, b, k in sorted(spans, key=lambda s: (s[0], -s[1])):
        if a >= last:
            out.append([a, b, k])
            last = b
    return out[:40]
