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
    ("trapped", r"(?:under|beneath|below|in|inside|beneth) (?:\w+ ){0,3}?(?:rub+[a-z]*les?|rubbles?|debris|wreckage|concrete|collapsed \w+|crumbled \w+)|alive (?:\w+ ){0,2}?(?:under|beneath|inside)|(?:people|someone|somebody|child\w*|men|women) (?:\w+ ){0,3}?(?:still )?under (?:the |a |their )?(?:\w+ )?(?:house|houses|building|school|church|wall|walls)\b|"
                r"(?:house|wall|roof|building|blocks?|truck) (?:\w+ ){0,2}?(?:fell|collapsed|crumbled|came down) (?:on|over|with)|need (?:a )?(?:rescue|search)|viv[oa]s? (?:bajo|debajo|embaixo|debaixo)|vivante?s? sous|atrapad|escombro|derrumb|sepultad|encerrad|trapped|rubble|debris|collapsed|buried",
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


# The same notes in Portuguese and French, by name.
SAFETY_MORE = {
    "gas": ("Se há cheiro de gás: saia agora com todos. Não acenda nem apague luzes. Não use o telefone lá dentro. Ligue para a emergência do lado de fora.",
            "Si ça sent le gaz : sortez tout de suite avec tout le monde. N'allumez et n'éteignez rien. Pas de téléphone à l'intérieur. Appelez les secours dehors."),
    "car in water": ("Em um carro preso por água rápida: fique dentro. Se a água subir dentro do carro, suba no teto.",
                     "Dans une voiture bloquée par une eau rapide : restez dedans. Si l'eau monte dans la voiture, montez sur le toit."),
    "rising water": ("Se a água sobe: vá para o andar mais alto. Não entre em um sótão fechado, a água pode prender você. Suba no telhado só se for preciso e faça sinais.",
                     "Si l'eau monte : allez à l'étage le plus haut. N'entrez pas dans un grenier fermé, l'eau peut vous y bloquer. Montez sur le toit seulement s'il le faut et faites des signes."),
    "trapped": ("Se você está preso: cubra a boca. Bata em um cano ou na parede, use um apito ou mande mensagens. É melhor do que gritar.",
                "Si vous êtes coincé : couvrez votre bouche. Tapez sur un tuyau ou un mur, utilisez un sifflet ou envoyez des messages. C'est mieux que crier."),
    "power line": ("Nunca toque em um fio elétrico caído. Não passe por água onde há um fio.", "Ne touchez jamais un câble électrique tombé. Ne passez pas dans une eau où il y en a un."),
    "generator": ("Um gerador fica sempre do lado de fora, a mais de 6 metros de portas e janelas. O gás dele não tem cheiro e mata.",
                  "Un générateur reste toujours dehors, à plus de 6 mètres des portes et des fenêtres. Son gaz n'a pas d'odeur et peut tuer."),
    "water to drink": ("Se não tem água engarrafada: ferva água clara por 1 minuto, ou 3 minutos em lugares acima de 2.000 metros. Ferver não tira combustível nem químicos.",
                       "Sans eau en bouteille : faites bouillir de l'eau claire 1 minute, ou 3 minutes au-dessus de 2 000 mètres. Bouillir n'enlève ni l'essence ni les produits chimiques."),
}
SAFETY_WORDS = {  # what the Spanish and English patterns would miss
    "gas": r"cheiro de gas|vazamento de gas|sent le gaz|odeur de gaz|fuite de gaz", "car in water": r"voiture[^.]{0,40}(?:eau|inond)|carro[^.]{0,40}(?:agua|alagad)",
    "rising water": r"agua[^.]{0,30}(?:subindo|entrando)|alagad|l'eau (?:monte|entre|rentre)|inond", "trapped": r"\bpres[oa]s? (?:no|na|em|debaixo|dentro)|soterrad|coince|decombres|escombros",
    "power line": r"fio[^.]{0,20}(?:caid|solto|eletric)|cable[^.]{0,20}(?:tomb|electrique)", "generator": r"gerador|generateur|groupe electrogene",
    "water to drink": r"sem agua|precis\w+ de agua|agua potavel|besoin d'eau|pas d'eau|plus d'eau|eau potable",
}
ABOUT_MORE = {
    "who": (r"quem (?:e voce|responde)|o que e (?:isso|o faro)|cruz vermelha|qui (?:etes|es|repond)|c'est quoi|croix.rouge",
            "Sou o FARO, um programa. Leio e-mails depois de um desastre e ajudo famílias a se encontrar. Não sou a Cruz Vermelha nem o governo. Uma equipe de pessoas cuida dos casos difíceis.",
            "Je suis FARO, un programme. Je lis des emails après une catastrophe et j'aide les familles à se retrouver. Je ne suis ni la Croix-Rouge ni l'État. Une équipe s'occupe des cas difficiles."),
    "privacy": (r"meus dados|privacidade|quem (?:ve|le)|mes donnees|vie privee|qui (?:voit|lit)",
                "Guardo só o que você escreve. Se alguém procurar você, pergunto a você primeiro. Responda APAGAR e eu apago tudo.",
                "Je garde seulement ce que vous écrivez. Si quelqu'un vous cherche, je vous demande d'abord. Répondez EFFACER et j'efface tout."),
    "cost": (r"quanto custa|e de graca|gratis|combien|gratuit|payant", "É de graça para as famílias.", "C'est gratuit pour les familles."),
    "how": (r"como (?:funciona|uso)|nao entendo|comment (?:ca marche|faire)|comprends pas",
            "Escreva como você fala. Se procura alguém: nome, idade e onde estava. Se está bem: seu nome, sua idade e onde está.",
            "Écrivez comme vous parlez. Si vous cherchez quelqu'un : son nom, son âge et où il était. Si vous allez bien : votre nom, votre âge et où vous êtes."),
    "press": (r"jornalista|entrevista|imprensa|journaliste|interview|presse", "Para a imprensa, uma pessoa da equipe vai ler sua mensagem. Não dou dados de ninguém.", "Pour la presse, une personne de l'équipe lira votre message. Je ne donne aucune donnée sur les gens."),
    "not me": (r"tremor|clima|chuva|estrada|escola|energia|seisme|meteo|pluie|route|ecole|courant", "Não tenho notícias. Para isso, siga as autoridades da sua região.", "Je n'ai pas de nouvelles de la situation. Pour cela, suivez les autorités de votre région."),
}
SOURCE = {"es": "Fuente", "en": "Source", "pt": "Fonte", "fr": "Source"}


def safety_note(text: str, intent: str, lang: str) -> str | None:
    if intent not in ("help", "medical"):
        return None
    t = fold(text)
    for key, pattern, es, en, (name, url) in SAFETY:
        if re.search(pattern, t) or re.search(SAFETY_WORDS[key], t):
            text = {"es": es, "en": en, "pt": SAFETY_MORE[key][0], "fr": SAFETY_MORE[key][1]}[lang]
            return f"{text}\n({SOURCE[lang]}: {name}, {url})"
    return None


# Danger right now that is not a health case. It only changes the order of the desk and who gets warned, so a false alarm costs a minute.
PERIL = [
    ("trapped", r"(?:under|beneath|below|in|inside|beneth) (?:\w+ ){0,3}?(?:rub+[a-z]*les?|rubbles?|debris|wreckage|concrete|collapsed \w+|crumbled \w+)|alive (?:\w+ ){0,2}?(?:under|beneath|inside)|(?:people|someone|somebody|child\w*|men|women) (?:\w+ ){0,3}?(?:still )?under (?:the |a |their )?(?:\w+ )?(?:house|houses|building|school|church|wall|walls)\b|"
                r"(?:house|wall|roof|building|blocks?|truck) (?:\w+ ){0,2}?(?:fell|collapsed|crumbled|came down) (?:on|over|with)|need (?:a )?(?:rescue|search)|viv[oa]s? (?:bajo|debajo|embaixo|debaixo)|vivante?s? sous|atrapad|encerrad|(?:bajo|debajo de|entre) (?:los |el )?(?:escombros?|derrumbe)|sepultad|\btrapped|(?:under|beneath) (?:the |all the )?(?:rubble|debris)|buried|\bpres[oa]s? (?:no|na|em|debaixo|dentro)|(?:sob|debaixo d)\w* (?:os )?escombros|soterrad|coince|bloque(?:e|s|es)? (?:au|dans|sous)|sous les decombres|enseveli|"
                r"(?:nao (?:conseguimos|consigo|podemos|posso|da para)) (?:sair|descer)|(?:ne (?:peut|peux|pouvons) pas) (?:sortir|descendre)|"
                r"(?:no podemos|no puedo|no puede|no pueden) (?:salir|bajar)|(?:can'?t|cannot|can not|unable to) (?:get out|get down|escape)"),
    ("gas", r"(?:olor|huele|smell\w*)[^.]{0,25}\bgas\b|\bgas (?:leak|smell)|fuga de gas|vazamento de gas|cheiro de gas|sent le gaz|odeur de gaz|fuite de gaz"),
    ("fire", r"\bhay (?:fuego|un incendio)|se (?:esta )?(?:quemando|incendi)|\bon fire\b|\bfire (?:is|below|next|in)\b|\bha (?:fogo|um incendio)|pegando fogo|il y a le feu|en feu\b|au feu\b"),
    ("rising water", r"agua[^.]{0,20}(?:subiendo|sube\b|entrando|metiendo|alcanz)|metiendo el agua|(?:water|river|tide)[^.]{0,15}(?:rising|coming in|getting in|up fast)|agua[^.]{0,20}(?:subindo|entrando)|l'eau (?:monte|entre|rentre)"),
]
_PAST = re.compile(r"(?:ya no|no estoy|no estamos|not|never|no longer|estuve|estuvimos|was|were|no hay|there is no|ja nao (?:estou|estamos)|nao ha|nao estamos|ne sommes (?:plus|pas)|ne suis (?:plus|pas)|n'y a pas)\W+(?:\w+\W+){0,2}$")


_WHAT_IF = re.compile(  # a question about tomorrow is not a person in danger today
    r"(?:\b(?:what|how|who|que|quien|como|a quien|o que|quoi|comment|qui)\b[^.!]{0,45}\b(?:if|when|si|cuando|se|quando)\b[^.!?]*\?)|\b(?:if|si|se) (?:the |el |la |a |o |l')?(?:water|river|gas|fire|agua|rio|fuego|eau)\b[^.!?,]*")
_OVER = re.compile(r"\b(?:out (?:now|safe)|got (?:us|me|him|her|them)? ?out|get out safe|rescued|freed|put out|nobody (?:is )?(?:stuck|trapped)|no one (?:is )?(?:stuck|trapped)|ya (?:sali\w*|estamos fuera|estoy fuera|apagaron|paso)|(?:me|nos) (?:sacaron|rescataron)|rescatad\w+|apagaron|nadie (?:esta |quedo )?atrapad\w*|ja saimos|sorti\w* d'affaire)\b|en (?:la )?otra (?:calle|casa|ciudad)|towns? away|not (?:here|us)\b|barbecue|asado|soup|sopa")
_STUCK = re.compile(r"\b(?:stuck|locked|trapped|blocked|bloque\w+|coince\w*|encerrad\w+|atrapad\w+|atorad\w+|pres[oa]s?) (?:\w+ ){0,3}?(?:roof|attic|basement|elevator|lift|car|room|house|store|techo|azotea|elevador|ascensor|sotano|carro|cuarto|casa|telhado|porao|elevador|toit|cave|ascenseur)\b|"
                    r"\b(?:smells?|huele|olor|cheir\w+|sent) (?:\w+ ){0,3}?(?:gas|gaz|rotten eggs)\b|monoxid|\b(?:water|agua|eau) (?:\w+ ){0,5}?(?:chest|neck|waist|pecho|cuello|cintura|peito|poitrine|second floor|segundo piso|windows?|ventanas?)\b|"
                    r"\b(?:door|puerta|porta|porte)\b (?:\w+ ){0,2}?(?:is |esta |est )?(?:blocked|jammed|stuck|atorada|bloquead\w+|trabada|emperrada)|"
                    r"\b(?:knock\w*|tapping|banging|golpes|gritos?|grit\w+|calling out|voices?|voces|quejidos?|taper|cri\w+)\b (?:\w+ ){0,5}?(?:under|below|beneath|inside|desde abajo|abajo|debajo|bajo|dentro|adentro|sous)\b")


def hidden_peril(text: str) -> bool:
    """Danger inside a message that sounds calm: "we're fine! just stuck on the roof". FARO is not sure, so it asks and a person looks early."""
    t = _WHAT_IF.sub(" ", fold(text).replace("’", "'"))
    return bool(_STUCK.search(t) or any(re.search(p, t) for _, p in PERIL)) and not _OVER.search(t)


_OTHERS_ALIVE = re.compile(r"\balive\b|\bstill hear|\bviv[oa]s?\b (?:bajo|debajo|entre|sous|debaixo|embaixo)|oimos|on entend")  # the writer is fine, someone under the rubble is not
_BODIES = re.compile(r"\b(?:dead|bod(?:y|ies)|cadavers?|corpses?|deads|muertos|cuerpos|cadaveres|corps|mortos|corpos)\b")


def peril(text: str, intent: str) -> str | None:
    """What threatens this person now, or None. People who are safe or offering help are never in it."""
    t = _WHAT_IF.sub(" ", fold(text).replace("’", "'"))
    if intent not in ("help", "medical", "search") and not (intent in ("other", "safe") and _OTHERS_ALIVE.search(t)):
        return None
    for name, pattern in PERIL:
        for m in re.finditer(pattern, t):
            if name == "trapped" and _BODIES.search(t[max(0, m.start() - 45):m.end() + 10]) and "alive" not in t:
                continue  # the dead under a house are for a person, not for the rescue list
            if not _PAST.search(t[max(0, m.start() - 30):m.start()]) and not (m.group().startswith("hay") and t[:m.start()].endswith("no ")):
                return name
    return None


def about(text: str, lang: str) -> str | None:
    t = fold(text)
    for key, pattern, es, en in ABOUT:
        more, pt, fr = ABOUT_MORE[key]
        if re.search(more if lang in ("pt", "fr") else pattern, t):
            return {"es": es, "en": en, "pt": pt, "fr": fr}[lang]
    return None
