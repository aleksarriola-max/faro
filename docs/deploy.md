# Deploy

Steps marked "check" come from the sponsors' documentation and have not been run against a real account yet.

## 1. Adaption (first: the evaluation must finish before the deadline)
1. `export ADAPTION_API_KEY=...`, then `python scripts/adaption_train.py models`.
2. `python scripts/adaption_train.py start --model <id>`. Pick a small chat model (2B to 9B); it is cheaper to serve. This spends credits.
3. Copy the trained model ID from the results page in the app into the Devpost submission.
4. `python scripts/adaption_train.py download`, then serve the weights behind an OpenAI-compatible endpoint (vLLM or llama.cpp). The run may return a LoRA adapter, which needs its base model. Adaption advertises serving trained models, but its SDK only lists hosted models for stacks: ask in their Discord (check).
5. `FARO_MODEL_URL=... python scripts/benchmark.py --model <name>`, and `--full <name>` for the whole system. Publish both, whatever they say.

6. Run it in shadow first: `FARO_MODEL_SHADOW=1` lets it read every mail and decide nothing. `/health` shows how often it agrees. Remove the line to promote it.

## 2. Maritime
```
npm install -g maritime-cli && maritime login
maritime create faro --repo https://github.com/<you>/faro --public
maritime env import faro ./prod.env --reload
```
- The image follows the contract for custom containers: it listens on `$PORT`, answers `/health`, `/chat` and `/schedules`, and writes only to `/data`.
- Send the first email after the machine has slept and confirm that it is answered (check). Agentboxd waits 10 seconds, then retries.
- Confirm in the dashboard that the `faro-work` schedule appears (check).
- FARO's own reader needs about 600 MB of memory. Under a limit of 900 MB it is not loaded and the fallback reader answers; `/health` says which one is working (check).
- Set `FARO_ALERT_EMAILS` and `FARO_URL` so that coordinators hear about emergencies nobody has taken.
- The free Growth month needs a card and renews at the full price. Set the cancellation reminder the same day.

## 3. Agentboxd
**To let people try it by email (Vercel, no disk, free plan):** create an API key, save it on the server as `AGENTBOXD_API_KEY`, and deploy again. Nothing else. The first visit creates the inbox and the webhook. Each person who writes gets a made-up family; the mailbox is the memory. Done on the public site on December 24, 2026: with the key alone, the server made its inbox and its webhook. Limits of the free plan: 20 people a day in the first three days, then 100.

**For a real team (one server with a disk):**
1. Claim the workspace (free). Unclaimed workspaces have no webhooks.
2. `python scripts/connect_agentboxd.py https://<your app>` prints the inbox ID and address.
3. A custom domain (the hackathon's free .xyz) gives an address people can remember.

## 4. SSOJet
**On the public site (no team yet):** create a regular web application with callback `https://<your app>/callback`, save `SSOJET_ISSUER`, `SSOJET_CLIENT_ID` and `SSOJET_CLIENT_SECRET` on the server, and deploy again. The page for the team shows "Sign in as the team". Whoever signs in gets a private practice desk with made-up people, and the record carries their name.

**For a real team:**
1. Create a regular web application with callback `https://<your app>/callback`.
2. Set the `SSOJET_*` variables, a random `SESSION_SECRET`, and the allowed emails in `FARO_VIEWERS`, `FARO_COORDINATORS` (two at least, for cases with minors) and `FARO_ADMINS`.
3. Turn MFA on in SSOJet, sign in, and look at the audit record. If it says "with a second factor", set `FARO_REQUIRE_MFA=1` (check).
