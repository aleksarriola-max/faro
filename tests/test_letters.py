"""Real email for visitors: everyone alone with a made-up family, nothing answered twice, and never a promise that a test cannot keep."""
import json
import time

import pytest
from agentboxd import compute_signature
from fastapi.testclient import TestClient

from faro import letters, replies, web
from faro.understand import Understander

UNDERSTAND = Understander("", "", "")
SITE = "https://faro.example"


class Fake:
    """The part of Agentboxd that the test mailbox uses."""

    def __init__(self):
        self.mail, self.replies, self.hooks, self.made = [], {}, [], 0
        self.inboxes = self.webhooks = self.messages = self

    def create(self, **k):
        if "url" in k:
            self.hooks.append(k)
            return k
        self.made += 1
        return {"id": "ib_1", "address": "faro@box.test"}

    def list(self, inbox=None, **k):
        if inbox is None:
            return {"data": self.hooks}
        assert k["direction"] == "inbound"
        return {"data": self.mail[::-1], "next_cursor": None}

    def reply(self, inbox, message, text, idempotency_key):
        self.replies.setdefault(idempotency_key, []).append((message, text))

    def write(self, sender, text, at=None, **more):
        m = {"id": f"m{len(self.mail)}", "from": f"Someone <{sender}>", "text": text, "created_at": at or time.time() - 600 + len(self.mail), "labels": [], **more}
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
    assert c.get("/api/address").json() == {"address": "faro@box.test", "test": True}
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
