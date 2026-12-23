"""Every word FARO sends. Templates, never generated text: nobody should get an improvised sentence here."""
from __future__ import annotations

EMERGENCY = {
    "es": "Si hay peligro inmediato, llama a emergencias. FARO conecta personas; no envía rescate.",
    "en": "If anyone is in immediate danger, call emergency services. FARO connects people; it does not send rescue.",
}
FOOTER = {
    "es": "¿Entendí algo mal? Responde a este correo con la corrección. Para borrar tus datos, responde BORRAR.",
    "en": "Did I get something wrong? Reply with the correction. To erase your data, reply DELETE.",
}
_INTENT = {
    "es": {"safe": "está a salvo", "help": "necesita ayuda", "medical": "urgencia médica", "search": "buscas a alguien",
           "offer": "ofreces ayuda", "other": ""},
    "en": {"safe": "safe", "help": "needs help", "medical": "medical emergency", "search": "you are looking for someone",
           "offer": "you are offering help", "other": ""},
}


def _wrap(lang: str, *parts: str) -> str:
    return "\n\n".join([p for p in parts if p] + [EMERGENCY[lang], FOOTER[lang]])


def person(p: dict, lang: str) -> str:
    name = p.get("name") or ("nombre sin indicar" if lang == "es" else "no name given")
    if p.get("age") is None:
        return name
    return f"{name}, {p['age']} " + ("años" if lang == "es" else "years old")


def receipt(u: dict, missing: list[str], note: str | None = None, answer: str | None = None) -> str:
    lang, es = u["language"], u["language"] == "es"
    if u["intent"] == "other":
        if answer:
            return _wrap(lang, answer)
        return _wrap(lang, (
            "Recibí tu mensaje, pero no entendí qué necesitas. Escríbeme con tus palabras, por ejemplo:\n"
            "«Estoy bien, soy Ana López, estoy en el refugio de la escuela»\n«Busco a mi hermano Luis López, 30 años»"
            if es else
            "I got your message but could not tell what you need. Write in your own words, for example:\n"
            "\"I'm safe, this is Ana Lopez, I'm at the school shelter\"\n\"Looking for my brother Luis Lopez, 30\""))
    lines = [("Esto entendí:" if es else "Here is what I understood:"), "- " + _INTENT[lang][u["intent"]]]
    if u["source"].startswith("list"):
        n = len(u["people"])
        lines[1] = f"- Lista con {n} personas, por ejemplo {u['people'][0]['name']}" if es else f"- A list of {n} people, for example {u['people'][0]['name']}"
        missing = []
    elif u["people"]:
        lines.append(("- Persona: " if es else "- Person: ") + "; ".join(person(p, lang) for p in u["people"]))
    if u.get("location"):
        lines.append(("- Lugar: " if es else "- Place: ") + u["location"])
    if u.get("contact"):
        lines.append(("- Contacto: " if es else "- Contact: ") + u["contact"])
    if u.get("medical") and u["intent"] != "medical":
        lines.append("- Hay un riesgo de salud" if es else "- Someone's health is at risk")
    then = {
        "search": ("Sigo buscando. Te escribo en cuanto la persona confirme que quiere que te avise. "
                   "Si no te escribo, solo significa que aún no tengo datos: mucha gente está sin señal.",
                   "I keep looking. I will write as soon as the person confirms they want you to know. "
                   "If I don't write, it only means I have no data yet: many people have no signal."),
        "safe": ("Si alguien te busca, te preguntaré antes de decirle nada.",
                 "If someone is looking for you, I will ask you before telling them anything."),
        "help": ("Tu caso ya está en la lista del equipo de coordinación.", "Your case is now on the coordination team's list."),
        "medical": ("Tu caso está marcado como urgente, al principio de la lista de coordinación.",
                    "Your case is marked urgent, at the top of the coordination list."),
        "offer": ("Gracias. El equipo de coordinación ya puede ver tu ofrecimiento.",
                  "Thank you. The coordination team can now see your offer."),
    }["medical" if u.get("peril") and u["intent"] == "help" else u["intent"]][0 if es else 1]
    if u["source"].startswith("list") and u["intent"] == "safe":
        then = ("Si alguien busca a una de estas personas, el equipo de coordinación te escribirá para que le preguntes a ella primero."
                if es else "If someone is looking for one of these people, the coordination team will write so you can ask that person first.")
    ask = ""
    if missing:
        words = {"surname": ("apellido", "last name"), "age": ("edad", "age"), "name": ("nombre completo", "full name"),
                 "reporter": ("tu nombre", "your own name")}
        items = [words[m][0 if es else 1] for m in missing]
        joined = (" y " if es else " and ").join(items) if len(items) < 3 else ", ".join(items)
        ask = (f"Para no confundir personas me falta: {joined}. Si puedes, respóndeme con eso." if es
               else f"To avoid mixing people up I still need: {joined}. Reply with that if you can.")
    return _wrap(lang, note or "", "\n".join(lines), then, ask)


def narrow(lang: str, sought: dict) -> str:
    who = person(sought, lang)
    if lang == "es":
        return _wrap(lang, f"{who} es un nombre común y no quiero confundir personas.",
                     "Respóndeme con lo que sepas: sus nombres, los dos apellidos, la edad y dónde estaba. Con eso sigo buscando.")
    return _wrap(lang, f"{who} is a common name and I don't want to mix people up.",
                 "Reply with what you know: all their names and surnames, their age and where they were. I will keep looking with that.")


def question(lang: str, seeker: str | None, sought: dict, shares: list[str]) -> str:
    who = person(sought, lang)
    give = ", ".join(shares)
    if lang == "es":
        return _wrap(lang, f"{seeker or 'Una persona que no dio su nombre'} busca a {who}.",
                     "¿Eres tú (o está contigo) y quieres que le avise? Responde SÍ o NO.",
                     f"Con SÍ le diré: {give}.\nCon NO no le diré nada, ni siquiera que escribiste.")
    return _wrap(lang, f"{seeker or 'Someone who gave no name'} is looking for {who}.",
                 "Is that you (or someone with you), and do you want me to tell them? Reply YES or NO.",
                 f"If YES, I will tell them: {give}.\nIf NO, I will tell them nothing, not even that you wrote.")


def ask_reporter(lang: str, code: int, seeker: str | None, sought: dict, shares: list[str]) -> str:
    who, give = person(sought, lang), ", ".join(shares)
    if lang == "es":
        return _wrap(lang, f"{seeker or 'Una persona que no dio su nombre'} busca a {who}, que aparece en tu mensaje.",
                     f"Por favor, pregúntale en persona si quiere que le avise. Responde SÍ {code} o NO {code}.", f"Con SÍ le diré: {give}.\nCon NO no le diré nada.")
    return _wrap(lang, f"{seeker or 'Someone who gave no name'} is looking for {who}, who is in your message.",
                 f"Please ask them in person if they want me to tell. Reply YES {code} or NO {code}.", f"If YES, I will tell them: {give}.\nIf NO, I will tell them nothing.")


def held(lang: str) -> str:
    """For messages that mention a death. No name, no fact, no condolence: a person takes it from here."""
    return _wrap(lang, "Recibí tu mensaje. Lo leerá una persona del equipo de coordinación. Yo no le diré nada a nadie sobre esto." if lang == "es"
                 else "I got your message. Someone on the coordination team will read it. I will not tell anyone about this.")


def reunited(lang: str, who: str, intent: str, when: str, location: str | None, contact: str | None, confirmed: bool, reported: bool = False) -> str:
    es = lang == "es"
    if reported and intent == "safe":
        status = (f"Otra persona reportó que {who} está a salvo ({when})." if es else f"Someone else reported that {who} is safe ({when}).")
    elif reported:
        status = (f"Otra persona reportó a {who} y pidió ayuda ({when}). El equipo de coordinación tiene su caso." if es
                  else f"Someone else reported {who} and asked for help ({when}). The coordination team has the case.")
    elif intent == "safe":
        status = (f"{who} escribió que está a salvo ({when})." if es else f"{who} wrote that they are safe ({when}).")
    else:
        status = (f"{who} escribió pidiendo ayuda ({when}). El equipo de coordinación tiene su caso." if es
                  else f"{who} wrote asking for help ({when}). The coordination team has the case.")
    src = ("Confirmó que quiere que te avisemos." if es else "They confirmed they want you to know.") if confirmed else (
        "El equipo de coordinación revisó este aviso. Aún no tenemos su confirmación directa." if es
        else "The coordination team reviewed this notice. We do not have their direct confirmation yet.")
    more = [((("Lugar que escribió: " if es else "Place they wrote: ") + location) if location else ""),
            ((("Contacto: " if es else "Contact: ") + contact) if contact else "")]
    undo = ("Puede haber otra persona con el mismo nombre. Si no es quien buscas, responde NO ES y sigo buscando." if es
            else "Someone else may have the same name. If this is not who you are looking for, reply NOT THEM and I will keep looking.")
    return _wrap(lang, status, src, "\n".join(m for m in more if m), undo)


def note(lang: str, key: str, **kw) -> str:
    texts = {
        "told": ("Listo. Ya le avisé a {who}.", "Done. I told {who}."),
        "review": ("Gracias. Una persona del equipo de coordinación lo revisa antes de avisar.",
                   "Thank you. Someone on the coordination team will check before anyone is told."),
        "declined": ("Entendido. No le diré nada.", "Understood. I will not tell them anything."),
        "reopened": ("Gracias por decirlo, y lo siento. Reabrí tu búsqueda y sigo buscando.", "Thank you for telling me, and I'm sorry. I reopened your search and I keep looking."),
        "closed": ("Me alegra. Cerré tu búsqueda y no te escribiré más sobre ella.", "I'm glad. I closed your search and will not write about it again."),
        "erased": ("Tus datos fueron borrados.", "Your data has been erased."),
    }
    text = texts[key][0 if lang == "es" else 1].format(**kw)
    return text if key == "erased" else _wrap(lang, text)


def alarm(ids: list[int], minutes: int, panel: str) -> tuple[str, str]:
    """To coordinators only. Case numbers and nothing about people: mailboxes are not the place for that."""
    n, cases = len(ids), ", ".join(map(str, ids[:20])) + (" ..." if len(ids) > 20 else "")
    subject = f"FARO: {n} emergenc{'y' if n == 1 else 'ies'} with nobody on {'it' if n == 1 else 'them'} / {n} urgencia{'' if n == 1 else 's'} sin atender"
    return subject, (f"The oldest has waited {minutes} minutes. Open the panel and press \"I have it\". Cases: {cases}\n\n"
                     f"La más antigua lleva {minutes} minutos. Abre el panel y presiona «Yo lo atiendo». Casos: {cases}\n\n{panel}").strip()
