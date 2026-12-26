"""Two messages about one person, or about two. Made-up people; none of these comes from the Duet set."""
import json

import pytest

from faro.agent import Agent
from faro.mail import LocalMail
from faro.match import _same
from faro.store import Store
from faro.understand import Understander, read_offline

U = Understander("", "", "")


def desk(seeker, finder):
    a = Agent(Store(":memory:"), U, LocalMail())
    for i, t in enumerate((seeker, finder)):
        a.receive({"id": f"m{i}", "from": f"p{i}@demo.test", "subject": "", "text": t, "thread_id": f"t{i}", "inbox_id": "i", "trusted": True, "risky": False, "auto": False})
    a.work()
    return a


def level(a):
    m = a.s.rows("SELECT level FROM matches")
    return m[0]["level"] if m else "hint" if a.s.rows("SELECT * FROM hints") else "none"


@pytest.mark.parametrize("a, b, same", [("Xavier", "Javier", 1), ("Moller", "Moeller", 1), ("Kathryn", "Catherine", 1), ("Mario", "Maria", 0), ("Manuel", "Manuela", 0), ("Daniel", "Daniela", 0), ("Hernandez", "Fernandez", 0), ("Suarez", "Juarez", 0), ("Joel", "Jose", 0)])
def test_names_that_sound_the_same(a, b, same):
    assert _same(a.lower(), b.lower()) == bool(same)


@pytest.mark.parametrize("text", ["Peter Lund, 44, Ashford, treated for burns at the hospital", "en el albergue de la primaria está Nora Paz, 61 años, tranquila", "Clinic: Omar Said, 29, stable", "Ines Rey, 12, rescatada del techo, está sana"])
def test_a_shelter_notice_is_not_a_search(text):
    assert read_offline(text).intent in ("safe", "medical", "help")


@pytest.mark.parametrize("text", ["where is Peter Lund 44, his wife is here and she is desperate", "busco a Nora Paz, 61 años", "Omar Said, 29, last seen at the hospital", "my brother Omar Said, 29, works at the hospital", "¿está Ines Rey en el albergue?"])
def test_a_search_stays_a_search(text):
    assert read_offline(text).intent == "search"


def test_a_notice_about_somebody_else_goes_to_a_person_first():
    a = desk("busco a mi tío Pedro Lira, 58, de Valle Alto", "Pedro Lira, 58, de Valle Alto, está en el albergue municipal")
    m = a.s.rows("SELECT * FROM matches")[0]
    assert m["level"] == "high" and m["state"] == "approval"
    assert "albergue municipal" not in json.dumps([x["text"] for x in a.mail.sent if x["to"] == "p0@demo.test"])


@pytest.mark.parametrize("seeker, finder", [
    ("looking for Paul Green, 41, bus driver from Ashford", "Paul Green, 41, dentist and teacher from Kingsport, safe"),
    ("busco a Laura Gil, 70, del asilo Santa Marta en Valle Alto", "Laura Gil, 70, vive en la calle Santa Marta en Puerto Nuevo, está bien"),
    ("busco a Rosa Paz, 66, estaba en Valle Alto", "Rosa Paz, 66, en el albergue, dice que nunca ha ido a Valle Alto")])
def test_what_does_not_fit_stops_it(seeker, finder):
    assert level(desk(seeker, finder)) in ("none", "medium")


def test_one_thing_that_does_not_fit_lowers_it():
    assert level(desk("looking for Paul Green, 41, from Ashford", "Paul Green, 41, from Kingsport, safe at the shelter")) == "medium"


@pytest.mark.parametrize("seeker, finder", [
    ("busco a mi papá Hugo Lira, 60, de Valle Alto", "Hugo Lira, 60, de Valle Alto, en el albergue, dice que no tiene hijos"),
    ("looking for my brother Ned Vane, 25, Ashford", "Ned Vane, 25, from Ashford, safe, says he is an only child"),
    ("looking for my son Ned Vane, 25, has a twin, Ashford", "Ned Vane, 25, from Ashford, safe at the shelter"),
    ("busco a Hugo Lira, 60, tiene un tatuaje en el brazo, de Valle Alto", "Hugo Lira, 60, de Valle Alto, está bien, sin tatuajes"),
    ("looking for Ned Vane, 25, blond, from Ashford", "Ned Vane, 25, black hair, from Ashford, safe")])
def test_family_twins_and_looks_that_do_not_fit(seeker, finder):
    assert level(desk(seeker, finder)) in ("none", "medium")


def test_the_same_looks_change_nothing():
    assert level(desk("looking for Ned Vane, 25, blond, has a beard, from Ashford", "Ned Vane, 25, blond hair and beard, from Ashford, safe")) == "high"


def test_being_far_from_home_now_counts_for_nothing():
    assert level(desk("looking for Paul Green, 41, from Ashford", "Paul Green, 41, safe at the Kingsport shelter")) == "high"


def test_too_little_is_shown_to_a_person_and_nobody_is_asked():
    a = desk("looking for my aunt Doris Vane, 72, from Ashford", "older woman at the shelter, says her name is Doris, confused, from Ashford")
    assert a.snapshot()["hints"] or level(a) == "medium"
    a = desk("busco a mi hijo Iker Sol, 13, estaba en Valle Alto", "niño sin identificar, 12-14 años, rescatado en Valle Alto")
    assert a.snapshot()["hints"] and not a.s.rows("SELECT * FROM matches")
    assert not any("Valle Alto" in x["text"] and "rescat" in x["text"] for x in a.mail.sent if x["to"] == "p0@demo.test")


def test_hints_are_few_and_go_away_with_the_data():
    a = Agent(Store(":memory:"), U, LocalMail())
    send = lambda i, t: a.receive({"id": f"m{i}", "from": f"p{i}@demo.test", "subject": "", "text": t, "thread_id": f"t{i}", "inbox_id": "i", "trusted": True, "risky": False, "auto": False})  # noqa: E731
    send(0, "looking for my son Kip Vane, 13, was in Ashford")
    for i in range(1, 7):
        send(i, "unidentified boy, 12-14 years, rescued in Ashford")
    a.work()
    assert len(a.snapshot()["hints"]) == 3
    a._erase(a.case(1), "test")
    assert not a.s.rows("SELECT * FROM hints")


def test_every_door_of_the_panel_is_closed_without_a_sign_in():
    from fastapi.testclient import TestClient

    from faro import web
    c, seen = TestClient(web.app, raise_server_exceptions=False, follow_redirects=False), 0
    for r in web.app.routes:
        if getattr(r, "path", "").startswith("/api/live/"):
            path, seen = r.path.replace("{cid}", "1").replace("{mid}", "1"), seen + 1
            for method in r.methods - {"HEAD", "OPTIONS"}:
                got = c.request(method, path, headers={"X-Faro": "1"}, json={"action": "approve"} if method == "POST" else None)
                assert got.status_code in (401, 403, 422), (method, path, got.status_code)
    assert seen >= 5
