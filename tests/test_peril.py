"""Danger that is not medical: trapped, gas, water coming in. The sentences were written before the rule."""
import pytest

from faro.guide import peril

DANGER = [
    ("Soy Teo Barrera, estoy atrapado en el edificio Central, no puedo abrir la puerta", "help"),
    ("estamos atrapados en el segundo piso, somos 4", "help"),
    ("el techo se cayó y mi papá quedó debajo de los escombros", "help"),
    ("busco a mi hermano Luis Peña, está atrapado en el estacionamiento", "search"),
    ("huele mucho a gas en el pasillo y no podemos salir", "help"),
    ("el agua está subiendo rápido, ya llegó a la cocina", "help"),
    ("se está metiendo el agua a la casa, estamos en la azotea", "help"),
    ("nos quedamos encerrados en el elevador desde anoche", "help"),
    ("we are trapped on the third floor, the stairs are gone", "help"),
    ("my mom is stuck under the rubble, Oak street 12", "help"),
    ("I smell gas and the door won't open", "help"),
    ("water is coming in fast, we are on the roof", "help"),
    ("the river is rising and our car is stuck in the water", "help"),
    ("Looking for my son Tom Reed, 12, he is trapped in the gym", "search"),
    ("hay fuego en el piso de abajo, no podemos bajar", "help"),
    ("the building next door is on fire and we can't get out", "help"),
]
NOT_NOW = [
    ("necesitamos agua y cobijas en la iglesia San Pablo, somos 20", "help"),
    ("we need drinking water for the flood shelter", "help"),
    ("la inundación se llevó todo, necesitamos ropa", "help"),
    ("ya no estoy atrapado, me sacaron los vecinos, necesito cobijas", "help"),
    ("we are not trapped anymore but we need food", "help"),
    ("Soy Ana Ruiz, estuve atrapada pero ya estoy a salvo en la escuela", "safe"),
    ("puedo ayudar a sacar gente atrapada, tengo herramientas", "offer"),
    ("I can bring a truck to clear rubble", "offer"),
    ("busco a mi tía Rosa, vivía junto al río", "search"),
    ("necesitamos gas para cocinar", "help"),
    ("we ran out of gas for the car", "help"),
    ("no hay fuego ni gas, solo nos falta comida", "help"),
    ("the water is off, can someone bring bottles", "help"),
    ("necesito que alguien me ayude con mi perro", "help"),
]


@pytest.mark.parametrize("text,intent", DANGER)
def test_danger_goes_first(text, intent):
    assert peril(text, intent)


@pytest.mark.parametrize("text,intent", NOT_NOW)
def test_the_rest_does_not(text, intent):
    assert peril(text, intent) is None


def test_a_trapped_person_is_above_a_request_for_blankets_and_nobody_forgets_her():
    from faro.demo import Room
    from faro.understand import Understander
    r = Room(Understander())
    s = r.state()
    first = s["cases"][0]
    assert "Teo" in first["text"] and first["peril"] == "trapped" and s["stats"]["urgent"] == 1
    assert [c["id"] for c in r.agent.untaken()] == [first["id"]]
    assert any("principio de la lista" in m["text"] for m in s["boxes"]["teo"] if m["from"] == "faro")
