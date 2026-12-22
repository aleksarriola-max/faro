"""The skeptic: before FARO asks anyone, look for a reason why the two are NOT the same person.

match.py adds up what agrees. This looks only for what does not fit, in the words of both messages. A hard contradiction stops the
question; a soft one lowers the confidence and is shown to the coordinator. It never makes a match stronger.
"""
from __future__ import annotations

import re

from .match import GIVEN, Match, _same, tokens
from .understand import fold

_CHILD = re.compile(r"\b(?:busco|perdi|perdio|looking for|find|lost) (?:a |an |al |the )?(?:mi |my )?(?:\w+ )?(?:bebe|nene|nena|nin[oa]|baby|toddler|little (?:girl|boy))\b")
_OLD = re.compile(r"\b(?:busco|looking for|find|encuentro|reach|sabe de|heard from) (?:a )?(?:mi |my )(?:abuel(?:it)?[oa]|bisabuel[oa]|grand(?:mother|father|ma|pa))\b")
_SHE = re.compile(r"\b(?:mi|my) (?:hij|herman|abuel|abuelit|espos|novi|ti|prim|niet|sobrin|vecin|amig)a\b|\bmi (?:mama|madre|mujer|suegra|nuera)\b|"
                  r"\bmy (?:daughter|sister|mom|mother|grandmother|grandma|wife|girlfriend|aunt|niece)\b")
_HE = re.compile(r"\b(?:mi|my) (?:hij|herman|abuel|abuelit|espos|novi|ti|prim|niet|sobrin|vecin|amig)o\b|\bmi (?:papa|padre|marido|suegro|yerno)\b|"
                 r"\bmy (?:son|brother|dad|father|grandfather|grandpa|husband|boyfriend|uncle|nephew)\b")
_I_AM_SHE = re.compile(r"\b(?:estoy|toy|sigo|quede|me encuentro) (?:\w+ )?(?:sola|atrapada|herida|perdida|asustada|embarazada|sana|viva|varada|refugiada)\b|\bi'?m (?:\w+ )?pregnant\b")
_I_AM_HE = re.compile(r"\b(?:estoy|toy|sigo|quede|me encuentro) (?:\w+ )?(?:solo|atrapado|herido|perdido|asustado|sano|vivo|varado|refugiado)\b(?! (?:con|en|necesito|quiero|tengo|me|hay))")


def _sex(she: re.Pattern, he: re.Pattern, text: str) -> str | None:
    a, b = bool(she.search(text)), bool(he.search(text))
    return "she" if a and not b else "he" if b and not a else None


def _middle(name: str | None) -> list[str]:
    return [t for t in tokens(name)[1:-1] if t in GIVEN]


def doubt(m: Match, sought: dict, found: dict, seeker_text: str, found_text: str, one_sought: bool, self_report: bool) -> Match:
    hard, soft = [], []
    x, y = _middle(sought.get("name")), _middle(found.get("name"))
    if x and y and not any(_same(i, j) for i in x for j in y):
        soft.append("the middle names differ")
    s, f, age = fold(seeker_text), fold(found_text), found.get("age")
    if one_sought and age is not None and sought.get("age") is None:  # with both ages, match.py already compared them
        if _CHILD.search(s) and age >= 18:
            hard.append("they look for a child and this is an adult")
        if _OLD.search(s) and age < 30:
            hard.append("they look for a grandparent and this person is too young")
    if one_sought and self_report:
        a, b = _sex(_SHE, _HE, s), _sex(_I_AM_SHE, _I_AM_HE, f)
        if a and b and a != b:
            soft.append("the messages speak of a man and a woman")
    if hard:
        return Match("low", round(m.score - 0.4, 2), m.reasons + hard)
    if soft:
        return Match("low" if m.level == "low" or len(soft) > 1 else "medium", round(m.score - 0.2, 2), m.reasons + soft)
    return m
