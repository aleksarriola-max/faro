"""One place, many phones, live: a mall, a park, a school trip. Each phone that opens the code is one person; the posts and messages are shared.

A place keeps only what people wrote, in order, for six hours, in a small outside store (Redis over HTTPS). Everything else is played again from there,
with the same code as the first screen. On one computer the memory of the server is enough.
"""
from __future__ import annotations

import json
import os
import secrets
import threading
import time

import httpx

from . import lost

HOURS = 6
MOST = 80  # letters in one place
CODE = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


class Memory:
    def __init__(self):
        self.lists: dict[str, tuple[float, list[str]]] = {}

    def add(self, key: str, value: str) -> int:
        self.lists = {k: v for k, v in self.lists.items() if v[0] > time.time()}
        rows = self.lists.get(key, (0, []))[1] + [value]
        self.lists[key] = (time.time() + HOURS * 3600, rows)
        return len(rows)

    def all(self, key: str) -> list[str]:
        until, rows = self.lists.get(key, (0, []))
        return list(rows) if until > time.time() else []


class Redis:
    def __init__(self, url: str, token: str, client=None):
        self.url, self.http = url.rstrip("/"), client or httpx.Client(headers={"Authorization": f"Bearer {token}"}, timeout=5)

    def _ask(self, *commands):
        r = self.http.post(self.url + "/pipeline", json=[list(c) for c in commands])
        r.raise_for_status()
        return [x["result"] for x in r.json()]

    def add(self, key: str, value: str) -> int:
        return self._ask(["RPUSH", key, value], ["EXPIRE", key, str(HOURS * 3600)])[0]

    def all(self, key: str) -> list[str]:
        return self._ask(["LRANGE", key, "0", "-1"])[0] or []


def store_from_env():
    e = os.environ.get
    url, token = e("KV_REST_API_URL") or e("UPSTASH_REDIS_REST_URL"), e("KV_REST_API_TOKEN") or e("UPSTASH_REDIS_REST_TOKEN")
    if url and token:
        return Redis(url, token)
    return Memory() if e("FARO_PLACES") == "memory" else None


class Full(Exception):
    """Too much was written in this place."""


class Places:
    def __init__(self, understand, store):
        self.understand, self.store, self.played, self.lock = understand, store, {}, threading.Lock()

    def open(self) -> str:
        code = "".join(secrets.choice(CODE) for _ in range(8))
        self.store.add("place:" + code, json.dumps({"who": "", "at": time.time()}))
        return code

    def write(self, code: str, who: str, text: str = "", sign: bool = False, role: str = "", to: int | None = None):
        rows = self.store.all("place:" + code)
        if not rows:
            raise KeyError(code)
        if len(rows) > MOST:
            raise Full()
        self.store.add("place:" + code, json.dumps({"who": who, "at": time.time(), **({"sign": True} if sign else {"text": text, **({"role": role} if role else {}), **({"to": to} if to is not None else {})})}))

    def play(self, code: str) -> tuple[lost.Place, int]:
        """The place as it is now. What was already played is not played again."""
        rows = self.store.all("place:" + code)
        if not rows:
            raise KeyError(code)
        with self.lock:
            place, done = self.played.get(code) or (lost.Place(self.understand), 1)
            for raw in rows[done:]:
                m = json.loads(raw)
                place.sign() if m.get("sign") else place.write(m["who"], m["text"], m.get("role", ""), m.get("to"))
            self.played[code] = (place, len(rows))
            while len(self.played) > 50:
                self.played.pop(next(iter(self.played)))
        return place, len(rows) - 1

    def view(self, code: str, who: str, lang: str, guard: bool) -> dict:
        place, n = self.play(code)
        chat = [{"who": m["who"], "text": m["text"]} for m in place.chat.get(who, [])]
        link = next((x for x in reversed(place.links) if who in (x["found"]["sender"], x["lost"]["sender"])), None)
        role = "finder" if any(f["sender"] == who for f in place.found) else "family" if any(c["sender"] == who for c in place.lost) else ""
        return {"n": n, "board": place.board(lang), "chat": chat, "role": role, "live": any(c["sender"] == who and c["open"] for c in place.found + place.lost), "state": link["state"] if link else "", "waiting": bool(place.waiting()) and not role, "checks": place.checks(lang) if guard and not role else []}
