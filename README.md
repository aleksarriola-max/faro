# FARO

**Write one email. FARO looks for your family, and asks before it tells anyone.**

After a disaster, people write to FARO in their own words, in Spanish or English: "busco a mi hijo diego 14 años", "I'm safe at the school gym". No account, no app, no form. FARO reads the message, compares searched people with people who reported in, and orders medical cases first for coordinators. Email suits bad networks: a phone holds the message and sends it when a signal returns.

![FARO demo](docs/screenshot.png)

## The idea that shapes everything

Telling someone "we found Diego, he is at the school" can reunite a family. It can also lead a violent ex-partner to a door, or give false hope about a different Diego. So when two cases look alike, FARO writes to the *found* person first:

> Rosa Torres is looking for Diego Torres, 14 years old. Is that you, and do you want me to tell them?

That one question confirms identity and consent together.

| Situation | What FARO does |
| --- | --- |
| The person says yes | Tells the family, with the place the person wrote |
| The person says no | Tells the family nothing, not even that they wrote |
| "Yes, but don't say where I am" | A coordinator decides, and the place is withheld |
| A minor is involved | Needs the yes and a coordinator |
| Someone else reported the sighting | A coordinator decides, and the place is withheld |
| No answer | A coordinator may confirm status only |
| First name only | Asks for surname and age; does not match |
| Forged sender, or many searches from one address | Held for review, no automatic replies or matches |

The model reads. Plain, tested code decides. All outgoing text is a fixed template.

## How it works

```
email -> Agentboxd -> signed webhook -> SQLite queue -> trained reader (Adaption) -> matching rules -> consent -> reply
                                        on Maritime       + rules as safety net                      -> panel (SSOJet)
```

- **Agentboxd** gives FARO its inbox. Signatures are verified on the raw body, and its spoofing and injection labels send a message to human review.
- **Adaption** trains the reader that turns a messy email into intent, people, ages, place and contact. Values that are not in the message are discarded. If the model fails, rules answer; a medical signal found by the rules cannot be lowered by the model.
- **Maritime** runs the agent. Its current plans sleep when idle and wake on a request, so every message is written to disk before it is acknowledged, and a poll recovers mail sent while the machine slept.
- **SSOJet** guards the coordination panel. The panel is closed until sign-in is configured, only listed coordinators enter, and decisions are recorded with who made them.

## Results

The benchmark is 200 synthetic messages (Spanish and English), written one by one and kept out of training. It was written by the same team that wrote the rules, so read it as a consistent yardstick and not as field performance.

| Reader | Intent accuracy | Medical cases caught |
| --- | --- | --- |
| Basic rules | 43.5% (87/200) | 19/38 |
| Small classifier trained on our synthetic set (dataset check only) | 66.5% (133/200) | not measured |
| Adaption model | pending | pending |

Full output, including every error: [docs/benchmark-rules.json](docs/benchmark-rules.json). The training set has 2,400 generated rows; the build fails if a message or a full name from the benchmark appears in it.

## Run it

```
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
FARO_INSECURE_COOKIES=1 uvicorn faro.web:app --port 8080
```

Open http://localhost:8080. The sandbox needs no keys: each visitor gets a private room with fictional people.

```
python -m pytest                      # tests
python data/build.py                  # rebuild both datasets
python scripts/benchmark.py           # score the rules
python scripts/adaption_train.py start
```

To go live, copy `.env.example`, fill it in and follow [docs/deploy.md](docs/deploy.md).

## Limits

- FARO connects people and orders cases. It does not send rescue, diagnose, or replace emergency services.
- Email still needs some connectivity.
- Matching handles spelling variants and common nicknames in Spanish and English. It will miss others.
- A person who replies yes could be lying. FARO reduces that risk; it cannot remove it.
- Data is erased when the sender replies DELETE, or after 30 days without activity.
- All people in the demo and the datasets are fictional.

## Built with

FastAPI, Authlib, the Agentboxd and Adaption SDKs, and Atkinson Hyperlegible Next. Code, tests and datasets were written with AI assistance (Claude) during the hackathon.
