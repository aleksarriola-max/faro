"""Real email, for anyone who wants to try FARO from their own phone.

Each person who writes gets a small made-up family of their own: if you say you are safe, someone with your last name is already looking for you; if you
look for somebody, that person has already written. The agent, the reader and the rules are the ones of the rest of FARO. Nobody meets another visitor.

This server keeps nothing. The mailbox is the memory: with each email FARO reads again what that same person wrote before, plays it in order and answers
only the last one. The answer carries a fixed key, so a repeated delivery never sends it twice.
"""
from __future__ import annotations

import calendar
import hashlib
import hmac
import logging
import os
import re
import time
from datetime import datetime

from agentboxd import Agentboxd, AgentboxdError, AuthenticationError, PermissionDeniedError, RateLimitError, verify_webhook

from . import replies
from .agent import Agent
from .mail import EVENTS, LocalMail, normalize
from .store import Store

log = logging.getLogger("faro.letters")
NAMES = ("faro", "hello-faro", "faro-family", "write-faro")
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
           "said": "En la prueba, {who} contestó que sí:", "alone": "ESTO ES UNA PRUEBA: ningún equipo lee este buzón. Si es de verdad, llama a emergencias ahora.", "erased": "Es un buzón de prueba: tus correos salen de él en 30 días como máximo."},
    "en": {"test": "THIS IS A TEST of FARO. {who} is made up. Do not send real data. The test mailbox erases everything in 30 days.",
           "test_alone": "THIS IS A TEST of FARO. Do not send real data. The test mailbox erases everything in 30 days.",
           "got": "In the test, this is the email that reached {who}:", "nothing": "In the test, {who} got nothing about you.", "child": "This is a child: the team must say yes too. In the test there is no team.",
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
    """Play everything one person wrote, oldest first, and return FARO's answer to the last letter."""
    now = [letters[0]["at"] - 3600]
    box = Papers(files)
    agent = Agent(Store(":memory:"), understand, box, clock=lambda: now[0])
    me, other, said = letters[0]["from"], None, []

    def write(sender, text, **more):
        n = len(box.sent)
        agent.receive({"id": more.pop("id", f"{sender}-{now[0]}"), "thread_id": f"t-{sender}", "inbox_id": "test", "from": sender, "text": text, "trusted": True, "risky": False, "auto": False, **more})
        agent.work()
        return box.sent[n:]
    for letter in letters:
        u = understand(letter["text"]) if letter["text"].strip() else None
        lang = "es" if u and u.language == "es" else "en"
        person = next((p for p in (u.people if u else []) if p.get("name") and len(p["name"].split()) > 1), None)
        if not other and person and u.intent in ("safe", "search") and not agent._mentions_death(letter["text"], u.intent):
            who = AGED[lang].format(**person) if person.get("age") is not None else person["name"]
            if u.intent == "safe":
                name = SEEKER[lang] if SEEKER[lang] not in person["name"] else {"es": "Tomás", "en": "Sam"}[lang]
                other = {"at": "someone@family.test", "name": f"{name} {person['name'].split()[-1]}", "lang": lang}
                write(other["at"], SEARCH[lang].format(who=who, me=other["name"]))
            else:
                other = {"at": "someone@family.test", "name": person["name"], "lang": lang}
                write(other["at"], FOUND[lang].format(who=who))
            other["child"] = (person.get("age") or 99) < 18
        now[0] = max(now[0] + 1, letter["at"])
        theirs = len([m for m in box.sent if other and m["to"] == other["at"]])
        said = write(me, letter["text"], id=letter["id"], attachments=letter.get("attachments") or [], trusted=letter.get("trusted", True), risky=letter.get("risky", False), auto=letter.get("auto", False))
        if other and agent.s.row("SELECT 1 x FROM matches m JOIN cases c ON c.id=m.found WHERE m.state='asked' AND c.sender=?", other["at"]):
            said += write(other["at"], YES[other["lang"]])  # the person you look for says yes
        said = {"mine": [m["text"] for m in said if m["to"] == me], "theirs": [m["text"] for m in box.sent if other and m["to"] == other["at"]][theirs:], "lang": lang}
    if not said["mine"]:  # the real service stays quiet here ("yes" with nothing asked); someone who is trying it deserves an answer
        said["mine"] = [replies.say(said["lang"], "unclear")]
    lang = other["lang"] if other else said["lang"]
    w, end = WORDS[lang], {replies.say(x, k, **({"days": replies.KEEP_DAYS} if k == "footer" else {})) for x in replies.LANGS for k in ("emergency", "footer")}
    # One email instead of two: the question or the news first, what was understood after it, the emergency line once.
    has = lambda t, *keys: any(replies.say(x, k) in t for x in replies.LANGS for k in keys)
    news = [t for t in said["mine"] if has(t, "said_yes", "not_yet")]
    parts = sorted(dict.fromkeys(said["mine"]), key=lambda t: (t not in news, not (other and other["name"] in t)))
    # Sentences that are true in the real service and false in a test: there is no team here, and the mailbox erases by itself.
    untrue = ["then_medical", "then_help", "note_erased", "data_team"] + ["then_search"] * bool(news)
    out = list(dict.fromkeys(p for t in parts for p in t.split("\n\n") if p not in end and not has(p, *untrue)))
    if news and other:
        out.insert(0, w["said"].format(who=other["name"]))
    if any(has(t, "then_medical", "then_help", "then_offer", "held", "note_review") for t in parts):
        out.insert(0, w["alone"])  # nobody may believe that help is on its way
    if any(has(t, "note_erased") for t in parts):
        out.insert(0, w["erased"])
    done = agent.s.row("SELECT state FROM matches ORDER BY id DESC") if other else None
    if said["theirs"] and has(said["theirs"][-1], "said_yes", "not_yet"):
        copy = [p for p in said["theirs"][-1].split("\n\n") if p not in end]
        out.append(w["got"].format(who=other["name"]) + "\n\n" + "\n".join("> " + x for x in "\n\n".join(copy).split("\n")))
    elif done and done["state"] in ("declined", "blocked"):
        out.append(w["nothing"].format(who=other["name"]))
    if done and other["child"] and done["state"] not in ("declined", "blocked"):
        out.append(w["child"])
    out.append(replies.say(lang, "emergency"))
    out.append(w["test"].format(who=other["name"]) if other else w["test_alone"])
    return "\n\n".join(out)


class Letters:
    """The mailbox of the test. It needs only AGENTBOXD_API_KEY: the address and the webhook are made the first time somebody asks for them."""

    def __init__(self, key: str, site: str, understand, client=None, clock=time.time):
        self.client, self.site, self.understand, self.clock = client or Agentboxd(api_key=key), site.rstrip("/"), understand, clock
        self.secret = hmac.new(key.encode(), b"faro letters webhook", hashlib.sha256).hexdigest()  # nobody has to copy a second secret
        self.inbox = None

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

    def history(self, sender: str) -> list[dict]:
        """What this person wrote, oldest first. What others wrote is skipped."""
        out, cursor = [], None
        for _ in range(5):
            page = self.client.messages.list(self.ready()["id"], direction="inbound", limit=100, **({"cursor": cursor} if cursor else {}))
            for m in page["data"]:
                if sender not in (m.get("from") or "").lower():
                    continue
                mail = normalize(self.client.messages.get(m["id"]) if m.get("body_truncated") else m, self.ready()["id"])
                if mail and mail["from"] == sender:
                    out.append({**mail, "at": stamp(m.get("created_at"), self.clock())})
            cursor = page.get("next_cursor")
            if not cursor:
                break
        return sorted(out, key=lambda m: m["at"])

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
        if mail["auto"] or not mail["trusted"] or mail["risky"] or _ROBOT.match(mail["from"]) or mail["from"] == self.inbox.get("address"):
            return "no answer: robot, forged or risky"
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
