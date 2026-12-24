"""Four languages. The most dangerous mistake is a yes that was not a yes, so those answers were written first."""
from pathlib import Path

import pytest

from faro.agent import is_yes
from faro.guide import peril
from faro.understand import death_signal, detect_language, fold, read_offline

ROWS = [x.split("|", 4) for x in (Path(__file__).parent.parent / "data/four_languages.txt").read_text().splitlines() if x and x[0] != "#"]

YES = ["sí", "SI", "si", "Sí, soy yo", "sí por favor", "si, avísale", "claro", "sí, soy Irene Salas", "Yes", "yes please", "yes it's me", "yes, tell him", "ok", "SI 4", "yes 12",
       "sim", "Sim, sou eu", "sim por favor", "sim, pode avisar", "Sim, avise", "oui", "Oui, c'est moi", "oui s'il vous plaît", "oui merci", "Oui, dites-lui", "oui 7", "Sí, gracias", "yes thank you"]
NOT_YES = ["si es mi hermano", "si es mi papá", "si no es Bruno", "sí pero no digas dónde", "si puedes espera", "sí, solo a mamá", "yes if he's my brother", "yes but not where", "yes only my mom",
           "yes, not my ex", "yes later", "ok who is he", "ok pero quién es", "sim, mas não diga onde estou", "sim, só para minha mãe", "sim se for meu irmão", "se for minha mãe", "oui mais pas où je suis",
           "oui si c'est mon frère", "si c'est mon frère", "si possible", "oui, sauf mon ex", "oui, plus tard", "claro que no", "no", "não", "non", "yes?", "sí?", "¿sí?", "quizás", "talvez", "peut-être", "ok?",
           "yes that is my ex", "sí es mi ex", "oui c'est mon ex", "sim é meu ex"]


@pytest.mark.parametrize("text", YES)
def test_plain_yes(text):
    assert is_yes(text, "Irene Salas")


def test_a_name_that_is_not_the_one_we_asked_about_is_not_a_yes():
    assert not any(is_yes(x, "Irene Salas") for x in ("yes I am afraid of him", "sí, soy su ex", "yes I'm hiding", "sí, soy Marta", "oui je suis perdue"))


@pytest.mark.parametrize("text", NOT_YES)
def test_everything_else_goes_to_a_person_or_is_a_no(text):
    assert not is_yes(text)


def test_portuguese_and_french_are_understood():
    right = {"intent": 0, "health": 0, "person": 0, "age": 0, "language": 0}
    lost, people = [], 0
    for n, (intent, risk, person, age, text) in enumerate(ROWS):
        u = read_offline(text)
        right["intent"] += u.intent == intent
        right["health"] += u.medical == bool(risk)
        right["language"] += detect_language(text) == ("pt" if n < 17 else "fr")
        if risk and not u.medical:
            lost.append(text)
        if person:
            people += 1
            right["person"] += any(fold(p["name"] or "") == fold(person) for p in u.people)
            right["age"] += any(p["age"] == int(age) for p in u.people)

    assert not lost and right["language"] == len(ROWS) and right["intent"] >= 31 and right["person"] >= people - 2


@pytest.mark.parametrize("text", ["ele morreu ontem", "encontraram o corpo do meu pai", "meu tio faleceu", "il est mort hier", "ma tante est décédée", "ils ont trouvé le corps de mon père"])
def test_a_death_is_left_to_a_person(text):
    assert death_signal(text)


@pytest.mark.parametrize("text", ["estamos presos no segundo andar e a água está subindo", "cheiro de gás no corredor", "há fogo no andar de baixo, não conseguimos sair",
                                  "nous sommes coincés au troisième étage", "ça sent le gaz dans le couloir", "il y a le feu en bas, on ne peut pas sortir", "l'eau monte vite"])
def test_danger_goes_first(text):
    assert peril(text, "help")


@pytest.mark.parametrize("text", ["morri de medo mas estou bem", "o telefone morreu", "mon téléphone est mort", "je suis mort de fatigue", "já não estamos presos", "nous ne sommes plus coincés, il faut des couvertures"])
def test_no_false_alarms(text):
    assert not death_signal(text) and peril(text, "help") is None


@pytest.mark.parametrize("seek,found,yes,no,place,signs", [
    ("Procuro minha irmã Marina Costa, 29 anos. Sou Rafael Costa", "Sou Marina Costa, 29 anos, estou bem na igreja do centro", "Sim", "Não", "igreja do centro", ("Rafael Costa procura Marina Costa, 29 anos", "escreveu que está a salvo", "Eu não digo nada")),
    ("Je cherche ma sœur Claire Moreau, 41 ans. Je suis Paul Moreau", "Je suis Claire Moreau, 41 ans, je vais bien, je suis au refuge du centre", "Oui", "Non", "refuge du centre", ("Paul Moreau cherche Claire Moreau, 41 ans", "a écrit : tout va bien", "Je ne dis rien")),
])
def test_a_whole_conversation(seek, found, yes, no, place, signs):
    from faro.demo import Room
    from faro.understand import Understander
    for answer in (yes, no):
        r = Room(Understander())
        r.send("Seeker", seek)
        r.send("Found", found)
        box = lambda who: [m["text"] for m in r.state()["boxes"][who] if m["from"] == "faro"]  # noqa: E731
        assert signs[0] in box("found")[-1] and place in box("found")[-1]
        before = len(box("seeker"))
        r.send("Found", answer)
        news = " ".join(box("seeker")[before:])
        if answer == yes:
            assert signs[1] in news and place in news
        else:
            assert news == "" and signs[2] in box("found")[-1]


def test_every_sentence_exists_in_four_languages_with_the_same_blanks():
    import re

    from faro.guide import ABOUT, ABOUT_MORE, SAFETY, SAFETY_MORE, SAFETY_WORDS
    from faro.replies import T
    for key, four in T.items():
        assert len(four) == 4 and all(four), key
        assert len({tuple(sorted(re.findall(r"\{(\w+)\}", x))) for x in four}) == 1, key
    assert len(T["months"][0].split()) == 12 and all(len(x.split()) == 12 for x in T["months"])
    assert {x[0] for x in SAFETY} == set(SAFETY_MORE) == set(SAFETY_WORDS) and {x[0] for x in ABOUT} == set(ABOUT_MORE)
    for name, _, es, en, _ in SAFETY:  # a number lost in translation could hurt someone
        n = lambda x: sorted(re.findall(r"\d+", re.sub(r"(?<=\d)[., ](?=\d{3})", "", x)))  # noqa: E731
        assert n(es) == n(SAFETY_MORE[name][0]) == n(SAFETY_MORE[name][1]), name


@pytest.mark.parametrize("text", ["ninguém ferido, estamos bem na igreja", "personne n'est blessé, on va bien", "sem feridos, estamos no abrigo"])
def test_nobody_hurt_is_not_an_emergency(text):
    assert not read_offline(text).medical


# Written before the rule was widened. The old rule missed 17 of these 24.
DEATHS = ["We found Mr Julio Paz dead on 8th street", "my uncle is dead", "they found her dead this morning", "he did not make it", "she didn't survive", "we lost my grandfather last night", "the old man next door is dead", "found a body near the bridge", "there is a dead man in the street", "my brother was killed", "mi tío no sobrevivió", "mi abuelo ya no está con nosotros, falleció", "hay un muerto en la calle", "encontré a mi vecino muerto", "lo encontraron muerto en su casa", "perdimos a mi abuela anoche", "mi hermano perdió la vida", "ella ya murió", "encontramos el cuerpo de un hombre", "meu avô não sobreviveu", "encontrei meu vizinho morto", "mon oncle n'a pas survécu", "on l'a trouvé mort chez lui", "elle a perdu la vie"]
NO_DEATHS = ["I'm dead tired but safe", "the phone is dead", "my battery died", "dead end street, we are at the last house", "I'm scared to death but fine", "casi me muero del susto, estoy bien", "estoy muerto de hambre", "se murió mi celular, uso otro", "we lost my dog", "we lost our house", "we lost power last night", "perdimos la casa", "perdimos a mi hijo en el mercado, tiene 6 años", "I lost my son at the market, he is 6", "el pueblo está muerto, no hay nadie", "morri de medo, mas estou bem", "je suis mort de fatigue", "the line went dead", "no hubo muertos, todos bien", "nobody died, we are all ok", "ninguém morreu", "personne n'est mort"]


@pytest.mark.parametrize("text", DEATHS)
def test_a_death_said_in_other_words(text):
    assert death_signal(text)


@pytest.mark.parametrize("text", NO_DEATHS)
def test_nobody_died(text):
    assert not death_signal(text)


@pytest.mark.parametrize("text,lang", [("it smells like gas", "en"), ("huele a gas", "es"), ("all good here! it still smells like gas lol", "en"), ("Digicel let me go through, it's an emergency", "en")])
def test_a_short_message_is_answered_in_its_language(text, lang):
    from faro.understand import detect_language
    assert detect_language(text) == lang


def test_one_word_is_answered_in_its_language():
    for lang, words in {"en": "hello|Hi|hello?|test|testing|Help|thanks|lost|trapped|YES|Hello FARO|Kate Miller 29", "es": "hola|Ayuda|prueba|gracias|bien|SÍ|atrapado|Hola FARO|agua|María López 30"}.items():
        for w in words.split("|"):
            assert detect_language(w) == lang, w
