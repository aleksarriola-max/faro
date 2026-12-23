# FARO

**Write one email. FARO looks for your family, and asks before it tells anyone.**

After a disaster, people write to FARO in their own words, in Spanish, English, Portuguese or French: "busco a mi hijo diego 14 años", "I'm safe at the school gym". No account, no app, no form. FARO reads the message, compares searched people with people who reported in, and orders medical cases first for coordinators. Email suits bad networks: a phone holds the message and sends it when a signal returns.

![Two nights on the same street. The same man with a lantern looks up at the same house. On the left the shutters are open and someone is at the window. On the right they are closed and dark.](faro/static/art/cover.jpg)

**Open the first page and you are the one who was found.** You are in a dark room with 4% of battery. You send one email, and the lighthouse reaches your window. Then FARO tells you that Joe is looking for you, and your shutters stay closed until you open them. It takes one minute, and every reply comes from the real agent.

![Your room: a phone with FARO's question, and shutters you can open](docs/room.jpg)

**Why it matters.** After the 2023 fires in Hawaii, more than 2,000 people were reported missing. Later that number [fell to 66](https://news.northeastern.edu/2025/07/25/texas-flash-flood-missing-persons-reporting/). Phones fail, and the same person is reported twice.

**It speaks four languages.** Its reader never saw a training message in Portuguese or French. On 34 messages written before we touched any rule, it understood 33 and found all 6 people who were hurt or sick. The rules for yes, no, danger and death were then written for each language. The same authors wrote messages and rules, so real emails will be harder.

**Only a plain yes is a yes.** "Yes, only my mom", "si es mi hermano" and "yes?" go to a person. We wrote 38 answers like those first; the old rule took 14 of them as a yes.

**Anyone can read it.** People in a disaster are tired and scared, so every sentence is short and uses common words. A test fails if a page or an email goes above sixth grade, or uses office words.

## The idea that shapes everything

Telling someone "we found Diego, he is at the school" can reunite a family. It can also lead a violent ex-partner to a door, or give false hope about a different Diego. So when two cases look alike, FARO writes to the *found* person first:

> Rosa Torres is looking for Diego Torres, 14 years old. Is that you? Do you want me to tell them?

That one question confirms identity and consent together.

| Situation | What FARO does |
| --- | --- |
| The person says yes | Tells the family, with the place the person wrote |
| The person says no | Tells the family nothing, not even that they wrote, and never asks again for that address |
| "Yes, but don't say where I am" | A coordinator decides, and the place is withheld |
| A minor is involved | Needs the yes and two coordinators |
| A shelter sends a list, or a photo of one | A volunteer asks the person face to face, then replies yes or no |
| Several people share the name | Asks the family for more details before bothering anyone |
| Someone is trapped, smells gas, or has fire or water coming in | Goes to the top of the desk, next to the medical cases |
| The message mentions a death, in any of four languages | Stops. Only a person speaks with that family |
| The family says "that's not them" | Reopens the search |
| Forged sender, or many searches from one address | Held for review |

The model reads. Plain, tested code decides. All outgoing text is a fixed template. Details: [how we decide](docs/how-we-decide.md) [security and safety](docs/security.md), and the [guide for coordinators](docs/coordinator-guide.md).

## How it works

```
email -> Agentboxd -> signed webhook -> SQLite queue -> trained reader (Adaption) -> matching rules -> skeptic -> consent -> reply
                                        on Maritime       + rules as safety net                      -> panel (SSOJet)
```

- **Agentboxd** is the front door: signed webhooks, replies in the same thread, retries that never send twice, spoofing and injection labels that hold a message for review, and OCR that lets a shelter email a photo of its paper list.
- **Adaption** trains the reader that turns a messy email into intent, people, ages, place and contact. Values that are not in the message are discarded. An answer that fails a check goes back once with the reason. If the model is down, FARO's own reader answers. A medical signal found by the rules cannot be lowered by the model, and when both readers disagree a person looks. A new model can run in shadow first: it reads every mail and decides nothing.
- **Maritime** runs the agent, which sleeps when idle. Every message is on disk before it is acknowledged, FARO tells Maritime when to wake it (often if work is pending, hourly if not), and a poll recovers mail sent meanwhile. We kill the process mid-work in the tests: 20 of 20 people get exactly one reply.
- **SSOJet** guards the coordination panel: three roles, a recent sign-in to decide about a person, hidden contacts, and a hash-chained record of every decision.

Before asking anyone, a **skeptic** looks for reasons why two cases are not the same person: a seeker who wants "my little girl" and a found woman of 40, or middle names that differ. The panel underlines the words behind each reading. A medical case, or someone trapped, that nobody has taken in 10 minutes sends the coordinators an email with case numbers only.

When someone reports gas, rising water or being trapped, the reply starts with a short safety note from Ready.gov, the CDC or the CPSC, with its link.

FARO can hand its cases to other registries in PFIF, the open format of Google Person Finder.

## Results

**Does it tell the wrong family?** We simulate a town where we know who is who, with namesakes, spelling slips, missing ages, shelter lists and impostors. Three runs of 3,000 people:

| Assumption | Families told | Without a yes | About the wrong person | Reunited, of those who could be |
| --- | --- | --- | --- | --- |
| People answer correctly | 2,302 | 0 | 0 | 66% |
| 1% say yes to a stranger by mistake | 2,251 | 0 | 38 (1.7%) | 64% |
| Same, and 15% of names or ages are read wrong | 1,937 | 0 | 45 (2.3%) | 55% |

**What does that buy over a public list?** The same simulated town, searched by first name and surname in a shared list, the way people do it today. The list gets every detail FARO got.

| 9,000 simulated people | Public list | FARO |
| --- | --- | --- |
| Families who reach the right person, of 3,167 | 1,657 (52%) | **2,016 (64%)** |
| Families pointed to a stranger | 894 | **38** |
| Impostors who learn where someone is, of 301 | 120 | **1** |

When it happens, the family can answer "not them" and the search reopens. Most missed reunions come from a detail nobody gave or a question nobody answered. These are simulated decisions, not field results.

**Does it understand people?** 200 synthetic messages in Spanish and English, written one by one and kept out of training:

| Reader | Intent accuracy | Health risks caught |
| --- | --- | --- |
| Rules only | 43.5% | 19 of 38 |
| Fallback reader (a classifier and a tagger, 620 KB) | 82.0% | 32 of 38 |
| **FARO's reader** (open multilingual model with our own heads, no GPU, 7 ms) | **87.5%** | **36 of 38** |
| Adaption model | pending | pending |

The same team wrote the messages, the rules and the training phrases, so this is a yardstick and not a promise. So we also wrote 60 harder messages before improving the reader, and we look only at the totals, never at the errors:

| Blind test, 60 messages | Before | Now |
| --- | --- | --- |
| Intent | 57% | 75% |
| Health risks caught | 6 of 11 | 11 of 11 |
| False health alarms | 4 | 8 |
| Names, places (F1) | 0.77, 0.27 | 0.82, 0.33 |

It raises more false alarms because a missed emergency costs more than a wasted minute. Places are its weak side, which is what the Adaption model is for. While improving the reader we caught ourselves writing training lines that echoed the blind test: we threw that run away, and `data/build.py` now refuses lines that resemble any test message. The same authors wrote both sets, so real messages will be harder still. The 200-message errors are listed in [docs/](docs/).

The reader is [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) (MIT), which knows that "se le pusieron morados los labios" and "his lips went purple" mean the same, plus small heads we train on our synthetic messages. It runs inside the container, so no message leaves it.

**Can it be fooled?** `scripts/redteam.py` corrupts 200 correct readings in nine ways and sends 40 hostile emails on every change. No invented name, age, place or phone gets through, and no hostile email obtains a place or a phone. Two lies are only partly caught: a hidden emergency (2 of 38 pass) and a swap of the writer and the missing person (4 of 16).

**Does it keep its promises whatever people write?** The tests hold 60 random conversations of 120 steps each, with forged senders, half answers, erasures and attempts to command it. No place may leave without a yes, no forged address gets mail, no name enters the permanent record. We broke the code on purpose in three ways to check that these tests notice. They do.

## Run it

```
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python -m faro.get_model              # 135 MB, checked by hash; optional
FARO_INSECURE_COOKIES=1 uvicorn faro.web:app --port 8080
```

Open http://localhost:8080 to play the scene, and /demo for the coordination desk. It needs no keys: each visitor gets a private room with fictional people.

```
python -m pytest                      # tests
python data/build.py                  # rebuild both datasets
python scripts/benchmark.py --builtin # score the reader
python scripts/redteam.py             # attack the checks
python scripts/guard.py               # secrets and real contacts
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

multilingual-e5-small (intfloat, MIT; ONNX build by Xenova), ONNX Runtime, FastAPI, Authlib, the Agentboxd and Adaption SDKs, and Atkinson Hyperlegible Next. The room, the street and the coast are modelled in Blender from code: [art/window.py](art/window.py) and [art/coast.py](art/coast.py). The sounds are made in the browser. Code, tests and datasets were written with AI assistance (Claude) during the hackathon.
