# FARO

**Felipe is lost. His mom is 200 meters away. A stranger posts "I found Felipe". She sees the post, and only she learns where he is.**

![Two phones and a mall seen from above. On the left, the post about Felipe and what FARO keeps secret. On the right, his mom searches the posts and finds him.](docs/lost.jpg)

A fire in a mall. A mother and her son come out through different doors. A stranger finds the boy. She lost her phone.

1. **The stranger posts,** like on any social network: "I found a boy. His name is Felipe." He writes everything he knows.
2. **FARO publishes only the safe part:** "Someone found Felipe, 6. Central Mall." The exact place, the clothes and the name of the family stay secret.
3. **His mom searches** by words or by what is near, from any phone, and writes to him right away: "Is he OK?"
4. **FARO carries the messages and holds back what is dangerous.** "He is OK" goes through. "We are at the north door" waits, and so do phone numbers. FARO also asks her what was not in the post.
5. **A guard reads it and says yes.** Then she gets the place and the message that was waiting. If the stranger does not trust her, he can say so and she can't write to him any more.

**It holds back meaning, not words.** We taught FARO's reader what "telling a place" is. On 25 new sentences like "Taking him to my place, I live close by", a list of words held 8. FARO held 24 ([numbers](docs/results.md#a-lost-child)).

**If the child writes alone** ("I'm lost, I can't find my mom"), FARO posts nothing and tells the child to stay and find a guard.

**With real phones:** open a place and send its link, or scan the code on the screen. Every phone that opens it shares the same posts, live, for six hours. It needs a small Redis store (`KV_REST_API_URL`, `KV_REST_API_TOKEN`); without it the button does not show.

The posts on the first screen are made up, and yours is seen only by you. Before opening it to real posts, somebody has to look after them.

It is the same for a grandfather who can't find his way home, or a child who can't say a name. And in an earthquake, for many families at once.

![Two nights on the same street. The same man with a lantern looks up at the same house. On the left the shutters are open and someone is at the window. On the right they are closed and dark.](faro/static/art/cover.jpg)

## Why

After the 2023 fires in Hawaii, more than 2,000 people were reported missing. Later that number [fell to 66](https://news.northeastern.edu/2025/07/25/texas-flash-flood-missing-persons-reporting/). Phones fail. People can't say "I'm OK".

But finding someone can also hurt them. A mother looks for her son. A violent man looks for his ex-wife. **Their emails look the same.** No computer can tell them apart, so FARO asks the only person who knows:

> Rosa Torres is looking for Diego Torres, 14 years old. Is that you? Do you want me to tell them?

## Try it in one minute

**[Open FARO](https://faro-six-drab.vercel.app)** and play Felipe's story with FARO's real answers. You can change the emails. Then scroll down: now you are the one who was found after an earthquake. You send one email, and someone is already looking for you. Your answer is a pair of shutters: open them, or keep them closed. Then see the street from outside. Every reply comes from the real agent.

![Your room: a phone with FARO's question, and shutters you can open](docs/room.jpg)

Then watch the short film: each light is an email. It goes up for someone who is missing, and it comes down lit when that person says yes. If she says no, her shutters stay closed.

![A family hugs on a stone square at night. Paper lights have come down around them, and on the nearest one the drawing of the three of them is whole.](docs/film.jpg)

Then watch **one town, the whole first night**: 99 made-up people wrote, and the lights show what the real agent did with each email. Touch a light to read its story.

![A town at night in 3D. Each lit window is a person who wrote. Gold lines join families that got the news.](docs/town.jpg)

## Before it happens: a family word

Your phone may die after one email, and then you can't say yes. So agree on a word today and put it in that email: "our word is blue kite". Whoever knows it gets the news at once. On the page, your word becomes a light: same word, same flashes. Send the steps to your family from your phone. The word is not in them: tell it yourself.

In our computer test, families who found the right person went from 64% to 75%. A word can also fail: see [the numbers](docs/results.md).

## What it does

No app, no account, no form. Write the way you talk, in English or Spanish.

| What happens | What FARO does |
| --- | --- |
| The person says yes | The family gets the news and the place |
| The seeker knows the family word | The family gets the news at once, with no question |
| The person says no | The family is told nothing, not even that they wrote |
| "Yes, but don't say where I am" | A person on the team decides. The place stays secret |
| It is a child | The child and two people on the team must agree |
| A shelter sends a photo of its paper list | FARO reads it. A volunteer asks the person face to face |
| Someone is hurt, sick, trapped, or near gas, fire or rising water | They go to the top of the team's list |
| An email talks about a death | FARO says nothing. A person calls the family |

The model reads. Plain, tested code decides. Every sentence FARO sends was written by hand.

## Does it work?

We made a pretend town of 9,000 people, with same names, mistakes and liars. We compared FARO with a public list, the way people search today:

| | Public list | FARO |
| --- | --- | --- |
| Families who found the right person, of 3,167 | 1,657 | **2,016** |
| Families sent to a stranger | 894 | **38** |
| Liars who learned where someone is, of 301 | 120 | **1** |

**With real messages.** We also tested the reader on 1,030 messages that people sent in real disasters (Haiti, Pakistan, New York). In 70 of them someone was hurt, sick or trapped. FARO marked 64. It can miss someone, so it asks everyone: "Is someone hurt, sick or trapped? Reply URGENT."

The town is a computer test with made-up people, not a real disaster. All the numbers, and what still fails: [docs/results.md](docs/results.md).

## How it is built

```
email -> Agentboxd -> queue on disk -> reader -> matching rules -> skeptic -> asks the person -> reply
                                                                              team page (SSOJet)
```

| Part | What it does | Today |
| --- | --- | --- |
| Agentboxd | FARO's email address, signed webhooks, text from photos | The mailbox is open on the public site. Drafts hold what needs a signature |
| Adaption | Trains a bigger reader. It must beat ours on the same tests | Trained once (Qwen3.5-4B). It did not beat our reader, so FARO does not use it. [The numbers](docs/results.md) |
| Maritime | Runs the agent. It sleeps and wakes with each email | Code and tests ready, not running there yet |
| SSOJet | Sign-in and roles for the team, and a record nobody can change | Tested with a local sign-in server. It guards the signature on emails about children |
| Our reader | A small open model with our own training. It runs inside, so no message leaves | **Working** |

In the tests we kill the agent in the middle of its work: 20 of 20 people still get exactly one reply. We also run 60 random conversations of 120 steps with forged senders and tricks. No place leaves without a yes, the family word, or a decision by the team.

More: [how we decide](docs/how-we-decide.md), [security](docs/security.md), [privacy check against the Red Cross rules](docs/privacy-check.md), [guide for the team](docs/coordinator-guide.md), [deploy](docs/deploy.md).

## Run it

```
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python -m faro.get_model              # downloads 202 MB, checked by hash; optional
FARO_INSECURE_COOKIES=1 uvicorn faro.web:app --port 8080
```

Open http://localhost:8080 to play the scene, and /demo to see what the team sees. It needs no keys: each visitor gets a private room with fictional people.

```
python -m pytest                      # tests
python data/build.py                  # rebuild both datasets
python scripts/benchmark.py --builtin # score the reader
python scripts/real_test.py FOLDER --ours  # real messages, see the file
python scripts/redteam.py             # attack the checks
python scripts/guard.py               # secrets and real contacts
python scripts/simulate.py            # look for wrong reunions
python scripts/adaption_train.py start
```

**Real email in one step.** Put `AGENTBOXD_API_KEY` on the server. FARO makes its own address, signs its own webhook, and shows the address on the page. Each visitor who writes gets a made-up family of their own, and nobody meets another visitor ([faro/letters.py](faro/letters.py)). On the page you can also open a room and watch the real emails arrive:

- **Two phones, one family.** Two people write from two phones. FARO asks the one who was found, and tells the other only after a YES.
- **A child needs a signature.** The email for the family is written and held in the mailbox as an Agentboxd draft. It goes out only when a person who signed in with SSOJet reads it and says yes. If anyone writes again, or if one word of the draft changed, the signature is refused.

There is no database here: the mailbox is the memory, and the draft is the approval queue. The free plan is enough.

To run the full service for a real team, copy `.env.example`, fill it in and follow [docs/deploy.md](docs/deploy.md).

## Limits

- FARO does not send help or give medical advice. It does not replace emergency services.
- Email needs some signal. The phone keeps the message and sends it later.
- Matching handles spelling variants, two surnames and common nicknames in Spanish and English. It will miss others.
- A person who replies yes could be lying. FARO reduces that risk; it cannot remove it.
- Anyone can reply MY DATA to see what FARO keeps, or DELETE to erase it. After 30 days without emails it is erased.
- The reader misses some people in danger (6 of 70 in the real messages). With jokes, sarcasm and double meanings, 12 of 70 answers were wrong in a way that could hurt. A person must read every email.
- All people in the demo and the datasets are fictional.

## Built with

multilingual-e5-small (intfloat, MIT), CrisisLexT26 (Olteanu, Vieweg and Castillo, MIT), py3langid (BSD), Disaster Response Messages (Robert Munro, CC BY 4.0; used to train and test the reader, none of the messages are here), ONNX Runtime, FastAPI, Authlib, the Agentboxd and Adaption SDKs, and Atkinson Hyperlegible Next. The room, the street and the coast are modelled in Blender from code: [art/window.py](art/window.py) and [art/coast.py](art/coast.py). The film is made from code too: [art/lights](art/lights). The town is three.js ([web/town.src.js](web/town.src.js)) and plays a recording made by [scripts/night.py](scripts/night.py). The sounds are made in the browser. Code, tests and datasets were written with AI assistance (Claude) during the hackathon.
