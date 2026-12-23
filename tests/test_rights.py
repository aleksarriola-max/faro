"""What a person can ask about their own data, and what they are told from the first email. Written before the code.

The Red Cross rules for this work ask for it: say what is kept, why, for how long and who sees it; let people see it, correct it and erase it
(Restoring Family Links Code of Conduct on Data Protection, 3.1 to 3.6)."""
import pytest

from faro.demo import Room
from faro.guide import peril
from faro.understand import Understander, read_offline

READER = Understander()


def room(lang="en"):
    r = Room(READER, lang=lang)
    box = lambda who: [m["text"] for m in r.state()["boxes"].get(who, []) if m["from"] == "faro"]  # noqa: E731
    return r, box


@pytest.mark.parametrize("lang,mail,ask,has", [
    ("en", "I'm Dana Cole, 34, I'm safe at the north school", "MY DATA", ("Dana Cole", "north school", "30 days", "DELETE", "nobody")),
    ("es", "Soy Irene Salas, 34 años, estoy a salvo en la escuela Norte", "mis datos", ("Irene Salas", "escuela Norte", "30 días", "BORRAR", "nadie")),
    ("pt", "Sou Marta Lopes, 34 anos, estou bem na escola Norte", "Meus dados", ("Marta Lopes", "30 dias", "APAGAR", "ninguém")),
    ("fr", "Je suis Claire Petit, 34 ans, je vais bien à l'école Nord", "mes données", ("Claire Petit", "30 jours", "EFFACER", "personne")),
])
def test_anyone_can_see_what_faro_keeps(lang, mail, ask, has):
    r, box = room(lang)
    r.send("dana", mail)
    r.send("dana", ask)
    answer = box("dana")[-1]
    for x in has:
        assert x.lower() in answer.lower(), (x, answer)


def test_it_says_who_was_told_and_never_shows_the_word():
    r, box = room()
    r.send("dana", "I'm Dana Cole, 34, I'm safe at the north school. Our word is blue mango")
    r.send("joe", "Looking for my sister Dana Cole, 34. I'm Joe Cole. Our word is blue mango")
    r.send("dana", "my data")
    answer = box("dana")[-1]
    assert "Joe Cole" in answer and "mango" not in answer and "nobody" not in answer.lower()


def test_a_stranger_gets_nothing():
    r, box = room()
    r.send("dana", "I'm Dana Cole, 34, I'm safe at the north school")
    r.send("eve", "my data")
    assert "Dana" not in " ".join(box("eve")) and "north" not in " ".join(box("eve"))


def test_after_erasing_there_is_nothing_to_show():
    r, box = room()
    r.send("dana", "I'm Dana Cole, 34, I'm safe at the north school")
    r.send("dana", "DELETE")
    n = len(box("dana"))
    r.send("dana", "my data")
    assert not any("Cole" in t for t in box("dana")[n:])


def test_the_first_email_says_how_long_and_how_to_see_and_erase():
    for lang, mail, has in (("en", "I'm Dana Cole, 34, safe", ("MY DATA", "DELETE", "30 days")), ("es", "Soy Irene Salas, estoy a salvo", ("MIS DATOS", "BORRAR", "30 días"))):
        r, box = room(lang)
        r.send("dana", mail)
        assert all(x in box("dana")[0] for x in has)


# Failures that only real messages showed us (December 23). The sentences are ours, the mistakes were real.
@pytest.mark.parametrize("text", ["there are people alive under the rubble at the school", "Someone is still alive beneath the debris", "a wall fell on my legs, I need help",
                                  "we hear them, they are alive under the house", "hay personas vivas bajo la escuela", "PEOPLE ALIVE UNDER THE HOUSE NEXT TO THE MARKET"])
def test_people_under_a_building_go_to_the_top(text):
    assert peril(text, read_offline(text).intent) == "trapped"


@pytest.mark.parametrize("text", ["there are dead bodies under the rubble", "hay cadáveres bajo los escombros"])
def test_the_dead_do_not_enter_the_rescue_list(text):
    assert peril(text, read_offline(text).intent) is None


@pytest.mark.parametrize("text", ["we are in need of food and tents", "I am asking for help for my family", "Please, we need water at the church", "HELP US WE HAVE NOTHING"])
def test_a_plea_is_never_read_as_an_offer(text):
    assert read_offline(text).intent in ("help", "medical")


@pytest.mark.parametrize("text", ["I would like to know some information", "information about the earthquake please"])
def test_asking_for_information_is_not_looking_for_a_person(text):
    assert read_offline(text).intent != "search"
