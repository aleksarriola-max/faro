"""Turn a panicked email into structured facts.

The trained model proposes; this module validates. Two guarantees hold whatever the model says:
a message is never dropped (rules take over if the model fails), and a medical signal found by
the rules can raise a case but the model can never lower it.
"""
from __future__ import annotations

import json
import logging
import re
import unicodedata
from dataclasses import asdict, dataclass, field

import httpx

log = logging.getLogger("faro.understand")

INTENTS = ("safe", "help", "medical", "search", "offer", "other")

SYSTEM_PROMPT = (
    "You read emails sent after a disaster, in Spanish, English or both. Return only JSON with keys: "
    "intent (safe|help|medical|search|offer|other), medical (true if anyone's health is at risk), "
    "language (es|en), reporter (name of the writer or null), "
    "people (list of {name, age}: who is safe, needs help or is being searched for; not the writer of a search), "
    "location (as written, or null), contact (phone or email as written, or null). "
    "Never guess: use null or an empty list when the message does not say it."
)


@dataclass
class Understanding:
    intent: str = "other"
    medical: bool = False
    language: str = "es"
    reporter: str | None = None
    people: list[dict] = field(default_factory=list)
    location: str | None = None
    contact: str | None = None
    source: str = "rules"
    unsure: bool = False
    age_hint: int | None = field(default=None, repr=False)

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k != "age_hint"}


def fold(text: str) -> str:
    """Lowercase and strip accents."""
    text = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


# --------------------------------------------------------------------------- rules

MEDICAL = re.compile(
    r"insulin|sangr|bleed|blood|respira|breath|infart|heart attack|convuls|seizure|inconsci|unconscious|"
    r"desmay|faint|fractur|broken (?:leg|arm|hip)|quemad|burn(?:ed|s|t)|oxigen|oxygen|dialisis|dialysis|"
    r"herid|injur|wound|dolor (?:de|en el) pecho|chest pain|parto|in labor|giving birth|contraccion|contractions|"
    r"asma|asthma|inhal|epilep|diabet|ambulanc|medico|medic\b|doctor|medicina|medicine|medication|fiebre|fever|"
    r"deshidrat|dehydrat|embarazad|pregnant"
)
# Kept apart from everything else: only a person may talk to a family about a death.
DEATH = re.compile(
    r"\b(?:murio|murieron|fallecio|fallecid[oa]s?|cadaver(?:es)?|sin vida|died|deceased|passed away|killed|body of|bodies|lifeless)\b|"
    r"\b(?:esta|estan|encontraron|encontramos|vi) (?:\w+ ){0,3}?muert[oa]s?\b(?! de (?:miedo|hambre|sed|frio|cansancio|sueno))|"
    r"\b(?:he|she|they|is|was|are|were|found \w+) (?:is |are |was |were )?dead\b"
)
SELF_HARM = re.compile(r"quiero morir|matarme|quitarme la vida|suicid|kill myself|want to die|end my life|hurt myself")
SEARCH = re.compile(
    r"\bbusc|no (?:lo |la |los |las )?encuentr|no (?:me )?contesta|no aparece|desaparecid|"
    r"alguien (?:ha visto|sabe|vio)|han visto|no se nada de|sin noticias de|"
    r"looking for|search(?:ing)? for|can'?t find|cant reach|can'?t reach|missing|has anyone seen|"
    r"any(?:one| ?body) (?:seen|know)|haven'?t heard from|not answering|trying to find|no word from"
)
SAFE = re.compile(
    r"\b(?:estoy|estamos|esta|estan|toy|tamos) (?:todos? |todas? )?(?:muy )?(?:bien|a salvo|vivos?|vivas?|sanos?)|a salvo|sin heridas|"
    r"\b(?:i'?m|im|i am|we'?re|we are|he is|she is|he'?s|she'?s|they are) (?:all )?(?:ok|okay|safe|alive|fine|unhurt)|"
    r"\bsafe at|\bmade it (?:out|to)|llegamos (?:bien|al)|\bvi a\b|\bi saw\b"
)
OFFER = re.compile(
    r"\bofrez|\bofrec|puedo (?:llevar|recibir|ayudar|donar|prestar)|podemos (?:llevar|recibir|ayudar|donar)|"
    r"tengo (?:espacio|cuartos?|camioneta|lugar|comida para)|\bdono|\bdonar|voluntari|"
    r"\bi can (?:take|host|drive|give|help|offer|bring)|we can (?:take|host|drive|give|help|offer|bring)|"
    r"\boffer|volunteer|spare room|donat|have (?:room|space) for"
)
HELP = re.compile(
    r"ayud|auxilio|socorro|necesit|atrapad|sin agua|sin comida|sin luz|rescat|nos falta|se esta inundando|agua subiendo|"
    r"\bhelp|\bneed|trapped|stuck|no water|no food|rescue|water (?:is )?rising|running out|stranded"
)
SPANISH = re.compile(
    r"\b(?:el|la|los|las|de|que|en|mi|mis|esta|estoy|estamos|soy|busco|con|por|una?|necesito|necesitamos|hijo|hija|mama|papa|bien|no|y|se|su)\b"
)
ENGLISH = re.compile(
    r"\b(?:the|and|my|is|are|we|i|im|at|for|with|in|of|need|looking|son|daughter|mom|dad|safe|have|has|was|he|she|a|to)\b"
)
_NAME = r"([A-ZÁÉÍÓÚÑ][\wáéíóúñü'-]+(?:\s+(?:de\s+la\s+|de\s+|del\s+)?[A-ZÁÉÍÓÚÑ][\wáéíóúñü'-]+){0,3})"
_REPORTER = re.compile(r"(?:\b[Ss]oy|[Mm]e llamo|[Mm]i nombre es|\b[Aa]tte\.?|[Tt]his is|[Mm]y name is|\bI'?m|\bI am)[\s,:]+" + _NAME)
_RELATION = (
    r"(?:hij[oa]|mam[aá]|pap[aá]|madre|padre|herman[oa]|abuel[oa]|t[ií][oa]|prim[oa]|espos[oa]|novi[oa]|amig[oa]|"
    r"sobrin[oa]|niet[oa]|vecin[oa]|son|daughter|mom|mother|dad|father|brother|sister|grandmother|grandfather|"
    r"grandma|grandpa|aunt|uncle|cousin|wife|husband|friend|neighbou?r|nephew|niece)"
)
_PERSON = re.compile(
    r"(?:\b[Bb]usc\w+ a|\b[Vv]i a|[Ll]ooking for|[Ss]earching for|[Ff]ind|[Ss]een|[Hh]eard from|[Rr]each|I saw|"
    r"[Ss]e llama|[Nn]amed?|called|" + _RELATION + r")[\s,:]+(?:(?:a|to|my|mi|is)\s+)?(?:" + _RELATION + r"[\s,:]+)?" + _NAME
)
_AGE = re.compile(r"\b(\d{1,3})\s*(?:años|anos|añitos|a[nñ]os? de edad|years?(?: old)?|yrs?|yo\b|y/o)|\b(?:age|aged|edad)[\s:]+(\d{1,3})", re.I)
_PHONE = re.compile(r"\+?\d[\d\s().-]{6,}\d")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_LOCATION = re.compile(
    r"\b(?:en|por|cerca de|x|at|in|near|by)\s+((?:el|la|los|las|the|un|una|a)?\s*"
    r"(?:refugio|albergue|escuela|mercado|iglesia|hospital|parque|puente|colonia|barrio|zona|estadio|terminal|calle|avenida|"
    r"shelter|school|market|church|park|bridge|stadium|station|street|library|gym|centro|edificio|building)"
    r"(?:\s+(?!con\b|with\b|y\b|and\b|no\b|pero\b|but\b|desde\b|since\b)[\wáéíóúñü']+){0,4})", re.I)
_NOT_NAMES = {"Hola", "Ayuda", "Por", "Hi", "Hello", "Please", "Help", "Safe", "Ok", "Bien", "Looking", "Trapped", "Stuck", "At", "In", "Alive", "Fine", "Okay"}


_STOP = set(
    "estoy esta estamos bien tengo tiene busco buscando de en y con el la los las a mi mis no que por x se su un una "
    "vivo viva salvo safe ok okay im i am is are was at in on and with my the from years old age anos edad "
    "looking for he she they we trapped stuck hurt fine alive here desde ayer hace necesito necesitamos need please "
    "por favor porfa urge hoy ya pero but estaba iba andaba trabaja vive lives last seen ultima vez del al medico diabetic "
    "enfermera voluntario volunteer nurse doctor hijo hija mama papa hermano hermana son daughter mom dad brother sister".split()
)
_SELF_LOWER = re.compile(r"\b(?:soy|me llamo|mi nombre es|this is|my name is)\s+")
_SOUGHT_LOWER = re.compile(
    r"\b(?:busco|buscando|vi|looking for|searching for|i saw|seen|encuentro)\s+(?:a\s+)?(?:(?:mi|my)\s+)?(?:" + _RELATION + r"\s+)?")


def _lower_name(pattern: re.Pattern, text: str) -> str | None:
    """People on a phone skip capitals: read up to three words after the cue, until a word that is not a name."""
    m = pattern.search(text.lower())
    if not m:
        return None
    out = []
    for w in re.finditer(r"([^\W\d_]+)([.,;:!?]?)", text[m.end():m.end() + 60]):
        if fold(w.group(1)) in _STOP or len(out) == 3 or re.search(r"\d", text[m.end():m.end() + w.start()]):
            break
        out.append(w.group(1))
        if w.group(2):
            break
    return " ".join(x.capitalize() for x in out) or None


def detect_language(text: str) -> str:
    t = fold(text)
    es, en = len(SPANISH.findall(t)), len(ENGLISH.findall(t))
    if re.search(r"[ñ¿¡áéíóú]", text.lower()):
        es += 1
    return "en" if en > es else "es"


def medical_signal(text: str) -> bool:
    t = fold(text)
    return bool(MEDICAL.search(t) or SELF_HARM.search(t))


_THING_DIED = re.compile(r"\b(?:phone|battery|elevator|line|car|radio|power|signal|telefono|bateria|celular|linea)\b (?:is |was |esta )?(?:dead|died|muert[oa]|murio)|se (?:me )?murio (?:el|la) (?:telefono|bateria|celular)")


def death_signal(text: str) -> bool:
    return bool(DEATH.search(_THING_DIED.sub(" ", fold(text))))


def _clean_name(raw: str | None) -> str | None:
    if not raw:
        return None
    parts = raw.split()
    if parts[0] in _NOT_NAMES:
        return None
    return " ".join(parts)


def by_rules(text: str) -> Understanding:
    """Transparent baseline: the number the trained model has to beat, and the fallback if it is down."""
    t = fold(text)
    medical = medical_signal(text)
    if SEARCH.search(t):
        intent = "search"
    elif OFFER.search(t):
        intent = "offer"
    elif medical and not SAFE.search(t):
        intent = "medical"
    elif HELP.search(t):
        intent = "medical" if medical else "help"
    elif SAFE.search(t):
        intent = "safe"
    elif medical:
        intent = "medical"
    else:
        intent = "other"

    m = _REPORTER.search(text)
    reporter = (_clean_name(m.group(1)) if m else None) or _lower_name(_SELF_LOWER, text)
    names = [n for n in (_clean_name(x) for x in _PERSON.findall(text)) if n and n != reporter]
    if not names:
        extra = _lower_name(_SOUGHT_LOWER, text)
        names = [extra] if extra and extra != reporter else []
    if intent in ("safe", "help", "medical") and not names and reporter:
        names = [reporter]
    a = _AGE.search(text)
    age = int(next(g for g in a.groups() if g)) if a else None
    if age is None and names:  # "Diego Torres, 14"
        near = re.search(re.escape(names[0]) + r"[\s,(]+(\d{1,3})\b(?![-\d])", text, re.I)
        age = int(near.group(1)) if near and int(near.group(1)) <= 120 else None
    people = [{"name": n, "age": None} for n in dict.fromkeys(names)]
    if people:
        people[0]["age"] = age
    elif age is not None and intent == "search":
        people = [{"name": None, "age": age}]
    loc = _LOCATION.search(text)
    contact = _EMAIL.search(text) or _PHONE.search(text)
    return Understanding(
        intent=intent, medical=medical and intent not in ("offer", "other"), language=detect_language(text),
        reporter=reporter, people=people, location=loc.group(1).strip() if loc else None,
        contact=contact.group(0).strip() if contact else None, age_hint=age,
    )


# --------------------------------------------------------------------------- trained model

def _text_or_none(value, limit=160) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip()
    return value[:limit] if value and value.lower() not in ("null", "none", "unknown") else None


def _supported(value: str | None, source: str) -> str | None:
    """Keep an extracted value only if its words are in the message: no invented names or places."""
    if not value:
        return None
    words, have = re.findall(r"\w+", fold(value)), set(re.findall(r"\w+", fold(source)))
    return value if words and all(w in have for w in words) else None


def parse_model_output(raw: str, text: str) -> Understanding:
    """Validate a completion. Raises ValueError if it is unusable."""
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object in completion")
    data = json.loads(raw[start:end + 1])
    if not isinstance(data, dict) or data.get("intent") not in INTENTS:
        raise ValueError("unknown intent")
    people = []
    for p in data.get("people") or []:
        if not isinstance(p, dict):
            continue
        name = _supported(_text_or_none(p.get("name"), 80), text)
        age = p.get("age")
        age = age if isinstance(age, int) and not isinstance(age, bool) and 0 <= age <= 120 and str(age) in text else None
        if name or age is not None:
            people.append({"name": name, "age": age})
    language = data.get("language")
    return Understanding(
        intent=data["intent"], medical=data.get("medical") is True or data["intent"] == "medical",
        language=language if language in ("es", "en") else detect_language(text),
        reporter=_supported(_text_or_none(data.get("reporter"), 80), text), people=people[:10],
        location=_supported(_text_or_none(data.get("location")), text),
        contact=_supported(_text_or_none(data.get("contact"), 80), text), source="model",
    )


def _with_context(u: Understanding, text: str) -> Understanding:
    """Names and places from the tagger, which reads context; the rules fill in what it leaves empty."""
    from .tagger import spans
    found = spans(text)
    if not found:
        return u
    def tidy(v):
        v = re.sub(r"(?i)^(?:name'?s|don|doña|mr\.?|mrs\.?|ms\.?|sra?\.?)\s+(?=\w)", "", v)
        return v.title() if v.islower() or v.isupper() else v
    if found["R"]:
        u.reporter = tidy(found["R"][0][0])
    if found["L"]:
        u.location = max((x[0] for x in found["L"]), key=len)
    rows = [(tidy(v), a, b) for v, a, b in found["P"]]
    if u.intent in ("safe", "help", "medical") and found["R"] and (not rows or (u.intent == "safe" and _PLURAL.search(fold(text)))):
        rows = [(u.reporter, *found["R"][0][1:])] + rows
    if rows:
        ages = [(int(next(g for g in m.groups() if g)), m.start()) for m in _AGE.finditer(text)]
        ages += [(int(m.group(1)), m.start(1)) for m in _BARE_AGE.finditer(text) if any(0 <= m.start() - b <= 1 for _, _, b in rows)]
        people, taken = [], set()
        for name, a, b in rows:
            near = sorted((abs(pos - b), age) for age, pos in ages if pos not in taken and age <= 120)
            age = near[0][1] if near and near[0][0] < 60 else None
            if age is not None:
                taken.add(next(pos for x, pos in ages if x == age))
            if name not in [p["name"] for p in people]:
                people.append({"name": name, "age": age})
        u.people = people
    elif u.intent not in ("safe", "help", "medical", "search"):
        u.people = []
    return u


_PLURAL = re.compile(r"\b(?:estamos|salimos|llegamos|nosotros|somos|we|we're|us|both)\b")
_BARE_AGE = re.compile(r"[\s,(]{1,3}(\d{1,3})\b(?![-\d:])")
MEDICAL_DOUBT = 0.15


def read_offline(text: str) -> Understanding:
    """What FARO uses without the trained model: a small classifier for the intent, a small tagger for names and places, rules for the rest."""
    from .local_reader import classify
    u, guess = by_rules(text), classify(text)
    if guess:
        intent, sure, risk = guess
        if sure < 0.4 and u.intent != "other":
            intent = u.intent
        calm = intent in ("offer", "other")
        u.medical = intent == "medical" or (not calm and (u.medical or medical_signal(text) or risk >= MEDICAL_DOUBT))  # a false alarm costs a minute
        u.intent, u.unsure, u.source = intent, sure < 0.5, "built-in reader"
        if intent in ("safe", "help", "medical") and not u.people and u.reporter:
            u.people = [{"name": u.reporter, "age": u.age_hint}]
    return _with_context(u, text)


class Understander:
    """Calls any OpenAI-compatible endpoint serving the trained weights. Without one, uses rules."""

    def __init__(self, base_url: str = "", model: str = "", api_key: str = "", timeout: float = 45):
        self.base_url, self.model, self.api_key, self.timeout = base_url.rstrip("/"), model, api_key, timeout

    @property
    def name(self) -> str:
        return self.model if self.base_url and self.model else "built-in reader"

    def ask_model(self, text: str) -> Understanding:
        r = httpx.post(
            f"{self.base_url}/chat/completions", timeout=self.timeout,
            headers={"Authorization": f"Bearer {self.api_key}"} if self.api_key else {},
            json={"model": self.model, "temperature": 0, "max_tokens": 400,
                  "messages": [{"role": "user", "content": f"{SYSTEM_PROMPT}\n\nEmail:\n{text}"}]},  # same shape as data/train.jsonl
        )
        r.raise_for_status()
        return parse_model_output(r.json()["choices"][0]["message"]["content"], text)

    def __call__(self, text: str) -> Understanding:
        from .roster import read_list  # here to avoid a circular import
        listed = read_list(text)
        if listed:
            return listed
        text = text.strip()[:4000]
        if not (self.base_url and self.model):
            return read_offline(text)
        try:
            u = self.ask_model(text)
        except Exception as e:  # the case must survive any model failure
            log.warning("model failed, using rules: %s", type(e).__name__)
            u = read_offline(text)
            u.source += " (trained model unavailable)"
            return u
        if u.intent not in ("offer", "other") and not u.medical and medical_signal(text):
            u.medical, u.source = True, "model + medical safety net"
        return u
