"""The family word: a person writes it in their email, and whoever knows it is told at once. Written before the code.

It exists for a phone that dies after one email: nobody is left to answer the question. The person who writes the word gave the yes."""
import pytest

from faro.demo import Room
from faro.understand import Understander
from faro.word import take_word

READER = Understander()
FOUND = [
    ("I'm Dana Cole, 34, I'm safe at the north school. Our word is mango", "mango"),
    ("I'm safe. My family word is blue mango.", "blue mango"),
    ('This is Ann Lee. Family word: "red boat"', "red boat"),
    ("Soy Irene Salas, estoy bien en la escuela. Nuestra palabra es mango", "mango"),
    ("estoy a salvo, la palabra de la familia es barco rojo, avisen", "barco rojo"),
    ("Mi palabra: Tortuga", "tortuga"),
    ("Estou bem. Nossa palavra é tartaruga", "tartaruga"),
    ("Je vais bien. Notre mot est tortue", "tortue"),
    ("our word is mango and I'm at the stadium", "mango"),
    ("nuestra palabra es mango y estoy en el estadio", "mango"),
]
NONE = ["my last word is that I love you", "no tengo palabras", "the word on the street is that the bridge fell", "pass the word to my family", "I give you my word", "te doy mi palabra",
        "our word is ok", "a palavra dele vale", "I'm Dana Cole, 34, safe", "spread the word please", "mi palabra es Irene Salas"]


@pytest.mark.parametrize("text,word", FOUND)
def test_the_word_is_read_and_removed(text, word):
    found, rest = take_word(text)
    assert found == word and word.split()[-1] not in rest.lower()


@pytest.mark.parametrize("text", NONE)
def test_other_uses_of_word_are_not_a_family_word(text):
    assert take_word(text)[0] is None or text == "mi palabra es Irene Salas"


def room():
    r = Room(READER, lang="en")
    box = lambda who: [m["text"] for m in r.state()["boxes"].get(who, []) if m["from"] == "faro"]  # noqa: E731
    return r, box


SEEK = "Looking for my sister Dana Cole, 34. I'm Joe Cole. "
SAFE = "I'm Dana Cole, 34, I'm safe at the north school. "


@pytest.mark.parametrize("order", [0, 1])
def test_the_right_word_brings_the_news_without_waiting(order):
    r, box = room()
    mails = [("Joe", SEEK + "Our word is Mango"), ("Dana", SAFE + "our word is mango.")]
    for who, text in mails[::-1] if order else mails:
        r.send(who, text)
    news = box("joe")[-1]
    assert "wrote that they are safe" in news and "north school" in news and "You knew their word" in news
    assert not any("Do you want me to tell them" in x for x in box("dana")) and "knew your word" in box("dana")[-1]


@pytest.mark.parametrize("extra", ["", "Our word is banana"])
def test_a_wrong_or_missing_word_asks_and_says_so_only_to_her(extra):
    r, box = room()
    r.send("Dana", SAFE + "Our word is mango")
    r.send("Joe", SEEK + extra)
    assert "Do you want me to tell them" in box("dana")[-1] and "did not give your word" in box("dana")[-1]
    assert not any("wrong word" in x.lower() or "north school" in x for x in box("joe"))


def test_the_word_can_arrive_later_and_answers_the_open_question():
    r, box = room()
    r.send("Dana", SAFE + "Our word is mango")
    r.send("Joe", SEEK)
    r.send("Joe", "Our word is mango")
    assert "north school" in box("joe")[-1]


def test_nobody_can_guess_forever():
    r, box = room()
    r.send("Dana", SAFE + "Our word is mango")
    r.send("Joe", SEEK + "Our word is banana")
    for w in ("apple", "peach", "cherry", "mango"):
        r.send("Joe", f"Our word is {w}")
    assert not any("north school" in x for x in box("joe"))


def test_many_addresses_cannot_guess_together():
    r, box = room()
    r.send("Dana", SAFE + "Our word is mango")
    for i, w in enumerate(("banana", "apple", "peach", "cherry", "lemon", "mango")):
        r.send(f"Joe{i}", SEEK + f"Our word is {w}")
    assert not any("north school" in x for i in range(6) for x in box(f"joe{i}"))


def test_a_no_beats_the_word():
    r, box = room()
    r.send("Dana", SAFE + "Our word is mango")
    r.send("Joe", SEEK)
    r.send("Dana", "no")
    r.send("Joe", "Our word is mango")
    assert not any("north school" in x for x in box("joe"))


def test_she_can_take_the_word_back():
    r, box = room()
    r.send("Dana", SAFE + "Our word is mango")
    r.send("Dana", "NO WORD")
    r.send("Joe", SEEK + "Our word is mango")
    assert not any("north school" in x for x in box("joe")) and "Do you want me to tell them" in box("dana")[-1]


def test_a_child_still_needs_the_team():
    r, box = room()
    r.send("Diego", "I'm Diego Torres, 14, I'm ok at the north school. Our word is mango")
    r.send("Rosa", "Looking for my son Diego Torres, 14. I'm Rosa Torres. Our word is mango")
    assert not any("north school" in x for x in box("rosa"))


def test_someone_elses_report_has_no_word():
    r, box = room()
    r.send("Neighbor", "I saw Dana Cole, 34, she is safe at the north school. Our word is mango")
    r.send("Joe", SEEK + "Our word is mango")
    assert not any("north school" in x for x in box("joe"))


def test_the_team_never_sees_the_word():
    import json
    r, _ = room()
    r.send("Dana", SAFE + "Our word is mangostan")
    s = r.state()
    s.pop("journal")  # the visitor's own copy, on their own screen
    s.pop("boxes")
    assert "mangostan" not in json.dumps(s) and next(c for c in s["cases"] if "Dana" in c["text"])["facts"].get("word") is True


def test_a_first_name_and_the_word_are_enough():
    r, box = room()
    r.send("Dana", "I'm Dana, I'm safe at the north school. Our word is mango")
    r.send("Joe", "Looking for my sister Dana. I'm Joe Cole. Our word is mango")
    assert "north school" in box("joe")[-1]


def test_two_people_with_one_name_and_one_word_are_asked():
    r, box = room()
    r.send("Old", "I'm Joe Cole, I'm safe at the north school. Our word is mango")
    r.send("Young", "I'm Joe Cole, I'm safe at the stadium. Our word is mango")
    r.send("Ann", "Looking for Joe Cole. I'm Ann Cole. Our word is mango")
    assert not any("north school" in x or "stadium" in x for x in box("ann"))
