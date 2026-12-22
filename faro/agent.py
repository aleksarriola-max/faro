"""The agent: queue in, understanding, matching, consent, queue out."""
from __future__ import annotations

import logging
import re
import time
from datetime import datetime, timezone

from . import replies
from .match import compare
from .store import Store
from .understand import INTENTS, Understander, Understanding, by_rules, fold

log = logging.getLogger("faro.agent")

FOUND = ("safe", "help", "medical")
LIVE = ("queued", "asked", "approval")
ADULT = 18
NO_ANSWER_AFTER = 30 * 60
MAX_SEARCHES = 5
MAX_ATTEMPTS = 20

_ERASE = re.compile(r"^\W*(borrar|delete)\W*$")
_YES = re.compile(r"^\W*(si|yes|yep|claro|ok|okay|dale)\b")
_NO = re.compile(r"^\W*(no|nope)\b")
_FIRST_PERSON = re.compile(r"\b(soy|me llamo|mi nombre|estoy|toy|estamos|tamos|necesito|necesitamos|tengo|me |mi |i'?m|i am|this is|we|my|i need)\b")
_PRE_OK = re.compile(r"(?:pueden |puedes )?(?:avis(?:en|ar|a|enle|ale)|digan(?:le)?|dile) a (?:mi|mis)\b|(?:tell|let|notify) my\b")


def is_yes(text: str) -> bool:
    """Only a plain yes counts. 'Yes but don't say where I am' goes to a person."""
    t = fold(text)
    return bool(_YES.match(t)) and len(t.split()) <= 4 and not re.search(r"\b(no|pero|but|not|dont|don't)\b", t)


class Agent:
    def __init__(self, store: Store, understand: Understander, mail, clock=time.time, retention_days: int = 30):
        self.s, self.understand, self.mail, self.clock, self.retention = store, understand, mail, clock, retention_days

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
                self._process(r["mail"])
                done += 1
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
        self._purge()
        return done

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

    def _audit(self, action, case_id=None, detail="", actor="faro"):
        self.s.run("INSERT INTO audit(at,actor,action,case_id,detail) VALUES(?,?,?,?,?)", self.clock(), actor, action, case_id, detail)

    def _say(self, case: dict, key: str, text: str):
        if not case["trusted"]:
            return  # the sender address may be forged: never write to it automatically
        self.s.run("INSERT OR IGNORE INTO outbox(key,case_id,recipient,inbox_id,message_id,text,created) VALUES(?,?,?,?,?,?,?)",
                   key, case["id"], case["sender"], case["inbox_id"], case["message_id"], text, self.clock())

    # ------------------------------------------------------------------ incoming mail

    def _process(self, m: dict):
        text = (m.get("text") or "").strip()
        case = self.s.row("SELECT * FROM cases WHERE thread_id=? AND sender=? AND status<>'erased' ORDER BY id DESC", m["thread_id"], m["from"])
        if not m["trusted"]:
            case = None  # a forged address must not touch the real person's case: it opens its own, for review
        pending = self._pending(case, m["from"])
        answer = bool(pending) and m["trusted"] and (_YES.match(fold(text)) or _NO.match(fold(text)))
        erase = bool(_ERASE.match(fold(text)))
        stray = bool(case) and not answer and len(text.split()) <= 3 and bool(_YES.match(fold(text)) or _NO.match(fold(text)))
        skip = m.get("auto") or not text or answer or erase or stray
        u = None if skip else self.understand(text)  # slow call: outside the transaction

        with self.s.lock, self.s.db:
            if m.get("auto"):
                self._audit("ignored automatic reply")
            elif erase:
                self._erase_sender(m)
            elif answer:
                self._answer(pending, text, m)
            elif not text or stray:
                self._audit("nothing to act on", case["id"] if case else None)
            elif case:
                self._update(case, text, u, m)
            else:
                self._open(text, u, m)
            self.s.run("UPDATE inbox SET status='done', mail=? WHERE id=?", {}, m["id"])  # content now lives only in the case

    def _pending(self, case, sender):
        """The open question this sender may be answering, if there is exactly one."""
        found = self.s.rows("SELECT m.* FROM matches m JOIN cases c ON c.id=m.found WHERE m.state='asked' AND c.sender=?", sender)
        if case:
            here = [x for x in found if x["found"] == case["id"]]
            found = here or found
        return found[0] if len(found) == 1 else None

    def _open(self, text: str, u: Understanding, m: dict):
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
        first = bool(_FIRST_PERSON.search(t)) and not re.match(r"\W*(vi a|i saw)\b", t)
        cid = self.s.run(
            "INSERT INTO cases(sender,thread_id,inbox_id,message_id,text,facts,review,trusted,pre_ok,self_report,created,updated) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            m["from"], m["thread_id"], m["inbox_id"], m["id"], text, u.to_dict(), review, int(m["trusted"]),
            int(bool(_PRE_OK.search(t))), int(first), now, now)
        self._audit("case opened", cid, f"{u.intent}, read by {u.source}")
        case = self.case(cid)
        self._say(case, f"{cid}:receipt:{m['id']}", replies.receipt(case["facts"], self.missing(case)))
        self._match(case)

    def _update(self, case: dict, text: str, u: Understanding, m: dict):
        """A reply in the same thread corrects or completes the case."""
        old, people = case["facts"], case["facts"]["people"]
        short = by_rules(text)
        words = [w for w in re.findall(r"[^\W\d_]+", re.sub(r"(?i)\b(años|anos|years?|old|apellido|edad|last name|age|es|is|tiene|tengo|y|and)\b", " ", text))]
        age = re.search(r"\b(\d{1,3})\b", text)
        if len(text.split()) <= 6 and short.intent == "other" and len(people) == 1 and words:
            # "Torres, 14 años": an answer to the details we asked for
            name = people[0].get("name")
            given = " ".join(words).title()
            if not name:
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
                    people[i] = {k: p.get(k) if p.get(k) is not None else people[i].get(k) for k in ("name", "age")}
                else:
                    people.append(p)
            for k in ("location", "contact", "reporter"):
                old[k] = getattr(u, k) or old.get(k)
            old["medical"] = old["medical"] or u.medical
        case.update(message_id=m["id"], facts=old, trusted=int(case["trusted"] and m["trusted"]))
        self.s.run("UPDATE cases SET facts=?, message_id=?, text=text||char(10)||char(10)||?, trusted=?, updated=? WHERE id=?",
                   old, m["id"], text, case["trusted"], self.clock(), case["id"])
        self._audit("case updated by sender", case["id"])
        self._drop_unasked(case["id"])
        case = self.case(case["id"])
        self._say(case, f"{case['id']}:receipt:{m['id']}", replies.receipt(old, self.missing(case)))
        self._match(case)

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

    def _drop_unasked(self, cid: int):
        self.s.run("DELETE FROM matches WHERE state='queued' AND (sought=? OR found=?)", cid, cid)

    def _match(self, case: dict):
        if case["status"] != "open" or case["review"]:
            return
        intent = case["facts"]["intent"]
        if intent not in FOUND + ("search",):
            return
        for other in self.s.rows("SELECT * FROM cases WHERE status='open' AND review IS NULL AND id<>?", case["id"]):
            o = other["facts"]["intent"]
            if intent == "search" and o in FOUND:
                sought, found = case, other
            elif intent in FOUND and o == "search":
                sought, found = other, case
            else:
                continue
            if sought["sender"] == found["sender"] and sought["thread_id"] == found["thread_id"]:
                continue
            best = None
            for a in sought["facts"]["people"]:
                for b in found["facts"]["people"]:
                    r = compare(a, b, sought["facts"]["location"], found["facts"]["location"])
                    if r and r.level != "low" and (not best or r.score > best[0].score):
                        best = (r, a, b)
            if best:
                r, a, b = best
                self.s.run("INSERT OR IGNORE INTO matches(sought,found,sought_person,found_person,level,score,reasons,state,created,updated) "
                           "VALUES(?,?,?,?,?,?,?,'queued',?,?)", sought["id"], found["id"], a, b, r.level, r.score, r.reasons, self.clock(), self.clock())
                self._advance(found["id"])

    def _advance(self, found_id: int):
        """One question at a time per person, strongest candidate first."""
        if self.s.row("SELECT 1 FROM matches WHERE found=? AND state='asked'", found_id):
            return
        m = self.s.row("SELECT * FROM matches WHERE found=? AND state='queued' ORDER BY score DESC, id", found_id)
        if not m:
            return
        found, sought = self.case(m["found"]), self.case(m["sought"])
        if not found["self_report"]:
            self._state(m, "approval", "reported by someone else: a coordinator decides")
        elif m["level"] == "high" and found["pre_ok"] and not self._minor(m):
            self._connect(m, confirmed=True, actor="faro", why="consent was in the message")
        else:
            f = found["facts"]
            es = f["language"] == "es"
            shares = ["tu nombre y que escribiste" if es else "your name and that you wrote"]
            shares += [x for x in (f.get("location"), f.get("contact")) if x]
            self._state(m, "asked", f"{m['level']} confidence")
            self._say(found, f"match:{m['id']}:question", replies.question(f["language"], sought["facts"].get("reporter"), m["sought_person"], shares))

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
        if _NO.match(fold(text)):
            self._state(m, "declined", actor="sender")
            self._say(found, f"match:{m['id']}:declined", replies.note(lang, "declined"))
        elif is_yes(text) and not self._minor(m):
            self._connect(m, confirmed=True, actor="sender", why="replied yes")
        else:
            why = "a minor is involved" if is_yes(text) else f"answer needs a person: {text[:200]}"
            self._state(m, "approval", why, "sender")
            self.s.run("UPDATE matches SET said_yes=? WHERE id=?", int(is_yes(text)), m["id"])
            self._say(found, f"match:{m['id']}:review", replies.note(lang, "review"))
        self._advance(m["found"])

    def _connect(self, m: dict, confirmed: bool, actor: str, why: str = ""):
        found, sought = self.case(m["found"]), self.case(m["sought"])
        f, lang = found["facts"], sought["facts"]["language"]
        when = datetime.fromtimestamp(found["created"], timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        self._state(m, "connected", why, actor)
        self._say(sought, f"match:{m['id']}:reunited", replies.reunited(
            lang, m["found_person"].get("name") or m["sought_person"]["name"], f["intent"], when,
            f.get("location") if confirmed else None, f.get("contact") if confirmed else None, confirmed))
        who = sought["facts"].get("reporter") or ("la persona que te busca" if f["language"] == "es" else "the person looking for you")
        self._say(found, f"match:{m['id']}:told", replies.note(f["language"], "told", who=who))
        if len(sought["facts"]["people"]) == 1:
            self.s.run("UPDATE cases SET status='reunited', updated=? WHERE id=?", self.clock(), sought["id"])
            self.s.run("DELETE FROM matches WHERE sought=? AND state='queued'", sought["id"])

    # ------------------------------------------------------------------ people's rights over their data

    def _erase(self, c: dict, why: str):
        self.s.run("DELETE FROM matches WHERE sought=? OR found=?", c["id"], c["id"])
        self.s.run("DELETE FROM outbox WHERE case_id=?", c["id"])
        self.s.run("UPDATE audit SET detail='' WHERE case_id=?", c["id"])
        self.s.run("UPDATE cases SET sender='', text='', facts=?, status='erased', review=NULL, updated=? WHERE id=?",
                   Understanding().to_dict(), self.clock(), c["id"])
        self._audit("data erased", c["id"], why)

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
            if action == "approve":
                # Location travels only if the person said yes; a coordinator alone can confirm status, not whereabouts.
                self._connect(m, confirmed=bool(m["said_yes"]), actor=actor, why="approved by coordinator")
            elif action == "reject":
                self._state(m, "rejected", actor=actor)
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
            if intent:
                f["intent"] = intent
                f["medical"] = f["medical"] or intent == "medical"
            if medical is not None:
                f["medical"] = medical
            self.s.run("UPDATE cases SET facts=?, review=?, updated=? WHERE id=?", f, None if clear_review else c["review"], self.clock(), case_id)
            self._audit("corrected by coordinator", case_id, f"{before} to {f['intent']}, medical {f['medical']}", actor)
            self._drop_unasked(case_id)
            self._match(self.case(case_id))
            return True

    def snapshot(self) -> dict:
        now = self.clock()
        cases = self.s.rows("SELECT id,sender,text,facts,status,review,created FROM cases WHERE status<>'erased'")
        rank = {"medical": 0, "help": 2, "search": 3, "other": 4, "offer": 5, "safe": 6}
        for c in cases:
            f = c["facts"]
            c["priority"] = 9 if c["status"] != "open" else 0 if f["intent"] == "medical" else 1 if f["medical"] else rank[f["intent"]]
        cases.sort(key=lambda c: (c["priority"], c["created"]))
        matches = self.s.rows("SELECT * FROM matches WHERE state<>'queued' ORDER BY updated DESC")
        for m in matches:
            m["late"] = m["state"] == "asked" and now - m["updated"] > NO_ANSWER_AFTER
            m["minor"] = self._minor(m)
        q = self.s.row("SELECT (SELECT count(*) FROM inbox WHERE status='new') waiting, (SELECT count(*) FROM outbox WHERE status='new') unsent, "
                       "(SELECT count(*) FROM outbox WHERE status='failed')+(SELECT count(*) FROM inbox WHERE status='failed') failed")
        return {"now": now, "model": self.understand.name, "cases": cases, "matches": matches, "queue": q,
                "audit": self.s.rows("SELECT * FROM audit ORDER BY id DESC LIMIT 60")}
