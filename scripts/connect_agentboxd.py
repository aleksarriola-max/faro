"""Create FARO's inbox and register the webhook. Usage: python scripts/connect_agentboxd.py https://your-app
Prints what to put in the environment. Needs AGENTBOXD_API_KEY and AGENTBOXD_WEBHOOK_SECRET (32 characters or more)."""
import os
import sys

from agentboxd import Agentboxd

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from faro.mail import EVENTS  # noqa: E402

base = sys.argv[1].rstrip("/")
secret = os.environ["AGENTBOXD_WEBHOOK_SECRET"]
mr = Agentboxd()
inbox = mr.inboxes.create(client_id="faro", display_name="FARO")
mr.webhooks.create(url=f"{base}/hooks/agentboxd", events=EVENTS, inbox_ids=[inbox["id"]], secret=secret, payload="full")
print(f"AGENTBOXD_INBOX_ID={inbox['id']}\nFARO_ADDRESS={inbox['address']}")
