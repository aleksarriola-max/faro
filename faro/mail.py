"""Agentboxd adapter, and a local mailbox with the same interface for the demo and the tests."""
from __future__ import annotations

import re
import time

from agentboxd import Agentboxd, verify_webhook

RISKY = {"ai:injection-risk", "ai:phishing", "virus-unscanned", "blocked"}
FORGED = {"spf-fail", "dmarc-fail"}
EVENTS = ["message.received", "message.enriched", "message.released"]


def normalize(msg: dict, inbox_id: str) -> dict | None:
    """Agentboxd message to FARO mail. None while the content is still withheld by screening."""
    text = msg.get("extracted_text") or msg.get("text")
    screening = (msg.get("screening") or {}).get("state")
    if msg.get("withheld") or screening in ("pending", "held"):
        return None
    if msg.get("body_truncated"):
        return None  # the poller fetches the full body
    labels = set(msg.get("labels") or [])
    address = re.search(r"[^\s<>]+@[^\s<>]+", msg.get("from") or "")
    if not address:
        return None
    return {"id": msg["id"], "thread_id": msg.get("thread_id") or msg["id"], "inbox_id": inbox_id, "from": address.group(0).lower(),
            "text": text or "", "trusted": not (labels & FORGED), "risky": bool(labels & RISKY),
            "auto": bool(msg.get("auto_reply")) or bool(labels & {"ai:auto-reply", "bounce-report"})}


class AgentboxdMail:
    def __init__(self, inbox_id: str, webhook_secret: str):
        self.client, self.inbox_id, self.secret = Agentboxd(), inbox_id, webhook_secret

    def verify(self, headers, body: bytes) -> bool:
        return verify_webhook(headers.get("x-mailroom-signature"), headers.get("x-mailroom-timestamp"), body, self.secret)

    def reply(self, inbox_id, message_id, recipient, text, key):
        self.client.messages.reply(inbox_id, message_id, text=text, idempotency_key=f"faro-{key}")

    def missed(self, known) -> list[dict]:
        """Recent mail the webhook may have failed to deliver, e.g. while the machine was asleep."""
        out = []
        for m in self.client.messages.list(self.inbox_id, direction="inbound", limit=50)["data"]:
            if known(m["id"]):
                continue
            mail = normalize(self.client.messages.get(m["id"]) if m.get("body_truncated") else m, self.inbox_id)
            if mail:
                out.append(mail)
        return out


class LocalMail:
    """Keeps sent mail in memory so the demo can show each person's inbox."""

    def __init__(self):
        self.sent: list[dict] = []

    def reply(self, inbox_id, message_id, recipient, text, key):
        if not any(m["key"] == key for m in self.sent):
            self.sent.append({"key": key, "to": recipient, "text": text, "at": time.time(), "reply_to": message_id})
