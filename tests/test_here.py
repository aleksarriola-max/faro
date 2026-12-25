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
    code = man.post("/api/place", headers=H).json()["code"]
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
    assert mom.post(url + "/yes", json={}, headers=H).status_code == 409  # nothing to say yes to yet
    assert say(mom, "a red t-shirt")["state"] == "ready" and guard.get(url).json()["waiting"]
    assert mom.post(url + "/yes", json={}, headers=H).status_code == 403  # nobody says yes to herself
    assert guard.post(url + "/yes", json={}, headers=H).status_code == 200
    got = json.dumps(mom.get(url).json()["chat"])
    assert "north door" in got and "upstairs" in got
    assert other.get(url).json()["chat"] == [] and "north" not in other.get(url).text


def test_the_yes_needs_a_real_sign_in_when_there_is_one(places, monkeypatch):
    monkeypatch.setattr(web, "OIDC", True)
    man, mom, guard = phone(), phone(), phone()
    code = man.post("/api/place", headers=H).json()["code"]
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
