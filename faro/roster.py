"""Read a shelter list: one email, a pasted list, a CSV or the text of a photographed sheet, with many people in it."""
from __future__ import annotations

import re

from .understand import _LOCATION, _STOP, MEDICAL, SEARCH, Understanding, detect_language, fold

MAX_PEOPLE = 500
_BULLET = re.compile(r"^\s*(?:[-*•·▪]|\(?\d{1,3}[.):\-]|\d{1,3}\s+(?=[^\W\d_]))\s*")
_SEP = re.compile(r"\s*[,;|\t]\s*|\s+[-–]\s+|\s{3,}")
_WORDS = re.compile(r"[^\W\d_][^\W\d_'.-]*(?: [^\W\d_][^\W\d_'.-]*){0,5}")
_AGE = re.compile(r"^\(?(\d{1,3})\)?\s*(?:años|anos|a|years?|yrs?|yo|y/o)?\.?$", re.I)
_TAIL_AGE = re.compile(r"^(.*?)[\s(]+(\d{1,3})\)?\s*(?:años|anos|a\.?|years?(?: old)?|yrs?|yo|y/o)?\)?$", re.I)
_HEADINGS = set("refugio albergue shelter escuela school hospital iglesia church lista list listado personas people nombres names total fecha date "
                "zona colonia centro center gimnasio gym estadio stadium hoy today atentamente gracias thanks saludos regards enviado sent".split())
_COLS = {"name": {"nombre", "nombres", "name", "full name", "nombre completo", "first name", "persona"},
         "last": {"apellido", "apellidos", "last name", "surname"}, "age": {"edad", "age"}}


def _is_name(s: str) -> bool:
    if not _WORDS.fullmatch(s) or len(s) < 3:
        return False
    words = [fold(w).strip(".") for w in s.split()]
    return words[0] not in _HEADINGS and not any(w in _STOP and w not in ("de", "del", "la") for w in words)


def _entry(line: str, columns: dict | None) -> dict | None:
    line = _BULLET.sub("", line).strip(" .")
    if not line or len(line) > 120:
        return None
    cells = [c.strip(" \"'") for c in _SEP.split(line)]
    if columns:
        def cell(k):
            return cells[columns[k]] if k in columns and columns[k] < len(cells) else ""
        name = " ".join(x for x in (cell("name"), cell("last")) if x)
        age = _AGE.match(cell("age"))
        return {"name": name, "age": int(age.group(1)) if age and int(age.group(1)) <= 120 else None} if _is_name(name) else None
    name, age = cells[0], None
    rest = cells[1:]
    m = _TAIL_AGE.match(name)
    if m:
        name, age = m.group(1).strip(" ,("), int(m.group(2))
    elif rest and (a := _AGE.match(rest[0])):
        age, rest = int(a.group(1)), rest[1:]
    elif len(rest) > 1 and _is_name(name) and _is_name(rest[0]) and _AGE.match(rest[1]) and "," in line:
        name, age = f"{rest[0]} {name}", int(_AGE.match(rest[1]).group(1))  # "Torres, Diego, 14"
    if not _is_name(name) or (age is not None and age > 120):
        return None
    if age is None and not rest and len(name.split()) < 2:
        return None
    return {"name": name.title() if name.isupper() or name.islower() else name, "age": age}


def read_list(text: str) -> Understanding | None:
    """None unless the message is clearly a list: three people or more, on most of its lines."""
    lines = [x for x in text.replace("\r", "").split("\n") if x.strip()]
    if len(lines) < 3:
        return None
    columns, start = None, 0
    for i, line in enumerate(lines[:6]):
        cells = [fold(c).strip(" \"'") for c in _SEP.split(line.strip())]
        found = {k: cells.index(n) for k, names in _COLS.items() for n in names if n in cells}
        if "name" in found and len(cells) > 1:
            columns, start = found, i + 1
            break
    people, head, skipped = [], lines[:start - 1] if columns else [], 0
    for line in lines[start:]:
        p = _entry(line, columns)
        if p:
            people.append(p)
        elif not people:
            head.append(line)
        else:
            skipped += 1
    body = len(lines) - start - (0 if columns else len(head))
    if len(people) < 3 or len(people) < 0.6 * body or len(head) > 6:
        return None
    title = " ".join(head)
    loc = _LOCATION.search(" en " + title) if title else None
    return Understanding(
        intent="search" if SEARCH.search(fold(title)) else "safe", medical=bool(MEDICAL.search(fold(text))),
        language=detect_language(title or text), people=people[:MAX_PEOPLE], location=loc.group(1).strip() if loc else None,
        source=f"list ({len(people)} people, {skipped} lines not read)")
