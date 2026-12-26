"""HTTP surface: the Agentboxd webhook, the public sandbox and the coordination panel behind SSOJet."""
from __future__ import annotations

import hashlib
import io
import json
import logging
import os
import re
import secrets
import threading
import time
from collections import OrderedDict
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import segno
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.sessions import SessionMiddleware

from . import demo, here, letters, lost
from .agent import Agent
from .export import pfif
from .mail import EVENTS, AgentboxdMail, LocalMail, normalize
from .store import Store
from .understand import Understander

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("faro.web")
STATIC = Path(__file__).parent / "static"
env = os.environ.get

understander = Understander(env("FARO_MODEL_URL", ""), env("FARO_MODEL_NAME", ""), env("FARO_MODEL_KEY", ""), shadow=env("FARO_MODEL_SHADOW") == "1")
threading.Thread(target=lambda: understander("hola"), daemon=True).start()  # the reader wakes up while the visitor reads the first words
OIDC = all(env(k) for k in ("SSOJET_ISSUER", "SSOJET_CLIENT_ID", "SSOJET_CLIENT_SECRET"))
# Every copy of this server must read the same cookies. Without a secret of its own, it makes one from the sign-in secret.
SESSION = env("SESSION_SECRET") or (hashlib.sha256(b"faro session " + env("SSOJET_CLIENT_SECRET").encode()).hexdigest() if OIDC else secrets.token_hex(32))
ROLES = ("viewer", "coordinator", "admin")  # each one can do everything the previous one can
PEOPLE = {e.strip().lower(): role for role in ROLES for e in env(f"FARO_{role.upper()}S", "").split(",") if e.strip()}
FRESH = int(env("FARO_FRESH_MINUTES", "30")) * 60  # decisions about people need a recent sign-in
REQUIRE_MFA = env("FARO_REQUIRE_MFA") == "1"
RETENTION = int(env("FARO_RETENTION_DAYS", "30"))
LIVE_ADDRESS = env("FARO_ADDRESS", "")
ALERT_TO = [e.strip() for e in env("FARO_ALERT_EMAILS", "").split(",") if e.strip()]

live: Agent | None = None
places = here.Places(understander, here.store_from_env())  # one place, many phones, live
test_mail = letters.from_env(understander)  # real email to try FARO, each person alone with a made-up family
wake = threading.Event()
stop = threading.Event()


def start_live() -> Agent | None:
    if not (env("AGENTBOXD_API_KEY") and env("AGENTBOXD_INBOX_ID") and env("AGENTBOXD_WEBHOOK_SECRET")):
        log.warning("Agentboxd is not configured: only the sandbox is available")
        return None
    path = env("FARO_DB", "data/faro.db")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return Agent(Store(path), understander, AgentboxdMail(env("AGENTBOXD_INBOX_ID"), env("AGENTBOXD_WEBHOOK_SECRET")),
                 retention_days=RETENTION, minor_approvals=2, alert_to=ALERT_TO, panel=env("FARO_URL", "").rstrip("/") + "/coordination" if env("FARO_URL") else "")


def worker():
    """Webhook first, polling as the safety net: a webhook lost while the machine slept is still answered."""
    polled = 0.0
    while not stop.is_set():
        try:
            if time.time() - polled > 60:
                polled = time.time()
                for m in live.mail.missed(lambda i: live.s.row("SELECT 1 x FROM inbox WHERE id=?", i)):
                    live.receive(m)
        except Exception as e:
            log.warning("poll failed: %s", type(e).__name__)
        try:
            live.work()
        except Exception:
            log.exception("worker pass failed")
        wake.wait(5)
        wake.clear()


@asynccontextmanager
async def lifespan(_):
    global live
    live = start_live()
    if live:
        threading.Thread(target=worker, daemon=True).start()
    yield
    stop.set()
    wake.set()


app = FastAPI(title="FARO", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(SessionMiddleware, secret_key=SESSION, max_age=8 * 3600,
                   same_site="lax", https_only=env("FARO_INSECURE_COOKIES") != "1")

app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.middleware("http")
async def headers(request: Request, call_next):
    r = await call_next(request)
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "DENY"
    r.headers["Referrer-Policy"] = "no-referrer"
    r.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
    if request.url.path.startswith("/api/"):
        r.headers["Cache-Control"] = "no-store"
    return r


# ---------------------------------------------------------------------------- mail in

@app.post("/hooks/agentboxd")
async def agentboxd_hook(request: Request):
    if not live:
        raise HTTPException(503, "mail is not configured")
    body = await request.body()
    if not live.mail.verify(request.headers, body):
        raise HTTPException(401, "bad signature")
    event = json.loads(body)
    data = event.get("data") or {}
    if event.get("type") in EVENTS and (data.get("inbox") or {}).get("id") == live.mail.inbox_id and (data.get("message") or {}).get("id"):
        mail = normalize({"thread_id": data.get("thread_id"), **data["message"]}, live.mail.inbox_id)
        if mail:
            live.receive(mail)  # on disk before we answer; the slow work happens in the worker
    wake.set()
    return Response(status_code=204)


@app.post("/hooks/letters")
async def letters_hook(request: Request):
    if not test_mail:
        raise HTTPException(503, "mail is not configured")
    body = await request.body()
    if not test_mail.verify(request.headers, body):
        raise HTTPException(401, "bad signature")
    event = json.loads(body)
    data = event.get("data") or {}
    if event.get("type") in EVENTS and (data.get("message") or {}).get("id"):
        # Answered before we say "received": if anything fails here, Agentboxd delivers the same email again, and the fixed key stops a second answer.
        log.info("test letter: %s", await run_in_threadpool(test_mail.receive, {"thread_id": data.get("thread_id"), **data["message"]}, (data.get("inbox") or {}).get("id")))
    return Response(status_code=204)


@app.get("/health")
def health():
    out = {"ok": True, "mail": bool(live), "test_mail": bool(test_mail), "model": understander.name}
    if live:  # anyone can note this value today and check tomorrow that the past was not rewritten
        out["audit_head"] = live.s.head()
        late = live.untaken()
        out["oldest_untaken_emergency_minutes"] = int((time.time() - late[0]["created"]) // 60) if late else 0
        if understander.stats:
            out["reader"] = dict(understander.stats)
    return out


# Maritime contract for custom containers: /chat for messages, /schedules for the times to wake the machine.

class Chat(BaseModel):
    message: str = ""
    source: str = ""


@app.post("/chat")
def chat(body: Chat):
    """Scheduled wakes and operators land here. It answers with totals only, never with people."""
    if not live:
        return {"response": "FARO is running. Mail is not connected yet; the public demo works."}
    wake.set()
    s = live.snapshot()
    q, t = s["queue"], s["stats"]
    return {"response": f"FARO is awake. {t['urgent']} urgent, {t['searching']} searching, {t['reunited']} reunited. "
                        f"{q['waiting']} messages to read, {q['unsent']} replies to send, {q['failed']} failed."}


@app.get("/schedules")
def schedules():
    """Timers stop while the machine sleeps, so unanswered work asks for a wake-up: often if there is any, hourly if not."""
    busy = False
    if live:
        n = live.s.row("SELECT (SELECT count(*) FROM inbox WHERE status='new')+(SELECT count(*) FROM outbox WHERE status='new')"
                       "+(SELECT count(*) FROM matches WHERE state IN ('queued','asked')) n")["n"]
        busy = n > 0 or bool(live.untaken())
    return [{"id": "faro-work", "cron": "*/5 * * * *" if busy else "0 * * * *", "tz": "UTC", "prompt": "Check mail and retries", "enabled": True}]


# ---------------------------------------------------------------------------- shared shapes

class Visit(BaseModel):
    journal: dict | None = None  # what this visitor did so far, kept by their own page


class DemoMail(Visit):
    sender: str = Field(min_length=1, max_length=40)
    text: str = Field(min_length=1, max_length=2000)


class Correction(Visit):
    intent: str | None = None
    medical: bool | None = None
    clear_review: bool = False


class Decision(Visit):
    action: str


# ---------------------------------------------------------------------------- public sandbox

rooms: OrderedDict[str, demo.Room] = OrderedDict()
rooms_lock = threading.Lock()


def room(request: Request, journal: dict | None = None, lang: str = "es") -> demo.Room:
    """Each visitor gets a private copy with fictional people. Nothing here touches real mail.
    If this server does not know the visitor, or knows an older visit, the journal rebuilds the room."""
    rid, who = request.session.get("room"), request.session.get("user") or "coordinator"
    with rooms_lock:
        known = rooms.get(rid)
        if known is None or known.who != who or (journal and journal != json.loads(json.dumps(known.journal))):
            try:
                known = demo.Room.replay(understander, journal, who) if journal else demo.Room(understander, lang=lang, who=who)
            except (KeyError, TypeError, ValueError):
                raise HTTPException(400, "That visit cannot be read. Start it over.") from None
            rid = rid if rid in rooms else secrets.token_urlsafe(16)
            request.session["room"] = rid
            rooms[rid] = known
            while len(rooms) > 500:  # a room weighs little, and a dropped one is rebuilt from its journal
                rooms.popitem(last=False)
        rooms.move_to_end(rid)
        return known


def desk(request: Request, r: demo.Room) -> dict:
    who = request.session.get("user")
    return {**r.state(), "address": LIVE_ADDRESS, "user": who or "", "signin": bool(OIDC and not live and not who)}


@app.get("/api/demo/state")
def demo_state(request: Request, lang: str = "es"):
    return desk(request, room(request, lang=lang))


@app.post("/api/demo/mail")
def demo_mail(body: DemoMail, request: Request):
    r = room(request, body.journal)
    if not r.send(body.sender, body.text):
        raise HTTPException(429, "This demo room is full. Start it over to keep writing.")
    return desk(request, r)


@app.post("/api/demo/reset")
def demo_reset(request: Request, lang: str = "es"):
    with rooms_lock:
        rooms.pop(request.session.get("room"), None)
    return desk(request, room(request, lang=lang))


@app.post("/api/demo/cases/{cid}")
def demo_correct(cid: int, body: Correction, request: Request):
    r = room(request, body.journal)
    return act(r.agent, r.correct(cid, body.model_dump(exclude={"journal"})), lambda: desk(request, r))


@app.post("/api/demo/cases/{cid}/contact")
def demo_contact(cid: int, request: Request, body: Visit | None = None):
    found = room(request, body and body.journal).agent.reveal(cid, "coordinator")
    if not found:
        raise HTTPException(404, "That case no longer exists.")
    return found


@app.post("/api/demo/cases/{cid}/take")
def demo_take(cid: int, request: Request, body: Visit | None = None):
    r = room(request, body and body.journal)
    return act(r.agent, r.take(cid), lambda: desk(request, r))


@app.post("/api/demo/matches/{mid}")
def demo_decide(mid: int, body: Decision, request: Request):
    r = room(request, body.journal)
    return act(r.agent, r.decide(mid, body.action), lambda: desk(request, r))


def act(agent: Agent, ok: bool, state):
    if not ok:
        raise HTTPException(409, "That item already changed. The list is up to date now.")
    if isinstance(agent.mail, LocalMail):
        agent.work()
    else:
        wake.set()
    return state()


# ---------------------------------------------------------------------------- coordination, behind SSOJet

oauth = None
if OIDC:
    from authlib.integrations.starlette_client import OAuth
    oauth = OAuth()
    oauth.register("ssojet", client_id=env("SSOJET_CLIENT_ID"), client_secret=env("SSOJET_CLIENT_SECRET"),
                   server_metadata_url=env("SSOJET_ISSUER").rstrip("/") + "/.well-known/openid-configuration",
                   client_kwargs={"scope": "openid profile email", "code_challenge_method": "S256",
                                  "token_endpoint_auth_method": "client_secret_post"})


def member(request: Request, need: str = "viewer", fresh: bool = False) -> str:
    """Closed by default: no SSO configured, or not on a list, means no access. The role is read on every request,
    so taking someone off the list locks them out at once."""
    who = request.session.get("user")
    role = PEOPLE.get(who or "")
    if not OIDC or not role:
        raise HTTPException(401, "Sign in to open the coordination panel.")
    if ROLES.index(role) < ROLES.index(need):
        raise HTTPException(403, f"Your role is {role}. This needs {need}.")
    if fresh and time.time() - request.session.get("at", 0) > FRESH:
        raise HTTPException(401, "Confirm it is you: sign in again to decide about a person.")
    if request.method != "GET" and request.headers.get("x-faro") != "1":
        raise HTTPException(403, "Missing request header.")
    if not live:
        raise HTTPException(503, "Mail is not configured on this server.")
    return who


@app.get("/login")
async def login(request: Request, again: int = 0):
    if not oauth:
        return JSONResponse({"detail": "Coordinator sign-in is not configured on this server."}, 503)
    return await oauth.ssojet.authorize_redirect(request, env("SSOJET_REDIRECT_URI") or (letters.site_url() and letters.site_url() + "/callback") or str(request.url_for("callback")),
                                                **({"prompt": "login", "max_age": 0} if again else {}))


@app.get("/callback", name="callback")
async def callback(request: Request):
    if not oauth:
        raise HTTPException(503)
    try:
        token = await oauth.ssojet.authorize_access_token(request)
    except Exception as e:
        log.warning("sign-in failed: %s", type(e).__name__)
        raise HTTPException(401, "Sign-in did not finish. Open /login to try again.")
    info = token.get("userinfo") or {}
    if not info.get("email"):  # some providers leave the email out of the signed token
        try:
            more = dict(await oauth.ssojet.userinfo(token=token))
            info = {**more, **info} if more.get("sub") == info.get("sub") else info
        except Exception as e:
            log.warning("no user details: %s", type(e).__name__)
    email = (info.get("email") or "").lower()
    methods = {str(x).lower() for x in info.get("amr") or []}
    mfa = bool(methods & {"mfa", "otp", "totp", "hwk", "swk", "webauthn", "passkey", "sms"}) or info.get("mfa_verified") is True
    # With real mail only people on the list come in. Without it this door leads to a practice desk: made-up people, one private room each.
    allowed = bool(email) and (email in PEOPLE or not live) and info.get("email_verified") is not False and (mfa or not REQUIRE_MFA)
    if live:
        with live.s.lock, live.s.db:
            live._audit("signed in" if allowed else "sign-in refused", None, "with a second factor" if mfa else "second factor not reported", email or "unknown")
    if not allowed:
        raise HTTPException(403, "This account cannot open the panel. Ask an administrator to add it, and use a second factor.")
    room_open = {k: request.session[k] for k in ("letters", "kind", "phone", "place") if k in request.session and not live}
    request.session.clear()
    request.session.update(room_open)
    request.session["user"], request.session["at"] = email, int(time.time())
    back = request.session.pop("place", None)
    return RedirectResponse("/coordination" if live else f"/p/{back}" if back else "/#letters" if "letters" in room_open else "/practice")


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return {"ok": True}


def live_view(who: str) -> dict:
    role = PEOPLE[who]
    return {**live.snapshot(places=role != "viewer"), "user": who, "role": role, "address": LIVE_ADDRESS}


@app.get("/api/live/state")
def live_state(request: Request):
    return live_view(member(request))


@app.post("/api/live/cases/{cid}")
def live_correct(cid: int, body: Correction, request: Request):
    who = member(request, "coordinator")
    return act(live, live.correct(cid, who, **body.model_dump()), lambda: live_view(who))


@app.post("/api/live/cases/{cid}/contact")
def live_contact(cid: int, request: Request):
    who = member(request, "coordinator", fresh=True)  # the door first: without mail there is no desk behind it
    found = live.reveal(cid, who)
    if not found:
        raise HTTPException(404, "That case no longer exists.")
    return found


@app.post("/api/live/cases/{cid}/take")
def live_take(cid: int, request: Request):
    who = member(request, "coordinator")
    return act(live, live.take(cid, who), lambda: live_view(who))


@app.post("/api/live/matches/{mid}")
def live_decide(mid: int, body: Decision, request: Request):
    who = member(request, "coordinator", fresh=True)
    return act(live, live.decide(mid, body.action, who), lambda: live_view(who))


@app.get("/api/live/export.pfif")
def live_export(request: Request):
    who = member(request, "admin", fresh=True)
    with live.s.lock, live.s.db:
        live._audit("exported PFIF", None, "", who)
    return Response(pfif(live, env("FARO_DOMAIN", request.url.hostname or "faro"), RETENTION), media_type="application/xml",
                    headers={"Content-Disposition": "attachment; filename=faro.pfif.xml"})


@app.get("/api/live/audit")
def live_audit(request: Request):
    member(request, "admin")
    broken = live.s.verify_audit()
    return {"intact": broken is None, "first_broken_line": broken, "head": live.s.head(), "lines": live.s.rows("SELECT * FROM audit ORDER BY id")}


# ---------------------------------------------------------------------------- pages

@app.get("/")
def home(request: Request):
    # A shared link only shows its picture when the address is complete.
    host = request.headers.get("host", "")
    site = f"{request.headers.get('x-forwarded-proto', request.url.scheme)}://{host}" if re.fullmatch(r"[A-Za-z0-9.-]+(:\d+)?", host) else ""
    site = site if site.startswith(("http://", "https://")) else ""
    return HTMLResponse((STATIC / "home.html").read_text(encoding="utf-8").replace("{site}", site))


@app.get("/demo")
def demo_page():
    return FileResponse(STATIC / "demo.html")


@app.get("/you")
def you_page():
    return RedirectResponse("/")  # the scene is now the first screen


@app.get("/api/ready")
def ready():
    """The page asks for this while the person reads: the reader wakes up before the first message."""
    understander("Hello")
    return {"ready": True}


@app.get("/api/address")
def address():
    if live or not test_mail:
        return {"address": LIVE_ADDRESS, "test": False, "places": bool(places.store)}
    try:
        return {"address": test_mail.ready()["address"], "test": True, "signin": OIDC, "places": bool(places.store)}
    except Exception as e:
        log.warning("the test mailbox does not answer: %s", type(e).__name__)
        return {"address": "", "test": True, "places": bool(places.store)}


# The first screen: the lost child, with the same code that answers the real emails. The page sends the whole story each time; nothing is kept.

class Said(BaseModel):
    who: Literal["finder", "family", "team"]
    text: str = Field("", max_length=600)
    to: int | None = None


class Story(BaseModel):
    letters: list[Said] = Field(min_length=1, max_length=40)


@app.post("/api/lost")
def lost_child(body: Story, request: Request, lang: str = "en"):
    only_from_the_page(request)
    lang = "es" if lang == "es" else "en"
    place, steps = lost.Place(understander), []
    for m in body.letters:
        out = place.sign() if m.who == "team" else place.write(m.who, m.text, {"finder": "found", "family": "look"}[m.who], m.to)
        steps.append({"mail": lost.emails(place, out), "board": place.board(lang), "checks": place.checks(lang), "kept": place.kept(lang), "chat": {k: [{"who": m["who"], "text": m["text"]} for m in v] for k, v in place.chat.items()}, "state": place.links[-1]["state"] if place.links else ""})
    return {"steps": steps}


# The same story with real phones. Whoever opens the code is in that place; each phone is one person, known only by a random number in its own cookie.

class Card(BaseModel):
    """The short form. Every box can stay empty except that one of them says something."""
    child: Literal["", "boy", "girl", "adult"] = ""
    name: str = Field("", max_length=60)
    age: int | None = Field(None, ge=0, le=115)
    clothes: str = Field("", max_length=120)
    place: str = Field("", max_length=120)
    family: str = Field("", max_length=60)


class Word(BaseModel):
    text: str = Field(min_length=1, max_length=600)
    role: Literal["", "found", "look"] = ""
    to: int | None = None
    card: Card | None = None


def phone_id(request: Request) -> str:
    return request.session.setdefault("phone", secrets.token_hex(8))


def place_signin() -> bool:
    """A test place belongs to whoever opened it, so visitors need no account. A real one sets FARO_PLACE_SIGNIN=1."""
    return bool(OIDC) and os.getenv("FARO_PLACE_SIGNIN") == "1"


def in_place(code: str, request: Request, lang: str) -> dict:
    try:
        return {"code": code, **places.view(code, phone_id(request), "es" if lang == "es" else "en", guard=bool(request.session.get("user")) or not place_signin()), "user": request.session.get("user") or "", "signin": place_signin(), "places": bool(places.store)}
    except KeyError:
        raise HTTPException(404, "This place is closed. Open a new one.")


def place_code(code: str) -> str:
    if not places.store or not re.fullmatch(rf"[{here.CODE}]{{8}}", code):
        raise HTTPException(404, "This place is closed. Open a new one.")
    return code


@app.post("/api/place")
def place_open(request: Request):
    only_from_the_page(request)
    if not places.store:
        raise HTTPException(503, "This server has no shared memory.")
    return {"code": places.open(phone_id(request))}


@app.get("/api/place/{code}")
def place_state(code: str, request: Request, lang: str = "en"):
    return in_place(place_code(code), request, lang)


@app.post("/api/place/{code}")
def place_write(code: str, body: Word, request: Request, lang: str = "en"):
    only_from_the_page(request)
    try:
        places.write(place_code(code), phone_id(request), body.text, role=body.role, to=body.to, card=body.card.model_dump() if body.card and body.role else None)
    except KeyError:
        raise HTTPException(404, "This place is closed. Open a new one.")
    except here.Full:
        raise HTTPException(429, "Too many messages in this place. Open a new one.")
    return in_place(code, request, lang)


@app.post("/api/place/{code}/yes")
def place_sign(code: str, request: Request, lang: str = "en"):
    only_from_the_page(request)
    if place_signin() and not request.session.get("user"):
        raise HTTPException(401, "Sign in to say yes.")
    place, _ = places.play(place_code(code))
    if not places.is_guard(code, phone_id(request)):  # any account can sign in; only who opened the place is its guard
        raise HTTPException(403, "Only the guard who opened this place can say yes.")
    if not place.waiting():
        raise HTTPException(409, "Nobody is waiting for a yes.")
    x = place.waiting()[0]
    if phone_id(request) in (x["lost"]["sender"], x["found"]["sender"]):
        raise HTTPException(403, "Another person has to say yes.")
    places.write(code, phone_id(request), sign=True)
    return in_place(code, request, lang)


@app.get("/api/place/{code}/qr.svg")
def place_qr(code: str, request: Request):
    host = request.headers.get("host", "")
    site = letters.site_url() or (f"{request.url.scheme}://{host}" if re.fullmatch(r"[A-Za-z0-9.-]+(:\d+)?", host) else "")
    out = io.BytesIO()
    segno.make(f"{site}/p/{place_code(code)}", error="m", micro=False).save(out, kind="svg", scale=6, border=3, dark="#0b2233", light="#ffffff")
    return Response(out.getvalue(), media_type="image/svg+xml")


@app.get("/p/{code}")
def place_page(code: str, request: Request):
    if re.fullmatch(rf"[{here.CODE}]{{8}}", code):
        request.session["place"] = code  # to come back here after signing in
    return FileResponse(STATIC / "place.html")


# The room of a visitor who writes real emails. The code lives in a signed cookie: whoever has it sees that room and no other.

class Start(BaseModel):
    kind: Literal["lost", "solo", "duo", "child"]


def letters_room(request: Request) -> str:
    code = request.session.get("letters")
    if not test_mail or live or not code:
        raise HTTPException(404, "There is no open room. Start again.")
    return code


def letters_view(request: Request, lang: str) -> dict:
    code, kind = letters_room(request), request.session.get("kind", "solo")
    return {**test_mail.view(code, "es" if lang == "es" else "en"), "code": code, "kind": kind, "links": letters.links(test_mail.ready()["address"], code, kind, "es" if lang == "es" else "en"),
            "user": request.session.get("user") or "", "can_sign_in": OIDC}


def only_from_the_page(request: Request):
    if request.headers.get("x-faro") != "1":
        raise HTTPException(403, "Open the page to do this.")


@app.post("/api/letters/start")
def letters_start(body: Start, request: Request, lang: str = "en"):
    only_from_the_page(request)
    if not test_mail or live:
        raise HTTPException(503, "The test mailbox is closed.")
    request.session["letters"], request.session["kind"] = letters.new_code(body.kind), body.kind
    return letters_view(request, lang)


@app.get("/api/letters")
def letters_state(request: Request, lang: str = "en"):
    if not test_mail or live or not request.session.get("letters"):
        return {"code": ""}
    return letters_view(request, lang)


@app.post("/api/letters/sign")
def letters_sign(request: Request, lang: str = "en"):
    only_from_the_page(request)
    code = letters_room(request)
    if not OIDC or not request.session.get("user"):
        raise HTTPException(401, "Sign in to sign this email.")
    if not test_mail.sign(code):
        raise HTTPException(409, "Someone wrote again. Read it before you sign.")
    log.info("a held letter was signed")
    return letters_view(request, lang)


@app.get("/api/letters/qr/{n}.svg")
def letters_qr(n: int, request: Request, lang: str = "en"):
    all_links = letters.links(test_mail.ready()["address"], letters_room(request), request.session.get("kind", "solo"), "es" if lang == "es" else "en")
    if not 0 <= n < len(all_links):
        raise HTTPException(404)
    out = io.BytesIO()
    segno.make(all_links[n]["href"], error="m", micro=False).save(out, kind="svg", scale=4, border=3, dark="#0b2233", light="#ffffff")
    return Response(out.getvalue(), media_type="image/svg+xml")


@app.get("/art/{name}")
def art(name: str):
    if not re.fullmatch(r"(wide|tall)-[as]\d\d\.webp|(street|way)-(yes|no|part)\.webp|signal-(on|off)\.webp|town\.webp|film\.(webp|mp4)|cover\.jpg", name) or not (STATIC / "art" / name).exists():
        raise HTTPException(404)
    return FileResponse(STATIC / "art" / name, headers={"Cache-Control": "public, max-age=86400, s-maxage=604800"})


@app.get("/fonts/{name}")
def font(name: str):
    if not re.fullmatch(r"atkinson-[468]00\.woff2|LICENSE\.txt", name):
        raise HTTPException(404)
    return FileResponse(STATIC / "fonts" / name, headers={"Cache-Control": "public, max-age=31536000, immutable"})


@app.get("/practice")
def practice(request: Request):
    return FileResponse(STATIC / "demo.html") if request.session.get("user") else RedirectResponse("/login" if OIDC else "/demo")


@app.get("/coordination")
def coordination(request: Request):
    if OIDC and request.session.get("user") not in PEOPLE:
        return RedirectResponse("/login")
    return FileResponse(STATIC / "demo.html")


@app.get("/{name}")
def asset(name: str):
    if name not in ("app.js", "style.css", "home.js", "room.js", "lost.js", "lost.css", "place.js", "home.css", "you.js", "you.css", "live.js", "live.css", "town.js", "night.json", "icon.svg"):
        raise HTTPException(404)
    return FileResponse(STATIC / name)
