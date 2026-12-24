"""The place is what a family is told, so it must be whole and must not carry other words. Sentences not used anywhere else."""
import pytest

from faro.understand import read_offline

CASES = [
    ("a salvo en la casa de mi hermana, soy Rosa Luna", "la casa de mi hermana"),
    ("en la colonia nadie ha venido, van tres días sin agua", "la colonia"),
    ("We rode it out in the basement, house stood. The Kowalskis", "the basement"),
    ("Soy Mario Luna, 40 años, estoy bien en la cancha de basquetbol", "la cancha de basquetbol"),
    ("I'm Kate Boyd, 31, I'm safe at the parking garage", "the parking garage"),
    ("Soy Eva Rey, 22, estoy a salvo en zona 7", "zona 7"),
    ("Soy Iván Gil, 33 años, estoy bien en el parque tengo a mi perro", "el parque"),
    ("En el refugio de la iglesia faltan cobijas", "el refugio de la iglesia"),
    ("I'm Paul Hart, 60, safe at 48 Birch Street", "48 Birch Street"),
    ("Soy Luz Mar, 29 años, estoy bien en la fábrica de ropa", "la fábrica de ropa"),
    ("Sou Caio Dias, 30 anos, estou bem no ginásio da escola", "ginásio da escola"),
    ("This is Amy Cho, 25, I'm okay at the bus station", "the bus station"),
    ("Soy Omar Paz, 51, estoy vivo en colonia Las Flores", "colonia Las Flores"),
    ("I'm Neil Ford, 44, safe in the church with my wife", "the church"),
    ("Soy Inés Roa, 38, estoy bien en el hospital y mi hijo también", "el hospital"),
    ("I'm Dana Cole, 34, I'm safe at the north school", "the north school"),
    ("Soy Irene Salas, 34 años, estoy a salvo en la escuela Norte", "la escuela Norte"),
]


@pytest.mark.parametrize("text,place", CASES)
def test_place(text, place):
    assert read_offline(text).location == place


@pytest.mark.parametrize("text", ["No estoy en la escuela Norte, soy Ana Ruiz", "I'm not at the north school, this is Ana Cole", "não estou na escola, sou Ana Reis", "je ne suis pas à la gare, c'est Inès Roy", "we left the hotel, all fine", "mi primo no apareció en la terminal, Luis Vega, 30", "já saímos do prédio, tudo bem"])
def test_where_someone_is_not(text):
    assert not read_offline(text).location


@pytest.mark.parametrize("text,place", [("no puedo salir de la escuela, hay agua", "la escuela"), ("I can't get out of the garage", "the garage"), ("no hay agua en la escuela", "la escuela"), ("ya no estoy en la iglesia, estoy en la cancha", "la cancha"),
                                        ("personne n'est venu au refuge", "refuge"), ("I need some help I am in St. Pierre.", "St. Pierre")])
def test_a_no_that_does_not_deny_the_place(text, place):
    assert read_offline(text).location == place


@pytest.mark.parametrize("text", ["ya nos sacaron del estadio, estamos bien. Los Mejía", "I used to live in the Condor building, I'm fine. Lou Ames", "la escuela está cerrada, los niños están conmigo y bien. Ester Pino", "we were going to go to the shelter, all okay. The Vances",
                                  "j'ai annulé mon voyage à Brest, je vais bien. Anouk Riou", "vi a ponte no jornal, eu estou bem. Guto Reis"])
def test_a_safe_person_gets_a_place_only_if_the_message_puts_her_there(text):
    u = read_offline(text)
    assert u.intent == "safe" and not u.location
