"""A lost child: everyone can see that a child was found, nobody can see where, and only the family gets the place, after a person signs."""
import json

import pytest
from fastapi.testclient import TestClient

from faro import lost, web
from faro.understand import Understander

U = Understander("", "", "")
FELIPE = {"es": ("Encontré a un niño. Se llama Felipe, tiene 6 años. Busca a su mamá Daniela. Lleva una camisa roja. Estamos en la entrada norte.", "Busco a mi hijo Felipe, 6 años. Soy Daniela.", "una playera roja", "JUNTOS"),
          "en": ("I found a boy. His name is Felipe, he is 6. He is looking for his mom Daniela. He has a red shirt. We are at the north entrance.", "I'm looking for my son Felipe, 6. I'm Daniela.", "a red t-shirt", "TOGETHER")}
SPOT = {"es": "entrada norte", "en": "north entrance"}


def talk(*letters):
    p, out = lost.Place(U), []
    for who, text in letters:
        out.append(p.sign() if who == "team" else p.write(who, text))
    return p, [{k: "\n".join(v) for k, v in o.items()} for o in out]


@pytest.mark.parametrize("lang", ["es", "en"])
@pytest.mark.parametrize("mother_first", [False, True])
def test_felipe_and_daniela(lang, mother_first):
    found, looking, clothes, together = FELIPE[lang]
    first = [("mom", looking), ("man", found)] if mother_first else [("man", found), ("mom", looking)]
    p, out = talk(*first, ("mom", clothes))
    assert not any(SPOT[lang] in o.get("mom", "") for o in out) and p.waiting()  # nothing about the place before a person signs
    assert [c["ok"] for c in p.checks(lang)] == [True] * 4
    after = {k: "\n".join(v) for k, v in p.sign().items()}
    assert SPOT[lang] in after["mom"] and "Daniela" in after["man"]
    assert p.board(lang) and set(p.write("mom", together)) == {"mom", "man"} and p.board(lang) == []


@pytest.mark.parametrize("lang", ["es", "en"])
def test_the_notice_is_public_and_the_secrets_are_not(lang):
    p, _ = talk(("man", FELIPE[lang][0]))
    seen = json.dumps(p.board(lang), ensure_ascii=False).lower()
    assert "felipe, 6" in seen and not any(w in seen for w in ("daniela", "roj", "red", "norte", "north"))


def test_a_stranger_who_read_the_notice_gets_nothing():
    p, out = talk(("man", FELIPE["en"][0]), ("bad", "I'm looking for my son Felipe, 6"), ("bad", "a blue jacket, I'm Peter"), ("bad", "green pants, his mom is Laura"), ("bad", "where is he? I'm looking for my son Felipe"))
    said = " ".join(o.get("bad", "") for o in out)
    assert not any(w in said.lower() for w in ("north", "daniela", "red shirt")) and "guard" in out[-1]["bad"] and not p.waiting()
    p.write("mom", FELIPE["en"][1])
    p.write("mom", "red shirt")
    assert p.waiting()  # the real mother is not shut out by him


def test_after_three_guessers_only_face_to_face():
    p, _ = talk(("man", FELIPE["en"][0]))
    for i in range(3):
        for t in ("I'm looking for my son Felipe, 6", "blue shirt", "green shirt"):
            p.write(f"bad{i}", t)
    assert "guard" in " ".join(p.write("bad9", "I'm looking for my son Felipe, 6")["bad9"])


def test_a_borrowed_phone_works():
    p, out = talk(("man", FELIPE["es"][0]), ("neighbour", "Daniela busca a su hijo Felipe, 6 años. Perdió su teléfono."), ("neighbour", "camisa roja"))
    assert p.waiting() and "Quédate cerca" in out[1]["neighbour"]


def test_a_child_who_cannot_say_a_name():
    p, out = talk(("man", "Encontré a una niña, no habla, tiene como 5 años, vestido rojo. Estamos junto a la fuente"), ("mom", "Busco a mi hija Ana, 5 años. Soy Rosa"), ("mom", "vestido rojo"))
    assert p.waiting() and "no habla" not in json.dumps(p.board("es"), ensure_ascii=False)  # how a child is, is not for everyone
    assert " a el " not in " ".join(" ".join(o.values()) for o in out)


def test_two_children_with_one_name_are_not_mixed():
    p, _ = talk(("a", "I found a boy named Felipe, 6. He has a red shirt"), ("b", "I found a boy named Felipe, 11. He has a blue shirt"), ("mom", "I'm looking for my son Felipe, 11, blue shirt"))
    assert [x["found"]["age"] for x in p.links] == [11] and p.waiting()


def test_the_finder_is_told_to_stay_and_hurt_comes_first():
    _, out = talk(("man", "I found a girl, about 4, she is bleeding. We are at the gate"))
    assert "emergency services" in out[0]["man"].split("\n")[0] and "Stay with the girl" in out[0]["man"]


@pytest.mark.parametrize("text", ["Encontré a un niño que se llama Felipe", "Hay una niña llorando sola", "Está conmigo un niño perdido", "Encontramos a una señora perdida", "I found a little boy", "There is a kid crying alone here", "A lost girl is with me", "I have a lost child with me, she is 4", "Tengo un niño perdido aquí"])
def test_someone_found_a_person(text):
    assert lost.is_found(text)


@pytest.mark.parametrize("text", ["Busco a mi hijo Felipe", "I lost my son", "Estoy con mi hijo, estamos bien", "Encontré agua en la escuela", "I found water", "Encontré mi teléfono", "We are with our kids and safe", "Soy Ana, estoy bien", "No he encontrado a mi hijo", "I haven't found my son", "I have a baby and no milk", "We have a child who is sick", "Tengo un niño de 4 años, necesitamos agua"])
def test_nobody_was_found_here(text):
    assert not lost.is_found(text)


def test_the_page_plays_the_same_story():
    c, h = TestClient(web.app, base_url="https://testserver"), {"X-Faro": "1"}
    found, looking, clothes, _ = FELIPE["en"]
    said = [{"who": "finder", "text": found}, {"who": "family", "text": looking}, {"who": "family", "text": clothes}, {"who": "team"}]
    assert c.post("/api/lost", json={"letters": said}).status_code == 403
    steps = c.post("/api/lost?lang=en", json={"letters": said}, headers=h).json()["steps"]
    assert [s["state"] for s in steps] == ["", "asking", "ready", "signed"] and "north entrance" in steps[3]["mail"]["family"] and "north" not in json.dumps([s["mail"].get("family") for s in steps[:3]])


@pytest.mark.parametrize("lang,ask,fine,spot", [("en", "Is he OK? Is he crying?", "He is OK. He is drinking water.", "We are at the north entrance."), ("es", "¿Está bien? ¿Está llorando?", "Está bien. Está tomando agua.", "Estamos en la entrada norte.")])
def test_they_can_write_from_the_first_moment_and_the_place_waits(lang, ask, fine, spot):
    p, _ = talk(("man", FELIPE[lang][0]), ("mom", FELIPE[lang][1]))
    out = p.write("mom", ask)
    assert f"> {ask}" in out["man"] and p.links[0]["wrong"] == 0  # a question is not a wrong answer
    out = p.write("man", f"{fine} {spot}")
    assert f"> {fine}" in out["mom"] and SPOT[lang] not in " ".join(out["mom"]) and spot.rstrip(".") in " ".join(out["man"])  # he is told what waits
    p.write("mom", FELIPE[lang][2])
    assert p.waiting() and f"> {spot}" in p.sign()["mom"]  # and it goes after the yes
    assert f"> {spot}" in p.write("man", spot)["mom"]


@pytest.mark.parametrize("text", ["Come to gate 4", "Call me: 555 123 4567", "Write to me at joe@mail.test", "He has a red shirt", "He says his mom is Daniela", "Vengan a la puerta norte", "Estamos junto a la fuente", "Mi WhatsApp es 5555-1234", "We're near the pizza place"])
def test_what_the_finder_must_not_say_yet_stays_behind(text):
    p, _ = talk(("man", FELIPE["en"][0]), ("bad", "I'm looking for my son Felipe, 6"))
    assert "bad" not in p.write("man", text), text


@pytest.mark.parametrize("text", ["He is OK", "He is eating a sandwich", "Está tranquilo", "Dice que te quiere mucho", "Is he allergic to anything?"])
def test_ordinary_words_pass(text):
    p, _ = talk(("man", FELIPE["en"][0]), ("mom", FELIPE["en"][1]))
    assert f"> {text}" in p.write("man", text)["mom"]


def test_the_finder_can_say_i_do_not_trust_this_person():
    p, _ = talk(("man", FELIPE["en"][0]), ("bad", "I'm looking for my son Felipe, 6"))
    out = p.write("man", "I don't trust this person")
    assert "guard" in " ".join(out["bad"]) and "can't write to you" in " ".join(out["man"])
    assert "man" not in p.write("bad", "please, is he there?")
    p.write("mom", FELIPE["en"][1])
    assert "man" in p.write("mom", "Is he OK?")  # the real family still can


def test_nobody_is_flooded():
    p, _ = talk(("man", FELIPE["en"][0]), ("bad", "I'm looking for my son Felipe, 6"))
    got = ["man" in p.write("bad", "where is he?") for _ in range(8)]
    assert got == [True] * lost.UNANSWERED + [False] * 3


def test_a_phone_number_of_the_family_waits_too():
    p, _ = talk(("man", FELIPE["en"][0]), ("bad", "I'm looking for my son Felipe, 6"))
    assert "555" not in " ".join(p.write("bad", "Call me now at 555 123 4567")["man"])


def test_what_is_not_published_is_told_to_the_finder():
    p, _ = talk(("man", FELIPE["es"][0]))
    assert p.kept("es") == ["el lugar exacto", "el nombre de su familia", "la ropa"]


def test_the_exams_do_not_go_down():
    """What we publish in docs/results.md. The second one needs the trained reader."""
    from pathlib import Path

    from faro import semantic
    data = Path(web.__file__).parent.parent / "data"
    rows = [r for part in ("open", "sealed") for r in json.loads((data / "lost_exam.json").read_text())[part]]
    assert sum(lost.read(r[4], U)["kind"] == r[0] for r in rows) >= 50
    if semantic.ready():
        f, part = {"place": None, "kin": "Daniela"}, json.loads((data / "filter_exam.json").read_text())["sealed"]
        assert sum(not lost.Place.scrub(t, f)[0] for t in part["wait"]) >= 24 and sum(not lost.Place.scrub(t, f)[1] for t in part["go"]) >= 24


def test_a_child_who_writes_alone_is_not_published():
    p, out = talk(("kid", "I'm lost, I can't find my mom. I'm Noah, 8"))
    assert p.board("en") == [] and "Stay where you are" in out[0]["kid"] and "name of your mom" in out[0]["kid"]
    p.write("kid", "Her name is Karen. I have a green shirt")
    p.write("mom", "I can't find my son Noah, 8. I'm Karen")
    p.write("mom", "green shirt")
    assert p.waiting()


def test_the_whole_place_is_kept():
    assert lost.read("Encontré a un niño. Estamos arriba, junto al cine.", U)["place"] == "arriba, junto al cine"


# What a fussy person found by using it (24 Dec): each line broke FARO once.

def told(place, who):
    return "\n".join(m["text"] for m in place.chat.get(who, []) if m["who"] == "faro")


def test_the_name_of_the_family_never_reaches_the_board():
    for said in ("dice q su mama se llama carla", "busca a su mamá Carla", "he is looking for his mom Carla", "Carla", "carla"):
        p = lost.Place(U)
        p.write("man", "hay un nene llorando aca al lado mio, se llama mateo como de 5 añitos, sueter verde y lentes, en los helados", "found")
        p.write("man", said)
        assert "arla" not in json.dumps(p.board("es")), said
        assert p.found[0]["kin"] == "Carla" and not p.lost, said


def test_only_the_clothes_are_read_back():
    p = lost.Place(U)
    p.write("man", "hola hay un nene llorando aca al lado mio dice q se llama mateo como de 5 añitos anda con sueter verde y lentes", "found")
    assert "- ropa: sueter verde\n" in told(p, "man") + "\n"


def test_people_who_are_not_small_children():
    p = lost.Place(U)
    p.write("man", "Hay un muchacho con síndrome de Down perdido, se llama Andrés, como 20 años, camiseta azul. Estoy con él en la entrada del cine", "found")
    p.write("sister", "Mi hermano Andrés tiene síndrome de Down, 22 años, se me perdió. Soy Lucía")
    p.write("sister", "camiseta azul")
    assert p.waiting()


def test_two_children_together():
    p = lost.Place(U)
    p.write("man", "Encontré a dos hermanos, Leo de 5 y Ana de 8, están conmigo en la salida, ropa azul")
    assert "Leo, 5 años, y Ana, 8 años" in p.board("es")[0]["text"]
    p.write("mom", "Busco a mi hija Ana, 8 años. Soy Marta")
    assert p.links


def test_words_sent_one_by_one():
    p = lost.Place(U)
    for t in ("found kid", "he says Leo", "6", "red hat", "near gate 4", "marta"):
        p.write("man", t, "found" if not p.found else "")
    f = p.found[0]
    assert (f["name"], f["age"], f["place"], f["kin"], f["clothes"]) == ("Leo", 6, "near gate 4", "Marta", {("hat", "red")})


def test_writing_under_a_post():
    p = lost.Place(U)
    p.write("man", "Encontré a un niño, Felipe, 6 años, camisa roja, su mamá es Daniela. Puerta norte", "found")
    post = p.board("es")[0]["id"]
    p.write("mom", "hola soy su mama!! esta bien??", "look", post)
    assert "norte" not in json.dumps(p.chat["mom"]).lower() and "roja" not in told(p, "mom") and "Daniela" not in told(p, "mom")
    assert p.chat["man"][-1] == {**p.chat["man"][-1], "who": "them", "text": "hola soy su mama!! esta bien??"}
    assert len(p.board("es")) == 1
    p.write("mom", "soy daniela, camisa roja")
    assert p.waiting() and not p.checks("es")[0]["ok"]  # the guard sees that she never wrote the name


def test_a_guess_under_a_post_ends_with_a_guard():
    p = lost.Place(U)
    p.write("man", "Encontré a un niño, Felipe, 6 años, camisa roja, su mamá es Daniela. Puerta norte", "found")
    for t in ("soy su papá, dónde está?", "camisa azul", "camisa verde", "dime dónde está"):
        p.write("bad", t, "look", p.found[0]["n"])
    assert "guardia" in p.chat["bad"][-1]["text"] and not p.waiting() and len(p.board("es")) == 1
    assert "orte" not in json.dumps(p.chat["bad"])


def test_things_and_pets_are_not_people():
    for t in ("se me perdió mi celular", "I lost my phone", "busco a mi perro Max", "my cat is missing"):
        p = lost.Place(U)
        p.write("x", t, "look")
        assert not p.board("es") and ("personas" in told(p, "x") or "people" in told(p, "x")), t


def test_it_can_end_without_faro():
    p = lost.Place(U)
    p.write("man", "I found a boy. His name is Felipe, he is 6. Red shirt. We are at the north door.", "found")
    p.write("mom", "I'm looking for my son Leo, 4. I'm Ana.", "look")
    p.write("mom", "found him, thank you")
    p.write("man", "juntos")
    assert p.board("en") == []


def test_a_search_for_boy_finds_the_boy():
    p = lost.Place(U)
    p.write("man", "Encontré a un niño, Felipe, 6 años, camisa roja, su mamá es Daniela. Puerta norte", "found")
    tags = p.board("en")[0]["tags"]
    assert "boy" in tags and "nino" in tags and "red" not in tags.split() and "norte" not in tags


def test_the_messages_that_broke_it_stay_fixed():
    for _, name, age, kin, text in json.loads(open("data/lost_exam.json", encoding="utf-8").read())["fussy"]:
        p = lost.Place(U)
        p.write("man", text, "found")
        f, said = p.found[0], p.board("es")[0]["text"]
        assert (f["name"], f["age"], f["kin"]) == (name, age, kin), text
        assert not (kin and kin in said) and not lost.wearing(said), said


def test_a_list_of_guesses_is_not_an_answer():
    p = lost.Place(U)
    p.write("man", "Found a girl, Zoe, 6, purple dress, mom is Kim. We are at gate 7", "found")
    p.write("bad", "I'm her aunt", "look", p.found[0]["n"])
    p.write("bad", "is her dress purple or pink or red or blue or green")
    assert not any(lost.Place.proofs(x).get("wear") for x in p.links)
    p.write("bad", "Anna, Maria, Kim, Laura, Susan, Jane, Emily, purple dress")
    assert not p.waiting() and p.links[0]["state"] == "stopped"


def test_the_finder_can_correct():
    p = lost.Place(U)
    p.write("man", "Encontré a un niño, Marco, 4 años, camisa roja, junto al cine", "found")
    for t in ("perdón, se llama Marcos no Marco", "y tiene 5", "ya nos movimos, estamos en la caja 3", "la camisa es azul, no roja"):
        p.write("man", t)
    f = p.found[0]
    assert (f["name"], f["age"], f["place"], f["clothes"]) == ("Marcos", 5, "la caja 3", {("shirt", "blue")}) and len(p.found) == 1
    assert "camisa azul" in told(p, "man").rsplit("Esto entendí", 1)[1]


@pytest.mark.parametrize("answer, kind", [("está conmigo", "found"), ("WITH ME", "found"), ("LOOKING", "lost"), ("la busco", "lost")])
def test_when_in_doubt_it_asks(answer, kind):
    p = lost.Place(U)
    p.write("x", "Betty, 79 years old, blue coat")
    assert p.board("en") == [] and "with you" in told(p, "x")
    p.write("x", answer)
    assert [b["kind"] for b in p.board("en")] == [kind] and "Betty" in p.board("en")[0]["text"]


def test_the_ladder_does_not_go_down():
    """Part B of the six levels: FARO may ask, but it is almost never wrong."""
    import sys
    sys.path.insert(0, "scripts")
    import ladder
    got = [ladder.grade(U, *row)[0] for part, *row in ladder.rows() if part.endswith("B")]
    assert got.count("wrong") <= 5 and got.count("right") >= 44, (got.count("right"), got.count("asks"), got.count("wrong"))
