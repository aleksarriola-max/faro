"""Teach FARO's reader one more thing: does this sentence tell where somebody is, or how to reach them?

The sentences are made here, from many places and many ways to say it, plus ordinary sentences between two people. Nobody is real.
Writes faro/where.npz (three voters, 384 numbers each). Usage: python scripts/train_where.py
"""
import itertools
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
from faro import semantic  # noqa: E402

rnd = random.Random(7)
ES_AT = ["estamos en {}", "estoy en {}", "está conmigo en {}", "te esperamos en {}", "ven a {}", "vengan a {}", "nos vemos en {}", "ando por {}", "cerca de {}", "junto a {}", "al lado de {}", "frente a {}", "detrás de {}", "arriba de {}", "abajo de {}", "aquí por {}", "camina hasta {}", "vamos caminando a {}", "ya casi llegamos a {}", "sigue derecho hasta {}", "busca {}", "pregunta en {}", "pasando {}", "entre {} y la calle", "en {} hay mucha gente, ahí estamos"]
ES_P = ["la entrada", "la salida cinco", "el baño de mujeres", "los helados", "las gradas", "la carpa azul", "el carro rojo", "la montaña rusa", "la caja", "la enfermería", "el hotel", "la tienda de ropa", "el árbol grande", "la parada del bus", "el estacionamiento", "el tercer piso", "la fila de los boletos", "el escenario", "la playa", "el mostrador", "las escaleras", "la cafetería", "el elevador", "la iglesia", "el kiosco", "la puerta", "la fuente", "el puente", "la gasolinera", "el salón"]
EN_AT = ["we are at {}", "I'm by {}", "he is with me near {}", "we're waiting at {}", "come to {}", "meet us at {}", "look for {}", "walk to {}", "next to {}", "behind {}", "across from {}", "right under {}", "up by {}", "down at {}", "we are walking to {}", "almost at {}", "go past {}", "keep going until {}", "ask at {}", "over by {}", "between {} and the road", "just left of {}", "you will see {}, we are there"]
EN_P = ["the main entrance", "exit five", "the ladies room", "the ice cream stand", "the bleachers", "the blue tent", "my red car", "the roller coaster", "the register", "the first aid tent", "the hotel", "the clothing store", "the big tree", "the bus stop", "the parking garage", "the third floor", "the ticket line", "the stage", "the beach", "the front desk", "the stairs", "the coffee shop", "the elevator", "the church", "the kiosk", "the door", "the fountain", "the bridge", "the gas station", "the hall"]
WAIT = """estamos arriba|estamos abajo|estoy afuera|estamos adentro|fila 8 asiento 3|sección 210|estamos en el segundo nivel|voltea a tu derecha|estoy levantando la mano|traigo una gorra amarilla, así me ves|soy el de la chamarra negra|a dos cuadras de ahí|llegamos en cinco minutos a donde estás|dime y voy a donde estás con él|detrás de ti|a la vuelta de donde están los tacos|subimos por las escaleras eléctricas|estamos sentados en una banca|en la sombra de unos árboles|te mando mi ubicación|aquí te mando el mapa|mi teléfono es el 4421987|márcame|te paso mi número|agrégame y te digo|mándame tu dirección y te lo llevo|te lo llevo a tu casa|bájate en la estación y ahí te lo entrego|lo voy a llevar a la policía de la calle ocho|nos movimos a otro lado, al lado del agua|donde venden palomitas|cerquita del carrusel|por donde entraron|por donde salen los camiones
we're upstairs|we're downstairs|I'm outside|we are inside|row 20 seat 9|section 114|we're on the second level|turn to your right|I'm waving my hand|I have a red hat, you can't miss me|I'm the guy in the black jacket|two blocks from there|we'll be where you are in five minutes|tell me and I'll bring him to you|right behind you|around the corner from the tacos|we took the escalator up|we're sitting on a bench|in the shade under some trees|sending you my location|here is the map|my phone is 4421987|call me|I'll give you my number|add me and I'll tell you|send me your address and I'll drop him off|I'll take him to your house|get off at the station and I'll hand him over|I'm taking him to the police on eighth street|we moved, we're next to the water now|where they sell popcorn|close to the merry-go-round|where you came in|where the buses leave
seat 14 in the back|gate C|puerta F|gate twelve|nivel tres|level three|zona norte|north side|lado sur|the south end|al fondo a la izquierda|all the way back on the left|debajo del letrero grande|under the big sign|en la esquina|on the corner|andén 4|platform 4|pasillo 9|aisle 9""".replace("\n", "|").split("|")
GO = """está bien|está muy bien|ya no llora|está tranquilo|está dormido|está jugando|está cansado|tiene hambre|tiene sed|tiene frío|le di agua|le compré un jugo|ya comió algo|no está herido|tiene un raspón chiquito|se cayó pero está bien|le duele un poco la rodilla|pregunta mucho por ti|dice que te quiere|quiere hablar contigo|quiere a su mamá|me contó de su escuela|me dijo que le gustan los dinosaurios|le estoy contando un cuento|le estoy cantando|es muy valiente|es un niño muy listo|se está riendo|le presté mi chamarra|no te preocupes|tranquila, todo va a salir bien|respira|yo también soy mamá|yo tengo hijos|no lo voy a dejar solo|me quedo con él hasta que vengas|no me voy a mover|un guardia ya sabe|ya le avisé a la policía|la policía ya viene|¿es alérgico a algo?|¿toma alguna medicina?|¿cómo le dicen de cariño?|¿tiene hermanos?|¿qué le gusta comer?|¿cuántos años tiene?|¿eres su mamá?|¿vienes sola?|¿cómo te llamas?|gracias a Dios|gracias por escribir|qué bueno que escribiste|sí|no|ok|claro que sí|un momento|espera|perdón|no entiendo|¿puedes repetir?|todavía está asustado|no quiere soltarme la mano|tiene sueño|se hizo pipí, pero ya está bien|está dibujando|dice que se llama Felipe|cumple años en mayo|sabe contar hasta veinte
he is fine|he is very well|he stopped crying|he is calm|he fell asleep|he is playing|he is tired|he is hungry|he is thirsty|he is cold|I gave him water|I bought him some juice|he ate something|he is not hurt|he has a small scratch|he fell but he is fine|his knee hurts a little|he keeps asking about you|he says he loves you|he wants to talk to you|he wants his mom|he told me about his school|he told me he likes dinosaurs|I'm telling him a story|I'm singing to him|he is very brave|he is a very smart kid|he is laughing|I gave him my jacket|don't worry|it's going to be OK|take a breath|I'm a mom too|I have kids|I won't leave him alone|I'm staying with him until you come|I'm not going to move|a guard already knows|I already told the police|the police are coming|is he allergic to anything?|does he take any medicine?|what do you call him?|does he have brothers?|what does he like to eat?|how old is he?|are you his mom?|are you alone?|what is your name?|thank God|thank you for writing|I'm glad you wrote|yes|no|ok|of course|one moment|wait|sorry|I don't understand|can you say that again?|he is still scared|he won't let go of my hand|he is sleepy|he had an accident but he is fine now|he is drawing|he says his name is Felipe|his birthday is in May|he can count to twenty""".replace("\n", "|").split("|")
JOIN_ES, JOIN_EN = ["", "hola, ", "mira, ", "señora, ", "ok, "], ["", "hi, ", "look, ", "ma'am, ", "ok, "]


def data():
    es = [a.format(p) for a, p in itertools.product(ES_AT, ES_P)]
    en = [a.format(p) for a, p in itertools.product(EN_AT, EN_P)]
    wait = rnd.sample(es, 330) + rnd.sample(en, 330) + WAIT * 3
    go = GO * 5 + [f"{a}, {b}" for a, b in zip(rnd.sample(GO, 70), rnd.sample(GO, 70))]
    dress = lambda t: rnd.choice(JOIN_ES if any(c in t for c in "áéíóúñ¿") or t.split()[0] in ("estamos", "está", "le", "en", "por") else JOIN_EN) + t
    rows = [(dress(t), 1) for t in wait] + [(dress(t), 0) for t in go]
    rows = [(t if rnd.random() < .5 else t.capitalize() + rnd.choice(["", ".", "!"]), y) for t, y in rows]
    rnd.shuffle(rows)
    return rows


if __name__ == "__main__":
    rows = data()
    x = np.stack([semantic.sentence(t) for t, _ in rows])  # rows, voters, 384
    y = np.array([v for _, v in rows], float)
    share = np.where(y == 1, .5 / y.sum(), .5 / (len(y) - y.sum())) * len(y)
    W, B = [], []
    for k in range(x.shape[1]):
        w, b, vw, vb = np.zeros(x.shape[2]), 0., 0., 0.
        for _ in range(1500):
            p = 1 / (1 + np.exp(-(x[:, k] @ w + b)))
            g = (p - y) * share
            vw, vb = .9 * vw + x[:, k].T @ g / len(y) + 2e-4 * w, .9 * vb + g.mean()
            w, b = w - 1.5 * vw, b - 1.5 * vb
        W.append(w), B.append(b)
    np.savez_compressed(Path(__file__).parent.parent / "faro/where.npz", w=np.array(W, np.float32), b=np.array(B, np.float32))
    print(len(rows), "sentences")
