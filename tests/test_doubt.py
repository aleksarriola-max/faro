"""When FARO is not sure if someone is hurt it says so: the email goes near the top, and FARO asks the person. Written before the code."""
import pytest

from faro.demo import Room
from faro.understand import Understander, read_offline

READER = Understander()


def room(lang="en"):
    r = Room(READER, lang=lang)
    mine = ("we need", "all good here", "necesitamos", "I'm Dana", "Looking for my sister Dana")  # the room already has other people in it
    return r, lambda who: [m["text"] for m in r.state()["boxes"].get(who, []) if m["from"] == "faro"], lambda: [c for c in r.state()["cases"] if c["text"].startswith(mine) and "at the church" not in c["text"] and "iglesia" not in c["text"]]


MILD = ["all good here! " + x for x in ("the door won't open lol", "we had no water since monday, a bit dizzy lol", "it still smells like gas lol", "we cannot get out of the garage lol", "just stuck on the roof lol")]
DOUBT = next(x for x in MILD if read_offline(x).doubt)  # which of them FARO doubts changes with each reader; what it does with a doubt must not


def test_a_doubt_goes_before_the_rest_and_faro_asks():
    r, box, cases = room()
    r.send("dana", "we need blankets at the school")
    r.send("joe", DOUBT)
    first = next(c for c in cases() if c["text"].startswith("all good"))
    assert first["priority"] == 2 and first["text"].startswith("all good here") and first["facts"]["doubt"] and not first["facts"]["medical"]
    assert box("joe")[0].startswith("Is someone hurt") and "Reply URGENT" in box("dana")[0]


@pytest.mark.parametrize("text", ["I'm Dana Cole, 34, I'm safe at the north school", "we need blankets", "looking for my brother Tom Reyes, 40", "I can take two families", "hello, is anybody there"])
def test_everyone_who_is_not_at_the_top_is_asked(text):
    """FARO can miss someone. Nobody in danger may be left without a way to the top of the list."""
    r, box, cases = room()
    r.send("zoe", text)
    assert "Reply URGENT" in box("zoe")[0]


@pytest.mark.parametrize("reply", ["URGENT", "urgent!", "yes"])
def test_the_answer_moves_it_to_the_top(reply):
    r, box, cases = room()
    r.send("joe", DOUBT)
    r.send("joe", reply)
    c = cases()[0]
    assert c["facts"]["medical"] and not c["facts"]["doubt"] and c["priority"] <= 1


def test_no_takes_the_doubt_away():
    r, box, cases = room()
    r.send("joe", DOUBT)
    r.send("joe", "no")
    assert not cases()[0]["facts"]["doubt"] and not cases()[0]["facts"]["medical"]


def test_anyone_can_write_urgent_at_any_time():
    r, box, cases = room("es")
    r.send("dana", "necesitamos cobijas en la escuela")
    r.send("dana", "URGENTE")
    assert cases()[0]["facts"]["medical"]


def test_a_yes_to_the_family_question_is_not_a_yes_to_this_one():
    r, box, cases = room()
    r.send("dana", "I'm Dana Cole, 34, I'm safe at the north school")
    r.send("joe", "Looking for my sister Dana Cole, 34. I'm Joe Cole")
    r.send("dana", "yes")
    assert not any(c["facts"]["medical"] for c in cases()) and any("Dana Cole" in t and "north school" in t for t in box("joe"))


@pytest.mark.parametrize("text", ["we are 6 people at the gym, nobody hurt", "Somos 6 personas en el gimnasio, ninguno herido", "I'm Dana Cole, 34, safe at the school", "not hurt, house is gone but I am alive. Tasha Greene",
                                  "Hi, Emma Lowell here, 68. I'm fine at the stadium. My phone is almost dead", "I'm safe at the church, my battery is dying. Tom Reyes, 40"])
def test_no_doubt_when_they_say_they_are_fine(text):
    u = read_offline(text)
    assert not u.doubt and not u.medical


@pytest.mark.parametrize("text", ["Which hospital is open?", "Where can I find a hospital in the north", "there is a bunch of people dying here", "blocks fell on some people I know, nobody has cared for them", "I would like to talk to a psychologist", "my son lost his mind after the quake"])
def test_a_question_about_a_hospital_is_not_lost(text):
    from faro.guide import peril
    u = read_offline(text)
    assert u.doubt or u.medical or peril(text, u.intent)


@pytest.mark.parametrize("text", ["Vi a Andrés Molina en el estadio, 32 años", "I saw Tom Reyes at the gym, 40", "encontré a Luis Mora, 50, en la iglesia", "Vimos a Rosa Paz en la escuela"])
def test_a_sighting_is_not_a_search(text):
    assert read_offline(text).intent == "safe"


@pytest.mark.parametrize("text", ["vi a mi hermana Ana Ruz por última vez en el puente, 30 años", "I last saw my son Tom Reyes at the pier, 9", "¿han visto a Luis Mora, 50?"])
def test_the_last_time_i_saw_her_is_a_search(text):
    assert read_offline(text).intent == "search"
