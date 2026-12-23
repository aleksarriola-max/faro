"""One night in a made-up town, played by the real agent. The 3D town on the site shows this recording.

Every email below is written from templates with made-up names. Everything FARO says and decides comes from faro/agent.py.

  python scripts/night.py        writes faro/static/night.json
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from faro.agent import Agent  # noqa: E402
from faro.mail import LocalMail  # noqa: E402
from faro.store import Store  # noqa: E402
from faro.understand import Understander  # noqa: E402

HOUSES = 132
rnd = random.Random(11)
PLACES = {"en": ["the north school", "the stadium", "the city library", "the church"], "es": ["la escuela Norte", "el estadio", "la biblioteca", "la iglesia"],
          "pt": ["a escola Norte", "o estádio", "a biblioteca", "a igreja"], "fr": ["l'école Nord", "le stade", "la bibliothèque", "l'église"]}
NAMES = {
    "en": ("Emma Liam Olivia Noah Grace Henry Alice Owen Ruby Jack Clara Miles Nora Felix Hazel Simon Lucy Peter Ivy Mark Joan Colin Tess Hugh".split(), "Whitfield Harper Mercer Ellison Barlow Quinn Archer Fenwick Lowell Marsh Pruitt Hadley Voss Tilden Rourke Keane".split()),
    "es": ("Lucía Mateo Carmen Hugo Elena Tomás Julia Bruno Alma Iván Rosa Pablo Inés Raúl".split(), "Salcedo Robles Montes Ibarra Luján Peralta Rosales Cordero Villalba Quiroga".split()),
    "pt": ("Marina Rafael Beatriz Caio Helena Davi Lara Tiago".split(), "Tavares Moreira Pinheiro Siqueira Bastos".split()),
    "fr": ("Claire Hugo Manon Paul Élise Rémi Jeanne Luc".split(), "Moreau Lambert Girard Chevalier Perrin".split())}
KIN = {"en": ["sister", "brother", "mother", "father", "wife", "husband"], "es": ["hermana", "hermano", "mamá", "papá", "esposa", "esposo"], "pt": ["irmã", "irmão", "mãe", "pai", "esposa", "marido"], "fr": ["sœur", "frère", "mère", "père", "femme", "mari"]}
SHE = set("Emma Olivia Grace Alice Ruby Clara Nora Hazel Lucy Ivy Joan Tess Lucía Carmen Elena Julia Alma Rosa Inés Marina Beatriz Helena Lara Claire Manon Élise Jeanne".split())
WORDS = {"en": ["red kite", "pancake", "thunder", "marble"], "es": ["tortuga", "barco rojo", "canela"], "pt": ["jabuti", "girassol"], "fr": ["tournesol", "papillon"]}
SAFE = {"en": ["I'm {n}, {a}, I'm safe at {p}", "this is {n}, {a} years old. I'm ok, I'm at {p}", "Hi, {n} here, {a}. I'm fine at {p}. My phone is almost dead"],
        "es": ["Soy {n}, {a} años, estoy bien en {p}", "hola soy {n} tengo {a} años estoy a salvo en {p}", "Soy {n}, {a}. Estoy bien, me queda poca batería, estoy en {p}"],
        "pt": ["Sou {n}, {a} anos, estou bem em {p}", "oi aqui é {n}, {a} anos, estou a salvo em {p}"],
        "fr": ["Je suis {n}, {a} ans, je vais bien, je suis à {p}", "Je m'appelle {n}, {a} ans, je suis en sécurité à {p}"]}
SEEK = {"en": ["Looking for my {k} {n}, {a}. I'm {s}", "Has anyone seen my {k} {n}, {a} years old? I'm {s}"], "es": ["Busco a mi {k} {n}, {a} años. Soy {s}", "¿Alguien ha visto a mi {k} {n}, {a} años? Soy {s}"],
        "pt": ["Procuro {m} {k} {n}, {a} anos. Sou {s}"], "fr": ["Je cherche {m} {k} {n}, {a} ans. Je suis {s}"]}
SAY = {"yes": {"en": "yes", "es": "sí", "pt": "sim", "fr": "oui"}, "no": {"en": "no", "es": "no", "pt": "não", "fr": "non"},
       "part": {"en": "yes, but don't say where I am", "es": "sí, pero no digas dónde estoy", "pt": "sim, mas não diga onde estou", "fr": "oui, mais pas où je suis"}}
WORD = {"en": ". Our word is {w}", "es": ". Nuestra palabra es {w}", "pt": ". Nossa palavra é {w}", "fr": ". Notre mot est {w}"}

now = [0.0]
START = 1_787_270_400.0 + 19 * 3600  # an invented evening, 19:00
agent = Agent(Store(":memory:"), Understander(), LocalMail(), clock=lambda: START + now[0] * 60, minor_approvals=2)
homes = list(range(HOUSES))
rnd.shuffle(homes)
people, used, queue, sent = {}, set(), [], [0]


def person(lang, last=None, child=False):
    while True:
        first = rnd.choice(NAMES[lang][0])
        name = f"{first} {last or rnd.choice(NAMES[lang][1])}"
        if name not in used:
            break
    used.add(name)
    pid = len(people)
    people[pid] = {"h": homes.pop(), "n": name, "l": lang, "a": rnd.randint(7, 15) if child else rnd.randint(19, 78), "e": [], "s": []}
    return pid


def at(t, pid, text):
    queue.append((t, pid, text))


def deliver(t, pid, text):
    now[0] = t
    who = people[pid]
    who["e"].append([round(t, 1), 0, text])
    agent.receive({"id": f"m{len(sent)}-{t}-{pid}", "thread_id": f"t{pid}", "inbox_id": "n", "from": f"{pid}@example.com", "text": text, "trusted": True, "risky": False, "auto": False})
    agent.work()
    collect()


def collect():
    for m in agent.mail.sent[sent[0]:]:
        pid = int(m["to"].split("@")[0]) if "to" in m else int(agent.case_sender(m))
        people[pid]["e"].append([round(now[0] + 0.2, 1), 1, "\n\n".join(m["text"].split("\n\n")[:-2])])
    sent[0] = len(agent.mail.sent)


def family(lang, how, child=False, word=False):
    last = rnd.choice(NAMES[lang][1])
    lost, seeker = person(lang, last, child), person(lang, last)
    L, S = people[lost], people[seeker]
    girl = L["n"].split()[0] in SHE
    kin = {"en": "daughter" if girl else "son", "es": "hija" if girl else "hijo", "pt": "filha" if girl else "filho", "fr": "fille" if girl else "fils"}[lang] if child else rnd.choice(KIN[lang][0 if girl else 1::2])
    mine = {"pt": "minha" if girl else "meu", "fr": "ma" if girl else "mon"}.get(lang, "")
    w = WORD[lang].format(w=rnd.choice(WORDS[lang])) if word else ""
    t = rnd.uniform(6, 430)
    first, second = (t, t + rnd.uniform(15, 150))[::rnd.choice([1, -1])]
    at(first, lost, rnd.choice(SAFE[lang]).format(n=L["n"], a=L["a"], p=rnd.choice(PLACES[lang])) + w)
    at(second, seeker, rnd.choice(SEEK[lang]).format(k=kin, n=L["n"], a=L["a"], s=S["n"], m=mine) + w)
    L["will"] = how


for i in range(27):
    family(rnd.choices(["en", "es", "pt", "fr"], [10, 6, 3, 3])[0], "yes", child=i in (4, 13, 21), word=i % 4 == 1)
for lang in ("en", "es", "en"):
    family(lang, "no")
for lang in ("en", "es"):
    family(lang, "part")
family("en", "silent")
for lang in ["en"] * 9 + ["es"] * 6 + ["pt"] * 2 + ["fr"] * 2:  # safe, nobody has asked yet
    p = person(lang)
    at(rnd.uniform(3, 600), p, rnd.choice(SAFE[lang]).format(n=people[p]["n"], a=people[p]["a"], p=rnd.choice(PLACES[lang])))
for lang in ["en"] * 4 + ["es"] * 3:  # still looking at dawn
    lost, p = rnd.choice(NAMES[lang][0]) + " " + "Ashdown" if lang == "en" else rnd.choice(NAMES[lang][0]) + " Zamudio", person(lang)
    at(rnd.uniform(20, 500), p, SEEK[lang][0].format(k=KIN[lang][0 if lost.split()[0] in SHE else 1], n=lost, a=rnd.randint(20, 70), s=people[p]["n"], m=""))
for t, lang, text in [(34, "en", "I'm {n}, {a}, I'm trapped in my kitchen, the door won't open"), (128, "es", "mi abuela necesita insulina, no tenemos desde ayer. Soy {n}, {a} años"),
                      (221, "en", "This is {n}, {a}. Water is coming in, we are on the roof"), (305, "pt", "Sou {n}, {a} anos, há fogo no andar de baixo e não podemos sair"),
                      (72, "en", "We need water and blankets at the church, there are 20 of us. {n}"), (150, "fr", "je peux accueillir deux familles chez moi. {n}"), (260, "es", "puedo llevar agua en mi camioneta. {n}")]:
    p = person(lang)
    at(t, p, text.format(n=people[p]["n"], a=people[p]["a"]))
queue.sort()

answered, decided = set(), {}
while queue or any(k not in answered for k in decided):
    if not queue:
        break
    t, pid, text = queue.pop(0)
    deliver(t, pid, text)
    for m in agent.s.rows("SELECT * FROM matches"):
        if m["state"] == "asked" and m["id"] not in answered:
            answered.add(m["id"])
            owner = int(agent.case(m["found"])["sender"].split("@")[0])
            will = people[owner].get("will", "yes")
            if will != "silent":
                queue.append((t + rnd.uniform(4, 26), owner, SAY[will][people[owner]["l"]]))
        if m["state"] == "approval" and m["id"] not in decided:
            decided[m["id"]] = t
            now[0] = t + 12
            for who in ("team-1", "team-2"):
                if agent.case(m["found"]) and agent.s.row("SELECT state FROM matches WHERE id=?", m["id"])["state"] == "approval":
                    agent.decide(m["id"], "approve", who)
            agent.work()
            collect()
    for c in agent.untaken():
        now[0] = t + 5
        agent.take(c["id"], "team-1")
    queue.sort()

owner = lambda cid: int(agent.case(cid)["sender"].split("@")[0])  # noqa: E731
links = []
for m in agent.s.rows("SELECT * FROM matches WHERE state<>'queued'"):
    done = m["state"] in ("connected", "declined")
    word = bool(agent.s.row("SELECT 1 x FROM audit WHERE case_id=? AND action='match connected' AND detail='knew the family word'", m["found"]))
    links.append({"a": owner(m["sought"]), "b": owner(m["found"]), "t": round((m["created"] - START) / 60, 1), "u": round((m["updated"] - START) / 60, 1) if done else None,
                  "r": "no" if m["state"] == "declined" else "word" if word else "yes" if m["said_yes"] and done else "part" if done else "wait", "c": agent._minor(m)})
for c in agent.s.rows("SELECT * FROM cases"):
    f = c["facts"]
    people[owner(c["id"])]["k"] = "danger" if f.get("peril") or f["medical"] else {"safe": "safe", "search": "search"}.get(f["intent"], "other")
rows = [{k: p[k] for k in ("h", "n", "l", "e", "k")} for p in people.values()]
out = {"minutes": 720, "houses": HOUSES, "people": rows, "links": links}
(ROOT / "faro/static/night.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
from collections import Counter  # noqa: E402
print(len(rows), "people,", sum(len(p["e"]) for p in rows), "emails", Counter(x["r"] for x in links), Counter(p["k"] for p in rows), max(e[0] for p in rows for e in p["e"]))
