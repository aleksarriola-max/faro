"""Decide whether a searched person and a reported person may be the same one.

Plain rules on purpose: a coordinator can read why two cases were linked. The levels never mean
"found"; even `high` only earns the right to ask the found person.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from .understand import fold

NICKNAMES = {
    "pepe": "jose", "chepe": "jose", "paco": "francisco", "pancho": "francisco", "lupe": "guadalupe", "lupita": "guadalupe",
    "memo": "guillermo", "beto": "alberto", "nacho": "ignacio", "chuy": "jesus", "toño": "antonio", "tono": "antonio",
    "tony": "antonio", "mari": "maria", "mary": "maria", "tere": "teresa", "quique": "enrique", "kike": "enrique",
    "conchita": "concepcion", "meche": "mercedes", "bob": "robert", "bobby": "robert", "bill": "william", "mike": "michael",
    "liz": "elizabeth", "beth": "elizabeth", "kate": "katherine", "katie": "katherine", "jim": "james", "tom": "thomas",
    "dan": "daniel", "danny": "daniel", "alex": "alejandro", "sam": "samuel", "gaby": "gabriela", "gabi": "gabriela",
    "andy": "andres", "santi": "santiago", "dieguito": "diego", "anita": "ana", "carlitos": "carlos", "luisito": "luis",
}
_PARTICLES = {"de", "la", "del", "los", "las", "y", "dona", "don", "sr", "sra", "mr", "mrs", "ms"}
_PLACE_STOP = _PARTICLES | {"el", "en", "the", "at", "in", "of", "near", "cerca", "un", "una", "a", "by", "por", "refugio",
                            "shelter", "albergue", "zona", "zone", "calle", "street", "barrio", "colonia"}
_PLACE_SAME = {"school": "escuela", "market": "mercado", "church": "iglesia", "bridge": "puente", "park": "parque",
               "stadium": "estadio", "library": "biblioteca", "station": "estacion"}


@dataclass
class Match:
    level: str  # high | medium | low
    score: float
    reasons: list[str]


def _sound(token: str) -> str:
    """Collapse spellings that sound the same in Spanish: Torrez/Torres, Bictor/Victor, Yesica/Jessica."""
    t = NICKNAMES.get(token, token)
    for a, b in (("ph", "f"), ("ll", "y"), ("qu", "k"), ("sh", "s"), ("h", ""), ("v", "b"), ("z", "s"), ("ce", "se"), ("ci", "si"),
                 ("ck", "k"), ("c", "k"), ("j", "y"), ("ge", "ye"), ("gi", "yi"), ("w", "u")):
        t = t.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", t)


def _tokens(name: str | None) -> list[str]:
    return [t for t in re.findall(r"\w+", fold(name or "")) if t not in _PARTICLES]


def _same(a: str, b: str) -> bool:
    x, y = _sound(a), _sound(b)
    if x == y:
        return True
    # One slip is tolerated only in longer tokens: Mario/Maria must stay different people.
    return min(len(x), len(y)) >= 6 and x[-1] == y[-1] and SequenceMatcher(None, x, y).ratio() >= 0.86


def compare(sought: dict, found: dict, sought_place: str | None = None, found_place: str | None = None) -> Match | None:
    a, b = _tokens(sought.get("name")), _tokens(found.get("name"))
    if not a or not b or not _same(a[0], b[0]):
        return None
    reasons, score = ["first name matches"], 0.4

    if len(a) > 1 and len(b) > 1:
        surname = any(_same(x, y) for x in a[1:] for y in b[1:])
        if not surname:
            return None  # both gave surnames and they disagree
        reasons.append("surname matches")
        score += 0.3
    else:
        surname = False
        reasons.append("a surname is missing")

    ages = sought.get("age"), found.get("age")
    age_ok = False
    if None not in ages:
        gap = abs(ages[0] - ages[1])
        if gap > max(2, 0.12 * max(ages)):
            reasons.append(f"ages differ by {gap}")
            return Match("low", round(score - 0.3, 2), reasons)
        age_ok = True
        reasons.append("age matches")
        score += 0.2

    def place(p):
        return {_PLACE_SAME.get(t, t) for t in re.findall(r"\w+", fold(p or ""))} - _PLACE_STOP
    place_ok = bool(place(sought_place) & place(found_place))
    if place_ok:
        reasons.append("same place mentioned")
        score += 0.1

    if surname and (age_ok or place_ok):
        level = "high"
    elif surname or age_ok or place_ok:
        level = "medium"
    else:
        level = "low"
    return Match(level, round(score, 2), reasons)
