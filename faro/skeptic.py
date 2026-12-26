"""The skeptic: before FARO asks anyone, look for a reason why the two are NOT the same person.

match.py adds up what agrees. This looks only for what does not fit, in the words of both messages. A hard contradiction stops the
question; a soft one lowers the confidence and is shown to the coordinator. It never makes a match stronger.
"""
from __future__ import annotations

import re

from .match import GIVEN, Match, _same, place_words, tokens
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


_CAP = r"(?:(?:San|Santa|Santo|St\.?|El|La|Los|Las|Villa) )?[A-ZÁÉÍÓÚÑ][\w'’-]+(?: (?:de |del |de la |de los |de las )?[A-ZÁÉÍÓÚÑ][\w'’-]+){0,3}"
_HOME = re.compile(rf"\b(?:from|lives? (?:in|at)|living in|resident of|of|vive en|vivía en|vivia en|es de|soy de|residente de|vecin[oa] de|colonia|col\.|barrio|de|del) (?:the |la |el )?(?:colonia |barrio |town of |ciudad de )?({_CAP})|(?:\b\d{{1,3}}|años|anos|yo|yrs)\)?, ({_CAP})(?=\s*(?:[.,;]|$))")
_ROAD = r"(?:st|street|dr|drive|ave|avenue|rd|road|ln|lane|blvd|way|calle|avenida|av|camino|carretera)"
_BUILDING = r"(?:nursing home|home|school|elementary|high|hospital|clinic|hotel|church|shelter|center|mall|asilo|escuela|primaria|secundaria|clinica|iglesia|albergue|refugio|residencia|plaza)"
_JOBS = [re.compile(rf"\b(?:{x})\b") for x in (
    "nurse|rn|enfermer[oa]|nursing", "teacher|maestr[oa]|profesor[a]?|profe", "(?:truck |bus |taxi |cab )?driver|chofer|conductor[a]?|camioner[oa]|taxista|trailer[oa]", "fisherman|fisher|pescador[a]?", "doctor[a]?|physician|medic[oa]", "police(?:man| officer)?|cop|policia",
    "firefighter|fireman|bomber[oa]", "cook|chef|cociner[oa]", "waiter|waitress|meser[oa]", "student|estudiante|alumn[oa]", "carpenter|carpinter[oa]", "electrician|electricista", "plumber|plomer[oa]|fontaner[oa]", "farmer|campesin[oa]|agricultor[a]?", "lawyer|abogad[oa]",
    "engineer|ingenier[oa]", "mechanic|mecanic[oa]", "construction worker|albanil|crane operator|gruer[oa]", "accountant|contador[a]?", "guard|guardia|vigilante", "cashier|cajer[oa]", "baker|panader[oa]", "barber|peluquer[oa]|estilista|hairdresser", "tourist|turista")]

_IN_TOWN = re.compile(rf"(?i:\b(?:{_ROAD}|{_BUILDING})\b\.?,? (?:in|en|de) )({_CAP})|(?<=, )({_CAP})\s*\.?$")


def _homes(text: str, names: list[str]) -> set[str]:
    """Towns and neighborhoods the message gives as home. Streets and buildings are not towns."""
    out, known = set(), {t for n in names for t in tokens(n)}
    for m in [*_HOME.finditer(text), *_IN_TOWN.finditer(text)]:
        place = m.group(1) or m.group(2)
        if not place:
            continue
        after, inside = fold(text[m.end():m.end() + 16]), fold(place)
        if re.match(rf"\W*(?:{_ROAD}|{_BUILDING})\b", after) or re.search(rf"\b(?:{_ROAD}|{_BUILDING})\b", inside) or re.search(rf"\b(?:{_ROAD}|{_BUILDING}) (?:de |del |la |el )*$", fold(text[:m.start(1) if m.group(1) else m.start(2)])):
            continue
        words = place_words(place)
        if words and not words <= known:
            out |= words
    return out


def _jobs(t: str) -> set[int]:
    return {i for i, x in enumerate(_JOBS) if x.search(t)}


def _kind_of_place(t: str, word: str) -> set[str]:
    w = re.escape(word)
    return {k for k, x in (("road", _ROAD), ("building", _BUILDING)) if re.search(rf"\b{w}(?: \w+)? {x}\b|\b{x} (?:de |del |la |el )?(?:\w+ )?{w}\b", t)}


_KIN = [  # what the family says they are, and what makes it impossible
    (re.compile(r"\b(?:mi|my|our|nuestr[oa]) (?:\w+ )?(?:papa|papi|mama|mami|padre|madre|dad|daddy|father|mom|mum|mommy|mother)\b"), re.compile(r"\b(?:no tiene hij[oa]s|sin hij[oa]s|nunca tuvo hij[oa]s|(?:no|without|has no|never had) (?:any )?(?:children|kids|sons|daughters))\b")),
    (re.compile(r"\b(?:mi|my|our|nuestr[oa]) (?:\w+ )?(?:herman[oa]|hermanit[oa]|brother|sister|bro|sis)\b"), re.compile(r"\b(?:hij[oa] unic[oa]|only child|no tiene herman[oa]s|sin herman[oa]s|(?:no|without|has no|never had) (?:any )?(?:siblings|brothers|sisters))\b")),
    (re.compile(r"\b(?:mi|my) (?:espos[oa]|marido|mujer|husband|wife)\b"), re.compile(r"\b(?:solter[oa]|nunca se (?:ha )?casad?[oa]?|(?:is |never )(?:single|married)|unmarried|viud[oa]|widow(?:er|ed)?)\b"))]
_TWIN = re.compile(r"\b(?:twins?|gemel[oa]s?|melliz[oa]s?|cuat[ea]s?)\b")
_YOUNGER, _ELDER = re.compile(r"\b(?:jr|junior|ii|iii)\b|\b(?:el|the) (?:hijo|son)\b"), re.compile(r"\b(?:sr|senior)\b\.?(?= ?(?:,|$|\d))|\b(?:el|the) (?:padre|papa|father)\b")
_SIGNS = [re.compile(rf"\b(?:{x})\b") for x in ("tattoos?|tatuajes?|tatuad[oa]", "glasses|lentes|gafas|anteojos", "beard|barba|barbon", "mustache|bigote", "scars?|cicatri(?:z|ces)", "cane|baston", "wheelchair|silla de ruedas", "walker|andadera|andador", "braces|frenos|brackets", "pregnant|embarazada|expecting",
          "hearing aids?|aparatos? auditivos?|audifonos?", "deaf|sord[oa]", "blind|cieg[oa]", "diabetic|diabetes|diabetic[oa]", "birthmark|lunar", "piercings?|earrings?|aretes?")]
_HAIR = [re.compile(rf"\b(?:{x})\b") for x in ("(?:black|dark|brown)[ -]hair(?:ed)?|pelo (?:negro|oscuro|cafe|castano)|brunette|moren[oa]", "blond[e]?(?:[ -]hair(?:ed)?)?|pelo rubio|rubi[oa]|guer[oa]", "red[ -]hair(?:ed)?|redhead|pelirroj[oa]|pelo rojo", "(?:gray|grey|white)[ -]hair(?:ed)?|canos[oa]|pelo (?:blanco|canoso|gris)", "bald|calv[oa]|pelon")]
_BUILD = [re.compile(r"\b(?:very )?tall\b|\balt[oa]\b"), re.compile(r"\b(?:very )?short\b(?! hair)|\b(?:chaparr[oa]|baj[oa] de estatura|bajit[oa])\b")]


def _signs(s: str, f: str, name: str) -> list[str]:
    """What the family describes and the other message denies."""
    out = []
    for x in _SIGNS:
        for a, b in ((s, f), (f, s)):
            m = x.search(b)
            if x.search(a) and m and re.search(r"\b(?:no|not|without|sin|never|nunca|ningun\w*|doesn'?t (?:have|use|wear)|no (?:tiene|usa|trae|lleva)|any)(?: \w+){0,2} $", b[:m.start()]) and not re.search(r"\b(?:no|not|without|sin|never|nunca|any)(?: \w+){0,2} $", a[:x.search(a).start()]):
                out.append("one message denies what the other describes")
                break
        if out:
            break
    for group in (_HAIR, _BUILD):
        i, j = ({k for k, x in enumerate(group) if x.search(t.replace(name, " "))} for t in (s, f))
        if i and j and not i & j:
            out.append("they do not look the same")
            break
    return out


def apart(sought: dict, found: dict, seeker_text: str, found_text: str) -> list[str]:
    """What the two messages say about home and work, when it does not fit. People are far from home in a disaster, so where they are NOW never counts against them."""
    out, names = [], [x for x in (sought.get("name"), found.get("name")) if x]
    a, b = _homes(seeker_text, names), _homes(found_text, names)
    if a and b and not a & b:
        out.append("they come from different places")
    s, f = fold(seeker_text), fold(found_text)
    for w in a | place_words(" ".join(re.findall(_CAP, seeker_text))):
        if re.search(rf"\b(?:nunca ha (?:ido a|estado en)|never been (?:to|in)|has never been (?:to|in)|not from|no es de)\b [\w ]{{0,20}}\b{re.escape(w)}\b", f):
            out.append("says they were never there")
            break
    i, j = _jobs(s), _jobs(f)
    if i and j and not i & j:
        out.append("the jobs differ")
    if any(a.search(s) and b.search(f) for a, b in _KIN):
        out.append("the family does not fit")
    if bool(_TWIN.search(s)) != bool(_TWIN.search(f)) or _TWIN.search(s) and _TWIN.search(f):
        out.append("one of two twins")
    if _YOUNGER.search(s) and _ELDER.search(f) or _ELDER.search(s) and _YOUNGER.search(f):
        out.append("a father and a son with the same name")
    out += _signs(s, f, fold(sought.get("name") or "-"))
    for w in {x for x in re.findall(r"[a-z]{4,}", s) if x in f} - {t for n in names for t in tokens(n)}:
        x, y = _kind_of_place(s, w), _kind_of_place(f, w)
        if x and y and not x & y:
            out.append("a street and a building with the same name")
            break
    return out


_OLDER = re.compile(r"\b(?:older|elderly|old (?:man|woman|lady)|anciano|anciana|abuelit[oa]|viejit[oa]|adulto mayor|senor mayor|senora mayor)\b")
_NAMELESS = re.compile(r"\b(?:unidentified|sin identificar|no identificad[oa]|unknown (?:man|woman|boy|girl|child)|no sabe su nombre|sin nombre)\b")
_AGE_WORDS = re.compile(r"\b(\d{1,2})\s*(?:-|a|to|o)\s*(\d{1,2})\b(?= ?(?:anos|years|yo))?")


def _roughly(age: int | None, t: str) -> bool:
    if age is None:
        return False
    span = _AGE_WORDS.search(t)
    tens = re.search(r"\b(\d)0s\b|\b(?:unos|como de|about|around|early|late|mid|aprox\w*) (\d{2})", t)
    return bool(span and int(span[1]) - 2 <= age <= int(span[2]) + 2 or tens and abs(age - (int(tens[1]) * 10 + 5 if tens[1] else int(tens[2]))) <= 7 or age >= 60 and _OLDER.search(t))


def nameless(text: str) -> bool:
    return bool(_NAMELESS.search(fold(text)))


def faint(m: Match | None, sought: dict, found: dict | None, seeker_text: str, found_text: str, places: bool) -> list[str] | None:
    """Too little to ask anybody, too much to stay silent: a person of the team should look. None when there is nothing, or when something does not fit."""
    s, f = fold(seeker_text), fold(found_text)
    if set(apart(sought, found or {}, seeker_text, found_text)) - {"one message denies what the other describes"}:  # a cane can be left behind: a person decides
        return None
    rough = _roughly(sought.get("age"), f)
    if m:
        if any("differ" in x or "adult" in x or "young" in x or "man and a woman" in x for x in m.reasons):
            return None
        first = tokens(sought.get("name"))[:1]
        return m.reasons if m.level == "low" and ("age matches" in m.reasons or places or rough or first and first[0] not in GIVEN) else None
    mine = tokens(sought.get("name"))
    if len(mine) > 1:
        for x in re.finditer(r"\b([A-Z])\. ?([A-ZÁÉÍÓÚÑ][\w'-]+)|\b([A-ZÁÉÍÓÚÑ][\w'-]{2,}) ([A-Z])\.", found_text):
            if x[1] and x[1].lower() == mine[0][0] and any(_same(fold(x[2]), y) for y in mine[1:]) or x[3] and _same(fold(x[3]), mine[0]) and any(y[0] == x[4].lower() for y in mine[1:]):
                return ["only a letter of the name is known"]
    if _NAMELESS.search(f) and rough and places:
        return ["nobody knows the name, but age and place fit"]
    return None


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
    if one_sought:
        soft += apart(sought, found, seeker_text, found_text)
    if "says they were never there" in soft:
        hard.append("they were never where the family says")
    if "the family does not fit" in soft:
        hard.append("the family does not fit")
    if hard:
        return Match("low", round(m.score - 0.4, 2), m.reasons + hard)
    if soft:
        return Match("low" if m.level == "low" or len(soft) > 1 else "medium", round(m.score - 0.2, 2), m.reasons + soft)
    return m
