"use strict";
const LIVE = location.pathname === "/coordination";
const API = LIVE ? "/api/live" : "/api/demo";
const $ = (id) => document.getElementById(id);
const store = { get: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } } };
let lang = store.get("faro-lang") || (navigator.language.startsWith("es") ? "es" : "en");
let state = null, box = "", step = 0, story = "reunion", seen = {}, known = new Set(), opened = {}, kind = "all", query = "";

const T = {
  en: {
    tagline: "Write one email. FARO looks for your family.", other: "Español",
    h1: "Someone is looking for you. FARO asks you first.",
    p: "Pick a story and send its emails, or write your own. These people are fictional and nothing leaves this page.",
    stories: { reunion: ["A reunion", "A mother looks for her 14-year-old son."], wrong: ["The wrong person asks", "A man looks for a woman who does not want to be found."], list: ["A shelter list", "One email brings many names."], urgent: ["An emergency", "Two cases that must not wait."] },
    stats: { people_safe: "reported safe", searching: "searches open", reunited: "reunited", urgent: "urgent" },
    ask: "Have them asked first", sign: (n, k) => `${n} of ${k} coordinators signed.`, wants: "They asked FARO to tell their family.", proxy: "Asked through the shelter.",
    find: "Find a case", all: "All", nothing: "No case matches. Clear the search or pick another group.",
    guideH: "How to decide", guide: ["Start with the red cases. FARO puts any health risk first, even when it is not sure. Press “I have it” so nobody goes twice.", "A yellow band needs you. Read both names, ages and the reasons before you sign.", "If someone else reported the person, choose “Have them asked first”. It costs one email and protects them.", "Without a clear yes you can only share that the person wrote, never where they are.", "For a minor, two different coordinators sign.", "If a message mentions a death, call the family yourself. FARO will not say a word.", "If the reading is wrong, correct it. FARO looks for matches again at once."],
    doubt: "FARO is not sure about this one", take: "I have it", taken: (w) => w ? `Taken by ${w}` : "You have this case", letgo: "Let it go", whole: "FARO read this risk from the whole message, not from one word.", show: "Show contact", none_c: "No phone given", more: (n) => `and ${n} more`,
    chain: (ok) => ok ? "The record is intact: no past line was changed." : "Warning: a past line of this record was changed.",
    turn: "Your turn: decide as the coordinator, in the yellow band.",
    done: "Story finished. Pick another one, or write your own email.",
    who: "Your name", text: "Your email to FARO", send: "Send email", reset: "Start over", empty: "No mail here yet.",
    desk: "Coordination desk", live: "Live coordination desk", log: "Activity record", none: "No cases yet. They appear here as emails arrive.",
    kinds: { medical: "Medical", help: "Needs help", search: "Searching", safe: "Safe", offer: "Offers help", other: "Unclear" },
    risk: "health risk", danger: "in danger now", closed: "Reunited", read: "Read as", person: "Person", place: "Place", contact: "Contact", from: "Written by",
    fix: "Correct the reading", clear: "Reviewed, release it", review: "Needs review",
    states: { asked: "Asked, waiting for a yes", approval: "Needs your decision", connected: "Both told", declined: "Said no, nothing shared", rejected: "Not the same person" },
    approve: "Tell the family", status: "Tell the family, without the place", reject: "Not the same person", minor: "A minor is involved: consent and a coordinator are both required.",
    late: "No answer for over 30 minutes.", yes: "They said yes.", noyes: "There is no clear yes, so the place will not be shared.",
    reading: (m) => m.endsWith(" reader") ? "FARO’s own reader, Adaption model not connected" : `Reading with ${m}`,
    waiting: (n) => `${n} waiting to send`, failed: (n) => `${n} failed`, ago: (m) => m < 1 ? "just now" : m < 60 ? `${m} min ago` : `${Math.floor(m / 60)} h ago`,
    reasons: {}, foot: "FARO connects people and orders cases. It does not send rescue or give medical advice. In immediate danger, call emergency services.",
    try: (a) => ` To try the real inbox, write to ${a}.`, offline: "The server did not answer. Your text is still here; try again.",
    steps: { reunion: ["Rosa writes: she is looking for Diego, 14", "Diego writes from the shelter", "Diego answers yes"],
      wrong: ["Marcos writes: he is looking for his wife", "Andrea writes that she is safe", "Andrea answers no", "Marcos tries again"],
      list: ["Lidia writes: she is looking for her father", "The shelter sends its list", "The volunteer asks him and answers yes"],
      urgent: ["Julia writes: no insulin since yesterday", "Someone writes about a death"] },
  },
  es: {
    tagline: "Escribe un correo. FARO busca a tu familia.", other: "English",
    h1: "Alguien te busca. FARO te pregunta a ti primero.",
    p: "Elige una historia y envía sus correos, o escribe el tuyo. Las personas son ficticias y nada sale de esta página.",
    stories: { reunion: ["Un reencuentro", "Una madre busca a su hijo de 14 años."], wrong: ["Pregunta quien no debe", "Un hombre busca a una mujer que no quiere ser encontrada."], list: ["Lista de un refugio", "Un solo correo trae muchos nombres."], urgent: ["Una emergencia", "Dos casos que no pueden esperar."] },
    stats: { people_safe: "a salvo", searching: "búsquedas abiertas", reunited: "reunidos", urgent: "urgentes" },
    ask: "Que le pregunten primero", sign: (n, k) => `Firmaron ${n} de ${k} coordinadores.`, wants: "Pidió que avisaran a su familia.", proxy: "Preguntado a través del refugio.",
    find: "Buscar un caso", all: "Todos", nothing: "Ningún caso coincide. Borra la búsqueda o elige otro grupo.",
    guideH: "Cómo decidir", guide: ["Empieza por los casos rojos. FARO pone primero cualquier riesgo de salud, aunque tenga dudas. Presiona «Yo lo atiendo» para que nadie vaya dos veces.", "Una franja amarilla te necesita. Lee los nombres, las edades y las razones antes de firmar.", "Si otra persona reportó el caso, elige «Que le pregunten primero». Cuesta un correo y la protege.", "Sin un sí claro solo puedes contar que la persona escribió, nunca dónde está.", "Con un menor firman dos coordinadores distintos.", "Si un mensaje menciona una muerte, llama tú a la familia. FARO no dirá nada.", "Si la lectura está mal, corrígela. FARO vuelve a buscar coincidencias al instante."],
    doubt: "FARO no está seguro de este caso", take: "Yo lo atiendo", taken: (w) => w ? `Lo atiende ${w}` : "Tú atiendes este caso", letgo: "Dejar el caso", whole: "FARO dedujo este riesgo del mensaje completo, no de una palabra.", show: "Ver contacto", none_c: "No dio teléfono", more: (n) => `y ${n} más`,
    chain: (ok) => ok ? "El registro está intacto: nadie cambió una línea pasada." : "Atención: se cambió una línea pasada de este registro.",
    turn: "Te toca: decide como coordinador, en la franja amarilla.",
    done: "Historia terminada. Elige otra o escribe tu propio correo.",
    who: "Tu nombre", text: "Tu correo a FARO", send: "Enviar correo", reset: "Empezar de nuevo", empty: "Aún no hay correos aquí.",
    desk: "Mesa de coordinación", live: "Mesa de coordinación en vivo", log: "Registro de actividad", none: "Aún no hay casos. Aparecen aquí cuando llegan correos.",
    kinds: { medical: "Urgencia médica", help: "Necesita ayuda", search: "Busca a alguien", safe: "A salvo", offer: "Ofrece ayuda", other: "No está claro" },
    risk: "riesgo de salud", danger: "en peligro ahora", closed: "Reunidos", read: "Leído como", person: "Persona", place: "Lugar", contact: "Contacto", from: "Escribe",
    fix: "Corregir la lectura", clear: "Revisado, liberar", review: "Requiere revisión",
    states: { asked: "Preguntado, esperando un sí", approval: "Requiere tu decisión", connected: "Ambos avisados", declined: "Dijo que no, nada compartido", rejected: "No es la misma persona" },
    approve: "Avisar a la familia", status: "Avisar a la familia, sin el lugar", reject: "No es la misma persona", minor: "Hay un menor: hacen falta su consentimiento y un coordinador.",
    late: "Sin respuesta en más de 30 minutos.", yes: "Dijo que sí.", noyes: "No hay un sí claro, así que el lugar no se comparte.",
    reading: (m) => m.endsWith(" reader") ? "Lector propio de FARO, modelo de Adaption sin conectar" : `Lectura con ${m}`,
    waiting: (n) => `${n} por enviar`, failed: (n) => `${n} fallidos`, ago: (m) => m < 1 ? "ahora" : m < 60 ? `hace ${m} min` : `hace ${Math.floor(m / 60)} h`,
    reasons: { "first name matches": "nombre coincide", "surname matches": "apellido coincide", "a surname is missing": "falta un apellido", "both surnames match": "ambos apellidos coinciden", "the other surname differs": "el otro apellido difiere", "same names in a different order": "mismos nombres en otro orden", "may go by a middle name": "quizá usa su segundo nombre", "mentions a death: only a person may speak with the family": "menciona una muerte, solo una persona puede hablar con la familia", "sender could not be verified": "no se pudo verificar quién escribe", "message flagged as suspicious": "mensaje marcado como sospechoso", "many searches from one address": "muchas búsquedas desde una misma dirección", "several people refused contact with this address": "varias personas rechazaron el contacto con esta dirección", "the middle names differ": "los segundos nombres difieren", "the messages speak of a man and a woman": "un mensaje habla de un hombre y el otro de una mujer", "age matches": "edad coincide", "same place mentioned": "mencionan el mismo lugar" },
    foot: "FARO conecta personas y ordena casos. No envía rescate ni da consejo médico. En peligro inmediato, llama a emergencias.",
    try: (a) => ` Para probar el buzón real, escribe a ${a}.`, offline: "El servidor no respondió. Tu texto sigue aquí; intenta de nuevo.",
    steps: { reunion: ["Rosa escribe: busca a Diego, 14 años", "Diego escribe desde el refugio", "Diego responde que sí"],
      wrong: ["Marcos escribe: busca a su esposa", "Andrea escribe que está a salvo", "Andrea responde que no", "Marcos lo intenta otra vez"],
      list: ["Lidia escribe: busca a su papá", "El refugio envía su lista", "La voluntaria le pregunta y responde que sí"],
      urgent: ["Julia escribe: sin insulina desde ayer", "Alguien escribe sobre una muerte"] },
  },
};
const SCRIPT = {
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
};

function el(tag, cls, text) { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; }
function btn(text, cls, fn) { const b = el("button", cls, text); b.type = "button"; b.onclick = fn; return b; }
const ago = (t) => T[lang].ago(Math.max(0, Math.floor((state.now - t) / 60)));
const who = (p) => (p.name || "?") + (p.age != null ? `, ${p.age}` : "");

async function call(path, body) {
  const opt = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json", "X-Faro": "1" }, body: JSON.stringify(LIVE || path === "/reset" ? body : { ...body, journal: state && state.journal }) };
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

function drawPost() {
  const t = T[lang];
  $("stories").replaceChildren(...Object.entries(t.stories).map(([k, v]) => {
    const b = btn(v[0], "", async () => { story = k; step = 0; box = ""; seen = {}; known = new Set(); opened = {}; await call("/reset", {}); });
    b.setAttribute("aria-pressed", String(k === story)); return b;
  }));
  const script = SCRIPT[story];
  $("story-p").textContent = state.matches.some((m) => m.state === "approval") ? t.turn : step >= script.length ? t.done : t.stories[story][1];
  $("steps").replaceChildren(...t.steps[story].map((s, i) => {
    const text = typeof script[i][1] === "function" ? script[i][1](state) : script[i][1];
    const b = btn(s, i < step ? "done" : "", async () => { box = script[i][0].toLowerCase(); if (await call("/mail", { sender: script[i][0], text })) { step = i + 1; draw(); } });
    b.disabled = i !== step || !text; b.hidden = i > step; return b;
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
    const why = [m.reasons.map((r) => t.reasons[r] || r).join(", ") + "."];
    if (m.proxy && m.state !== "approval") why.push(t.proxy);
    if (m.wants_family_told && !m.said_yes) why.push(t.wants);
    if (m.state === "approval") why.push(m.said_yes ? t.yes : t.noyes);
    if (m.state === "approval" && m.need > 1) why.push(t.sign(m.approvals.length, m.need));
    if (m.minor && m.state === "approval") why.push(t.minor);
    if (m.late) why.push(t.late);
    const line = why.join(" ");
    d.append(el("div", "why", line[0].toUpperCase() + line.slice(1)));
    if ((m.state === "approval" || m.late) && state.role !== "viewer") {
      const acts = el("div", "acts"), c = state.cases.find((x) => x.id === m.found);
      if (m.state === "approval" && !m.said_yes && c && !c.self_report) acts.append(btn(t.ask, "", () => call(`/matches/${m.id}`, { action: "ask" })));
      acts.append(btn(m.said_yes ? t.approve : t.status, m.said_yes ? "" : "alt", () => call(`/matches/${m.id}`, { action: "approve" })), btn(t.reject, "alt", () => call(`/matches/${m.id}`, { action: "reject" })));
      d.append(acts);
    }
    return d;
  }));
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
    k.append(el("span", "age", ago(c.created)));
    const mid = el("div"), bits = [];
    if (f.people.length) bits.push(`${t.person}: ${f.people.map(who).join("; ")}${c.count > f.people.length ? " " + t.more(c.count - f.people.length) : ""}`);
    if (f.location) bits.push(`${t.place}: ${f.location}`);
    if (f.reporter && !f.people.some((p) => p.name === f.reporter)) bits.push(`${t.from}: ${f.reporter}`);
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
  $("user").textContent = state.user || "";
  if (!LIVE) drawPost();
  drawLinks(); drawCases();
  $("audit").replaceChildren(...state.audit.map((a) => el("li", "", `${new Date(a.at * 1000).toLocaleTimeString(lang)} ${a.actor}: ${a.action}${a.case_id ? ` (${a.case_id})` : ""}${a.detail ? `, ${a.detail}` : ""}`)));
}

$("q").oninput = (e) => { query = e.target.value.trim(); drawCases(); };
$("lang").onclick = () => { lang = lang === "en" ? "es" : "en"; store.set("faro-lang", lang); draw(); };
$("reset").onclick = async () => { step = 0; box = ""; seen = {}; known = new Set(); opened = {}; await call("/reset", {}); };
$("write").onsubmit = async (e) => {
  e.preventDefault();
  const name = $("who").value.trim(), text = $("text").value.trim();
  if (!name) { $("who").focus(); return; }
  if (!text) { $("text").focus(); return; }
  box = name.toLowerCase();
  if (await call("/mail", { sender: name, text })) $("text").value = "";
};
if (LIVE) { document.body.classList.add("live"); setInterval(() => { if (!document.activeElement || document.activeElement.tagName !== "SELECT") call("/state"); }, 4000); }
call("/state");
