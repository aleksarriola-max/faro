"""The reader, the skeptic, the alarm and the checks borrowed from our other projects."""
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

from faro import replies, semantic, skeptic
from faro.evidence import marks
from faro.match import Match, compare
from faro.understand import Understander, medical_signal, parse_model_output, problem, read_offline
from test_faro import FOUND, SEEK, World

ROOT = Path(__file__).parent.parent
needs_model = pytest.mark.skipif(not semantic.ready(), reason="language model not downloaded")


def load(path):
    spec = importlib.util.spec_from_file_location(Path(path).stem, ROOT / path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# --- the reader

@needs_model
def test_hard_cases_from_the_playbook():
    fill = {"l": "la escuela Norte", "p": "Darío Pineda", "p2": "Ema Ruiz", "q": "mi abuela", "r": "Inés Lara", "a": "40", "k": "12", "c": "555-0101"}
    good = total = 0
    missed = []
    for _, intent, risk, es, en in load("data/playbook.py").PLAYBOOK:
        for line in (es + "|" + en).split("|"):
            u = read_offline(re.sub(r"\{(\w+)\}", lambda m: fill[m.group(1)], line))
            good, total = good + (u.intent == intent), total + 1
            if risk and not u.medical:
                missed.append(line)
    assert good / total >= 0.85, f"{good}/{total}"
    assert len(missed) <= 5, missed


def test_small_reader_takes_over_without_the_language_model(monkeypatch):
    monkeypatch.setattr(semantic, "_state", {})
    monkeypatch.setenv("FARO_E5_DIR", "/none")
    u = read_offline("soy diego torres tengo 14 años estoy bien en el refugio de la escuela")
    assert u.source == "built-in reader" and u.intent == "safe" and u.people == [{"name": "Diego Torres", "age": 14}]
    assert Understander().name == "built-in reader"


def test_a_small_machine_does_not_load_the_big_reader(tmp_path):
    f = tmp_path / "memory.max"
    for value, ok in (("536870912", False), ("2147483648", True), ("max", True)):
        f.write_text(value + "\n")
        assert semantic.roomy(f) == ok
    assert semantic.roomy(tmp_path / "missing")


@pytest.mark.parametrize("text,risk", [("nadie herido, estamos en la escuela", False), ("no estoy lastimado ni enfermo", False), ("no one is sick or hurt here", False),
                                       ("no hay doctor y mi hijo tiene fiebre", True), ("sin insulina desde ayer", True), ("not breathing well", True)])
def test_a_denied_injury_is_not_an_injury(text, risk):
    assert medical_signal(text) == risk


def test_age_must_stand_alone():
    say = lambda age: json.dumps({"intent": "search", "people": [{"name": "Diego", "age": age}]})  # noqa: E731
    assert parse_model_output(say(14), "busco a Diego, 14").people[0]["age"] == 14
    assert parse_model_output(say(4), "busco a Diego, 14").people[0]["age"] is None


def test_the_model_gets_one_second_chance_with_the_reason(monkeypatch):
    asked = []

    def answer(self, text, again=None):
        asked.append(again)
        return json.dumps({"intent": "search", "people": [{"name": "Diego Torres" if again else "Diego Pérez", "age": None}]})
    monkeypatch.setattr(Understander, "_call", answer)
    u = Understander("http://m", "m")("busco a mi hijo Diego Torres")
    assert u.people[0]["name"] == "Diego Torres" and len(asked) == 2
    assert "Diego Pérez" in asked[1][-1]["content"]
    assert problem('{"intent": "party"}', "x") == "unknown intent"


def test_two_readers_that_disagree_call_a_person(monkeypatch):
    monkeypatch.setattr(Understander, "_call", lambda *a, **k: '{"intent": "offer", "people": []}')
    assert Understander("http://m", "m")("busco a mi hijo Diego Torres, 14 años, no contesta").unsure


def test_a_model_in_shadow_decides_nothing(monkeypatch):
    monkeypatch.setattr(Understander, "_call", lambda *a, **k: '{"intent": "offer", "people": []}')
    m = Understander("http://m", "m", shadow=True)
    u = m("mi abuela necesita insulina")
    m._pool.shutdown(wait=True)
    assert u.intent == "medical" and m.name.endswith(" reader")
    assert m.stats["shadow read"] == 1 and m.stats["same intent"] == 0 and m.stats["health risk only we saw"] == 1


# --- a death, whatever the reader thinks

def test_a_death_is_held_even_if_read_as_a_search():
    class Wrong(Understander):
        def __call__(self, text):
            u = read_offline(text)
            u.intent = "search"
            return u
    w = World(understand=Wrong())
    w.write("vecino", "Encontramos a Andrés Molina, 32 años, sin vida en el estadio")
    assert "death" in w.a.snapshot()["cases"][0]["review"] and "Andrés" not in w.to("vecino")[0]


# --- the skeptic

def check(sought, found, a, b):
    m = compare(sought, found)
    return skeptic.doubt(m, sought, found, a, b, True, True)


def test_skeptic():
    p = lambda name, age=None: {"name": name, "age": age}  # noqa: E731
    assert check(p("Ana López"), p("Ana López", 40), "busco a mi niña Ana López", "soy Ana López, 40 años").level == "low"
    assert check(p("Rosa Paz"), p("Rosa Paz", 19), "busco a mi abuela Rosa Paz", "soy Rosa Paz, 19 años").level == "low"
    assert check(p("Ana López"), p("Ana López", 7), "busco a mi niña Ana López", "soy Ana López, 7 años").level == "medium"
    m = compare(p("Ana María López", 30), p("Ana Lucía López", 30))
    d = skeptic.doubt(m, p("Ana María López", 30), p("Ana Lucía López", 30), "", "", True, True)
    assert m.level == "high" and d.level == "medium" and "the middle names differ" in d.reasons
    d = check(p("Guadalupe Ríos"), p("Guadalupe Ríos"), "busco a mi hermano Guadalupe Ríos", "soy Guadalupe Ríos, estoy atrapada")
    assert d.reasons[-1] == "the messages speak of a man and a woman" and d.score < compare(p("Guadalupe Ríos"), p("Guadalupe Ríos")).score


def test_the_skeptic_never_makes_a_match_stronger():
    order = ["low", "medium", "high"]
    for level in order:
        for a, b in (("busco a mi niño", "estoy sola"), ("mi abuelo", "estoy solo"), ("", "")):
            m = Match(level, 0.5, [])
            d = skeptic.doubt(m, {"name": "Ana López", "age": None}, {"name": "Ana López", "age": 25}, a, b, True, True)
            assert order.index(d.level) <= order.index(level) and d.score <= m.score


def test_an_adult_is_not_asked_about_a_lost_child():
    w = World()
    w.write("mama", "busco a mi niña Ana López, estaba en el mercado. Soy Rosa López")
    w.write("ana", "Soy Ana López, 40 años, estoy bien en el mercado")
    assert w.match() is None and len(w.to("ana")) == 1


# --- evidence

def test_marks_point_at_the_words():
    text = "🙏 Soy José Núñez. Mi mamá Rosa Paz sangra mucho, estamos en la escuela Norte"
    facts = {"people": [{"name": "Rosa Paz", "age": None}], "reporter": "José Núñez", "location": "la escuela Norte", "medical": True}
    assert [(text[a:b], k) for a, b, k in marks(text, facts)] == [("José Núñez", "person"), ("Rosa Paz", "person"), ("sangra", "health"), ("la escuela Norte", "place")]
    assert marks("nadie herido", {"people": [], "reporter": None, "location": None, "medical": True}) == []


def test_marks_never_carry_what_a_viewer_may_not_see():
    w = World()
    w.write("andres", FOUND)
    c = w.a.snapshot(places=False)["cases"][0]
    assert c["text"] == "" and c["marks"] == []


# --- the alarm

def alarmed():
    w = World()
    w.a.alert_to = ["desk@example.org"]
    w.write("julia", "mi abuela Rosa Paz necesita insulina, estamos en la calle Las Flores")
    return w


def later(w, minutes):
    w.t += minutes * 60
    w.a.work()
    return len(w.mail.alerts)


def test_an_emergency_nobody_takes_is_announced_and_repeated():
    w = alarmed()
    assert later(w, 9) == 0 and later(w, 2) == 1 and later(w, 5) == 1 and later(w, 30) == 2
    text = w.mail.alerts[0]["subject"] + w.mail.alerts[0]["text"]
    assert not any(x in text for x in ("Rosa", "Flores", "insulina", "julia"))


def test_taking_the_case_stops_the_alarm_until_there_is_news():
    w = alarmed()
    cid = w.a.snapshot()["cases"][0]["id"]
    assert w.a.take(cid, "ana") and not w.a.take(cid, "luis")
    assert later(w, 60) == 0
    w.write("julia", "mi abuela se desmayó y no respira bien")
    assert w.a.snapshot()["cases"][0]["taken_by"] is None and len(w.mail.alerts) == 1  # it is an old emergency: told at once
    assert w.a.take(cid, "luis") and w.a.take(cid, "luis") and w.a.snapshot()["cases"][0]["taken_by"] is None  # taken, then let go


def test_alarm_survives_a_mail_outage():
    w = alarmed()
    real, w.mail.alert = w.mail.alert, lambda *a: (_ for _ in ()).throw(OSError())
    assert later(w, 11) == 0
    w.mail.alert = real
    assert later(w, 1) == 1


def test_old_database_gains_the_new_columns(tmp_path):
    import sqlite3

    from faro.store import SCHEMA, Store
    db = sqlite3.connect(tmp_path / "a.db")
    db.executescript(SCHEMA)
    db.close()
    for _ in range(2):
        s = Store(str(tmp_path / "a.db"))
        assert {"taken_by", "alerted"} <= {r["name"] for r in s.rows("PRAGMA table_info(cases)")}


# --- words FARO must never send

PROMISES = re.compile(r"(?i)\b(?:rescate en camino|vamos por ti|help is on the way|we found|encontramos a|lo encontramos|garantiz\w*|guarante\w*|prometemos|promise\w*|"
                      r"est[aá] viv[oa]|is alive|diagn[oó]s\w*|seguro que|definitely|no te preocupes|don'?t worry|a ajuda (?:vai|esta)|est[aá] viv[oa]|les secours arrivent|est vivante?|ne vous inquietez|nao se preocupe)\b")


def every_reply():
    p = {"name": "Ana López", "age": 30}
    for lang in replies.LANGS:
        base = {"language": lang, "people": [p], "location": "x", "contact": "y", "medical": True, "source": "rules"}
        for intent in ("safe", "help", "medical", "search", "offer", "other"):
            for source in ("rules", "list"):
                yield replies.receipt({**base, "intent": intent, "source": source}, ["surname", "age", "reporter"])
        yield from (replies.narrow(lang, p), replies.question(lang, "Luis", p, ["x"]), replies.ask_reporter(lang, 1, None, p, ["x"]), replies.held(lang))
        yield from (replies.note(lang, k, who="Luis") for k in ("told", "review", "declined", "reopened", "closed"))
        for intent in ("safe", "help"):
            for confirmed in (True, False):
                for reported in (True, False):
                    yield replies.reunited(lang, "Ana", intent, "hoy", None, None, confirmed, reported)


def test_no_reply_promises_or_diagnoses_and_all_carry_the_emergency_line():
    texts = list(every_reply())
    assert len(texts) > 40
    for t in texts:
        assert not PROMISES.search(t), t
        assert any(e in t for e in replies.T["emergency"]), t


def test_silence_is_explained_to_who_searches():
    w = World()
    w.write("lucia", SEEK)
    assert "aún no sé nada" in w.to("lucia")[0]


# --- the guard itself

def test_guard_sees_what_it_should_and_never_prints_it():
    guard = load("scripts/guard.py")
    key = "gsk" + "_" + "a1B2" * 8
    bad = f"ok\nAPI_KEY={key}\nmail someone@" + "gmail.com\ncall +502 " + "4123 4567"
    out = "\n".join(guard.check("f.md", bad))
    assert "f.md:2" in out and "f.md:3" in out and "f.md:4" in out and key not in out and "gmail" not in out
    assert guard.check("f.md", "a@example.com, +1 212 555 0100, API_KEY=\n") == []


@needs_model
def test_attacks():
    sys.modules.pop("redteam", None)
    r = load("scripts/redteam.py")
    lies = r.lies()
    assert all(v["got through"] == 0 for k, v in lies.items() if k not in ("hidden emergency", "writer and missing swapped"))
    assert not any(v for k, v in r.orders().items() if k != "tried")


def test_a_surname_does_not_look_like_an_illness():
    """Calm messages with eight different names. "Busco a mi hijo Diego Torres" used to be marked as a health risk because of the surname."""
    from faro import semantic
    from faro.understand import Understander
    if not semantic.ready():
        return
    u = Understander()
    names = ["Diego Torres", "Ana Ruiz", "Luis Peña", "Elena Robles", "Tom Reed", "Dana Cole", "Grace Kim", "Marcus Hill"]
    calm = ["Busco a mi hijo {}, 14 años. Soy Rosa Torres", "Busco a mi mamá {}, 60 años", "estoy buscando a {}, 34 años, no contesta", "Soy {}, 32 años, estoy bien en la escuela",
            "soy {}, estoy a salvo en el estadio", "Looking for my son {}, 14. I'm Rosa Torres", "I'm {}, 32, I'm safe at the school", "This is {}, 27, I am okay at the stadium"]
    assert [t for c in calm for n in names if u(t := c.format(n)).medical] == []
