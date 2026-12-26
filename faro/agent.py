"""The agent: queue in, understanding, matching, consent, queue out."""
from __future__ import annotations

import hashlib
import logging
import re
import time
from datetime import datetime, timezone

from . import guide, replies
from .evidence import marks
from .mail import NotReady
from .match import compare, keys, place_words, tokens
from .skeptic import doubt, faint, nameless
from .store import Store
from .understand import INTENTS, Understander, Understanding, _EMAIL, _PHONE, SEARCH, by_rules, death_signal, death_told, fold
from .word import MAX_TRIES, mark, take_word

log = logging.getLogger("faro.agent")

FOUND = ("safe", "help", "medical")
LIVE = ("queued", "asked", "approval")
ADULT = 18
NO_ANSWER_AFTER = 30 * 60
MAX_SEARCHES = 5
MAX_DECLINES = 2
MAX_HINTS = 3
MAX_QUESTIONS = 3  # per person and day
MAX_ATTEMPTS = 20
URGENT_AFTER = 10 * 60  # an emergency nobody took is announced after this long
REMIND_EVERY = 30 * 60

_ERASE = re.compile(r"^\W*(borrar|delete|apagar|effacer)\W*$")
_DATA = re.compile(r"^\W*(my data|mis datos|meus dados|mes donnees)\W*$")
_BARE_AGE = re.compile(r"^\W*(?:(?:tengo|tiene|i am|i'?m|he is|she is|edad|age)\W+)?(\d{1,3})(?: ?(?:anos|years?(?: old)?))?\W*$")
_URGENT = re.compile(r"^\W*(urgente?|es urgente|it'?s urgent|c'?est urgent)\W*$")
_NO_WORD = re.compile(r"^\W*(no word|sin palabra|sem palavra|sans mot)\W*$")
_YES = re.compile(r"^\W*(si|yes|yep|claro|ok|okay|dale|sim|oui)\b")
_NO = re.compile(r"^\W*(no|nope|nao|non|claro que no|claro que nao)\b")
# Words that may follow a yes and leave it a yes. Anything else ("yes, only my mom", "si es mi hermano") goes to a person.
_POLITE = set("porfa go ahead adelante si yes yep claro ok okay dale sim oui por favor please gracias thanks thank you obrigado obrigada merci s il vous te plait of course sure d accord bien sur com certeza "
              "avisa avisale avisele avisen avisenle avise avisem avisar pode podem dile digale diganle diga digam tell him her them dites dis lui leur prevenez quiero quero".split())
_ITS_ME = re.compile(r"\b(?:soy yo|it'?s me|that'?s me|sou eu|c'?est moi|c est moi)\b")
_MY_NAME = re.compile(r"\b(?:soy|i'?m|i am|sou|je suis) ((?:[^\W\d_]+ ?){1,4})$")
_DOUBT = set("ex pero mas mais but only solo sola so seulement si if se not no nao pas ne sin sem sans donde where onde ou quien who quem qui".split())
_FIRST_PERSON = re.compile(r"\b(soy|me llamo|mi nombre|estoy|toy|estamos|tamos|necesito|necesitamos|tengo|me |mi |i'?m|i am|this is|we|my|i need|sou|meu nome|estou|estamos|tenho|preciso|precisamos|meu |minha |je|j'ai|j'|nous|mon|ma|on a|on est)\b")
_PRE_OK = re.compile(r"(?:pueden |puedes )?(?:avis(?:en|ar|a|enle|ale)|digan(?:le)?|dile) a (?:mi|mis)\b|(?:tell|let|notify) my\b|avis(?:em|e|ar) (?:a |o )?(?:minha|meu|meus|minhas)\b|(?:prevenez|dites a|avertissez) (?:ma|mon|mes)\b")


_DONE = re.compile(r"\bya (?:lo|la|los|las) (?:encontre|encontramos|halle)|\bya aparecio|\bya aparecieron|\b(?:i|we) (?:have )?found (?:him|her|them)\b|\bja (?:o |a |os |as )?(?:encontrei|encontramos|achei|achamos)|\bja apareceu|\b(?:on l'a|je l'ai|nous l'avons|on les a) (?:retrouve|trouve)")
_WRONG = re.compile(r"^\W*(?:no es (?:el|ella|la persona|mi|quien)|no es\W*$|not (?:him|her|them|my|the)|wrong person|that'?s not|nao e (?:ele|ela|a pessoa|meu|minha|quem)|nao e\W*$|ce n'?est pas|c'?est pas)")
_NOT_DONE = re.compile(r"\b(?:no|aun|todavia|not|haven'?t|si|if|nao|ainda|se|pas|encore)\b[^.]{0,12}(?:encontr|found|aparec|ach|trouv)")


def _hash(address: str) -> str:
    return hashlib.sha256(address.encode()).hexdigest()


def hide(text: str) -> str:
    return _PHONE.sub("[hidden]", _EMAIL.sub("[hidden]", text))


_NO_BUT = re.compile(r"\b(?:problem\w*|worries|kidding|way|molesta|pasa nada|importa|esta bien|mind)\b|\b(?:yes|si|dile|digale|avis\w+|tell|go ahead|diga|pode|dites|dis)\b")


def is_no(text: str) -> bool:
    """A no closes the door for good, so "no problem, tell her" is not one: it goes to a person."""
    t = fold(text).replace("’", "'")
    rest = _NO.sub(" ", t, count=1)
    return bool(_NO.match(t)) and not (_NO_BUT.search(rest) and not re.search(r"\b(?:no|not|don'?t|never|nunca|nao|ne|pas) (?:(?:le|les|lo|la|se|me|nos|te|lui|leur|ever|to|quiero que|want to|want you to) )*(?:dig\w+|avis\w+|tell|dites|dis)\b|(?<!pasa )\bnada\b", t))


def is_yes(text: str, person: str = "") -> bool:
    """Only a plain yes counts. "Yes but don't say where I am", "yes?" and "si es mi hermano" go to a person.
    "Yes, I am Ana" counts only when that is the name we asked about: "yes, I am afraid of him" looks the same."""
    t = fold(text).replace("’", "'")
    if not _YES.match(t) or "?" in t:
        return False
    rest = _ITS_ME.sub(" ", re.sub(r"[\d.,;:!()-]+", " ", _YES.sub(" ", t, count=1))).strip()
    name = _MY_NAME.search(rest)
    if name and set(name.group(1).split()) <= set(re.findall(r"[^\W\d_]+", fold(person))):
        rest = rest[:name.start()]
    return all(w in _POLITE for w in re.findall(r"[^\W_]+", rest)) and len(t.split()) <= 8


def same_contact(sought: dict, found: dict) -> bool:
    """One message gives a phone or an address that is also in the other."""
    flat = lambda x: re.sub(r"[\s().-]", "", x or "").lower()  # noqa: E731
    return any(len(flat(a["facts"].get("contact"))) >= 7 and flat(a["facts"].get("contact")) in flat(b["text"]) for a, b in ((sought, found), (found, sought)))


def near_places(sought: dict, found: dict) -> bool:
    """Both messages name the same place, wherever it is in the text."""
    caps = lambda t: {w for x in re.findall(r"(?<=[\w,] )[A-ZÁÉÍÓÚÑ][\w'’-]{3,}", t) for w in place_words(x)}  # noqa: E731
    people = {t for c in (sought, found) for p in c["facts"]["people"] for t in tokens(p.get("name"))}
    return bool((caps(sought["text"]) & caps(found["text"])) - people)


class Agent:
    def __init__(self, store: Store, understand: Understander, mail, clock=time.time, retention_days: int = 30, minor_approvals: int = 1,
                 alert_to: list[str] | None = None, panel: str = ""):
        self.alert_to, self.panel = alert_to or [], panel
        self.minor_approvals = minor_approvals
        self.s, self.understand, self.mail, self.clock, self.retention = store, understand, mail, clock, retention_days
        replies.KEEP_DAYS = retention_days

    # ------------------------------------------------------------------ queue

    def receive(self, mail: dict) -> bool:
        """Persist first, think later. Returns False for a message already seen."""
        with self.s.lock, self.s.db:
            cur = self.s.db.execute("SELECT 1 FROM inbox WHERE id=?", (mail["id"],)).fetchone()
            if cur:
                return False
            self.s.run("INSERT INTO inbox(id, mail, created) VALUES(?,?,?)", mail["id"], mail, self.clock())
            return True

    def work(self) -> int:
        """Process everything that is due. Safe to call at any time and after any crash."""
        done = 0
        for r in self.s.rows("SELECT * FROM inbox WHERE status='new' AND next_at<=? ORDER BY created, rowid", self.clock()):
            try:
                self._process(r["mail"], r["attempts"])
                done += 1
            except NotReady as e:
                self._retry("inbox", "id", r["id"], r["attempts"], e)
            except Exception as e:
                log.exception("message could not be processed")
                self._retry("inbox", "id", r["id"], r["attempts"], e)
        for r in self.s.rows("SELECT * FROM outbox WHERE status='new' AND next_at<=? ORDER BY created, rowid", self.clock()):
            try:
                self.mail.reply(r["inbox_id"], r["message_id"], r["recipient"], r["text"], r["key"])
                with self.s.lock, self.s.db:
                    self.s.run("UPDATE outbox SET status='sent', sent=?, error=NULL WHERE key=?", self.clock(), r["key"])
                done += 1
            except Exception as e:
                log.warning("reply not sent, will retry: %s", type(e).__name__)
                self._retry("outbox", "key", r["key"], r["attempts"], e)
        self._wake_waiting()
        self._raise_alarm()
        self._purge()
        return done

    def _wake_waiting(self):
        """Every few minutes, look again at candidates held back by a silent rival or a daily limit."""
        if self.clock() - getattr(self, "_looked", 0) < 600:
            return
        self._looked = self.clock()
        with self.s.lock, self.s.db:
            for r in self.s.rows("SELECT DISTINCT found FROM matches WHERE state='queued'"):
                self._advance(r["found"])

    def untaken(self) -> list[dict]:
        """Open emergencies that no coordinator has said "I have it" to, oldest first."""
        return self.s.rows("SELECT id, created, alerted FROM cases WHERE status='open' AND taken_by IS NULL AND (json_extract(facts,'$.peril') IS NOT NULL "
                           "OR (json_extract(facts,'$.medical')=1 AND json_extract(facts,'$.intent') NOT IN ('offer','other'))) ORDER BY created")

    def _raise_alarm(self):
        """A red case on a screen nobody watches helps no one: write to the coordinators until somebody takes it."""
        now = self.clock()
        late = [c for c in self.untaken() if now - c["created"] >= URGENT_AFTER]
        if not self.alert_to or not any(now - c["alerted"] >= REMIND_EVERY for c in late):
            return
        subject, text = replies.alarm([c["id"] for c in late], int((now - late[0]["created"]) // 60), self.panel)
        try:
            self.mail.alert(self.alert_to, subject, text, f"alarm-{late[0]['id']}-{int(now // REMIND_EVERY)}-{len(late)}")
        except Exception as e:
            log.warning("alarm not sent, will retry: %s", type(e).__name__)
            return
        with self.s.lock, self.s.db:
            for c in late:
                self.s.run("UPDATE cases SET alerted=? WHERE id=?", now, c["id"])
            self._audit("coordinators alerted", None, f"{len(late)} emergencies without anyone on them")

    def _retry(self, table, col, key, attempts, error):
        n = attempts + 1
        with self.s.lock, self.s.db:
            self.s.run(f"UPDATE {table} SET attempts=?, next_at=?, error=?, status=? WHERE {col}=?",
                       n, self.clock() + min(3600, 15 * 2 ** n), type(error).__name__, "failed" if n >= MAX_ATTEMPTS else "new", key)

    def _purge(self):
        limit = self.clock() - self.retention * 86400
        with self.s.lock, self.s.db:
            for c in self.s.rows("SELECT * FROM cases WHERE updated<? AND status<>'erased'", limit):
                self._erase(c, "retention")
            self.s.run("DELETE FROM inbox WHERE created<? AND status<>'new'", limit)
            self.s.run("DELETE FROM words WHERE at<?", limit)

    def _audit(self, action, case_id=None, detail="", actor="faro"):
        """Never put names, places or message text here: this trail is permanent and survives erasure."""
        self.s.audit(self.clock(), actor, action, case_id, detail)

    def _say(self, case: dict, key: str, text: str):
        if not case["trusted"]:
            return  # the sender address may be forged: never write to it automatically
        self.s.run("INSERT OR IGNORE INTO outbox(key,case_id,recipient,inbox_id,message_id,text,created) VALUES(?,?,?,?,?,?,?)",
                   key, case["id"], case["sender"], case["inbox_id"], case["message_id"], text, self.clock())

    # ------------------------------------------------------------------ incoming mail

    def _process(self, m: dict, attempts: int = 0):
        text = (m.get("text") or "").strip()
        if m.get("attachments") and attempts < 6:  # after that, go on with the text alone rather than lose the message
            for extra in self.mail.attachment_texts(m):
                text = f"{text}\n{extra}".strip() if len(extra) < 40_000 else text
        case = self.s.row("SELECT * FROM cases WHERE thread_id=? AND sender=? AND status<>'erased' ORDER BY id DESC", m["thread_id"], m["from"])
        if not m["trusted"]:
            case = None  # a forged address must not touch the real person's case: it opens its own, for review
        word, rest = take_word(text) if m["trusted"] and not m.get("auto") else (None, text)
        if word:
            text = rest
        if case and (_NO_WORD.match(fold(text)) or (word and not text)):  # an email that only gives the word, or takes it back
            with self.s.lock, self.s.db:
                self._word_only(case, word, m)
                self.s.run("UPDATE inbox SET status='done', mail=? WHERE id=?", {}, m["id"])
            return
        pending = self._pending(case, m["from"], text)
        answer = bool(pending) and m["trusted"] and (_YES.match(fold(text)) or _NO.match(fold(text)))
        erase = bool(_ERASE.match(fold(text)))
        stray = bool(case) and not answer and len(text.split()) <= 3 and bool(_YES.match(fold(text)) or _NO.match(fold(text)))
        data = bool(_DATA.match(fold(text)))
        doubt = stray and case["facts"].get("doubt")  # the only open question is whether someone is hurt
        urgent = bool(case) and not answer and bool(_URGENT.match(fold(text)) or (doubt and _YES.match(fold(text))))
        skip = m.get("auto") or not text or answer or erase or stray or data or urgent
        u = None if skip else self.understand(text)  # slow call: outside the transaction

        with self.s.lock, self.s.db:
            if m.get("auto"):
                self._audit("ignored automatic reply")
            elif erase:
                self._erase_sender(m)
            elif data:
                self._show_data(m)
            elif urgent or doubt:
                self._hurt(case, urgent, m)
            elif answer:
                self._answer(pending, text, m)
            elif case and case["status"] == "reunited" and _WRONG.search(fold(text)):
                self._reopen(case, m)
            elif not text or stray:
                self._audit("nothing to act on", case["id"] if case else None)
            elif case and case["facts"]["intent"] == "search" and _DONE.search(fold(text)) and not _NOT_DONE.search(fold(text)):
                self._close(case, m)
            elif case and not u.source.startswith("list") and not case["facts"]["source"].startswith("list"):
                self._update(case, text, u, m, word)
            else:
                self._open(text, u, m, word)
            self.s.run("UPDATE inbox SET status='done', mail=? WHERE id=?", {}, m["id"])  # content now lives only in the case

    def _reopen(self, case: dict, m: dict):
        """The family says it is someone else: undo, apologise, keep looking."""
        last = self.s.row("SELECT * FROM matches WHERE sought=? AND state='connected' ORDER BY updated DESC", case["id"])
        self.s.run("UPDATE cases SET status='open', message_id=?, updated=? WHERE id=?", m["id"], self.clock(), case["id"])
        if last:
            self._state(last, "rejected", "the family says it is someone else", "sender")
        case = self.case(case["id"])
        self._say(case, f"{case['id']}:reopened:{m['id']}", replies.note(case["facts"]["language"], "reopened"))
        self._match(case)

    def _close(self, case: dict, m: dict):
        self.s.run("UPDATE cases SET status='closed', message_id=?, updated=? WHERE id=?", m["id"], self.clock(), case["id"])
        self.s.run("DELETE FROM matches WHERE sought=? AND state IN ('queued','asked','approval')", case["id"])
        self._audit("search closed by sender", case["id"])
        self._say(self.case(case["id"]), f"{case['id']}:closed:{m['id']}", replies.note(case["facts"]["language"], "closed"))

    def _pending(self, case, sender, text):
        """The open question this sender may be answering, if there is exactly one."""
        found = self.s.rows("SELECT m.* FROM matches m JOIN cases c ON c.id=m.found WHERE m.state='asked' AND c.sender=?", sender)
        code = re.search(r"\d+", text)
        if code:
            found = [x for x in found if x["id"] == int(code.group())]
        if case:
            here = [x for x in found if x["found"] == case["id"]]
            found = here or found
        if found:
            return found[0] if len(found) == 1 else None
        old = self.s.rows("SELECT m.* FROM matches m JOIN cases c ON c.id=m.found WHERE m.state='withdrawn' AND c.sender=? ORDER BY m.updated DESC", sender)
        return old[0] if old else None

    @staticmethod
    def _mentions_death(text: str, intent: str) -> bool:
        """The silence about a death does not depend on the reader: only a search in plain words may speak of one and go on."""
        return (death_signal(text) or death_told(text)) and not (intent == "search" and SEARCH.search(fold(text)))

    def _open(self, text: str, u: Understanding, m: dict, word: str | None = None):
        t, now = fold(text), self.clock()
        review = None
        if not m["trusted"]:
            review = "sender could not be verified"
        elif m.get("risky"):
            review = "message flagged as suspicious"
        elif u.intent == "search":
            n = self.s.row("SELECT count(*) n FROM cases WHERE sender=? AND json_extract(facts,'$.intent')='search'", m["from"])["n"]
            if n >= MAX_SEARCHES:
                review = "many searches from one address"
            elif self.s.row("SELECT count(*) n FROM blocks WHERE seeker=?", _hash(m["from"]))["n"] >= MAX_DECLINES:
                review = "several people refused contact with this address"
        dead = self._mentions_death(text, u.intent)
        if dead:
            review = "mentions a death: only a person may speak with the family"
        first = not u.source.startswith("list") and bool(_FIRST_PERSON.search(t)) and not re.match(r"\W*(vi [ao]|i saw|j\'ai vu)\b", t)
        cid = self.s.run(
            "INSERT INTO cases(sender,thread_id,inbox_id,message_id,text,facts,review,trusted,pre_ok,self_report,created,updated) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            m["from"], m["thread_id"], m["inbox_id"], m["id"], text, {**u.to_dict(), "peril": guide.peril(text, u.intent), "doubt": u.doubt and not guide.peril(text, u.intent), "word": self._keep_word(m["from"], word)}, review, int(m["trusted"]),
            int(bool(_PRE_OK.search(t))), int(first), now, now)
        self._audit("case opened", cid, f"{u.intent}, read by {u.source}")
        case = self.case(cid)
        self._index(case)
        self._say(case, f"{cid}:receipt:{m['id']}", replies.held(u.language) if dead else self._receipt(case, text))
        self._match(case)

    def _index(self, case: dict):
        self.s.run("DELETE FROM names WHERE case_id=?", case["id"])
        intent = case["facts"]["intent"]
        side = "sought" if intent == "search" else "found" if intent in FOUND else None
        if side:
            self.s.db.executemany("INSERT INTO names VALUES(?,?,?)", [
                (k, case["id"], side) for k in self._keys(case)])

    def _update(self, case: dict, text: str, u: Understanding, m: dict, word: str | None = None):
        """A reply in the same thread corrects or completes the case."""
        old, people = case["facts"], case["facts"]["people"]
        short = by_rules(text)
        words = [w for w in re.findall(r"[^\W\d_]+", re.sub(r"(?i)\b(años|anos|years?|old|apellido|edad|last name|age|es|is|tiene|tengo|y|and)\b", " ", text))]
        age = re.search(r"\b(\d{1,3})\b", text)
        alone = _BARE_AGE.match(fold(text))
        if alone and len(people) == 1 and int(alone.group(1)) <= 120:
            people[0]["age"], words = int(alone.group(1)), []
        if len(text.split()) <= 6 and short.intent == "other" and len(people) == 1 and words:
            # "Torres, 14 años": an answer to the details we asked for
            name = people[0].get("name")
            given = u.reporter or " ".join(words).title()
            asked = old["intent"] == "search" and not old.get("reporter") and not age
            if asked and (u.reporter or (self.missing(case) == ["reporter"] and fold(given).split()[0] not in fold(name or "").split())):
                old["reporter"] = given  # "I'm Ana Perez": who is looking, not who is missing
            elif not name:
                name = given
            elif len(name.split()) == 1:
                name = given if fold(given).startswith(fold(name)) else f"{name} {given}"
            people[0]["name"] = name
            if age and int(age.group(1)) <= 120:
                people[0]["age"] = int(age.group(1))
        else:
            if u.intent != "other":
                old["intent"] = u.intent
            for i, p in enumerate(u.people):
                if i < len(people):
                    people[i] = {**people[i], **{k: v for k, v in p.items() if v is not None}}
                else:
                    people.append(p)
            for k in ("location", "contact", "reporter"):
                old[k] = getattr(u, k) or old.get(k)
            if u.medical or guide.peril(text, old["intent"]):  # news about an emergency: whoever had it must look again
                self.s.run("UPDATE cases SET taken_by=NULL WHERE id=?", case["id"])
            old["medical"] = old["medical"] or u.medical
            old["doubt"] = (old.get("doubt") or u.doubt) and not old["medical"]
        old["peril"] = guide.peril(f"{case['text']}\n\n{text}", old["intent"])
        old["doubt"] = bool(old.get("doubt")) and not old["peril"]
        old["word"] = self._keep_word(m["from"], word) or old.get("word")
        case.update(message_id=m["id"], facts=old, trusted=int(case["trusted"] and m["trusted"]))
        self.s.run("UPDATE cases SET facts=?, message_id=?, text=text||char(10)||char(10)||?, trusted=?, updated=? WHERE id=?",
                   old, m["id"], text, case["trusted"], self.clock(), case["id"])
        self._audit("case updated by sender", case["id"])
        self._drop_unasked(case["id"])
        if self._mentions_death(text, old["intent"]):
            self.s.run("UPDATE cases SET review='mentions a death: only a person may speak with the family' WHERE id=?", case["id"])
            self._say(case, f"{case['id']}:receipt:{m['id']}", replies.held(old["language"]))
            return
        case = self.case(case["id"])
        self._index(case)
        self._recheck(case)
        self._say(case, f"{case['id']}:receipt:{m['id']}", self._receipt(case, text))
        self._match(case)

    def _receipt(self, case: dict, text: str) -> str:
        f = case["facts"]
        return replies.receipt({**f, "peril": guide.peril(text, f["intent"])}, self.missing(case), guide.safety_note(text, f["intent"], f["language"]),
                               guide.about(text, f["language"]) if f["intent"] == "other" else None, self._word_note(case)) + "\n\n" + replies.say(f["language"], "case_no", id=case["id"])

    # ------------------------------------------------------------------ the family word

    def _keep_word(self, sender: str, word: str | None) -> str | None:
        """A fingerprint of the word, or nothing once this address has tried too many different ones."""
        if not word:
            return None
        self.s.run("INSERT OR IGNORE INTO words VALUES(?,?,?)", _hash(sender), mark(word), self.clock())
        if self.s.row("SELECT count(*) n FROM words WHERE sender=?", _hash(sender))["n"] > MAX_TRIES:
            self._audit("too many different family words from one address")
            return None
        return mark(word)

    def _word_note(self, case: dict) -> str:
        f = case["facts"]
        if not f.get("word") or f["intent"] not in FOUND + ("search",) or (f["intent"] != "search" and not case["self_report"]):
            return ""
        if f["intent"] == "search":
            return replies.say(f["language"], "word_search")
        if any(p.get("age") is not None and p["age"] < ADULT for p in f["people"]):
            return replies.say(f["language"], "word_minor")
        return replies.say(f["language"], "word_saved", give=", ".join(replies.shares(f["language"], False, f["intent"], f.get("location"), f.get("contact"))))

    def _word_only(self, case: dict, word: str | None, m: dict):
        f = case["facts"]
        kept = self._keep_word(m["from"], word)
        f["word"] = kept or (f.get("word") if word else None)
        self.s.run("UPDATE cases SET facts=?, message_id=?, updated=? WHERE id=?", f, m["id"], self.clock(), case["id"])
        self._audit("family word given" if word else "family word taken back", case["id"])
        case = self.case(case["id"])
        note = self._word_note(case) if word else replies.say(f["language"], "word_gone")
        if note:
            self._say(case, f"{case['id']}:word:{m['id']}", replies.word_only(f["language"], note))
        if case["status"] == "open" and not case["review"]:
            self._match(case)
            for r in self.s.rows("SELECT DISTINCT found FROM matches WHERE state IN ('queued','asked') AND (sought=? OR found=?)", case["id"], case["id"]):
                self._advance(r["found"])

    def _by_word(self, found: dict) -> bool:
        """Tell at once whoever gave the same word. The person wrote it, so the yes is theirs. Never for a child, never after a no."""
        mine = found["facts"].get("word")
        if not mine or not found["self_report"] or not found["trusted"]:
            return False
        pairs = [(m, self.case(m["sought"])) for m in self.s.rows("SELECT * FROM matches WHERE found=? AND state NOT IN ('declined','rejected','withdrawn')", found["id"])]
        wrong = {s["facts"]["word"] for _, s in pairs if s["facts"].get("word") and s["facts"]["word"] != mine}
        if len(wrong) >= 2 * MAX_TRIES - 1:
            return False  # somebody is guessing, from one address or from many: go back to asking her
        told = False
        for m, sought in pairs:
            twins = {x["found"] for x in self.s.rows("SELECT * FROM matches WHERE sought=? AND state NOT IN ('declined','rejected','withdrawn')", sought["id"])
                     if x["sought_person"] == m["sought_person"] and self.case(x["found"])["facts"].get("word") == mine}
            if len(twins) > 1:
                continue  # a father and a son with one name and one word: ask, do not guess
            if m["state"] in ("queued", "asked") and sought["facts"].get("word") == mine and sought["trusted"] and sought["status"] == "open" and not sought["review"] and not self._minor(m):
                self._connect(m, confirmed=True, actor="sender", why="knew the family word")
                told = True
        return told

    @staticmethod
    def missing(case: dict) -> list[str]:
        f = case["facts"]
        if f["intent"] not in FOUND + ("search",):
            return []
        p = f["people"][0] if f["people"] else {}
        out = ["name"] if not p.get("name") else (["surname"] if len(p["name"].split()) == 1 else [])
        if p.get("age") is None:
            out.append("age")
        if f["intent"] == "search" and not f.get("reporter"):
            out.append("reporter")
        return out

    # ------------------------------------------------------------------ matching and consent

    def case(self, cid: int) -> dict | None:
        return self.s.row("SELECT * FROM cases WHERE id=?", cid)

    @staticmethod
    def _keys(case: dict) -> set[str]:
        """What to look a case up by. "?" joins the people nobody could name with the searches that give an age."""
        people = case["facts"]["people"]
        out = {k for p in people for k in keys(p.get("name"))}
        if any(p.get("age") is not None for p in people) if case["facts"]["intent"] == "search" else nameless(case["text"]):
            out.add("?")
        return out

    def _hint(self, sought: dict, found: dict, why: list[str]):
        """Not enough to ask anybody. A person of the team sees it. At most three for each search: a long list helps nobody."""
        if self.s.row("SELECT count(*) n FROM hints WHERE sought=?", sought["id"])["n"] < MAX_HINTS:
            self.s.run("INSERT OR IGNORE INTO hints VALUES(?,?,?,?)", sought["id"], found["id"], why, self.clock())

    def _drop_unasked(self, cid: int):
        self.s.run("DELETE FROM matches WHERE state IN ('queued','withdrawn') AND (sought=? OR found=?)", cid, cid)
        self.s.run("DELETE FROM hints WHERE sought=? OR found=?", cid, cid)

    def _weigh(self, sought: dict, found: dict, a: dict, b: dict):
        """How alike two people are, by everything the two cases say today."""
        word = bool(sought["facts"].get("word")) and sought["facts"]["word"] == found["facts"].get("word") and bool(found["self_report"])
        r = compare(a, b, sought["facts"]["location"], found["facts"]["location"], same_contact(sought, found))
        if r:
            r = doubt(r, a, b, sought["text"], found["text"], len(sought["facts"]["people"]) == 1,
                      bool(found["self_report"]) and len(found["facts"]["people"]) == 1)
        if r and word:
            if r.level == "low" and not any("differ" in x for x in r.reasons):
                r.level = "medium"  # a first name alone is not enough, but a first name and the family word are
            r.reasons = [*r.reasons, "same family word"]
        return r

    def _recheck(self, case: dict):
        """A question already sent was built on old facts. Look again, so a late "yes" cannot connect what no longer fits."""
        for m in self.s.rows("SELECT * FROM matches WHERE state IN ('asked','approval') AND (sought=? OR found=?)", case["id"], case["id"]):
            sought, found = self.case(m["sought"]), self.case(m["found"])
            best = None
            if sought["facts"]["intent"] == "search" and found["facts"]["intent"] in FOUND:
                for a in sought["facts"]["people"]:
                    for b in found["facts"]["people"]:
                        if not (keys(a.get("name")) & keys(m["sought_person"].get("name")) and keys(b.get("name")) & keys(m["found_person"].get("name"))):
                            continue  # the question named one person: it cannot move to another
                        r = self._weigh(sought, found, a, b)
                        if r and r.level != "low" and (not best or r.score > best[0].score):
                            best = (r, a, b)
            if not best:
                self._state(m, "withdrawn", "new details do not fit")
                continue
            r, a, b = best
            if (a, b) != (m["sought_person"], m["found_person"]):  # who signed, signed something else
                self.s.run("UPDATE matches SET sought_person=?, found_person=?, level=?, score=?, reasons=?, approvals=? WHERE id=?",
                           a, b, r.level, r.score, r.reasons, [], m["id"])

    def _match(self, case: dict):
        if case["status"] != "open" or case["review"]:
            return
        intent = case["facts"]["intent"]
        if intent not in FOUND + ("search",):
            return
        mine = "sought" if intent == "search" else "found"
        wanted = self._keys(case)
        if not wanted:
            return
        marks = ",".join("?" * len(wanted))
        for other in self.s.rows(f"SELECT * FROM cases WHERE status='open' AND review IS NULL AND id<>? AND id IN "
                                 f"(SELECT case_id FROM names WHERE side=? AND key IN ({marks}))",
                                 case["id"], "found" if mine == "sought" else "sought", *wanted):
            sought, found = (case, other) if mine == "sought" else (other, case)
            if sought["sender"] == found["sender"]:
                continue
            if self.s.row("SELECT 1 x FROM blocks WHERE seeker=? AND found=?", _hash(sought["sender"]), _hash(found["sender"])):
                continue  # this person already said no to this address: never ask again
            faintly = None
            for a in sought["facts"]["people"]:
                best = None
                for b in found["facts"]["people"]:
                    r = self._weigh(sought, found, a, b)
                    if r and r.level != "low" and (not best or r.score > best[0].score):
                        best = (r, b)
                    near = near_places(sought, found)
                    faintly = faintly or (r is None or r.level == "low") and faint(r, a, b, sought["text"], found["text"], near) or None
                if not found["facts"]["people"]:
                    faintly = faintly or faint(None, a, None, sought["text"], found["text"], near_places(sought, found))
                if best:
                    r, b = best
                    self.s.run("INSERT OR IGNORE INTO matches(sought,found,sought_person,found_person,level,score,reasons,state,created,updated) "
                               "VALUES(?,?,?,?,?,?,?,'queued',?,?)", sought["id"], found["id"], a, b, r.level, r.score, r.reasons, self.clock(), self.clock())
            if faintly and not self.s.row("SELECT 1 x FROM matches WHERE sought=? AND found=?", sought["id"], found["id"]):
                self._hint(sought, found, faintly)
        touched = [r["found"] for r in self.s.rows("SELECT found FROM matches WHERE state='queued' AND (sought=? OR found=?) "
                                                   "GROUP BY found ORDER BY max(score) DESC", case["id"], case["id"])]
        for found_id in touched:  # only after every candidate is known, so the best ones go first
            self._advance(found_id)

    def _advance(self, found_id: int):
        """One question at a time per person, strongest candidate first."""
        found = self.case(found_id)
        if found["status"] != "open" or found["review"]:
            return
        self._by_word(found)
        queued = self.s.rows("SELECT * FROM matches WHERE found=? AND state='queued' ORDER BY score DESC, id", found_id)
        if not found["self_report"]:
            for m in queued:
                today = [x for x in self.s.rows("SELECT * FROM matches WHERE found=? AND state<>'queued' AND created>?", found_id, self.clock() - 86400)
                         if x["found_person"] == m["found_person"]]
                if self._its_turn(m) and len(today) < MAX_QUESTIONS:
                    self._state(m, "approval", "reported by someone else: a coordinator decides")
            return
        if self.s.row("SELECT 1 x FROM matches WHERE found=? AND state='asked'", found_id):
            return
        recent = self.s.row("SELECT count(*) n FROM outbox WHERE case_id=? AND key LIKE 'match:%:question' AND created>?",
                            found_id, self.clock() - 86400)["n"]
        if recent >= MAX_QUESTIONS:
            return  # someone in a shelter is not a help desk: the rest waits for tomorrow or a coordinator
        for m in queued:
            if self._its_turn(m):
                self._ask(m, found, proxy=False)
                return

    def _its_turn(self, m: dict) -> bool:
        """For each person someone looks for, ask the two best candidates at a time, not everybody with that name."""
        same = [x for x in self.s.rows("SELECT * FROM matches WHERE sought=? AND state NOT IN ('declined','rejected','withdrawn')", m["sought"])
                if x["sought_person"] == m["sought_person"]]
        if m["level"] != "high" and len(same) > 2:
            self._narrow(m)  # a common name and a vague description: ask the family, not every namesake
            return False
        busy = [x for x in same if x["state"] != "queued"
                and not (x["state"] == "asked" and self.clock() - x["updated"] > NO_ANSWER_AFTER)]  # silence does not hold the line
        return len(busy) < 2 and not any(x["state"] == "connected" or x["said_yes"] for x in busy)

    def _narrow(self, m: dict):
        case = self.case(m["sought"])
        self._say(case, f"{case['id']}:narrow:{len(case['text']) // 4000}", replies.narrow(case["facts"]["language"], m["sought_person"]))

    def _next_for(self, sought_id: int):
        """A refusal frees a turn for the next candidate."""
        for m in self.s.rows("SELECT * FROM matches WHERE sought=? AND state='queued' ORDER BY score DESC, id", sought_id):
            self._advance(m["found"])

    def _ask(self, m: dict, found: dict, proxy: bool, actor: str = "faro"):
        f, theirs = found["facts"], self.case(m["sought"])["facts"]
        seeker = theirs.get("reporter")
        shares = replies.shares(f["language"], proxy, f["intent"], f.get("location"), f.get("contact"))
        self.s.run("UPDATE matches SET proxy=? WHERE id=?", int(proxy), m["id"])
        self._state(m, "asked", "through the person who reported them" if proxy else f"{m['level']} confidence", actor)
        text = replies.ask_reporter(f["language"], m["id"], seeker, m["sought_person"], shares) if proxy else replies.question(
            f["language"], seeker, m["sought_person"], shares, bool(f.get("word")) and theirs.get("word") != f["word"])
        self._say(found, f"match:{m['id']}:question", text)

    @staticmethod
    def _minor(m: dict) -> bool:
        return any(p.get("age") is not None and p["age"] < ADULT for p in (m["sought_person"], m["found_person"]))

    def _state(self, m: dict, state: str, detail="", actor="faro"):
        self.s.run("UPDATE matches SET state=?, updated=? WHERE id=?", state, self.clock(), m["id"])
        self._audit(f"match {state}", m["found"], detail, actor)

    def _answer(self, m: dict, text: str, mail: dict):
        self.s.run("UPDATE cases SET message_id=?, updated=? WHERE id=?", mail["id"], self.clock(), m["found"])
        found = self.case(m["found"])
        lang = found["facts"]["language"]
        yes = is_yes(text, " ".join(x["name"] or "" for x in (m["found_person"], m["sought_person"]) if x))
        held = found["review"] or self.case(m["sought"])["review"]
        if m["state"] == "withdrawn":
            self._say(found, f"match:{m['id']}:withdrawn", replies.note(lang, "withdrawn"))
            return
        if is_no(text):
            self._state(m, "declined", actor="sender")
            if not m["proxy"]:
                self.s.run("INSERT OR IGNORE INTO blocks VALUES(?,?,?)", _hash(self.case(m["sought"])["sender"]), _hash(found["sender"]), self.clock())
            self._say(found, f"match:{m['id']}:declined", replies.note(lang, "declined"))
            self._next_for(m["sought"])
        elif yes and not self._minor(m) and not held:
            self._connect(m, confirmed=True, actor="sender", why="replied yes")
        else:
            why = ("a minor is involved" if self._minor(m) else "a case is under review") if yes else "the answer was not a plain yes"
            self.s.run("UPDATE cases SET text=text||char(10)||char(10)||? WHERE id=?", text, found["id"])
            self._state(m, "approval", why, "sender")
            self.s.run("UPDATE matches SET said_yes=? WHERE id=?", int(yes), m["id"])
            self._say(found, f"match:{m['id']}:review", replies.note(lang, "review"))
        self._advance(m["found"])

    def _connect(self, m: dict, confirmed: bool, actor: str, why: str = ""):
        found, sought = self.case(m["found"]), self.case(m["sought"])
        f, lang = found["facts"], sought["facts"]["language"]
        when = replies.date(lang, datetime.fromtimestamp(found["created"], timezone.utc))
        self._state(m, "connected", why, actor)
        self.s.run("UPDATE matches SET said_yes=? WHERE id=?", int(confirmed), m["id"])
        self._say(sought, f"match:{m['id']}:reunited", replies.reunited(
            lang, m["found_person"].get("name") or m["sought_person"]["name"], f["intent"], when,
            f.get("location") if confirmed else None, f.get("contact") if confirmed else None, confirmed, not found["self_report"], why == "knew the family word"))
        who = sought["facts"].get("reporter") or replies.say(f["language"], "seeker_unknown")
        self._say(found, f"match:{m['id']}:told", replies.note(f["language"], "told_word" if why == "knew the family word" else "told", who=who))
        if len(sought["facts"]["people"]) == 1:
            self.s.run("UPDATE cases SET status='reunited', updated=? WHERE id=?", self.clock(), sought["id"])

    # ------------------------------------------------------------------ people's rights over their data

    def _erase(self, c: dict, why: str):
        self.s.run("DELETE FROM matches WHERE sought=? OR found=?", c["id"], c["id"])
        self.s.run("DELETE FROM hints WHERE sought=? OR found=?", c["id"], c["id"])
        self.s.run("DELETE FROM outbox WHERE case_id=?", c["id"])
        self.s.run("DELETE FROM names WHERE case_id=?", c["id"])
        self.s.run("UPDATE cases SET sender='', text='', facts=?, status='erased', review=NULL, updated=? WHERE id=?",
                   Understanding().to_dict(), self.clock(), c["id"])
        self._audit("data erased", c["id"], why)

    def _hurt(self, case: dict, yes: bool, m: dict):
        """The answer to "is someone hurt, sick or trapped?"."""
        f = {**case["facts"], "doubt": False, "medical": case["facts"]["medical"] or yes}
        if yes and f["intent"] in ("offer", "other", "safe"):
            f["intent"] = "help"
        self.s.run("UPDATE cases SET facts=?, message_id=?, taken_by=CASE WHEN ? THEN NULL ELSE taken_by END, updated=? WHERE id=?", f, m["id"], yes, self.clock(), case["id"])
        self._audit("sender says someone is hurt" if yes else "sender says nobody is hurt", case["id"])
        if yes:
            case = self.case(case["id"])
            self._say(case, f"{case['id']}:receipt:{m['id']}", self._receipt(case, case["text"]))

    def _show_data(self, m: dict):
        """Only to the address that wrote it, and only if the email is really from there."""
        cases = self.s.rows("SELECT * FROM cases WHERE sender=? AND status<>'erased' AND trusted=1 ORDER BY id", m["from"]) if m["trusted"] else []
        if not cases:
            self._audit("asked for their data: nothing kept, or an unverified sender")
            return
        told = []
        for x in self.s.rows("SELECT m.* FROM matches m JOIN cases c ON c.id=m.found WHERE c.sender=? AND m.state='connected' ORDER BY m.id", m["from"]):
            f = self.case(x["sought"])["facts"]
            told.append(f.get("reporter") or replies.say(cases[-1]["facts"]["language"], "someone"))
        last = {**cases[-1], "message_id": m["id"]}
        self._audit("showed a person their own data", last["id"])
        self._say(last, f"{last['id']}:data:{m['id']}", replies.my_data(last["facts"]["language"], [c["facts"] for c in cases], told))

    def _erase_sender(self, m: dict):
        if not m["trusted"]:
            self._audit("erase request from an unverified sender")
            return
        cases = self.s.rows("SELECT * FROM cases WHERE sender=? AND status<>'erased'", m["from"])
        for c in cases:
            self._erase(c, "requested by sender")
        if cases:
            last = {**cases[-1], "message_id": m["id"]}
            self._say(last, f"{last['id']}:erased:{m['id']}", replies.note(cases[-1]["facts"]["language"], "erased"))

    # ------------------------------------------------------------------ coordinators

    def decide(self, match_id: int, action: str, actor: str) -> bool:
        with self.s.lock, self.s.db:
            m = self.s.row("SELECT * FROM matches WHERE id=?", match_id)
            if not m or m["state"] not in ("asked", "approval"):
                return False
            if action == "ask":
                found = self.case(m["found"])
                if m["state"] != "approval" or m["said_yes"] or found["self_report"] or not found["trusted"]:
                    return False
                self._ask(m, found, proxy=True, actor=actor)
            elif action == "approve":
                need = self.minor_approvals if self._minor(m) else 1
                signed = m["approvals"] + ([actor] if actor not in m["approvals"] else [])
                if len(signed) < need:
                    if actor in m["approvals"]:
                        return False
                    self.s.run("UPDATE matches SET approvals=? WHERE id=?", signed, m["id"])
                    self._audit("first of two approvals", m["found"], "a minor is involved", actor)
                    return True
                # Location travels only if the person said yes; a coordinator alone can confirm status, not whereabouts.
                self._connect(m, confirmed=bool(m["said_yes"]), actor=actor, why="approved by coordinator")
            elif action == "reject":
                self._state(m, "rejected", actor=actor)
                self._next_for(m["sought"])
            else:
                return False
            self._advance(m["found"])
            return True

    def correct(self, case_id: int, actor: str, intent: str | None = None, medical: bool | None = None, clear_review: bool = False) -> bool:
        with self.s.lock, self.s.db:
            c = self.case(case_id)
            if not c or c["status"] == "erased" or (intent and intent not in INTENTS):
                return False
            f = c["facts"]
            before = f["intent"]
            f["unsure"] = False
            if intent:
                f["intent"] = intent
                f["medical"] = f["medical"] or intent == "medical"
            if medical is not None:
                f["medical"], f["doubt"] = medical, False
            f["peril"] = guide.peril(c["text"], f["intent"])
            self.s.run("UPDATE cases SET facts=?, review=?, updated=? WHERE id=?", f, None if clear_review else c["review"], self.clock(), case_id)
            self._audit("corrected by coordinator", case_id, f"{before} to {f['intent']}, medical {f['medical']}", actor)
            self._drop_unasked(case_id)
            self._index(self.case(case_id))
            self._recheck(self.case(case_id))
            self._match(self.case(case_id))
            return True

    def take(self, case_id: int, actor: str) -> bool:
        """"I have it": the alarm stops and the others see who is on it. Again by the same person: let it go."""
        with self.s.lock, self.s.db:
            c = self.case(case_id)
            if not c or c["status"] == "erased" or c["taken_by"] not in (None, actor):
                return False
            mine = c["taken_by"] is None
            self.s.run("UPDATE cases SET taken_by=? WHERE id=?", actor if mine else None, case_id)
            self._audit("case taken" if mine else "case let go", case_id, "", actor)
            return True

    def reveal(self, case_id: int, actor: str) -> dict | None:
        """Contact details stay hidden until someone needs them, and every look is recorded."""
        with self.s.lock, self.s.db:
            c = self.case(case_id)
            if not c or c["status"] == "erased":
                return None
            self._audit("contact details opened", case_id, "", actor)
            return {"id": case_id, "email": c["sender"], "contact": c["facts"].get("contact")}

    def snapshot(self, places: bool = True) -> dict:
        now = self.clock()
        cases = self.s.rows("SELECT id,text,facts,status,review,created,self_report,taken_by FROM cases WHERE status<>'erased'")
        rank = {"medical": 0, "help": 3, "search": 4, "other": 5, "offer": 6, "safe": 7}
        for c in cases:
            f = c["facts"]
            c["peril"], f["word"] = f.get("peril"), bool(f.get("word"))  # the team knows there is a word, never which one
            c["priority"] = 9 if c["status"] != "open" else 0 if f["intent"] == "medical" else 1 if f["medical"] or c["peril"] else 2 if f.get("unsure") or f.get("doubt") or c["review"] else rank[f["intent"]]
            c["has_contact"], f["contact"] = bool(f.get("contact")), None
            c["text"] = hide(c["text"])
            c["count"] = len(f["people"])
            if c["count"] > 12:
                f["people"] = f["people"][:12]
            if not places:
                f["location"], c["text"] = None, ""
            c["marks"] = marks(c["text"], f)
        cases.sort(key=lambda c: (c["priority"], c["created"]))
        matches = self.s.rows("SELECT * FROM matches WHERE state NOT IN ('queued','withdrawn') ORDER BY updated DESC")
        for m in matches:
            m["late"] = m["state"] == "asked" and now - m["updated"] > NO_ANSWER_AFTER
            m["minor"] = self._minor(m)
            m["wants_family_told"] = bool(self.case(m["found"])["pre_ok"])
            m["need"] = self.minor_approvals if m["minor"] else 1
        n = lambda sql: self.s.row(sql)["n"]  # noqa: E731
        stats = {"people_safe": sum(c["count"] for c in cases if c["facts"]["intent"] == "safe" and not c["review"]),
                 "searching": sum(1 for c in cases if c["facts"]["intent"] == "search" and c["status"] == "open"),
                 "reunited": sum(1 for m in matches if m["state"] == "connected"),
                 "urgent": sum(1 for c in cases if c["priority"] <= 1)}
        hints = self.s.rows("SELECT h.* FROM hints h JOIN cases a ON a.id=h.sought AND a.status='open' AND a.review IS NULL JOIN cases b ON b.id=h.found AND b.status='open' AND b.review IS NULL "
                            "WHERE NOT EXISTS(SELECT 1 FROM matches m WHERE m.sought=h.sought AND m.found=h.found) ORDER BY h.created DESC LIMIT 30")
        hints = [{"sought": h["sought"], "found": h["found"], "reasons": h["reasons"]} for h in hints]
        return {"now": now, "hints": hints, "model": self.understand.name, "cases": cases, "matches": matches, "stats": stats,
                "queue": {"waiting": n("SELECT count(*) n FROM inbox WHERE status='new'"), "unsent": n("SELECT count(*) n FROM outbox WHERE status='new'"),
                          "failed": n("SELECT (SELECT count(*) FROM outbox WHERE status='failed')+(SELECT count(*) FROM inbox WHERE status='failed') n")},
                "audit": self.s.rows("SELECT * FROM audit ORDER BY id DESC LIMIT 60"), "audit_ok": self.s.verify_audit() is None}
