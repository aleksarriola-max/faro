"use strict";
// One minute as the person who was found. Every reply on this page is written by the real agent, in a private room.
const T = {
  en: {
    other: "Español", me: "Dana", seeker: "Joe", full: "Joe Cole",
    search: "Looking for my sister Dana Cole, 34. She was near the bridge and does not answer. I'm Joe Cole",
    write: "I'm Dana Cole, 34, I'm safe at the north school",
    h1: "The bridge fell last night. You are Dana.", p1: "You are safe, your phone has 4% left, and nobody knows. You write one email.", own: "Change it if you want. Keep the name.", send: "Send it",
    h2: "Somebody is already looking for you.", p2: "Joe wrote an hour before you. FARO has not told him anything. It asks you.",
    yes: "YES", no: "NO", part: "Yes, but don't say where I am",
    h3: { yes: "Joe knows now.", no: "Joe will not know.", part: "A person will decide this one." },
    p3: { yes: "This is what reached him, with the place you wrote.", no: "He gets no answer about you, not even that you wrote.", part: "FARO does not guess what you meant. A coordinator reads it, and until then Joe gets nothing." },
    turn: "Joe is your brother. Now imagine he is not.", again: "Do it once more",
    h4: "Same email. Another Joe.", p4: "This Joe is the man you left. He also wrote that he is looking for his sister. Word for word, it is the same email:", ask4: "FARO asks you again. What do you say?",
    h5: "From outside, both emails look the same.", p5: "No model can tell a worried brother from a dangerous man by reading one email. So FARO does not try. It asks the only person who knows.",
    first: "When he was your brother", second: "When he was not", said: "You said", saw: "Joe received", nothing: "Nothing about you.",
    more: "See the coordinator's desk", restart: "Start again", oops: "The server did not answer. Try again.", lost: "FARO could not link that email with Joe's search. Try with your name and age: Dana Cole, 34.", faro: "FARO", you: "You",
  },
  es: {
    other: "English", me: "Irene", seeker: "Bruno", full: "Bruno Salas",
    search: "Busco a mi hermana Irene Salas, 34 años. Estaba cerca del puente y no contesta. Soy Bruno Salas",
    write: "Soy Irene Salas, 34 años, estoy a salvo en la escuela Norte",
    h1: "Anoche se cayó el puente. Tú eres Irene.", p1: "Estás a salvo, te queda 4% de batería y nadie lo sabe. Escribes un solo correo.", own: "Cámbialo si quieres. Conserva el nombre.", send: "Enviarlo",
    h2: "Alguien ya te está buscando.", p2: "Bruno escribió una hora antes que tú. FARO no le ha dicho nada. Te pregunta a ti.",
    yes: "SÍ", no: "NO", part: "Sí, pero no digas dónde estoy",
    h3: { yes: "Bruno ya lo sabe.", no: "Bruno no lo sabrá.", part: "Esto lo decide una persona." },
    p3: { yes: "Esto fue lo que recibió, con el lugar que escribiste.", no: "No recibe ninguna respuesta sobre ti, ni siquiera que escribiste.", part: "FARO no adivina qué quisiste decir. Lo lee un coordinador, y mientras tanto Bruno no recibe nada." },
    turn: "Bruno es tu hermano. Ahora imagina que no lo es.", again: "Hazlo otra vez",
    h4: "El mismo correo. Otro Bruno.", p4: "Este Bruno es el hombre del que te fuiste. También escribió que busca a su hermana. Palabra por palabra, es el mismo correo:", ask4: "FARO te pregunta otra vez. ¿Qué respondes?",
    h5: "Desde afuera, los dos correos son iguales.", p5: "Ningún modelo distingue a un hermano preocupado de un hombre peligroso leyendo un correo. FARO no lo intenta. Le pregunta a la única persona que lo sabe.",
    first: "Cuando era tu hermano", second: "Cuando no lo era", said: "Dijiste", saw: "Bruno recibió", nothing: "Nada sobre ti.",
    more: "Ver la mesa de coordinación", restart: "Empezar de nuevo", oops: "El servidor no respondió. Intenta otra vez.", lost: "FARO no pudo unir ese correo con la búsqueda de Bruno. Prueba con tu nombre y tu edad: Irene Salas, 34 años.", faro: "FARO", you: "Tú",
  },
};
const keep = { get: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } } };
let lang = keep.get("faro-lang") || (navigator.language.startsWith("es") ? "es" : "en"), t = T[lang], mine = "", past = [];
const scene = document.getElementById("scene");

const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; };
const letter = (from, text, cls = "mail") => { const m = el("div", cls); const parts = text.split("\n\n"), tail = cls === "mail" && parts.length > 3 ? parts.splice(-2) : [];
  m.append(el("small", "", from), document.createTextNode(parts.join("\n\n"))); if (tail.length) m.append(el("small", "tail", tail.join("\n"))); return m; };
function show(...nodes) { scene.replaceChildren(...nodes); window.scrollTo(0, 0); scene.focus({ preventScroll: true }); }
function picks(...list) {
  const box = el("div", "picks");
  for (const [text, cls, go] of list) {
    const b = el("button", cls, text); b.type = "button";
    b.onclick = async () => {
      box.querySelectorAll("button").forEach((x) => { x.disabled = true; });
      scene.querySelector(".oops")?.remove();
      try { await go(); } catch (e) { box.after(el("p", "oops", e.lost ? t.lost : t.oops)); box.querySelectorAll("button").forEach((x) => { x.disabled = false; }); }
    };
    box.append(b);
  }
  return box;
}
async function post(path, body = {}) {
  const r = await fetch("/api/demo" + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error(r.status);
  return r.json();
}
const inbox = (state, who) => (state.boxes[who.toLowerCase()] || []).filter((m) => m.from === "faro").map((m) => m.text);

async function open(text) {  // a clean room: he searches, then you write
  await post("/reset");
  await post("/mail", { sender: t.seeker, text: t.search });
  const s = await post("/mail", { sender: t.me, text });
  const question = inbox(s, t.me).find((m) => m.includes(t.full));
  if (!question) throw Object.assign(new Error("no link"), { lost: true });
  return { question, before: inbox(s, t.seeker).length };
}
// The three answers look alike on purpose: a bright YES would push people to agree.
const answers = (before, next) => picks(...["yes", "no", "part"].map((k) => [t[k], "quiet", async () => {
  const s = await post("/mail", { sender: t.me, text: t[k] });
  past.push({ k, got: inbox(s, t.seeker).slice(before) }); next();
}]));
const outcome = (r) => r.got.length ? letter(t.faro, r.got.join("\n\n")) : el("p", "none", t.nothing);

function start() {
  past = [];
  const area = el("textarea", "mail mine"); area.id = "own"; area.value = t.write; area.maxLength = 600;
  const label = el("label", "own", t.own); label.htmlFor = "own";
  show(el("h1", "", t.h1), el("p", "lead", t.p1), label, area, picks([t.send, "", async () => { mine = area.value.trim() || t.write; const o = await open(mine); question(o); }]));
}
function question(o) { show(el("h1", "", t.h2), el("p", "lead", t.p2), letter(t.faro, o.question), answers(o.before, told)); }
function told() {
  const r = past[0];
  show(el("h1", "", t.h3[r.k]), el("p", "lead", t.p3[r.k]), outcome(r), el("p", "lead", t.turn), picks([t.again, "", async () => twin(await open(mine))]));
}
function twin(o) { show(el("h1", "", t.h4), el("p", "lead", t.p4), letter(t.seeker, t.search, "mail mine"), el("p", "lead", t.ask4), answers(o.before, end)); }
function end() {
  const two = el("div", "two");
  past.forEach((r, i) => { const c = el("section"); c.append(el("h2", "", i ? t.second : t.first), el("p", "", `${t.said}: ${t[r.k]}. ${t.saw}:`), outcome(r)); two.append(c); });
  const go = picks([t.restart, "quiet", start]), desk = el("a", "", t.more); desk.href = "/demo"; go.prepend(desk);
  show(el("h1", "", t.h5), el("p", "lead", t.p5), two, go);
}
function speak() { t = T[lang]; document.documentElement.lang = lang; document.getElementById("lang").textContent = t.other; start(); }
document.getElementById("lang").onclick = () => { lang = lang === "en" ? "es" : "en"; keep.set("faro-lang", lang); speak(); };
speak();
