"""HTTP surface: the Agentboxd webhook, the public sandbox and the coordination panel behind SSOJet."""
from __future__ import annotations

import json
import logging
import os
import secrets
import threading
import time
from collections import OrderedDict
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel, Field
from starlette.middleware.sessions import SessionMiddleware

from . import demo
from .agent import Agent
from .mail import EVENTS, AgentboxdMail, LocalMail, normalize
from .store import Store
from .understand import Understander

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("faro.web")
STATIC = Path(__file__).parent / "static"
env = os.environ.get

understander = Understander(env("FARO_MODEL_URL", ""), env("FARO_MODEL_NAME", ""), env("FARO_MODEL_KEY", ""))
OIDC = all(env(k) for k in ("SSOJET_ISSUER", "SSOJET_CLIENT_ID", "SSOJET_CLIENT_SECRET", "SESSION_SECRET"))
COORDINATORS = {e.strip().lower() for e in env("FARO_COORDINATORS", "").split(",") if e.strip()}
LIVE_ADDRESS = env("FARO_ADDRESS", "")

live: Agent | None = None
wake = threading.Event()
stop = threading.Event()


def start_live() -> Agent | None:
    if not (env("AGENTBOXD_API_KEY") and env("AGENTBOXD_INBOX_ID") and env("AGENTBOXD_WEBHOOK_SECRET")):
        log.warning("Agentboxd is not configured: only the sandbox is available")
        return None
    path = env("FARO_DB", "data/faro.db")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return Agent(Store(path), understander, AgentboxdMail(env("AGENTBOXD_INBOX_ID"), env("AGENTBOXD_WEBHOOK_SECRET")))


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
app.add_middleware(SessionMiddleware, secret_key=env("SESSION_SECRET") or secrets.token_hex(32), max_age=8 * 3600,
                   same_site="lax", https_only=env("FARO_INSECURE_COOKIES") != "1")


@app.middleware("http")
async def headers(request: Request, call_next):
    r = await call_next(request)
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "DENY"
    r.headers["Referrer-Policy"] = "no-referrer"
    r.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; frame-ancestors 'none'")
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


@app.get("/health")
def health():
    q = live.snapshot()["queue"] if live else None
    return {"ok": True, "mail": bool(live), "model": understander.name, "queue": q}


@app.api_route("/tick", methods=["GET", "POST"])
def tick():
    """Target for the Maritime schedule: waking the machine is enough, the worker does the rest."""
    wake.set()
    return {"ok": True}


# ---------------------------------------------------------------------------- shared shapes

class DemoMail(BaseModel):
    sender: str = Field(min_length=1, max_length=40)
    text: str = Field(min_length=1, max_length=2000)


class Correction(BaseModel):
    intent: str | None = None
    medical: bool | None = None
    clear_review: bool = False


class Decision(BaseModel):
    action: str


# ---------------------------------------------------------------------------- public sandbox

rooms: OrderedDict[str, demo.Room] = OrderedDict()
rooms_lock = threading.Lock()


def room(request: Request) -> demo.Room:
    """Each visitor gets a private copy with fictional people. Nothing here touches real mail."""
    rid = request.session.get("room")
    with rooms_lock:
        if rid not in rooms:
            rid = secrets.token_urlsafe(16)
            request.session["room"] = rid
            rooms[rid] = demo.Room(understander)
            while len(rooms) > 200:
                rooms.popitem(last=False)
        rooms.move_to_end(rid)
        return rooms[rid]


@app.get("/api/demo/state")
def demo_state(request: Request):
    return {**room(request).state(), "address": LIVE_ADDRESS}


@app.post("/api/demo/mail")
def demo_mail(body: DemoMail, request: Request):
    r = room(request)
    if not r.send(body.sender, body.text):
        raise HTTPException(429, "This demo room is full. Start it over to keep writing.")
    return r.state()


@app.post("/api/demo/reset")
def demo_reset(request: Request):
    with rooms_lock:
        rooms.pop(request.session.get("room"), None)
    return room(request).state()


@app.post("/api/demo/cases/{cid}")
def demo_correct(cid: int, body: Correction, request: Request):
    r = room(request)
    return act(r.agent, r.agent.correct(cid, "coordinator", **body.model_dump()), r.state)


@app.post("/api/demo/matches/{mid}")
def demo_decide(mid: int, body: Decision, request: Request):
    r = room(request)
    return act(r.agent, r.agent.decide(mid, body.action, "coordinator"), r.state)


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
                   client_kwargs={"scope": "openid profile email", "code_challenge_method": "S256"})


def coordinator(request: Request) -> str:
    """Closed by default: no SSO configured, or not on the list, means no access."""
    who = request.session.get("user")
    if not OIDC or not who or who not in COORDINATORS:
        raise HTTPException(401, "Sign in to open the coordination panel.")
    if request.method != "GET" and request.headers.get("x-faro") != "1":
        raise HTTPException(403, "Missing request header.")
    if not live:
        raise HTTPException(503, "Mail is not configured on this server.")
    return who


@app.get("/login")
async def login(request: Request):
    if not oauth:
        return JSONResponse({"detail": "Coordinator sign-in is not configured on this server."}, 503)
    return await oauth.ssojet.authorize_redirect(request, env("SSOJET_REDIRECT_URI") or str(request.url_for("callback")))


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
    email = (info.get("email") or "").lower()
    allowed = email in COORDINATORS and info.get("email_verified") is not False
    if live:
        with live.s.lock, live.s.db:
            live._audit("signed in" if allowed else "sign-in refused", None, "", email or "unknown")
    if not allowed:
        raise HTTPException(403, "This account is not on the coordinator list.")
    request.session.clear()
    request.session["user"] = email
    return RedirectResponse("/coordination")


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return {"ok": True}


@app.get("/api/live/state")
def live_state(request: Request):
    who = coordinator(request)
    return {**live.snapshot(), "user": who, "address": LIVE_ADDRESS}


@app.post("/api/live/cases/{cid}")
def live_correct(cid: int, body: Correction, request: Request):
    who = coordinator(request)
    return act(live, live.correct(cid, who, **body.model_dump()), live.snapshot)


@app.post("/api/live/matches/{mid}")
def live_decide(mid: int, body: Decision, request: Request):
    who = coordinator(request)
    return act(live, live.decide(mid, body.action, who), live.snapshot)


# ---------------------------------------------------------------------------- pages

@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/coordination")
def coordination(request: Request):
    if OIDC and request.session.get("user") not in COORDINATORS:
        return RedirectResponse("/login")
    return FileResponse(STATIC / "index.html")


@app.get("/{name}")
def asset(name: str):
    if name not in ("app.js", "style.css"):
        raise HTTPException(404)
    return FileResponse(STATIC / name)
