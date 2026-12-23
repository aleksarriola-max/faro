"""Stress the decisions, not the reading: a simulated town where we know who is who.

People share a small pool of names, write them with slips, leave ages out and appear in shelter lists. Some seekers are
impostors. The program counts what must never happen (a family told about the wrong person, a place shared without a yes)
and what we want (reunions). Reading errors can be added with --misread.

  python scripts/simulate.py --people 3000 --seeds 5
"""
import argparse
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from faro.agent import Agent  # noqa: E402
from faro.mail import LocalMail  # noqa: E402
from faro.match import NICKNAMES  # noqa: E402
from faro.store import Store  # noqa: E402
from faro.understand import Understanding, fold  # noqa: E402

GIVEN = ("José María Juan Luis Carlos Ana Rosa Jesús Antonio Francisco Miguel Pedro Jorge Mario Manuel Daniel David Fernando Ricardo Roberto Eduardo "
         "Alejandra Andrea Andrés Sofía Lucía Elena Isabel Carmen Teresa Guadalupe Gabriela Rafael Óscar Diego Javier Patricia Silvia Claudia Verónica Marta "
         "Julia Valeria Camila Santiago Samuel Víctor Alberto Enrique Ernesto Lorenzo").split()
SURNAMES = ("López García Pérez Hernández González Rodríguez Martínez Ramírez Morales Castillo Méndez Vásquez Cruz Torres Díaz Reyes Gómez Ortiz Aguilar Juárez "
            "Ramos Flores Rivera Chávez Mejía Molina Castro Ruiz Alvarado Mendoza Estrada Velásquez Xol Choc Tzul Ajú Barrios Fuentes Salazar León").split()
PLACES = ["la escuela central", "el estadio", "la iglesia San Juan", "el mercado", "la biblioteca", "el gimnasio", "la zona 3", "el parque central"]
NICK = {}
for k, v in NICKNAMES.items():
    NICK.setdefault(v, []).append(k.title())


class Oracle:
    """Hands the agent the facts of each message, as a perfect reader would, or with a share of them damaged."""
    name = "simulated reader"

    def __init__(self, misread, rnd):
        self.facts, self.misread, self.rnd = {}, misread, rnd

    def __call__(self, text):
        u = self.facts[text.rsplit("#", 1)[1].strip()]
        for p in u.people:
            if self.rnd.random() < self.misread:
                hurt = self.rnd.choice(["age", "surname", "wrong age"])
                if hurt == "age":
                    p["age"] = None
                elif hurt == "surname":
                    p["name"] = p["name"].split()[0]
                elif p.get("age"):
                    p["age"] = max(1, min(99, p["age"] + self.rnd.choice([-20, -10, 10, 20])))
        return u


def zipf(rnd, items):
    return rnd.choices(items, weights=[1 / (i + 3) for i in range(len(items))])[0]


def slip(rnd, word):
    swaps = [("z", "s"), ("s", "z"), ("v", "b"), ("b", "v"), ("h", ""), ("c", "s"), ("ll", "y"), ("j", "g")]
    low = fold(word)
    options = [(a, b) for a, b in swaps if a in low[1:]]
    if options and rnd.random() < 0.7:
        a, b = rnd.choice(options)
        i = low.index(a, 1)
        return (low[:i] + b + low[i + len(a):]).title()
    i = rnd.randrange(1, len(low))
    return (low[:i] + low[i + 1:]).title()


def written(rnd, p, noise):
    given, last = p["given"], p["last"]
    r = rnd.random()
    g = given if r < 0.35 else given[:1] if r < 0.93 else given[1:] or given
    if rnd.random() < 0.08 and fold(g[0]) in NICK:
        g = [rnd.choice(NICK[fold(g[0])])]
    r = rnd.random()
    s = last if r < 0.35 else last[:1] if r < 0.9 else []
    words = [slip(rnd, w) if rnd.random() < noise else w for w in g + s]
    age = None if rnd.random() < 0.35 else p["age"] + rnd.choice([0, 0, 0, 0, 1, -1])
    return {"name": " ".join(words), "age": age if age is None or age > 0 else 1, "pid": p["id"]}


def list_search(agent, truth, by_id):
    """The same town without FARO: a public list anyone can search by first name and surname, ignoring accents. Ages that
    clearly differ are ruled out. It gets the same details FARO got, including the ones FARO had to ask for."""
    def key(name):
        w = fold(name).split()
        return (w[0], w[-1] if len(w) < 3 else w[-2]) if len(w) > 1 else None

    board = {}
    for c in agent.s.rows("SELECT * FROM cases"):
        if c["id"] not in truth:
            for q in c["facts"]["people"]:
                board.setdefault(key(q["name"]), []).append(q)
    out = Counter()
    for k, v in truth.items():
        c = agent.case(k)
        if not c:
            continue
        q = c["facts"]["people"][0]
        hits = [b for b in board.get(key(q["name"]), []) if key(q["name"]) and not (b["age"] and q["age"] and abs(b["age"] - q["age"]) > 2)]
        right = any(b["pid"] == v["pid"] for b in hits)
        if v["kind"] == "impostor":
            out["list search: impostors"] += 1
            out["list search: impostors who see the person"] += right
        elif by_id[v["pid"]]["how"] != "silent":
            out["list search: families who see the right person"] += right
            out["list search: families who see a stranger"] += any(b["pid"] != v["pid"] for b in hits)
    return out


def run(people=3000, seed=1, noise=0.12, misread=0.0, careless=0.01, word=0.0):
    rnd = random.Random(seed)
    town = []
    while len(town) < people:
        a, b = zipf(rnd, SURNAMES), zipf(rnd, SURNAMES)
        for _ in range(rnd.randint(1, 5)):
            given = [zipf(rnd, GIVEN)] + ([zipf(rnd, GIVEN)] if rnd.random() < 0.5 else [])
            town.append({"id": len(town), "given": given, "last": [a, b], "age": rnd.randint(2, 88), "home": (a, b, len(town) // 3)})
    town = town[:people]
    homes = {h: rnd.random() < word for h in {p["home"] for p in town}} if word else {}  # families that agreed on a word before
    secret = lambda p: f" Nuestra palabra es casa{p['home'][0]}{p['home'][2]}." if homes.get(p["home"]) else ""  # noqa: E731
    now = [1_000_000.0]
    oracle = Oracle(misread, rnd)
    agent = Agent(Store(":memory:"), oracle, LocalMail(), clock=lambda: now[0])
    events, truth, n = [], {}, 0

    for p in town:  # how each person shows up, if they do
        r = rnd.random()
        p["how"] = "self" if r < 0.55 else "list" if r < 0.72 else "neighbour" if r < 0.77 else "silent"
        place = rnd.choice(PLACES)
        if p["how"] in ("self", "neighbour"):
            events.append(("found", p, place))
        elif p["how"] == "list":
            events.append(("listed", p, place))
    rosters = {}
    for e in [e for e in events if e[0] == "listed"]:
        rosters.setdefault((e[2], rnd.randrange(6)), []).append(e[1])
    events = [e for e in events if e[0] != "listed"] + [("roster", ps, place) for (place, _), ps in rosters.items()]
    for p in town:
        if rnd.random() < 0.45:
            events.append(("seek", p, rnd.choice(PLACES)))
        if rnd.random() < 0.03:
            events.append(("impostor", p, rnd.choice(PLACES)))
    rnd.shuffle(events)

    def send(sender, thread, text):
        nonlocal n
        n += 1
        now[0] += rnd.uniform(1, 30)
        agent.receive({"id": f"m{n}", "thread_id": thread, "inbox_id": "s", "from": sender, "text": text, "trusted": True, "risky": False, "auto": False})

    def tell(sender, thread, intro, u):
        key = f"k{n}"
        oracle.facts[key] = u
        send(sender, thread, f"{intro} #{key}")

    asked, direct, yeses, read = Counter(), Counter(), set(), [0]
    by_id = {q["id"]: q for q in town}
    answered = set()

    def complete(sender, thread, u, p):
        """FARO asks for a missing surname or age. Most people reply with it."""
        q = u.people[0]
        if rnd.random() < 0.7 and (q["age"] is None or len(q["name"].split()) == 1):
            full = {"name": " ".join([p["given"][0], p["last"][0]]), "age": p["age"], "pid": p["id"]}
            agent.work()
            tell(sender, thread, "Le mando el dato que me pidio, disculpe la demora.", Understanding(u.intent, people=[full], location=u.location, reporter=u.reporter))

    def react():
        """Everyone answers what FARO asked. People know whether they are the one being looked for."""
        for _ in range(4):
            agent.work()
            busy = False
            for m in agent.mail.sent[read[0]:]:
                if ":narrow:" in m["key"] and rnd.random() < 0.7:
                    case = agent.case(int(m["key"].split(":")[0]))
                    q = by_id[truth[case["id"]]["pid"]]
                    tell(case["sender"], case["thread_id"], "Le mando los datos completos que me pidio de esta persona.", Understanding(
                        "search", people=[{"name": " ".join(q["given"] + q["last"]), "age": q["age"], "pid": q["id"]}], reporter="Familiar"))
                    busy = True
            read[0] = len(agent.mail.sent)
            for m in agent.s.rows("SELECT * FROM matches WHERE state IN ('asked','approval')"):
                key = (m["id"], m["state"], m["said_yes"], m["proxy"])
                if key in answered:
                    continue
                answered.add(key)
                target, person = truth[m["sought"]], m["found_person"]["pid"]
                right = target["pid"] == person
                found = agent.case(m["found"])
                if m["state"] == "approval":
                    busy = agent.decide(m["id"], "approve" if m["said_yes"] else "ask", "coordinator") or busy
                    continue
                asked[person] += 1
                direct[person] += not m["proxy"]
                if not right:
                    yes = rnd.random() < careless
                elif target["kind"] == "impostor":
                    yes = False
                else:
                    yes = rnd.random() < 0.88
                    if not yes and rnd.random() < 0.9:
                        continue  # never answers
                if yes:
                    yeses.add(m["id"])
                code = f" {m['id']}" if m["proxy"] else ""
                send(found["sender"], found["thread_id"], ("si" if yes else "no") + code)
                busy = True
            if not busy:
                return

    t0 = time.time()
    for i, (kind, p, place) in enumerate(events):
        if kind == "found":
            own = p["how"] == "self"
            name = written(rnd, p, noise)
            intro = "Soy yo, estoy bien." if own else "Vi a esta persona, esta a salvo."
            if own and rnd.random() < 0.15:
                intro += " Avisen a mi familia."
            intro += secret(p) if own else ""
            u = Understanding("safe", people=[name], location=place)
            tell(f"p{p['id'] if own else 'n%d' % i}@x.com", f"f{i}", intro, u)
            complete(f"p{p['id'] if own else 'n%d' % i}@x.com", f"f{i}", u, p)
        elif kind == "roster":
            tell(f"shelter{i}@x.com", f"r{i}", "Lista", Understanding("safe", people=[written(rnd, q, noise) for q in p], location=place, source="list"))
        else:
            person = written(rnd, p, noise)
            sender = f"{kind}{i}@x.com"
            before = agent.s.row("SELECT max(id) n FROM cases")["n"] or 0
            truth[before + 1] = {"pid": p["id"], "kind": kind}
            agent.work()
            before = agent.s.row("SELECT max(id) n FROM cases")["n"] or 0
            truth[before + 1] = {"pid": p["id"], "kind": kind}
            u = Understanding("search", people=[person], reporter="Familiar", location=rnd.choice([None, place]))
            tell(sender, f"s{i}", "Busco a alguien." + (secret(p) if kind == "seek" else " Nuestra palabra es adivino." if word else ""), u)
            complete(sender, f"s{i}", u, p)
        react()
    seconds = time.time() - t0

    out = Counter()
    linked = set()
    for m in agent.s.rows("SELECT * FROM matches"):
        target = truth[m["sought"]]
        right = target["pid"] == m["found_person"]["pid"]
        out["pairs compared and kept"] += 1
        out["pairs that were the right person"] += right
        if m["state"] == "connected":
            out["families told"] += 1
            out["told without a yes"] += m["id"] not in yeses and not agent.s.row("SELECT 1 x FROM audit WHERE action='match connected' AND case_id=? AND detail='knew the family word'", m["found"])
            if not right:
                kin = by_id[target["pid"]]["home"] == by_id[m["found_person"]["pid"]]["home"]
                out["told about the wrong person"] += 1
                out["of them, a relative with the same name"] += kin
            if target["kind"] == "impostor":
                out["impostors told"] += 1
            if right and target["kind"] == "seek":
                linked.add(m["sought"])
    why = Counter()
    for k, v in truth.items():
        q = by_id[v["pid"]]
        if v["kind"] != "seek" or q["how"] == "silent" or not agent.case(k) or k in linked:
            continue
        row = [m for m in agent.s.rows("SELECT * FROM matches WHERE sought=?", k) if m["found_person"]["pid"] == v["pid"]]
        why["not reunited: never compared (a detail is missing or differs)" if not row else f"not reunited: {row[0]['state']}"] += 1
    out.update(why)
    reachable = [k for k, v in truth.items() if v["kind"] == "seek" and by_id[v["pid"]]["how"] != "silent" and agent.case(k)]
    out["families searching for someone who reported"] = len(reachable)
    out["reunited"] = len(linked)
    out["people asked at least once"] = len(asked)
    out["questions sent"] = sum(asked.values())
    out["most questions to one person"] = max(direct.values(), default=0)
    out["messages"] = n
    out["seconds"] = round(seconds, 1)
    out.update(list_search(agent, truth, by_id))
    out["audit trail intact"] = agent.s.verify_audit() is None
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--people", type=int, default=3000)
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--misread", type=float, default=0.0)
    ap.add_argument("--careless", type=float, default=0.01, help="chance that a person says yes to a stranger's question")
    ap.add_argument("--word", type=float, default=0.0, help="share of families that agreed on a word before the disaster")
    a = ap.parse_args()
    total, most = Counter(), 0
    for s in range(1, a.seeds + 1):
        r = run(a.people, s, misread=a.misread, careless=a.careless, word=a.word)
        total.update({k: v for k, v in r.items() if not isinstance(v, bool)})
        assert r["audit trail intact"]
        most = max(most, r["most questions to one person"])
    total["most questions to one person"] = most
    result = {"people": a.people * a.seeds, "misread": a.misread, "careless yes": a.careless, **({"families with a word": a.word} if a.word else {}), **total,
              "reunion rate": round(total["reunited"] / total["families searching for someone who reported"], 3),
              "questions about the right person": round(total["pairs that were the right person"] / total["pairs compared and kept"], 3)}
    slug = f"simulation-misread{int(a.misread * 100)}-careless{int(a.careless * 100)}" + (f"-word{int(a.word * 100)}" if a.word else "")
    if a.people * a.seeds >= 9000:  # a quick try must not replace the published numbers
        (ROOT / "docs" / f"{slug}.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))
