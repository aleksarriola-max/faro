"""What FARO knows how to say besides its own work: a few safety notes, each from an official source, and answers about itself.

Fixed texts reviewed by a person. Nothing here is medical advice, and nothing is generated.
"""
from __future__ import annotations

import re

from .understand import fold

CHECKED = "2026-12-22"
READY_FLOOD = ("Ready.gov", "https://www.ready.gov/floods")
READY_QUAKE = ("Ready.gov", "https://www.ready.gov/earthquakes")
CPSC = ("CPSC", "https://www.cpsc.gov/s3fs-public/StayAlive.pdf")
CDC_POWER = ("CDC", "https://www.cdc.gov/natural-disasters/response/what-to-do-protect-yourself-during-a-power-outage.html")
CDC_WATER = ("CDC", "https://www.cdc.gov/water-emergency/about/index.html")

# First match wins, so the most urgent goes first. Only for people who say they are in trouble.
SAFETY = [
    ("gas", r"(?:olor|huele|smell\w*)[^.]{0,25}\bgas\b|\bgas (?:leak|smell)|fuga de gas",
     "Si huele a gas: sal ya con todos. No enciendas ni apagues luces ni uses el teléfono adentro. Llama a emergencias desde afuera.",
     "If you smell gas: leave now with everyone. Do not switch lights on or off or use a phone inside. Call emergency services from outside.", CPSC),
    ("car in water", r"(?:carro|coche|auto|camion\w*|car|truck|van)\b[^.]{0,40}(?:agua|hundi|inunda|water|sinking|flood)",
     "En un carro atrapado por agua rápida: quédense adentro. Si el agua sube dentro del carro, súbanse al techo.",
     "In a car trapped by fast water: stay inside. If water rises inside the car, get on its roof.", READY_FLOOD),
    ("rising water", r"agua[^.]{0,30}(?:sub|entr|metiendo|alcanz|crec)|inund|(?:water|river|tide)[^.]{0,30}(?:rising|coming|getting in|up fast)|flood",
     "Si el agua sube: vayan al piso más alto. No entren a un ático cerrado, el agua puede atraparlos. Suban al techo solo si hace falta y hagan señas.",
     "If water is rising: go to the highest floor. Stay out of a closed attic, water can trap you there. Use the roof only if you must, and signal for help.", READY_FLOOD),
    ("trapped", r"atrapad|escombro|derrumb|sepultad|encerrad|trapped|rubble|debris|collapsed|buried",
     "Si estás atrapado: cúbrete la boca. Golpea un tubo o una pared, usa un silbato o manda mensajes. Es mejor que gritar.",
     "If you are trapped: cover your mouth. Bang on a pipe or wall, use a whistle or send texts. That is better than shouting.", READY_QUAKE),
    ("power line", r"cable\w*[^.]{0,20}(?:caid|suelt|tirad|electric)|poste caido|power line|downed line|live wire",
     "Nunca toques un cable eléctrico caído ni pases por agua donde haya uno.",
     "Never touch a fallen power line, and do not go through water that has one in it.", CDC_POWER),
    ("generator", r"generador|planta electrica|generator|parrilla|carbon adentro|grill inside",
     "Un generador va siempre afuera, a más de 6 metros de puertas y ventanas. Su gas no huele y mata.",
     "A generator always stays outside, more than 20 feet from doors and windows. Its fumes have no smell and can kill.", CDC_POWER),
    ("water to drink", r"sin agua|agua (?:potable|limpia|para tomar)|agua sucia|no (?:hay|tenemos) agua|no water|drinking water|out of water|clean water|flood water",
     "Si no tienes agua embotellada: hierve agua clara a borbotones 1 minuto, o 3 minutos en lugares a más de 2,000 metros. Hervir no quita combustible ni químicos.",
     "If you have no bottled water: bring clear water to a rolling boil for 1 minute, or 3 minutes above 6,500 feet. Boiling does not remove fuel or chemicals.", CDC_WATER),
]

ABOUT = [
    ("who", r"robot|maquina|persona o|humano|human|machine|\bbot\b|quien (?:eres|contesta|maneja|son)|who (?:runs|are you|answers)|que (?:es|significa) (?:esto|faro)|what (?:is|does) (?:this|faro)|cruz roja|red cross",
     "Soy FARO, un programa. Leo correos después de un desastre y ayudo a que las familias se encuentren. No soy la Cruz Roja ni una autoridad. Un equipo de personas revisa los casos delicados.",
     "I am FARO, a program. I read emails after a disaster and help families find each other. I am not the Red Cross or an authority. A team of people reviews delicate cases."),
    ("privacy", r"mis datos|privacidad|quien (?:ve|lee)|seguro (?:esto|escribir)|my data|privacy|who (?:sees|reads)|is (?:this|it) safe",
     "Guardo solo lo que escribes. Si alguien te busca, te pregunto antes de decirle nada. Responde BORRAR y elimino tus datos.",
     "I keep only what you write. If someone looks for you, I ask you before telling them anything. Reply DELETE and I erase your data."),
    ("cost", r"cuanto cuesta|cobran|gratis|\bcosto\b|how much|is it free|\bcost\b",
     "Es gratis para las familias.", "It is free for families."),
    ("how", r"como (?:funciona|uso|se usa|busco|hago)|no entiendo|how (?:does|do) (?:this|it|i)|don'?t get how",
     "Escribe con tus palabras. Si buscas a alguien: nombre, apellidos, edad y dónde estaba. Si estás bien: tu nombre, apellidos, edad y dónde estás.",
     "Write in your own words. If you are looking for someone: their name, surname, age and where they were. If you are safe: your name, surname, age and where you are."),
    ("press", r"periodista|entrevista|reporter|journalist|interview|\bpress\b|herald|noticiero",
     "Para prensa, una persona del equipo leerá tu mensaje. No comparto datos ni cifras de personas.",
     "For press, someone on the team will read your message. I do not share data or figures about people."),
    ("not me", r"replica|temblor|sismo|clima|lluvia|luz|carretera|escuela|aftershock|quake|weather|rain|power|highway|school|airport",
     "No tengo noticias ni pronósticos. Para eso, sigue a las autoridades de tu zona.",
     "I have no news or forecasts. For those, follow the authorities in your area."),
]


def safety_note(text: str, intent: str, lang: str) -> str | None:
    if intent not in ("help", "medical"):
        return None
    t = fold(text)
    for _, pattern, es, en, (name, url) in SAFETY:
        if re.search(pattern, t):
            return (f"{es}\n(Fuente: {name}, {url})" if lang == "es" else f"{en}\n(Source: {name}, {url})")
    return None


# Danger right now that is not a health case. It only changes the order of the desk and who gets warned, so a false alarm costs a minute.
PERIL = [
    ("trapped", r"atrapad|encerrad|(?:bajo|debajo de|entre) (?:los |el )?(?:escombros?|derrumbe)|sepultad|\btrapped|(?:under|beneath) (?:the |all the )?(?:rubble|debris)|buried|"
                r"(?:no podemos|no puedo|no puede|no pueden) (?:salir|bajar)|(?:can'?t|cannot|can not|unable to) (?:get out|get down|escape)"),
    ("gas", r"(?:olor|huele|smell\w*)[^.]{0,25}\bgas\b|\bgas (?:leak|smell)|fuga de gas"),
    ("fire", r"\bhay (?:fuego|un incendio)|se (?:esta )?(?:quemando|incendi)|\bon fire\b|\bfire (?:is|below|next|in)\b"),
    ("rising water", r"agua[^.]{0,20}(?:subiendo|sube\b|entrando|metiendo|alcanz)|metiendo el agua|(?:water|river|tide)[^.]{0,15}(?:rising|coming in|getting in|up fast)"),
]
_PAST = re.compile(r"(?:ya no|no estoy|no estamos|not|never|no longer|estuve|estuvimos|was|were|no hay|there is no)\W+(?:\w+\W+){0,2}$")


def peril(text: str, intent: str) -> str | None:
    """What threatens this person now, or None. People who are safe or offering help are never in it."""
    if intent not in ("help", "medical", "search"):
        return None
    t = fold(text)
    for name, pattern in PERIL:
        for m in re.finditer(pattern, t):
            if not _PAST.search(t[max(0, m.start() - 30):m.start()]) and not (m.group().startswith("hay") and t[:m.start()].endswith("no ")):
                return name
    return None


def about(text: str, lang: str) -> str | None:
    t = fold(text)
    for _, pattern, es, en in ABOUT:
        if re.search(pattern, t):
            return es if lang == "es" else en
    return None
