"use strict";
const LIVE = location.pathname === "/coordination";
const API = LIVE ? "/api/live" : "/api/demo";
const $ = (id) => document.getElementById(id);
const store = { get: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } } };
let lang = store.get("faro-lang") || (navigator.language.startsWith("es") ? "es" : "en");
let state = null, box = "", step = 0, seen = {}, known = new Set();

const T = {
  en: {
    tagline: "Write one email. FARO looks for your family.", other: "Español",
    h1: "Someone is looking for you. FARO asks you first.",
    p: "Play both sides of a reunion. These people are fictional and nothing leaves this page.",
    who: "Your name", text: "Your email to FARO", send: "Send email", reset: "Start over", empty: "No mail here yet.",
    desk: "Coordination desk", live: "Live coordination desk", log: "Activity record", none: "No cases yet. They appear here as emails arrive.",
    kinds: { medical: "Medical", help: "Needs help", search: "Searching", safe: "Safe", offer: "Offers help", other: "Unclear" },
    risk: "health risk", closed: "Reunited", read: "Read as", person: "Person", place: "Place", contact: "Contact", from: "Written by",
    fix: "Correct the reading", clear: "Reviewed, release it", review: "Needs review",
    states: { asked: "Asked, waiting for a yes", approval: "Needs your decision", connected: "Both told", declined: "Said no, nothing shared", rejected: "Not the same person" },
    approve: "Tell the family", status: "Tell the family, without the place", reject: "Not the same person", minor: "A minor is involved: consent and a coordinator are both required.",
    late: "No answer for over 30 minutes.", yes: "They said yes.", noyes: "There is no clear yes, so the place will not be shared.",
    reading: (m) => m === "rules" ? "Reading with basic rules, trained model not connected" : `Reading with ${m}`,
    waiting: (n) => `${n} waiting to send`, failed: (n) => `${n} failed`, ago: (m) => m < 1 ? "just now" : m < 60 ? `${m} min ago` : `${Math.floor(m / 60)} h ago`,
    reasons: {}, foot: "FARO connects people and orders cases. It does not send rescue or give medical advice. In immediate danger, call emergency services.",
    try: (a) => ` To try the real inbox, write to ${a}.`, offline: "The server did not answer. Your text is still here; try again.",
    steps: ["Rosa writes: she is looking for Diego, 14", "Diego writes from the shelter", "Diego answers yes", "A new email: no insulin since yesterday"],
  },
  es: {
    tagline: "Escribe un correo. FARO busca a tu familia.", other: "English",
    h1: "Alguien te busca. FARO te pregunta a ti primero.",
    p: "Juega los dos lados de un reencuentro. Las personas son ficticias y nada sale de esta página.",
    who: "Tu nombre", text: "Tu correo a FARO", send: "Enviar correo", reset: "Empezar de nuevo", empty: "Aún no hay correos aquí.",
    desk: "Mesa de coordinación", live: "Mesa de coordinación en vivo", log: "Registro de actividad", none: "Aún no hay casos. Aparecen aquí cuando llegan correos.",
    kinds: { medical: "Urgencia médica", help: "Necesita ayuda", search: "Busca a alguien", safe: "A salvo", offer: "Ofrece ayuda", other: "No está claro" },
    risk: "riesgo de salud", closed: "Reunidos", read: "Leído como", person: "Persona", place: "Lugar", contact: "Contacto", from: "Escribe",
    fix: "Corregir la lectura", clear: "Revisado, liberar", review: "Requiere revisión",
    states: { asked: "Preguntado, esperando un sí", approval: "Requiere tu decisión", connected: "Ambos avisados", declined: "Dijo que no, nada compartido", rejected: "No es la misma persona" },
    approve: "Avisar a la familia", status: "Avisar a la familia, sin el lugar", reject: "No es la misma persona", minor: "Hay un menor: hacen falta su consentimiento y un coordinador.",
    late: "Sin respuesta en más de 30 minutos.", yes: "Dijo que sí.", noyes: "No hay un sí claro, así que el lugar no se comparte.",
    reading: (m) => m === "rules" ? "Lectura con reglas básicas, modelo entrenado sin conectar" : `Lectura con ${m}`,
    waiting: (n) => `${n} por enviar`, failed: (n) => `${n} fallidos`, ago: (m) => m < 1 ? "ahora" : m < 60 ? `hace ${m} min` : `hace ${Math.floor(m / 60)} h`,
    reasons: { "first name matches": "nombre coincide", "surname matches": "apellido coincide", "a surname is missing": "falta un apellido", "age matches": "edad coincide", "same place mentioned": "mencionan el mismo lugar" },
    foot: "FARO conecta personas y ordena casos. No envía rescate ni da consejo médico. En peligro inmediato, llama a emergencias.",
    try: (a) => ` Para probar el buzón real, escribe a ${a}.`, offline: "El servidor no respondió. Tu texto sigue aquí; intenta de nuevo.",
    steps: ["Rosa escribe: busca a Diego, 14 años", "Diego escribe desde el refugio", "Diego responde que sí", "Correo nuevo: sin insulina desde ayer"],
  },
};
const SCRIPT = [
  ["Rosa", "busco a mi hijo diego torres 14 años estaba x el mercado no contesta. soy rosa torres"],
  ["Diego", "soy diego torres tengo 14 años estoy bien en el refugio de la escuela con mi tia"],
  ["Diego", "si"],
  ["Julia", "mi abuela necesita insulina no tenemos desde ayer, estamos en la calle Las Flores"],
];

function el(tag, cls, text) { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; }
function btn(text, cls, fn) { const b = el("button", cls, text); b.type = "button"; b.onclick = fn; return b; }
const ago = (t) => T[lang].ago(Math.max(0, Math.floor((state.now - t) / 60)));
const who = (p) => (p.name || "?") + (p.age != null ? `, ${p.age}` : "");

async function call(path, body) {
  const opt = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json", "X-Faro": "1" }, body: JSON.stringify(body) };
  try {
    const r = await fetch(API + path, opt);
    if (r.status === 401) { location.href = "/login"; return false; }
    const data = await r.json();
    if (!r.ok) { fail(typeof data.detail === "string" ? data.detail : T[lang].offline); return false; }
    state = data; $("error").hidden = true; draw(); return true;
  } catch { fail(T[lang].offline); return false; }
}
function fail(text) { $("error").textContent = text; $("error").hidden = false; }

function drawPost() {
  const t = T[lang];
  $("steps").replaceChildren(...t.steps.map((s, i) => {
    const b = btn(s, i < step ? "done" : "", async () => { box = SCRIPT[i][0].toLowerCase(); if (await call("/mail", { sender: SCRIPT[i][0], text: SCRIPT[i][1] })) { step = Math.max(step, i + 1); draw(); } });
    b.disabled = i !== step; b.hidden = i > step; return b;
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
    if (m.state === "approval") why.push(m.said_yes ? t.yes : t.noyes);
    if (m.minor && m.state === "approval") why.push(t.minor);
    if (m.late) why.push(t.late);
    const line = why.join(" ");
    d.append(el("div", "why", line[0].toUpperCase() + line.slice(1)));
    if (m.state === "approval" || m.late) {
      const acts = el("div", "acts");
      acts.append(btn(m.said_yes ? t.approve : t.status, "", () => call(`/matches/${m.id}`, { action: "approve" })), btn(t.reject, "alt", () => call(`/matches/${m.id}`, { action: "reject" })));
      d.append(acts);
    }
    return d;
  }));
  known = new Set(list.map((m) => m.id + m.state)).add("ready");
}

function drawCases() {
  const t = T[lang];
  if (!state.cases.length) { $("cases").replaceChildren(el("p", "", t.none)); return; }
  $("cases").replaceChildren(...state.cases.map((c) => {
    const f = c.facts, d = el("article", "case p" + c.priority), k = el("div", "kind", c.status === "reunited" ? t.closed : t.kinds[f.intent]);
    if (f.medical && f.intent !== "medical") k.append(" (" + t.risk + ")");
    k.append(el("span", "age", ago(c.created)));
    const mid = el("div"), bits = [];
    if (f.people.length) bits.push(`${t.person}: ${f.people.map(who).join("; ")}`);
    if (f.location) bits.push(`${t.place}: ${f.location}`);
    if (f.contact) bits.push(`${t.contact}: ${f.contact}`);
    if (f.reporter && !f.people.some((p) => p.name === f.reporter)) bits.push(`${t.from}: ${f.reporter}`);
    mid.append(el("p", "", c.text), el("p", "facts", bits.join(". ")));
    if (c.review) mid.append(el("p", "flag", `${t.review}: ${c.review}`));
    const side = el("div"), l = el("label", "", t.fix), s = el("select");
    s.id = "fix" + c.id; l.htmlFor = s.id;
    for (const [v, n] of Object.entries(t.kinds)) { const o = el("option", "", n); o.value = v; o.selected = v === f.intent; s.append(o); }
    s.onchange = () => call(`/cases/${c.id}`, { intent: s.value });
    side.append(l, s);
    if (c.review) side.append(btn(t.clear, "", () => call(`/cases/${c.id}`, { clear_review: true })));
    d.append(k, mid, side); return d;
  }));
}

function draw() {
  const t = T[lang], q = state.queue;
  document.documentElement.lang = lang;
  for (const [id, k] of [["tagline", "tagline"], ["post-h", "h1"], ["post-p", "p"], ["who-l", "who"], ["text-l", "text"], ["send", "send"], ["reset", "reset"], ["log-h", "log"], ["lang", "other"]]) $(id).textContent = t[k];
  $("desk-h").textContent = LIVE ? t.live : t.desk;
  $("health").textContent = [t.reading(state.model), q.unsent ? t.waiting(q.unsent) : "", q.failed ? t.failed(q.failed) : ""].filter(Boolean).join(". ");
  $("foot").textContent = t.foot + (state.address ? t.try(state.address) : "");
  $("user").textContent = state.user || "";
  if (!LIVE) drawPost();
  drawLinks(); drawCases();
  $("audit").replaceChildren(...state.audit.map((a) => el("li", "", `${new Date(a.at * 1000).toLocaleTimeString(lang)} ${a.actor}: ${a.action}${a.case_id ? ` (${a.case_id})` : ""}${a.detail ? `, ${a.detail}` : ""}`)));
}

$("lang").onclick = () => { lang = lang === "en" ? "es" : "en"; store.set("faro-lang", lang); draw(); };
$("reset").onclick = async () => { step = 0; box = ""; seen = {}; known = new Set(); await call("/reset", {}); };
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
