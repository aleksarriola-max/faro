"""Every word FARO sends. Templates, never generated text: nobody should get an improvised sentence here."""
from __future__ import annotations

EMERGENCY = {
    "es": "Si hay peligro inmediato, llama a emergencias. FARO une familias. No manda ayuda.",
    "en": "If you are in danger now, call emergency services. FARO connects families. It does not send help.",
}
FOOTER = {
    "es": "¿Entendí algo mal? Responde y dime cómo es. Para borrar tus datos, responde BORRAR.",
    "en": "Did I get something wrong? Reply and tell me. To erase your data, reply DELETE.",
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
            "Me llegó tu mensaje, pero no lo entendí. Escribe como hablas. Por ejemplo:\n"
            "«Estoy bien, soy Ana López, estoy en el refugio de la escuela»\n«Busco a mi hermano Luis López, 30 años»"
            if es else
            "I got your message, but I did not understand it. Write the way you talk. For example:\n"
            "\"I'm safe, this is Ana Lopez, I'm at the school shelter\"\n\"Looking for my brother Luis Lopez, 30\""))
    lines = [("Esto entendí:" if es else "This is what I understood:"), "- " + _INTENT[lang][u["intent"]]]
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
        lines.append("- Alguien está mal de salud" if es else "- Someone is hurt or sick")
    then = {
        "search": ("Sigo buscando. Te escribo cuando la persona diga que sí quiere que sepas. "
                   "Si no te escribo, es que aún no sé nada. Mucha gente está sin señal.",
                   "I keep looking. I will write to you when the person says yes. "
                   "If I don't write, I just don't know yet. Many people have no signal."),
        "safe": ("Si alguien te busca, primero te pregunto a ti.",
                 "If someone looks for you, I will ask you first."),
        "help": ("El equipo ya tiene tu mensaje.", "The team has your message now."),
        "medical": ("Tu mensaje es urgente. Está al principio de la lista del equipo.",
                    "Your message is urgent. It is at the top of the team's list."),
        "offer": ("Gracias. El equipo ya sabe que quieres ayudar.",
                  "Thank you. The team knows you want to help."),
    }["medical" if u.get("peril") and u["intent"] == "help" else u["intent"]][0 if es else 1]
    if u["source"].startswith("list") and u["intent"] == "safe":
        then = ("Si alguien busca a una de estas personas, te escribimos. Tú le preguntas primero a ella."
                if es else "If someone looks for one of these people, we will write to you. Then you ask that person first.")
    ask = ""
    if missing:
        words = {"surname": ("apellido", "last name"), "age": ("edad", "age"), "name": ("nombre completo", "full name"),
                 "reporter": ("tu nombre", "your own name")}
        items = [words[m][0 if es else 1] for m in missing]
        joined = (" y " if es else " and ").join(items) if len(items) < 3 else ", ".join(items)
        ask = (f"Para no confundir personas, me falta: {joined}. Si puedes, dímelo." if es
               else f"So I don't mix people up, I still need: {joined}. Tell me if you can.")
    return _wrap(lang, note or "", "\n".join(lines), then, ask)


def narrow(lang: str, sought: dict) -> str:
    who = person(sought, lang)
    if lang == "es":
        return _wrap(lang, f"{who} es un nombre de mucha gente. No quiero confundir personas.",
                     "Dime lo que sepas: sus nombres, sus apellidos, su edad y dónde estaba. Con eso sigo buscando.")
    return _wrap(lang, f"{who} is a name many people have. I don't want to mix people up.",
                 "Tell me what you know: all their names, their age and where they were. Then I keep looking.")


def question(lang: str, seeker: str | None, sought: dict, shares: list[str]) -> str:
    who = person(sought, lang)
    give = ", ".join(shares)
    if lang == "es":
        return _wrap(lang, f"{seeker or 'Una persona que no dio su nombre'} busca a {who}.",
                     "¿Eres tú, o está contigo? ¿Quieres que le avise? Responde SÍ o NO.",
                     f"Con SÍ, le digo: {give}.\nCon NO, no le digo nada. Ni que escribiste.")
    return _wrap(lang, f"{seeker or 'Someone who gave no name'} is looking for {who}.",
                 "Is that you, or someone with you? Do you want me to tell them? Reply YES or NO.",
                 f"If YES, I tell them: {give}.\nIf NO, I tell them nothing. Not even that you wrote.")


def ask_reporter(lang: str, code: int, seeker: str | None, sought: dict, shares: list[str]) -> str:
    who, give = person(sought, lang), ", ".join(shares)
    if lang == "es":
        return _wrap(lang, f"{seeker or 'Una persona que no dio su nombre'} busca a {who}. Esa persona está en tu mensaje.",
                     f"Por favor, pregúntale cara a cara si quiere que le avise. Responde SÍ {code} o NO {code}.", f"Con SÍ, le digo: {give}.\nCon NO, no le digo nada.")
    return _wrap(lang, f"{seeker or 'Someone who gave no name'} is looking for {who}. That person is in your message.",
                 f"Please ask them face to face if they want me to tell. Reply YES {code} or NO {code}.", f"If YES, I tell them: {give}.\nIf NO, I tell them nothing.")


def held(lang: str) -> str:
    """For messages that mention a death. No name, no fact, no condolence: a person takes it from here."""
    return _wrap(lang, "Me llegó tu mensaje. Lo va a leer una persona del equipo. Yo no le digo nada a nadie sobre esto." if lang == "es"
                 else "I got your message. A person on the team will read it. I will not tell anyone about this.")


def reunited(lang: str, who: str, intent: str, when: str, location: str | None, contact: str | None, confirmed: bool, reported: bool = False) -> str:
    es = lang == "es"
    if reported and intent == "safe":
        status = (f"Otra persona escribió que {who} está a salvo ({when})." if es else f"Someone else wrote that {who} is safe ({when}).")
    elif reported:
        status = (f"Otra persona pidió ayuda para {who} ({when}). El equipo ya lo sabe." if es
                  else f"Someone else asked for help for {who} ({when}). The team knows.")
    elif intent == "safe":
        status = (f"{who} escribió que está a salvo ({when})." if es else f"{who} wrote that they are safe ({when}).")
    else:
        status = (f"{who} escribió y pidió ayuda ({when}). El equipo ya lo sabe." if es
                  else f"{who} wrote and asked for help ({when}). The team knows.")
    src = ("Dijo que sí quiere que sepas." if es else "They said yes, they want you to know.") if confirmed else (
        "Una persona del equipo revisó este aviso. Aún no nos ha dicho que sí." if es
        else "A person on the team checked this. They have not said yes to us yet.")
    more = [((("Dónde está: " if es else "Where they are: ") + location) if location else ""),
            ((("Contacto: " if es else "Contact: ") + contact) if contact else "")]
    undo = ("Otra persona puede llamarse igual. Si no es quien buscas, responde NO ES. Yo sigo buscando." if es
            else "Someone else may have the same name. If it is not them, reply NOT THEM. I will keep looking.")
    return _wrap(lang, status, src, "\n".join(m for m in more if m), undo)


def note(lang: str, key: str, **kw) -> str:
    texts = {
        "told": ("Listo. Ya le avisé a {who}.", "Done. I told {who}."),
        "review": ("Gracias. Una persona del equipo lo revisa antes de avisar.",
                   "Thank you. A person on the team will check first. Then we tell them."),
        "declined": ("Está bien. No le digo nada.", "OK. I will not tell them anything."),
        "reopened": ("Gracias por decirme. Lo siento. Sigo buscando.", "Thank you for telling me. I'm sorry. I keep looking."),
        "closed": ("Qué bueno. Ya no busco más. No te escribo más sobre esto.", "I'm glad. I will stop looking now. I will not write about this again."),
        "erased": ("Ya borré tus datos.", "I erased your data."),
    }
    text = texts[key][0 if lang == "es" else 1].format(**kw)
    return text if key == "erased" else _wrap(lang, text)


def alarm(ids: list[int], minutes: int, panel: str) -> tuple[str, str]:
    """To coordinators only. Case numbers and nothing about people: mailboxes are not the place for that."""
    n, cases = len(ids), ", ".join(map(str, ids[:20])) + (" ..." if len(ids) > 20 else "")
    subject = f"FARO: {n} emergenc{'y' if n == 1 else 'ies'} with nobody on {'it' if n == 1 else 'them'} / {n} urgencia{'' if n == 1 else 's'} sin atender"
    return subject, (f"The oldest has waited {minutes} minutes. Open the panel and press \"I have it\". Cases: {cases}\n\n"
                     f"La más antigua lleva {minutes} minutos. Abre el panel y presiona «Yo lo atiendo». Casos: {cases}\n\n{panel}").strip()
