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


def test_the_stories_work_in_both_languages():
    """Every story of the team page, with the texts the page really sends."""
    import json
    import re
    from pathlib import Path
    js = (Path(web.__file__).parent / "static/app.js").read_text()
    js = js[js.index("const SCRIPT = {"):js.index("function el(tag")]
    halves = {"es": js[:js.index("}, en: {")], "en": js[js.index("}, en: {"):]}
    for lang, part in halves.items():
        yes = "yes" if lang == "en" else "si"
        for story in ("reunion", "wrong", "list", "urgent"):
            block = part[part.index(f"  {story}: ["):]
            block = block[:block.index("\n  ],")]
            mails = [(a, json.loads(b)) for a, b in re.findall(r'\["(\w+)", ("(?:[^"\\]|\\.)*")\]', block)]
            c = fresh()
            s = c.post(f"/api/demo/reset?lang={lang}").json()
            assert s["cases"][0]["peril"] == "trapped" and s["cases"][0]["facts"]["language"] == lang
            for who, text in mails:
                s = c.post("/api/demo/mail", json={"sender": who, "text": text, "journal": s["journal"]}).json()
            states = [m["state"] for m in s["matches"]]
            if story == "reunion":
                assert states == ["approval"] and s["matches"][0]["said_yes"], lang
            if story == "wrong":
                assert states == ["declined"] and s["stats"]["reunited"] == 0, (lang, states)
            if story == "list":
                ask = next(m for m in s["matches"] if m["state"] == "approval")  # the visitor presses "Ask them first"
                s = c.post(f"/api/demo/matches/{ask['id']}", json={"action": "ask", "journal": s["journal"]}).json()
                proxy = next(m for m in s["matches"] if m["proxy"])
                s = c.post("/api/demo/mail", json={"sender": mails[-1][0], "text": f"{yes} {proxy['id']}", "journal": s["journal"]}).json()
                assert next(m for m in s["matches"] if m["id"] == proxy["id"])["state"] == "connected", lang
            if story == "urgent":
                assert any(x["facts"]["medical"] and "insulin" in x["text"] and x["priority"] <= 1 for x in s["cases"])
                assert any(x["review"] and "death" in x["review"] for x in s["cases"]), lang


def test_every_reason_has_simple_words_in_both_languages():
    import re
    from pathlib import Path
    root = Path(web.__file__).parent
    said = set()
    for f in ("match.py", "skeptic.py"):
        said |= set(re.findall(r'"((?:[a-z]+ )+[a-z]+)"', (root / f).read_text()))
    js = (root / "static/app.js").read_text()
    for reason in ("first name matches", "surname matches", "age matches", "the middle names differ", "same place mentioned"):
        assert reason in said and js.count(f'"{reason}": "') == 2, reason
    assert js.count("apart: ") == 2
