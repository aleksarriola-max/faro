"""The public demo runs on machines that sleep and are replaced. The visitor must not notice."""
from fastapi.testclient import TestClient

from faro import web


def fresh():
    return TestClient(web.app, base_url="https://testserver")


def seen(s):
    return ([(c["id"], c["priority"], c["facts"]["intent"], c["taken_by"], c["status"]) for c in s["cases"]],
            [(m["id"], m["state"], m["approvals"]) for m in s["matches"]], {k: [x["text"] for x in v] for k, v in s["boxes"].items()})


def test_every_step_can_land_on_a_machine_that_never_saw_the_visitor():
    one = fresh()
    s = t = None
    steps = [("mail", {"sender": "Rosa", "text": "Busco a mi hijo Diego Torres, 14 años. Soy Rosa Torres"}),
             ("mail", {"sender": "Diego", "text": "soy Diego Torres, 14 años, estoy bien en el refugio de la escuela"}),
             ("mail", {"sender": "Diego", "text": "sí"}),
             ("take", None), ("approve", None), ("intent", None)]
    one.post("/api/demo/reset")
    journal = None
    for kind, body in steps:
        body = dict(body or {})
        path = "/api/demo/mail"
        if kind == "take":
            path = f"/api/demo/cases/{s['cases'][0]['id']}/take"
        if kind == "approve":
            path, body = f"/api/demo/matches/{next(m['id'] for m in s['matches'] if m['state'] == 'approval')}", {"action": "approve"}
        if kind == "intent":
            path, body = f"/api/demo/cases/{s['cases'][-1]['id']}", {"intent": "help"}
        a = one.post(path, json=body)
        assert a.status_code == 200, a.text
        s = a.json()
        b = fresh().post(path, json={**body, "journal": journal}) if journal else None
        if b is not None:
            t = b.json()
            assert seen(t) == seen(s), kind
        journal = s["journal"]
    assert any(m["state"] == "connected" for m in t["matches"])


def test_a_broken_or_huge_visit_is_refused_or_cut():
    c = fresh()
    assert c.post("/api/demo/mail", json={"sender": "A", "text": "hola", "journal": {"start": "x", "events": [1]}}).status_code == 400
    long = {"start": 0, "events": [[0, "mail", "A", "hola " * 9]] * 500 + [[0, "__init__"]]}
    r = c.post("/api/demo/mail", json={"sender": "A", "text": "hola", "journal": long})
    assert r.status_code == 429
