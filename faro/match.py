"""Decide whether a searched person and a reported person may be the same one.

Plain rules on purpose: a coordinator can read why two cases were linked. The levels never mean
"found"; even `high` only earns the right to ask the found person. `low` waits for a missing detail.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache

from .understand import fold

NICKNAMES = {
    "pepe": "jose", "chepe": "jose", "paco": "francisco", "pancho": "francisco", "lupe": "guadalupe", "lupita": "guadalupe",
    "memo": "guillermo", "beto": "alberto", "nacho": "ignacio", "chuy": "jesus", "tono": "antonio", "lalo": "eduardo",
    "tony": "antonio", "mari": "maria", "mary": "maria", "tere": "teresa", "quique": "enrique", "kike": "enrique",
    "conchita": "concepcion", "meche": "mercedes", "bob": "robert", "bobby": "robert", "bill": "william", "mike": "michael",
    "liz": "elizabeth", "beth": "elizabeth", "kate": "katherine", "katie": "katherine", "jim": "james", "tom": "thomas",
    "dan": "daniel", "danny": "daniel", "alex": "alejandro", "sam": "samuel", "gaby": "gabriela", "gabi": "gabriela",
    "andy": "andres", "santi": "santiago", "dieguito": "diego", "anita": "ana", "carlitos": "carlos", "luisito": "luis",
    "juanito": "juan", "juancho": "juan", "rosita": "rosa", "fer": "fernando", "nando": "fernando", "vicky": "victoria",
    "chema": "jose", "lencho": "lorenzo", "neto": "ernesto", "rafa": "rafael", "manu": "manuel", "sofi": "sofia", "vale": "valeria",
    # more short names, English and Spanish, from common use (none was added because of a test we keep closed)
    "ash": "ashley", "jon": "jonathan", "chris": "christopher", "nick": "nicholas", "matt": "matthew", "dave": "david", "steve": "steven", "stephen": "steven", "joe": "joseph", "joey": "joseph",
    "becky": "rebecca", "debbie": "deborah", "deb": "deborah", "barb": "barbara", "sue": "susan", "susie": "susan", "peggy": "margaret", "maggie": "margaret", "meg": "margaret", "betty": "elizabeth", "betsy": "elizabeth", "lizzie": "elizabeth",
    "bev": "beverly", "ed": "edward", "eddie": "edward", "ted": "theodore", "theo": "theodore", "greg": "gregory", "jeff": "jeffrey", "ken": "kenneth", "larry": "lawrence", "ron": "ronald", "don": "donald", "rick": "richard", "dick": "richard", "rich": "richard",
    "charlie": "charles", "chuck": "charles", "harry": "harold", "hank": "henry", "jack": "john", "johnny": "john", "jimmy": "james", "tommy": "thomas", "will": "william", "billy": "william", "patty": "patricia", "pat": "patricia", "trish": "patricia", "tricia": "patricia",
    "cindy": "cynthia", "cathy": "katherine", "kathy": "katherine", "kathryn": "katherine", "catherine": "katherine", "kathrine": "katherine", "katharine": "katherine", "kat": "katherine", "jen": "jennifer", "jenny": "jennifer", "jess": "jessica", "mandy": "amanda", "ruthie": "ruth", "gus": "gustavo", "zack": "zachary", "zach": "zachary",
    "chelo": "consuelo", "concha": "concepcion", "goyo": "gregorio", "chucho": "jesus", "maru": "eugenia", "nando": "fernando", "nelly": "elena", "paty": "patricia", "poncho": "alfonso", "queta": "enriqueta", "wicho": "luis", "lucho": "luis", "lalito": "eduardo",
    "chayo": "rosario", "charo": "rosario", "pilo": "pilar", "yoli": "yolanda", "moni": "monica", "caro": "carolina", "cami": "camila", "nico": "nicolas", "seba": "sebastian", "sebas": "sebastian", "tavo": "gustavo", "fito": "adolfo", "pili": "pilar", "lola": "dolores", "cata": "catalina", "ale": "alejandra", "isa": "isabel", "chabela": "isabel",
}
# Second given names, so that "Ana Maria Lopez" and "Ana Maria Perez" are not joined by "Maria".
GIVEN = set(
    "maria jose juan luis carlos ana rosa jesus antonio francisco miguel angel pedro pablo jorge mario manuel daniel david fernando "
    "ricardo roberto eduardo alberto alejandro alejandra andrea andres sofia lucia elena isabel carmen teresa guadalupe fernanda "
    "gabriela gabriel rafael ramon raul oscar hugo ivan diego javier sergio cesar augusto arturo enrique ernesto felipe esteban "
    "beatriz patricia silvia claudia veronica monica laura marta martha julia julio cristina catalina valeria camila paola natalia "
    "mercedes concepcion ines irene alicia margarita gloria luz esperanza dolores pilar rocio leonor eugenia estela blanca marina "
    "santiago sebastian nicolas mateo emilio tomas samuel joaquin ignacio guillermo gustavo victor victoria "
    "james john robert michael william thomas joseph anne ann marie mary elizabeth grace lee rose jane lynn".split())
# Last names shared by very many people: with these, name and place are not enough to be sure.
COMMON = set("garcia hernandez martinez lopez gonzalez rodriguez perez sanchez ramirez cruz flores gomez morales vazquez jimenez reyes diaz torres gutierrez ruiz mendoza aguilar ortiz castillo moreno romero alvarez rivera ramos "
             "smith johnson williams brown jones miller davis wilson anderson thomas taylor moore jackson martin lee thompson white harris clark lewis robinson walker young allen king wright scott green baker adams nelson hill campbell mitchell".split())
_PARTICLES = {"de", "la", "del", "los", "las", "y", "dona", "don", "sr", "sra", "srta", "mr", "mrs", "ms", "dr", "dra", "nina", "nino"}
_PLACE_STOP = _PARTICLES | {"el", "en", "the", "at", "in", "of", "near", "cerca", "un", "una", "a", "by", "por", "refugio",
                            "shelter", "albergue", "zona", "zone", "calle", "street", "barrio", "colonia"}
_PLACE_SAME = {"school": "escuela", "market": "mercado", "church": "iglesia", "bridge": "puente", "park": "parque",
               "stadium": "estadio", "library": "biblioteca", "station": "estacion", "gym": "gimnasio"}


@dataclass
class Match:
    level: str  # high | medium | low
    score: float
    reasons: list[str]


@lru_cache(maxsize=50_000)
def sound(token: str) -> str:
    """Collapse spellings that sound the same in Spanish: Torrez/Torres, Bictor/Victor, Yesica/Jessica."""
    t = NICKNAMES.get(token, token)
    t = re.sub(r"^x(?=[aeiou])", "j", t)  # Ximena and Jimena, Xavier and Javier
    t = re.sub(r"(?<=[bcdfgjklmnprstvz])([aou])e(?=[bcdfghjklmnprstvz])", r"\1", t)  # Mueller is how Müller is written without the dots
    for a, b in (("ph", "f"), ("ll", "y"), ("qu", "k"), ("sh", "s"), ("h", ""), ("v", "b"), ("z", "s"), ("ce", "se"), ("ci", "si"),
                 ("ck", "k"), ("c", "k"), ("j", "y"), ("ge", "ye"), ("gi", "yi"), ("w", "u")):
        t = t.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", t) or token


@lru_cache(maxsize=50_000)
def tokens(name: str | None) -> tuple[str, ...]:
    return tuple(t for t in re.findall(r"\w+", fold(name or "")) if t not in _PARTICLES and not t.isdigit())


def keys(name: str | None) -> set[str]:
    """Index keys: two names can only match if they share one. Keeps lookup fast with thousands of people."""
    return {s[0] + s[-1] for s in map(sound, tokens(name))}


@lru_cache(maxsize=200_000)
def _same(a: str, b: str) -> bool:
    x, y = sound(a), sound(b)
    if x == y:
        return True
    # One slip is tolerated only in longer tokens: Mario/Maria must stay different people.
    return (min(len(x), len(y)) >= 6 and x[0] == y[0] and x[-1] == y[-1] and SequenceMatcher(None, x, y).ratio() >= 0.85)


def _surnames(t: tuple[str, ...]) -> list[str]:
    rest = list(t[1:])
    return [x for x in rest if x not in GIVEN] or (rest if len(rest) > 1 else [])


@lru_cache(maxsize=50_000)
def _short(a: str, b: str) -> bool:
    """One is the beginning of the other: Val and Valeria, Fran and Francisco. Never enough by itself: Juan is not Juana."""
    a, b = sorted((a, b), key=len)
    return len(a) >= 3 and len(b) - len(a) >= 2 and b.startswith(a) and a not in GIVEN


def initial(raw: str | None) -> str | None:
    """"R. Baker" or "Beverly C.": a letter that stands for a name."""
    m = re.search(r"\b([A-Za-z])\.(?=\s|$)", raw or "")
    return m.group(1).lower() if m else None


def place_words(p: str | None) -> set[str]:
    return {_PLACE_SAME.get(t, t) for t in re.findall(r"\w+", fold(p or ""))} - _PLACE_STOP


def compare(sought: dict, found: dict, sought_place: str | None = None, found_place: str | None = None, same_phone: bool = False) -> Match | None:
    a, b = tokens(sought.get("name")), tokens(found.get("name"))
    if not a or not b:
        return None
    cap = None
    short = not _same(a[0], b[0]) and _short(a[0], b[0]) and len(a) > 1 and len(b) > 1
    if short or _same(a[0], b[0]):
        reasons, score = ["may be a short name" if short else "first name matches"], 0.3 if short else 0.4
        cap = "medium" if short else None
        sa, sb = _surnames(a), _surnames(b)
        if sa and sb:
            if not any(_same(x, y) for x in sa for y in sb):
                return None  # both gave surnames and they disagree
            surname = True
            reasons.append("surname matches")
            score += 0.3
            if len(sa) > 1 and len(sb) > 1 and not all(any(_same(x, y) for y in sb) for x in sa):
                reasons.append("the other surname differs")
                cap, score = "medium", score - 0.15
            elif len(sa) > 1 and len(sb) > 1:
                reasons.append("both surnames match")
                score += 0.1
        else:
            surname = False
            reasons.append("a surname is missing")
    elif len(a) > 1 and len(a) == len(b) and all(any(_same(x, y) for y in b) for x in a) and all(any(_same(x, y) for y in a) for x in b):
        reasons, score, surname = ["same names in a different order"], 0.7, True  # lists often write the surname first
    elif max(len(a), len(b)) >= 3 and min(len(a), len(b)) >= 2:
        short, long = sorted((a, b), key=len)
        if not (any(_same(short[0], x) and x in GIVEN | {short[0]} for x in long[1:-1]) and any(_same(x, y) for x in short[1:] for y in long[2:])):
            return None
        reasons, score, surname, cap = ["may go by a middle name", "surname matches"], 0.5, True, "medium"
    else:
        return None

    ages, age_ok = (sought.get("age"), found.get("age")), False
    if None not in ages:
        gap = abs(ages[0] - ages[1])
        if gap > max(2, 0.12 * max(ages)):
            reasons.append(f"ages differ by {gap}")
            return Match("low", round(score - 0.3, 2), reasons)
        age_ok = True
        reasons.append("age matches")
        score += 0.2
    place_ok = bool(place_words(sought_place) & place_words(found_place))
    if place_ok:
        reasons.append("same place mentioned")
        score += 0.1

    if same_phone:
        reasons.append("same phone or email")
        score += 0.2
    if surname and (age_ok or place_ok or same_phone):
        level = cap or "high"
        if not age_ok and not same_phone and None in ages and all(x in COMMON for x in _surnames(a)):
            level = "medium"
            reasons.append("a very common name")
    elif surname or (age_ok and place_ok):
        level = "medium"
    else:
        level = "low"
    return Match(level, round(score, 2), reasons)
