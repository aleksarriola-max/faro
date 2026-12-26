"use strict";
const LIVE = location.pathname === "/coordination";
const API = LIVE ? "/api/live" : "/api/demo";
const $ = (id) => document.getElementById(id);
const store = { get: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } } };
let lang = store.get("faro-lang") || navigator.language.slice(0, 2);
if (lang !== "es") lang = "en";  // the team's desk speaks two languages
let state = null, box = "", step = 0, story = "reunion", seen = {}, known = new Set(), opened = {}, kind = "all", query = "";

const T = {
  en: {
    tagline: "Write one email. FARO looks for your family.", other: "Español",
    h1: "Now you are the team.",
    p: "Pick a story. Press the yellow button to send each email. The people are made up.",
    stories: { reunion: ["A reunion", "A mother looks for her 14-year-old son."], wrong: ["The wrong person asks", "A man looks for a woman who does not want to be found."], list: ["A shelter list", "One email brings many names."], urgent: ["An emergency", "Two cases that must not wait."] },
    stats: { people_safe: "reported safe", searching: "searches open", reunited: "reunited", urgent: "urgent" },
    ask: "Ask them first", sign: (n, k) => `${n} of ${k} people on the team said yes.`, wants: "They asked FARO to tell their family.", proxy: "The shelter is asking them.",
    find: "Find a case", all: "All", nothing: "No case matches. Clear the search or pick another group.",
    guideH: "How to decide", guide: ["Start with the red ones. They are hurt, sick or in danger. Press “I have it” so nobody goes twice.", "A yellow box needs you. Read both names and ages before you say yes.", "If someone else wrote about the person, press “Ask them first”. It is one more email, and it keeps them safe.", "No clear yes? Then you can only say that they wrote. Never where they are.", "For a child, two people on the team must say yes.", "If an email talks about a death, call the family yourself. FARO says nothing.", "If FARO read it wrong, change it. FARO looks again at once."],
    doubt: "FARO is not sure about this one", take: "I have it", taken: (w) => w ? `Taken by ${w}` : "You have this case", letgo: "Let it go", whole: "FARO saw this in the whole message, not in one word.", show: "Show contact", none_c: "No phone given", more: (n) => `and ${n} more`,
    chain: (ok) => ok ? "This list is true. Nobody changed an old line." : "Warning: someone changed an old line.",
    turn: "Your turn. You are the team. Choose in the yellow box.",
    done: "Pick another story, or write your own email.", ends: { reunion: "Rosa knows that Diego is safe.", wrong: "Mark asked twice. He was told nothing.", list: "Lidia knows now. The volunteer asked her dad first.", urgent: "Julia is at the top of the list. FARO said nothing about Mr Paz: a person must call his family." },
    who: "Your name", text: "Your email to FARO", send: "Send email", reset: "Start over", empty: "No mail here yet.",
    desk: "What the team sees", live: "The team’s desk", log: "What happened", none: "No cases yet. They appear here as emails arrive.",
    kinds: { medical: "Medical", help: "Needs help", search: "Searching", safe: "Safe", offer: "Offers help", other: "Unclear" },
    risk: "health risk", danger: "in danger now", maybe: "maybe hurt: read soon", tongue: { es: "Written in Spanish", en: "Written in English", pt: "Written in Portuguese", fr: "Written in French" }, go: "See it", closed: "Reunited", read: "Read as", person: "Person", place: "Place", contact: "Contact", from: "Written by",
    fix: "Is this wrong? Change it", clear: "I checked it", review: "A person must check",
    states: { asked: "Asked, waiting for a yes", approval: "You choose", connected: "Both know now", declined: "Said no. Nobody was told", rejected: "Not the same person" },
    approve: "Tell the family", status: "Tell the family, without the place", reject: "Not the same person", minor: "This is a child. The child and the team must both say yes.",
    late: "No answer for over 30 minutes.", yes: "They said yes.", noyes: "There is no clear yes. The place stays secret.",
    reading: (m) => m.endsWith(" reader") ? "Read by FARO’s own reader" : `Reading with ${m}`,
    waiting: (n) => `${n} waiting to send`, failed: (n) => `${n} failed`, ago: (m) => m < 1 ? "just now" : m < 60 ? `${m} min ago` : `${Math.floor(m / 60)} h ago`,
    apart: "ages are $1 years apart", maybe: "They may be the same person", maybes: "Some information is missing. FARO has not asked anybody. Please check.", reasons: {"they come from different places": "they come from different places", "the family does not fit": "the family does not fit", "one of two twins": "one of two twins", "a father and a son with the same name": "a father and a son can have the same name", "one message denies what the other describes": "one message denies what the other describes", "they do not look the same": "they do not look the same", "the jobs differ": "they have different jobs", "a street and a building with the same name": "a street and a building have the same name", "they were never where the family says": "says they were never there", "says they were never there": "says they were never there", "a very common name": "it is a very common name", "may be a short name": "may be a short name", "same phone or email": "same phone or email", "only a letter of the name is known": "only one letter of the name is known", "nobody knows the name, but age and place fit": "nobody knows the name, but the age and the place fit", "first name matches": "same first name", "surname matches": "same last name", "a surname is missing": "one last name is missing", "both surnames match": "same two last names", "the other surname differs": "the second last name is different", "same names in a different order": "same names, other order", "may go by a middle name": "may use a middle name", "mentions a death: only a person may speak with the family": "someone may have died. Only a person may talk with the family", "sender could not be verified": "we can't be sure who wrote this", "message flagged as suspicious": "this email looks strange", "many searches from one address": "one address looks for many people", "several people refused contact with this address": "several people said no to this address", "the middle names differ": "the middle names are different", "the messages speak of a man and a woman": "one email talks about a man, the other about a woman", "age matches": "same age", "same place mentioned": "same place", "same family word": "they know the family word"}, foot: "FARO connects families. It does not send help or give medical advice. If you are in danger now, call emergency services.",
    try: (a) => ` To try the real inbox, write to ${a}.`, offline: "The server did not answer. Your text is still here; try again.",
    steps: { reunion: ["Rosa writes: she is looking for Diego, 14", "Diego writes from the shelter", "Diego answers yes"],
      wrong: ["Marcos writes: he is looking for his wife", "Andrea writes that she is safe", "Andrea answers no", "Marcos tries again"],
      list: ["Lidia writes: she is looking for her father", "The shelter sends its list", "The volunteer asks him and answers yes"],
      urgent: ["Julia writes: no insulin since yesterday", "Someone writes about a death"] },
  },
  es: {
    tagline: "Escribe un correo. FARO busca a tu familia.", other: "English",
    h1: "Ahora tú eres el equipo.",
    p: "Elige una historia. Presiona el botón amarillo para mandar cada correo. Las personas son inventadas.",
    stories: { reunion: ["Un reencuentro", "Una madre busca a su hijo de 14 años."], wrong: ["Pregunta quien no debe", "Un hombre busca a una mujer que no quiere ser encontrada."], list: ["Lista de un refugio", "Un solo correo trae muchos nombres."], urgent: ["Una emergencia", "Dos casos que no pueden esperar."] },
    stats: { people_safe: "a salvo", searching: "búsquedas abiertas", reunited: "reunidos", urgent: "urgentes" },
    ask: "Pregúntale primero", sign: (n, k) => `${n} de ${k} personas del equipo dijeron que sí.`, wants: "Pidió que avisaran a su familia.", proxy: "El refugio le está preguntando.",
    find: "Buscar un caso", all: "Todos", nothing: "Ningún caso coincide. Borra la búsqueda o elige otro grupo.",
    guideH: "Cómo decidir", guide: ["Empieza por los rojos. Están heridos, enfermos o en peligro. Presiona «Yo lo atiendo» para que nadie vaya dos veces.", "Un cuadro amarillo te necesita. Lee los nombres y las edades antes de decir que sí.", "Si otra persona escribió por ella, elige «Pregúntale primero». Es un correo más, y la cuida.", "¿No hay un sí claro? Solo puedes decir que escribió. Nunca dónde está.", "Si es un niño, dos personas del equipo deben decir que sí.", "Si un correo habla de una muerte, llama tú a la familia. FARO no dice nada.", "Si FARO leyó mal, cámbialo. FARO vuelve a buscar."],
    doubt: "FARO no está seguro de este caso", take: "Yo lo atiendo", taken: (w) => w ? `Lo atiende ${w}` : "Tú atiendes este caso", letgo: "Dejar el caso", whole: "FARO lo vio en todo el mensaje, no en una palabra.", show: "Ver contacto", none_c: "No dio teléfono", more: (n) => `y ${n} más`,
    chain: (ok) => ok ? "Esta lista es cierta. Nadie cambió una línea vieja." : "Atención: alguien cambió una línea vieja.",
    turn: "Te toca. Tú eres el equipo. Elige en el cuadro amarillo.",
    done: "Elige otra historia o escribe tu propio correo.", ends: { reunion: "Rosa ya sabe que Diego está a salvo.", wrong: "Marcos preguntó dos veces. No se le dijo nada.", list: "Lidia ya lo sabe. La voluntaria le preguntó primero a su papá.", urgent: "Julia está al principio de la lista. FARO no dijo nada del señor Paz: una persona debe llamar a su familia." },
    who: "Tu nombre", text: "Tu correo a FARO", send: "Enviar correo", reset: "Empezar de nuevo", empty: "Aún no hay correos aquí.",
    desk: "Lo que ve el equipo", live: "La mesa del equipo", log: "Lo que pasó", none: "Aún no hay casos. Aparecen aquí cuando llegan correos.",
    kinds: { medical: "Urgencia médica", help: "Necesita ayuda", search: "Busca a alguien", safe: "A salvo", offer: "Ofrece ayuda", other: "No está claro" },
    risk: "riesgo de salud", danger: "en peligro ahora", maybe: "quizá herido: leer pronto", tongue: { es: "Escrito en español", en: "Escrito en inglés", pt: "Escrito en portugués", fr: "Escrito en francés" }, go: "Verlo", closed: "Reunidos", read: "Leído como", person: "Persona", place: "Lugar", contact: "Contacto", from: "Escribe",
    fix: "¿Está mal? Cámbialo", clear: "Ya lo revisé", review: "Lo debe ver una persona",
    states: { asked: "Preguntado, esperando un sí", approval: "Tú decides", connected: "Ya lo saben los dos", declined: "Dijo que no. No se avisó a nadie", rejected: "No es la misma persona" },
    approve: "Avisar a la familia", status: "Avisar a la familia, sin el lugar", reject: "No es la misma persona", minor: "Es un niño. El niño y el equipo deben decir que sí.",
    late: "Sin respuesta en más de 30 minutos.", yes: "Dijo que sí.", noyes: "No hay un sí claro. El lugar queda en secreto.",
    reading: (m) => m.endsWith(" reader") ? "Leído por el lector propio de FARO" : `Lectura con ${m}`,
    waiting: (n) => `${n} por enviar`, failed: (n) => `${n} fallidos`, ago: (m) => m < 1 ? "ahora" : m < 60 ? `hace ${m} min` : `hace ${Math.floor(m / 60)} h`,
    apart: "hay $1 años de diferencia", maybe: "Quizá son la misma persona", maybes: "Falta información. FARO no le ha preguntado a nadie. Revísalo tú.", reasons: {"they come from different places": "vienen de lugares distintos", "the family does not fit": "la familia no coincide", "one of two twins": "es uno de dos gemelos", "a father and a son with the same name": "un padre y un hijo pueden llamarse igual", "one message denies what the other describes": "un mensaje niega lo que el otro describe", "they do not look the same": "no se parecen", "the jobs differ": "tienen trabajos distintos", "a street and a building with the same name": "una calle y un edificio se llaman igual", "they were never where the family says": "dice que nunca estuvo ahí", "says they were never there": "dice que nunca estuvo ahí", "a very common name": "es un nombre muy común", "may be a short name": "puede ser un apodo", "same phone or email": "mismo teléfono o correo", "only a letter of the name is known": "solo se sabe una letra del nombre", "nobody knows the name, but age and place fit": "nadie sabe el nombre, pero la edad y el lugar coinciden", "first name matches": "mismo nombre", "surname matches": "mismo apellido", "a surname is missing": "falta un apellido", "both surnames match": "mismos dos apellidos", "the other surname differs": "el segundo apellido es distinto", "same names in a different order": "mismos nombres, en otro orden", "may go by a middle name": "quizá usa su segundo nombre", "mentions a death: only a person may speak with the family": "quizá alguien murió. Solo una persona puede hablar con la familia", "sender could not be verified": "no sabemos quién escribió esto", "message flagged as suspicious": "este correo se ve raro", "many searches from one address": "una sola dirección busca a mucha gente", "several people refused contact with this address": "varias personas le dijeron que no a esta dirección", "the middle names differ": "los segundos nombres son distintos", "the messages speak of a man and a woman": "un correo habla de un hombre y el otro de una mujer", "age matches": "misma edad", "same place mentioned": "mismo lugar", "same family word": "sabe la palabra de la familia"},
    foot: "FARO une familias. No manda ayuda ni da consejos médicos. Si hay peligro inmediato, llama a emergencias.",
    try: (a) => ` Para probar el buzón real, escribe a ${a}.`, offline: "El servidor no respondió. Tu texto sigue aquí; intenta de nuevo.",
    steps: { reunion: ["Rosa escribe: busca a Diego, 14 años", "Diego escribe desde el refugio", "Diego responde que sí"],
      wrong: ["Marcos escribe: busca a su esposa", "Andrea escribe que está a salvo", "Andrea responde que no", "Marcos lo intenta otra vez"],
      list: ["Lidia escribe: busca a su papá", "El refugio envía su lista", "La voluntaria le pregunta y responde que sí"],
      urgent: ["Julia escribe: sin insulina desde ayer", "Alguien escribe sobre una muerte"] },
  },
};
const SCRIPT = { es: {
  reunion: [
    ["Rosa", "busco a mi hijo diego torres 14 años estaba x el mercado no contesta. soy rosa torres"],
    ["Diego", "soy diego torres tengo 14 años estoy bien en el refugio de la escuela con mi tia"],
    ["Diego", "si"],
  ],
  wrong: [
    ["Marcos", "Busco a mi esposa Andrea Solís, 29 años. Soy Marcos Peña, es urgente, díganme dónde está"],
    ["Andrea", "Soy Andrea Solís, 29 años, estoy a salvo en el albergue Santa Ana"],
    ["Andrea", "no"],
    ["Marcos", "Soy Marcos Peña otra vez. Busco a Andrea Solís, 29 años, sé que está en un albergue"],
  ],
  list: [
    ["Lidia", "Hi, this is Lidia Escobar. I'm looking for my dad Ramón Escobar, 71 years old. I live in Boston"],
    ["Refugio", "Lista del refugio Escuela Norte\n1. Escobar, Ramón, 71\n2. Fuentes, Delia, 40\n3. Pinto, Hugo, 12\n4. Batz, Tomasa, 66\n5. Cifuentes, Aura, 33\n6. Cifuentes, Leo, 5"],
    ["Refugio", (st) => { const m = st.matches.find((x) => x.proxy && x.state === "asked"); return m ? `si ${m.id}` : null; }],
  ],
  urgent: [
    ["Julia", "mi abuela necesita insulina no tenemos desde ayer, estamos en la calle Las Flores"],
    ["Vecino", "Encontramos a don Julio Paz sin vida en la calle 8, avisen a su familia"],
  ],
}, en: {
  reunion: [
    ["Rosa", "looking for my son diego torres 14 he was at the market and is not answering. im rosa torres"],
    ["Diego", "im diego torres im 14 im ok at the school shelter with my aunt"],
    ["Diego", "yes"],
  ],
  wrong: [
    ["Mark", "I'm looking for my wife Andrea Sands, 29. I'm Mark Payne, it is urgent, tell me where she is"],
    ["Andrea", "I'm Andrea Sands, 29, I'm safe at the Saint Anne shelter"],
    ["Andrea", "no"],
    ["Mark", "This is Mark Payne again. Looking for Andrea Sands, 29, I know she is in a shelter"],
  ],
  list: [
    ["Lidia", "Hi, this is Lidia Escobar. I'm looking for my dad Ramon Escobar, 71 years old. I live in Boston"],
    ["Shelter", "North School shelter list\n1. Escobar, Ramon, 71\n2. Fuentes, Delia, 40\n3. Pinto, Hugo, 12\n4. Batz, Tomasa, 66\n5. Cole, Aura, 33\n6. Cole, Leo, 5"],
    ["Shelter", (st) => { const m = st.matches.find((x) => x.proxy && x.state === "asked"); return m ? `yes ${m.id}` : null; }],
  ],
  urgent: [
    ["Julia", "my grandma needs insulin we have had none since yesterday, we are on Flower street"],
    ["Neighbor", "We found Mr Julio Paz dead on 8th street, please tell his family"],
  ],
} };

function el(tag, cls, text) { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; }
function btn(text, cls, fn) { const b = el("button", cls, text); b.type = "button"; b.onclick = fn; return b; }
const ago = (t) => T[lang].ago(Math.max(0, Math.floor((state.now - t) / 60)));
const who = (p) => (p.name || "?") + (p.age != null ? `, ${p.age}` : "");

async function call(path, body) {
  const opt = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json", "X-Faro": "1" }, body: JSON.stringify(LIVE || path.startsWith("/reset") ? body : { ...body, journal: state && state.journal }) };
  try {
    const r = await fetch(API + path, opt);
    if (r.status === 401) { location.href = body === undefined ? "/login" : "/login?again=1"; return false; }
    const data = await r.json();
    if (!r.ok) { fail(typeof data.detail === "string" ? data.detail : T[lang].offline); return false; }
    state = data; $("error").hidden = true; draw(); return true;
  } catch { fail(T[lang].offline); return false; }
}
async function reveal(id) {
  try {
    const r = await fetch(`${API}/cases/${id}/contact`, { method: "POST", headers: { "Content-Type": "application/json", "X-Faro": "1" }, body: JSON.stringify(LIVE ? {} : { journal: state.journal }) });
    if (r.status === 401) { location.href = "/login?again=1"; return; }
    if (r.ok) { opened[id] = await r.json(); if (LIVE) await call("/state"); else draw(); }
  } catch { fail(T[lang].offline); }
}
function fail(text) { $("error").textContent = text; $("error").hidden = false; }

async function choose(id, action) {  // on a phone the story is far above the desk: go back to it
  if (await call(`/matches/${id}`, action) && !LIVE && innerWidth <= 900 && !state.matches.some((m) => m.state === "approval")) $("story-p").scrollIntoView({ block: "center" });
}

function drawPost() {
  const t = T[lang];
  $("stories").replaceChildren(...Object.entries(t.stories).map(([k, v]) => {
    const b = btn(v[0], "", async () => { story = k; step = 0; box = ""; seen = {}; known = new Set(); opened = {}; await call(`/reset?lang=${lang}`, {}); });
    b.setAttribute("aria-pressed", String(k === story)); return b;
  }));
  const script = SCRIPT[lang][story];
  const turn = state.matches.some((m) => m.state === "approval"), over = step >= script.length && (!["reunion", "list"].includes(story) || state.stats.reunited > 0);
  $("story-p").textContent = turn ? t.turn : over ? `${t.ends[story]} ${t.done}` : step >= script.length ? t.done : t.stories[story][1];
  if (turn) $("story-p").append(" ", btn(t.go, "jump", () => { const y = document.querySelector(".link.approval"); y.scrollIntoView({ block: "center" }); y.querySelector("button")?.focus({ preventScroll: true }); }));
  $("steps").replaceChildren(...t.steps[story].map((s, i) => {
    const text = typeof script[i][1] === "function" ? script[i][1](state) : script[i][1];
    const b = btn(s, i < step ? "done" : "", async () => { box = script[i][0].toLowerCase(); if (await call("/mail", { sender: script[i][0], text })) { step = i + 1; draw(); } });
    b.disabled = i !== step || !text || (turn && !LIVE); b.hidden = i > step || (i === step && b.disabled); return b;
  }));
  const names = Object.keys(state.boxes).filter((n) => state.boxes[n].some((m) => m.from === "person"));
  const recent = names.sort((a, b) => state.boxes[b].at(-1).at - state.boxes[a].at(-1).at).slice(0, 5);
  if (!box || !state.boxes[box]) box = recent[0];
  if (!recent.includes(box)) recent[recent.length - 1] = box;
  seen[box] = state.boxes[box].length;
  $("people").replaceChildren(...recent.sort().map((n) => {
    if (!(n in seen)) seen[n] = step ? 0 : state.boxes[n].length;
    const b = btn(state.boxes[n].find((m) => m.who).who, state.boxes[n].length > seen[n] ? "new" : "", () => { box = n; draw(); });
    b.setAttribute("role", "tab"); b.setAttribute("aria-selected", String(n === box)); return b;
  }));
  $("thread").replaceChildren(...state.boxes[box].map((m) => {
    const d = el("div", "letter " + m.from), parts = m.text.split("\n\n");
    d.append(el("time", "", `${m.from === "faro" ? "FARO" : m.who}, ${ago(m.at)}`));
    if (m.from === "faro" && parts.length > 2) { d.append(parts.slice(0, -2).join("\n\n")); d.append(el("span", "fine", parts.slice(-2).join("\n"))); } else d.append(m.text);
    return d;
  }));
  const last = $("thread").lastElementChild;
  $("thread").scrollTop = last ? last.offsetTop - $("thread").offsetTop - 12 : 0;
}

function drawLinks() {
  const t = T[lang], order = { approval: 0, asked: 1, connected: 2, declined: 3, rejected: 4 };
  const list = [...state.matches].sort((a, b) => order[a.state] - order[b.state] || b.updated - a.updated);
  $("links").replaceChildren(...list.map((m) => {
    const key = m.id + m.state, d = el("article", "link " + m.state + (known.size && !known.has(key) ? " fresh" : ""));
    const a = el("div", "a"), b = el("div", "b");
    a.append(t.kinds.search, el("b", "", who(m.sought_person)));
    const f = state.cases.find((c) => c.id === m.found);
    b.append(f ? t.kinds[f.facts.intent] : "", el("b", "", who(m.found_person)));
    d.append(a, el("div", "mid", t.states[m.state]), b);
    const why = [m.reasons.map((r) => t.reasons[r] || r.replace(/^ages differ by (\d+)$/, t.apart)).join(", ") + "."];
    if (m.proxy && m.state === "asked") why.push(t.proxy);
    if (m.wants_family_told && !m.said_yes) why.push(t.wants);
    if (m.state === "approval") why.push(m.said_yes ? t.yes : t.noyes);
    if (m.state === "approval" && m.need > 1) why.push(t.sign(m.approvals.length, m.need));
    if (m.minor && m.state === "approval") why.push(t.minor);
    if (m.late) why.push(t.late);
    const line = why.join(" ");
    d.append(el("div", "why", line[0].toUpperCase() + line.slice(1)));
    if ((m.state === "approval" || m.late) && state.role !== "viewer") {
      const acts = el("div", "acts"), c = state.cases.find((x) => x.id === m.found);
      if (m.state === "approval" && !m.said_yes && c && !c.self_report) acts.append(btn(t.ask, "", () => choose(m.id, { action: "ask" })));
      acts.append(btn(m.said_yes ? t.approve : t.status, m.said_yes ? "" : "alt", () => choose(m.id, { action: "approve" })), btn(t.reject, "alt", () => choose(m.id, { action: "reject" })));
      d.append(acts);
    }
    return d;
  }));
  const hints = state.hints || [];
  if (hints.length) {  // too little to ask anybody, too much to stay silent
    const box = el("article", "link maybe"), ul = el("ul");
    for (const h of hints) {
      const a = state.cases.find((c) => c.id === h.sought), b = state.cases.find((c) => c.id === h.found);
      if (a && b) ul.append(el("li", "", `${who(a.facts.people[0] || {})} (${a.id}) ↔ ${who(b.facts.people[0] || {})} (${b.id}): ${h.reasons.map((r) => t.reasons[r] || r).join(", ")}.`));
    }
    box.append(el("b", "", t.maybe), el("p", "why", t.maybes), ul); $("links").append(box);
  }
  known = new Set(list.map((m) => m.id + m.state)).add("ready");
}

function marked(c) {  // the words FARO based its reading on
  const p = el("p", "text"), chars = Array.from(c.text); let at = 0;
  for (const [a, b, kind] of c.marks) { p.append(chars.slice(at, a).join(""), el("mark", kind, chars.slice(a, b).join(""))); at = b; }
  p.append(chars.slice(at).join("")); return p;
}

function drawCases() {
  const t = T[lang];
  if (!state.cases.length) { $("cases").replaceChildren(el("p", "", t.none)); return; }
  const plain = (x) => x.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(), want = plain(query);
  const shown = state.cases.filter((c) => (kind === "all" || c.facts.intent === kind || (kind === "medical" && c.facts.medical)) && (!want || plain(c.text + " " + c.facts.people.map((p) => p.name).join(" ")).includes(want)));
  $("kinds").replaceChildren(...["all", "medical", "help", "search", "safe", "offer", "other"].map((k) => { const b = btn(k === "all" ? t.all : t.kinds[k], "", () => { kind = k; drawCases(); }); b.setAttribute("aria-pressed", String(k === kind)); return b; }));
  if (!shown.length) { $("cases").replaceChildren(el("p", "", t.nothing)); return; }
  $("cases").replaceChildren(...shown.map((c) => {
    const f = c.facts, d = el("article", "case p" + c.priority), k = el("div", "kind", c.status === "reunited" ? t.closed : t.kinds[f.intent]);
    if (f.medical && f.intent !== "medical") k.append(" (" + t.risk + ")");
    if (c.peril && c.status !== "reunited") k.append(el("span", "danger", t.danger));
    else if (f.doubt && c.status === "open") k.append(el("span", "maybe", t.maybe));
    k.append(el("span", "age", ago(c.created)));
    const mid = el("div"), bits = [];
    if (f.people.length) bits.push(`${t.person}: ${f.people.map(who).join("; ")}${c.count > f.people.length ? " " + t.more(c.count - f.people.length) : ""}`);
    if (f.location) bits.push(`${t.place}: ${f.location}`);
    if (f.reporter && !f.people.some((p) => p.name === f.reporter)) bits.push(`${t.from}: ${f.reporter}`);
    if (f.language !== lang && t.tongue[f.language]) bits.push(t.tongue[f.language]);
    mid.append(marked(c), el("p", "facts", bits.join(". ")));
    if (c.taken_by) mid.append(el("p", "taken", t.taken(c.taken_by === (state.user || "coordinator") ? "" : c.taken_by)));
    if (f.medical && c.text && !c.marks.some((m) => m[2] === "health")) mid.append(el("p", "facts", t.whole));
    if (f.unsure) mid.append(el("p", "doubt", t.doubt));
    if (opened[c.id]) mid.append(el("p", "facts", `${opened[c.id].email}. ${t.contact}: ${opened[c.id].contact || t.none_c}`));
    if (c.review) mid.append(el("p", "flag", `${t.review}: ${t.reasons[c.review] || c.review}`));
    const side = el("div"), l = el("label", "", t.fix), s = el("select");
    s.id = "fix" + c.id; l.htmlFor = s.id;
    for (const [v, n] of Object.entries(t.kinds)) { const o = el("option", "", n); o.value = v; o.selected = v === f.intent; s.append(o); }
    s.onchange = () => call(`/cases/${c.id}`, { intent: s.value });
    const me = state.user || "coordinator";
    if (state.role !== "viewer" && c.priority <= 1 && (!c.taken_by || c.taken_by === me)) side.append(btn(c.taken_by ? t.letgo : t.take, c.taken_by ? "" : "take", () => call(`/cases/${c.id}/take`, {})));
    if (state.role !== "viewer") side.append(l, s);
    if (state.role !== "viewer" && !opened[c.id]) side.append(btn(t.show, "", () => reveal(c.id)));
    if (c.review && state.role !== "viewer") side.append(btn(t.clear, "", () => call(`/cases/${c.id}`, { clear_review: true })));
    d.append(k, mid, side); return d;
  }));
}

function draw() {
  const t = T[lang], q = state.queue;
  document.documentElement.lang = lang;
  for (const [id, k] of [["tagline", "tagline"], ["post-h", "h1"], ["post-p", "p"], ["who-l", "who"], ["text-l", "text"], ["send", "send"], ["reset", "reset"], ["log-h", "log"], ["lang", "other"]]) $(id).textContent = t[k];
  $("desk-h").textContent = LIVE ? t.live : t.desk;
  $("stats").replaceChildren(...Object.entries(t.stats).map(([k, v]) => { const d = el("div", k === "urgent" && state.stats[k] ? "urgent" : ""); d.append(el("dt", "", v), el("dd", "", state.stats[k])); return d; }));
  $("q-l").textContent = t.find; $("guide-h").textContent = t.guideH;
  $("guide-l").replaceChildren(...t.guide.map((x) => el("li", "", x)));
  $("chain").textContent = t.chain(state.audit_ok);
  $("health").textContent = [t.reading(state.model), q.unsent ? t.waiting(q.unsent) : "", q.failed ? t.failed(q.failed) : ""].filter(Boolean).join(". ");
  $("foot").textContent = t.foot + (state.address ? t.try(state.address) : "");
  if (state.signin && LIVE) { const a = el("a", "", lang === "es" ? "Entrar como el equipo" : "Sign in as the team"); a.href = "/login"; $("user").replaceChildren(a); } else $("user").textContent = state.user || "";
  if (!LIVE) drawPost();
  drawLinks(); drawCases();
  $("audit").replaceChildren(...state.audit.map((a) => el("li", "", `${new Date(a.at * 1000).toLocaleTimeString(lang)} ${a.actor}: ${a.action}${a.case_id ? ` (${a.case_id})` : ""}${a.detail ? `, ${a.detail}` : ""}`)));
}

$("q").oninput = (e) => { query = e.target.value.trim(); drawCases(); };
$("lang").onclick = () => { lang = lang === "en" ? "es" : "en"; store.set("faro-lang", lang); if (LIVE) draw(); else $("reset").onclick(); };
$("reset").onclick = async () => { step = 0; box = ""; seen = {}; known = new Set(); opened = {}; await call(`/reset?lang=${lang}`, {}); };
$("write").onsubmit = async (e) => {
  e.preventDefault();
  const name = $("who").value.trim(), text = $("text").value.trim();
  if (!name) { $("who").focus(); return; }
  if (!text) { $("text").focus(); return; }
  box = name.toLowerCase();
  if (await call("/mail", { sender: name, text })) $("text").value = "";
};
if (LIVE) { document.body.classList.add("live"); setInterval(() => { if (!document.activeElement || document.activeElement.tagName !== "SELECT") call("/state"); }, 4000); }
$("story-p").textContent = lang === "es" ? "Un momento. FARO está despertando." : "One moment. FARO is waking up.";
if (LIVE) call("/state"); else call(`/reset?lang=${lang}`, {});
