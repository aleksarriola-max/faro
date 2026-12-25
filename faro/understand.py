"""Turn a panicked email into structured facts.

The trained model proposes; this module validates. Two guarantees hold whatever the model says:
a message is never dropped (rules take over if the model fails), and a medical signal found by
the rules can raise a case but the model can never lower it.
"""
from __future__ import annotations

import functools
import json
import logging
import re
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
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
    doubt: bool = False  # someone may be hurt, sick or trapped: a person reads this one early, and FARO asks
    age_hint: int | None = field(default=None, repr=False)

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k != "age_hint"}


def fold(text: str) -> str:
    """Lowercase and strip accents."""
    text = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


# --------------------------------------------------------------------------- rules

MEDICAL = re.compile(
    r"insulin|sangr|bleed|blood|respira|breath|infart|heart attack|convuls|seizure|incon[sc]+i|inconc?ien|unconsc|"
    r"desmay|faint|fractur|broken (?:leg|arm|hip)|quemad|burn(?:ed|s|t)|oxigen|oxygen|dialisis|dialysis|"
    r"herid|injur|wound|dolor (?:de|en el) pecho|chest pain|parto|in labor|giving birth|contraccion|contractions|"
    r"asma|asthma|inhal|epilep|diabet|ambulanc|medico|medic\b|doctor|medicina|medicine|medication|fiebre|fever|"
    r"deshidrat|dehydrat|embarazad|pregnant|"
    r"\b(?:is|are|am|i'?m|we'?re|getting|got|falling|fallen|feel(?:ing)?|become|very|quite|babies|children|kids) (?:\w+ )?(?:sick|ill)\b|\bsick (?:people|child|children|bab(?:y|ies)|kids?)|diarr|pneumon|\binfect(?:ion|ed)|blood pressure|"
    r"\b(?:medical|first aid|health ?care|\bmedec\w+|medicat\w+|clinics?)\b|need (?:a |an )?(?:doctors?|hospital|nurse)|(?:where|which|what|find|nearest|closest)[^.]{0,30}hospital|(?:donde|que)[^.]{0,25}hospital|health (?:services?|cent(?:er|re)s?|problems?)|"
    r"\bdying\b(?! (?:of|from|with) (?:hunger|hunber|starv\w+|thirst|cold|boredom))|almost dead|traumati[sz]|shivering|hypotherm|hipoterm|tiritando|psyc?h\w*log|psychiatr|psicolog|psiquiatr|(?:lost|losing) (?:his|her|my|their) (?:mind|reason)|perdi\w* la razon|mental(?:ly)? (?:health|ill\w*|confus\w+|problems?)|salud mental|saude mental|sante mentale|\b(?:i|we|he|she|they|is|are|was|got|am|badly|seriously|been|child|son|daughter|baby) (?:\w+ )?hurt\b|atencion medica|primeros auxilios|neumon|\binfeccion|atendimento medico|primeiros socorros|soins medicaux|premiers secours|"
    r"sangue|ferid[oa]|machucad|falta de ar|dor (?:no|de) peito|desidrat|gravida\b|queimad|desmai|remedio|"
    r"saign|bless[eu]|mal a la poitrine|evanoui|enceinte|brule|deshydrat|medicament|crise cardiaque|accouch"
)
# Kept apart from everything else: only a person may talk to a family about a death.
DEATH = re.compile(
    r"\b(?:paso a mejor vida|(?:descans\w+|repos\w+) en pa(?:z|ix)|descans\w+ em paz|rest in peace|(?:se (?:nos|me) fue|se fue) (?:al cielo|con dios|para siempre)|(?:enterramos|sepultamos|enterraron|velorio|sepelio|funeral\w*|obseques|enterrement))\b|"
    r"\b(?:no longer with us|passed (?:in|during|peacefully|last|this)|(?:did not|didn'?t|won'?t) (?:make it )?(?:through|past) the night|(?:buried|bury|burying) (?:my|our|his|her|him|them)|gone to heaven|(?:went|is|are) (?:to|in|with) (?:heaven|god) now|"
    r"nao resistiu|partiu (?:ontem|hoje|esta|de madrugada)|foi para o ceu|nous a(?:vons)? quittes|(?:s'est|s'etait) eteinte?|avons enterre)\b|"
    r"\b(?:murio|murieron|fallecio|fallecid[oa]s?|cadaver(?:es)?|sin vida|died|deceased|passed away|killed|body of|bodies|lifeless)\b|"
    r"\b(?:esta|estan|encontraron|encontramos|vi) (?:\w+ ){0,3}?muert[oa]s?\b(?! de (?:miedo|hambre|sed|frio|cansancio|sueno))|"
    r"\b(?:he|she|they|is|was|are|were|found \w+) (?:is |are |was |were )?dead\b|"
    r"\b(?:morreu|morreram|faleceu|faleceram|falecid[oa]s?)\b(?! de (?:medo|fome|rir|cansaco|sono|sede|frio))|\b(?:o )?corpo (?:do|da|de)\b|esta(?:o)? mort[oa]s?\b(?! de)|"
    r"\bdecede[es]*\b|\b(?:il|elle|ils|elles|on|\w+) (?:est|sont) morte?s?\b(?! de (?:peur|faim|fatigue|soif|froid|rire))|\ble corps (?:de|du)\b|sans vie|"
    # counted: "al menos 39 muertos", "ya van 50 muertos", "mais 3 mortes", "35 morts"
    r"\b(?:\d[\d.,]*|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|varios|varias|muchos|muchas|dois|duas|quatro|sete|oito|nove|dez|muitos|muitas|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|plusieurs) (?:\w+ )?(?:muert[oa]s|mort[oea]s|morts|fallecid[oa]s|fallecimientos)\b(?! de (?:miedo|hambre|sed|frio|risa|sueno|cansancio|medo|fome|rir|frio|sono|cansaco|peur|faim|froid|rire|fatigue))|"
    r"(?<!dia de )(?<!noche de )\b(?:los muertos|os mortos|les morts)\b(?! de )|(?<!se )(?<!me )\b(?:muertos y heridos|mortos e feridos|morts et (?:des )?blesses|muere[n]?|fallece[n]?|acaba(?:n)? de (?:morir|fallecer)|acaba(?:m)? de (?:morrer|falecer)|vient de mourir)\b(?! de (?:miedo|hambre|sed|frio|risa|sueno|cansancio|medo|fome|rir|sono|cansaco))|"
    r"\b(?:numero|cifra|saldo|total|calculo|nombre) (?:de|des) (?:los |las |personas |pessoas )?(?:muert[oa]s|mort[oea]s|morts|fallecid[oa]s|victimas (?:mortales|fatais))\b|\bmata a(?:o menos|l menos)? \d|"
    # after opening the first exam: 52 people have lost their life, it claimed the lives of 39, quake kills dozens, bodies found
    r"\b(?:han?|haber|hubiera) perdido la vida|cobr\w+ (?:ya )?(?:la|las) vidas?|(?:perd\w+|perda de|segado|ceif\w+) (?:\w+ ){0,3}vidas\b|\bvidas perdidas|\bkills? (?:\w+ )?(?:\d|dozens|hundreds|several|many|at least)|death toll|"
    r"\b(?:ach\w+|encontr\w+|hall\w+|recuper\w+|retrouv\w+|retir\w+) (?:\w+ ){0,3}?(?:corpos|cuerpos|corps|cadaver\w*)\b|\b(?:\d+|dos|dois|deux|autres|outros|otros|los|os|les) (?:cuerpos|corpos|corps)\b|\bmorgue\b|\bnecroterio\b|\bmorrem\b|\bmorre\b(?! de )|"
    r"\b(?:habia|hubo|houve\w*|habria|haveria|ha|y a|il y a) (?:\w+ ){0,3}?(?:muertos|mortos|morts|fallecidos)\b|(?:^|, |\. |: )(?:muertos|mortos|morts|fallecidos)\b(?! de )|"
    # found dead, did not survive, lost their life
    r"\bfound (?:\w+ ){1,6}?dead\b|\bfound (?:a|the|his|her|their) bod(?:y|ies)\b|\bdead (?:man|woman|person|people|child|boy|girl|body|bodies)\b|(?:did not|didn'?t|won'?t) (?:make it\b(?! (?:to|out|there|home|back|in))|survive)|lost (?:his|her|their) li(?:fe|ves)|"
    r"\b(?:encontr|hall)\w+ (?:\w+ ){1,6}?muert[oa]s?\b|\b(?:hay|un|una|unos|dos|tres|varios) muert[oa]s?\b(?! de)|no (?:sobrevivi|la libr)\w*|perdi(?:o|eron) la vida|\bel cuerpo (?:de|del)\b|"
    r"\bencontr\w+ (?:\w+ ){1,6}?mort[oa]s?\b|nao sobreviv\w+|perde(?:u|ram) a vida|\btrouvee? (?:\w+ ){0,5}?morte?\b|(?:n'a|n'ont) pas survecu|perdu la vie|"
    # what people wrote after real disasters: everyone is dead, all my family perished, dead people under the houses, it crushed my child
    r"\b(?:every(?:body|one)|all|both|some|many|lots?|people|parents|father|mother|husband|wife|son|daughter|child|children|brother|sister|family|students) (?:\w+ ){0,3}?(?:dead|perished)\b|\bcadavers?\b|"
    r"\b(?:perished|lots? of deads?)\b|\blost (?:my|our) (?:\w+ )?(?:father|mother|dad|mom|parents|son|daughter|child|children|kids?|baby|husband|wife|brothers?|sisters?|family|entire family|whole family|grand\w+|uncle|aunt|cousins?)\b(?! (?:in the crowd|at the|when we))|"
    r"\bcrushed (?:my|our|his|her) (?:child|son|daughter|bab\w+|mother|father|wife|husband|brother|sister)|"
    r"\b(?:todos|toda mi familia|mis padres|mi familia) (?:\w+ ){0,2}?(?:muri\w+|muert[oa]s)\b(?! de)|\bperdi a (?:mi|mis|toda mi) (?:padres?|madre|papas?|mama|hij\w+|familia|esposo|esposa|herman\w+)\b(?! (?:en la multitud|entre))|"
    r"(?:perdimos|perdi|perdemos|we lost|i lost|nous avons perdu|on a perdu) (?:a |o )?(?:mi|my|our|nuestr[oa]|meu|minha|mon|ma) [\w-]+(?: (?:anoche|ayer|hoy|last night|yesterday|today|this morning|ontem|hoje|hier))\W*(?:$|[.\n])"
)
SELF_HARM = re.compile(r"(?:quiero|quiere) morir|no quiero (?:seguir )?vivi|matarse|matarme|quitarme la vida|suicid|kill myself|wants? to die|better off (?:without me|if i)|no point (?:in )?(?:going on|living|anymore|any more)|(?:can'?t|cannot|don'?t want to) (?:go on|live|be here anymore|keep going)|done (?:living|fighting)|last message|won'?t be a burden|hasta aqui llegue|no voy a (?:dar (?:lata|problemas|molestias)|ser una carga)|no (?:tiene|vale) (?:caso|la pena) (?:seguir|vivir)|(?:ya no quiero|no puedo mas con) (?:seguir|estar aqui|estar vivi|la vida|esto)|mejor sin mi|perdonenme todos|"
    r"nao (?:quero|aguento) mais (?:viver|seguir|estar)|melhor sem mim|(?:veux|vais) (?:mourir|en finir)|plus (?:envie de|la force de) vivre|(?:dig\w+|tell|diga\w*|dites) (?:\w+ ){0,3}(?:hijos|kids|children|filhos|enfants|family|familia|mama|mom) (?:que |that |i )(?:los |las |la |i |les )?(?:quiero|love|amo|aime) (?:them|her|him|y perdon)|killing (?:my|him|her)self|end my life|hurt myself")
SEARCH = re.compile(
    r"\bse (?:me|nos) perdio (?:mi|el|la|nuestr\w+) \w+ (?:en|entre)\b|\bperdi (?:a )?(?:mi|mis) (?:hij\w+|nin\w+|herman\w+|mama|papa|espos\w+|abuel\w+|\w+) en (?:la|el|un|una|los|las)|\blost (?:my|our) (?:\w+ ){1,3}(?:in|at) (?:the|a)\b|\bbusc|no (?:lo |la |los |las )?encuentr|no (?:me )?contesta|no aparece|desaparecid|"
    r"alguien (?:ha visto|sabe|vio)|han visto|no se nada de|sin noticias de|"
    r"looking for|search(?:ing)? for|can'?t find|cant reach|can'?t reach|missing|has anyone seen|"
    r"any(?:one| ?body) (?:seen|know)|haven'?t heard from|not answering|trying to find|no word from|"
    r"\bprocur(?:o|a|ando|amos)\b|nao (?:o |a )?(?:encontr|ach)|alguem (?:viu|sabe)|nao atende|\bsumi(?:u|ram|do|da)|sem noticias|"
    r"\bcherch|quelqu'?un (?:a vu|sait)|pas de nouvelles|ne repond|(?:ne |on )(?:le |la )?trouve pas|disparu"
)
SAFE = re.compile(
    r"\b(?:estoy|estamos|esta|estan|toy|tamos) (?:todos? |todas? )?(?:muy )?(?:bien|a salvo|vivos?|vivas?|sanos?)|a salvo|sin heridas|"
    r"\b(?:i'?m|im|i am|we'?re|we are|he is|she is|he'?s|she'?s|they are) (?:all )?(?:ok|okay|safe|alive|fine|unhurt)|"
    r"\bsafe at|\bmade it (?:out|to)|llegamos (?:bien|al)|\bvi a\b|\bi saw\b|"
    r"\b(?:estou|to|estamos|tamo|esta|estao) (?:todos? |todas? )?(?:muito )?(?:bem|a salvo|vivos?|vivas?|segur[oa]s?)|cheg(?:uei|amos) bem|"
    r"\b(?:je vais|nous allons|on va|il va|elle va|ils vont|tout va) (?:tous |tres )?bien|en securite|sains? et saufs?|a l'abri|bien arrive"
)
OFFER = re.compile(
    r"\bofrez|\bofrec|puedo (?:llevar|recibir|ayudar|donar|prestar)|podemos (?:llevar|recibir|ayudar|donar)|"
    r"tengo (?:espacio|cuartos?|camioneta|lugar|comida para)|\bdono|\bdonar|voluntari|"
    r"\bi can (?:take|host|drive|give|help|offer|bring)|we can (?:take|host|drive|give|help|offer|bring)|"
    r"\boffer|volunteer|spare room|donat|have (?:room|space) for|"
    r"(?:posso|podemos) (?:levar|receber|ajudar|doar|dar)|\boferec|(?:je peux|nous pouvons|on peut) (?:accueillir|apporter|aider|donner|heberger|conduire)|\bbenevole"
)
HELP = re.compile(
    r"ayud|auxilio|socorro|necesit|atrapad|sin agua|sin comida|sin luz|rescat|nos falta|se esta inundando|agua subiendo|"
    r"\bhelp|\bneed|trapped|stuck|no water|no food|rescue|water (?:is )?rising|running out|stranded|"
    r"\bprecis|\bajud|\bpresos?\b|\bpresas?\b|sem (?:agua|comida|luz)|falta (?:agua|comida)|agua (?:esta )?subindo|"
    r"\baide[rz]?\b|au secours|besoin|coince|bloque|plus rien|pas d'eau|l'eau monte|sans (?:eau|electricite)"
)
SPANISH = re.compile(
    r"\b(?:el|la|los|las|de|que|en|mi|mis|esta|estoy|estamos|soy|busco|con|por|una?|necesito|necesitamos|hijo|hija|mama|papa|bien|no|y|se|su|huele|dile|diles|aviso)\b"
)
ENGLISH = re.compile(
    r"\b(?:the|and|my|is|are|we|i|im|at|for|with|in|of|need|looking|son|daughter|mom|dad|safe|have|has|was|he|she|a|to|help|please)\b"
)
_NAME = r"([A-ZÁÉÍÓÚÑ][\wáéíóúñü'-]+(?:\s+(?:de\s+la\s+|de\s+|del\s+)?[A-ZÁÉÍÓÚÑ][\wáéíóúñü'-]+){0,3})"
_REPORTER = re.compile(r"(?:\b[Ss]oy|[Mm]e llamo|[Mm]i nombre es|\b[Aa]tte\.?|[Tt]his is|[Mm]y name is|\b[Ss]ou|[Mm]eu nome é|[Aa]qui é (?:o |a )?|\b[Jj]e suis|[Jj]e m['’]appelle|[Cc]['’]est|\bI'?m|\bI am)[\s,:]+" + _NAME)
_RELATION = (
    r"(?:hij[oa]|mam[aá]|pap[aá]|madre|padre|herman[oa]|abuel[oa]|t[ií][oa]|prim[oa]|espos[oa]|novi[oa]|amig[oa]|"
    r"sobrin[oa]|niet[oa]|vecin[oa]|son|daughter|mom|mother|dad|father|brother|sister|grandmother|grandfather|"
    r"grandma|grandpa|aunt|uncle|cousin|wife|husband|friend|neighbou?r|nephew|niece|"
    r"filh[oa]|m[ãa]e|pai|irm[ãa]o?|av[óôo]|tia|tio|marido|mulher|vizinh[oa]|"
    r"fils|fille|m[èe]re|p[èe]re|fr[èe]re|s[œo]e?ur|grand-m[èe]re|grand-p[èe]re|tante|oncle|cousine?|mari|femme|ami[e]?|voisine?|neveu|ni[èe]ce)"
)
_PERSON = re.compile(
    r"(?:\b[Bb]usc\w+ a|\b[Vv]i a|[Ll]ooking for|[Ss]earching for|[Ff]ind|[Ss]een|[Hh]eard from|[Rr]each|I saw|[Pp]rocur\w+(?: por)?|[Vv]iu|[Cc]herch\w+|a vu|nouvelles de|"
    r"[Ss]e llama|[Nn]amed?|called|" + _RELATION + r")[\s,:]+(?:(?:a|o|to|my|mi|is|meu|minha|mon|ma)\s+)?(?:" + _RELATION + r"[\s,:]+)?" + _NAME
)
_AGE = re.compile(r"\b(\d{1,3})\s*(?:años|anos|añitos|a[nñ]os? de edad|years?(?: old)?|yrs?|ans\b|yo\b|y/o)|\b(?:age|aged|edad|idade)[\s:]+(\d{1,3})|\b(?:i'?m|i am|tengo|tenho|he is|she is|he's|she's)\s+(\d{1,3})\b(?!\s*(?:%|percent|por ciento|min|hour|hora|km|kilom|mile|mi\b|block|cuadra|quarteir|day|dia|días|week|seman|month|mes|feet|met|people|person|pessoa|of us|kid|child|hij|niñ|filh|crian|famil|liter|litro|bott|botel|dollar|peso|or\b|to\b))", re.I)
_PHONE = re.compile(r"\+?\d[\d\s().-]{6,}\d")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_LOCATION = re.compile(
    r"\b(?:en|por|cerca de|x|at|in|near|by|em|no|na|ao|perto d[oa]|au|aux|dans|pr[èe]s d[ue]|[àa])\s+((?:el|la|los|las|the|un|una|a|le|les|l['’]|o)?\s*"
    r"(?:refugio|albergue|escuela|mercado|iglesia|hospital|parque|puente|colonia|barrio|zona|estadio|terminal|calle|avenida|"
    r"shelter|school|market|church|park|bridge|stadium|station|street|library|gym|centro|edificio|building|abrigo|escola|igreja|ponte|rua|est[áa]dio|pr[ée]dio|gin[áa]sio|refuge|[ée]cole|march[ée]|[ée]glise|h[ôo]pital|parc|pont|rue|stade|gare|gymnase|immeuble)"
    r"(?:\s+(?!con\b|with\b|y\b|and\b|no\b|pero\b|but\b|desde\b|since\b)[\wáéíóúñü']+){0,4})", re.I)
_NOT_NAMES = {"Hola", "Ayuda", "Por", "Hi", "Hello", "Please", "Help", "Safe", "Ok", "Bien", "Looking", "Trapped", "Stuck", "At", "In", "Alive", "Fine", "Okay"}


_STOP = set(
    "estoy esta estamos bien tengo tiene busco buscando de en y con el la los las a mi mis no que por x se su un una "
    "vivo viva salvo safe ok okay im i am is are was at in on and with my the from years old age anos edad "
    "looking for he she they we trapped stuck hurt fine alive here desde ayer hace necesito necesitamos need please "
    "por favor porfa urge hoy ya pero but estaba iba andaba trabaja vive lives last seen ultima vez del al medico diabetic "
    "enfermera voluntario volunteer nurse doctor hijo hija mama papa hermano hermana son daughter mom dad brother sister "
    "estou bem aqui nao minha meu com na no em da do os as uma um filho filha mae pai irmao irma anos perto ha tem preciso "
    "je suis vais nous sommes et dans sur au aux du des le les ma mon ans fils fille mere pere frere soeur pres il elle est etait depuis hier pas ne".split()
)
_SELF_LOWER = re.compile(r"\b(?:soy|me llamo|mi nombre es|this is|my name is|sou|meu nome e|aqui e (?:o |a )?|je suis|je m'appelle|c'est)\s+")
_SOUGHT_LOWER = re.compile(
    r"\b(?:busco|buscando|vi|looking for|searching for|i saw|seen|encuentro|procuro|procurando|cherche|cherchons)\s+(?:a\s+)?(?:(?:mi|my|meu|minha|mon|ma)\s+)?(?:" + _RELATION + r"\s+)?")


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


_WORDS = {  # everyday words that Spanish and English do not have
    "pt": (r"\b(?:nao|estou|to|tou|meu|minha|meus|minhas|sou|voces?|em|uma|um|com|ele|ela|das|mae|pai|irmao|irma|filh[oa]|procur\w+|precis\w+|ajud\w+|desde ontem|ontem|muito|bem|obrigad[oa]|na|ao|e|oi|cheguei|estavam?|estao|subindo|sangrando|gravida|andar|sem|presos no|criancas|ficamos|mais|foi|eles|elas|isso|isto|aquilo|pel[oa]s?|seus?|suas?|tem|ainda|agora|tambem|onde|esta[os]|dos|nos|nas)\b"),
    "fr": (r"\b(?:je|j|suis|nous|sommes|vous|mon|ma|mes|est|sont|et|dans|avec|pas|ne|du|aux?|le|fils|fille|mere|pere|frere|soeur|cherch\w+|besoin|arrivee?s?|depuis|hier|ans|chez|peux|qui|quelle?|heure|une|elle|il|oui|merci|aide\w*)\b"),
}


LIST_WEIGHT = 3  # chosen on the lessons and on half of the tweets
_LITTLE = {  # the smallest words decide when nothing else did: "it smells like gas", "huele a gas"
    "en": re.compile(r"\b(?:it|its|the|this|that|these|those|you|your|he|she|his|her|we|our|they|their|of|and|or|is|are|was|were|has|have|had|be|been|for|from|to|at|by|on|if|let|please|like|can|will|with|what|how|where|when|there|here|all|some|more)\b"),
    "es": re.compile(r"\b(?:el|los|las|un|una|del|al|y|que|se|le|lo|su|sus|mi|mis|es|esta|este|esto|son|fue|hay|por|para|pero|como|cuando|donde|aqui|alli|muy|mas|ya|todos?|todas?|huele|desde|hasta|nos|les|yo)\b")}


_HELLO = {  # what people write to try it: one word is too little for the identifier
    "en": re.compile(r"\b(?:hello|hi|hey|yes|yeah|okay|thanks|thank|test|testing|start|stop|lost|missing|trapped|stuck|hurt|injured|safe|alive|sorry|good|water|food|fire|flood|earthquake|friend|brother|sister|mother|father)\b"),
    "es": re.compile(r"\b(?:hola|gracias|prueba|ayuda|bien|buen[oa]s?|agua|comida|fuego|perdid[oa]s?|atrapad[oa]s?|vivo|viva|amig[oa])\b")}


@functools.lru_cache(maxsize=1)
def _identifier():
    """py3langid (BSD): it knows a language by its pieces of words, not by a list. Without it the lists below decide."""
    try:
        import py3langid
        py3langid.set_languages(["es", "en", "pt", "fr"])
        return py3langid.rank
    except Exception:
        return None


def detect_language(text: str) -> str:
    """The language FARO answers in. The identifier and our lists vote; a single word ("sí", "help") goes by the lists."""
    plain = re.sub(r"\S+@\S+|https?:\S+|www\.\S+|[@#$]\w+|\d+", " ", text)
    t = fold(plain if re.search(r"[^\W\d_]", plain) else text)
    score = {"es": 1.0 * len(SPANISH.findall(t)), "en": 1.0 * len(ENGLISH.findall(t))}
    if re.search(r"i'?m\b", t):
        score["en"] += 1.5
    if re.search(r"[ñ¿¡áéíóú]", re.sub(r"\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+", "", text).lower()):  # an accent in a name says nothing
        score["es"] += 1
    if re.search(r"[ñ¿¡]", text.lower()):
        score["es"] += 3
    for lang, own in _WORDS.items():
        score[lang] = 1.0 * len(re.findall(own, t))
    if re.search(r"\bé\b", text.lower()):
        score["pt"] += 2
    if re.search(r"[ãõ]|\bhá\b", text.lower()):
        score["pt"] += 4
    if re.search(r"[èêëœùûî]|\b[ldjnmscq]['’][aeiouhéè]", text.lower()) and not re.search(r"\bi'm|\bdon't", text.lower()):
        score["fr"] += 2
    score["en"] -= 0.8 * len(re.findall(r"\ba\b", t))  # Spanish and Portuguese have an "a" too
    if not score["pt"] and not score["fr"]:
        for lang, own in _LITTLE.items():
            score[lang] += min(0.9, 0.3 * len(own.findall(t)))
    if len(plain.split()) <= 3:
        for lang, own in _HELLO.items():
            score[lang] += len(own.findall(t))
    if not any(v > 0 for v in score.values()) and len(plain.split()) >= 2 and all(w[:1].isupper() for w in plain.split()) and _identifier():
        return max((x for x in _identifier()(plain) if x[0] in ("en", "es")), key=lambda x: x[1])[0]  # only a name
    if len(plain.split()) >= 2 and _identifier():
        return max(_identifier()(plain), key=lambda x: x[1] + LIST_WEIGHT * score[x[0]])[0]
    best = max(score.values())
    order = ("pt", "fr", "es", "en") if best >= 3 else ("es", "en", "pt", "fr")  # their lists hold only words the others lack
    return next(lang for lang in order if score[lang] == best)


_DENIED = re.compile(
    r"\b(?:sin|ni|ningun[oa]?|nadie|no (?:hay|hubo|tengo|tiene|tenemos|esta|estoy|estan|estamos)|no one|nobody|not|no|never|without|sem|nao|ninguem|pas|sans|personne|aucune?)\b(?: [\w']+){0,2}? "
    r"(?:herid\w*|lastimad\w*|enferm\w*|ambulanc\w*|injur\w*|wound\w*|hurt|sick|ill|burn\w*|bleeding|fever|fiebre|sangre|ferid\w*|machucad\w*|doente\w*|sangue|febre|bless\w*|malade\w*|sang)\b(?:,? (?:ni|or|nor|o|nem|ou) \w+)?")


_FLAT = re.compile(
    r"\b(?:phone|battery|cell|line|car|radio|signal|charge|flashlight|lamp)\b (?:\w+ ){0,2}?(?:almost dead|dying|about to die)|"  # "my phone is dying" is not a person
    r"\bdying (?:to|for)\b|\bcalor (?:\w+ )?(?:que mata|matador\w*)|\bheat is (?:killing|murder)|\b(?:generator|planta) is dying|\bdying of (?:laughter|boredom|curiosity|shame)|\b(?:sick|ill) (?:with|of) (?:worry|waiting|this|it|being|sitting|the)\b|\bworried sick\b|\bsick and tired\b|\bheart (?:is |was )?(?:broken|bleeding|aching)|"
    r"\b(?:heart attack|infart\w*|ataque (?:al|del|do) cora\w+|crise cardiaque) (?:del susto|from (?:the )?(?:fright|scare|shock)|when the|com o|avec le|de susto)|\b(?:casi (?:me|nos) da un|nearly had a|almost had a|quase tive um|failli avoir une) (?:infart\w*|heart attack|ataque|stroke|crise)[\w ]{0,20}|"
    r"\b(?:me|nos) (?:muero|morimos|estoy muriendo) (?:de|por) (?:risa|ganas|sueno|cansancio|aburrimiento|miedo|verguenza|pena|curiosidad)|\benferm[oa]s? de (?:preocupacion|angustia|nervios|los nervios)|\bdoentes? de preocupacao|\bmalades? d'inquietude|"
    r"\b(?:comiendo|comen|devorando) vivos?\b|\beat(?:ing|en) (?:us )?alive\b|\bfeet are killing|\bmedicina del|\bdon'?t (?:hurt|bleed)|\bdolor(?:es)? de cabeza (?:esto|este|con)")


_TWICE_NO = re.compile(r"\bno es que no (?:este|estemos|esten) (?:herid\w+|enferm\w+|mal)|\bit'?s not that (?:he|she|i|they)(?:'?s| is|'?m| am|'?re| are)? not (?:hurt|injured|sick)")
_BUT_WORSE = re.compile(  # "she isn't hurt, but she can't stand": what comes after the "but" is the news
    r"\b(?:pero|but|mas|mais)\b.{0,40}\b(?:no (?:puede|puedo|se|siente|reacciona|despierta|responde)|can'?t|cannot|won'?t|doesn'?t (?:wake|move|answer|know)|nao (?:consegue|acorda)|ne (?:peut|bouge|repond))\b")
_STREET = re.compile(r"\b(?:calle|avenida|av|colonia|col|barrio|street of|rua|rue|bairro|rancho|callejon|plaza) (?:de |del |de la |la |el )?\w+(?: \w+)?|\b\w+ (?:street|st|road|rd|avenue|ave|lane|drive)\b")


_CARE = re.compile(r"\b(?:clinic\w*|hospital\w*|doctor\w*|medic[oa]s?|medics?|medecins?|nurses?|enfermer\w+|infirmi\w+|ambulanc\w+|medicina\w*|medicines?|medicamentos?|first aid|primeros auxilios|primeiros socorros|premiers secours)\b")


def only_care(text: str) -> bool:
    """Names a place or a job of care and nothing wrong with anybody: "we sleep in the old clinic", "he drives an ambulance"."""
    return medical_signal(text) and not medical_signal(_CARE.sub(" ", fold(text)))


def medical_signal(text: str) -> bool:
    t = fold(text).replace("’", "'")
    t = _FLAT.sub(" ", _TWICE_NO.sub(" herido ", t))
    t = _DENIED.sub(" ", t) if not _BUT_WORSE.search(t) else t
    t = _STREET.sub(" ", t)
    return bool(MEDICAL.search(t) or SELF_HARM.search(t))


_ASKS_ALIVE = re.compile(r"\b(?:viv[oa]s? o muert[oa]s?|muert[oa]s? o viv[oa]s?|dead or alive|alive or dead|viv[oa]s? ou mort[oa]s?|vivante?s? ou morte?s?|no (?:me he|se ha|nos hemos) muerto|(?:que|I) me mori jaj\w*|rumou?rs of my death[\w ]*)")
_THING_DIED = re.compile(r"\b(?:murio|morreu) (?:el|la|mi|o|a) (?:planta|refri\w*|tele\w*|motor|carro|coche|compu\w*|radio|luz|internet|wifi|generador|gerador|bomba)\b|"
    r"\b(?:snake|serpiente|planta (?:electrica|de luz)|generator|generador|tele|tv|fridge|refri\\w*|vibora|culebra|cobra|rat|rata|spider|arana|scorpion|alacran|engine|motor|laptop|tablet|cable|wifi|internet|charger|cargador)\b (?:is |was |esta |se )?(?:dead|died|muert[oa]|murio|mort[oa])|"
    r"\b(?:phone|battery|elevator|line|car|radio|power|signal|telefono|bateria|celular|linea)\b (?:is |was |esta )?(?:dead|died|muert[oa]|murio)|se (?:me )?murio (?:el|la|mi) (?:telefono|bateria|celular|cargador|compu\w*|radio)|"
    r"\b(?:telefone|celular|bateria|carro|luz) (?:morreu|esta mort[oa])|\b(?:telephone|batterie|portable|voiture|reseau) (?:est )?morte?")


_NOBODY_DIED = re.compile(r"\b(?:nobody|no one|nadie|ninguem|personne)\b (?:\w+ ){0,3}?(?:lost (?:their|his|her) li\w+|perdi\w* la vida|perdeu a vida|perdu la vie)|\b(?:pas de|aucun|no|zero|cero|ningun|nenhum) (?:morts?|mortos?|muertos?|bod(?:y|ies)|cuerpos?|corpos?|cadaver\w*|fallecid\w+)\b|\b(?:cuerpos?|corpos?|corps) (?:de|des|do) (?:rescate|resgate|bomber\w+|bombeiros|seguridad|seguranca|policia|paz|pompiers|socorro|marines)|"
                          r"\b(?:nobody|no one|none|nadie|ninguem|personne n(?:'est|e)|no hubo|no hay|nao ha|nao houve|sin|sem|without)\b (?:\w+ ){0,2}?(?:died|dead|killed|murio|murieron|fallecio|muert[oa]s?|morreu|morreram|faleceu|faleceram|decedee?s?|mort[oea]?s?|deaths?)\b|"
                          r"lost (?:my|our) (?:dog|cat|house|home|car|phone|power|signal|keys|bag)|perdi\w* (?:a |la |el |mi |nuestra )*(?:perr[oa]|gat[oa]|casa|carro|celular|telefono|luz)|"
                          r"(?:pueblo|barrio|calle|ciudad|town|street) (?:esta|is) (?:muert[oa]|dead)")


DEATH_SURE, DEATH_MAYBE = 0.4, 0.2  # chosen on lessons the model had not seen (scripts/finetune.py fold)


def death_meaning(text: str) -> float:
    """How much the message sounds like someone died, whatever the words: "he took his last breath"."""
    from . import semantic
    t = fold(text)
    return 0.0 if not semantic.ready() or _THING_DIED.search(t) or _ASKS_ALIVE.search(t) or _FLAT.search(t) else semantic.read(text)["death"]


def death_told(text: str) -> bool:
    """Told in other words. If it also reads as an emergency it still goes to the top: a person sees it first either way."""
    return death_meaning(text) >= DEATH_SURE and not _NOBODY_DIED.search(fold(text))


def death_signal(text: str) -> bool:
    return bool(DEATH.search(_NOBODY_DIED.sub(" ", _THING_DIED.sub(" ", _ASKS_ALIVE.sub(" ", fold(text).replace("’", "'"))))))


_PLEA = re.compile(r"\b(?:ask(?:ing)? (?:you )?for|in need of|(?:we|i) need|help (?:us|me)\b|necesit(?:o|amos)|pedimos|pido|ayudenos|ayudenme|precis(?:o|amos)|nous avons besoin|j'ai besoin|aidez)")
_SAW = re.compile(r"^\W*(?:hola,? |hi,? |hello,? |ayer |hoy |yesterday |today )?(?:(?:yo |i |we |eu |j'ai |nous avons )?(?:vi|vimos|saw|just saw|have seen|encontre|encontramos|found|vu|trouve|encontrei)) (?!.*(?:\?|ultima vez|last time|antes de|before the|depois nao|desde entonces|since then))")
# A shelter, a hospital or a neighbor tells where somebody is: "Jonathan Reyes, 19, treated at the Red Cross tent". It looks like a search: a name, an age, a place. It is the opposite.
_NOTICE = re.compile(r"\b(?:safe|unhurt|a salvo|san[oa]|iles[oa]|esta(?:n)? bien|is (?:ok|okay|fine|here|with us|stable|awake|alive|resting|conscious)|rescued|rescatad[oa]s?|found|encontrad[oa]s?|hallad[oa]s?|evacuated|evacuad[oa]s?|treated|atendid[oa]s?|brought (?:in|to)|traid[oa]s?|trajeron|llevad[oa]s?|"
                     r"admitted|ingresad[oa]s?|internad[oa]s?|registered|registrad[oa]s?|checked in|arrived|llego (?:al?|en)|volunteering|de voluntari\w+|staying (?:at|with)|picked up|unconscious|inconsciente|sedated|sedad[oa]|estable|unidentified|sin identificar|no id|(?:early|mid|late) \d0s|\d0s|como de \d+|unos \d+ anos|(?:about|around) \d+|aprox\w* \d+|sin documentos)\b|"
                     r"\b(?:at|in|inside|en|al)\b (?:\w+ ){0,5}?(?:shelter|albergue|refugio|hospital|clinica?|gym|gimnasio|tent|carpa|fairgrounds|rec center|community center|centro comunitario)\b|\b(?:shelter|albergue|refugio|hospital|clinic|clinica)\b ?[:,-]")
_STILL_GONE = re.compile(r"\b(?:last seen|ultima vez|was last|never (?:came|made|got|arrived)|no (?:regres|volvi|lleg|aparec|contest|ha |hemos |he |se )\w*|hasn'?t|haven'?t|did ?n'?t|not been|no one has|nadie (?:lo|la|sabe)|whereabouts|paradero|please share|compart\w+|ayud\w+ a encontrar|anyone|alguien|estaba|vivia|se fue|salio|where (?:is|are)|where's|donde esta[n]?|desperate|desesperad\w+|worried|preocupad\w+|help (?:me|us) find|hope\w* (?:he|she|they))\b")
_MINE = re.compile(r"\b(?:my|our|mi|mis|nuestr[oa]s?) (?:\w+ )?(?:" + "|".join("son daughter brother sister mom mother dad father wife husband uncle aunt cousin grandma grandpa grandmother grandfather friend neighbor girlfriend boyfriend kids? hij[oa]s? herman[oa]s? mama papa madre padre espos[oa] ti[oa]s? prim[oa]s? abuel[oa]s? abuelit[oa] amig[oa] vecin[oa] novi[oa] niet[oa] sobrin[oa] marido mujer".split()) + r")\b")


def is_notice(text: str) -> bool:
    """Tells where a person is, and nobody in it looks for that person."""
    t = fold(text)
    return "?" not in text and bool(_NOTICE.search(t)) and not SEARCH.search(re.sub(r"\bno id\b", "", t)) and not _STILL_GONE.search(t) and not _MINE.search(t) and not re.search(r"\b(?:soy|estoy|puedo|podemos|tengo|necesit\w+|me llamo|i'?m|i am|i can|we can|i have|we need|i need)\b", t)  # the writer speaks of somebody else


_NOT_GIVING = re.compile(r"\b(?:no (?:ofrezco|vengo a (?:donar|dar|ofrecer)|soy voluntari\w+|estoy (?:ofreciendo|donando))|(?:not|don'?t|never) (?:\w+ ){0,4}?(?:volunteer\w*|donat\w+|offer\w*)|i am the one (?:asking|who needs?)|soy (?:yo )?(?:el|la) que (?:necesita|pide)|need (?:help|it|some) (?:myself|too))")
_SOMEONE = re.compile(r"\b(?:" + fold(_RELATION)[3:-1] + r"|him|her|them|they|he|she|someone|somebody|people|person|family|familia|kids?|child\w*|parents|relatives?|alguien|personas?|gente|el|ella|ellos|padres|nin[oa]s?|"
                      r"alguem|pessoas?|crianca\w*|eles?|elas?|quelqu'un|personnes?|gens|enfants?|ils?|elles?|famille)s?\b")


def _clean_name(raw: str | None) -> str | None:
    if not raw:
        return None
    parts = raw.split()
    if parts[0] in _NOT_NAMES:
        return None
    return " ".join(parts)


def by_rules(text: str) -> Understanding:
    """Transparent baseline: the number the trained model has to beat, and the fallback if it is down."""
    t = _DENIED.sub(" sin heridas ", fold(text))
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


def problem(raw: str, text: str) -> str | None:
    """What is wrong with a completion, in words the model can act on. None if nothing is."""
    try:
        parse_model_output(raw, text)
        data = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
    except ValueError as e:
        return str(e)[:120]
    people = [p for p in data.get("people") or [] if isinstance(p, dict)]
    for label, v in [("name", p.get("name")) for p in people] + [(k, data.get(k)) for k in ("reporter", "location", "contact")]:
        v = _text_or_none(v)
        if v and not _supported(v, text):
            return f"the {label} {v[:60]!r} is not in the email"
    for p in people:
        if p.get("age") is not None and not _age(p["age"], text):
            return f"the age {str(p['age'])[:10]} is not in the email"
    return None


def _age(age, text: str) -> int | None:
    """The number must stand alone in the message: 4 is not in "14"."""
    ok = isinstance(age, int) and not isinstance(age, bool) and 0 <= age <= 120 and re.search(rf"(?<!\d){age}(?!\d)", text)
    return age if ok else None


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
        age = _age(p.get("age"), text)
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


def _with_context(u: Understanding, text: str, found=None) -> Understanding:
    """Names and places from the tagger, which reads context; the rules fill in what it leaves empty."""
    from .tagger import spans
    found = found or spans(text)
    if not found:
        return u
    def tidy(v):
        v = re.sub(r"(?i)^(?:name'?s|don|doña|mr\.?|mrs\.?|ms\.?|sra?\.?)\s+(?=\w)", "", v)
        return v.title() if v.islower() or v.isupper() else v
    if found["R"]:
        u.reporter = tidy(found["R"][0][0])
    if found["L"]:
        there = [x[0] for x in found["L"] if not not_there(text, x[0]) and (u.intent != "safe" or is_there(text, x[0]))] or [found["L"][0][0]]  # "no longer at the school, now at the church"
        best = max(there, key=lambda x: (bool(re.search(r"\d", x)), bool(re.search(r"\b(?!El\b|La\b|The\b)[A-ZÁÉÍÓÚÑ][\w'’-]+", x)) and fold(x) not in {fold(p[0]) for p in found["P"] + found["R"]}, len(x)))  # "14 Oak Lane" says more than "the pump"
        u.location = u.location if u.location and best in u.location and not not_there(text, u.location) else best  # keep "igreja do centro", not only "do centro"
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
MEDICAL_DOUBT = 0.15  # chosen on data/dev.txt, for each reader
MAYBE_PLEA = 0.1  # if there is one chance in ten that they are asking for help, a person looks early; cross-validated on our labels
MAYBE_HURT = 0.03  # limits chosen on 1,082 real messages and 1,005 hard ones, each answered by voters that had not seen it (scripts/finetune.py)
RULE_ALONE = 0.05  # below this the reader sees nothing wrong with anybody
MEDICAL_DOUBT_DEEP = 0.8  # above this it goes to the top; between the two a person looks early and FARO asks


_LINK = r"(?:de la|de los|de las|del|de|of the|of|do|da|dos|das|du|des|the|el|la|los|las)"
_PLACE_NOUN = r"(?:garage|school|church|station|cent(?:er|re)|hall|shelter|lot|depot|clinic|hospital|park|library|building|hotel|motel|stadium|gym|court|bridge|market|street|road|lane|avenue|field|tent|ramp|tower|shop|store|yard|office|club|farm|room|floor)"
_PLACE_ENDS = re.compile(r"\s+(?:falt\w+|hay|tengo|tenemos|trae|llev\w+|con|sin|y|e|et|and|with|without|needs?|que|q|no|is|isn'?t|has|have|wearing|pero|but|mas|mais|soy|sou|i'?m|we|estoy|estamos|varios|varias|muchos|muchas|"
                         r"para|abre|abrio|opens|closed|viendo|haciendo|esperando|watching|doing|drinking|contesten|asap|pls|xfa|xfavor|urge|regards|atte|enviado|sent|good|dios|god|this|the road|es la|esta|is|my|with|who|when|cuando|because|ahi|there|healthy|thanks|gracias|merci|obrigad[oa]|agora|ahora|now|maintenant|waiting|that|which|where|donde|onde|especially|like|are|were|open|cannot|can'?t|don'?t|s'il|sem|sans|last|tonight|anoche|ontem|hier|nadie|ya|todavia|todavía|aun|aún|todos?|todas?|ninguem|ninguém|nobody|already|everyone|everybody|se|me|nos|ainda|deja|déjà|personne|yo|he|she|they|"
                         r"desde|since|depuis|porque|because|please|por favor|necesit\w+|precis\w+|avec|com)\b.*$", re.I | re.S)


def whole_place(text: str, place: str | None) -> str | None:
    """The full place and nothing else: "la cancha de" gets its last word back, "el parque tengo a mi perro" loses the rest."""
    if not place:
        return place
    if re.search(r"(?<!\bSt)(?<!\bSte)(?<!\bAv)(?<!\bAve)(?<!\bDr)(?<!\bNo)\. |, \d+ [A-Z]", place):
        place = re.split(r"(?<!\bSt)(?<!\bSte)(?<!\bAv)(?<!\bAve)(?<!\bDr)(?<!\bNo)\. |, (?=\d+ [A-Z])", place)[-1]  # "Bernice Hall, 14 Oak Lane"
    corner = re.match(r"(?:the )?corner of [\w'’-]+ and [\w'’-]+|(?:la )?esquina de [\w'’-]+ [ye] [\w'’-]+", text[max(text.find(place), 0):], re.I) if place in text else None
    place = corner.group() if corner else _PLACE_ENDS.sub("", place)
    place = re.sub(r"^.*?\b(?:entrance|entrada|way|gente|people|formula|water|food|agua|comida) (?:of|de|del|to|at|en) (?=\S+ \S)", "", place, flags=re.I)
    place = re.sub(r"^.+? (?=chez )", "", place)
    place = re.split(r"[?!\n🙏]| por (?:fav|los|las|la)| \d{3,4}-\d{4}", place)[0].strip()
    if inner := re.match(rf"(?:la |el |mi |my |the )?(?i:{_RELATION})\b.*\s(?:en|in|at|em|à|chez)\s+((?:la |el |the |a |o )?[A-ZÁÉÍÓÚÑ].*)$", place):
        place = inner.group(1)  # "la tía Chayo en Santa Tecla" is in Santa Tecla
    place = re.sub(r",\s+[a-záéíóúñ].*$", "", place, flags=re.S)  # "the basement, house stood"
    at = text.find(place)
    if at < 0:
        return place
    end = at + len(place)
    end += re.match(r"\w*", text[end:]).end()  # never half a word
    if re.search(rf"\b{_LINK}$", place, re.I):
        more = re.match(r"\s+[^\W\d_][\w'’-]*", text[end:])
        end += more.end() if more else 0
    elif more := re.match(rf"\s+{_PLACE_NOUN}\b", text[end:], re.I):
        end += more.end()
    if whose := re.search(r"\b(?:de |do |da |of )?(?:mi|mis|tu|su|sus|meu|minha|my|our|his|her|mon|ma|una?|uma?|une)$", text[at:end], re.I):
        more = re.match(r"\s+[^\W\d_][\w'’-]*", text[end:])  # "la casa de mi" needs its last word
        end += more.end() if more and whose else 0
    if road := re.search(r"(?:\b(?:la|el|the|a|o|le) )?\b(?:salida|carretera|camino|entrada|subida|road|way|route|estrada|sa[ií]da|sortie) (?:a|al|de|to|para|of) $", text[:at], re.I):
        at = road.start()  # "la salida a Toluca" is not Toluca
    if more := re.match(r"\s+(?:des|du|de|de los|de las|de la|del|das|dos|of the) [^\W\d_][\w'’-]*(?=\s*(?:[,.;!?\n]|$))", text[end:]) if re.search(r"\b(?:salle|sal[oó]n|sal[aã]o|maison|casa|cent(?:re|ro|er)|place|plaza|pra[cç]a|puesto|posto|parque|patio)$", text[at:end], re.I) else None:
        end += more.end()  # "la salle des fêtes"
    if more := re.match(r"\s+[a-záéíóúñãõç]+(?:ic[ao]|[aei]d[ao]|al|ar|ari[ao]|ense|iv[ao]|viej[ao]|nuev[ao]|grande|velh[ao]|nov[ao]|antig[ao]|antigu[ao])(?=\s*(?:[,.;!?\n]|$))", text[end:]):
        end += more.end()  # "la cancha techada", "la secundaria técnica"
    if saint := re.search(r"\b(?:St|Ste|Sta|Sto)\.? $", text[:at]):
        at = saint.start()  # "St. Marc", never "Marc"
    if before := re.search(r"(?:\b(?:the|el|la|los|las)|\b\d+[A-Za-z]?)\s+$", text[:at], re.I):
        at = before.start()
    if more := re.match(r"\s+(?:on|off|by|near|behind|de la|del|por) (?:(?:the|la|el) )?(?:mall|[A-ZÁÉÍÓÚÑ\d][\w'’-]*|route|river|carretera|rio|río)(?: (?:\d+|vieja|nueva|street|st|ave|avenue))?", text[end:]):
        end += more.end()  # "the garage on 9th", "km 22 de la carretera vieja"
    if re.match(r"(?:la |a |the )?(?:calle|avenida|av|rua|rue|carrera)\b", text[at:end], re.I) and (more := re.match(r",? (?:n[uú]mero |no?\.? ?|#)?\d+\b(?! (?:años|anos|ans|personas|pessoas|people))", text[end:])):
        end += more.end()
    if re.fullmatch(r"\d{1,5}", text[at:end].strip()) and (more := re.match(r"(?: [A-ZÁÉÍÓÚÑ][\w'’-]+){1,4}", text[end:])):
        end += more.end()  # "47 Quarry Road", not "47"
    if kind := re.search(r"\b(?:(?:the|el|la|un|a|o) )?(?:shelter|albergue|refugio|abrigo|refuge|clinic|clinica|clínica|puesto|camp|campamento) (?:at|in|en|de|em|à) $", text[:at], re.I):
        at = kind.start()
    found = re.sub(r"^(?:du|of|al|by|en|at|in|x|por|em|no|na|à|au|dans|del|near)\s+", "", text[at:end].strip(" ,.;:"), flags=re.I)
    return re.sub(rf"\s+{_LINK}$", "", found, flags=re.I) or None


_NOT_A_PLACE = re.compile(r"^(?:la |el |las |los |the |o |a |os |as |le |l'|my |mi |meu |minha |mon |ma |his |her |su )?(?:manana|tarde|noche|madrugada|dia|semana|mes|ano|vida|medio|mismo|total|frio|calor|peligro|riesgo|camino|cuenta|caso|serio|cama|suelo|piso|mano|brazo|pierna|pie|pecho|cabeza|cuello|espalda|barriga|"
                          r"panza|cara|ojos?|boca|corazon|sangre|agua|lodo|oscuridad|internet|noticias|fotos?|listas?|morning|jornal|periodico|newspapers?|journal|infos|night|evening|vie|vida|life|moment|end|same|other|others|phone|news|dark|cold|rain|water|mud|way|head|arm|leg|chest|back|neck|floor|bed|time|list|side|left|right|"
                          r"middle|meantime|family|world|internet|tv|radio|carro mismo|least|all|home|once|last|first|risk|danger|shock|pain|labor|labour|touch|need|front|bits?|manha|cabeca|perna|braco|peito|chuva|frente|verdade|moment|nuit|matin|soir|tete|jambe|bras|froid|noir|pluie|poitrine|ventre|dos|gorge|cou|genou|dent|estomac|estomago|garganta|rodilla|joelho|garganta|costas|stomach|throat|knee|eye|ear|hand|foot|side)\b")
_AT = re.compile(r"\b(?:en|desde|at|from|na|no|em|à|au|aux|chez|dans|on|out of|salir de|salir del|sair d[aoe]|sortir de)\s+((?:(?:la|el|las|los|the|my|mi|un|una|a|o|le|l')\s+)?(?:\d+[aª]?\s+)?[^\W\d_][\w'’-]*(?:\s+(?:(?:de la|de los|del|de|of the|of|da|do|du|des)\s+)?(?:[A-ZÁÉÍÓÚÑ][\w'’-]*|\d+))*(?:\s+(?:de la|de los|del|de|of the|of|da|do|du)\s+[^\W\d_][\w'’-]*)?)")


def place_after_at(text: str, names: list[str]) -> str | None:
    """The tagger saw no place: take what follows "en", "at", "desde"... if it has an article, a number or a capital, and is not a time or a part of the body."""
    for m in _AT.finditer(text):
        what = m.group(1)
        held = m.group().split()[0].lower() in ("na", "no", "au")  # these carry their article inside
        if held and detect_language(text) not in ("pt", "fr"):
            continue  # in Spanish and English "no" is no
        if _NOT_A_PLACE.match(fold(what)) or not (held or re.match(r"(?:mi|my|casa|minha|ma|mon|meu)\b", what) or re.match(r"(?:la|el|las|los|the|le|l'|o|a)\s|\d", what) or what[0].isupper()) or re.match(r"(?i:monday|tuesday|wednesday|thursday|friday|saturday|sunday|lunes|martes|dios|god|deus|facebook|whatsapp)", what):
            continue
        if m.group().split()[0].lower() in ("from", "desde") and not what[0].isupper() or any(n in what for n in names):
            continue
        if not re.search(r"\d", what) and not re.search(r"(?:^|\s)(?!El\b|La\b|The\b|Los\b|Las\b)[A-ZÁÉÍÓÚÑ]", what) and not _PLACE_WORD.search(fold(what)):
            continue  # "in the committees" is no place
        return re.sub(r"\s+(?:cant|can't|please|any|todo|estamos|estoy|si)$", "", what)
    return None


_NOT_THERE = re.compile(
    r"(?:\b(?:ya no|no|nao|nunca|jamas) (?:\w+ ){0,1}?(?:estoy|estamos|esta|estan|estuve|fui|fue|fuimos|llego|llegue|llegamos|llegaron|estou|estava|estao|fomos|foi|foram|chegou|cheguei|chegamos|chegaram|apareci\w*|apareceu|encontr\w+|ach(?:o|ei|amos)|qued\w+|fiqu\w+|ficamos|ficou|volvi\w*|voltou|volt\w+|regres\w+|entr[eoa]\w*|durmi\w*|dormi\w*)|"
    r"(?:\bnot|n't|\bnever) (?:\w+ ){0,1}?(?:at|in|on|go|went|got|get|made it|make it|come|came|reached|arrived|stay|stayed|show|showed|sleep|slept|return|returned|find|found|been)(?: (?:up|back|her|him|them))?|\b(?:no one|nobody) (?:is|was)|(?<!t )\b(?:moved|got|came|went) out(?: of)?|\b(?:isn't|aren't|wasn't|weren't|not)|"
    r"(?<!personne )(?<!personne)(?:\bne |\bn'|\bjamais )(?:suis|sommes|est|etes|etais|etait|etions|etaient|ai|avons|a|sont)(?: (?:pas|plus|jamais))*(?: (?:arrivee?s?|allee?s?|rentree?s?|revenue?s?|restee?s?|venue?s?))?|"
    r"(?<!no )(?<!no me )\b(?:sali|salimos|me fui|nos fuimos)|\b(?:i|we)(?: have| already| just)? left|(?<!nao )\b(?:sai|saimos)|\b(?:j'ai|nous avons|on a) quitte|(?<!pas )\b(?:suis|sommes) partie?s?)"
    r"(?: (?:en|at|in|to|na|no|em|a|al|au|aux|dans|de|del|do|da|du|ao|para|par|the|la|el|le|o|on|inside|from))*(?: l'| a l'| )?$")


_FAMILY = re.compile(r"(?:^|[.,;!?]\s*)(?:the|los|las|les|os|familia|familie|famille|family) [A-ZÁÉÍÓÚÑ][\w'’-]+\W*$", re.I)


def family_name(text: str, place: str) -> bool:
    """"All okay. The Quinns" is a signature, not a place."""
    at = text.find(place)
    if at > 0 and re.search(r"(?:^|[.,;!?]\s*)(?:the|los|las|les|os|la familia|familia|famille|the family) $", text[:at], re.I) and re.fullmatch(r"[A-ZÁÉÍÓÚÑ][\w'’-]+", place) and text[at:].rstrip(" .!") == place:
        return True
    return bool(re.fullmatch(r"(?:the|los|las|les|os) [A-ZÁÉÍÓÚÑ][\w'’-]+", place, re.I)) and place.split()[-1][:1].isupper() and at >= 0 and bool(_FAMILY.search(text)) and text[at:].rstrip(" .!") == place


# To send a family to a place, the message has to say that the person is there. What is not said is not saved: FARO keeps the person and leaves the place out.
_IS_THERE = re.compile(
    r"\b(?:estoy|estamos|estan?|ando|andamos|sigo|sigue[n]?|seguimos|continua\w*|qued\w+|llegue|llegamos|llego|llegaron|llevaron|trajeron|pasaron|mandaron|vine|vinimos|vino|dormi\w*|durm\w+|duerm\w+|viv(?:o|imos|en?)|vi|vimos|encontr(?:e|amos)|refugi\w+|metimos|subi(?:mos)?|(?:fui|fuimos|voy|vamos) a|salvo|bien|aqui|cerca|junto|toy|sta|aki|rescataron|tengo|tenemos|somos|pas(?:e|amos) la noche|seguridad|volvi|volvimos|registr\w+|deje|dejamos|tranquil[oa]s?|"
    r"am|i'?m|are|we'?re|is|he'?s|she'?s|they'?re|still|stay\w*|safe|ok|okay|fine|alive|here|made it|evacuated us to|rescued|(?:got|went|came|moved|walked|drove|ran) to|took|brought|rode (?:it|this) out|slept|sleep\w*|lives?|living|saw|found|camp\w*|hid\w*|wait\w*|near|have|spent|back (?:at|in)|walking|left \w+(?: \w+)? (?:at|in|on)|"
    r"estou|esta[o]?|tou|continuo|fiquei|ficamos|fico|ficou|cheguei|chegamos|chegou|levaram|trouxeram|viemos|vim|(?:fomos|fui) para|dorm\w+|moro|moramos|mora|bem|perto|agora|temos|tenho|deixei|deixamos|seguranca|pass(?:ei|amos) a noite|"
    r"suis|sommes|est|sont|reste\w*|arrive\w*|emmene\w*|amene\w*|dor[ts]?|dormi|dormons|habit(?:e|ent|ons)|vu|vue|abri|ici|pres|va|vais|laisse|securite|passe la nuit)\b")
_IS_NOT = re.compile(r"\b(?:no|not|never|nunca|jamas|jamais|nao|ne|ni|nor|neither|none|nobody|nadie|ninguem|tampoco|without|sin|sem|couldn'?t|could not|was|were)\b|n't\b|\bn'|\bused to\b")
_COMES_FROM = re.compile(r"(?:\b(?:from|out of|outside|off|desde|de|del|do|da|dos|das|du|des))(?: (?:la|el|las|los|the|my|mi|a|o|l'|le))?\s*$")
_LITTLE_TALK = re.compile(r"^(?:\W|\d|(?:en|at|in|on|na|no|em|a|al|au|aux|dans|chez|the|la|el|las|los|le|les|o|l'|my|mi|hola|hello|hi|ola|bonjour|salut|soy|sou|this|c'est|todos?|todas?|all|both|we|i|y|and|e|et|tudo|tout|toda|familia|family|famille|here|reporting|checking|mama|papa|mom|dad|now|ahora|ya|ja|hoy|today)\b|\b[A-ZÁÉÍÓÚÑÂÊÔÃÕÇ][\w'’-]*)*$")


_PLACED = re.compile(r"(?:\b(?:en|at|in|on|inside|to|into|near|by|behind|under|na|nas|no|nos|num|numa|em|para|a|al|hasta|dentro de|cerca de|junto a|perto d[aeo]|desde|from|au|aux|dans|chez|sur|pres d[eu]|sous|across|outside|x|por|hacia|with|con|com|avec)\b|\ba l')(?: (?:la|el|las|los|the|my|mi|a|o|l'|le|les|un|una|um|uma|une))?\s*$")
_WHOLE_ANSWER = re.compile(r"\s*(?:$|[.,;:!?()\n/-]|\d|[A-ZÁÉÍÓÚÑÂÊÔÃÕÇ])")


def is_there(text: str, place: str) -> bool:
    at = text.find(place)
    if at < 0:
        return True
    parts = re.split(r"[.;!?\n]|,|\b(?:y|and|but|pero|e|mas|et|mais|so|asi que|then|luego|ahora|now|agora|maintenant)\b", text[:at])
    clause = parts[-1]
    if len(parts) > 1 and clause.strip() and re.search(r"\b(?:y|and|e|et)\b\s*$", text[:at][:-len(clause)]) and not _IS_THERE.search(fold(clause)) and _IS_THERE.search(fold(parts[-2])):
        clause = parts[-2] + " " + clause  # "tengo techo y comida en la escuela" is one thing said
    f = fold(clause).replace("’", "'")
    placed = _PLACED.search(f) and not (re.search(r"\bvi [ao]$", f.rstrip()) and detect_language(text) == "pt")  # in Portuguese "vi a ponte" is "I saw the bridge"
    if not placed and re.match(r"(?:la|el|the|a|o|le|l')\b", place, re.I) and not clause.strip():
        return False
    if not placed and not re.match(r"(?:chez|en|at|in|cerca|near)\b", place, re.I) and not (_LITTLE_TALK.match(clause) and _WHOLE_ANSWER.match(text[at + len(place):])):
        return False  # "the school is closed" speaks about the school; "Ana Ruiz, north school" says where she is
    if re.search(r"\b(?:(?:was|were) going|would|wanted|planned|iba|ibamos|pensab\w+|quer\w+|ia|iamos|queria\w*|allais|allions|voulai\w+) ", f):
        return False  # a plan is not a place
    said = list(_IS_THERE.finditer(f))
    if _COMES_FROM.search(f) and not re.search(r"\b(?:habla|escrib\w+|writing|calling|cerca|near|perto|pres|lado|side|front|frente|atras|behind|soy|somos|sou|dentro|inside)\b", f):
        return False
    if said:
        near = f[:said[-1].start()]  # the "no" that counts is the one of this verb: "no estoy herido, sigo en..." does not deny the place
        return not re.search(r"\bused to $|(?:\b(?:no|not|never|nunca|jamas|nao|ne|nor|ni)|n't)(?: (?:me|lo|la|le|nos|se|even|mas|ha|han))? $|\bn'$|\b(?:no one|nobody|nadie|ninguem|personne|neither|ninguno|nenhum|aucun)\b(?: \w+){0,3} $", near) and not re.match(r"\s*(?:pas|plus|jamais|not)\b", f[said[-1].end():])
    return not _IS_NOT.search(f) and bool(_LITTLE_TALK.match(clause))


_SPOT = re.compile(r"(?:\b(?:en|at|in|on|inside|into|near|by|behind|under|na|nas|no|nos|num|numa|em|al|hasta|dentro de|(?:cerca|lado|frente|afuera|fuera|atras|encima|debajo|orilla) (?:de|del)|junto a|perto d[aeo]|au|aux|dans|chez|sur|pres d[eu]|sous|outside|across|entre|between|passing|past|toward|towards|hacia|"
                   r"(?:leaving|left|reach\w*|evacua\w*|caminando por|walking|out of|away from|salir de|sali\w* de|sair d[aeo]|sortir d[eu]|from|desde|address(?: is)?|direccion(?: es)?|soy de|somos de|gente de|vecinos de|viv\w+|mor[ao]\w*|live[sd]?|habit\w+))|"
                   r"\b(?:to|a|para|x)|\ba l')(?: (?:la|el|las|los|the|my|mi|a|o|l'|le|les|un|una|um|uma|une|this|that|our|esta|este))?\s*$")
_THING = re.compile(r"^(?:(?:la|el|the|a|an|un|una|o|um|uma|le|my|mi|any|some|algun|alguna|otro|otra|tu|your|su) )*(?:street|calle|rua|rue|cars?|carros?|coche|camion\w*|trucks?|bus|buses|van|moto\w*|bicycle|cilindro\w*|gas|roads?|carretera|estrada|motel rooms|rooms?|rio|river|shelters?|albergues?|refugios?|hospital(?:es|s)?|casas?|house|home|tenon|"
                    r"ambulanc\w*|police|bomberos|puerta|door|window|ventana|telefono|phone|pared|wall|escombros|rubble|listas?|work|trabajo|city|ciudad|town|pueblo)$")
_ANY = re.compile(r"^(?:any|some|algun|alguna|un|a|otro|another|tu|your|que|which) ")


_NOBODY_COULD_FIND = re.compile(r"(?:(?:la|el|las|los|the|a|an|un|una|o|um|uma|le|l'|mi|my|minha|meu|ma|mon|our|nuestra|nossa|notre|toda?|whole|entire|flooded|inundad[oa]) ?)*(?:streets?|calles?|ruas?|rues?|countryside|areas?|neighbou?rhood|zona|casas?|house|home|maison|edificio|predio|building|immeuble|cuarto|quarto|room|chambre|cocina|kitchen|cozinha|cuisine|bano|bathroom|sala|"
                                r"cars?|carros?|coche|voiture|camion|camioneta|truck|bus|van|tractor|field|campo|river|rio|riviere|road|carretera|estrada|route|puerta|door|porta|porte|wall|pared|escombros|rubble|trabajo|work|bomba|cilindro\w*|agua|water)")


def of_the_writer(text: str, place: str) -> bool:
    """"This is Tom in Ohio, looking for my sister": Ohio is where Tom is, not where she was seen."""
    before = re.split(r"[.;!?\n]", text[:max(text.find(place), 0)])[-1]
    if re.search(r"\b(?:ando|estoy|estamos|sigo|staying|i'?m (?:at|on)|estou|je suis (?:a|au|chez)) (?:\w+ )?$|\b(?:ando|estoy|estamos|sigo|estou) (?:en|na|no)\b", fold(before)) and re.search(r"lista|desaparecid|missing|disparu", fold(text)):
        return False  # someone who was on the list says where she is
    return bool(re.search(r"(?:\b(?:this is|i'm|i am|my name is|soy|me llamo|les habla|habla|sou|je suis|c'est)\b[^,]{0,40}|\b(?:writing|calling|escribo|llamo|escrevo|ligo|j'ecris|j'appelle)\b.{0,15})(?:\b(?:in|from|at|en|desde|de|em|da|do|a)|à) (?:the |la |el )?$", fold(before).replace("’", "'"))) \
        and not re.search(r"\b(?:busc|looking|search|procur|cherch|last seen|vi |vieron|saw)", fold(before))


_ASKS_ABOUT = re.compile(r"(?:^|[.;!?¿]\s*)\W*(?:(?:ya|todavia|ainda|still|y) )*(?:hay|habra|sirve|abre[n]?|a que hora|como llego|como se llega|is there|are there|is the|what time|how do (?:i|we) get|does anyone know if|tem|ha|que horas|como chego|y a-t-il|est-ce que|a quelle heure|comment aller)\b[^.;!]*\?")
_RIDE = re.compile(r"\b(?:raite|aventon|viajes?|traslados?|transporte|flete\w*|rides?|lift|carona|trajets?)\b[^.;!?]*\b(?:a|al|to|ate|para|au)(?: (?:the|la|el))? $")


def says_where(text: str, place: str) -> bool:
    """A place that is only spoken about ("the bridge is out", "we have a gym") is not where anybody is."""
    at = text.find(place)
    if at < 0:
        return True
    plain = fold(place)
    if _RIDE.search(fold(text[:at])) or any(m.start() <= at < m.end() for m in _ASKS_ABOUT.finditer(fold(text))):
        return False  # "is there water in the north zone?", "rides to the hospital"
    if _ANY.match(plain) and _THING.match(plain) or re.fullmatch(r"(?:la|the|a|o) (?:street|calle|rua)", plain):
        return False
    core = re.sub(r"^(?:la|el|las|los|the|my|mi|a|an|o|un|una|le|l') ?", "", place, flags=re.I)
    if re.search(r"\d", core) or re.search(r"(?:^|\s)[A-ZÁÉÍÓÚÑ][\w'’-]*[a-záéíóúñ]", core):
        return True  # it has a name or a number: nobody writes "building 90" for nothing
    before = re.split(r"[.;!?\n]", text[:at])[-1]
    f = fold(before).replace("’", "'")
    if _SPOT.search(f) and not (re.search(r"\ba $", f) and detect_language(text) == "en") or re.match(r"(?:chez|en|at|in|cerca|near)\b", place, re.I):
        return True
    return bool(_WHOLE_ANSWER.match(text[at + len(place):]) and (not before.strip() or re.search(r"[,:(-]\s*$", before) or re.search(r"\b[A-ZÁÉÍÓÚÑ][\w'’-]+\s*$", before)))


def not_there(text: str, place: str, search: bool = False) -> bool:
    """"No estoy en la escuela" must never tell the family that she is in the school."""
    at = text.find(place)
    before = re.split(r"[.;!?]|, (?!i\b)", text[:at])[-1]  # only what is said in the same breath
    if re.search(r"\b(?:help|aid|assistance|water|food|trucks?|nobody|no one|noone|ayuda|agua|comida|camion\w*|nadie|ajuda|caminhao|ninguem|aide|eau|personne|secours|they)\b", fold(before)):
        search = True  # what did not arrive there is the help: the people are waiting for it
        if not re.search(r"\b(?:estoy|estamos|i'?m|we'?re|estou|suis|sommes)\b[^,]*$", fold(before)):
            return False
    said = _NOT_THERE.search(fold(before).replace("’", "'")) if at > 0 else None
    return bool(said) and not (search and re.match(r"(?:sali|moved|got|came|went|sai|\w+ (?:have |already |just )?left|suis part|sommes part)", said.group()))  # where a missing person left from is worth keeping


_PLACE_WORD = re.compile(r"\b(?:escuela|colegio|secundaria|primaria|kinder|iglesia|capilla|templo|parroquia|catedral|gimnasio|estadio|cancha|parque|plaza|mercado|tienda|farmacia|hospital|clinica|centro|puesto|estacion|terminal|aeropuerto|puerto|muelle|playa|puente|tunel|hotel|motel|refugio|albergue|casa|apartamento|departamento|"
    r"edificio|torre|piso|nivel|techo|azotea|sotano|patio|salon|biblioteca|universidad|oficina|fabrica|bodega|taller|finca|rancho|granja|aldea|pueblo|villa|barrio|colonia|canton|caserio|loma|cerro|orilla|gasolinera|comisaria|cuartel|alcaldia|campamento|carpa|esquina|asilo|call center|panaderia|kilometro|km|zona|sector|"
    r"school|college|church|chapel|temple|mosque|gym|stadium|arena|park|square|market|store|shop|mall|pharmacy|clinic|center|centre|station|depot|terminal|airport|port|pier|dock|marina|beach|bridge|tunnel|inn|shelter|house|place|apartment|building|tower|floor|roof|attic|basement|yard|hall|library|university|office|factory|"
    r"warehouse|farm|barn|cannery|village|neighborhood|hill|riverbank|gas station|police station|fire station|city hall|camp|campground|tent|corner|nursing home|lobby|garage|parking lot|lot|diner|bakery|restaurant|ferry|exit|mile|room|cabin|creek|lake|"
    r"escola|igreja|ginasio|estadio|quadra|praca|mercado|loja|posto|rodoviaria|aeroporto|porto|praia|ponte|abrigo|apartamento|predio|andar|telhado|laje|porao|salao|universidade|escritorio|sitio|vila|bairro|morro|delegacia|prefeitura|creche|padaria|garagem|"
    r"ecole|lycee|eglise|chapelle|gymnase|stade|parc|place|marche|magasin|pharmacie|hopital|clinique|gare|aeroport|pont|refuge|abri|maison|appartement|immeuble|etage|toit|cave|cour|salle|bibliotheque|universite|bureau|usine|ferme|village|quartier|caserne|mairie|camping|port|plage|creche|boulangerie)s?\b")
_COUNTRY = re.compile(r"(?:the )?(?:haiti|mexico|guatemala|honduras|el salvador|nicaragua|costa rica|panama|cuba|venezuela|colombia|ecuador|peru|bolivia|chile|argentina|uruguay|paraguay|brasil|brazil|espana|spain|france|francia|portugal|canada|pakistan|india|china|japan|usa?|u\.s\.?a?\.?|united states|estados unidos|etats-unis|uk|england|"
                      r"republica dominicana|dominican republic|puerto rico|africa|europe|europa|america)", re.I)
_NEEDY = re.compile(r"(?:^|[.;!?]\s+|\b(?:in|at|here|people of|people from|gente de|la gente de) )((?:[A-ZÁÉÍÓÚÑ][\w'’-]+)(?: (?:de |del |la |des |du )?[A-ZÁÉÍÓÚÑ\d][\w'’-]*){0,4}) (?:is (?:full|flood|under|cut|without)|needs? (?:help|water|food|aid|medic|doctor|us)|has no|have no|necesita|esta (?:lleno|sin|inundad)|está (?:lleno|sin|inundad)|precisa de|a besoin)")
_PEOPLE_OF = re.compile(r"\b(?i:people|residents|families|kids|children|group|gente|vecinos|habitantes|familias|ninos|niños|moradores|pessoas|habitants|gens)(?i: who live)? (?:of|from|at|in|near|de|del|da|do|du|en|em)(?: the| la| el)? ([A-ZÁÉÍÓÚÑ][\w'’-]+(?: (?:de |del |la |des |du )?[A-ZÁÉÍÓÚÑ\d][\w'’-]*){0,4})")
_FROM = re.compile(r"(?:^|[.;!?]\s+)(?i:us |we are |somos )?(?i:from|desde|de) ([A-ZÁÉÍÓÚÑ][\w'’-]+(?: [A-ZÁÉÍÓÚÑ\d][\w'’-]*){0,3}),")
_NOT_NAMED = re.compile(r"(?:we|i|they|you|he|she|my|our|people|please|the|this|here|everybody|everyone|nobody|god|today|children|families|victims|nosotros|ellos|gente|todos|hello|good|also|now)\b", re.I)
_ADDRESS = re.compile(r"(?:^|[.;!?\n]\s*)(\d{1,5} [A-ZÁÉÍÓÚÑ][\w'’-]+(?: [A-ZÁÉÍÓÚÑ][\w'’-]+){0,3})(?=\s*(?:$|[.,;!?\n]))")


def place_alone(text: str, names: list[str]) -> str | None:
    """No word before it: "118 Birch." or "Saint Marc needs water"."""
    for pattern in (_ADDRESS, _NEEDY, _PEOPLE_OF, _FROM):
        for m in pattern.finditer(text):
            if not _NOT_NAMED.match(m.group(1)) and not any(n in m.group(1) or m.group(1) in n for n in names):
                return m.group(1)
    return None


def _nameless(text: str, spans: dict) -> str:
    """The same message with every name of a person replaced, so that only what happened is left."""
    for _, a, b in sorted(spans["P"] + spans["R"], key=lambda x: -x[1]):
        text = text[:a] + "Ana" + text[b:]
    return text


def read_offline(text: str) -> Understanding:
    """What FARO uses without the trained model: an open multilingual model with our own heads, and rules for the rest.
    If the language model file is missing, a 400 KB classifier and tagger take its place."""
    from . import semantic
    from .local_reader import classify, probabilities
    u, guess, deep = by_rules(text), None, None
    if semantic.ready():
        deep = semantic.read(text)
        small = probabilities(text) or [1 / 6] * 6
        p = [a ** 0.85 * b ** 0.15 for a, b in zip(deep["intent"].tolist(), small)]  # the small reader gets a minority vote; share chosen on data/dev.txt
        best = p.index(max(p))
        guess = INTENTS[best], p[best] / sum(p), deep["risk"]
    else:
        guess = classify(text)
    if guess:
        intent, sure, risk = guess
        if sure < 0.4 and u.intent != "other":
            intent = u.intent
        if deep and intent == "search" and not SEARCH.search(fold(text)) and not deep["spans"]["P"] and not _SOMEONE.search(fold(text)):
            p[INTENTS.index("search")] = 0  # "I would like some information" looks for something, not for someone
            intent = INTENTS[p.index(max(p))]
        if deep and intent == "offer" and (_NOT_GIVING.search(fold(text)) or (_PLEA.search(fold(text)) and not OFFER.search(fold(text)))):
            intent = "help"  # "we are asking for help" is never an offer
        if deep and intent in ("search", "other") and deep["spans"]["P"] and _SAW.search(fold(text)) and not SEARCH.search(fold(text)):
            intent = "safe"  # "I saw Ana at the gym" tells where she is, it does not look for her
        if deep and intent in ("search", "offer", "other") and (deep["spans"]["P"] or deep["spans"]["R"] or re.search(r"unidentified|sin identificar", fold(text))) and is_notice(text):
            intent = "safe"
        calm = intent in ("offer", "other")
        bare = _nameless(text, deep["spans"]) if deep else text  # a surname must not look like an illness, and neither must a street
        said = medical_signal(bare)
        if deep:
            u.medical = said = said and not (intent in ("safe", "search", "offer") and only_care(bare))
            if intent != "medical" and risk >= MAYBE_HURT and not said:
                risk = min(risk, semantic.read(re.sub(_STREET.pattern, "the street", bare, flags=re.I))["risk"])
        if (_FLAT.search(fold(text)) or _THING_DIED.search(fold(text)) or _ASKS_ALIVE.search(fold(text))) and not said:
            risk = min(risk, 0.2)
        u.medical = intent == "medical" or (not calm and (u.medical or said or risk >= ((0.9 if intent in ("safe", "search") else MEDICAL_DOUBT_DEEP) if deep else MEDICAL_DOUBT)))  # a false alarm costs a minute
        weak = bool(deep) and u.medical and risk < RULE_ALONE  # a word like "bleeding" and a reader that sees nothing wrong: a person looks early, not first
        u.medical = u.medical and not weak
        u.doubt = weak or bool(deep) and not u.medical and (risk >= {"offer": 0.6, "safe": 0.45, "search": 0.45}.get(intent, MAYBE_HURT) or said) \
            and not ((_DENIED.search(fold(text)) or _FLAT.search(fold(text))) and not said and risk < 0.9)  # whatever else the email is about
        lost = bool(deep) and intent in ("offer", "other", "safe") and sum(p[1:3]) / sum(p) >= MAYBE_PLEA  # INTENTS[1:3] are help and medical
        u.intent, u.unsure, u.source = intent, sure < 0.5 or lost or bool(deep and death_meaning(text) >= DEATH_MAYBE), "multilingual reader" if deep else "built-in reader"
        if intent in ("safe", "help", "medical") and not u.people and u.reporter:
            u.people = [{"name": u.reporter, "age": u.age_hint}]
    u = _with_context(u, text, deep["spans"] if deep else None)
    if not u.medical and not u.doubt:
        from .guide import hidden_peril
        u.doubt = hidden_peril(text)
    u.location = whole_place(text, u.location)
    if not u.location and u.intent in ("safe", "help", "medical", "search", "offer"):
        names = [n for n in (u.reporter, *(p["name"] for p in u.people)) if n]
        u.location = whole_place(text, place_after_at(text, names))
        if not u.location and u.intent in ("help", "medical"):
            u.location = place_alone(text, names)
    if u.location and (_COUNTRY.fullmatch(fold(u.location)) or (u.intent == "other" and not re.search(r"\d|\b(?!El\b|La\b|The\b)[A-ZÁÉÍÓÚÑ][a-záéíóúñ]", u.location))):
        u.location = None  # nobody finds a person with "Haiti", and a question about a park is not a person in the park
    if u.location and (not_there(text, u.location, u.intent == "search") or not says_where(text, u.location) or (u.intent == "search" and of_the_writer(text, u.location))
                       or (u.intent == "offer" and re.fullmatch(r"(?:mi|my|minha|meu|ma|mon|our|nuestr[oa]) [\w'’-]+", u.location, re.I)) or (_NOBODY_COULD_FIND.fullmatch(fold(u.location)) and not (u.intent in ("safe", "search") and re.match(r"(?:mi|my|minha|ma|our|nuestra|nossa|notre) ", u.location, re.I))) or (u.intent == "safe" and not is_there(text, u.location)) or family_name(text, u.location) or (_NOT_A_PLACE.match(fold(u.location)) and len(u.location.split()) <= 2) or re.fullmatch(r"(?:(?:la|el|the|an?|una?|a|o|une?|this|that|our|their|esta|nuestra) )?(?:areas?|zona|region|medical care|disaster|desastre|desastres?|mundo|monde|world|pais|country|state|estado)", fold(u.location))):
        u.location = None
    return u


def _disagree(a: Understanding, b: Understanding) -> bool:
    """Both name someone, and not the same people: the likely sign of a swapped writer and missing person."""
    x, y = ({fold(p["name"]).split()[0] for p in u.people if p["name"]} for u in (a, b))
    writer = {fold(b.reporter).split()[0]} if b.reporter else set()
    return bool(x and y and not x & y) or (a.intent == "search" and bool(x & writer))  # nobody looks for themselves


class Understander:
    """Calls any OpenAI-compatible endpoint serving the trained weights. Without one, uses rules."""

    def __init__(self, base_url: str = "", model: str = "", api_key: str = "", timeout: float = 45, shadow: bool = False):
        self.base_url, self.model, self.api_key, self.timeout, self.shadow = base_url.rstrip("/"), model, api_key, timeout, shadow
        self.stats, self._pool = Counter(), ThreadPoolExecutor(1) if shadow else None

    @property
    def name(self) -> str:
        from . import semantic
        own = "multilingual reader" if semantic.ready() else "built-in reader"
        return own if self.shadow or not (self.base_url and self.model) else self.model

    def _compare(self, text: str, own: Understanding):
        """Shadow mode: the new model reads the same mail and decides nothing. Only totals are kept."""
        try:
            u = self.ask_model(text)
        except Exception:
            self.stats["shadow failed"] += 1
            return
        self.stats["shadow read"] += 1
        self.stats["same intent"] += u.intent == own.intent
        self.stats["health risk only we saw"] += own.medical and not u.medical
        self.stats["health risk only the model saw"] += u.medical and not own.medical

    def _call(self, text: str, again: list | None = None) -> str:
        r = httpx.post(
            f"{self.base_url}/chat/completions", timeout=self.timeout,
            headers={"Authorization": f"Bearer {self.api_key}"} if self.api_key else {},
            json={"model": self.model, "temperature": 0, "max_tokens": 400,
                  "messages": [{"role": "user", "content": f"{SYSTEM_PROMPT}\n\nEmail:\n{text}"}] + (again or [])},  # same shape as data/train.jsonl
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

    def ask_model(self, text: str) -> Understanding:
        """Ask, check, and if a check fails ask once more saying exactly what was wrong. A second failure is a failure."""
        raw = self._call(text)
        why = problem(raw, text)
        if why:
            self.stats["asked again"] += 1
            raw = self._call(text, [{"role": "assistant", "content": raw[:1500]}, {"role": "user", "content": f"That answer was rejected: {why}. Return the corrected JSON only."}])
        return parse_model_output(raw, text)

    def __call__(self, text: str) -> Understanding:
        from .lost import kin_of, is_found
        u = self._understand(text)
        if u.intent == "search" and is_found(text):
            # "I found a boy, he is looking for his mom Daniela": the child is found, and Daniela is who he looks for.
            kin = kin_of(text)
            u.intent, u.people = "safe", [p for p in u.people if not kin or p.get("name") != kin] or u.people[:1]
        return u

    def _understand(self, text: str) -> Understanding:
        from .roster import read_list  # here to avoid a circular import
        listed = read_list(text)
        if listed:
            return listed
        text = text.strip()[:4000]
        if not (self.base_url and self.model):
            return read_offline(text)
        if self.shadow:
            own = read_offline(text)
            self._pool.submit(self._compare, text, own)
            return own
        try:
            u = self.ask_model(text)
        except Exception as e:  # the case must survive any model failure
            log.warning("model failed, using rules: %s", type(e).__name__)
            u = read_offline(text)
            u.source += " (trained model unavailable)"
            return u
        own = read_offline(text)  # a second opinion that costs milliseconds
        if u.intent not in ("offer", "other") and not u.medical and (medical_signal(text) or own.medical):
            u.medical, u.source = True, "model + medical safety net"
        if u.intent != own.intent or _disagree(u, own):
            u.unsure = True  # two readers, two answers: a person looks
        return u
