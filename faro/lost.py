"""A lost child, here and now: a mall, a park, a fire. Someone finds a child, the family looks for the child, and they are 200 metres apart.

Anyone can see THAT a child was found, because a mother who does not know it will never ask. Nobody can see WHERE. What the finder tells about the family
and the clothes stays secret, and it is the way to know who the real family is, from any phone, even a borrowed one. A person signs before the place is told.

Everything is played again from the letters, like the rest of the test mailbox: this file keeps nothing.
"""
from __future__ import annotations

import re

from . import replies, semantic
from .match import GIVEN, _same, tokens
from .understand import detect_language, fold, medical_signal

KID = r"(?:nin(?:it)?[oa]s?|nen(?:it)?[eao]s?|bebe(?:cito|cita)?s?|chic[oa]|chiquit[oa]|chiquill[oa]|chamac[oa]|chamaquit[oa]|muchachit[oa]|menor|criatura|peque|boy|girl|child|kiddo|kid|toddler|baby|little (?:one|guy|man|lady|fella)|chavit[oa]s?|patoj[oa]s?|pib[ea]s?|(?:dos|tres|unos|two|three|some) (?:herman(?:it)?[oa]s|brothers|sisters|siblings|kids|children))"
GROWN = r"(?:senor[a]?|anciano|anciana|viejit[oa]|abuelit[oa]|hombre|mujer|persona|joven|muchach[oa]|chav[oa]|don|man|woman|person|guy|lady|gentleman|grandpa|grandma|teen(?:ager)?)"
HAVE = r"(?:encontre|encontramos|halle|hallamos|encontraron|esta conmigo|esta con nosotros|tengo (?:aqui|conmigo)(?: a)?|tenemos (?:aqui |con nosotros )?a|estoy con|estamos con|cuido a|i(?:'ve| have)? found|we(?:'ve| have)? found|found (?:a|an|this|the|one|some)|i(?:'?m| am) with|we(?:'re| are) with|is with (?:me|us)|got (?:a|this)|someone found)"
ALONE = r"(?:sol[oa]s?|solit[oa]s?|perdid[oa]s?|llorando|desorientad[oa]|asustad[oa]|alone|lost|crying|scared|wandering|confused|by (?:him|her|them)sel(?:f|ves)|all by|no sabe (?:donde|su|volver|como|decir)|no (?:encuentra|ve) a (?:su|nadie)|no veo a (?:ningun|sus?)|se separo de su|busca(?:ndo)? a su|does(?:n't| not) know (?:where|his|her)|(?:can't|cannot|can not) find (?:his|her|their)|got separated from (?:his|her|their)|looking for (?:his|her|their)|no adult|no parent)"
FOUND = re.compile(
    rf"\b{HAVE}\b[^.!?]{{0,30}}\b(?:{KID}|{GROWN})\b|\b(?:{KID}|{GROWN})\b[^.!?]{{0,40}}\b(?:esta conmigo|esta con nosotros|is with (?:me|us)|here with (?:me|us))\b|\b(?:esta|is) (?:conmigo|con nosotros|with me|with us)\b[^.!?]{{0,12}}\b{KID}\b|"
    rf"\bfound (?:lost |little )?{KID}\b|"
    rf"^(?!.*\b(?:mi|my|our|nuestr[oa])\b {KID}).*?\b(?:un[oa]?|est[ea]|a|an|this|the|there(?:'s| is)|hay|vi|veo)\b[^.!?]{{0,14}}\b(?:{KID}|{GROWN})\b[^!?]{{0,60}}\b{ALONE}\b|"
    rf"\b(?:est[ea]|this) (?:{KID}|{GROWN})\b[^.!?]{{0,12}}\b(?:se llama|dice|says|is named|is called)\b|"
    rf"\b(?:tengo conmigo|tengo aqui|tenemos aqui) a \w+|"
    rf"\b(?:i have|we have|tengo|tenemos)\b[^.!?]{{0,12}}\b(?:lost {KID}|{KID} (?:lost|alone|perdid[oa]|sol[oa]|que no es (?:mi[oa]|nuestr[oa])|who is not (?:mine|ours)))\b|"
    rf"\b{KID}\b (?:perdid[oa]|sol[oa]) (?:busca|llora|esta)|\blost {KID} (?:here|with|is (?:here|with))", re.S)
FOUND_TOO = re.compile(rf"\b{KID}\b[^.!?]{{0,12}}\b(?:crying|llorando|(?:all )?alone|by (?:him|her)self)\b|\blleg(?:o|aron) (?:muy )?sol[oa]s?\b|\b(?:we have|i have|tenemos|tengo)(?: here| aqui)?(?: a)? (?:a|an|un|una) {KID}\b[^.!?]{{0,20}}\b(?:called|named|llamad[oa]|que se llama|que dice)\b|"
                       rf"\b(?:conmigo|with me|with us|con nosotros)\b[^.!?]{{0,10}}\b(?:un|una|a|the) (?:{KID}|{GROWN})\b|\b(?:{KID}|{GROWN}|sisters|brothers)\b[^.!?]{{0,40}}\b(?:with me|with us|conmigo|con nosotros|holding|walked up to me|came to me|se me acerco)\b|\b(?:tengo a|tenemos a|found|got|have) (?:su|tu|your|ur) (?:\w+ )?(?:hij[oa]|nin[oa]|kid|son|daughter|boy|girl|child)\b|\b(?:boys|girls|kids|{KID}) (?:here|aqui)\b|\blost {KID} (?:at|near|by|in)\b|\b{KID} (?:lost|perdid[oa]) (?:at|near|by|in|en|cerca|junto)\b")
OURS = r"(?:hij[oa]s?|hijit[oa]|niet[oa]|nietecit[oa]|sobrin[oa]|herman[oa]|hermanit[oa]|nin[oa]|nen[ea]|bebe|mama|mami|papa|papi|madre|padre|abuel[oa]|abuelit[oa]|espos[oa]|marido|son|daughter|boy|girl|child|kid|baby|toddler|grand(?:son|daughter|child|ma|pa|mother|father)|nephew|niece|brother|sister|mom|dad|mother|father|husband|wife|\d{1,2}[- ]year[- ]old)"
GONE = r"(?:se (?:me |nos |le )?(?:perdio|solto|separo|escapo|fue|alejo)|esta perdid[oa]|desaparecio|no (?:esta|aparece|regresa|vuelve|ha vuelto)|salio [^.!?]{0,40}(?:sin|no)|is (?:lost|missing|gone)|was gone|went missing|got lost|ran off|ran away|wandered|walked away|disappeared|never came back|did(?:n't| not) come back)"
SEEK = r"(?:busco|buscamos|busca|buscando|perdi|perdimos|perdio|no (?:encuentro|encontramos|veo|aparece)|se (?:me|nos|le) (?:perdio|solto|escapo)|alguien ha visto|han visto|has anyone seen|have you seen|anyone seen|lost|looking for|(?:can't|cant|cannot|can not) find|searching for|trying to find|tratando de encontrar)"
LOST = re.compile(
    rf"\b{SEEK}\b[^.!?]{{0,25}}\b(?:mi|mis|nuestr[oa]|su|my|our|her|his|their)\b \b(?:\w+ )?{OURS}\b|"
    rf"\b(?:mi|my|our|nuestr[oa])\b (?:\w+ )?{OURS}\b[^.!?]{{0,60}}\b{GONE}\b|"
    rf"\b(?:busco|buscamos|perdimos|perdi|no encuentro|no encontramos|no aparece|alguien ha visto|han visto) a (?!{KID}\b|un|una|el |la |los |las )\w+|\bse (?:me|nos) (?:escapo|perdio|solto) \w+")
LOST_NAMED = re.compile(r"\b(?:[Cc]an(?:'|’)?t find|[Cc]annot find|[Ll]ooking for|[Tt]rying to find|[Aa]nyone seen|[Ll]ost) [A-ZÁÉÍÓÚÑ][a-záéíóúñ]+\b|\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+,? (?:\d{1,2}(?: a[ñn]os)?,? )?(?:is missing|is lost|is gone|never came back|ran off|wandered|se separ[óo]|se perdi[óo]|no aparece|se solt[óo]|se fue)")
PARENTS = r"(?:mama|mami|papa|papi|mom|mommy|dad|daddy|mum|family|familia|aunt|tia|abuel[oa]|grandma|grandpa)"
SELF = re.compile(rf"\bme perdi\b|\bestoy perdid[oa]\b|\bi(?:'?m| am) lost\b|\bi got lost\b|\b(?:perdi a|no (?:encuentro|veo) a|lost|(?:can't|cant|cannot) find)\b (?:mi|my) {PARENTS}\b(?=.*\b(?:tengo \d|i'?m \d|soy \w+ y tengo|i'?m \w+, \d))|\b(?:tengo \d{{1,2}} anos?|i'?m \d{{1,2}})\b.*\b(?:perdi a|no (?:encuentro|veo) a|lost|(?:can't|cant|cannot) find)\b (?:mi|my) {PARENTS}\b", re.S)
BIG = r"([A-ZÁÉÍÓÚÑ][\wáéíóúñ'-]+(?: [A-ZÁÉÍÓÚÑ][\wáéíóúñ'-]+)?)"
IS = r"(?:'s name is|,? (?:que )?se llama|,? que es|,? es|,? is(?: called| named)?|,? called|,? named|,? llamad[oa])?"
KIN = r"(?:[Mm]am(?:á|a|i|ita)|[Pp]ap(?:á|a|i|ito)|[Mm]adre|[Pp]adre|[Mm]omm?y?|[Mm]um|[Dd]ad(?:dy)?|[Mm]other|[Ff]ather|[Aa]buel[oa]|[Tt][íi][oa]|[Gg]rand\w+|[Aa]unt|[Uu]ncle)"
PARENT = re.compile(rf"\b{KIN}{IS}:?,? {BIG}")
CHILD = re.compile(rf"\b(?:[Hh]ij[oa]|[Hh]ijit[oa]|[Nn]iet[oa]|[Ss]obrin[oa]|[Hh]erman(?:it)?[oa]|[Nn]iñ[oa]|[Bb]eb[ée]|[Ss]on|[Dd]aughter|[Bb]oy|[Gg]irl|[Cc]hild|[Kk]id|[Bb]aby|[Bb]rother|[Ss]ister|[Nn]ephew|[Nn]iece|[Mm]an|[Ww]oman|[Ss]eñora?){IS}:?,? {BIG}")
NAMED = re.compile(r"(?<!\bmy )(?<!\bmi )\b(?:se llama|llamarse|(?:his |her |their |the )?name(?: is|'s|:|(?= (?-i:[A-Z])))|(?:su )?nombre(?: es|:)|dice (?:que |q )?(?:se llama|es)|says (?:he|she)(?:'s|’s| is)|(?:he|she) says|(?:dice|says)(?= (?-i:[A-Z]))|(?:named|called)|menor,|llamad[oa])\s+(?:(?:don|doña|dona|señora?|senora?|mrs?|ms)\.? )?([\wáéíóúñ'-]+(?-i: [A-ZÁÉÍÓÚÑ][\wáéíóúñ'-]+)?)", re.I)
SOUGHT = re.compile(rf"\b(?:[Bb]usc(?:o|amos) a|[Pp]erd(?:í|i|imos) a|[Nn]o (?:encuentro|encontramos|aparece) a?|[Vv]isto a|[Ee]scap[óo]|[Cc]on(?:migo|tigo)? a|[Tt]enemos a|[Cc]an(?:'|’)?t find|[Ll]ooking for|[Tt]o find|[Ss]een|[Hh]ere with me is) {BIG}|^\W*(?:[Hh]elp|[Pp]lease|[Aa]yuda)?[ ,!.]*(?:[Pp]lease help, )?{BIG},? (?:\d|is missing|is lost|never|se )")
_COMMON = {"perdido", "perdida", "lost", "alone", "solo", "sola", "que", "con", "de", "a", "al", "mi", "my", "su", "his", "her", "me", "no", "not", "sorry", "help", "ayuda", "please", "hola", "hello", "alguien", "anyone", "scared", "fine", "ok", "looking", "from", "about", "around", "maybe", "like", "como", "unos", "just", "so", "very", "in", "on", "and", "y"}
ME = re.compile(rf"(?:\b[Ii]m|\b[Tt]his is|\b[Ss]oy|\b[Mm]e llamo|\b[Mm]i nombre es|\bI(?:'|’| a)m|\b[Mm]y name is) {BIG}")
FOR_HER = re.compile(rf"{BIG} (?:está buscando|busca|perdió|is looking for|lost|can't find) (?:a )?(?:su|her|his)\b")
PLACE = re.compile(r"(?:\b[Ee]stamos|\b[Ee]stoy(?: con \w+)?|\b[Ee]stá(?: conmigo)?|\b[Ll][oa] tengo|\b[Ww]e(?:'|’| a)re|\bI(?:'|’| a)m(?: with \w+)?|\b(?:[Hh]e|[Ss]he) is(?: with me)?)[ ,]+((?:en|junto a|junto al|cerca de|cerca del|frente a|frente al|detr[aá]s de|arriba|abajo|adentro|afuera|al lado|at|in|by|near|next to|outside|inside|upstairs|downstairs|behind|under|on)\b[^.!?\n]+)")
AGE = re.compile(r"\b(\d{1,2})\b\s*(?:anos|anitos|years?|yrs?|yo\b|y/o)|(?:\b(?:hes|shes|he's|she's|de|tiene|como|unos|about|around|maybe|is|age|aged)|,|\.(?=\s*\d{1,2}(?:[,.]|$)))\s*(\d{1,2})\b(?!\s*(?:min|h|:|m\b|st|nd|th))")
TOGETHER = re.compile(r"^\W*(?:ya )?(?:estamos )?(?:juntos|juntas|together|we are together|ya esta conmigo|lo tengo|la tengo|got (?:him|her))\b")
FOUND_THEM = re.compile(r"^\W*(?:(?:ya )?(?:estamos )?(?:juntos|juntas)|(?:we(?:'re| are) )?together|ya (?:lo|la|los|las) (?:encontre|encontramos)|ya aparecio|(?:i |we )?found (?:him|her|them)|ya esta con su (?:familia|mama|papa)|(?:he|she)(?:'s| is) with (?:his|her) (?:family|mom|dad))\b[^.!?]{0,20}\W*$")
COLORS = {"red": "roj[oa]s?|red", "blue": "azul(?:es)?|blue|celeste|navy", "green": "verdes?|green", "yellow": "amarill[oa]s?|yellow", "white": "blanc[oa]s?|white", "black": "negr[oa]s?|black", "pink": "rosad[oa]s?|rosas?|pink",
          "orange": "naranjas?|anaranjad[oa]s?|orange", "purple": "morad[oa]s?|purple|lila", "gray": "gris(?:es)?|gr[ae]y", "brown": "cafes?|marron(?:es)?|brown"}
CLOTHES = {"shirt": "camisas?|camisetas?|playeras?|blusas?|polos?|remeras?|shirt|t-?shirt|top", "pants": "pantalon(?:es)?|jeans|shorts?|pants|trousers", "dress": "vestidos?|dress(?:es)?|falda|skirt|pijamas?|piyamas?|pajamas|pyjamas", "coat": "chamarra|sueter|sudadera|abrigo|chaqueta|hoodie|jacket|sweater|coat",
           "hat": "gorr[oa]|sombrero|cap|hat", "shoes": "zapatos|tenis|zapatillas|shoes|sneakers", "bag": "mochila|backpack", "ears": "audifonos|auriculares|headphones|earmuffs", "glasses": "lentes|gafas|anteojos|glasses"}
SAYS_KIN = re.compile(rf"\b{KIN}(?:'s name is|,? (?:que )?se llama|,? (?:is )?(?:called|named)|,? llamad[oa]):? ([a-záéíóúñ]{{3,}})\b")  # the same, in a hurry and without capitals
HIS_KIN = re.compile(r"\b(?:su|sus|his|her|their|the|la|el)\b (?:mama|mami|papa|papi|madre|padre|abuel[oa]|ti[oa]|familia|mom|mommy|mum|dad|daddy|mother|father|grand\w+|aunt|uncle|family)\b")
THING = re.compile(r"\b(?:celular|telefono|movil|cartera|billetera|bolso|llaves|mochila|maleta|pasaporte|carro|perr[oa]|perrit[oa]|gat[oa]|gatit[oa]|mascota|phone|wallet|purse|keys|bag|backpack|luggage|passport|car|dog|puppy|cat|kitten|pet|umbrella)\b")
SEVERAL = re.compile(r"\b(?:dos|tres|herman(?:it)?[oa]s|hij[oa]s|nin[oa]s|two|three|both|brothers|sisters|siblings|kids|children|sons|daughters|twins|gemel[oa]s)\b")
PAIR = re.compile(rf"{BIG}(?:,? (?:de |is |tiene )?(\d{{1,2}})(?: años)?)?,? (?:y|and) {BIG}(?:,? (?:de |is |tiene )?(\d{{1,2}})\b)?")
CHAT = {"ok", "okay", "bien", "listo", "gracias", "thanks", "thank", "bueno", "claro", "vale", "aqui", "here", "hola", "hello", "que", "what", "quien", "who", "donde", "where", "ya", "nada", "nothing", "se", "dont", "know", "maybe", "wait", "espera", "please"}
ASKS_WHERE = re.compile(r"\b(?:donde|where|lugar|place|direccion|address|ubicacion|location)\b")
SECOND = set("pablo carlos luis jose maria antonio manuel david miguel angel fernanda andres diego paula sofia isabel lucia elena ana jesus eduardo alberto alejandro alejandra gabriel ann marie rose lee mae jane grace".split())  # Juan Pablo is one name; a last name is not published
NUMBERS = {w: str(i + 1) for i, ws in enumerate(["un one", "dos two", "tres three", "cuatro four", "cinco five", "seis six", "siete seven", "ocho eight", "nueve nine", "diez ten", "once eleven", "doce twelve", "trece thirteen", "catorce fourteen", "quince fifteen"]) for w in ws.split()}
NUMBER = re.compile(rf"\b(?:{'|'.join(NUMBERS)})\b(?= (?:a[ñn](?:it)?os?|years?|yrs?|yo)\b)|(?:(?<=\bshe's )|(?<=\bhe's )|(?<=\bhes )|(?<=\bshes )|(?<=\bis )|(?<=\btiene )|(?<=\babout )|(?<=\bmaybe )|(?<=\baged )|(?<=\bunos )|(?<=\bcomo ))(?:{'|'.join(w for w in NUMBERS if w not in ('un', 'one'))})\b(?! (?:o'clock|minutes?|minutos?|hours?|horas?|blocks?|cuadras?))", re.I)
WITH_ME = re.compile(rf"\b(?:[Ee]ncontr(?:é|e|amos) a|[Hh]all(?:é|e|amos) a|[Tt]engo (?:aquí |aqui |conmigo )?a|[Ee]st[áa] (?:aquí |aqui )?conmigo|[Ee]stoy con|I(?:'ve)? found|[Ww]e found|[Ff]ound) (?:la |el )?(?:abuelit[oa] |señora? )?{BIG}")
AGED = re.compile(rf"{BIG},? (?:de |tiene |is |age |aged |about |maybe |como de )?\d{{1,2}}\b")
NOT_THIS = re.compile(r"\b(?:no|not)(?: es| is)? (?:una? |el |la |a |the )?(\w+)")
FIX = re.compile(r"\b(?:perdon|correccion|corrijo|me equivoque|en realidad|mejor dicho|sorry|actually|i mean|correction|my mistake|no es|not)\b|, no\b")
FISHING = 3  # colours or names in one message: nobody describes one child like that
GUESSERS = 3
SURE, CLEAR, VERY = 0.6, 0.88, 0.93  # how sure the reader must be: to agree with the words, to decide when they say nothing, and to pick between two names. Against clear words it never decides: FARO asks
WAIT = 0.5  # how sure the reader must be that a sentence tells the place
UNANSWERED = 5  # messages to someone who does not answer
DISTRUST = re.compile(r"\b(?:no confio|no me da confianza|bloquea(?:r|la|lo)?|no es su (?:mama|papa|familia)|i do(?:n't| not) trust|block (?:him|her|them|this)|report (?:him|her|them|this)|not (?:his|her|the) (?:mom|dad|mother|father|family))\b|^\W*(?:block|report|bloquear|reportar)\W*$")
SPOT = re.compile(r"\b(?:puertas?|entrada|salida|piso|planta|pasillo|tienda|local|fuente|banca|bano|estacionamiento|parqueo|caja|calle|avenida|esquina|cuadra|parada|estacion|restaurante|escaleras?|ascensor|elevador|doors?|gate|entrance|exit|floor|store|shop|fountain|bench|restroom|bathroom|parking|street|avenue|corner|block|station|restaurant|stairs|elevator|aisle)\b|"
                  r"\b(?:estamos|estoy|we(?:'re| are)|i(?:'m| am)) (?:en|junto|cerca|frente|al lado|atras|afuera|at|in|by|near|next|behind|outside|on)\b")
# When in doubt, it waits: any "in the ..." is a place, even one FARO has never heard of.
WHERE = re.compile(r"\b(?:en|junto a|cerca de|frente a|detras de|atras de|adentro de|dentro de|afuera de|al lado de|por|hasta) (?:el|la|los|las|un|una|lo)\b|\b(?:junto|cerca|frente|detras|atras|adentro|dentro|afuera|fuera|al lado) (?:al|del)\b|"
                   r"\b(?:at|in|by|near|behind|inside|outside|beside|under|next to|across from|to|from|into) (?:the|a|an|this)\b|\b(?:level|nivel|lot|zona|zone|area|section|seccion|puesto|stand|booth|taquilla|ventanilla|window|counter|mostrador|farmacia|pharmacy|cine|theater|food court)\b|"
                   r"\b(?:ven|vengan|venga|vente|nos vemos|te espero|los espero|pasa por|pregunta por|come (?:to|here|over)|meet me|meet us|i(?:'ll| will) wait|ask for me|pick (?:him|her|them) up|recog(?:elo|ela|e))\b")
NAMED_SPOT = re.compile(r"\b(?:en|at|in|near|by)\s+(?:el |la |the )?[A-ZÁÉÍÓÚÑ]\w+")
_DIGIT = r"(?:cero|uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|veinti?\w*|treinta|cuarenta|cincuenta|sesenta|setenta|ochenta|noventa|zero|one|two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|forty|fifty)"
SPOKEN = re.compile(rf"\b{_DIGIT}(?:[ ,y-]+{_DIGIT}){{3,}}\b")
REACH = re.compile(r"\+?\d[\d\s().-]{6,}\d|\S+@\S+|https?://\S+|\bwww\.\S+|@\w+|\b(?:whatsapp|telegram|insta(?:gram)?|snap(?:chat)?|facebook|tiktok)\b", re.I)
_NOT_NAMES = {"no", "si", "yes", "el", "la", "un", "una", "the", "estoy", "estamos", "busca", "busco", "tiene", "lleva", "looking", "with", "at", "in", "he", "she", "on"}

W = {
    "es": {"kid": "el niño o la niña", "boy": "el niño", "girl": "la niña", "adult": "la persona", "a_kid": "Un niño o una niña", "a_boy": "Un niño", "a_girl": "Una niña", "a_adult": "Una persona", "years": "{n} años", "about": "de unos {n} años",
           "stay": "Gracias. Quédate con {who} donde están. No vayan a otro lugar.", "tell": "Avisa ya a un guardia, a un empleado o a la policía.",
           "alone": "Tranquilo, tranquila. Quédate donde estás, donde haya gente. No te vayas con nadie.", "alone2": "Busca a un guardia o a alguien que trabaje ahí y enséñale este mensaje. No voy a publicar que estás sin compañía.", "alone_kin": "¿Cómo se llama tu mamá o tu papá? ¿Qué ropa llevas?", "seen": "Ya lo publiqué. Todos pueden ver que alguien encontró a {who}. Nadie puede ver dónde.", "claims": "Alguien dice que es de la familia de {who}. Todavía no sé si es verdad. Pueden escribirse. No digas dónde están.", "maybe_f": "Alguien que dice ser de la familia te escribe:", "later": "El lugar te lo doy cuando una persona del equipo diga que sí.", "held": "Esto todavía no se lo mandé: «{x}». Se lo mando cuando una persona del equipo diga que sí.",
           "many": "Ya le mandé varios mensajes. Espera a que conteste.", "blocked": "Está bien. Esa persona ya no puede escribirte. Avisa a un guardia.", "relay_f": "{kin} te escribe:", "relay_l": "Quien está con {who} te escribe:", "sent": "Ya se lo mandé.", "k_place": "el lugar exacto", "k_kin": "el nombre de su familia", "k_wear": "la ropa", "got": "Esto entendí:", "l_who": "- encontraste a: {x}", "l_kin": "- busca a: {x}", "l_wear": "- ropa: {x}", "l_place": "- lugar: {x}",
           "need": "Me falta: {x}. Contéstame. Lo guardo en secreto. Así sé quién es la familia de verdad.", "n_kin": "cómo se llama su mamá o su papá", "n_kin_a": "el nombre de alguien de su familia", "n_wear": "qué ropa lleva", "n_place": "dónde están", "and": " y ",
           "seek": "Busco a {who} contigo. Nadie ha escrito todavía de alguien así.", "seek_tell": "Avisa ya a un guardia o a la policía.", "phone": "¿Este teléfono es de otra persona? Quédate cerca. Aquí te contesto.",
           "maybe": "Quizá alguien encontró a {who}. Primero necesito saber que eres su familia.", "q_kin": "¿Cómo se llaman su mamá y su papá?", "q_kin_a": "¿Cómo se llaman las personas de su familia?", "q_wear": "¿Qué ropa llevaba {who}?", "q_wear_2": "¿Qué ropa llevaban {who}?",
           "wrong": "Eso no es lo que yo tengo. Piénsalo y escribe otra vez.", "stop": "Desde aquí no puedo estar seguro. Ve con un guardia o con la policía. Diles que buscas a {who}. Una persona te va a ayudar.",
           "ready": "Gracias. Coincide. Ahora una persona del equipo lo lee todo. No te alejes de este teléfono.", "ready_f": "Alguien busca a {who}. Una persona del equipo lo está viendo. No se muevan.",
           "go": "Encontramos a {who}.", "where": "Dónde: {place}", "no_place": "Pregunta el lugar a un guardia.", "go2": "Ve con un guardia. Lleva algo con tu nombre, si tienes.", "go3": "Cuando estén juntos, responde JUNTOS.",
           "coming": "{kin} ya va por {who}. Quédense ahí, con un guardia.", "family": "Su familia", "coming2": "Deja que {who} vea primero a esa persona. ¿No la conoce o tiene miedo? No se vayan con ella. Llama a la policía.",
           "end": "Qué alegría. Ya quité el aviso.", "end_f": "Ya están juntos. Gracias por quedarte. Ya quité el aviso.", "hurt": "¿Hay alguien herido? Llama a emergencias ahora.", "ok": "Lo anoté.",
           "b_found": "Encontraron a {x}. Alguien está ahí también.", "b_found_no": "{x}. Alguien está ahí también. Aún no sabemos su nombre.", "b_lost": "Su familia busca a {x}.", "b_ready": "Alguien encontró a {x}. Alguien que puede ser su familia ya escribió.",
           "c_name": "El nombre es igual", "c_age": "La edad es igual", "c_no_age": "No sabemos si la edad es igual", "c_from": "No escribió el nombre: contestó a la publicación", "closed": "La otra persona dice que ya terminó. Si todavía buscas a {who}, ve con un guardia.", "side": "¿Esta persona está contigo, o la buscas? Responde: ESTÁ CONMIGO, o: LA BUSCO.", "one": "Son muchas a la vez. Escribe solo lo que tú viste.", "thing": "FARO busca personas. Si perdiste una cosa o un animal, pregunta a un guardia.", "help_look": "Escribe a quién buscas. Por ejemplo: «Busco a mi hijo Felipe, 6 años. Soy Daniela».", "c_kin": "Sabe el nombre que dijo {who}", "c_wear": "Sabe qué ropa lleva", "c_no_kin": "No sabemos el nombre de su familia", "c_no_wear": "No sabemos qué ropa lleva", "help": "Escribe qué pasa. Por ejemplo: «Encontré a un niño. Se llama Felipe». O: «Busco a mi hijo Felipe, 6 años. Soy Daniela»."},
    "en": {"kid": "the child", "boy": "the boy", "girl": "the girl", "adult": "this person", "a_kid": "A child", "a_boy": "A boy", "a_girl": "A girl", "a_adult": "A person", "years": "{n} years old", "about": "about {n} years old",
           "stay": "Thank you. Stay with {who} where you are. Do not go to another place.", "tell": "Tell a guard, a worker or the police now.",
           "alone": "You did well to write. Stay where you are, where there are people. Do not go with anyone.", "alone2": "Look for a guard or someone who works there and show them this message. I will not post that you are alone.", "alone_kin": "What is the name of your mom or dad? What clothes do you have on?", "seen": "I posted it. Everyone can see that someone found {who}. Nobody can see where.", "claims": "Someone says they are the family of {who}. I don't know yet if it is true. You can write to each other. Do not say where you are.", "maybe_f": "Someone who says they are the family writes to you:", "later": "I give you the place when a person from the team says yes.", "held": "I did not send this yet: \"{x}\". I send it when a person from the team says yes.",
           "many": "I already sent many messages. Wait for an answer.", "blocked": "All right. That person can't write to you now. Tell a guard.", "relay_f": "{kin} writes to you:", "relay_l": "The person with {who} writes to you:", "sent": "I sent it to them.", "k_place": "the exact place", "k_kin": "the name of the family", "k_wear": "the clothes", "got": "This is what I understood:", "l_who": "- you found: {x}", "l_kin": "- looking for: {x}", "l_wear": "- clothes: {x}", "l_place": "- place: {x}",
           "need": "I still need: {x}. Please answer. I keep it secret. It tells me who the real family is.", "n_kin": "the name of the mom or dad", "n_kin_a": "the name of someone in the family", "n_wear": "what clothes you see", "n_place": "where you are", "and": " and ",
           "seek": "I am looking for {who} with you. Nobody has written about someone like that yet.", "seek_tell": "Tell a guard or the police now.", "phone": "Is this someone else's phone? Stay close to it. I answer here.",
           "maybe": "Maybe someone found {who}. First I need to know that you are the family.", "q_kin": "What are the names of mom and dad?", "q_kin_a": "What are the names of the people in the family?", "q_wear": "What was {who} wearing?", "q_wear_2": "What were {who} wearing?",
           "wrong": "That is not what I have. Think about it and write again.", "stop": "I can't be sure from here. Go to a guard or to the police. Say that you are looking for {who}. A person will help you.",
           "ready": "Thank you. It matches. Now a person from the team reads it all. Stay close to this phone.", "ready_f": "Someone is looking for {who}. A person from the team is reading it. Please stay there.",
           "go": "We found {who}.", "where": "Where: {place}", "no_place": "Ask a guard for the place.", "go2": "Go with a guard. Bring something with your name, if you have it.", "go3": "When you are together, reply TOGETHER.",
           "coming": "{kin} is coming for {who}. Stay there, with a guard.", "family": "The family", "coming2": "Let {who} see that person first. Scared, or does not know them? Do not go with them. Call the police.",
           "end": "I am so glad. I took the notice down.", "end_f": "They are together. Thank you for staying. I took the notice down.", "hurt": "Is someone hurt? Call emergency services now.", "ok": "I wrote it down.",
           "b_found": "Someone found {x}. That person is still there.", "b_found_no": "{x}. Someone is there too. We don't know the name yet.", "b_lost": "The family is looking for {x}.", "b_ready": "Someone found {x}. Someone who may be the family already wrote.",
           "c_name": "Same name", "c_age": "Same age", "c_no_age": "We don't know if the age is the same", "c_from": "Did not write the name: answered the post", "closed": "The other person says it is over. If you are still looking for {who}, go to a guard.", "side": "Is this person with you, or are you looking for them? Reply: WITH ME, or: LOOKING.", "one": "That is too many at once. Write only what you saw.", "thing": "FARO looks for people. If you lost a thing or a pet, ask a guard.", "help_look": "Write who you are looking for. For example: \"I'm looking for my son Felipe, 6. I'm Daniela.\"", "c_kin": "Knows the name that {who} said", "c_wear": "Knows the clothes", "c_no_kin": "We don't know a family name to check", "c_no_wear": "We don't know the clothes", "help": "Write what happened. For example: \"I found a boy. His name is Felipe.\" Or: \"I'm looking for my son Felipe, 6. I'm Daniela.\""}}


GENERIC = set("nadie todos nobody everyone everybody lego she's he's it's i'm hes shes nino nina nene nena bebe boy girl kid child someone alguien senor senora hombre mujer man woman lady gate caja puerta level nivel piso sala room lot camisa vestido pantalon".split())


def _al(text: str) -> str:
    return re.sub(r"\b([Aa]) el ", r"\1l ", text)  # Spanish joins "a el"


def kind_of(text: str) -> str:
    """found: someone lost is with me. lost: I look for one of mine. self: I am the one who is lost."""
    t = fold(text).replace("’", "'")
    if SELF.search(t):
        return "self"
    if FOUND.search(t) and not re.search(rf"\b(?:mi|my|our|nuestr[oa])\b (?:\w+ )?{OURS}\b[^.!?]{{0,40}}\b{GONE}\b", re.sub(r"\bmi (?:esposa|esposo|amig[oa]) y yo\b|\bmy (?:wife|husband|friend) and i\b", "", t)):
        return "found"
    others = re.sub(r"\b(?:my name|mi nombre|my (?:wife|husband|son|daughter|friend) and i|mi (?:esposa|esposo|hijo|hija|amig[oa]) y yo|(?:al |a )?mi lado|let go of my|my hand|mi mano)\b", "", t)
    if (FOUND_TOO.search(others) or WITH_ME.search(text) or re.search(rf"^\W*{KID} (?:perdid[oa]|lost)\b.{{0,8}}\b(?:se llama|named|called)\b", t)) and not re.search(rf"\b(?:mis?|my|our|nuestr[oa]s?)\b (?:\w+ )?{OURS}s?\b", others):
        return "found"
    return "lost" if LOST.search(t) or LOST_NAMED.search(text) else "other"


def is_found(text: str) -> bool:
    """Someone writes because a child, or a person who cannot get home alone, is with them."""
    return kind_of(text) == "found"


def kin_of(text: str) -> str | None:
    low = SAYS_KIN.search(text)
    return _name((PARENT.search(text) or [None, None])[1]) or (low[1].title() if low and fold(low[1]) not in _COMMON | _NOT_NAMES else None)


def spot_of(text: str) -> str | None:
    """The place, when nobody wrote "we are": "Puerta norte", "by the carousel", "near gate 4"."""
    for part in re.split(r"[.!?,;\n]+", text):
        t = fold(part)
        if re.match(r"\W*(?:\w+ )?(?:soy|i(?:'m| am) an?)\b", t):
            continue  # "I am the guard of the shop" is not where the child is
        at = WHERE.search(t) or re.search(r"\b(?:en|junto|cerca|frente|at|near|by|next to|outside|inside)\b(?=.*" + SPOT.pattern + ")", t) or (SPOT.search(t) and re.match(r"", t))
        if at and not re.search(rf"\b(?:{KIN.replace('[Mm]', 'm')})\b", t) and not wearing(part[at.start():]):
            return _tidy(part[at.start():])
    return None


def _tidy(spot: str | None) -> str | None:
    """The place, without what came after it."""
    spot = re.sub(r"(?i)^(?:en|at|in)\s+|\s*\b(?:with (?:me|us)|conmigo|con nosotros|con (?:él|ella|el niño|la niña)|looking for|buscando|busca a|crying|llorando)\b.*$", "", spot or "").strip()
    return None if not spot or re.match(r"(?i)(?:a |una |un |the |la |su )?(?:wheelchair|silla de ruedas|cochecito|carriola|stroller|brazos|arms|blue|red)\b", spot) else spot


def _name(raw: str | None) -> str | None:
    words = []
    for x in (raw or "").split():
        if not words and fold(x).strip(".") in ("don", "dona", "senor", "senora", "sr", "sra", "mr", "mrs", "ms"):
            continue
        if fold(x) in _NOT_NAMES:
            break
        words.append(x)
    return " ".join(words) or None


def _worn(t: str) -> list[tuple[int, int, str, str]]:
    """Each colour with the piece it belongs to. "Red bow and flower dress" is not a red dress."""
    out = []
    pieces = [(*m.span(), g) for g, p in CLOTHES.items() for m in re.finditer(rf"\b(?:{p})\b", t)]
    for c, p in COLORS.items():
        for m in re.finditer(rf"\b(?:{p})\b", t):
            best = (15, m.start(), m.end(), "")
            for a, b, g in pieces:
                gap = t[b:m.start()] if b <= m.start() else t[m.end():a]
                if len(gap) < best[0] and not re.search(r"[,.;]|\b(?:y|and|o|or|con|with)\b", gap):
                    best = (len(gap), min(a, m.start()), max(b, m.end()), g)
            out.append((*best[1:], c))
    return out


def fishing(text: str) -> bool:
    """A list of colours or names, to see which one is right."""
    t = fold(text)
    colors = "|".join(COLORS.values())
    return len({c for *_, c in _worn(t)}) > FISHING or bool(re.search(rf"\b(?:{colors})\b,? (?:or|o) (?:\w+ )?(?:{colors})\b", t)) or len({x for x in re.findall(r"\w+", t) if x in GIVEN}) > FISHING + 1 or bool(re.search(r"(?:\b\w+\b\s*(?:,|/|\bor\b|\bo\b)\s*){4,}", t))


def wearing(text: str) -> set[tuple[str, str]]:
    """Clothes and their colours: {("shirt", "red")}. A colour with no clothes is ("", "red")."""
    return {(g, c) for _, _, g, c in _worn(fold(text))}


def clothes_said(text: str) -> str:
    """The clothes in the words of the person, and nothing else of the sentence."""
    return ", ".join(dict.fromkeys(re.sub(r"(?i) (?:es|era|is|was|color|de color) ", " ", text[a:b].strip()) for a, b, *_ in sorted(_worn(fold(text)))))


def same_clothes(a: set, b: set) -> bool | None:
    """True: they agree. False: they do not. None: one of them says nothing."""
    if not a or not b:
        return None
    if a & b:
        return True
    return any(x[1] == y[1] and "" in (x[0], y[0]) for x in a for y in b)


def heard(text: str) -> dict:
    """What the reader understood: who writes, and who each name is. Empty without the reader."""
    seen = semantic.lost_people(text) if text.strip() else None
    if not seen:
        return {}
    side, words = seen
    runs, last = [], None
    for w, a, b, p in words:
        tag = max(p, key=p.get)
        if tag in "wfo" and last and runs[-1][0] == tag and re.fullmatch(r"\s+", text[runs[-1][2]:a]):
            runs[-1][1:] = [runs[-1][1] + " " + w, b, min(runs[-1][3], p[tag])]
        elif tag in "wfoa":
            runs.append([tag, w, b, p[tag]])
        last = tag in "wfo"
    out = {"side": side, "p": {}}
    for w, _, _, p in words:
        w = fold(re.sub(r"['’]s$", "", w))
        out["p"][w] = {t: max(p[t], out["p"].get(w, p)[t]) for t in p}
    for tag, key in (("w", "name"), ("f", "family"), ("o", "others"), ("a", "age")):
        out[key] = [(re.sub(r"['’]s$", "", w), sure) for t, w, _, sure in runs if t == tag]
    return out


def _agree(kind: str, sure: bool, side: dict) -> tuple[str, bool]:
    """Two opinions on who writes: the plain words, and the reader. Together they decide. Apart, the reader must be very sure, or FARO asks."""
    best = max(side, key=side.get)
    if best == kind:
        return kind, sure or side[best] >= SURE
    if not sure and side[best] >= CLEAR:
        return best, True
    if sure and side[best] < SURE:
        return kind, True
    if {best, kind} <= {"other", "self"}:
        return best, side[best] >= SURE
    return (best if kind in ("other", "self") else kind), False


def read(text: str, understand, role: str = "", first: bool = True) -> dict:
    said, text = text, NUMBER.sub(lambda m: NUMBERS[m[0].lower()], text)  # "six years old"
    t = fold(text)
    kind, ears = kind_of(text), heard(said) if first else {}  # the reader learned first messages; later ones answer a question
    sure = kind != "other"  # the words are clear, it is not only the reader who thinks so
    u = understand(text) if text.strip() else None
    if kind == "other" and u and u.intent == "search" and re.search(rf"\b(?:{KID}|{OURS}|{GROWN})\b", t):
        kind = "lost"
    me = _name((ME.search(text) or [None, None])[1])
    person = re.search(rf"\b(?:{KID}|{OURS}|{GROWN})\b", t)
    thing = bool(THING.search(t)) and not person and kind in ("lost", "other")
    if thing:
        kind = "other"
    elif role == "found" and kind != "self" and not (kind == "found" and sure):
        kind = "found"  # the button already said it
    elif sure and (kind == "self" or re.search(r"\b(?:busca|buscan) a su (?:hij|niet|sobrin|herman)|\b(?:is|are) looking for (?:his|her|their) (?:son|daughter|grandson|granddaughter|kid|child)\b", t)):
        pass
    elif not role and ears:
        kind, sure = _agree(kind, sure, ears["side"])
    kin = kin_of(text) if kind in ("found", "self", "other") else None
    named = next((n.title() for m in NAMED.finditer(text) if (n := m[1]) and fold(n) not in _NOT_NAMES | _COMMON and fold(n.split()[0]) not in _NOT_NAMES | _COMMON and not n.isdigit() and not (kin and _first_same(n, kin))), None)
    if kind == "lost" and not me:
        low = re.search(rf"\bsoy (?:su |la |el )?(?:{KIN}),? ([a-záéíóúñ]{{3,}})\b", text)
        kin_me = re.search(rf"\b(?:[Ss]oy|I'?m) (?:su|la|el|his|her|the) {KIN},? {BIG}", text)
        me = _name(kin_me and kin_me[1]) or _name((FOR_HER.search(text) or [None, None])[1]) or (low[1].title() if low and fold(low[1]) not in _COMMON | _NOT_NAMES | CHAT else None) or (u and u.reporter and not set(fold(u.reporter).split()) & set(fold(clothes_said(text)).split()) and u.reporter or None)
    if me and named and _first_same(me, named):
        me = None if kind != "self" else me
    if kind == "self":
        me = me or named
    taken = [x for x in (me, kin) if x] if kind != "self" else []
    name = me if kind == "self" else named
    if not name:
        name = next((n for x in (CHILD, SOUGHT) for m in x.finditer(text) if (n := _name(next((g for g in m.groups() if g), None))) and n not in taken and fold(n.split()[0]) not in _COMMON), None)
    if not name and kind == "found" or not name and kind == "other":
        name = next((n for x in (WITH_ME, AGED) for m in x.finditer(text) if (n := _name(m[1])) and n not in taken and not (kin and _first_same(n, kin)) and fold(n.split()[0]) not in _COMMON | GENERIC and not SPOT.search(fold(n))), None)
    if name and name == name.title() and name not in text and any(re.fullmatch(p, w) for p in COLORS.values() for w in fold(name).split()):
        name = None  # "mameluco blanco" is not a name
    worn = {w for part in clothes_said(text).split(", ") if " " in part for w in fold(part).split()}  # "white dress" and "green shoes" are not names
    if name and name != named and worn & set(fold(name).split()):
        name = None
    people = [p for p in (u.people if u else []) if p.get("name") and not worn & set(fold(p["name"]).split()) and (p["name"] in text or not any(re.fullmatch(c, w) for c in COLORS.values() for w in fold(p["name"]).split())) and not any(_first_same(p["name"], x) for x in taken)]
    name = name or (people[0]["name"] if people and kind != "other" else None)
    if ears and kind != "other":
        good = lambda key: next((n for w, p in ears[key] if p >= .5 and (n := _name(w.title() if w == w.lower() or w == w.upper() else w)) and not set(fold(n).split()) & (GENERIC | CHAT) and not SPOT.search(fold(n))), None)
        lost_one, family = good("name"), good("family")
        weight = lambda name, tag: ears["p"].get(fold(name.split()[0]), {}).get(tag, 0)
        if lost_one:
            if ME.search(text) and _first_same(ME.search(text)[1], lost_one) and kind == "found":
                lost_one = None  # "My name is Pablo, we have a girl"
            elif name and not _first_same(name, lost_one) and max(p for _, p in ears["name"]) < VERY:
                name = lost_one = None  # two opinions: FARO asks
        if lost_one:
            name = name if name and name in text and lost_one in name else lost_one
        elif name and weight(name, "w") < .25:
            name = None  # a name, but not the one of the lost person: FARO asks
        if family and not (name and _first_same(family, name)):
            me, kin = (family, None) if kind == "lost" else (me, family) if kind in ("found", "self") else (me, kin)
        elif kind == "lost" and me and weight(me, "f") < .2:
            me = None
    pair = PAIR.search(text) if SEVERAL.search(t) else None
    both = re.search(r"\b(\d{1,2}) (?:y|and) (\d{1,2})\b", t)
    also = (_name(pair[3]), int(pair[4]) if pair[4] else int(both[2]) if both else None) if pair and _name(pair[3]) and pair[1].split()[0] not in (me or "").split() else None
    if also:
        name = _name(pair[1].split()[-1]) or name
    m = AGE.search(t)
    age = int(m[1] or m[2]) if m else next((p["age"] for p in people if p.get("age") is not None), None)
    if ears and kind != "other" and ears["age"]:
        ages = [int(NUMBERS.get(fold(w), re.sub(r"\D", "", w) or 0)) for w, p in ears["age"] if p >= .5]
        age = next((a for a in ages if 0 < a < 110), age)
    if also:
        age = int(pair[2]) if pair[2] else int(both[1]) if both else age
    place = PLACE.search(text)
    spot = re.sub(r"^(?:en|at|in)\s+", "", place[1].strip()) if place else (u.location if u and kind == "found" else None)
    spot = _tidy(spot)
    return {"kind": kind, "sure": sure, "thing": thing, "also": also, "lang": "es" if detect_language(text) == "es" else "en", "name": name, "age": age, "me": me if kind != "self" else None, "kin": kin, "place": spot, "clothes": set() if fishing(text) else wearing(text), "hurt": medical_signal(text),
            "sex": "girl" if re.search(r"\b(?:nina|ninita|nenita|chiquita|nena|hija|hijita|girl|daughter|nieta|hermana|sobrina|niece|sister)\b", t) else "boy" if re.search(r"\b(?:nino|ninito|nenito|chiquito|nene|hijo|hijito|boy|son|nieto|hermano|sobrino|nephew|brother)\b", t) else "",
            "adult": not re.search(rf"\b(?:{KID}|hij[oa]|son|daughter|niet[oa]|sobrin[oa]|nephew|niece)\b", t) and bool(re.search(rf"\b{GROWN}\b", t)) or (age or 0) >= 18, "text": said, "fishing": fishing(said), "named": bool(named)}


def _first_same(a: str | None, b: str | None) -> bool:
    x, y = tokens(a), tokens(b)
    return bool(x and y and _same(x[0], y[0]))


class Place:
    """One mall, one park, one shelter. Everybody who writes with its code is here."""

    def __init__(self, understand):
        self.n = 0  # letters so far
        self.understand, self.found, self.lost, self.links, self.out, self.lang, self.chat, self.asked = understand, [], [], [], {}, {}, {}, {}

    # what FARO says -------------------------------------------------------------

    def _w(self, sender: str, key: str, **k) -> str:
        return _al(W[self.lang.get(sender, "en")][key].format(**k))

    def who(self, c: dict, sender: str) -> str:
        if c["name"] and c.get("also"):
            return c["name"] + self._w(sender, "and") + c["also"][0]
        return c["name"] or self._w(sender, "adult" if c["adult"] else c["sex"] or "kid")

    def _say(self, sender: str, *parts: str):
        parts = [p for p in parts if p]
        self.out.setdefault(sender, []).extend(parts)
        if self._w(sender, "sent") in parts:  # in a chat, the mark under the message says it
            next(m for m in reversed(self.chat[sender]) if m["who"] == "me")["sent"] = True
        parts = [p for p in parts if p != self._w(sender, "sent")]
        if parts:
            log = self.chat.setdefault(sender, [])
            if log and log[-1]["who"] == "faro" and log[-1]["n"] == self.n:
                log[-1]["text"] += "\n\n" + "\n\n".join(parts)
            else:
                log.append({"who": "faro", "text": "\n\n".join(parts), "n": self.n})

    def _carry(self, to: str, intro: str, text: str):
        """The words of one person, taken to the other."""
        self.out.setdefault(to, []).extend([intro, "> " + text.replace("\n", "\n> ")])
        self.chat.setdefault(to, []).append({"who": "them", "text": text, "n": self.n})

    def label(self, c: dict, lang: str) -> str:
        w = W[lang]
        if c["name"]:
            one = lambda name, age: " ".join(name.split()[:2 if fold(" ".join(name.split()[1:2])) in SECOND else 1]) + (", " + w["years"].format(n=age) if age is not None else "")
            return one(c["name"], c["age"]) + ((("," if c["age"] is not None else "") + w["and"] + one(*c["also"])) if c.get("also") else "")
        return (w["a_adult"] if c["adult"] else w["a_" + (c["sex"] or "kid")]) + (" " + w["about"].format(n=c["age"]) if c["age"] is not None else "")

    # letters --------------------------------------------------------------------

    def write(self, sender: str, text: str, role: str = "", to: int | None = None, card: dict | None = None) -> dict:
        """One letter. Returns the emails that go out because of it. On a page, "role" is the button that was pressed (found or look) and "to" is the post it answers."""
        self.out, self.n = {}, self.n + 1
        self.chat.setdefault(sender, []).append({"who": "me", "text": text.strip(), "n": self.n})
        open_ = [c for c in self.found + self.lost if c["sender"] == sender and c["open"]] or any(sender == x[k]["sender"] for x in self.links for k in ("lost", "found"))
        n = read(text, self.understand, role, first=not open_)
        if card and role:  # the short form: nothing to guess, each answer came in its own box
            fam, child = _name(card.get("family")), card.get("child", "")
            n |= {"kind": "found" if role == "found" else "lost", "sure": True, "thing": False, "also": None, "name": _name(card.get("name")), "age": card.get("age"), "place": (card.get("place") or "").strip() or None, "clothes": wearing(card.get("clothes") or ""),
                  "worn": (card.get("clothes") or "").strip(), "kin": fam if role == "found" else None, "me": fam if role == "look" else None, "sex": {"boy": "boy", "girl": "girl"}.get(child, ""), "adult": child == "adult", "fishing": fishing(card.get("clothes") or "")}
        if sender not in self.lang or len(text.split()) > 3:
            self.lang[sender] = n["lang"]
        if not role and to is None and (before := self.asked.pop(sender, None)):  # the answer to "is this person with you?"
            t = fold(text)
            side = "found" if re.search(r"\b(?:conmigo|con nosotros|with me|with us|1)\b", t) else "look" if re.search(r"\b(?:busco|buscamos|looking|2)\b", t) else ""
            if side:
                role, n = side, read(before, self.understand, side)
                if side == "look":
                    n["kind"] = "lost"
            text = before if side else text
        elif not role and to is None and n["kind"] in ("lost", "found") and not n["sure"] and not any(x["sender"] == sender and x["open"] for x in self.found + self.lost):
            self.asked[sender] = text
            return self._ask_side(sender)
        mine = next((f for f in self.found if f["sender"] == sender and f["open"]), None)
        post = next((f for f in self.found if to is not None and f["n"] == to and f["open"] and not f.get("self") and f["sender"] != sender), None)
        if post and (n["kind"] != "found" or not n["sure"]):  # "I am his mom", written under his post
            n = {**n, "kind": "lost", "sure": True, "to": to, "me": n["me"] or n["kin"], "kin": None, "unnamed": not n["name"], "name": n["name"] or post["name"]}
        elif role == "look" and n["kind"] == "other" and not n["thing"] and n["name"]:
            n["kind"] = "lost"
        elif mine and n["kind"] == "found" and FIX.search(fold(text)):
            n["kind"] = "other"  # the same child, said better
        elif mine and n["kind"] == "lost" and (not n["sure"] or HIS_KIN.search(fold(text)) and not re.search(r"\b(?:mi|my|our|nuestr[oa])\b", fold(text))):
            n = {**n, "kind": "other", "kin": kin_of(text), "name": None, "named": False}  # the finder tells about the child's family: it is not a new search
        talking = next((x for x in self.links if x["lost"]["sender"] == sender and x["state"] in ("asking", "ready", "signed") and (not post or x["found"] is post)), None)
        done = next((x for x in self.links if x["state"] == "signed" and sender in (x["lost"]["sender"], x["found"]["sender"])), None)
        same = lambda c: not n["name"] or not c["name"] or _first_same(n["name"], c["name"])
        if n["hurt"] and not (talking and "?" in text):  # "is she hurt?" is a question for the finder
            self._say(sender, self._w(sender, "hurt"))
        if n["kind"] == "self":
            n = {**n, "kind": "found", "self": True}
        if done and TOGETHER.search(fold(text)):
            self._together(done)
        elif FOUND_THEM.search(fold(text)) and (own := [c for c in self.found + self.lost if c["sender"] == sender and c["open"]]):  # it ended well without FARO
            for x in self.links:
                if x["found"] in own or x["lost"] in own:
                    other = x["lost"] if x["found"] in own else x["found"]
                    x["state"] = "stopped" if x["state"] != "stopped" else x["state"]
                    self._say(other["sender"], self._w(other["sender"], "closed", who=self.who(other, other["sender"])))
            for c in own:
                c["open"] = False
            self._say(sender, self._w(sender, "end"))
        elif n["kind"] == "found" and not (mine and same(mine)):
            self._found(sender, n)
        elif talking and n["kind"] != "found" and (n["kind"] == "other" or not LOST.search(fold(text)) or same(talking["lost"])):
            self._family_says(talking, n)
        elif mine and n["kind"] != "lost":
            self._finder_says(mine, n)
        elif n["kind"] == "lost":
            self._lost(sender, n)
        elif any(x["lost"]["sender"] == sender and x["state"] == "stopped" and x["lost"]["open"] for x in self.links):
            self._say(sender, self._w(sender, "stop", who=self.who(next(x["lost"] for x in reversed(self.links) if x["lost"]["sender"] == sender), sender)))
        elif not n["thing"] and (n["clothes"] or n["me"] or n["name"] or n["age"] is not None) and any(c["sender"] == sender and c["open"] for c in self.lost):
            self._say(sender, self._w(sender, "ok"))  # more about the person they look for
            self._lost(sender, n)
        else:
            self._say(sender, self._w(sender, "thing" if n["thing"] else "help_look" if role == "look" else "help"))
        return self.out

    def _ask_side(self, sender: str) -> dict:
        self._say(sender, self._w(sender, "side"))
        return self.out

    # two people write to each other, and FARO carries the words ---------------------
    # They can talk from the first moment. Before a person says yes, the place, the clothes, the names and any phone number stay behind.

    def _family_says(self, x: dict, n: dict):
        f, c = x["found"], x["lost"]
        s, g, text = c["sender"], f["sender"], n["text"].strip()[:500]
        x["last"], x["quiet"] = self.n, x.get("quiet", 0) + 1
        if x["quiet"] > UNANSWERED:
            return self._say(s, self._w(s, "many"))
        if x["state"] == "signed":
            self._carry(g, self._w(g, "relay_f", kin=c["me"] or self._w(g, "family")), text)
            return self._say(s, self._w(s, "sent"))
        ok = REACH.sub("…", text)
        self._carry(g, self._w(g, "maybe_f"), ok)
        if x["state"] == "ready":
            return self._say(s, self._w(s, "sent"), self._later(x, text))
        if n["fishing"] or n["clothes"] or n["me"] or kin_of(text) or re.fullmatch(rf"\W*{BIG}(?:(?: y | and |, ){BIG})*\W*", text):
            return self._answer(x, n)
        self._say(s, self._w(s, "sent"), self._later(x, text))
        self._weigh(x)

    def _later(self, x: dict, text: str) -> str:
        """Said once, and again when they ask for the place."""
        if x.get("later") and not ASKS_WHERE.search(fold(text)):
            return ""
        x["later"] = True
        return self._w(x["lost"]["sender"], "later")

    def _finder_says(self, f: dict, n: dict):
        s, text = f["sender"], n["text"].strip()[:500]
        x = max((x for x in self.links if x["found"] is f and x["state"] in ("asking", "ready", "signed")), key=lambda x: x.get("last", 0), default=None)
        if not x:
            return self._more(f, n)
        to = x["lost"]["sender"]
        if DISTRUST.search(fold(text)):
            x["state"] = "stopped"
            self._say(to, self._w(to, "stop", who=self.who(x["lost"], to)))
            return self._say(s, self._w(s, "blocked"))
        x["quiet"] = 0
        if not f["place"] and x["state"] != "signed":
            n["place"] = n["place"] or spot_of(text)
        if x["state"] == "signed":
            self._carry(to, self._w(to, "relay_l", who=self.who(f, to)), text)
            return self._say(s, self._w(s, "sent"))
        if (n["clothes"] and not f["clothes"]) or (n["kin"] and not f["kin"]) or (n["place"] and not f["place"]) or (FIX.search(fold(text)) and (n["named"] or n["clothes"])):
            return self._more(f, n)  # an answer to FARO, not to the family
        ok, held = self.scrub(text, f)
        if ok:
            self._carry(to, self._w(to, "relay_l", who=self.who(f, to)), ok)
        if held:
            x.setdefault("held", []).append(held)
        self._say(s, self._w(s, "sent") if ok else "", self._w(s, "held", x=held.rstrip(".")) if held else "")

    @staticmethod
    def scrub(text: str, f: dict) -> tuple[str, str]:
        """What can go to someone who is not known yet, and what has to wait."""
        secret = {t for t in tokens(f["place"]) if len(t) > 3} | set(tokens(f["kin"])[:1])
        ok, held = [], []
        for part in re.split(r"(?<=[.!?])\s+|\n+", text):
            t = fold(part)
            hide = semantic.where(part) >= WAIT or SPOT.search(t) or WHERE.search(t) or NAMED_SPOT.search(part) or SPOKEN.search(t) or REACH.search(part) or wearing(part) or secret & set(tokens(part))
            (held if hide else ok).append(part.strip())
        return " ".join(ok).strip(), " ".join(held).strip()

    def _found(self, sender, n):
        f = {**n, "sender": sender, "open": True, "n": self.n, "place": (None if re.search(r"\b(?:cochecito|carriola|stroller|brazos|arms)\b", fold(n["place"] or "")) else n["place"]) or spot_of(re.sub(r"(?i)\ben (?:un|su) (?:cochecito|carriola)|\bin (?:a|the) stroller", "", n["text"]))}
        self.found.append(f)
        if f.get("self"):  # a child alone with a phone: nobody is told, except the family once a person says yes
            self._say(sender, self._w(sender, "alone"), self._w(sender, "alone2"), "" if f["kin"] else self._w(sender, "alone_kin"))
        else:
            self._say(sender, self._w(sender, "stay", who=self.who(f, sender)), self._w(sender, "tell"), self._w(sender, "seen", who=self.who(f, sender)), self._needs(f), self._read_back(f))
        self._link()

    def _read_back(self, f) -> str:
        s, lang = f["sender"], self.lang[f["sender"]]
        lines = [self._w(s, "l_who", x=self.label(f, lang))] + [self._w(s, k, x=v) for k, v in (("l_kin", f["kin"]), ("l_wear", f.get("worn") or clothes_said(f["text"])), ("l_place", f["place"])) if v]
        return "\n".join([self._w(s, "got"), *lines])

    def _needs(self, f) -> str:
        s = f["sender"]
        if f.get("self"):
            return "" if f["kin"] else self._w(s, "alone_kin")
        need = [self._w(s, k) for k, v in (("n_kin_a" if f["adult"] else "n_kin", f["kin"]), ("n_wear", f["clothes"]), ("n_place", f["place"])) if not v]
        return self._w(s, "need", x=self._w(s, "and").join([", ".join(need[:-1]), need[-1]] if len(need) > 1 else need)) if need else ""

    def _more(self, f, n):
        """The finder adds what was missing."""
        s, before = f["sender"], (f["kin"], bool(f["clothes"]), f["place"])
        t = fold(n["text"])
        fixed = bool(n["named"] and f["name"] and not _first_same(n["name"], f["name"]) or n["age"] not in (None, f["age"]) or n["clothes"] and FIX.search(t))
        if n["named"] and f["name"] and not f["kin"] and not FIX.search(t) and not _first_same(n["name"], f["name"]):
            n = {**n, "kin": n["name"], "name": None, "named": False}  # "her name is Karen" answers the question about the mom
        if n["named"] and not (n["kin"] and _first_same(n["name"], n["kin"])):
            f["name"] = n["name"]
        f["name"], f["age"] = f["name"] or n["name"], f["age"] if n["age"] is None else n["age"]
        if n["clothes"] and FIX.search(t):  # "the shirt is blue, not red"
            wrong = {c for m in NOT_THIS.finditer(t) for c, p in COLORS.items() if re.fullmatch(p, m[1])}
            new = {(g, c) for g, c in n["clothes"] if c not in wrong}
            f["clothes"] = {(g, c) for g, c in f["clothes"] if c not in wrong and g not in {x[0] for x in new}}
            n = {**n, "clothes": new}
            f["worn"] = clothes_said(NOT_THIS.sub("", n["text"]) if len(fold(n["text"])) == len(n["text"]) else n["text"])
        word = n["text"].strip(" .!")
        bare = _name(word) if re.fullmatch(BIG, word) else word.title() if re.fullmatch(r"[a-záéíóúñ]{3,}", word) and fold(word) not in CHAT | _COMMON | _NOT_NAMES and not wearing(word) else None
        if f["age"] is None and (years := re.fullmatch(r"(?:tiene |he is |she is |unos |about )?(\d{1,2})(?: a[ñn]os| years(?: old)?)?", word.lower())):
            f["age"] = int(years[1])
            before = (None, None, None)
        f["kin"], f["clothes"] = f["kin"] or n["kin"] or bare, f["clothes"] | n["clothes"]
        f["place"] = n["place"] or f["place"] or spot_of(n["text"])
        f["text"] += "\n" + n["text"]
        if before == (f["kin"], bool(f["clothes"]), f["place"]) and not n["name"] and not fixed:
            self._say(s, self._w(s, "ok"), self._w(s, "stay", who=self.who(f, s)))
        else:
            self._say(s, self._read_back(f), self._needs(f))
        for x in self.links:
            if x["found"] is f and x["state"] in ("asking", "ready"):
                self._weigh(x)
        self._link()

    def _lost(self, sender, n):
        c = {**n, "sender": sender, "open": True, "n": self.n}
        old = next((x for x in self.lost if x["sender"] == sender and x["open"] and (not n["name"] or not x["name"] or _first_same(n["name"], x["name"]))), None)
        if old:  # the same person writes again with more
            old.update({k: v for k, v in c.items() if v not in (None, "", set()) and k not in ("text", "n")}, text=old["text"] + "\n" + n["text"])
        else:
            self.lost.append(c)
        now = old or c
        if any(x["lost"] is now and x["state"] == "stopped" for x in self.links):
            self._say(sender, self._w(sender, "stop", who=self.who(now, sender)))
        elif self._link():
            x = next((x for x in reversed(self.links) if x["lost"] is now), None)
            if x and n.get("to") is not None:  # she pressed "write to them": her words arrive
                g = x["found"]["sender"]
                self._carry(g, self._w(g, "maybe_f"), REACH.sub("…", n["text"].strip()))
        else:
            self._say(sender, self._w(sender, "seek", who=self.who(old or c, sender)), self._w(sender, "seek_tell"), self._w(sender, "phone"))

    # putting them together ------------------------------------------------------

    @staticmethod
    def fits(f: dict, c: dict) -> bool:
        names = lambda x: [y for y in (x["name"], (x.get("also") or [None])[0]) if y]
        if names(f) and names(c) and not any(_first_same(a, b) for a in names(f) for b in names(c)):
            return False
        if f.get("also") or c.get("also"):
            return bool(names(f) and names(c))
        if None not in (f["age"], c["age"]) and abs(f["age"] - c["age"]) > max(1 if f["name"] and c["name"] else 3, round(c["age"] * .15)):  # "about 20" and 22 are the same person; 5 and 8 are not
            return False
        if f["sex"] and c["sex"] and f["sex"] != c["sex"]:
            return False
        if c.get("to") == f["n"]:  # written under this post
            return True
        # Without a name on both sides, something else must agree.
        return bool(f["name"] and c["name"]) or None not in (f["age"], c["age"]) or same_clothes(f["clothes"], c["clothes"]) is True

    def _link(self) -> bool:
        new = False
        for c in self.lost:
            fits = [f for f in self.found if c["open"] and f["open"] and self.fits(f, c)]
            sure = [f for f in fits if f["name"] and c["name"]]
            for f in sure or fits:  # when somebody found one with that name, the others are left alone
                if not any(x["found"] is f and x["lost"] is c for x in self.links):
                    x = {"found": f, "lost": c, "state": "asking", "wrong": 0}
                    self.links.append(x)
                    self._weigh(x, first=True)
                    new = True
        return new

    @staticmethod
    def proofs(x: dict) -> dict:
        """What the family knows that nobody could read on the notice: True, False, or None while it has not been said."""
        f, c = x["found"], x["lost"]
        out = {}
        if f["kin"]:
            told = set() if c.get("fishing") else set(tokens(c["text"])) | set(tokens(c["me"]))
            out["kin"] = True if any(_same(tokens(f["kin"])[0], t) for t in told) else x.get("kin_wrong") and False
        if f["clothes"]:
            out["wear"] = same_clothes(f["clothes"], c["clothes"])
        return out

    def _weigh(self, x: dict, first: bool = False):
        f, c = x["found"], x["lost"]
        s, p = c["sender"], self.proofs(x)
        if x["state"] == "stopped" or sum(o["found"] is f and o["state"] == "stopped" for o in self.links) >= GUESSERS:
            x["state"] = "stopped"  # too many people have guessed about this child: from now on, only face to face
            return self._say(s, self._w(s, "stop", who=self.who(c, s)))
        if p and all(v is True for v in p.values()):
            if x["state"] == "asking" or first:
                x["state"] = "ready"
                self._say(s, self._w(s, "ready"))
                self._say(f["sender"], self._w(f["sender"], "ready_f", who=self.who(f, f["sender"])))
            return
        if first:
            self._say(f["sender"], self._w(f["sender"], "claims", who=self.who(f, f["sender"])))
        x["state"] = "asking"
        ask = [k for k in ("kin", "wear") if p.get(k) is not True and (k in p or not p)]
        self._say(s, self._w(s, "maybe", who=self.who(c, s)) if first else "", " ".join(self._w(s, "q_" + k + ("_a" if k == "kin" and c["adult"] else "_2" if k == "wear" and c.get("also") else ""), who=self.who(c, s)) for k in ask), self._w(s, "phone") if first else "")

    def _answer(self, x: dict, n: dict):
        c, s = x["lost"], x["lost"]["sender"]
        if n["fishing"]:
            x["wrong"] += 1
            if x["wrong"] >= 2:
                x["state"] = "stopped"
                return self._say(s, self._w(s, "stop", who=self.who(c, s)))
            return self._say(s, self._w(s, "one"))
        before = self.proofs(x)
        c["text"] += "\n" + n["text"]
        c["clothes"], c["me"] = n["clothes"] or c["clothes"], c["me"] or n["me"]
        p = self.proofs(x)
        if any(v is True for k, v in p.items() if before.get(k) is not True):
            return self._weigh(x)
        x["wrong"] += 1
        if x["wrong"] >= 2:
            x["state"] = "stopped"  # a person takes over, face to face: a scared mother may not remember a shirt
            return self._say(s, self._w(s, "stop", who=self.who(c, s)))
        self._say(s, self._w(s, "wrong"))
        self._weigh(x)

    # a person says yes ----------------------------------------------------------

    def waiting(self) -> list[dict]:
        return [x for x in self.links if x["state"] == "ready" and x["found"]["open"]]

    def sign(self) -> dict:
        self.out, self.n = {}, self.n + 1
        for x in self.waiting()[:1]:  # one child, one family
            f, c = x["found"], x["lost"]
            s, g, x["state"] = c["sender"], f["sender"], "signed"
            self._say(s, self._w(s, "go", who=self.who(f, s)), self._w(s, "where", place=f["place"]) if f["place"] else self._w(s, "no_place"), self._w(s, "go2"), self._w(s, "go3"))
            if x.get("held"):  # what waited goes now
                self._carry(s, self._w(s, "relay_l", who=self.who(f, s)), " ".join(x["held"]))
            self._say(g, self._w(g, "coming", kin=c["me"] or self._w(g, "family"), who=self.who(f, g)), self._w(g, "coming2", who=self.who(f, g)))
        return self.out

    def _together(self, x: dict):
        x["state"], x["found"]["open"], x["lost"]["open"] = "together", False, False
        for s, k in ((x["lost"]["sender"], "end"), (x["found"]["sender"], "end_f")):
            self._say(s, self._w(s, k))

    # what others see ------------------------------------------------------------

    @staticmethod
    def tags(c: dict) -> str:
        """Words people search with, in both languages. Only what the post already says."""
        boy, girl = "nino boy chico nene hijo son hermano brother", "nina girl chica nena hija daughter hermana sister"
        if c["adult"]:
            return "persona person adulto adult senor senora man woman"
        return "menor kid child bebe baby " + {"boy": boy, "girl": girl}.get(c["sex"], boy + " " + girl)

    def board(self, lang: str) -> list[dict]:
        """The public notice. It never has the place, the clothes or the name of the family."""
        w, out = W[lang], []
        for f in self.found:
            if f["open"] and not f.get("self"):
                busy = any(x["found"] is f and x["state"] in ("ready", "signed") for x in self.links)
                out.append({"id": f["n"], "tags": self.tags(f), "kind": "found", "text": w["b_ready" if busy and f["name"] else "b_found" if f["name"] else "b_found_no"].format(x=self.label(f, lang))})
        for c in self.lost:
            if c["open"] and c["name"] and "to" not in c and not any(x["lost"] is c and x["state"] != "stopped" for x in self.links):
                out.append({"tags": self.tags(c), "kind": "lost", "text": w["b_lost"].format(x=self.label(c, lang))})
        return out

    def kept(self, lang: str) -> list[str]:
        """What the finder wrote and FARO did not publish."""
        return [W[lang]["k_" + k] for k, v in (("place", "place"), ("kin", "kin"), ("wear", "clothes")) if any(f["open"] and f[v] for f in self.found)]

    def checks(self, lang: str) -> list[dict]:
        """What the person who signs has in front."""
        if not self.waiting():
            return []
        x, w = self.waiting()[0], W[lang]
        f, c, p = x["found"], x["lost"], self.proofs(x)
        who = f["name"] or w["adult" if f["adult"] else f["sex"] or "kid"]
        out = [{"text": w["c_from"], "ok": False} if c.get("unnamed") else {"text": w["c_name"], "ok": _first_same(f["name"], c["name"])},
               {"text": w["c_no_age"], "ok": False} if None in (f["age"], c["age"]) else {"text": w["c_age"], "ok": f["age"] == c["age"]}]
        out += [{"text": w["c_no_" + k], "ok": False} for k in ("kin", "wear") if k not in p]
        return out + [{"text": w["c_" + k].format(who=who), "ok": v is True} for k, v in p.items()]


def play(understand, letters: list[dict], test: dict | None = None) -> dict:
    """The last emails of a place, after everything that was written and signed there. The same shape as a room of the test mailbox."""
    place, out = Place(understand), {}
    for m in letters:
        out = place.sign() if m.get("sign") else place.write(m["from"], m["text"])
    return {"mail": emails(place, out, test), "wait": bool(place.waiting()), "place": place}


def emails(place: Place, out: dict, test: dict | None = None) -> dict:
    """The parts of each email in one text, with the emergency line, and the test line when it is a test."""
    done = {}
    for to, parts in out.items():
        lang = place.lang.get(to, "en")
        done[to] = "\n\n".join([*dict.fromkeys(parts), replies.say(lang, "emergency"), *([test[lang]] if test else [])])
    return done
