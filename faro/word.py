"""The family word. Every lighthouse flashes in its own way so sailors know which one it is; a family can have a signal too.

Someone who is found may have battery for one email only, and then nobody answers "do you want me to tell them?".
If that email carries a word ("our word is mango"), the yes is already in it: whoever knows the word is told at once.
FARO keeps only a fingerprint of the word. It is taken out of the message before anything else reads it.
"""
from __future__ import annotations

import hashlib
import re

from .understand import fold

_INTRO = re.compile(
    r"(?:\b(?:our|my|the) family word|\bfamily word|\b(?:our|my) word|\b(?:nuestra|mi|la) palabra (?:de (?:la |mi |nuestra )?familia|familiar)|\bpalabra (?:de (?:la )?familia|familiar)|\b(?:nuestra|mi) palabra|"
    r"\b(?:nossa|minha|a) palavra (?:da (?:nossa |minha )?fam[ií]lia)|\b(?:nossa|minha) palavra|\b(?:notre|mon|le) mot de (?:la )?famille|\bmot de (?:la )?famille|\b(?:notre|mon) mot)"
    r"(?:\s*[:=]\s*|\s+(?:is|es|é|est)\s*:?\s+)[\"'“”«‹]?\s*", re.I)
_STOP = set("and or but so i im we please tell that y e o pero que soy estoy estamos por avisen avisa avisenle ou mas eu sou estou por favor avisem et mais je nous suis dites svp not no".split())
_TOKEN = re.compile(r"[^\W_]+(?:[’'-][^\W_]+)*")
MIN = 4         # letters: shorter words are too easy to guess
MAX_TRIES = 3   # different words from one address


def _plain(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", fold(word))


def mark(word: str) -> str:
    return hashlib.sha256(("faro family word:" + _plain(word)).encode()).hexdigest()


def take_word(text: str) -> tuple[str | None, str]:
    """The word, in small letters, and the message without it."""
    m = _INTRO.search(text)
    if not m:
        return None, text
    words, at = [], m.end()
    while len(words) < 3 and (t := _TOKEN.match(text, at)) and fold(t.group()).replace("'", "").replace("’", "") not in _STOP:
        words.append(t.group())
        at = t.end()
        gap = re.match(r" +", text[at:])
        if not gap:
            break
        at += gap.end()
    word = " ".join(words).lower()
    if len(_plain(word)) < MIN:
        return None, text
    rest = text[:m.start()] + re.sub(r"^[\s\"'“”»›.,;]+", " ", text[at:])
    return word, re.sub(r"(?i)[\s,;]+(?:and|y|e|et|,)?\s*$", "", rest).strip()
