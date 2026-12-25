"""Real email, for anyone who wants to try FARO from their own phone.

Each person who writes gets a small made-up family of their own: if you say you are safe, someone with your last name is already looking for you; if you
look for somebody, that person has already written. The agent, the reader and the rules are the ones of the rest of FARO. Nobody meets another
visitor by chance.

This server keeps nothing. The mailbox is the memory: with each email FARO reads again what that same person wrote before, plays it in order and answers
only the last one. The answer carries a fixed key, so a repeated delivery never sends it twice.

A code in the subject opens a room. Whoever started it on the page sees its real emails arrive and leave, and two people can write from two phones and be
the family. When a child is involved the email is written and held in the mailbox as a draft: it leaves only when a person who signed in says yes.
"""
from __future__ import annotations

import calendar
import hashlib
import hmac
import logging
import os
import re
import secrets
import time
from datetime import datetime
from urllib.parse import quote

from agentboxd import Agentboxd, AgentboxdError, AuthenticationError, PermissionDeniedError, RateLimitError, verify_webhook

from . import lost, replies
from .agent import Agent
from .mail import EVENTS, LocalMail, normalize
from .store import Store

log = logging.getLogger("faro.letters")
NAMES = ("faro", "hello-faro", "faro-family", "write-faro")
ROOM = {"S": 1, "D": 2, "P": 6}  # how many people fit
INVENTED = "someone@family.test"
CODE = re.compile(r"\bFARO-([SDP][A-HJ-NP-Z2-9]{9})\b")  # in the subject: S one real person, D two real people, P a place with a lost child
A_DAY = 12  # emails answered to one person in a day
SEEKER = {"es": "Bruno", "en": "Joe"}
SEARCH = {"es": "Busco a {who}. No contesta desde anoche. Soy {me}", "en": "Looking for {who}. No answer since last night. I'm {me}"}
FOUND = {"es": "Soy {who}. Estoy a salvo en la escuela Norte", "en": "I'm {who}. I'm safe at the north school"}
AGED = {"es": "{name}, {age} años", "en": "{name}, {age} years old"}
YES = {"es": "sí", "en": "yes"}
WORDS = {
    "es": {"test": "ESTO ES UNA PRUEBA de FARO. {who} no existe. No escribas datos reales. El buzón de prueba borra todo en 30 días.",
           "test_alone": "ESTO ES UNA PRUEBA de FARO. No escribas datos reales. El buzón de prueba borra todo en 30 días.",
           "got": "En la prueba, este es el correo que le llegó a {who}:", "nothing": "En la prueba, {who} no recibió nada sobre ti.", "child": "Es menor de edad: el equipo también debe decir que sí. En la prueba no hay equipo.",
           "test_place": "ESTO ES UNA PRUEBA de FARO. Nadie del equipo lee este buzón. Si es de verdad, avisa a un guardia o a la policía ahora. No escribas datos reales. Se borra todo en 30 días.",
           "signed": "Una persona del equipo firmó este correo.",
           "sign": "Falta una firma. El correo para la familia ya está escrito, pero no sale hasta que una persona del equipo diga que sí. Hazlo en la página donde empezaste.",
           "said": "En la prueba, {who} contestó que sí:", "alone": "ESTO ES UNA PRUEBA: ningún equipo lee este buzón. Si es de verdad, llama a emergencias ahora.", "erased": "Es un buzón de prueba: tus correos salen de él en 30 días como máximo."},
    "en": {"test": "THIS IS A TEST of FARO. {who} is made up. Do not send real data. The test mailbox erases everything in 30 days.",
           "test_alone": "THIS IS A TEST of FARO. Do not send real data. The test mailbox erases everything in 30 days.",
           "got": "In the test, this is the email that reached {who}:", "nothing": "In the test, {who} got nothing about you.", "child": "This is a child: the team must say yes too. In the test there is no team.",
           "test_place": "THIS IS A TEST of FARO. Nobody on a team reads this mailbox. If this is real, tell a guard or the police now. Do not send real data. It is all erased in 30 days.",
           "signed": "A person from the team signed this email.",
           "sign": "One signature is missing. The email for the family is written, but it does not go out until a person from the team says yes. Do it on the page where you started.",
           "said": "In the test, {who} said yes:", "alone": "THIS IS A TEST: no team reads this mailbox. If this is real, call emergency services now.", "erased": "This is a test mailbox: your emails leave it in 30 days at most."}}
_ROBOT = re.compile(r"^(?:no-?reply|do-?not-?reply|mailer-daemon|postmaster|bounces?|notifications?|newsletter)\b", re.I)


class Papers(LocalMail):
    """Keeps what FARO says in memory. Files come from the real mailbox."""

    def __init__(self, files=None):
        super().__init__()
        self.files = files

    def attachment_texts(self, mail: dict) -> list[str]:
        return self.files(mail) if self.files and mail.get("attachments") else []


def answer(understand, letters: list[dict], files=None) -> str:
    """FARO's answer to the last letter of one person who is alone with a made-up family."""
    return play(understand, letters, files)["mail"][letters[0]["from"]]


def play(understand, letters: list[dict], files=None, duo: bool = False, desk: bool = False) -> dict:
    """Play everything written in one room, oldest first. Returns the emails that the last thing produced, by person, and if one waits for a signature.

    Alone, FARO invents the other side. In a room for two (`duo`) everybody is real and nobody is invented. A letter {"sign": True} is not an email: it is
    the moment when a signed-in person of the team said yes. `desk`: there is somebody who can sign."""
    now = [letters[0]["at"] - 3600]
    box = Papers(files)
    agent = Agent(Store(":memory:"), understand, box, clock=lambda: now[0])
    me, other, said, langs = letters[0]["from"], None, {}, {}
    # What a person can sign: someone was asked and answered (a child, or "yes, but don't say where"). What nobody answered is not for a signature.
    waiting = lambda: [m["id"] for m in agent.s.rows("SELECT * FROM matches WHERE state='approval' ORDER BY id") if m["said_yes"] or agent.case(m["found"])["self_report"]]

    def write(sender, text, **more):
        agent.receive({"id": more.pop("id", f"{sender}-{now[0]}"), "thread_id": f"t-{sender}", "inbox_id": "test", "from": sender, "text": text, "trusted": True, "risky": False, "auto": False, **more})
        agent.work()
    for letter in letters:
        n = len(box.sent)
        if letter.get("sign"):
            now[0] = max(now[0] + 1, letter["at"])
            for mid in waiting():
                agent.decide(mid, "approve", "team")
            agent.work()
        else:
            u = understand(letter["text"]) if letter["text"].strip() else None
            lang = langs[letter["from"]] = "es" if u and u.language == "es" else "en" if u and len(letter["text"].split()) > 3 else langs.get(letter["from"], "en")
            person = next((p for p in (u.people if u else []) if p.get("name") and len(p["name"].split()) > 1), None)
            if not duo and not other and person and u.intent in ("safe", "search") and not agent._mentions_death(letter["text"], u.intent):
                who = AGED[lang].format(**person) if person.get("age") is not None else person["name"]
                if u.intent == "safe":
                    name = SEEKER[lang] if SEEKER[lang] not in person["name"] else {"es": "Tomás", "en": "Sam"}[lang]
                    other = {"at": INVENTED, "name": f"{name} {person['name'].split()[-1]}", "lang": lang}
                    write(INVENTED, SEARCH[lang].format(who=who, me=other["name"]))
                else:
                    other = {"at": INVENTED, "name": person["name"], "lang": lang}
                    write(INVENTED, FOUND[lang].format(who=who))
                other["child"] = (person.get("age") or 99) < 18
                n = len(box.sent)
            now[0] = max(now[0] + 1, letter["at"])
            write(letter["from"], letter["text"], id=letter["id"], attachments=letter.get("attachments") or [], trusted=letter.get("trusted", True), risky=letter.get("risky", False), auto=letter.get("auto", False))
            if other and agent.s.row("SELECT 1 x FROM matches m JOIN cases c ON c.id=m.found WHERE m.state='asked' AND c.sender=?", INVENTED):
                write(INVENTED, YES[other["lang"]])  # the person you look for says yes
        said = {}
        for m in box.sent[n:]:
            said.setdefault(m["to"], []).append(m["text"])
    last, wait, theirs = letters[-1], bool(waiting()), said.pop(INVENTED, [])
    if not last.get("sign") and last["from"] not in said:  # the real service stays quiet here ("yes" with nothing asked); someone who is trying it deserves an answer
        said[last["from"]] = [replies.say(langs[last["from"]], "unclear")]
    if theirs and not duo:
        said.setdefault(me, [])
    return {"wait": wait, "mail": {to: _one_email(texts, other["lang"] if other else langs.get(to, "en"), other, theirs, agent, wait and desk, bool(last.get("sign"))) for to, texts in said.items()}}


def _one_email(texts, lang, other, theirs, agent, desk, signed) -> str:
    """One email instead of several: the question or the news first, what was understood after it, the emergency line once."""
    w, end = WORDS[lang], {replies.say(x, k, **({"days": replies.KEEP_DAYS} if k == "footer" else {})) for x in replies.LANGS for k in ("emergency", "footer")}
    has = lambda t, *keys: any(replies.say(x, k) in t for x in replies.LANGS for k in keys)
    news = [t for t in texts if has(t, "said_yes", "not_yet")]
    parts = sorted(dict.fromkeys(texts), key=lambda t: (t not in news, not (other and other["name"] in t)))
    # Sentences that are true in the real service and false in a test: there is no team here, and the mailbox erases by itself.
    untrue = ["then_medical", "then_help", "note_erased", "data_team"] + ["then_search"] * bool(news)
    out = list(dict.fromkeys(p for t in parts for p in t.split("\n\n") if p not in end and not has(p, *untrue)))
    if news and other:
        out.insert(0, w["said"].format(who=other["name"]))
    if signed:
        out.insert(0, w["signed"])
    if any(has(t, "then_medical", "then_help", "then_offer", *(() if desk else ("held", "note_review"))) for t in parts):
        out.insert(0, w["alone"])  # nobody may believe that help is on its way
    if any(has(t, "note_erased") for t in parts):
        out.insert(0, w["erased"])
    done = agent.s.row("SELECT state FROM matches ORDER BY id DESC") if other else None
    if theirs and has(theirs[-1], "said_yes", "not_yet"):
        copy = [p for p in theirs[-1].split("\n\n") if p not in end]
        out.append(w["got"].format(who=other["name"]) + "\n\n" + "\n".join("> " + x for x in "\n\n".join(copy).split("\n")))
    elif done and done["state"] in ("declined", "blocked"):
        out.append(w["nothing"].format(who=other["name"]))
    if desk:
        out.append(w["sign"])
    elif done and other["child"] and not signed and done["state"] not in ("declined", "blocked"):
        out.append(w["child"])
    out.append(replies.say(lang, "emergency"))
    out.append(w["test"].format(who=other["name"]) if other else w["test_alone"])
    return "\n\n".join(out)


class Letters:
    """The mailbox of the test. It needs only AGENTBOXD_API_KEY: the address and the webhook are made the first time somebody asks for them."""

    def __init__(self, key: str, site: str, understand, client=None, clock=time.time):
        self.client, self.site, self.understand, self.clock = client or Agentboxd(api_key=key), site.rstrip("/"), understand, clock
        self.secret = hmac.new(key.encode(), b"faro letters webhook", hashlib.sha256).hexdigest()  # nobody has to copy a second secret
        self.inbox, self.kept = None, {}

    def ready(self) -> dict:
        if self.inbox:
            return self.inbox
        inbox = self._inbox()
        url = f"{self.site}/hooks/letters"
        if not any(h.get("url") == url and inbox["id"] in (h.get("inbox_ids") or []) for h in self.client.webhooks.list()["data"]):
            self.client.webhooks.create(url=url, events=EVENTS, inbox_ids=[inbox["id"]], secret=self.secret, payload="full")
        self.inbox = inbox
        return inbox

    def _inbox(self) -> dict:
        """An address people can remember. The same client_id always gives back the same inbox, whatever name it got the first time."""
        for name in NAMES:
            try:
                return self.client.inboxes.create(client_id="faro-try", username=name, display_name="FARO (test)")
            except (AuthenticationError, PermissionDeniedError, RateLimitError):
                raise
            except AgentboxdError as e:
                log.info("the name %s is not free: %s", name, type(e).__name__)
        return self.client.inboxes.create(client_id="faro-try", display_name="FARO (test)")

    def verify(self, headers, body: bytes) -> bool:
        return verify_webhook(headers.get("x-mailroom-signature"), headers.get("x-mailroom-timestamp"), body, self.secret)

    def _raw(self, direction: str, fresh: bool = True) -> list[dict]:
        """The last messages of the mailbox. The page asks often, so for the page a copy two seconds old is good enough."""
        at, kept = self.kept.get(direction, (0, []))
        if not fresh and self.clock() - at < 2:
            return kept
        out, cursor = [], None
        for _ in range(5 if fresh else 1):
            page = self.client.messages.list(self.ready()["id"], direction=direction, limit=100, **({"cursor": cursor} if cursor else {}))
            out += page["data"]
            cursor = page.get("next_cursor")
            if not cursor:
                break
        self.kept[direction] = (self.clock(), out)
        return out

    def _read(self, m: dict) -> dict | None:
        mail = normalize(self.client.messages.get(m["id"]) if m.get("body_truncated") else m, self.ready()["id"])
        return mail and {**mail, "at": stamp(m.get("created_at"), self.clock())}

    def history(self, sender: str) -> list[dict]:
        """What this person wrote outside a room, oldest first. What others wrote is skipped."""
        mails = [self._read(m) for m in self._raw("inbound") if sender in (m.get("from") or "").lower() and not code_of(m)]
        return sorted((m for m in mails if m and m["from"] == sender), key=lambda m: m["at"])

    def room(self, code: str, extra: dict | None = None, fresh: bool = True) -> list[dict]:
        """The letters of one room, oldest first. Whoever has the code is inside: one person, or two."""
        raw = [m for m in self._raw("inbound", fresh) if code_of(m) == code]
        if extra and extra["id"] not in {m["id"] for m in raw}:
            raw.append({**extra, "created_at": extra.get("created_at") or self.clock()})
        mails = sorted((m for m in map(self._read, raw) if m and self._welcome(m)), key=lambda m: m["at"])
        inside = list(dict.fromkeys(m["from"] for m in mails))[:ROOM[code[0]]]
        return [m for m in mails if m["from"] in inside][:30]

    def _welcome(self, mail: dict) -> bool:
        return not (mail["auto"] or not mail["trusted"] or mail["risky"] or _ROBOT.match(mail["from"]) or mail["from"] == self.inbox.get("address"))

    def _drafts(self, code: str, status: str) -> list[dict]:
        return [d for d in self.client.drafts.list(self.ready()["id"], status=status, limit=100)["data"] if (d.get("metadata") or {}).get("room") == code]

    def _signed(self, code: str, letters: list[dict]) -> list[dict]:
        """The letters with the signatures in their place. A signature is an email that Agentboxd held and then sent."""
        seen, out = set(), list(letters)
        for d in self._drafts(code, "sent"):
            after = d["metadata"].get("mail")
            i = next((n for n, m in enumerate(out) if m.get("id") == after), None)
            if after not in seen and i is not None:
                seen.add(after)
                out.insert(i + 1, {"sign": True, "id": f"sign-{after}", "from": "", "at": stamp(d.get("sent_at"), out[i]["at"] + 1)})
        return out

    def _in_room(self, code: str, mail: dict, message: dict) -> str | None:
        letters = self.room(code, message)
        i = next((n for n, m in enumerate(letters) if m["id"] == mail["id"]), None)
        if i is None:
            return None  # the room is full: this person gets an answer alone
        if len([m for m in letters if m["from"] == mail["from"] and m["at"] > self.clock() - 86400]) > A_DAY:
            return "no answer: too many today"
        newest = i == len(letters) - 1
        if newest:  # what was waiting for a signature was written before this letter, and this letter may say no
            for d in self._drafts(code, "draft"):
                if d["metadata"].get("mail") != mail["id"]:
                    self.client.drafts.delete(self.inbox["id"], d["id"])
        past = self._signed(code, letters[:i])+ [letters[i]]
        told = self._play(code, past)
        last = {m["from"]: m["id"] for m in letters[:i + 1]}
        for n, (to, text) in enumerate(sorted(told["mail"].items(), key=lambda x: x[0] != mail["from"])):
            self.client.messages.reply(self.inbox["id"], last[to], text=text, idempotency_key=f"faro-letters-{mail['id']}" + (f"-{n}" if n else ""))
        if told["wait"] and newest:
            for n, (to, text) in enumerate(self._to_sign(code, past).items()):
                self.client.drafts.create(self.inbox["id"], reply_to_message_id=last[to], text=text, metadata={"room": code, "mail": mail["id"]}, idempotency_key=f"faro-sign-{mail['id']}-{n}")
        return "answered in a room"

    def _play(self, code: str, past: list[dict]) -> dict:
        if code[0] == "P":
            return lost.play(self.understand, past, {k: w["test_place"] for k, w in WORDS.items()})
        return play(self.understand, past, self.files, duo=code[0] == "D", desk=True)

    def _to_sign(self, code: str, past: list[dict]) -> dict:
        return self._play(code, [*past, {"sign": True, "id": "sign", "from": "", "at": past[-1]["at"] + 1}])["mail"]

    def sign(self, code: str) -> bool:
        """A signed-in person says yes: the held emails go out, only if nobody wrote after them and nobody changed a word."""
        letters = self.room(code)
        held = [d for d in self._drafts(code, "draft") if letters and d["metadata"].get("mail") == letters[-1]["id"]]
        if not held:
            return False
        texts = set(self._to_sign(code, self._signed(code, letters)).values())
        if any((d.get("text") or "").strip() not in texts for d in held):
            return False
        for d in held:
            self.client.drafts.send(self.inbox["id"], d["id"], idempotency_key=f"faro-signed-{d['id']}")
        self.kept.clear()
        return True

    def view(self, code: str, lang: str = "en") -> dict:
        """What the page shows to who holds the code: the real emails of the room, and what waits for a signature."""
        letters = self.room(code, fresh=False)
        people = list(dict.fromkeys(m["from"] for m in letters))
        lines = [{"who": people.index(m["from"]) + 1, "from_faro": False, "at": m["at"], "text": m["text"][:1500], "status": "received"} for m in letters]
        for m in self._raw("outbound", fresh=False):
            to = next((p for p in people if any(p in str(x).lower() for x in m.get("to") or [])), None)
            if code_of(m) == code and to:
                lines.append({"who": people.index(to) + 1, "from_faro": True, "at": stamp(m.get("created_at"), self.clock()), "text": (m.get("extracted_text") or m.get("text") or "")[:3000], "status": m.get("status") or ""})
        held = [d for d in self._drafts(code, "draft") if d["metadata"].get("mail") == letters[-1]["id"]] if letters else []
        more = {}
        if code[0] == "P" and letters:
            place = self._play(code, self._signed(code, letters))["place"]
            more = {"board": place.board(lang), "checks": place.checks(lang)}
        return {**more, "lines": sorted(lines, key=lambda x: (x["at"], x["from_faro"])), "held": [d.get("text") or "" for d in held]}

    def files(self, mail: dict) -> list[str]:
        out = []
        for a in mail["attachments"]:
            r = self.client.messages.attachment_text(mail["id"], a, max_chars=40_000)
            if r.get("text"):
                out.append(r["text"])
        return out

    def receive(self, message: dict, inbox_id: str | None = None) -> str:
        """Answer one delivery. Returns what happened, for the log: never who."""
        if inbox_id != self.ready()["id"]:
            return "another inbox"
        if message.get("body_truncated"):
            message = {**message, **self.client.messages.get(message["id"])}
        mail = normalize(message, self.inbox["id"])
        if not mail:
            return "not readable yet"
        if not self._welcome(mail):
            return "no answer: robot, forged or risky"
        code = code_of(message)
        what = self._in_room(code, mail, message) if code else None
        if what:
            return what
        mine = self.history(mail["from"])
        if mail["id"] not in {m["id"] for m in mine}:
            mine.append({**mail, "at": self.clock()})
        i = next(n for n, m in enumerate(mine) if m["id"] == mail["id"])
        mine = [m for m in mine[:i + 1] if m["trusted"] and not m["auto"]][-30:]
        if len([m for m in mine if m["at"] > self.clock() - 86400]) > A_DAY:
            return "no answer: too many today"
        text = answer(self.understand, mine, self.files)
        self.client.messages.reply(self.inbox["id"], mail["id"], text=text, idempotency_key=f"faro-letters-{mail['id']}")
        return "answered"


def code_of(message: dict) -> str | None:
    m = CODE.search((message.get("subject") or "").upper())
    return m and m.group(1)


SAMPLES = {  # what the page proposes to write; every person is made up
    "es": {"solo": [("Estoy bien", "Soy Marta Ruiz, 40 años. Estoy a salvo en la escuela Norte.")],
           "duo": [("Estoy bien", "Soy Marta Ruiz, 40 años. Estoy a salvo en la escuela Norte."), ("Busco a alguien", "Busco a Marta Ruiz, 40 años. Soy Bruno Ruiz.")],
           "lost": [("Encontré a un niño", "Encontré a un niño. Se llama Felipe, tiene 6 años. Busca a su mamá Daniela. Lleva una camisa roja. Estamos en la entrada norte."), ("Busco a mi hijo", "Busco a mi hijo Felipe, 6 años. Soy Daniela.")],
           "child": [("Busco a mi hijo", "Busco a mi hijo Diego Torres, 9 años. Soy Rosa Torres.")]},
    "en": {"solo": [("I'm OK", "I'm Kate Miller, 29. I'm safe at the north school.")],
           "duo": [("I'm OK", "I'm Kate Miller, 29. I'm safe at the north school."), ("I'm looking for someone", "I'm looking for Kate Miller, 29. I'm Joe Miller.")],
           "lost": [("I found a boy", "I found a boy. His name is Felipe, he is 6. He is looking for his mom Daniela. He has a red shirt. We are at the north entrance."), ("I'm looking for my son", "I'm looking for my son Felipe, 6. I'm Daniela.")],
           "child": [("I'm looking for my son", "I'm looking for my son Tom Baker, 9. I'm Ellen Baker.")]}}


def links(address: str, code: str, kind: str, lang: str) -> list[dict]:
    """The emails to write, ready to open on a phone."""
    return [{"text": text, "href": f"mailto:{address}?subject={quote(f'{subject} (FARO-{code})')}&body={quote(text)}"} for subject, text in SAMPLES[lang][kind]]


def new_code(kind: str) -> str:
    return {"duo": "D", "lost": "P"}.get(kind, "S") + "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(9))


def stamp(value, default: float) -> float:
    if isinstance(value, (int, float)):
        return value / 1000 if value > 1e11 else float(value)
    try:
        return calendar.timegm(datetime.fromisoformat(str(value).replace("Z", "+00:00")).utctimetuple())
    except ValueError:
        return default


def site_url() -> str:
    """The public address of this server: written by hand, or known by Vercel. A preview is not the public site."""
    e = os.environ.get
    return (e("FARO_URL") or (f"https://{e('VERCEL_PROJECT_PRODUCTION_URL')}" if e("VERCEL_ENV") == "production" and e("VERCEL_PROJECT_PRODUCTION_URL") else "")).rstrip("/")


def from_env(understand) -> Letters | None:
    """On when the key is there and the full service (with its own inbox) is not."""
    e = os.environ.get
    site = site_url()
    if not e("AGENTBOXD_API_KEY") or e("AGENTBOXD_INBOX_ID") or not site:
        return None
    return Letters(e("AGENTBOXD_API_KEY"), site, understand)
