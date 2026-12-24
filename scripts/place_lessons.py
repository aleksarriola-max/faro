"""Lessons to mark names and places, word by word, in four languages. All invented. Used by scripts/train_heads.py.

Each frame has {L} a place to save, {X} a place where the person is NOT (never marked), {R} who writes, {P} someone else.
"""
import random
import re

PLACES = {
    "es": "la escuela|la iglesia|el gimnasio|el parque central|el salón comunal|la casa de {rel}|mi casa|la farmacia|el hospital general|la gasolinera|el techo|el segundo piso|la azotea|el sótano|la plaza|el campo de fútbol|la carretera a {T}|el cruce de {T}|{T}|la colonia {T}|el barrio {T}|la calle {T}|la avenida {T} {n}|calle {T} {n}|{n} calle {T}|el hotel {T}|la escuela {T}|el edificio {T}|la bodega de {rel}|el mercado|la estación del tren|el aeropuerto|la universidad|la biblioteca|el taller de {rel}|la comisaría|el cuartel|la finca {T}|el albergue de {T}|el refugio del parque|la casa de al lado|el río|la orilla del río|el túnel|la parada del bus|el kínder|la oficina|la tienda de {rel}|la panadería {T}|el km {n}|el kilómetro {n} de la autopista|el cuarto {n}|el departamento {n}|la torre {T}|el muelle|la playa|la alcaldía|el ayuntamiento|la loma|el cerro {T}|la casa comunal|el polideportivo|el patio de la escuela|la cancha de {T}|un refugio en {T}|casa de {rel}|el puesto de socorro|la entrada del pueblo",
    "en": "the school|the church|the gym|the town hall|{rel}'s house|{rel}'s place|my house|the pharmacy|the general hospital|the gas station|the roof|the second floor|the basement|the parking lot|the football field|the road to {T}|{T}|{T} Street|{n} {T} Road|{n} {T} Avenue|the {T} hotel|the {T} building|{T} High School|the market|the train station|the airport|the university|the public library|the police station|the farm|the shelter on {T} Street|the river|the riverbank|the tunnel|the bus stop|the kindergarten|the office|the store|the bakery on {n}th|mile {n}|mile {n} on route {n}|room {n}|apartment {n}|cabin {n}|exit {n}|the pier|the beach|the hill|the community center|the recreation center|the school yard|the warehouse behind the mall|the corner of {T} and Main|the trailer park|the garage|the attic|the barn|a motel in {T}|the clinic|St. {T}'s church|the lobby|the stairwell|the bridge on {n}th|the campground|the diner",
    "pt": "a escola|a igreja|o ginásio|a praça|o salão da igreja|a casa de {rel}|a minha casa|a farmácia|o hospital|o posto de gasolina|o telhado|o terceiro andar|o porão|o estacionamento|o campo de futebol|a estrada de {T}|{T}|o bairro {T}|a rua {T}|a avenida {T}, {n}|rua {T}, {n}|o hotel {T}|a escola {T}|o prédio {T}|o mercado|a rodoviária|a estação de trem|o aeroporto|a universidade|a delegacia|o sítio de {rel}|o abrigo|o abrigo de {T}|a beira do rio|a ponte|o túnel|o ponto de ônibus|a creche|o escritório|a loja|a padaria|o km {n}|o quarto {n}|o apartamento {n}|o morro {T}|a praia|a prefeitura|o centro comunitário|a quadra da escola|a laje|o corpo de bombeiros|o pátio|a garagem",
    "fr": "l'école|la chapelle|le gymnase|la place|la salle communale|la maison de {rel}|ma maison|la pharmacie|l'hôpital|la station-service|le toit|le troisième étage|la cave|le parking|le terrain de foot|la route de {T}|{T}|le quartier {T}|la rue {T}|{n} rue {T}|l'avenue {T}|l'hôtel {T}|l'école {T}|l'immeuble {T}|le marché|la gare|l'aéroport|l'université|la bibliothèque|le commissariat|la ferme|l'abri|le refuge|le bord de la rivière|le pont|le tunnel|l'arrêt de bus|la crèche|le bureau|le magasin|la boulangerie|la chambre {n}|l'appartement {n}|la plage|le centre culturel|la caserne|la cour de l'école|chez {rel}|le camping|le port"}
REL = {"es": "mi tía|mi hermana|mis papás|mi primo|mi abuela|una amiga|los vecinos|don {F}|doña {F}|mi suegra", "en": "my aunt|my sister|my parents|my cousin|my grandma|a friend|the neighbors|my boss|{F}", "pt": "meu irmão|minha mãe|meus pais|uma amiga|os vizinhos|dona {F}|minha avó", "fr": "ma tante|mon frère|mes parents|une amie|les voisins|ma grand-mère"}
TOWN = {"es": "San Marcos|Santa Rosa|El Progreso|Los Encinos|Las Palmas|Villa Hermosa|Hidalgo|Bolívar|La Esperanza|Juárez|Monterrey|Quilpué|San Pedro|Morelos|El Carmen|Puebla|Loja|Cobán", "en": "Riverside|Oakwood|Maple|Franklin|Lincoln|Ashford|Millbrook|Greenville|Hudson|Willow|Jefferson|Burton|Clayton|Elm|Dover", "pt": "Santa Clara|São Paulo|Boa Vista|das Flores|Petrópolis|Vila Nova|Santo Antônio|do Sol|Campinas|Bela Vista|Itajaí", "fr": "Victor-Hugo|Montreuil|Lyon|des Roses|Pasteur|du Moulin|Nantes|Beaulieu|Sainte-Anne|Jean-Jaurès"}
FIRST = {"es": "Marta|Julio|Rosa|Andrés|Lucía|Tomás|Elena|Ramiro|Carmen|Beto|Silvia|Óscar|Nidia|Iván|Pilar|Hugo", "en": "Grace|Tom|Hannah|Walter|Nina|Greg|Ruth|Owen|Kelly|Marcus|Dana|Pete|Alice|Ben", "pt": "João|Marina|Pedro|Beatriz|Lucas|Helena|Rafael|Teresa|Caio|Luana", "fr": "Marie|Luc|Camille|Antoine|Julie|Henri|Sophie|Émile|Léa|Jean"}
LAST = {"es": "Ruiz|Lozano|Paz|Castillo|Peña|Morales|Vela|Quispe|Arce|Fuentes|Duarte|Ríos", "en": "Cole|Porter|Marsh|Reyes|Boyd|Nolan|Webb|Hale|Foster|Kim|Price", "pt": "Silva|Prado|Lima|Souza|Pereira|Rocha|Barros|Nunes", "fr": "Roy|Garnier|Morel|Dubois|Colin|Lambert|Fontaine|Moreau"}
FRAMES = {
    "es": ["no puedo salir de {L}, hay agua por todos lados", "no podemos salir de {L}, la puerta no abre", "no hay comida en {L}", "nadie ha venido a {L} todavía", "{P} salió de {L} y no ha llegado, {a} años", "se está metiendo el agua a {L}", "llévenlo a {L}, ahí hay doctor", "estamos en {L}, todos bien", "soy {R}, estoy en {L}", "{R}, a salvo en {L}", "estoy bien en {L}. {R}", "llegamos a {L} hace rato, estamos bien", "nos trajeron a {L}, soy {R}", "me llevaron a {L} pero ya estoy mejor. {R}", "sigo en {L}, no puedo bajar", "nos quedamos en {L} sin agua ni luz", "vivimos en {L} y no hay paso",
           "{L}, somos {n}, necesitamos comida", "hay gente atrapada en {L}", "hay un señor herido cerca de {L}", "se oyen gritos junto a {L}", "busco a {P}, {a} años, la vi en {L}", "lo vi por última vez en {L}, se llama {P}", "mi mamá vive en {L} y no contesta, {P}, {a}", "a mi hermano lo llevaron a {L}, es {P}", "{P} trabajaba en {L}, no sé nada de él",
           "tenemos agua y cobijas en {L}", "pueden llegar a {L}, hay comida caliente", "dormimos en {L} anoche. {R}", "manden ayuda a {L} por favor", "vi a {P} en {L}, está bien", "mi abuelo no puede caminar, estamos en {L}", "ya no estoy en {X}, me vine a {L}. {R}", "no estoy en {X}, estoy en {L}", "salimos de {X} y ahora estamos en {L}",
           "no estoy en {X}. {R}", "ya no estamos en {X}, nos fuimos", "ya salí de {X}, estoy bien. {R}", "nunca llegamos a {X}, estamos bien", "no fui a {X}, no se preocupen. {R}", "no llegó a {X}, busco a {P}, {a} años", "estamos bien, no pasó nada. {R}", "en la mañana les escribo. {R}", "desde el martes no sé de {P}, {a}", "estoy en shock, no encuentro a {P}", "tengo un dolor en el brazo", "gracias por todo, estoy bien. {R}", "somos {n} y no tenemos agua", "se cayó el poste y no hay luz desde la madrugada", "por favor ayúdenme"],
    "en": ["I can't get out of {L}", "we can't get out of {L}, the door is stuck", "there is no food at {L}", "nobody has come to {L} yet", "I left {P} at {L}, please check", "water is coming into {L}", "{P} left {L} at noon and never came home, {a}", "we are at {L}, all fine", "this is {R}, I'm at {L}", "{R}, safe at {L}", "I'm okay at {L}. {R}", "we made it to {L}, everybody is fine", "they took us to {L}, this is {R}", "staying at {L} tonight. {R}", "I'm still on {L}, can't get down", "stuck in {L} with two kids", "we live on {L} and the road is blocked", "{L}, {n} people, we need food", "there are people trapped in {L}", "a man is hurt near {L}", "someone is screaming by {L}",
           "looking for {P}, {a}, last seen at {L}", "I last saw him near {L}, his name is {P}", "my mom lives in {L} and doesn't answer, {P}, {a}", "they took my brother to {L}, he is {P}", "{P} was working at {L}, any news?", "we have water and blankets at {L}", "{L} is open, hot food for everyone", "slept at {L} last night. {R}", "send help to {L} please", "I saw {P} at {L}, she is fine", "grandpa can't walk, we are in {L}",
           "I'm not at {X} anymore, I'm at {L}. {R}", "not at {X}, I'm at {L}", "we left {X} and now we are at {L}", "I'm not at {X}. {R}", "we are not in {X} anymore, we left", "I left {X}, I'm okay. {R}", "we never made it to {X}, we are fine", "I didn't go to {X}, don't worry. {R}", "he never got to {X}, looking for {P}, {a}", "he isn't at {X}, I checked. {P}, {a}", "we are fine, nothing happened. {R}", "I will write in the morning. {R}", "no word from {P} since Tuesday", "I'm in shock, I can't find {P}", "I have a pain in my arm", "thank you, I'm fine. {R}", "there are {n} of us and no water", "please somebody help me", "at least we are alive. {R}", "{R} here, all good on my side"],
    "pt": ["não consigo sair de {L}, tem água", "não tem comida {em L}", "ninguém veio {em L} ainda", "a água está entrando {em L}", "deixei {P} {em L}, por favor vejam", "viemos para {L}", "estamos {em L}, tudo bem", "sou {R}, estou {em L}", "{R}, a salvo {em L}", "estou bem {em L}. {R}", "chegamos {em L} agora, todos bem", "levaram a gente para {L}, sou {R}", "ainda estou {em L}, não consigo descer", "ficamos {em L} sem água", "moramos {em L} e não tem passagem", "tem gente presa {em L}", "um homem ferido perto de {L}", "procuro {P}, {a} anos, vi ela {em L}", "minha mãe mora {em L} e não atende, {P}, {a}", "levaram meu irmão para {L}, é {P}", "temos água e cobertores {em L}", "podem vir para {L}, tem comida", "mandem ajuda para {L} por favor", "vi {P} {em L}, está bem", "dormimos {em L}. {R}",
           "não estou {em X}, estou {em L}", "já não estamos {em X}, viemos para {L}", "não estou {em X}. {R}", "já saí de {X}, estou bem. {R}", "não chegou {em X}, procuro {P}, {a} anos", "não fomos para {X}, está tudo bem", "estamos bem, não aconteceu nada. {R}", "de manhã eu escrevo. {R}", "sem notícias de {P} desde terça", "estou com dor no braço", "obrigado, estou bem. {R}", "somos {n} e não temos água", "por favor me ajudem"],
    "fr": ["je ne peux pas sortir de {L}", "il n'y a rien à manger {em L}", "personne n'est venu {em L}", "l'eau entre {em L}", "j'ai laissé {P} {em L}, allez voir", "nous sommes {em L}, tout va bien", "je suis {R}, je suis {em L}", "{R}, à l'abri {em L}", "je vais bien, je suis {em L}. {R}", "nous sommes arrivés {em L}, tout le monde va bien", "je suis encore {em L}, je ne peux pas descendre", "nous sommes coincés {em L} avec deux enfants", "il y a des gens coincés {em L}", "un homme est blessé près de {L}", "je cherche {P}, {a} ans, je l'ai vue {em L}", "ma mère habite {em L} et ne répond pas, {P}, {a} ans", "on a emmené mon frère {em L}, c'est {P}", "nous avons de l'eau et des couvertures {em L}", "envoyez de l'aide {em L} s'il vous plaît", "j'ai vu {P} {em L}, elle va bien", "nous avons dormi {em L}. {R}",
           "je ne suis pas {em X}, je suis {em L}", "nous ne sommes plus {em X}, nous sommes {em L}", "je ne suis pas {em X}. {R}", "nous avons quitté {X}, tout va bien. {R}", "il n'est jamais arrivé {em X}, je cherche {P}, {a} ans", "tout va bien, il ne s'est rien passé. {R}", "j'écris demain matin. {R}", "pas de nouvelles de {P} depuis mardi", "j'ai mal au bras", "merci, je vais bien. {R}", "nous sommes {n} et nous n'avons pas d'eau", "aidez-moi s'il vous plaît"]}
JOIN = {"pt": [(r"^a ", "na "), (r"^o ", "no "), (r"^(?=[A-Zr])", "em ")], "fr": [(r"^le ", "au "), (r"^la ", "à la "), (r"^l'", "à l'"), (r"^chez ", "chez "), (r"^ma ", "dans ma "), (r"^(?=[A-Z\d])", "à ")]}


# places that are only spoken about: nobody is said to be there, so nothing is marked
SPOKEN = {'es': ['{X} se cayó', 'se cayó parte de {X}, nadie herido', '{X} está cerrado por el derrumbe', '{X} ya no tiene camas', '¿a qué hora abre {X}?', '¿{X} sigue abierto?', '¿cómo llego a {X}?', '¿hay lugar en {X}?', '¿alguien sabe si {X} tiene luz?', 'tenemos {X} disponible para {n} personas', 'ofrezco {X} para quien lo necesite', 'presto {X} y {n} colchones', 'necesitamos llegar a {X} pero no hay paso', 'quisiera ir a {X}, ¿es seguro?', 'mandaron todo a {X} y a nosotros nada', 'el agua se llevó {X}', 'se robaron la bomba de {X}', '{P} es maestra de {X}, tiene {a} años y no aparece', 'dicen que {X} se quedó sin agua', 'las llaves de {X} las tiene {P}', '{X} nos queda muy lejos, no podemos caminar', 'me golpeé con la puerta de {X}, me sangra la frente', 'gracias a la gente de {X}', 'mi hijo {P} iba para {X} y no llegó, {a} años', 'vi las fotos de {X}, qué tristeza', 'van a demoler {X}'],
    'en': ['{X} is gone', 'part of {X} collapsed, nobody hurt', '{X} is closed', '{X} has no beds left', 'what time does {X} open?', 'is {X} still open?', 'how do I get to {X}?', 'is there room at {X}?', 'does anyone know if {X} has power?', 'we have {X} available for {n} people', 'I can offer {X} to whoever needs it', 'you can use {X} and {n} cots', 'we need to get to {X} but the road is out', 'I want to go to {X}, is it safe?', 'they sent everything to {X} and nothing to us', 'the water took {X}', 'somebody stole the pump from {X}', '{P} teaches at {X}, {a}, and nobody can reach her', 'they say {X} ran out of water', '{P} has the keys to {X}', "{X} is too far for us, we can't walk", "I hit my head on the door of {X}, it won't stop bleeding", 'thanks to the people from {X}', 'my son {P} was on his way to {X} and never arrived, {a}', 'saw the pictures of {X}, so sad', 'they are going to tear down {X}'],
    'pt': ['{X} caiu', '{X} está sem camas', 'que horas abre {X}?', '{X} ainda está aberto?', 'como chego {em X}?', 'tem lugar {em X}?', 'ofereço {X} para quem precisar', 'temos {X} para {n} pessoas', 'precisamos chegar {em X} mas não tem passagem', 'mandaram tudo para {X} e nada para nós', 'a água levou {X}', 'dizem que {X} ficou sem água', '{X} fica longe demais, não conseguimos andar', 'obrigado ao pessoal de {X}', 'meu filho {P} ia para {X} e não chegou, {a} anos'],
    'fr': ["{X} s'est effondré", "{X} n'a plus de lits", 'à quelle heure ouvre {X} ?', 'est-ce que {X} est encore ouvert ?', 'comment aller {em X} ?', 'y a-t-il de la place {em X} ?', 'je propose {X} à qui en a besoin', 'nous avons {X} pour {n} personnes', 'nous devons aller {em X} mais la route est coupée', 'on a tout envoyé {em X} et rien pour nous', "l'eau a emporté {X}", "on dit que {X} n'a plus d'eau", '{X} est trop loin, nous ne pouvons pas marcher', 'merci aux gens de {X}', "mon fils {P} allait {em X} et n'est pas arrivé, {a} ans"]}
for _lang, _more in {'es': ['mi papá se desmayó en {L}', 'estamos {n} en {L}, hay niños con fiebre', 'se nos acabó el agua en {L}', 'doy comida gratis en {L}', 'tengo {n} cobijas en {L}, vengan', '{P} no contesta, estaba en {L}, {a} años', 'a {P} se la llevaron a {L}', 'nos rescataron, ya estamos en {L}', 'volví a {L}, todo intacto. {R}', 'firmé la lista en {L}, soy {R}', 'estamos aislados en {L}, la carretera se partió', 'urge insulina en {L}', 'necesitamos una lancha en {L}', 'hay {n} ancianos solos en {L}'],
    'en': ['my dad passed out at {L}', 'there are {n} of us at {L}, kids with fever', 'we ran out of water at {L}', 'free meals at {L}', 'I have {n} blankets at {L}, come by', "{P} isn't answering, she was at {L}, {a}", 'they took {P} to {L}', 'we got rescued, now at {L}', 'got back to {L}, everything intact. {R}', 'I signed the list at {L}, this is {R}', 'cut off at {L}, the road split', 'need insulin at {L}', 'we need a boat at {L}', '{n} old people alone at {L}'],
    'pt': ['meu pai desmaiou {em L}', 'somos {n} {em L}, crianças com febre', 'acabou a água {em L}', 'dou comida de graça {em L}', '{P} não responde, estava {em L}, {a} anos', 'fomos resgatados, já estamos {em L}', 'estamos isolados {em L}', 'precisamos de insulina {em L}', 'tem {n} idosos sozinhos {em L}'],
    'fr': ["mon père s'est évanoui {em L}", 'nous sommes {n} {em L}, des enfants ont de la fièvre', "il n'y a plus d'eau {em L}", 'repas gratuits {em L}', '{P} ne répond pas, elle était {em L}, {a} ans', 'on nous a secourus, nous sommes {em L}', 'nous sommes isolés {em L}', "il faut de l'insuline {em L}", 'il y a {n} personnes âgées seules {em L}']}.items():
    FRAMES[_lang] += _more + SPOKEN[_lang]
ENDS = {"es": ["", "", "", " gracias", " por favor", " urge", " xfa", " Dios los bendiga", " me queda poca batería", ". Contesten"], "en": ["", "", "", " thanks", " please", " asap", " pls", " God bless", " low battery", ". Please reply"],
        "pt": ["", "", "", " obrigado", " por favor", " urgente", " Deus abençoe"], "fr": ["", "", "", " merci", " s'il vous plaît", " urgent"]}
MELT = {"es": [(" a ", "el ", " al "), (" de ", "el ", " del ")], "pt": [(" de ", "a ", " da "), (" de ", "o ", " do ")], "fr": [(" de ", "le ", " du "), (" de ", "chez ", " de ")]}


def joined(lang: str, place: str) -> tuple[str, str]:
    """"em" + "a escola" is "na escola": the article melts into the word before, and only "escola" stays as the place."""
    for pattern, new in JOIN.get(lang, []):
        if re.search(pattern, place):
            whole = re.sub(pattern, new, place, count=1)
            return whole, whole.split(" ", 1)[1] if new in ("na ", "no ", "au ", "em ", "à ", "dans ma ") and new != "dans ma " else whole[len("à "):] if new.startswith("à l") else whole[len("dans "):] if new == "dans ma " else whole
    return place, place


def make(n: int, seed: int = 4) -> list[tuple[str, dict]]:
    rnd = random.Random(seed)
    pick = lambda x: rnd.choice(x.split("|"))  # noqa: E731
    out = []
    for i in range(n):
        lang = ("es", "en", "pt", "fr")[i % 4]
        frame, found = rnd.choice(FRAMES[lang]), {"R": [], "P": [], "L": []}

        def place():
            p = pick(PLACES[lang])
            p = p.replace("{rel}", pick(REL[lang])).replace("{T}", pick(TOWN[lang])).replace("{F}", pick(FIRST[lang]))
            return re.sub(r"\{n\}", lambda _: str(rnd.randint(2, 90)), p)
        text, at = "", 0
        for m in re.finditer(r"\{(em )?([LXRPna])\}", frame):
            text += frame[at:m.start()]
            at = m.end()
            what, value, inside = m.group(2), "", None
            if what in "LX":
                value = place()
                value, inside = joined(lang, value) if m.group(1) else (value, value)
            elif what in "RP":
                value = inside = pick(FIRST[lang]) + (" " + pick(LAST[lang]) if rnd.random() < 0.8 else "")
            else:
                value = str(rnd.randint(3, 40) if what == "n" else rnd.randint(4, 88))
            for before, article, both in MELT.get(lang, []):  # "a el parque" is "al parque"
                if what in "LX" and text.endswith(before) and value.startswith(article):
                    text, value = text[:-len(before)] + both, value[len(article):]
                    inside = value
                    break
            if inside and what != "X":
                a = len(text) + value.rindex(inside)
                found[what].append((a, a + len(inside)))
            text += value
        text += frame[at:]
        if text[-1] not in ".?":
            text += rnd.choice(ENDS[lang])
        style = rnd.random()  # people on a phone skip capitals and accents
        if style < 0.2:
            text = text.lower()
        elif style < 0.45:
            text = text[0].upper() + text[1:]
        out.append((text, found))
    return out


if __name__ == "__main__":
    for t, f in make(24):
        print(t, {k: [t[a:b] for a, b in v] for k, v in f.items() if v})
