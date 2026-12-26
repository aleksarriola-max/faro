"""A question already sent goes stale when new details arrive. A "yes" must never connect on old facts. Made-up people."""
from faro.agent import Agent
from faro.mail import LocalMail
from faro.store import Store
from faro.understand import Understander

U = Understander("", "", "")
FINDER = "Soy Lucía Martínez, estoy bien en la zona 3"
SEEKER = "Busco a mi mamá Lucía Martínez, 74 años, estaba en la zona 3. Soy Ana Ruiz"


def send(a, who, text):
    send.n = getattr(send, "n", 0) + 1
    a.receive({"id": f"s{send.n}", "from": f"{who}@demo.test", "subject": "", "text": text, "thread_id": f"t-{who}", "inbox_id": "i", "trusted": True, "risky": False, "auto": False})
    a.work()


def desk(seeker=SEEKER):
    a = Agent(Store(":memory:"), U, LocalMail())
    send(a, "finder", FINDER)
    send(a, "seeker", seeker)
    assert [m["state"] for m in a.s.rows("SELECT state FROM matches")] == ["asked"]
    return a


def states(a):
    return [m["state"] for m in a.s.rows("SELECT state FROM matches")]


def told(a):
    return [m for m in a.mail.sent if m["key"].endswith(":reunited")]


def test_yes_after_an_age_that_does_not_fit_tells_nobody():
    a = desk()
    send(a, "finder", "Lucía Martínez, 13 años")
    assert states(a) == ["withdrawn"]
    send(a, "finder", "si")
    assert not told(a)
    assert a.mail.sent[-1]["key"].endswith(":withdrawn")  # and the person is not left without an answer
    assert a.snapshot()["matches"] == []


def test_a_bare_age_counts_too():
    a = desk()
    send(a, "finder", "13 años")
    send(a, "finder", "si")
    assert not told(a)


def test_a_child_is_never_connected_without_a_person_of_the_team():
    a = desk("Busco a Lucía Martínez, estaba en la zona 3. Soy Ana Ruiz")
    send(a, "finder", "Lucía Martínez, 13 años")
    send(a, "finder", "si")
    assert states(a) == ["approval"] and not told(a)


def test_details_that_fit_keep_the_question_open():
    a = desk()
    send(a, "finder", "Lucía Martínez, 73 años")
    send(a, "finder", "si")
    assert states(a) == ["connected"] and len(told(a)) == 1


def test_a_corrected_typo_asks_again():
    a = desk()
    send(a, "finder", "Lucía Martínez, 13 años")
    send(a, "finder", "Lucía Martínez, 73 años")
    send(a, "finder", "si")
    assert states(a) == ["connected"]


def test_yes_while_a_case_is_under_review_waits_for_a_person():
    a = desk()
    send(a, "seeker", "Me dicen que Lucía murió")
    send(a, "finder", "si")
    assert not told(a)
