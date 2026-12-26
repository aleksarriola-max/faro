"""Many phones in one place: they share the posts, each one sees only its own messages, and nobody else can come in."""
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from faro import here, web
from faro.understand import Understander

H = {"X-Faro": "1"}
FOUND = "I found a boy. His name is Felipe, he is 6. He is looking for his mom Daniela. He has a red shirt. We are at the north door."


@pytest.fixture
def places(monkeypatch):
    p = here.Places(Understander("", "", ""), here.Memory())
    monkeypatch.setattr(web, "places", p)
    monkeypatch.setattr(web, "OIDC", False)
    return p


def phone():
    return TestClient(web.app, base_url="https://testserver")


def test_two_phones_and_a_guard(places):
    man, mom, guard, other = phone(), phone(), phone(), phone()
    code = guard.post("/api/place", headers=H).json()["code"]
    url = f"/api/place/{code}"
    say = lambda who, text: who.post(url + "?lang=en", json={"text": text}, headers=H).json()
    say(man, FOUND)
    seen = mom.get(url).json()
    assert "Felipe" in seen["board"][0]["text"] and not seen["chat"] and "north" not in json.dumps(seen)
    say(mom, "I'm looking for my son Felipe, 6. I'm Daniela.")
    say(mom, "Is he OK?")
    assert any(m == {"who": "them", "text": "Is he OK?"} for m in man.get(url).json()["chat"])
    say(man, "He is OK. We are upstairs next to the blue tent.")
    assert "upstairs" not in json.dumps(mom.get(url).json())
    assert guard.post(url + "/yes", json={}, headers=H).status_code == 409  # nothing to say yes to yet
    assert say(mom, "a red t-shirt")["state"] == "ready" and guard.get(url).json()["waiting"]
    assert mom.post(url + "/yes", json={}, headers=H).status_code == 403  # nobody says yes to herself
    assert guard.post(url + "/yes", json={}, headers=H).status_code == 200
    got = json.dumps(mom.get(url).json()["chat"])
    assert "north door" in got and "upstairs" in got
    assert other.get(url).json()["chat"] == [] and "north" not in other.get(url).text


def test_a_visitor_needs_no_account_to_try_a_place(places, monkeypatch):
    monkeypatch.setattr(web, "OIDC", True)
    monkeypatch.delenv("FARO_PLACE_SIGNIN", raising=False)
    man, mom, guard = phone(), phone(), phone()
    code = guard.post("/api/place", headers=H).json()["code"]
    man.post(f"/api/place/{code}", json={"text": FOUND}, headers=H)
    for t in ("I'm looking for my son Felipe, 6. I'm Daniela.", "a red shirt"):
        mom.post(f"/api/place/{code}", json={"text": t}, headers=H)
    r = guard.get(f"/api/place/{code}").json()
    assert not r["signin"] and r["checks"]
    assert man.post(f"/api/place/{code}/yes", json={}, headers=H).status_code == 403  # still only the one who opened it
    assert guard.post(f"/api/place/{code}/yes", json={}, headers=H).status_code == 200


def test_the_yes_needs_a_real_sign_in_when_there_is_one(places, monkeypatch):
    monkeypatch.setattr(web, "OIDC", True)
    monkeypatch.setenv("FARO_PLACE_SIGNIN", "1")
    man, mom, guard = phone(), phone(), phone()
    code = guard.post("/api/place", headers=H).json()["code"]
    man.post(f"/api/place/{code}", json={"text": FOUND}, headers=H)
    for t in ("I'm looking for my son Felipe, 6. I'm Daniela.", "a red shirt"):
        mom.post(f"/api/place/{code}", json={"text": t}, headers=H)
    r = guard.get(f"/api/place/{code}").json()
    assert r["waiting"] and r["checks"] == []
    assert guard.post(f"/api/place/{code}/yes", json={}, headers=H).status_code == 401


def test_closed_doors(places):
    c = phone()
    code = c.post("/api/place", headers=H).json()["code"]
    assert c.post("/api/place").status_code == 403 and c.post(f"/api/place/{code}", json={"text": "hi"}).status_code == 403
    assert c.get("/api/place/ZZZZZZZZ").status_code == 404 and c.get("/api/place/nope").status_code == 404
    assert c.post("/api/place/ZZZZZZZZ", json={"text": "hi"}, headers=H).status_code == 404  # writing does not open a place
    assert c.get(f"/api/place/{code}/qr.svg").headers["content-type"].startswith("image/svg") and c.get(f"/p/{code}").status_code == 200


def test_a_place_has_a_limit(places, monkeypatch):
    monkeypatch.setattr(here, "MOST", 3)
    c = phone()
    code = c.post("/api/place", headers=H).json()["code"]
    assert [c.post(f"/api/place/{code}", json={"text": "hello"}, headers=H).status_code for _ in range(4)][-1] == 429


def test_without_a_store_it_is_off(monkeypatch):
    for k in ("KV_REST_API_URL", "UPSTASH_REDIS_REST_URL", "FARO_PLACES"):
        monkeypatch.delenv(k, raising=False)
    assert here.store_from_env() is None
    monkeypatch.setattr(web, "places", here.Places(None, None))
    assert phone().post("/api/place", headers=H).status_code == 503


def test_another_server_reads_the_same_place():
    """Two copies of the server share one store: what one writes, the other plays."""
    rows = {}

    def redis(request):
        out = []
        for cmd, key, *rest in json.loads(request.content):
            if cmd == "RPUSH":
                rows.setdefault(key, []).append(rest[0])
            out.append({"result": rows.get(key, []) if cmd == "LRANGE" else len(rows.get(key, []))})
        return httpx.Response(200, json=out)
    shelf = lambda: here.Redis("https://redis.test", "t", httpx.Client(transport=httpx.MockTransport(redis)))
    u = Understander("", "", "")
    a, b = here.Places(u, shelf()), here.Places(u, shelf())
    code = a.open()
    a.write(code, "man", FOUND)
    assert b.view(code, "mom", "en", False)["board"]
    b.write(code, "mom", "I'm looking for my son Felipe, 6. I'm Daniela.")
    assert a.view(code, "mom", "en", False)["state"] == "asking" and a.view(code, "man", "en", False)["role"] == "finder"


def test_the_reader_wakes_up_while_the_person_reads():
    from fastapi.testclient import TestClient

    from faro import web
    assert TestClient(web.app).get("/api/ready").json() == {"ready": True}


def _place():
    from fastapi.testclient import TestClient

    from faro import web
    web.places = here.Places(web.understander, here.Memory())
    a, b, c, d = (TestClient(web.app, base_url="https://testserver") for _ in range(4))
    return web, a, b, c, d, a.post("/api/place", headers={"X-Faro": "1"}).json()["code"]


def test_the_short_form_gives_a_case_number_at_once_and_keeps_the_secrets(monkeypatch):
    import json
    web, guard, man, mom, other, code = _place()
    H, url = {"X-Faro": "1"}, f"/api/place/{code}"
    got = man.post(url, json={"text": "x", "role": "found", "card": {"child": "boy", "name": "Felipe", "age": 6, "clothes": "camisa roja", "place": "puerta norte", "family": "Daniela"}}, headers=H).json()
    assert got["case"]["case"] == f"{code}-1" and got["case"]["step"] == "alone" and got["chat"][-1]["who"] == "faro"
    seen = json.dumps([other.get(url).json(), guard.get(url).json()])
    assert "Felipe" in seen and not any(x in seen.lower() for x in ("norte", "roja", "daniela", "puerta"))
    her = mom.post(url, json={"text": "x", "role": "look", "card": {"child": "boy", "name": "Felipe", "clothes": "camisa roja", "family": "Daniela"}}, headers=H).json()
    assert her["state"] == "ready" and her["case"]["case"] == f"{code}-2" and "norte" not in json.dumps(her)
    monkeypatch.setattr(web, "OIDC", False)
    assert other.post(url + "/yes", json={}, headers=H).status_code == 403  # not the guard of this place
    assert "norte" not in json.dumps(mom.get(url).json())
    assert guard.post(url + "/yes", json={}, headers=H).status_code == 200
    assert "norte" in json.dumps(mom.get(url).json())


def test_silence_ends_with_a_person():
    import time
    web, guard, man, mom, other, code = _place()
    url = f"/api/place/{code}"
    man.post(url, json={"text": "x", "role": "found", "card": {"name": "Felipe", "age": 6}}, headers={"X-Faro": "1"})
    assert not man.get(url).json()["case"]["late"]
    real = time.time
    try:
        here.time.time = lambda: real() + here.SILENCE + 1
        assert man.get(url).json()["case"]["late"] and not other.get(url).json()["late"]
        if not web.OIDC:
            assert guard.get(url).json()["late"][0]["case"] == f"{code}-1"
    finally:
        here.time.time = real


def test_an_empty_or_odd_form_never_breaks():
    web, guard, man, *_, code = _place()
    for card in ({"age": 200}, {"name": "x" * 99}, {"child": "dog"}):
        assert man.post(f"/api/place/{code}", json={"text": "x", "role": "found", "card": card}, headers={"X-Faro": "1"}).status_code == 422
    got = man.post(f"/api/place/{code}", json={"text": "x", "role": "found", "card": {"clothes": "algo raro"}}, headers={"X-Faro": "1"})
    assert got.status_code == 200 and got.json()["case"] and got.json()["chat"][-1]["who"] == "faro"
