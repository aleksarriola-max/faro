import json
import time

import pytest

from faro.agent import Agent, is_yes
from faro.mail import LocalMail, normalize
from faro.match import compare
from faro.store import Store
from faro.understand import Understander, by_rules, parse_model_output


class World:
    def __init__(self, path=":memory:", understand=None):
        self.t = 1_000_000.0
        self.mail = LocalMail()
        self.a = Agent(Store(str(path)), understand or Understander(), self.mail, clock=lambda: self.t)
        self.n = 0

    def write(self, who, text, thread=None, **kw):
        self.n += 1
        self.t += 1
        self.a.receive({"id": f"m{self.n}", "thread_id": thread or f"t-{who}", "inbox_id": "i", "from": f"{who}@x.com", "text": text,
                        "trusted": True, "risky": False, "auto": False, **kw})
        self.a.work()

    def to(self, who):
        return [m["text"] for m in self.mail.sent if m["to"] == f"{who}@x.com"]

    def match(self):
        ms = self.a.snapshot()["matches"]
        return ms[0] if ms else None


SEEK = "Busco a mi hermano Andrés Molina, 32 años. Soy Lucía Molina"
FOUND = "Soy Andrés Molina, 32 años, estoy bien en el estadio"


@pytest.fixture
def w():
    return World()


# --- the promise: nobody hears "alive" before the person agrees

def test_seeker_hears_nothing_until_yes(w):
    w.write("lucia", SEEK)
    w.write("andres", FOUND)
    assert len(w.to("lucia")) == 1 and "estadio" not in w.to("lucia")[0]
    assert "Lucía Molina busca a Andrés Molina" in w.to("andres")[-1]
    w.write("andres", "sí")
    assert "a salvo" in w.to("lucia")[-1] and "estadio" in w.to("lucia")[-1]


def test_order_of_arrival_does_not_matter(w):
    w.write("andres", FOUND)
    w.write("lucia", SEEK)
    w.write("andres", "SI")
    assert w.match()["state"] == "connected"


def test_no_means_total_silence(w):
    w.write("lucia", SEEK)
    w.write("andres", FOUND)
    before = w.to("lucia")
    w.write("andres", "No, por favor no")
    assert w.to("lucia") == before and w.match()["state"] == "declined"


def test_qualified_yes_goes_to_a_person_and_never_leaks_the_place(w):
    w.write("lucia", SEEK)
    w.write("andres", FOUND)
    w.write("andres", "sí pero no le digan dónde estoy")
    assert w.match()["state"] == "approval" and len(w.to("lucia")) == 1
    w.a.decide(w.match()["id"], "approve", "c@x.com")
    w.a.work()
    assert "estadio" not in w.to("lucia")[-1]


def test_minor_needs_consent_and_a_coordinator(w):
    w.write("rosa", "Busco a mi hijo Diego Torres, 14 años. Soy Rosa Torres")
    w.write("diego", "soy diego torres tengo 14 años estoy bien en el refugio de la escuela con mi tia. avisen a mi mama")
    w.write("diego", "si")
    assert w.match()["state"] == "approval" and len(w.to("rosa")) == 1
    w.a.decide(w.match()["id"], "approve", "c@x.com")
    w.a.work()
    assert "refugio de la escuela" in w.to("rosa")[-1]


def test_consent_up_front_still_gets_the_question(w):
    """Simulation showed that skipping it tells families about namesakes."""
    w.write("andres", FOUND + ". Avisen a mi familia")
    w.write("lucia", SEEK)
    assert w.match()["state"] == "asked" and w.match()["wants_family_told"] and len(w.to("lucia")) == 1


def test_third_party_sighting_goes_to_a_coordinator(w):
    w.write("lucia", SEEK)
    w.write("vecino", "Vi a Andrés Molina en el estadio, 32 años")
    assert w.match()["state"] == "approval" and len(w.to("lucia")) == 1


def test_coordinator_alone_can_confirm_status_but_not_whereabouts(w):
    w.write("lucia", SEEK)
    w.write("andres", FOUND)
    w.a.decide(w.match()["id"], "approve", "c@x.com")
    w.a.work()
    assert "Aún no nos ha dicho que sí" in w.to("lucia")[-1] and "estadio" not in w.to("lucia")[-1]


def test_first_name_alone_asks_for_details_then_matches(w):
    w.write("rosa", "Busco a mi hijo Diego Torres, 14 años. Soy Rosa Torres")
    w.write("diego", "soy diego estoy bien en el refugio")
    assert w.match() is None and "apellido" in w.to("diego")[0]
    w.write("diego", "torres, 14")
    assert w.match()["state"] == "asked" and w.match()["level"] == "high"


def test_family_can_say_it_is_someone_else(w):
    w.write("lucia", SEEK)
    w.write("andres", FOUND)
    w.write("andres", "si")
    w.write("lucia", "No es él")
    assert w.match()["state"] == "rejected" and "Sigo buscando" in w.to("lucia")[-1]
    w.write("andres2", FOUND)
    assert any(m["state"] == "asked" for m in w.a.snapshot()["matches"])


# --- abuse

def test_forged_sender_gets_no_mail_and_cannot_consent(w):
    w.write("lucia", SEEK)
    w.write("andres", FOUND)
    w.write("andres", "sí", trusted=False)
    assert w.match()["state"] == "asked" and len(w.to("lucia")) == 1
    w.write("otro", "Soy Otro Nombre, estoy bien", trusted=False)
    assert w.to("otro") == []


def test_mass_searching_is_stopped(w):
    for i, n in enumerate(["Ana Paz", "Eva Ruiz", "Luz Vega", "Sol Rey", "Mar Gil"]):
        w.write("x", f"Busco a {n}, 30 años", thread=f"q{i}")
    w.write("andres", FOUND)
    w.write("x", "Busco a Andrés Molina, 32 años", thread="q9")
    assert w.match() is None
    assert any(c["review"] for c in w.a.snapshot()["cases"])


def test_erase_removes_everything(w):
    w.write("lucia", SEEK)
    w.write("andres", FOUND)
    w.write("andres", "BORRAR")
    dump = json.dumps([w.a.s.rows(f"SELECT * FROM {t}") for t in ("inbox", "cases", "matches", "audit", "outbox")], ensure_ascii=False)
    assert "estadio" not in dump and w.match() is None
    assert "Ya borré" in w.to("andres")[-1]


def test_auto_replies_are_ignored(w):
    w.write("a", "Estoy fuera de la oficina", auto=True)
    assert w.mail.sent == []


# --- nothing is lost

def test_duplicate_delivery_is_answered_once(w):
    m = {"id": "same", "thread_id": "t", "inbox_id": "i", "from": "a@x.com", "text": FOUND, "trusted": True, "risky": False, "auto": False}
    assert w.a.receive(m) and not w.a.receive(m)
    w.a.work()
    w.a.work()
    assert len(w.mail.sent) == 1


def test_mail_outage_is_retried(w):
    real, w.mail.reply = w.mail.reply, lambda *a: (_ for _ in ()).throw(ConnectionError())
    w.write("andres", FOUND)
    assert w.a.snapshot()["queue"]["unsent"] == 1
    w.mail.reply = real
    w.t += 3600
    w.a.work()
    assert len(w.to("andres")) == 1


def test_restart_keeps_the_queue(tmp_path):
    one = World(tmp_path / "f.db")
    one.a.receive({"id": "z", "thread_id": "t", "inbox_id": "i", "from": "a@x.com", "text": FOUND, "trusted": True, "risky": False, "auto": False})
    two = World(tmp_path / "f.db")
    two.t += 10
    two.a.work()
    assert len(two.mail.sent) == 1


def test_model_down_falls_back_to_rules():
    u = Understander("http://127.0.0.1:9", "m", timeout=0.2)("mi abuela necesita insulina")
    assert u.intent == "medical" and "unavailable" in u.source


def test_model_cannot_lower_a_medical_signal(monkeypatch):
    u = Understander("http://x", "m")
    monkeypatch.setattr(u, "ask_model", lambda t: parse_model_output('{"intent":"help","medical":false}', t))
    assert u("se acabó la insulina de mi mamá").medical


def test_invented_names_are_dropped():
    u = parse_model_output('{"intent":"safe","people":[{"name":"Diego Torres","age":14}],"location":"hospital"}', "soy diego estoy bien")
    assert u.people == [] and u.location is None


# --- matching

@pytest.mark.parametrize("a,b,level", [
    (("Víctor Gonzales", 40), ("bictor gonzalez", 41), "high"),
    (("Pepe Ramírez", 50), ("José Ramirez", 50), "high"),
    (("Mario López", 30), ("María López", 30), None),
    (("Diego Torres", 14), ("Diego Rivas", 14), None),
    (("Diego Torres", 14), ("Diego Torres", 40), "low"),
    (("Diego", 14), ("Diego Torres", 14), "low"),
    (("Ana María López", 30), ("Ana María Pérez", 30), None),
    (("Luis Pérez", 40), ("José Luis Pérez Gómez", 40), "medium"),
    (("Rosa López Pérez", 50), ("Rosa López Ruiz", 50), "medium"),
    (("Diego Torres", 14), ("Torres Diego", 14), "high"),
    (("Diego", None), ("Diego", None), "low"),
])
def test_match_levels(a, b, level):
    m = compare({"name": a[0], "age": a[1]}, {"name": b[0], "age": b[1]})
    assert (m.level if m else None) == level


def test_yes():
    assert is_yes("Sí") and is_yes("yes please") and not is_yes("sí pero no digan dónde") and not is_yes("siempre")


def test_medical_first(w):
    w.write("a", "necesitamos agua en la escuela")
    w.write("b", "mi abuela necesita insulina no tenemos desde ayer")
    assert w.a.snapshot()["cases"][0]["facts"]["intent"] == "medical"


def test_a_death_is_never_passed_on(w):
    w.write("lucia", SEEK)
    w.write("vecino", "Encontramos a Andrés Molina, 32 años, sin vida en el estadio")
    assert w.match() is None and len(w.to("lucia")) == 1
    assert "Andrés" not in w.to("vecino")[0]
    assert "death" in w.a.snapshot()["cases"][0]["review"]


@pytest.mark.parametrize("text,dead", [
    ("my phone is dead but I am ok", False), ("se me murió el celular, estoy bien", False), ("estoy muerto de miedo", False),
    ("the elevator is dead", False), ("he died this morning", True), ("mi abuelo falleció ayer", True)])
def test_death_wording(text, dead):
    from faro.understand import death_signal
    assert death_signal(text) == dead


def test_refused_seeker_cannot_ask_again_from_the_same_address(w):
    w.write("ex", "Busco a mi esposa Andrea Solís, 29 años. Soy Marcos Peña")
    w.write("andrea", "Soy Andrea Solís, 29 años, estoy a salvo en el albergue Santa Ana")
    w.write("andrea", "no")
    asked = len(w.to("andrea"))
    w.write("ex", "Busco a Andrea Solís, 29 años. Soy Marcos Peña", thread="another")
    assert len(w.to("andrea")) == asked and "Santa Ana" not in " ".join(w.to("ex"))


def test_seeker_closes_the_search(w):
    w.write("lucia", SEEK)
    w.write("lucia", "Ya lo encontré, gracias a todos por la ayuda")
    w.write("andres", FOUND)
    assert w.match() is None and "Ya no busco más" in w.to("lucia")[-1]


@pytest.mark.parametrize("text,n", [
    ("Refugio Norte\n1. Escobar, Ramón, 71\n2. Fuentes, Delia, 40\n3. Pinto, Hugo, 12", 3),
    ("nombre;apellido;edad\nAna;Paz;30\nLuis;Vega;41\nEva;Rey;8\nSol;Mar;", 4),
    ("People here:\n- John Carter (45)\n- Mary Shaw 38\n- Tim Reed", 3),
    ("hola\nestoy bien\nno se preocupen", 0),
    ("Busco a mi hermano\nse llama Luis\nLuis Paz", 0)])
def test_lists(text, n):
    from faro.roster import read_list
    u = read_list(text)
    assert (len(u.people) if u else 0) == n


# --- http

def test_webhook_signature_and_sandbox(monkeypatch, tmp_path):
    from agentboxd import compute_signature
    from fastapi.testclient import TestClient

    from faro import web
    from faro.mail import AgentboxdMail
    for k, v in {"AGENTBOXD_API_KEY": "k", "AGENTBOXD_INBOX_ID": "in1", "AGENTBOXD_WEBHOOK_SECRET": "s", "FARO_DB": str(tmp_path / "l.db")}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(AgentboxdMail, "missed", lambda self, known: [])
    sent = []
    monkeypatch.setattr(AgentboxdMail, "reply", lambda self, *a: sent.append(a))
    body = json.dumps({"type": "message.received", "data": {"inbox": {"id": "in1"}, "thread_id": "t1", "message": {
        "id": "msg1", "from": "Ana <ana@x.com>", "extracted_text": "Soy Ana Ruiz, estoy bien", "labels": []}}}).encode()
    ts = str(int(time.time()))
    with TestClient(web.app, base_url="https://t") as c:
        assert c.post("/hooks/agentboxd", content=body).status_code == 401
        h = {"X-Mailroom-Timestamp": ts, "X-Mailroom-Signature": compute_signature(ts, body, "s")}
        assert c.post("/hooks/agentboxd", content=body, headers=h).status_code == 204
        for _ in range(50):
            if sent:
                break
            time.sleep(0.1)
        assert sent and sent[0][1] == "msg1"
        assert c.get("/api/live/state").status_code == 401
        s = c.post("/api/demo/mail", json={"sender": "Judge", "text": "Looking for my friend Andrés Molina, 32. This is Sam Lee"}).json()
        assert any("Andrés Molina wrote that they are safe" in m["text"] for m in s["boxes"]["judge"])
        assert "ana@x.com" not in json.dumps(s)


def test_withheld_mail_waits():
    assert normalize({"id": "1", "from": "a@x.com", "screening": {"state": "pending"}}, "i") is None


def test_one_minute_as_the_found_person():
    """The first screen: the same search twice, two answers. Its texts are read from the page itself."""
    import json
    import re
    from pathlib import Path

    from fastapi.testclient import TestClient

    from faro.web import app
    js = (Path(__file__).parent.parent / "faro/static/you.js").read_text()
    pick = lambda key: [json.loads(x) for x in re.findall(rf'\b{key}: ("(?:[^"\\]|\\.)*")', js)]  # noqa: E731
    people = zip(pick("me"), pick("seeker"), pick("full"), pick("search"), pick("write"), pick("yes")[::4], pick("no")[::4], pick("part")[::4], ("north school", "escuela Norte", "escola Norte", "école Nord"))
    n = 0
    for me, seeker, full, search, write, yes, no, part, place in people:
        for answer, told in ((yes, True), (no, False), (part, False)):
            c = TestClient(app, base_url="https://testserver")
            assert c.get("/").status_code == c.get("/you.js").status_code == c.get("/you.css").status_code == 200
            c.post("/api/demo/reset")
            c.post("/api/demo/mail", json={"sender": seeker, "text": search})
            s = c.post("/api/demo/mail", json={"sender": me, "text": write}).json()
            inbox = lambda s, who: [m["text"] for m in s["boxes"][who.lower()] if m["from"] == "faro"]  # noqa: E731
            assert any(full in m for m in inbox(s, me))
            before = len(inbox(s, seeker))
            s = c.post("/api/demo/mail", json={"sender": me, "text": answer}).json()
            news = " ".join(inbox(s, seeker)[before:])
            assert (place in news) == told and (told or news == ""), (answer, news)
            n += 1
    assert n == 12
