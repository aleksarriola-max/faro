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


def receipt(u: dict, missing: list[str]) -> str:
    lang, es = u["language"], u["language"] == "es"
    if u["intent"] == "other":
        return _wrap(lang, (
            "Recibí tu mensaje, pero no entendí qué necesitas. Escríbeme con tus palabras, por ejemplo:\n"
            "«Estoy bien, soy Ana López, estoy en el refugio de la escuela»\n«Busco a mi hermano Luis López, 30 años»"
            if es else
            "I got your message but could not tell what you need. Write in your own words, for example:\n"
            "\"I'm safe, this is Ana Lopez, I'm at the school shelter\"\n\"Looking for my brother Luis Lopez, 30\""))
    lines = [("Esto entendí:" if es else "Here is what I understood:"), "- " + _INTENT[lang][u["intent"]]]
    if u["people"]:
        lines.append(("- Persona: " if es else "- Person: ") + "; ".join(person(p, lang) for p in u["people"]))
    if u.get("location"):
        lines.append(("- Lugar: " if es else "- Place: ") + u["location"])
    if u.get("contact"):
        lines.append(("- Contacto: " if es else "- Contact: ") + u["contact"])
    if u.get("medical") and u["intent"] != "medical":
        lines.append("- Hay un riesgo de salud" if es else "- Someone's health is at risk")
    then = {
        "search": ("Sigo buscando. Te escribo en cuanto la persona confirme que quiere que te avise.",
                   "I keep looking. I will write as soon as the person confirms they want you to know."),
        "safe": ("Si alguien te busca, te preguntaré antes de decirle nada.",
                 "If someone is looking for you, I will ask you before telling them anything."),
        "help": ("Tu caso ya está en la lista del equipo de coordinación.", "Your case is now on the coordination team's list."),
        "medical": ("Tu caso está marcado como urgente, al principio de la lista de coordinación.",
                    "Your case is marked urgent, at the top of the coordination list."),
        "offer": ("Gracias. El equipo de coordinación ya puede ver tu ofrecimiento.",
                  "Thank you. The coordination team can now see your offer."),
    }[u["intent"]][0 if es else 1]
    ask = ""
    if missing:
        words = {"surname": ("apellido", "last name"), "age": ("edad", "age"), "name": ("nombre completo", "full name"),
                 "reporter": ("tu nombre", "your own name")}
        items = [words[m][0 if es else 1] for m in missing]
        joined = (" y " if es else " and ").join(items) if len(items) < 3 else ", ".join(items)
        ask = (f"Para no confundir personas me falta: {joined}. Si puedes, respóndeme con eso." if es
               else f"To avoid mixing people up I still need: {joined}. Reply with that if you can.")
    return _wrap(lang, "\n".join(lines), then, ask)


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


def reunited(lang: str, who: str, intent: str, when: str, location: str | None, contact: str | None, confirmed: bool) -> str:
    es = lang == "es"
    if intent == "safe":
        status = (f"{who} escribió que está a salvo ({when})." if es else f"{who} wrote that they are safe ({when}).")
    else:
        status = (f"{who} escribió pidiendo ayuda ({when}). El equipo de coordinación tiene su caso." if es
                  else f"{who} wrote asking for help ({when}). The coordination team has the case.")
    src = ("Confirmó que quiere que te avisemos." if es else "They confirmed they want you to know.") if confirmed else (
        "El equipo de coordinación revisó este aviso. Aún no tenemos su confirmación directa." if es
        else "The coordination team reviewed this notice. We do not have their direct confirmation yet.")
    more = [((("Lugar que escribió: " if es else "Place they wrote: ") + location) if location else ""),
            ((("Contacto: " if es else "Contact: ") + contact) if contact else "")]
    return _wrap(lang, status, src, "\n".join(m for m in more if m))


def note(lang: str, key: str, **kw) -> str:
    texts = {
        "told": ("Listo. Ya le avisé a {who}.", "Done. I told {who}."),
        "review": ("Gracias. Una persona del equipo de coordinación lo revisa antes de avisar.",
                   "Thank you. Someone on the coordination team will check before anyone is told."),
        "declined": ("Entendido. No le diré nada.", "Understood. I will not tell them anything."),
        "erased": ("Tus datos fueron borrados.", "Your data has been erased."),
    }
    text = texts[key][0 if lang == "es" else 1].format(**kw)
    return text if key == "erased" else _wrap(lang, text)
