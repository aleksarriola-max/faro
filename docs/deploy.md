# Deploy

Steps marked "check" come from the sponsors' documentation and have not been run against a real account yet.

## 1. Adaption (first: the evaluation must finish before the deadline)
1. `export ADAPTION_API_KEY=...`, then `python scripts/adaption_train.py models`.
2. `python scripts/adaption_train.py start --model <id>`. Pick a small chat model (2B to 9B); it is cheaper to serve. This spends credits.
3. Copy the trained model ID from the results page in the app into the Devpost submission.
4. `python scripts/adaption_train.py download`, then serve the weights behind an OpenAI-compatible endpoint (vLLM or llama.cpp). The run may return a LoRA adapter, which needs its base model. Adaption advertises serving trained models, but its SDK only lists hosted models for stacks: ask in their Discord (check).
5. `FARO_MODEL_URL=... python scripts/benchmark.py --model <name>`, and `--full <name>` for the whole system. Publish both, whatever they say.

## 2. Maritime
```
npm install -g maritime-cli && maritime login
maritime create faro --repo https://github.com/<you>/faro --public --port 8080
maritime env import faro ./prod.env --reload
```
- Put `FARO_DB` on the disk that survives sleep (check the path).
- Send the first email after the machine has slept and confirm that the public URL wakes it (check). Agentboxd waits 10 seconds, then retries.
- Add a schedule every few minutes so unsent replies and missed mail are handled.
- The free Growth month needs a card and renews at the full price. Set the cancellation reminder the same day.

## 3. Agentboxd
1. Claim the workspace and redeem the Builder code. Unclaimed workspaces have no webhooks.
2. `python scripts/connect_agentboxd.py https://<your app>` prints the inbox ID and address.
3. A custom domain (the hackathon's free .xyz) gives an address people can remember.

## 4. SSOJet
1. Create a regular web application with callback `https://<your app>/callback`.
2. Set the `SSOJET_*` variables, a random `SESSION_SECRET`, and `FARO_COORDINATORS` with the allowed emails.
3. Turn MFA on in SSOJet. FARO does not check that by itself.
