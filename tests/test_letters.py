"""Real email for visitors: everyone alone with a made-up family, nothing answered twice, and never a promise that a test cannot keep."""
import json
import time
from types import SimpleNamespace

import pytest
from agentboxd import compute_signature
from fastapi.testclient import TestClient

from faro import letters, lost, replies, web
from faro.understand import Understander

UNDERSTAND = Understander("", "", "")
SITE = "https://faro.example"


class Fake:
    """The part of Agentboxd that the test mailbox uses."""

    def __init__(self):
        self.mail, self.replies, self.hooks, self.made, self.held, self.out = [], {}, [], 0, {}, []
        self.inboxes = self.webhooks = self.messages = self
        self.drafts = SimpleNamespace(create=self.hold, list=self.holding, send=self.release, delete=lambda box, i: self.held.pop(i))

    def create(self, **k):
        if "url" in k:
            self.hooks.append(k)
            return k
        self.made += 1
        return {"id": "ib_1", "address": "faro@box.test"}

    def list(self, inbox=None, **k):
        if inbox is None:
            return {"data": self.hooks}
        return {"data": (self.mail if k["direction"] == "inbound" else self.out)[::-1], "next_cursor": None}

    def reply(self, inbox, message, text, idempotency_key):
        if idempotency_key not in self.replies:
            self._leave(message, text)
        self.replies.setdefault(idempotency_key, []).append((message, text))

    def _leave(self, message, text):
        to = next(m for m in self.mail if m["id"] == message)
        self.out.append({"id": f"o{len(self.out)}", "to": [to["from"]], "subject": "Re: " + to["subject"], "text": text, "status": "sent", "created_at": time.time()})

    def hold(self, inbox, reply_to_message_id, text, metadata, idempotency_key):
        self.held.setdefault(idempotency_key, {"id": idempotency_key, "status": "draft", "text": text, "metadata": metadata, "to": reply_to_message_id})

    def holding(self, inbox, status, limit):
        return {"data": [d for d in self.held.values() if d["status"] == status]}

    def release(self, inbox, i, idempotency_key):
        d = self.held[i]
        assert d["status"] == "draft"
        d.update(status="sent", sent_at=time.time())
        self._leave(d["to"], d["text"])

    def write(self, sender, text, at=None, **more):
        m = {"id": f"m{len(self.mail)}", "from": f"Someone <{sender}>", "subject": "hello", "text": text, "created_at": at or time.time() - 600 + len(self.mail), "labels": [], **more}
        self.mail.append(m)
        return m


@pytest.fixture
def box():
    fake = Fake()
    return fake, letters.Letters("key", SITE, UNDERSTAND, client=fake)


def get(box, sender, text, **more):
    fake, post = box
    m = fake.write(sender, text, **more)
    what = post.receive(m, "ib_1")
    return what, next((t[0][1] for k, t in fake.replies.items() if k.endswith(m["id"])), "")


def test_a_safe_person_is_asked_and_a_yes_travels(box):
    what, question = get(box, "judge@mail.test", "I'm Kate Miller, 29, I'm safe at the library")
    assert what == "answered" and question.startswith("Joe Miller is looking for Kate Miller") and "Reply YES or NO" in question and "- Place: the library" in question
    _, done = get(box, "judge@mail.test", "YES")
    assert done.startswith("Done. I told Joe Miller.") and "> Where they are: the library" in done


def test_a_no_tells_nothing(box):
    get(box, "juez@mail.test", "Soy Marta Ruiz, 40 años, estoy bien en la escuela")
    _, done = get(box, "juez@mail.test", "NO")
    assert "Bruno Ruiz no recibió nada sobre ti." in done and ">" not in done


def test_someone_who_looks_gets_the_news_only_after_a_yes(box):
    _, news = get(box, "a@mail.test", "I'm looking for my sister Rose Baker, 39. I'm Ellen Baker")
    assert news.startswith("In the test, Rose Baker said yes:") and "the north school" in news and "I keep looking. I will write" not in news


def test_a_child_is_not_given_without_a_team(box):
    _, news = get(box, "a@mail.test", "I'm looking for my son Tom Baker, 9. I'm Ellen Baker")
    assert "the north school" not in news and "This is a child" in news


@pytest.mark.parametrize("text", ["help, my dad can't breathe, 12 Oak Street", "estamos atrapados en el techo, calle Roble 12", "mi papá murió en el derrumbe"])
def test_a_real_emergency_is_told_first_that_nobody_reads(box, text):
    _, said = get(box, "a@mail.test", text)
    assert said.startswith(("THIS IS A TEST: no team", "ESTO ES UNA PRUEBA: ningún equipo"))
    assert not any(replies.say(x, k) in said for x in ("es", "en") for k in ("then_medical", "then_help"))


def test_every_answer_says_it_is_a_test_and_where_to_call(box):
    for text in ("hello", "I'm Kate Miller, 29, I'm safe", "DELETE", "MY DATA", "YES"):
        _, said = get(box, "b@mail.test", text)
        assert "THIS IS A TEST" in said and "call emergency services" in said, text
        assert "I erased your data" not in said


def test_visitors_never_meet(box):
    get(box, "one@mail.test", "I'm Kate Miller, 29, I'm safe at the library")
    _, said = get(box, "two@mail.test", "I'm looking for Kate Miller, 29. I'm Paul Reed")
    assert "library" not in said and "north school" in said
    _, said = get(box, "ne@mail.test", "YES")  # part of another address
    assert "Joe Miller" not in said


def test_the_same_email_twice_has_one_key(box):
    fake, post = box
    m = fake.write("a@mail.test", "I'm Kate Miller, 29, I'm safe")
    post.receive(m, "ib_1")
    post.receive(m, "ib_1")
    assert len(fake.replies) == 1 and len({t for _, t in next(iter(fake.replies.values()))}) == 1


def test_robots_forgeries_and_floods_get_no_answer(box):
    fake, _ = box
    for sender, more in (("a@mail.test", {"labels": ["spf-fail"]}), ("a@mail.test", {"labels": ["ai:injection-risk"]}), ("a@mail.test", {"auto_reply": True}), ("no-reply@shop.test", {}), ("faro@box.test", {})):
        assert get(box, sender, "I'm Kate Miller, 29, I'm safe", **more)[0].startswith("no answer")
    assert not fake.replies
    out = [get(box, "c@mail.test", "hello")[0] for _ in range(letters.A_DAY + 1)]
    assert out[-2:] == ["answered", "no answer: too many today"]


def test_mail_of_another_inbox_is_left_alone(box):
    fake, post = box
    assert post.receive(fake.write("a@mail.test", "hello"), "ib_other") == "another inbox" and not fake.replies


def test_the_mailbox_is_made_once(box):
    fake, post = box
    post.ready()
    letters.Letters("key", SITE, UNDERSTAND, client=fake).ready()  # another server wakes up
    assert len(fake.hooks) == 1 and fake.hooks[0]["url"] == SITE + "/hooks/letters" and fake.hooks[0]["secret"] == post.secret and "key" != post.secret


def test_the_door(box, monkeypatch):
    fake, post = box
    c = TestClient(web.app)
    assert c.post("/hooks/letters", content=b"{}").status_code == 503 and c.get("/api/address").json() == {"address": "", "test": False}
    monkeypatch.setattr(web, "live", None)
    monkeypatch.setattr(web, "test_mail", post)
    assert c.get("/api/address").json() == {"address": "faro@box.test", "test": True, "signin": False}
    body = json.dumps({"type": "message.received", "data": {"inbox": {"id": "ib_1"}, "thread_id": "t", "message": fake.write("a@mail.test", "I'm Kate Miller, 29, I'm safe")}}).encode()
    assert c.post("/hooks/letters", content=body).status_code == 401 and not fake.replies
    at = str(int(time.time()))
    sign = compute_signature(at, body, post.secret)
    assert c.post("/hooks/letters", content=body, headers={"X-Mailroom-Timestamp": at, "X-Mailroom-Signature": sign}).status_code == 204 and len(fake.replies) == 1


def test_only_with_a_key_and_on_the_public_site(monkeypatch):
    for k in ("AGENTBOXD_API_KEY", "AGENTBOXD_INBOX_ID", "FARO_URL", "VERCEL_ENV", "VERCEL_PROJECT_PRODUCTION_URL"):
        monkeypatch.delenv(k, raising=False)
    assert letters.from_env(UNDERSTAND) is None
    monkeypatch.setenv("AGENTBOXD_API_KEY", "x")
    monkeypatch.setenv("VERCEL_PROJECT_PRODUCTION_URL", "faro.example")
    monkeypatch.setenv("VERCEL_ENV", "preview")
    assert letters.from_env(UNDERSTAND) is None  # a preview must not take the mail of the real site
    monkeypatch.setenv("VERCEL_ENV", "production")
    assert letters.from_env(UNDERSTAND).site == SITE


def test_a_name_that_answers_who_is_looking(box):
    for answer in ("Soy Ana Pérez", "Ana Pérez"):
        said = letters.answer(UNDERSTAND, [{"id": f"x{i}", "from": "a@mail.test", "text": t, "at": 1.79e9 + i} for i, t in enumerate(("Busco a mi hermano Luis Pérez, 30 años", answer))])
        assert "tu nombre" not in said and "Persona: Luis Pérez, 30 años" in said


# ---------------------------------------------------------------- rooms: a code in the subject

SOLO, DUO = "S23456789A", "D23456789A"


def told(fake, sender):
    return [m["text"] for m in fake.out if sender in m["to"][0]]


def test_two_real_people_find_each_other(box):
    fake, post = box
    sub = {"subject": f"I'm OK (FARO-{DUO})"}
    get(box, "kate@a.test", "I'm Kate Miller, 29. I'm safe at the north school.", **sub)
    assert "looking for" not in told(fake, "kate@a.test")[0]  # nobody is invented here
    get(box, "joe@b.test", "I'm looking for Kate Miller, 29. I'm Joe Miller.", **sub)
    assert told(fake, "kate@a.test")[-1].startswith("Joe Miller is looking for Kate Miller") and "north school" not in told(fake, "joe@b.test")[-1]
    get(box, "kate@a.test", "YES", subject=f"Re: I'm OK (FARO-{DUO})")
    assert "Where they are: the north school" in told(fake, "joe@b.test")[-1] and told(fake, "kate@a.test")[-1].startswith("Done. I told Joe Miller.")
    get(box, "third@c.test", "I'm looking for Kate Miller, 29. I'm Paul Reed", **sub)  # the room is full
    assert "A3" not in post.view(DUO)["lines"] and all(x["who"] <= 2 for x in post.view(DUO)["lines"]) and len(told(fake, "kate@a.test")) == 3


def test_a_child_waits_for_a_signature(box):
    fake, post = box
    sub = {"subject": f"my son (FARO-{SOLO})"}
    _, said = get(box, "ellen@a.test", "I'm looking for my son Tom Baker, 9. I'm Ellen Baker.", **sub)
    assert "One signature is missing" in said and "north school" not in said
    v = post.view(SOLO)
    assert len(v["held"]) == 1 and "Where they are: the north school" in v["held"][0] and len(v["lines"]) == 2
    assert post.sign(SOLO) and not post.sign(SOLO)  # once
    assert "Where they are: the north school" in told(fake, "ellen@a.test")[-1] and len(fake.out) == 2 and not post.view(SOLO)["held"]
    _, said = get(box, "ellen@a.test", "thank you", **sub)  # the signature is part of the story now: nothing is held again
    assert "signature is missing" not in said and not post.view(SOLO)["held"]


@pytest.mark.parametrize("word", ["DELETE", "NO", "that is not my son, stop"])
def test_a_new_letter_takes_back_what_was_waiting(box, word):
    fake, post = box
    sub = {"subject": f"x (FARO-{SOLO})"}
    get(box, "tom@a.test", "I'm Tom Baker, 9, I'm safe at the library", **sub)
    get(box, "tom@a.test", "YES", **sub)
    old = post.view(SOLO)["held"]
    assert old and "the library" in old[0]
    fake.write("tom@a.test", word, **sub)
    assert not post.sign(SOLO)  # it arrived, even if FARO has not read it yet
    post.receive(fake.mail[-1], "ib_1")
    if word == "DELETE":
        assert not fake.held and not post.sign(SOLO)


def test_an_edited_email_cannot_be_signed(box):
    fake, post = box
    get(box, "ellen@a.test", "I'm looking for my son Tom Baker, 9. I'm Ellen Baker.", subject=f"x (FARO-{SOLO})")
    next(iter(fake.held.values()))["text"] += " Come alone to the bridge."
    assert not post.sign(SOLO) and len(fake.out) == 1


def test_rooms_and_visitors_alone_do_not_mix(box):
    fake, post = box
    get(box, "a@a.test", "I'm Kate Miller, 29. I'm safe at the north school.", subject=f"x (FARO-{SOLO})")
    assert not post.history("a@a.test") and post.view("S99999999Z") == {"lines": [], "held": []}
    get(box, "a@a.test", "YES")  # without the code: another conversation
    assert "Done" not in told(fake, "a@a.test")[-1]


def test_the_same_delivery_twice_holds_one_email(box):
    fake, post = box
    m = fake.write("ellen@a.test", "I'm looking for my son Tom Baker, 9. I'm Ellen Baker.", subject=f"x (FARO-{SOLO})")
    post.receive(m, "ib_1")
    post.receive(m, "ib_1")
    assert len(fake.held) == 1 and len(fake.out) == 1


def test_the_page_of_a_room(box, monkeypatch):
    fake, post = box
    monkeypatch.setattr(web, "live", None)
    monkeypatch.setattr(web, "test_mail", post)
    monkeypatch.setattr(web, "OIDC", True)
    c, h = TestClient(web.app, base_url="https://testserver"), {"X-Faro": "1"}
    assert c.get("/api/letters").json() == {"code": ""}
    assert c.post("/api/letters/start", json={"kind": "child"}).status_code == 403  # another site cannot do it
    v = c.post("/api/letters/start?lang=en", json={"kind": "child"}, headers=h).json()
    assert letters.CODE.search(f"FARO-{v['code']}") and v["code"] in v["links"][0]["href"] and v["links"][0]["href"].startswith("mailto:faro@box.test?")
    assert c.get("/api/letters/qr/0.svg").headers["content-type"].startswith("image/svg") and c.get("/api/letters/qr/1.svg").status_code == 404
    get(box, "ellen@a.test", v["links"][0]["text"], subject=f"x (FARO-{v['code']})")
    assert len(c.get("/api/letters").json()["held"]) == 1
    assert c.post("/api/letters/sign", json={}, headers=h).status_code == 401 and len(fake.out) == 1  # nobody signed in
    other = TestClient(web.app, base_url="https://testserver")
    assert other.get("/api/letters").json() == {"code": ""} and other.post("/api/letters/sign", json={}, headers=h).status_code == 404


def test_what_the_page_proposes_is_understood():
    for lang, kinds in letters.SAMPLES.items():
        for kind, mails in kinds.items():
            room = [{"id": f"x{i}", "from": f"{i}@a.test", "text": t, "at": 1.79e9 + i} for i, (_, t) in enumerate(mails)]
            out = letters.play(UNDERSTAND, room, duo=kind == "duo", desk=True) if kind != "lost" else lost.play(UNDERSTAND, room)
            assert out["wait"] is (kind == "child") and (kind == "lost" or len(out["mail"]) == len(mails)), (lang, kind)


def test_a_lost_child_by_real_email(box):
    fake, post = box
    code = "P23456789A"
    sub = {"subject": f"x (FARO-{code})"}
    (_, found), (_, looking) = letters.SAMPLES["en"]["lost"]
    get(box, "man@a.test", found, **sub)
    get(box, "mom@b.test", looking, **sub)
    v = post.view(code)
    assert "Felipe" in v["board"][0]["text"] and not v["held"] and "north" not in " ".join(told(fake, "mom@b.test"))
    get(box, "mom@b.test", "a red shirt", **sub)
    v = post.view(code)
    assert len(v["held"]) == 2 and all(c["ok"] for c in v["checks"]) and "north" not in " ".join(told(fake, "mom@b.test"))
    assert post.sign(code) and "north entrance" in told(fake, "mom@b.test")[-1] and "Daniela is coming" in told(fake, "man@a.test")[-1]
    get(box, "mom@b.test", "TOGETHER", **sub)
    assert post.view(code)["board"] == [] and "together" in told(fake, "man@a.test")[-1]
    assert all("THIS IS A TEST" in m["text"] for m in fake.out)
