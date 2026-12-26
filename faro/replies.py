"""Every word FARO sends. Templates, never generated text: nobody should get an improvised sentence here.

Each line exists in Spanish, English, Portuguese and French, in that order. Short sentences and common words: tests/test_plain.py checks.
"""
from __future__ import annotations

LANGS = ("es", "en", "pt", "fr")

T: dict[str, tuple[str, str, str, str]] = {
    "case_no": ("Tu número de caso es {id}. Si vas con una persona de ayuda, enséñaselo.", "Your case number is {id}. If you go to a helper, show it.",
                "O número do seu caso é {id}. Se for até uma pessoa de ajuda, mostre-o.", "Votre numéro de dossier est {id}. Si vous allez voir une personne qui aide, montrez-le."),
    "emergency": ("Si hay peligro inmediato, llama a emergencias. FARO une familias. No manda ayuda.",
                  "If you are in danger now, call emergency services. FARO connects families. It does not send help.",
                  "Se há perigo agora, ligue para a emergência. O FARO une famílias. Ele não manda ajuda.",
                  "En cas de danger, appelez les secours. FARO réunit des familles. Il n'envoie pas d'aide."),
    "footer": ("¿Entendí algo mal? Responde y dime cómo es. MIS DATOS: te digo qué guardo. BORRAR: lo borro. Si no escribes en {days} días, borro todo.",
               "Did I get something wrong? Reply and tell me. MY DATA: I show you what I keep. DELETE: I erase it. If you don't write for {days} days, I erase it all.",
               "Entendi algo errado? Responda e me diga. MEUS DADOS: digo o que guardo. APAGAR: eu apago. Se você não escrever em {days} dias, apago tudo.",
               "J'ai mal compris ? Répondez et dites-le-moi. MES DONNÉES : je dis ce que je garde. EFFACER : j'efface. Sans email pendant {days} jours, j'efface tout."),
    "ask_hurt": ("¿Hay alguien herido, enfermo o atrapado? Responde URGENTE.", "Is someone hurt, sick or trapped? Reply URGENT.", "Há alguém ferido, doente ou preso? Responda URGENTE.", "Quelqu'un est blessé, malade ou coincé ? Répondez URGENT."),
    "data": ("Esto es todo lo que guardo de ti:", "This is all I keep about you:", "Isto é tudo o que guardo sobre você:", "Voici tout ce que je garde sur vous :"),
    "data_word": ("- Una palabra de familia. No la puedo leer.", "- A family word. I can't read it.", "- Uma palavra da família. Não consigo ler.", "- Un mot de famille. Je ne peux pas le lire."),
    "data_mail": ("- El texto de tus correos y tu dirección", "- The text of your emails and your address", "- O texto dos seus e-mails e seu endereço", "- Le texte de vos emails et votre adresse"),
    "data_told": ("Le conté de ti a: {who}.", "I told these people about you: {who}.", "Contei sobre você a: {who}.", "J'ai parlé de vous à : {who}."),
    "data_nobody": ("No le he contado de ti a nadie.", "I have told nobody about you.", "Não contei sobre você a ninguém.", "Je n'ai parlé de vous à personne."),
    "data_team": ("Lo uso solo para unir familias. El equipo también lo puede ver.", "I use it only to connect families. The team can see it too.", "Uso isso só para unir famílias. A equipe também pode ver.", "Je m'en sers seulement pour réunir des familles. L'équipe peut le voir aussi."),
    "is_safe": ("está a salvo", "safe", "está a salvo", "à l'abri"),
    "is_help": ("necesita ayuda", "needs help", "precisa de ajuda", "a besoin d'aide"),
    "is_medical": ("urgencia médica", "medical emergency", "emergência médica", "urgence médicale"),
    "is_search": ("buscas a alguien", "you are looking for someone", "você procura alguém", "vous cherchez quelqu'un"),
    "is_offer": ("ofreces ayuda", "you are offering help", "você oferece ajuda", "vous offrez de l'aide"),
    "no_name": ("nombre sin indicar", "no name given", "sem nome", "sans nom"),
    "aged": ("{name}, {age} años", "{name}, {age} years old", "{name}, {age} anos", "{name}, {age} ans"),
    "unclear": ("Me llegó tu mensaje, pero no lo entendí. Escribe como hablas. Por ejemplo:\n«Estoy bien, soy Ana López, estoy en el refugio de la escuela»\n«Necesitamos agua en la iglesia, somos 20»\n«Busco a mi hermano Luis López, 30 años»",
                "I got your message, but I did not understand it. Write the way you talk. For example:\n\"I'm safe, this is Ana Lopez, I'm at the school shelter\"\n\"We need water at the church, there are 20 of us\"\n\"Looking for my brother Luis Lopez, 30\"",
                "Recebi sua mensagem, mas não entendi. Escreva como você fala. Por exemplo:\n«Estou bem, sou Ana Lopes, estou no abrigo da escola»\n«Precisamos de água na igreja, somos 20»\n«Procuro meu irmão Luís Lopes, 30 anos»",
                "J'ai reçu votre message, mais je n'ai pas compris. Écrivez comme vous parlez. Par exemple :\n« Je vais bien, je suis Anne Petit, je suis au refuge de l'école »\n« Il nous faut de l'eau à l'église, nous sommes 20 »\n« Je cherche mon frère Luc Petit, 30 ans »"),
    "understood": ("Esto entendí:", "This is what I understood:", "Eu entendi isto:", "Voici ce que j'ai compris :"),
    "list": ("- Lista con {n} personas, por ejemplo {name}", "- A list of {n} people, for example {name}", "- Lista com {n} pessoas, por exemplo {name}", "- Une liste de {n} personnes, par exemple {name}"),
    "person": ("- Persona: ", "- Person: ", "- Pessoa: ", "- Personne : "),
    "place": ("- Lugar: ", "- Place: ", "- Lugar: ", "- Lieu : "),
    "contact": ("- Contacto: ", "- Contact: ", "- Contato: ", "- Contact : "),
    "sick": ("- Alguien está mal de salud", "- Someone is hurt or sick", "- Alguém está ferido ou doente", "- Quelqu'un est blessé ou malade"),
    "then_search": ("Sigo buscando. Te escribo cuando la persona diga que sí quiere que sepas. Si no te escribo, es que aún no sé nada. Mucha gente está sin señal.",
                    "I keep looking. I will write to you when the person says yes. If I don't write, I just don't know yet. Many people have no signal.",
                    "Eu continuo procurando. Escrevo quando a pessoa disser que sim. Se eu não escrever, é porque ainda não sei. Muita gente está sem sinal.",
                    "Je continue à chercher. Je vous écris quand la personne dit oui. Si je n'écris pas, c'est que je ne sais pas encore. Beaucoup de gens n'ont pas de réseau."),
    "then_safe": ("Si alguien te busca, primero te pregunto a ti.", "If someone looks for you, I will ask you first.", "Se alguém procurar você, eu pergunto a você primeiro.", "Si quelqu'un vous cherche, je vous demande d'abord."),
    "then_help": ("El equipo ya tiene tu mensaje.", "The team has your message now.", "A equipe já tem sua mensagem.", "L'équipe a votre message."),
    "then_medical": ("Tu mensaje es urgente. Está al principio de la lista del equipo.", "Your message is urgent. It is at the top of the team's list.",
                     "Sua mensagem é urgente. Ela está no topo da lista da equipe.", "Votre message est urgent. Il est en haut de la liste de l'équipe."),
    "then_offer": ("Gracias. El equipo ya sabe que quieres ayudar.", "Thank you. The team knows you want to help.", "Obrigado. A equipe já sabe que você quer ajudar.", "Merci. L'équipe sait que vous voulez aider."),
    "then_list": ("Si alguien busca a una de estas personas, te escribimos. Tú le preguntas primero a ella.", "If someone looks for one of these people, we will write to you. Then you ask that person first.",
                  "Se alguém procurar uma dessas pessoas, nós escrevemos. Você pergunta a ela primeiro.", "Si quelqu'un cherche une de ces personnes, nous vous écrivons. Vous lui demandez d'abord."),
    "surname": ("apellido", "last name", "sobrenome", "nom de famille"), "age": ("edad", "age", "idade", "âge"), "name": ("nombre completo", "full name", "nome completo", "nom complet"),
    "reporter": ("tu nombre", "your own name", "seu nome", "votre nom"), "and": (" y ", " and ", " e ", " et "),
    "missing": ("Para no confundir personas, me falta: {joined}. Si puedes, dímelo.", "So I don't mix people up, I still need: {joined}. Tell me if you can.",
                "Para não confundir pessoas, falta: {joined}. Se puder, me diga.", "Pour ne pas confondre des gens, il me manque : {joined}. Dites-le-moi si vous pouvez."),
    "common": ("{who} es un nombre de mucha gente. No quiero confundir personas.", "{who} is a name many people have. I don't want to mix people up.",
               "{who} é um nome de muita gente. Não quero confundir pessoas.", "{who} est un nom que beaucoup de gens portent. Je ne veux pas me tromper."),
    "tell_more": ("Dime lo que sepas: sus nombres, sus apellidos, su edad y dónde estaba. Con eso sigo buscando.", "Tell me what you know: all their names, their age and where they were. Then I keep looking.",
                  "Me diga o que sabe: os nomes, a idade e onde estava. Com isso eu continuo.", "Dites-moi ce que vous savez : tous ses noms, son âge et où elle était. Ensuite je continue."),
    "someone": ("Una persona que no dio su nombre", "Someone who gave no name", "Uma pessoa que não deu o nome", "Quelqu'un qui n'a pas donné son nom"),
    "seeks": ("{seeker} busca a {who}.", "{seeker} is looking for {who}.", "{seeker} procura {who}.", "{seeker} cherche {who}."),
    "is_it_you": ("¿Eres tú, o está contigo? ¿Quieres que le avise? Responde SÍ o NO.", "Is that you, or someone with you? Do you want me to tell them? Reply YES or NO.",
                  "É você, ou está com você? Quer que eu avise? Responda SIM ou NÃO.", "C'est vous, ou cette personne est avec vous ? Voulez-vous que je le dise ? Répondez OUI ou NON."),
    "if_yes": ("Con SÍ, le digo: {give}.", "If YES, I tell them: {give}.", "Com SIM, eu digo: {give}.", "Avec OUI, je dis : {give}."),
    "if_no": ("Con NO, no le digo nada. Ni que escribiste.", "If NO, I tell them nothing. Not even that you wrote.", "Com NÃO, eu não digo nada. Nem que você escreveu.", "Avec NON, je ne dis rien. Même pas que vous avez écrit."),
    "seeks_yours": ("{seeker} busca a {who}. Esa persona está en tu mensaje.", "{seeker} is looking for {who}. That person is in your message.",
                    "{seeker} procura {who}. Essa pessoa está na sua mensagem.", "{seeker} cherche {who}. Cette personne est dans votre message."),
    "ask_them": ("Por favor, pregúntale cara a cara si quiere que le avise. Responde SÍ {code} o NO {code}.", "Please ask them face to face if they want me to tell. Reply YES {code} or NO {code}.",
                 "Por favor, pergunte cara a cara se ela quer que eu avise. Responda SIM {code} ou NÃO {code}.", "Demandez-lui en face si elle veut que je le dise. Répondez OUI {code} ou NON {code}."),
    "if_no_short": ("Con NO, no le digo nada.", "If NO, I tell them nothing.", "Com NÃO, eu não digo nada.", "Avec NON, je ne dis rien."),
    "held": ("Me llegó tu mensaje. Lo va a leer una persona del equipo. Yo no le digo nada a nadie sobre esto.", "I got your message. A person on the team will read it. I will not tell anyone about this.",
             "Recebi sua mensagem. Uma pessoa da equipe vai ler. Eu não conto isso a ninguém.", "J'ai reçu votre message. Une personne de l'équipe va le lire. Je n'en parle à personne."),
    "other_safe": ("Otra persona escribió que {who} está a salvo ({when}).", "Someone else wrote that {who} is safe ({when}).", "Outra pessoa escreveu que {who} está a salvo ({when}).", "Quelqu'un d'autre a écrit que {who} va bien ({when})."),
    "other_help": ("Otra persona pidió ayuda para {who} ({when}). El equipo ya lo sabe.", "Someone else asked for help for {who} ({when}). The team knows.",
                   "Outra pessoa pediu ajuda para {who} ({when}). A equipe já sabe.", "Quelqu'un d'autre a demandé de l'aide pour {who} ({when}). L'équipe le sait."),
    "own_safe": ("{who} escribió que está a salvo ({when}).", "{who} wrote that they are safe ({when}).", "{who} escreveu que está a salvo ({when}).", "{who} a écrit : tout va bien ({when})."),
    "own_help": ("{who} escribió y pidió ayuda ({when}). El equipo ya lo sabe.", "{who} wrote and asked for help ({when}). The team knows.", "{who} escreveu e pediu ajuda ({when}). A equipe já sabe.", "{who} a écrit et demande de l'aide ({when}). L'équipe le sait."),
    "said_yes": ("Dijo que sí quiere que sepas.", "They said yes, they want you to know.", "A pessoa disse que sim, quer que você saiba.", "Cette personne a dit oui : elle veut que vous le sachiez."),
    "not_yet": ("Una persona del equipo revisó este aviso. Aún no nos ha dicho que sí.", "A person on the team checked this. They have not said yes to us yet.",
                "Uma pessoa da equipe revisou este aviso. Ela ainda não nos disse que sim.", "Une personne de l'équipe a relu ce message. Nous n'avons pas encore son oui."),
    "where": ("Dónde está: ", "Where they are: ", "Onde está: ", "Où : "), "phone": ("Contacto: ", "Contact: ", "Contato: ", "Contact : "),
    "not_them": ("Otra persona puede llamarse igual. Si no es quien buscas, responde NO ES. Yo sigo buscando.", "Someone else may have the same name. If it is not them, reply NOT THEM. I will keep looking.",
                 "Outra pessoa pode ter o mesmo nome. Se não for quem você procura, responda NÃO É. Eu continuo procurando.", "Une autre personne peut avoir le même nom. Si ce n'est pas elle, répondez CE N'EST PAS ELLE. Je continue."),
    "note_told": ("Listo. Ya le avisé a {who}.", "Done. I told {who}.", "Pronto. Já avisei {who}.", "C'est fait. Je l'ai dit à {who}."),
    "note_review": ("Gracias. Una persona del equipo lo revisa antes de avisar.", "Thank you. A person on the team will check first. Then we tell them.", "Obrigado. Uma pessoa da equipe revisa antes de avisar.", "Merci. Une personne de l'équipe relit d'abord."),
    "note_withdrawn": ("Gracias. Con los datos nuevos, esa pregunta ya no aplica. No compartí nada.", "Thank you. With the new details, that question no longer applies. I shared nothing.", "Obrigado. Com os dados novos, essa pergunta não vale mais. Não compartilhei nada.", "Merci. Avec les nouveaux détails, cette question ne s'applique plus. Je n'ai rien partagé."),
    "note_declined": ("Está bien. No le digo nada.", "OK. I will not tell them anything.", "Está bem. Eu não digo nada.", "D'accord. Je ne dis rien."),
    "note_reopened": ("Gracias por decirme. Lo siento. Sigo buscando.", "Thank you for telling me. I'm sorry. I keep looking.", "Obrigado por me dizer. Sinto muito. Eu continuo procurando.", "Merci de me le dire. Je suis désolé. Je continue à chercher."),
    "note_closed": ("Qué bueno. Ya no busco más. No te escribo más sobre esto.", "I'm glad. I will stop looking now. I will not write about this again.", "Que bom. Eu paro de procurar. Não escrevo mais sobre isso.", "Tant mieux. J'arrête de chercher. Je n'écris plus à ce sujet."),
    "note_erased": ("Ya borré tus datos.", "I erased your data.", "Já apaguei seus dados.", "J'ai effacé vos données."),
    "seeker_unknown": ("la persona que te busca", "the person looking for you", "a pessoa que procura você", "la personne qui vous cherche"),
    # the family word
    "word_saved": ("Guardé tu palabra. A quien la sepa, le digo enseguida: {give}. Para quitarla, responde SIN PALABRA.", "I saved your word. If someone knows it, I tell them at once: {give}. To take it back, reply NO WORD.",
                   "Guardei sua palavra. A quem souber, eu digo na hora: {give}. Para tirar, responda SEM PALAVRA.", "J'ai gardé votre mot. À qui le connaît, je dis tout de suite : {give}. Pour l'enlever, répondez SANS MOT."),
    "word_minor": ("Guardé tu palabra. Como es menor de edad, el equipo también debe decir que sí.", "I saved your word. This is a child, so the team must say yes too.",
                   "Guardei sua palavra. É uma criança, então a equipe também precisa dizer que sim.", "J'ai gardé votre mot. C'est un enfant : l'équipe doit aussi dire oui."),
    "word_search": ("Guardé tu palabra.", "I saved your word.", "Guardei sua palavra.", "J'ai gardé votre mot."),
    "word_gone": ("Quité tu palabra. Ahora siempre te pregunto primero.", "Your word is gone. Now I will always ask you first.", "Tirei sua palavra. Agora sempre pergunto a você primeiro.", "Votre mot est enlevé. Maintenant, je vous demande toujours d'abord."),
    "no_word": ("Esa persona no dijo tu palabra.", "They did not give your word.", "Essa pessoa não disse sua palavra.", "Cette personne n'a pas donné votre mot."),
    "knew_word": ("Sabías su palabra.", "You knew their word.", "Você sabia a palavra.", "Vous connaissiez son mot."),
    "note_told_word": ("Listo. Ya le avisé a {who}. Sabía tu palabra.", "Done. I told {who}. They knew your word.", "Pronto. Já avisei {who}. Sabia sua palavra.", "C'est fait. Je l'ai dit à {who}. Cette personne connaissait votre mot."),
    # what a yes gives away
    "give_self": ("tu nombre, que escribiste", "your name, that you wrote", "seu nome, que você escreveu", "votre nom, que vous avez écrit"),
    "give_safe": ("que está a salvo", "that they are safe", "que está a salvo", "que tout va bien"), "give_with": ("que está contigo", "that they are with you", "que está com você", "que cette personne est avec vous"),
    "your_place": ("tu lugar", "your place", "seu lugar", "votre lieu"), "your_contact": ("tu contacto", "your contact", "seu contato", "votre contact"),
    "their_place": ("su lugar", "their place", "o lugar", "le lieu"), "their_contact": ("su contacto", "their contact", "o contato", "le contact"),
    "months": ("ene feb mar abr may jun jul ago sep oct nov dic", "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec", "jan fev mar abr mai jun jul ago set out nov dez", "janv févr mars avr mai juin juil août sept oct nov déc"),
}


def say(lang: str, key: str, **kw) -> str:
    text = T[key][LANGS.index(lang) if lang in LANGS else 1]
    return text.format(**kw) if kw else text


def date(lang: str, at) -> str:
    month = say(lang, "months").split()[at.month - 1]
    return (f"{month} {at.day}" if lang == "en" else f"{at.day} {month}") + f", {at:%H:%M} UTC"


KEEP_DAYS = 30  # the agent sets the real number


def _wrap(lang: str, *parts: str) -> str:
    return "\n\n".join([p for p in parts if p] + [say(lang, "emergency"), say(lang, "footer", days=KEEP_DAYS)])


def person(p: dict, lang: str) -> str:
    name = p.get("name") or say(lang, "no_name")
    return name if p.get("age") is None else say(lang, "aged", name=name, age=p["age"])


def receipt(u: dict, missing: list[str], note: str | None = None, answer: str | None = None, word: str = "") -> str:
    lang = u["language"]
    ask_hurt = "" if u.get("medical") or u.get("peril") or u["source"].startswith("list") else say(lang, "ask_hurt")
    hurt, last = (ask_hurt, "") if u.get("doubt") else ("", ask_hurt)  # first if FARO doubts; at the end for everyone else, because FARO can miss someone
    if u["intent"] == "other":
        return _wrap(lang, hurt, answer or say(lang, "unclear"), last)
    lines = [say(lang, "understood"), "- " + say(lang, "is_" + u["intent"])]
    if u["source"].startswith("list"):
        lines[1] = say(lang, "list", n=len(u["people"]), name=u["people"][0]["name"])
        missing = []
    elif u["people"]:
        lines.append(say(lang, "person") + "; ".join(person(p, lang) for p in u["people"]))
    lines += [say(lang, k) + u[f] for k, f in (("place", "location"), ("contact", "contact")) if u.get(f)]
    if u.get("medical") and u["intent"] != "medical":
        lines.append(say(lang, "sick"))
    then = say(lang, "then_" + ("medical" if u.get("peril") and u["intent"] == "help" else u["intent"]))
    if u["source"].startswith("list") and u["intent"] == "safe":
        then = say(lang, "then_list")
    ask = ""
    if missing:
        items = [say(lang, m) for m in missing]
        ask = say(lang, "missing", joined=say(lang, "and").join(items) if len(items) < 3 else ", ".join(items))
    return _wrap(lang, hurt, note or "", then, word, ask, "\n".join(lines), last)  # an inbox shows only the first line, so the news goes first


def my_data(lang: str, cases: list[dict], told: list[str]) -> str:
    """Everything FARO holds about the person who asks, in their words. The family word is only a fingerprint, so it cannot be shown."""
    lines = [say(lang, "data")]
    for f in cases:
        lines.append("- " + say(lang, "is_" + f["intent"]) + (": " + "; ".join(person(p, lang) for p in f["people"]) if f["people"] else ""))
        lines += [say(lang, k) + f[x] for k, x in (("place", "location"), ("contact", "contact")) if f.get(x)]
    if any(f.get("word") for f in cases):
        lines.append(say(lang, "data_word"))
    lines.append(say(lang, "data_mail"))
    return _wrap(lang, "\n".join(lines), say(lang, "data_told", who=", ".join(told)) if told else say(lang, "data_nobody"), say(lang, "data_team"))


def narrow(lang: str, sought: dict) -> str:
    return _wrap(lang, say(lang, "common", who=person(sought, lang)), say(lang, "tell_more"))


def question(lang: str, seeker: str | None, sought: dict, shares: list[str], no_word: bool = False) -> str:
    return _wrap(lang, say(lang, "seeks", seeker=seeker or say(lang, "someone"), who=person(sought, lang)) + (" " + say(lang, "no_word") if no_word else ""), say(lang, "is_it_you"),
                 say(lang, "if_yes", give=", ".join(shares)) + "\n" + say(lang, "if_no"))


def ask_reporter(lang: str, code: int, seeker: str | None, sought: dict, shares: list[str]) -> str:
    return _wrap(lang, say(lang, "seeks_yours", seeker=seeker or say(lang, "someone"), who=person(sought, lang)), say(lang, "ask_them", code=code),
                 say(lang, "if_yes", give=", ".join(shares)) + "\n" + say(lang, "if_no_short"))


def shares(lang: str, proxy: bool, intent: str, place: str | None, contact: str | None) -> list[str]:
    """What a yes will give away, in words, before anyone answers."""
    whose = "their" if proxy else "your"
    return [say(lang, ("give_safe" if intent == "safe" else "give_with") if proxy else "give_self")] + [
        f"{say(lang, f'{whose}_{k}')} ({v})" for k, v in (("place", place), ("contact", contact)) if v]


def word_only(lang: str, text: str) -> str:
    return _wrap(lang, text)


def held(lang: str) -> str:
    """For messages that mention a death. No name, no fact, no condolence: a person takes it from here."""
    return _wrap(lang, say(lang, "held"))


def reunited(lang: str, who: str, intent: str, when: str, location: str | None, contact: str | None, confirmed: bool, reported: bool = False, by_word: bool = False) -> str:
    status = say(lang, ("other_" if reported else "own_") + ("safe" if intent == "safe" else "help"), who=who, when=when)
    more = [say(lang, k) + v for k, v in (("where", location), ("phone", contact)) if v]
    return _wrap(lang, status, say(lang, "knew_word" if by_word else "said_yes" if confirmed else "not_yet"), "\n".join(more), say(lang, "not_them"))


def note(lang: str, key: str, **kw) -> str:
    text = say(lang, "note_" + key, **kw)
    return text if key == "erased" else _wrap(lang, text)


def alarm(ids: list[int], minutes: int, panel: str) -> tuple[str, str]:
    """To coordinators only. Case numbers and nothing about people: mailboxes are not the place for that."""
    n, cases = len(ids), ", ".join(map(str, ids[:20])) + (" ..." if len(ids) > 20 else "")
    subject = f"FARO: {n} emergenc{'y' if n == 1 else 'ies'} with nobody on {'it' if n == 1 else 'them'} / {n} urgencia{'' if n == 1 else 's'} sin atender"
    return subject, (f"The oldest has waited {minutes} minutes. Open the panel and press \"I have it\". Cases: {cases}\n\n"
                     f"La más antigua lleva {minutes} minutos. Abre el panel y presiona «Yo lo atiendo». Casos: {cases}\n\n{panel}").strip()
