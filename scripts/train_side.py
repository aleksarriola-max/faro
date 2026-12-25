"""Teach FARO's reader who is writing: someone who HAS a lost person with them, someone who LOOKS for theirs, the lost one, or none of these.

The sentences are made here from many ways to say it. Nobody is real, and none is in data/lost_exam.json.
Writes faro/side.npz (three voters, four answers). Usage: python scripts/train_side.py
"""
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
from faro import semantic  # noqa: E402

rnd = random.Random(11)
NAMES = "Tomás Abel Ciro Danna Ximena Fátima Iker Gina Pilar Hugo Olga Rita Saúl Nora Evan Cole Piper Ruby Owen Tessa Milo Hazel Wyatt Clara Joel Naomi Peter Ivy".split()
ES_KID = ["un niño", "una niña", "un nene", "una nena", "un bebé", "un chiquillo", "una muchacha", "un muchacho", "un señor mayor", "una señora", "una viejita", "un joven con autismo", "dos niños", "dos hermanitas", "una niña con síndrome de Down", "un abuelito"]
EN_KID = ["a boy", "a girl", "a little kid", "a toddler", "a baby", "a small child", "a teenager", "an old man", "an elderly lady", "a young man with autism", "two kids", "two little girls", "a girl with Down syndrome", "a confused old lady"]
ES_MY = ["mi hijo", "mi hija", "mi niño", "mi niña", "mi bebé", "mi nieto", "mi sobrina", "mi hermanito", "mi hermana", "mi papá", "mi mamá", "mi abuelo", "mi abuelita", "mi esposo", "nuestra hija", "nuestro hijo", "mis hijos", "mis gemelas"]
EN_MY = ["my son", "my daughter", "my boy", "my little girl", "my baby", "my grandson", "my niece", "my little brother", "my sister", "my dad", "my mom", "my grandpa", "my grandma", "my husband", "our daughter", "our son", "my kids", "my twins"]
FOUND_ES = """hay {k} aquí sin sus papás|{k} vino a pedirme ayuda|{k} se acercó a nosotros y no sabe dónde está su familia|estoy cuidando a {k} que no es mío|{k} anda solo por aquí|vimos a {k} caminando sin nadie|me encontré {k} hace un rato|aquí está {k}, pregunta por su mamá|tengo a su {f}, está bien|su {f} está con nosotros|{n} está conmigo, está a salvo|{n} está aquí con nosotros, pregunta por su mamá|{k} me agarró la mano y no me suelta|{k} perdió a su familia y está con nosotros|{k} dice que perdió a su papá|alguien dejó a {k} aquí|{k} no encuentra a su mamá, estoy a su lado|¿de quién es {k}? está aquí conmigo|soy de seguridad, nos trajeron a {k}|trabajo aquí y llegó {k} sin compañía|acabo de encontrar a {k}, dice que se llama {n}|{k} llorando, nadie viene por él|{k} dormido en una silla, sin nadie|ya encontramos a su {f}, vengan|la policía y yo estamos con {k}|recogimos a {k} en la calle|{k} no se acuerda de su casa y se quedó con nosotros|{k} nos siguió hasta aquí|le di agua a {k} que está perdido"""
FOUND_EN = """there is {k} here with no parents|{k} came to me for help|{k} came up to us and does not know where the family is|I'm taking care of {k} who is not mine|{k} is walking around alone here|we saw {k} walking with nobody|I came across {k} a moment ago|{k} is here asking for mom|I have your {f}, all good|your {f} is with us|{n} is with me and safe|{n} is here with us, asking for mom|{k} grabbed my hand and won't leave|{k} lost the family and is staying with us|{k} says dad is gone|somebody left {k} here|{k} can't find mom, I'm right next to them|whose child is this? {k}, here with me|I'm security, someone brought us {k}|I work here and {k} showed up with no adult|just found {k}, says the name is {n}|{k} crying, nobody is coming|{k} sleeping on a chair, no one around|we got your {f}, come|the police and I are with {k}|we picked up {k} in the street|{k} does not remember home and stayed with us|{k} followed us here|I gave water to {k} who is lost"""
LOST_ES = """no veo a {m} por ningún lado|{m} ya no está|perdí de vista a {m}|{m} se me fue corriendo|¿alguien tiene a {m}?|ayuda, {m} no aparece|estaba con {m} y desapareció|{m} estaba a mi lado y ya no|{m} se soltó de mi mano|¿han visto a {m}? se llama {n}|necesito encontrar a {m}|{m} se quedó atrás y no lo encuentro|volteé y {m} ya no estaba|{m} salió y no volvió|¿dónde está {m}?|estoy buscando a {m}, se llama {n}|{n} se me perdió en la fila|no encuentro a {n}, es {m}|¿alguien encontró a {n}? soy su familia|{m} tiene Alzheimer y se salió|{m} no contesta y no sé dónde está|por favor avisen si ven a {m}|{m} venía conmigo en la escalera y se perdió|soy la mamá de {n}, ¿dónde está?|soy el papá de {n} y no lo veo|{n} es mi hija, ¿la tienen?|{m} no estaba conmigo cuando salimos|llevo una hora buscando a {m}"""
LOST_EN = """I don't see {m} anywhere|{m} is not here anymore|I lost sight of {m}|{m} ran away from me|does anyone have {m}?|help, {m} is nowhere|I was with {m} and then nothing|{m} was next to me and now is not|{m} let go of my hand|has anybody seen {m}? the name is {n}|I need to find {m}|{m} stayed behind and I can't find them|I turned around and {m} was gone|{m} went out and did not return|where is {m}?|I'm searching for {m}, named {n}|{n} got lost in the line|can't find {n}, that is {m}|did anyone find {n}? I'm the family|{m} has Alzheimer's and walked out|{m} does not answer and I don't know where they are|please tell me if you see {m}|{m} was with me on the stairs and got lost|I'm {n}'s mom, where is he?|I'm the father of {n} and I don't see her|{n} is my daughter, do you have her?|{m} was not with me when we left|I have been looking for {m} for an hour"""
SELF = """estoy perdido y no sé dónde está mi mamá|no sé dónde están mis papás, tengo {a} años|me quedé solo, ayuda, tengo {a}|perdí a mi mamá y tengo miedo|soy {n}, tengo {a} años y mi papá no está|mi mamá se fue y me dejó aquí, tengo {a} años|no encuentro a mis papás y estoy solo|me separé de mi grupo y no sé volver|I am lost and I don't know where mommy is|I don't know where my parents are, I'm {a}|I'm alone, help, I'm {a}|I lost my mom and I'm scared|I'm {n}, I'm {a} and my dad is not here|my mom left and I'm by myself, I'm {a} years old|I can't find my parents and I'm alone|I got separated from my group and can't get back"""
OTHER = """hola|buenas tardes|¿a qué hora abren?|¿dónde está el baño?|perdí mi teléfono|se me cayó la cartera|busco a mi perro|gracias por todo|¿esto cómo funciona?|quiero comprar boletos|está lloviendo mucho|me duele la cabeza|mis hijos están conmigo, todo bien|estoy con mi hija comiendo|mi niño está dormido en casa|mi bebé está solo en su cuarto|no hay luz en el mall|hay un incendio en el segundo piso|se activó la alarma|¿cuánto cuesta?|quiero hablar con una persona|mi hijo quiere un helado|mi abuela está bien, gracias|camisa roja|soy Daniela|sí|no|hi|good evening|what time do you open?|where is the bathroom?|I lost my phone|I dropped my wallet|I'm looking for my dog|thanks for everything|how does this work?|I want to buy tickets|it is raining a lot|my head hurts|my kids are with me, all good|I'm eating with my daughter|my boy is asleep at home|my baby is alone in his room|my son is at school|there is no power in the mall|there is a fire on the second floor|the alarm went off|how much is it?|I want to talk to a person|my son wants ice cream|my grandma is fine, thanks|red shirt|I'm Daniela|yes|no"""
EXTRA_ES = ["{n}, {a} años", "tiene {a} años", "se llama {n}", "lleva camisa azul", "suéter gris", "como de {a} años", "está llorando", "por favor", "gorra verde", "su mamá se llama {n}", "estamos en la entrada"]
EXTRA_EN = ["{n}, {a} years old", "{a} years old", "the name is {n}", "blue shirt", "gray sweater", "about {a}", "crying", "please", "green cap", "the mom is {n}", "we are at the entrance"]


def data():
    fill = lambda t, es: t.format(k=rnd.choice(ES_KID if es else EN_KID), m=rnd.choice(ES_MY if es else EN_MY), n=rnd.choice(NAMES), a=rnd.randint(2, 12), f=rnd.choice(["hijo", "hija", "niño", "niña", "papá"] if es else ["son", "daughter", "boy", "girl", "dad"]))
    rows = []
    for es, text, y in ((1, FOUND_ES, 0), (0, FOUND_EN, 0), (1, LOST_ES, 1), (0, LOST_EN, 1)):
        for t in text.split("|"):
            for i in range(14):
                s = fill(t, es)
                more = [fill(x, es) for x in rnd.sample(EXTRA_ES if es else EXTRA_EN, rnd.choice([0, 0, 1, 1, 2, 3]))]
                parts = [s, *more] if rnd.random() < .75 else [*more, s]
                rows.append((rnd.choice([". ", ", ", ". "]).join(parts), y))
    rows += [(fill(t, 0), 2) for t in SELF.split("|") for _ in range(12)] + [(t, 3) for t in OTHER.split("|") for _ in range(6)]
    rows = [(t if rnd.random() < .5 else t[0].upper() + t[1:] + rnd.choice(["", ".", "!!"]) if rnd.random() < .8 else t.lower(), y) for t, y in rows]
    rnd.shuffle(rows)
    return rows


if __name__ == "__main__":
    rows = data()
    x = np.stack([semantic.sentence(t) for t, _ in rows])
    y = np.array([v for _, v in rows])
    hot = np.eye(4)[y]
    share = (len(y) / 4 / hot.sum(0))[y][:, None]
    W, B = [], []
    for k in range(x.shape[1]):
        w, b, vw, vb = np.zeros((x.shape[2], 4)), np.zeros(4), 0., 0.
        for _ in range(1500):
            z = x[:, k] @ w + b
            p = np.exp(z - z.max(1, keepdims=True))
            p /= p.sum(1, keepdims=True)
            g = (p - hot) * share
            vw, vb = .9 * vw + x[:, k].T @ g / len(y) + 2e-4 * w, .9 * vb + g.mean(0)
            w, b = w - 1.0 * vw, b - 1.0 * vb
        W.append(w), B.append(b)
    np.savez_compressed(Path(__file__).parent.parent / "faro/side.npz", w=np.array(W, np.float32), b=np.array(B, np.float32))
    print(len(rows), "sentences")
