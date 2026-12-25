"""Teach FARO's reader the two things a lost-person message needs, together: who writes, and who each name is.

It learns from data/lost_lessons.txt: situations, filled with made-up people, written badly on purpose (no accents, no capitals, typing mistakes, voice typing).
Writes faro/lost.npz. Input: one vector per word from the untouched language model. It runs with numpy. Usage: python scripts/train_lost.py [copies]
"""
import random
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
from faro import semantic  # noqa: E402

rnd = random.Random(5)
KINDS = ("found", "lost", "self", "other")
TAGS = ("O", "w", "f", "o", "a")  # nothing, the lost one, their family, somebody else, the age of the lost one
NAMES = """Abel Abril Adela Adrián Agustín Aiden Alana Alba Aldo Alexa Alicia Alina Alma Alondra Amber Amelia Ana Andrea Andrés Angela Anita Antonia Araceli Ariel Arturo Ashley Aurora Austin Axel Beatriz Becky Benito Bianca Blake Blanca Boris
Brandon Brianna Bryan Camila Carla Carlos Carmen Carolina Carter Cecilia Celia César Chloe Chris Clara Claudia Connor Cora Cristian Cynthia Daisy Daniel Daniela David Débora Derek Diana Diego Dolores Donna Dora Dylan Eduardo Edith Elena Elías Elisa Emilia Emilio Emily Emma Enrique
Erick Ernesto Esteban Estela Ethan Eva Evelyn Fabián Fátima Felipe Félix Fernanda Fernando Fidel Flor Frank Gabriel Gabriela Gavin George Gerardo Gina Gonzalo Grace Graciela Greg Guadalupe Gustavo Hannah Héctor Helena Henry Hilda Homero Hugo Ian Ignacio Iker Inés Irene Irma
Isabel Isabella Isla Israel Itzel Jack Jacob Jaime James Janet Jared Javier Jayden Jennifer Jesús Jimena Joaquín Joe Joel John Jorge José Joseph Josh Juan Juana Judith Julia Julián Julio Karina Kate Katie Kayla Kelly Kimberly Lara Laura Leah Lety Lidia Lili Lily Linda Lisa Liz Logan Lorena Lucas
Lucía Lucy Luis Luisa Luke Luna Luz Lynn Mabel Manuel Marcela Marco Margarita María Mariana Mario Marisol Marta Mary Mateo Matías Matt Mauricio Maxi Megan Melissa Memo Mercedes Mia Micaela Miguel Mike Milton Miriam Mónica Morgan Nacho Nancy Naomi Natalia Nathan Nayeli Nelly Nick Nicolás Nico Noah Nora Norma
Octavio Ofelia Olga Oliver Olivia Omar Pablo Paco Pamela Paola Patricia Patrick Paty Paula Pedro Penélope Pilar Rafael Ramiro Ramón Raquel Rebeca Regina Renata Ricardo Rita Robert Roberto Rodrigo Román Rosa Rosario Roxana Rubén Ruth Ryan Sam Samuel Sandra Santiago Saúl Sebastián Sergio Silvia Simón Sofía Sofi Sonia Sophie Steve
Susana Tamara Tania Tatiana Teresa Thomas Tina Tomás Trevor Tyler Valentina Valeria Vanessa Verónica Vicente Víctor Victoria Violeta Virginia Walter Wendy William Ximena Yahir Yesenia Yolanda Zack Chuy Beto Lupita Pepe Toño Quique Kenji Aisha Ahmed Yuki Wei Fatou Dimitri Ingrid Søren Priya Ravi Amina Kofi Lindiwe Jun Hana Nour Tariq""".split()
SKIP = set("oscar molly alfredo ben julieta martin ella gloria caleb sara elisa".split())
KID_ES = "un niño|una niña|un nene|una nena|un chamaquito|una chiquilla|un pequeño|un bebé|un adolescente|una muchachita|un anciano|una señora mayor|un viejito|una abuelita|un señor confundido|dos niñas|una criatura".split("|")
KID_EN = "a boy|a girl|a small child|a toddler|a kid|a baby|a teenage girl|an old man|an elderly woman|a confused gentleman|two little boys|a little one|some kid|a young girl".split("|")
MY_ES = "mi hijo|mi hija|mi niña|mi niño|mi bebé|mi chiquito|mi nieto|mi nieta|mi sobrino|mi hermanita|mi papá|mi mamá|mi abuelo|mi abuela|mi suegro|mi esposo|mi hijo menor|mi hija la más chica|mi tío|mi primo".split("|")
MY_EN = "my son|my daughter|my little boy|my baby girl|my grandson|my granddaughter|my nephew|my little sister|my dad|my mom|my grandpa|my grandma|my father-in-law|my wife|my youngest|my oldest son|my uncle|my cousin".split("|")
DIGITS_ES = "uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince".split()
DIGITS_EN = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen".split()
START_ES = ["", "", "", "", "hola, ", "buenas, ", "oigan, ", "disculpe, ", "bueno mira, ", "este, ", "ayuda, ", "perdón que moleste, ", "a ver, ", "urgente: ", "señorita, ", "por favor, ", "no sé si es aquí pero ", "buenas tardes, le escribo porque "]
START_EN = ["", "", "", "", "hi, ", "hello, ", "hey, ", "excuse me, ", "um so ", "ok so ", "help, ", "sorry to bother you, ", "listen, ", "urgent: ", "please, ", "not sure if this is the place but ", "good evening, I'm writing because "]
NAME_ES = [". Se llama {w}", ", se llama {w}", ". Es {w}, {a} años", ". {w}, {a} años", ". Su nombre es {w}, tiene {a} años", " y se llama {w}", ", {w}, de {a}", ". Dice llamarse {w}"]
NAME_EN = [". His name is {w}", ", her name is {w}", ". It's {w}, {a} years old", ". {w}, {a}", ". The name is {w}, {a} years old", " called {w}", ", {w}, age {a}", ". Goes by {w}"]
AGE_ES, AGE_EN = [". Tiene {a} años", ", tiene {a}", ", como de {a} años", ". {a} años", ", {a} añitos"], [". She's {a}", ", he is {a}", ", about {a} years old", ". {a} years old", ", {a} yo"]
MORE = {
    "found": ([". Su mamá se llama {f}", ". Dice que vino con su papá {f}", ". Busca a su abuela {f}", ". No es nada mío", ". Mi esposo {o} también está aquí", ". Estamos esperando", ". Yo soy {o}, trabajo aquí", ". Vengan por favor", ". ¿Alguien lo conoce?", ". No sabemos de quién es", ". Su familia no aparece", ". Mi hijo {o} le prestó un juguete", ". Llamen a su mamá {f}"],
              [". Mom's name is {f}", ". Says dad is {f}", ". Looking for grandma {f}", ". Not related to me", ". My husband {o} is here too", ". We are waiting", ". I'm {o}, I work here", ". Please come", ". Does anyone know him?", ". We don't know whose kid this is", ". The family hasn't shown up", ". My son {o} gave her a toy", ". Somebody call his mother {f}"]),
    "lost": ([". Soy {f}", ". Soy su mamá, {f}", ". Le habla su tía {f}", ". Por favor", ". Ya busqué por todos lados", ". Mi otro hijo {o} está conmigo", ". Mi esposo {o} lo está buscando también", ". No sé qué hacer", ". Si lo ven díganle que lo espero", ". Venía con su hermana {o}", ". Avísenme", ". - {f}", ". Atentamente {f}, su papá"],
             [". I'm {f}", ". I'm her mom, {f}", ". This is his aunt {f}", ". Please", ". I looked everywhere", ". My other son {o} is with me", ". My husband {o} is searching too", ". I don't know what to do", ". If you see him tell him I'm waiting", ". Was with her sister {o}", ". Let me know", ". - {f}", ". {f} here, his dad"]),
    "self": ([". Tengo miedo", ". Tengo {a} años", ". Ayuda", ". Mi mamá se llama {f}", ". Me llamo {w}"], [". I'm scared", ". I'm {a}", ". Help", ". My mom is {f}", ". My name is {w}"]),
    "other": (["", ". Gracias", ". Saludos, {o}", ". Soy {o}"], ["", ". Thanks", ". Regards, {o}", ". I'm {o}"])}
LOOKS_ES = [". Lleva una camisa roja", ", pantalón azul", ". Trae gorra", ", suéter gris", ". Vestido blanco con flores", ", tenis verdes", ". Pelo corto", ", con lentes", ". Está cerca de la entrada", ". Trae uniforme"]
LOOKS_EN = [". Red shirt", ", blue pants", ". Has a cap", ", gray sweater", ". White dress with flowers", ", green sneakers", ". Short hair", ", glasses", ". Near the entrance", ". School uniform"]
SLOT = re.compile(r"\{(\w)\}")
SHORT_ES = {"que": ["q", "k", "ke"], "por": ["x"], "porque": ["xq", "pq"], "aquí": ["aki", "aqi", "aca"], "tiene": ["tine", "tien"], "está": ["sta", "esta", "ta"], "hay": ["ay", "ai"], "años": ["anos", "añoz", "añs"], "también": ["tmb"], "encontré": ["encontre", "encntre"], "llama": ["yama", "llma"], "hijo": ["ijo", "hjo"], "hija": ["ija"], "para": ["pa"], "señor": ["sr"], "de": ["d"], "con": ["cn"], "mamá": ["ma", "mami", "mama"], "no": ["no", "n"], "dice": ["dise"], "conmigo": ["comigo", "cnmigo"]}
SHORT_EN = {"you": ["u"], "your": ["ur"], "are": ["r"], "with": ["w", "wit"], "please": ["pls", "plz"], "his": ["hes"], "he's": ["hes", "he s"], "she's": ["shes"], "i'm": ["im"], "can't": ["cant"], "the": ["da", "teh", "the"], "and": ["n", "nd"], "found": ["foud", "fnd"], "looking": ["lookin"], "name": ["nme"], "here": ["hre", "here"], "years": ["yrs", "yr"], "because": ["bc", "cuz"], "someone": ["sum1"], "isn't": ["isnt"], "don't": ["dont"], "there's": ["theres"], "family": ["fam"], "little": ["lil"], "to": ["2", "to"]}


def bare(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c) or c == "\u0303")


def is_es(t):
    return len(re.findall(r"(?i)\b(?:el|la|un|una|que|se|mi|no|está|es|con|de|los|soy|su|hay|y|en|le|tengo|estoy|gracias|dónde|del|perd\w+|ya|al)\b", t)) >= len(re.findall(r"(?i)\b(?:the|a|and|is|my|i|he|she|to|in|with|was|her|his|we|it|for|are|not|they|here|you|i'm|at|she's|he's|there)\b", t))


def fill(kind, text, es):
    """The message in pieces: (letters, tag)."""
    if kind != "other":
        if "{w}" not in text and kind != "self" and rnd.random() < .55:
            text += rnd.choice(NAME_ES if es else NAME_EN)
        if "{a}" not in text and rnd.random() < .4:
            text += rnd.choice(AGE_ES if es else AGE_EN)
        extra = MORE[kind][0 if es else 1] + (LOOKS_ES if es else LOOKS_EN if kind != "self" else [])
        for x in rnd.sample(extra, rnd.choice([0, 0, 1, 1, 2, 3])):
            if not ("{f}" in x and "{f}" in text) and not ("{w}" in x and "{w}" in text) and not ("{a}" in x and "{a}" in text):
                text += x
    elif rnd.random() < .3:
        text += rnd.choice(MORE["other"][0 if es else 1])
    text = rnd.choice(START_ES if es else START_EN) + text
    names, old = rnd.sample(NAMES, 9), re.search(r"\b(?:señor|señora|anciano|viejit|abuel|papá se|mamá se|Alzheimer|gentleman|old lady|old man|elderly|grandpa|grandma|dad|father|mother|hotel|walk)\b", text)
    who, fam = names[0], names[1]
    if rnd.random() < .12:
        who += " " + rnd.choice(NAMES)
    if rnd.random() < .12:
        fam += " " + rnd.choice(NAMES)
    out, last, rest = [], 0, iter(names[2:])
    for m in SLOT.finditer(text):
        out.append((text[last:m.start()], "O"))
        s, last = m[1], m.end()
        if s == "w":
            out.append((who, "w"))
        elif s == "f":
            out.append((fam, "f"))
        elif s == "o":
            out.append((next(rest), "o"))
        elif s in "ab":
            n = rnd.randint(60, 92) if old and s == "a" else rnd.randint(2, 14)
            out.append((str(n) if n > 15 or rnd.random() < .6 else (DIGITS_ES if es else DIGITS_EN)[n - 1], "a" if s == "a" else "O"))
        else:
            out.append((rnd.choice({"k": KID_ES, "K": KID_EN, "m": MY_ES, "M": MY_EN}[s]), "O"))
    out.append((text[last:], "O"))
    return [p for p in out if p[0]]


def spoil(parts, es):
    """The way people really type."""
    mood = rnd.random()
    if mood < .3:
        return parts
    lower, flat, hurry = rnd.random() < .75, rnd.random() < .7, rnd.random() < .5
    voice = rnd.random() < .3
    upper = rnd.random() < .05
    out = []
    for t, tag in parts:
        if hurry and tag == "O":
            table = SHORT_ES if es else SHORT_EN
            t = re.sub(r"[\w'ñáéíóú]+", lambda m: rnd.choice(table[m[0].lower()]) if m[0].lower() in table and rnd.random() < .45 else m[0], t)
            t = re.sub(r"\w{5,}", lambda m: (lambda s, i: s[:i] + s[i + 1:] if rnd.random() < .5 else s[:i] + s[i + 1] + s[i] + s[i + 2:])(m[0], rnd.randint(1, len(m[0]) - 3)) if rnd.random() < .07 else m[0], t)
        if voice and tag == "O":
            t = re.sub(r"[.,;:¿?!]", "", t)
        elif rnd.random() < .2 and tag == "O":
            t = re.sub(r"[.] ", rnd.choice([" ", ", ", "\n", "... "]), t)
        if flat:
            t = bare(t)
        if lower:
            t = t.lower()
        out.append((t.upper() if upper else t, tag))
    return out


def lessons(copies=13):
    kind, rows = "", []
    for line in (Path(__file__).parent.parent / "data/lost_lessons.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            kind = line[3:].strip()
        elif line and line[0] != "#":
            for _ in range(copies * (3 if kind == "self" else 1)):
                es = is_es(line)
                t = line if rnd.random() < .4 else line[0].upper() + line[1:]
                rows.append((kind, spoil(fill(kind, t, es), es)))
    from train_side import data as short
    for t, y in short():
        if rnd.random() < .35:
            rows.append((KINDS[y], [(t, None)]))  # these teach only who writes
    rnd.shuffle(rows)
    return rows


def example(kind, parts):
    text, spans, at = "".join(p[0] for p in parts), [], 0
    for t, tag in parts:
        spans.append((at, at + len(t), tag))
        at += len(t)
    sent, words = semantic.encode(text)
    if not words:
        return None
    x = semantic.lost_input(text, sent, words)
    y = [next((TAGS.index(g) if g else -100 for a, b, g in spans if a <= (s + e) // 2 < b), 0) for _, s, e, _ in words]
    return x, np.array(y), KINDS.index(kind)


def train(data, seed, epochs=12):
    import torch
    F = torch.nn.functional
    torch.manual_seed(seed)
    random.seed(seed)
    S = 96

    class Net(torch.nn.Module):
        def __init__(self, width):
            super().__init__()
            self.first = torch.nn.Linear(width, S)
            self.look = torch.nn.ModuleList(torch.nn.Linear(3 * S, S) for _ in range(4))
            self.last, self.side = torch.nn.Linear(3 * S, len(TAGS)), torch.nn.Linear(2 * S, len(KINDS))
            self.drop = torch.nn.Dropout(0.35)

        def forward(self, x, mask):
            h = torch.relu(self.first(self.drop(x))) * mask
            for layer, d in zip(self.look, (1, 2, 4, 8)):
                left, right = F.pad(h, (0, 0, d, 0))[:, :-d], F.pad(h, (0, 0, 0, d))[:, d:]
                h = (h + torch.relu(layer(self.drop(torch.cat([h, left, right], -1))))) * mask
            pool = torch.cat([h.sum(1) / mask.sum(1), h.max(1).values], -1)
            return self.last(self.drop(torch.cat([h, pool[:, None].expand(-1, h.shape[1], -1)], -1))), self.side(self.drop(pool))
    net = Net(data[0][0].shape[1])
    steps = epochs * (len(data) // 32 + 1)
    opt = torch.optim.AdamW(net.parameters(), lr=2e-3, weight_decay=0.05)
    plan = torch.optim.lr_scheduler.OneCycleLR(opt, 2.5e-3, total_steps=steps + epochs + 1)
    weight = torch.tensor([1., 1.6, 1.6, 1.6, 1.6])
    for ep in range(epochs):
        order = sorted(range(len(data)), key=lambda i: len(data[i][1]) + random.random() * 6)
        parts = [order[i:i + 32] for i in range(0, len(order), 32)]
        random.shuffle(parts)
        total = 0
        for p in parts:
            n = max(9, max(len(data[i][1]) for i in p))
            x, y, m = torch.zeros(len(p), n, data[0][0].shape[1]), torch.full((len(p), n), -100), torch.zeros(len(p), n, 1)
            for k, i in enumerate(p):
                v, t, _ = data[i]
                x[k, :len(t)], y[k, :len(t)], m[k, :len(t)] = torch.from_numpy(v), torch.from_numpy(t), 1
            tags, side = net(x, m)
            loss = F.cross_entropy(side, torch.tensor([data[i][2] for i in p]), label_smoothing=.08)
            if (y >= 0).any():
                loss = loss + F.cross_entropy(tags.reshape(-1, len(TAGS)), y.reshape(-1), ignore_index=-100, weight=weight)
            opt.zero_grad()
            loss.backward()
            opt.step()
            plan.step()
            total += float(loss.detach())
        print(f"copy {seed}, round {ep + 1}: {total / len(parts):.4f}", flush=True)
    out = {"first_w": net.first.weight.T, "first_b": net.first.bias, "last_w": net.last.weight.T, "last_b": net.last.bias, "side_w": net.side.weight.T, "side_b": net.side.bias}
    for i, layer in enumerate(net.look):
        out |= {f"look{i}_w": layer.weight.T, f"look{i}_b": layer.bias}
    return {k: v.detach().numpy().astype(np.float32) for k, v in out.items()}


if __name__ == "__main__":
    rows = lessons()
    data = [e for r in rows if (e := example(*r))]
    print(len(data), "messages")
    nets = [train(data, s) for s in range(int(sys.argv[1]) if len(sys.argv) > 1 else 3)]
    np.savez_compressed(Path(__file__).parent.parent / "faro/lost.npz", **{k: np.stack([n[k] for n in nets]).astype(np.float16) for k in nets[0]})
