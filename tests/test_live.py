"""End to end with real processes: a fake Agentboxd, a fake OIDC provider and FARO itself, killed on purpose."""
import base64
import hashlib
import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
import uvicorn
from agentboxd import compute_signature
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from joserfc import jwt
from joserfc.jwk import RSAKey

SECRET = "s" * 40


def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def serve(app):
    p = port()
    server = uvicorn.Server(uvicorn.Config(app, port=p, log_level="error"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.02)
    return p


class World:
    def __init__(self, tmp):
        self.sent, self.keys, self.fail, self.texts, self.inbox = [], set(), False, {}, []
        self.who, self.amr, self.codes, self.asked = "coord@ngo.org", ["pwd", "otp"], {}, {}
        self.key = RSAKey.generate_key(2048, {"kid": "k1"})
        self.db = str(tmp / "faro.db")
        self.mail_port, self.idp_port, self.port = serve(self.agentboxd()), serve(self.idp()), port()
        self.base, self.proc = f"http://127.0.0.1:{self.port}", None

    def agentboxd(self):
        app = FastAPI()

        @app.post("/v1/inboxes/{i}/messages/{m}/reply")
        async def reply(i, m, r: Request):
            if self.fail:
                return JSONResponse({"error": {"code": "down", "message": "down"}}, 503)
            key = r.headers.get("idempotency-key")
            if key not in self.keys:  # what the real service promises
                self.keys.add(key)
                self.sent.append({"to": m, "text": (await r.json())["text"]})
            return JSONResponse({"id": "x"}, 202)

        @app.get("/v1/inboxes/{i}/messages")
        async def listing(i):
            return {"data": self.inbox, "next_cursor": None}

        @app.get("/v1/messages/{m}/attachments/{a}/text")
        async def att(m, a):
            return self.attachment(a)

        @app.get("/v1/{rest:path}")
        async def other(rest: str):
            if "attachments" in rest:
                return self.attachment(rest.split("/attachments/")[1].split("/")[0])
            return JSONResponse({"error": {"code": "nope", "message": rest}}, 404)
        return app

    def attachment(self, a):
        text = self.texts.get(a)
        return {"attachment_id": a, "message_id": "m", "filename": "list.jpg", "content_type": "image/jpeg", "untrusted": True, "offset": 0,
                "total_chars": len(text or ""), "next_offset": None, "text": text, "extraction": {"status": "done" if text else "pending"}}

    def idp(self):
        app = FastAPI()
        base = lambda: f"http://127.0.0.1:{self.idp_port}"  # noqa: E731

        @app.get("/.well-known/openid-configuration")
        def conf():
            b = base()
            return {"issuer": b, "authorization_endpoint": b + "/authorize", "token_endpoint": b + "/token", "jwks_uri": b + "/jwks",
                    "id_token_signing_alg_values_supported": ["RS256"], "code_challenge_methods_supported": ["S256"]}

        @app.get("/jwks")
        def jwks():
            return {"keys": [self.key.as_dict(private=False)]}

        @app.get("/authorize")
        def authorize(r: Request):
            q = dict(r.query_params)
            self.asked = q
            assert q["code_challenge_method"] == "S256"
            code = f"c{len(self.codes)}"
            self.codes[code] = q
            return RedirectResponse(f"{q['redirect_uri']}?code={code}&state={q['state']}")

        @app.post("/token")
        async def token(r: Request):
            f = {k: v[0] for k, v in parse_qs((await r.body()).decode()).items()}
            q = self.codes.pop(f["code"])
            made = base64.urlsafe_b64encode(hashlib.sha256(f["code_verifier"].encode()).digest()).rstrip(b"=").decode()
            if made != q["code_challenge"]:
                return JSONResponse({"error": "invalid_grant"}, 400)
            now = int(time.time())
            tok = jwt.encode({"alg": "RS256", "kid": "k1"}, {"iss": base(), "aud": "cid", "sub": self.who, "email": self.who, "email_verified": True,
                                                             "nonce": q["nonce"], "iat": now, "exp": now + 300, "amr": self.amr}, self.key)
            return {"access_token": "a", "token_type": "Bearer", "id_token": tok}
        return app

    def start(self, **extra):
        env = {**os.environ, "AGENTBOXD_API_KEY": "k", "AGENTBOXD_INBOX_ID": "in1", "AGENTBOXD_WEBHOOK_SECRET": SECRET,
               "AGENTBOXD_BASE_URL": f"http://127.0.0.1:{self.mail_port}", "FARO_DB": self.db, "FARO_INSECURE_COOKIES": "1",
               "SSOJET_ISSUER": f"http://127.0.0.1:{self.idp_port}", "SSOJET_CLIENT_ID": "cid", "SSOJET_CLIENT_SECRET": "sec",
               "SESSION_SECRET": "x" * 40, "FARO_COORDINATORS": "coord@ngo.org,second@ngo.org", "FARO_VIEWERS": "view@ngo.org",
               "FARO_ADMINS": "admin@ngo.org", "FARO_REQUIRE_MFA": "1", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1", **extra}
        self.proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "faro.web:app", "--port", str(self.port), "--log-level", "error"], env=env)
        for _ in range(100):
            try:
                return httpx.get(self.base + "/health", timeout=1, trust_env=False).raise_for_status()
            except httpx.HTTPError:
                time.sleep(0.1)
        raise RuntimeError("FARO did not start")

    def kill(self):
        self.proc.send_signal(signal.SIGKILL)
        self.proc.wait()

    def hook(self, mid, who, text, **kw):
        body = json.dumps({"type": "message.received", "data": {"inbox": {"id": "in1"}, "thread_id": f"t-{who}", "message": {
            "id": mid, "from": f"{who}@x.com", "extracted_text": text, "labels": [], **kw}}}).encode()
        ts = str(int(time.time()))
        return httpx.post(self.base + "/hooks/agentboxd", content=body, trust_env=False,
                          headers={"X-Mailroom-Timestamp": ts, "X-Mailroom-Signature": compute_signature(ts, body, SECRET)}).status_code

    def wait(self, n, seconds=12):
        for _ in range(seconds * 10):
            if len(self.sent) >= n:
                return
            time.sleep(0.1)
        raise AssertionError(f"{len(self.sent)} replies, expected {n}")

    def login(self, who, again=False):
        self.who = who
        c = httpx.Client(base_url=self.base, trust_env=False, headers={"X-Faro": "1"})
        r = c.get("/login" + ("?again=1" if again else ""))
        r = httpx.get(r.headers["location"], trust_env=False)
        back = urlparse(r.headers["location"])
        return c, c.get(f"{back.path}?{back.query}")


@pytest.fixture
def w(tmp_path):
    w = World(tmp_path)
    w.start()
    yield w
    w.kill()


def test_killed_mid_work_answers_everyone_exactly_once(w):
    w.fail = True  # mail service down: replies pile up
    for i in range(20):
        assert w.hook(f"m{i}", f"p{i}", f"Soy Persona{'abcdefghijklmnopqrst'[i]} López, {20 + i} años, estoy bien") == 204
    w.kill()  # no goodbye
    assert w.sent == []
    w.fail = False
    import sqlite3
    db = sqlite3.connect(w.db)
    db.execute("UPDATE outbox SET next_at=0")  # stand in for the minutes a retry would wait
    db.commit()
    db.close()
    w.start()
    w.hook("m3", "p3", "duplicate delivery")
    w.wait(20)
    time.sleep(1)
    assert sorted(x["to"] for x in w.sent) == sorted(f"m{i}" for i in range(20))


def test_mail_lost_while_asleep_is_found_by_polling(tmp_path):
    w = World(tmp_path)
    w.inbox = [{"id": "lost", "thread_id": "t", "from": "a@x.com", "extracted_text": "Soy Ana Ruiz, 30 años, estoy bien", "labels": [], "direction": "inbound"}]
    w.start()
    try:
        w.wait(1)
        assert w.sent[0]["to"] == "lost"
    finally:
        w.kill()


def test_photo_of_a_shelter_list(w):
    w.hook("s1", "hija", "Busco a mi papá Ramón Escobar, 71 años. Soy Lidia Escobar")
    w.wait(1)
    w.texts["att1"] = "Refugio Escuela Norte\n1. Escobar, Ramón, 71\n2. Fuentes, Delia, 40\n3. Pinto, Hugo, 12"
    w.hook("s2", "refugio", "Le mando foto de la lista", attachments=[{"id": "att1", "filename": "list.jpg", "content_type": "image/jpeg"}])
    w.wait(2)
    c, r = w.login("coord@ngo.org")
    m = c.get("/api/live/state").json()["matches"][0]
    assert m["found_person"]["name"] == "Ramón Escobar" and m["state"] == "approval"
    assert c.post(f"/api/live/matches/{m['id']}", json={"action": "ask"}).status_code == 200
    w.wait(3)
    assert "pregúntale cara a cara" in w.sent[-1]["text"]
    w.hook("s3", "refugio", f"SI {m['id']}")
    w.wait(5)
    told = next(x for x in w.sent if x["to"] == "s1" and "Otra persona escribió" in x["text"])
    assert "Ramón Escobar" in told["text"]


def test_roles_step_up_and_two_person_rule(w):
    anon = httpx.get(w.base + "/api/live/state", trust_env=False)
    assert anon.status_code == 401
    assert w.login("stranger@evil.org")[1].status_code == 403
    w.amr = ["pwd"]
    assert w.login("coord@ngo.org")[1].status_code == 403  # no second factor
    w.amr = ["pwd", "otp"]

    w.hook("a", "rosa", "Busco a mi hijo Diego Torres, 14 años. Soy Rosa Torres")
    w.hook("b", "diego", "Soy Diego Torres, 14 años, estoy bien en el refugio Norte. Mi número 5555-1234")
    w.wait(3)
    w.hook("c", "diego", "si")
    w.wait(4)

    v, _ = w.login("view@ngo.org")
    seen = v.get("/api/live/state").json()
    assert "Norte" not in json.dumps(seen) and "5555-1234" not in json.dumps(seen)
    mid = seen["matches"][0]["id"]
    assert v.post(f"/api/live/matches/{mid}", json={"action": "approve"}).status_code == 403

    one, _ = w.login("coord@ngo.org")
    state = one.get("/api/live/state").json()
    assert "5555-1234" not in json.dumps(state)
    cid = next(x["id"] for x in state["cases"] if x["has_contact"])
    assert one.post(f"/api/live/cases/{cid}/contact").json()["contact"] == "5555-1234"
    assert one.post(f"/api/live/matches/{mid}", json={"action": "approve"}).json()["matches"][0]["state"] == "approval"
    assert one.post(f"/api/live/matches/{mid}", json={"action": "approve"}).status_code == 409  # same person cannot sign twice
    two, _ = w.login("second@ngo.org")
    assert two.post(f"/api/live/matches/{mid}", json={"action": "approve"}).json()["matches"][0]["state"] == "connected"
    w.wait(6)

    admin, _ = w.login("admin@ngo.org")
    xml = admin.get("/api/live/export.pfif").text
    assert "believed_alive" in xml and "Norte" not in xml and "5555-1234" not in xml
    assert two.get("/api/live/export.pfif").status_code == 403
    trail = admin.get("/api/live/audit").json()
    assert trail["intact"] and {"signed in", "sign-in refused", "contact details opened", "exported PFIF"} <= {x["action"] for x in trail["lines"]}
    assert "Diego" not in json.dumps(trail)


def test_old_session_must_sign_in_again_to_decide(tmp_path):
    w = World(tmp_path)
    w.start(FARO_FRESH_MINUTES="0")
    try:
        c, _ = w.login("coord@ngo.org")
        time.sleep(1.1)
        assert c.get("/api/live/state").status_code == 200
        assert c.post("/api/live/matches/1", json={"action": "approve"}).status_code == 401
        w.login("coord@ngo.org", again=True)
        assert w.asked["prompt"] == "login"
    finally:
        w.kill()


def test_forged_state_and_missing_header_are_refused(w):
    c = httpx.Client(base_url=w.base, trust_env=False)
    assert c.get("/callback?code=x&state=y").status_code == 401
    c, _ = w.login("coord@ngo.org")
    assert c.post("/api/live/cases/1", json={"intent": "safe"}, headers={"X-Faro": "0"}).status_code == 403


def test_maritime_contract(w):
    r = httpx.post(w.base + "/chat", json={"message": "hi", "source": "scheduled", "conversation_id": "c"}, trust_env=False).json()
    assert "awake" in r["response"]
    s = httpx.get(w.base + "/schedules", trust_env=False).json()
    assert s[0]["cron"] == "0 * * * *"
    w.fail = True
    w.hook("z", "z", "Soy Zoe Paz, estoy bien")
    time.sleep(1)
    assert httpx.get(w.base + "/schedules", trust_env=False).json()[0]["cron"] == "*/5 * * * *"


def test_tampering_with_the_trail_shows(tmp_path):
    from faro.store import Store
    s = Store(str(tmp_path / "a.db"))
    with s.db:
        for i in range(5):
            s.audit(i, "c", "match connected", i, "")
    assert s.verify_audit() is None
    with s.db:
        s.db.execute("UPDATE audit SET actor='someone else' WHERE id=3")
    assert s.verify_audit() == 3


def test_numbers_on_the_site_match_the_published_results():
    import re
    from pathlib import Path
    root = Path(__file__).parent.parent
    html = (root / "faro/static/home.html").read_text()
    shown = lambda i: int(re.search(rf'id="{i}">([^<]+)<', html).group(1).replace(",", ""))  # noqa: E731
    r = json.loads((root / "docs/simulation-misread0-careless1.json").read_text())
    assert [shown(i) for i in ("l-right", "f-right", "l-wrong", "f-wrong", "l-liar", "f-liar")] == [
        r["list search: families who see the right person"], r["reunited"], r["list search: families who see a stranger"], r["told about the wrong person"],
        r["list search: impostors who see the person"], r["impostors told"]]
    assert "3,167" in html and r["families searching for someone who reported"] == 3167 and "out of 301" in html and r["list search: impostors"] == 301
    real = json.loads((root / "docs/real-messages.json").read_text())
    assert shown("acc") == real["marked by FARO"] and f"{real['messages']:,} messages" in html and f"In {real['hurt, sick or trapped']} of them" in html


def test_the_practice_desk_needs_a_real_sign_in_and_signs_the_record(tmp_path):
    """The public site has no team and no real mail: whoever signs in gets a desk with made-up people, and nothing else."""
    w = World(tmp_path)
    w.start(AGENTBOXD_API_KEY="", SESSION_SECRET="", FARO_REQUIRE_MFA="")
    try:
        anon = httpx.Client(base_url=w.base, trust_env=False)
        assert anon.get("/practice").headers["location"] == "/login"
        assert anon.get("/api/demo/state").json()["signin"] is True
        c, r = w.login("judge@ngo.org")
        assert r.headers["location"] == "/practice" and c.get("/practice").status_code == 200
        s = c.post("/api/demo/reset?lang=en").json()
        assert s["user"] == "judge@ngo.org" and s["signin"] is False
        trapped = next(x["id"] for x in s["cases"] if "trapped" in x["text"])
        s = c.post(f"/api/demo/cases/{trapped}/take", json={"journal": s["journal"]}).json()
        assert any(a["actor"] == "judge@ngo.org" for a in s["audit"])
        other, _ = w.login("second@ngo.org")
        assert "judge@ngo.org" not in other.get("/api/demo/state").text
        assert c.get("/api/live/state").status_code in (401, 503)  # the real panel stays closed
    finally:
        w.kill()
