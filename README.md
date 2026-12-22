# FARO

**Write one email. FARO looks for your family, and asks before it tells anyone.**

After a disaster, people write to FARO in their own words, in Spanish or English: "busco a mi hijo diego 14 años", "I'm safe at the school gym". No account, no app, no form. FARO reads the message, compares searched people with people who reported in, and orders medical cases first for coordinators. Email suits bad networks: a phone holds the message and sends it when a signal returns.

![The FARO coast](docs/coast.jpg)

## The idea that shapes everything

Telling someone "we found Diego, he is at the school" can reunite a family. It can also lead a violent ex-partner to a door, or give false hope about a different Diego. So when two cases look alike, FARO writes to the *found* person first:

> Rosa Torres is looking for Diego Torres, 14 years old. Is that you, and do you want me to tell them?

That one question confirms identity and consent together.

| Situation | What FARO does |
| --- | --- |
| The person says yes | Tells the family, with the place the person wrote |
| The person says no | Tells the family nothing, not even that they wrote, and never asks again for that address |
| "Yes, but don't say where I am" | A coordinator decides, and the place is withheld |
| A minor is involved | Needs the yes and two coordinators |
| A shelter sends a list, or a photo of one | A volunteer asks the person face to face, then replies yes or no |
| Several people share the name | Asks the family for more details before bothering anyone |
| The message mentions a death | Stops. Only a person speaks with that family |
| The family says "that's not them" | Reopens the search |
| Forged sender, or many searches from one address | Held for review |

The model reads. Plain, tested code decides. All outgoing text is a fixed template. Details: [how we decide](docs/how-we-decide.md) [security and safety](docs/security.md), and the [guide for coordinators](docs/coordinator-guide.md).

## How it works

```
email -> Agentboxd -> signed webhook -> SQLite queue -> trained reader (Adaption) -> matching rules -> consent -> reply
                                        on Maritime       + rules as safety net                      -> panel (SSOJet)
```

- **Agentboxd** is the front door: signed webhooks, replies in the same thread, retries that never send twice, spoofing and injection labels that hold a message for review, and OCR that lets a shelter email a photo of its paper list.
- **Adaption** trains the reader that turns a messy email into intent, people, ages, place and contact. Values that are not in the message are discarded. If the model is down, a small built-in reader answers. A medical signal found by the rules cannot be lowered by the model.
- **Maritime** runs the agent, which sleeps when idle. Every message is on disk before it is acknowledged, FARO tells Maritime when to wake it (often if work is pending, hourly if not), and a poll recovers mail sent meanwhile. We kill the process mid-work in the tests: 20 of 20 people get exactly one reply.
- **SSOJet** guards the coordination panel: three roles, a recent sign-in to decide about a person, hidden contacts, and a hash-chained record of every decision.

When someone reports gas, rising water or being trapped, the reply starts with a short safety note from Ready.gov, the CDC or the CPSC, with its link.

FARO can hand its cases to other registries in PFIF, the open format of Google Person Finder.

## Results

**Does it tell the wrong family?** We simulate a town where we know who is who, with namesakes, spelling slips, missing ages, shelter lists and impostors. Three runs of 3,000 people:

| Assumption | Families told | Without a yes | About the wrong person | Reunited, of those who could be |
| --- | --- | --- | --- | --- |
| People answer correctly | 2,189 | 0 | 0 | 63% |
| 1% say yes to a stranger by mistake | 2,212 | 0 | 41 (1.9%) | 63% |
| Same, and 15% of names or ages are read wrong | 1,918 | 0 | 50 (2.6%) | 54% |

When it happens, the family can answer "not them" and the search reopens. Most missed reunions come from a detail nobody gave or a question nobody answered. These are simulated decisions, not field results.

**Does it understand people?** 200 synthetic messages in Spanish and English, written one by one and kept out of training:

| Reader | Intent accuracy | Health risks caught |
| --- | --- | --- |
| Rules only | 43.5% | 19 of 38 |
| Built-in reader (rules, a classifier and a tagger, about 520 KB) | 81.5% | 31 of 38 |
| Adaption model | pending | pending |

The same team wrote the messages, the rules and the training phrases, so this is a yardstick and not a promise. On a harder set of 60 messages, used to choose between versions, the built-in reader gets 36 right. Every error is listed in [docs/](docs/).

It finds names with F1 0.80, ages 0.81 and places 0.57, against 0.39, 0.48 and 0.31 for rules alone. It learned from invented names, so it reads context and not a list. Places are its weak side, which is what the trained model is for.

**Does it keep its promises whatever people write?** The tests hold 60 random conversations of 120 steps each, with forged senders, half answers, erasures and attempts to command it. No place may leave without a yes, no forged address gets mail, no name enters the permanent record. We broke the code on purpose in three ways to check that these tests notice. They do.

## Run it

```
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
FARO_INSECURE_COOKIES=1 uvicorn faro.web:app --port 8080
```

Open http://localhost:8080 for the site and /demo for the sandbox. It needs no keys: each visitor gets a private room with fictional people.

```
python -m pytest                      # tests
python data/build.py                  # rebuild both datasets
python scripts/benchmark.py --builtin # score the built-in reader
python scripts/simulate.py            # look for wrong reunions
python scripts/adaption_train.py start
```

To go live, copy `.env.example`, fill it in and follow [docs/deploy.md](docs/deploy.md).

## Limits

- FARO connects people and orders cases. It does not send rescue, diagnose, or replace emergency services.
- Email still needs some connectivity.
- Matching handles spelling variants, two surnames and common nicknames in Spanish and English. It will miss others.
- A person who replies yes could be lying. FARO reduces that risk; it cannot remove it.
- Data is erased when the sender replies DELETE, or after 30 days without activity.
- All people in the demo and the datasets are fictional.

## Built with

FastAPI, Authlib, the Agentboxd and Adaption SDKs, and Atkinson Hyperlegible Next. The coast on the home page is modelled and animated in Blender from code: [art/coast.py](art/coast.py). Code, tests and datasets were written with AI assistance (Claude) during the hackathon.
