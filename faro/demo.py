"""A private sandbox per visitor: same agent, same rules, fictional people, mail that never leaves the page."""
from __future__ import annotations

import threading
import time

from .agent import Agent
from .mail import LocalMail
from .store import Store

SEED = [  # minutes ago, mailbox, text
    (190, "Nora", "Hola soy Nora Galdámez, 41 años, estoy bien en la biblioteca municipal"),
    (170, "Andrés", "Soy Andrés Molina, 32 años. Estoy a salvo en el estadio. Avisen a mi familia por favor"),
    (150, "Priya", "This is Priya Nair, 27 years old, I'm safe at the north school"),
    (120, "Lucas", "Busco a mi hermana Elena Robles, 38 años, estaba en la zona del puente. Soy Lucas Robles"),
    (95, "Marta", "necesitamos agua y cobijas en la iglesia San Pablo, somos 20. Soy Marta Ibáñez"),
    (80, "Owen", "I can take two families, we have space for them near the river. Owen Hale"),
    (40, "Teo", "Soy Teo Barrera, estoy atrapado en el edificio Central, no puedo abrir la puerta"),
]
ANSWERS = {"Nora", "Andrés", "Priya"}
LIMIT = 40
OPS = {"mail": "send", "correct": "correct", "take": "take", "decide": "decide"}


class Room:
    """Everything a visitor did is in `journal`, and the page keeps a copy. A server that has never seen this visitor
    (it slept, or another machine answered) plays the journal again and arrives at the same room."""

    def __init__(self, understander, start: float | None = None):
        self.now, self.start, self.events = None, start or time.time(), []
        self.mail = LocalMail()
        self.agent = Agent(Store(":memory:"), understander, self.mail, clock=lambda: self.now or time.time())
        self.lock = threading.Lock()
        self.letters: list[dict] = []
        self.threads: dict[str, str] = {}
        for ago, who, text in SEED:
            self.now = self.start - ago * 60
            self._send(who, text)
        self.now = None
        self.seeded = len(self.letters)

    def _send(self, who: str, text: str):
        n = len(self.letters) + 1
        self.letters.append({"who": who, "text": text, "at": self.agent.clock()})
        address = f"{who.lower()}@example.com"
        self.agent.receive({"id": f"m{n}", "thread_id": f"t-{address}", "inbox_id": "demo", "from": address, "text": text,
                            "trusted": True, "risky": False, "auto": False})
        before = len(self.mail.sent)
        self.agent.work()
        for m in self.mail.sent[before:]:
            m["at"] = self.agent.clock()

    @property
    def journal(self) -> dict:
        return {"start": self.start, "events": self.events}

    @classmethod
    def replay(cls, understander, journal: dict) -> "Room":
        now = time.time()
        r = cls(understander, min(now, max(now - 86400, float(journal["start"]))))
        for at, op, *args in journal["events"][:LIMIT * 3]:
            r.now = min(now, max(r.start, float(at)))
            if op in OPS:
                getattr(r, OPS[op])(*args)
        r.now = None
        return r

    def note(self, op: str, *args):
        self.events.append([self.agent.clock(), op, *args])

    def correct(self, cid: int, changes: dict) -> bool:
        self.note("correct", cid, changes)
        return self.agent.correct(int(cid), "coordinator", **{k: v for k, v in changes.items() if k in ("intent", "medical", "clear_review")})

    def take(self, cid: int) -> bool:
        self.note("take", cid)
        return self.agent.take(int(cid), "coordinator")

    def decide(self, mid: int, action: str) -> bool:
        self.note("decide", mid, action)
        ok = self.agent.decide(int(mid), action, "coordinator")
        self.agent.work()
        self.play()
        return ok

    def send(self, who: str, text: str) -> bool:
        who, text = str(who)[:40], str(text)[:2000]
        with self.lock:
            if len(self.letters) - self.seeded >= LIMIT:
                return False
            self.note("mail", who, text)
            self._send(who.strip(), text)
            self.play()
            return True

    def play(self):
        """The invented people answer for themselves, so a visitor can finish a search alone."""
        for m in self.agent.s.rows("SELECT m.id, m.said_yes, c.sender FROM matches m JOIN cases c ON c.id=m.found WHERE m.state='asked'"):
            who = m["sender"].split("@")[0].title()
            if who in ANSWERS:
                self._send(who, "sí")

    def state(self) -> dict:
        boxes: dict[str, list] = {}
        for x in self.letters:
            boxes.setdefault(x["who"].lower(), []).append({"from": "person", "who": x["who"], "text": x["text"], "at": x["at"]})
        for m in self.mail.sent:
            boxes.setdefault(m["to"].split("@")[0], []).append({"from": "faro", "text": m["text"], "at": m["at"]})
        for b in boxes.values():
            b.sort(key=lambda x: x["at"])
        return {**self.agent.snapshot(), "boxes": boxes, "journal": self.journal}
