"use strict";
// One minute as the person who was found. Every reply on this page is written by the real agent, in a private room.
const T = {
  en: {
    me: "Dana", seeker: "Joe", full: "Joe Cole",
    search: "Looking for my sister Dana Cole, 34. She was near the bridge and does not answer. I'm Joe Cole",
    write: "I'm Dana Cole, 34, I'm safe at the north school",
    h1: "Nobody knows you are alive. Write one email.", p1: "The bridge fell last night. You are Dana. You are safe, and your phone has 4% left.", own: "Your email", send: "Send it", sending: "Sending",
    h2: "Someone is looking for you. Will you open?", p2: "Joe wrote an hour ago. FARO has told him nothing. The shutters stay closed until you choose.", hint: "Choose, or drag the shutters", reply: "Send my answer",
    yes: "YES", no: "NO", part: "Yes, but don't say where I am",
    h3: { yes: "Joe sees your light.", no: "Joe sees a dark window.", part: "Joe sees nothing yet." },
    p3: { yes: "This is the email that reached him.", no: "He is not told anything, not even that you wrote.", part: "FARO does not guess what you meant. A person on the team reads it first." },
    turn: "Joe is your brother. Now imagine he is not.", again: "Do it again",
    h4: "Same email. Another Joe.", p4: "This Joe is the man you left. He wrote it word for word. Will you open?",
    h5: "Only you know which Joe is outside.", p5: "A computer can’t tell if a brother or a dangerous man wrote the email. So FARO asks the person who knows.",
    first: "When he was your brother", second: "When he was not", said: "You said", saw: "Joe received", nothing: "Nothing about you.", to: "To", his: "Joe’s phone", yours: "Your phone", quiet: "Sound: on", loud: "Sound: off", street: { yes: "A street at night. A man with a lantern looks up at an open window with someone in it.", no: "The same street and the same man. The window is shut and dark.", part: "The same street. The shutters are almost closed." }, room: "Your room at night. Through the window, a lighthouse and a town without power.",
    more: "See what the team sees", restart: "Start again", oops: "No signal. Your words are still here. Press again.", lost: "FARO could not link that email with Joe's search. Try with your name and age: Dana Cole, 34.", faro: "FARO", you: "You",
  },
  es: {
    me: "Irene", seeker: "Bruno", full: "Bruno Salas",
    search: "Busco a mi hermana Irene Salas, 34 años. Estaba cerca del puente y no contesta. Soy Bruno Salas",
    write: "Soy Irene Salas, 34 años, estoy a salvo en la escuela Norte",
    h1: "Nadie sabe que estás viva. Escribe un correo.", p1: "Anoche se cayó el puente. Eres Irene. Estás a salvo y te queda 4% de batería.", own: "Tu correo", send: "Enviarlo", sending: "Enviando",
    h2: "Alguien te busca. ¿Le abres?", p2: "Bruno escribió hace una hora. FARO no le ha dicho nada. Las persianas siguen cerradas hasta que elijas.", hint: "Elige, o arrastra las persianas", reply: "Enviar mi respuesta",
    yes: "SÍ", no: "NO", part: "Sí, pero no digas dónde estoy",
    h3: { yes: "Bruno ve tu luz.", no: "Bruno ve una ventana oscura.", part: "Bruno todavía no ve nada." },
    p3: { yes: "Este es el correo que le llegó.", no: "No se le dice nada, ni siquiera que escribiste.", part: "FARO no adivina qué quisiste decir. Primero lo lee una persona del equipo." },
    turn: "Bruno es tu hermano. Ahora imagina que no lo es.", again: "Hazlo otra vez",
    h4: "El mismo correo. Otro Bruno.", p4: "Este Bruno es el hombre del que te fuiste. Lo escribió palabra por palabra. ¿Le abres?",
    h5: "Solo tú sabes cuál Bruno está afuera.", p5: "Una computadora no sabe si escribe un hermano o un hombre peligroso. Por eso FARO le pregunta a quien lo sabe.",
    first: "Cuando era tu hermano", second: "Cuando no lo era", said: "Dijiste", saw: "Bruno recibió", nothing: "Nada sobre ti.", to: "Para", his: "El teléfono de Bruno", yours: "Tu teléfono", quiet: "Sonido: sí", loud: "Sonido: no", street: { yes: "Una calle de noche. Un hombre con una lámpara mira una ventana abierta con alguien dentro.", no: "La misma calle y el mismo hombre. La ventana está cerrada y oscura.", part: "La misma calle. Las persianas están casi cerradas." }, room: "Tu cuarto de noche. Por la ventana, un faro y un pueblo sin luz.",
    more: "Ver lo que ve el equipo", restart: "Empezar de nuevo", oops: "No hay señal. Tus palabras siguen aquí. Presiona otra vez.", lost: "FARO no pudo unir ese correo con la búsqueda de Bruno. Prueba con tu nombre y tu edad: Irene Salas, 34 años.", faro: "FARO", you: "Tú",
  },
  pt: {
    me: "Marina", seeker: "Rafael", full: "Rafael Costa",
    search: "Procuro minha irmã Marina Costa, 34 anos. Ela estava perto da ponte e não atende. Sou Rafael Costa",
    write: "Sou Marina Costa, 34 anos, estou a salvo na escola Norte",
    h1: "Ninguém sabe que você está viva. Escreva um e-mail.", p1: "A ponte caiu ontem à noite. Você é Marina. Está a salvo e tem 4% de bateria.", own: "Seu e-mail", send: "Enviar", sending: "Enviando",
    h2: "Alguém procura você. Você abre?", p2: "Rafael escreveu há uma hora. O FARO não disse nada a ele. As janelas ficam fechadas até você escolher.", hint: "Escolha, ou arraste as janelas", reply: "Enviar minha resposta",
    yes: "SIM", no: "NÃO", part: "Sim, mas não diga onde estou",
    h3: { yes: "Rafael vê a sua luz.", no: "Rafael vê uma janela escura.", part: "Rafael ainda não vê nada." },
    p3: { yes: "Este é o e-mail que chegou para ele.", no: "Nada é dito a ele. Nem que você escreveu.", part: "O FARO não adivinha o que você quis dizer. Uma pessoa da equipe lê primeiro." },
    turn: "Rafael é seu irmão. Agora imagine que não é.", again: "Fazer de novo",
    h4: "O mesmo e-mail. Outro Rafael.", p4: "Este Rafael é o homem que você deixou. Ele escreveu palavra por palavra. Você abre?",
    h5: "Só você sabe qual Rafael está lá fora.", p5: "Um computador não sabe se quem escreve é um irmão ou um homem perigoso. Por isso o FARO pergunta a quem sabe.",
    first: "Quando era seu irmão", second: "Quando não era", said: "Você disse", saw: "Rafael recebeu", nothing: "Nada sobre você.", to: "Para", his: "O telefone de Rafael", yours: "Seu telefone", quiet: "Som: sim", loud: "Som: não",
    street: { yes: "Uma rua à noite. Um homem com uma lanterna olha para uma janela aberta com alguém dentro.", no: "A mesma rua e o mesmo homem. A janela está fechada e escura.", part: "A mesma rua. As janelas estão quase fechadas." }, room: "Seu quarto à noite. Pela janela, um farol e uma cidade sem luz.",
    more: "Ver o que a equipe vê", restart: "Começar de novo", oops: "Sem sinal. Suas palavras continuam aqui. Aperte de novo.", lost: "O FARO não ligou esse e-mail à busca de Rafael. Tente com seu nome e idade: Marina Costa, 34 anos.", faro: "FARO", you: "Você",
  },
  fr: {
    me: "Claire", seeker: "Paul", full: "Paul Moreau",
    search: "Je cherche ma sœur Claire Moreau, 34 ans. Elle était près du pont et ne répond pas. Je suis Paul Moreau",
    write: "Je suis Claire Moreau, 34 ans, je suis en sécurité à l'école Nord",
    h1: "Vous êtes en vie. Dites-le par email.", p1: "Le pont est tombé hier. Vous êtes Claire. Personne ne sait que vous allez bien.", own: "Votre email", send: "Envoyer", sending: "Envoi",
    h2: "Quelqu'un vous cherche. Vous ouvrez ?", p2: "Paul a écrit il y a une heure. FARO ne lui a rien dit. Les volets restent fermés jusqu'à votre choix.", hint: "Choisissez, ou tirez les volets", reply: "Envoyer ma réponse",
    yes: "OUI", no: "NON", part: "Oui, mais pas où je suis",
    h3: { yes: "Paul voit votre lumière.", no: "Paul voit une fenêtre noire.", part: "Paul ne voit encore rien." },
    p3: { yes: "Voici l'email qu'il a reçu.", no: "On ne lui dit rien. Même pas que vous avez écrit.", part: "FARO ne devine pas ce que vous voulez dire. Une personne de l'équipe lit d'abord." },
    turn: "Paul est votre frère. Imaginez maintenant que non.", again: "Recommencer",
    h4: "Le même email. Un autre Paul.", p4: "Ce Paul est l'homme que vous avez quitté. Il a écrit mot pour mot la même chose. Vous ouvrez ?",
    h5: "Vous seule savez quel Paul est dehors.", p5: "Un ordinateur ne sait pas si c'est un frère ou un homme dangereux qui écrit. Alors FARO demande à la personne qui le sait.",
    first: "Quand c'était votre frère", second: "Quand ce n'était pas lui", said: "Vous avez dit", saw: "Paul a reçu", nothing: "Rien sur vous.", to: "À", his: "Le téléphone de Paul", yours: "Votre téléphone", quiet: "Son : oui", loud: "Son : non",
    street: { yes: "Une rue la nuit. Un homme avec une lanterne regarde une fenêtre ouverte avec quelqu'un dedans.", no: "La même rue et le même homme. La fenêtre est fermée et noire.", part: "La même rue. Les volets sont presque fermés." }, room: "Votre chambre la nuit. Par la fenêtre, un phare et une ville sans lumière.",
    more: "Voir ce que voit l'équipe", restart: "Recommencer au début", oops: "Pas de réseau. Vos mots sont encore là. Appuyez encore.", lost: "FARO n'a pas relié cet email à la recherche de Paul. Essayez avec votre nom et votre âge : Claire Moreau, 34 ans.", faro: "FARO", you: "Vous",
  },
};
const keep = { get: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } } };
let t = T.en, mine = "", past = [], choice = null, step = "", busy = false;
const room = document.getElementById("room"), say = document.getElementById("say"), phone = document.getElementById("phone"), view = document.getElementById("view"), pen = view.getContext("2d");
const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; };

// ---- the pictures: aNN the beam arrives, sNN the shutters from closed to open, and the street from outside
const calm = matchMedia("(prefers-reduced-motion: reduce)"), LAST = 11, SHUT = { no: 0, part: 2, yes: LAST };
const pics = {};
let tall = null, shown = { pic: "a00" }, from = null, fade = 1, shutter = 0, moving = 0;
const src = (n) => (/^[as]\d/.test(n) ? `/art/${tall ? "tall" : "wide"}-${n}.webp` : `/art/${n}.webp`);
function pic(n) {
  const u = src(n);
  if (!pics[u]) { const im = pics[u] = new Image(); im.decoding = "async"; im.ready = new Promise((ok) => { im.onload = () => { im.ok = true; ok(); draw(); }; im.onerror = ok; }); im.src = u; }
  return pics[u];
}
const all = (l, n) => Array.from({ length: n }, (_, i) => l + String(i).padStart(2, "0"));
const weak = () => { const c = navigator.connection || {}; return c.saveData || /2g|3g/.test(c.effectiveType || ""); };
const soon = (n, ms = 900) => Promise.race([pic(n).ready, new Promise((ok) => setTimeout(ok, ms))]);  // a late picture never makes anyone wait
async function loadRest() {  // the pictures that tell the story first, then the ones that only make it smooth
  await pic("a00").ready;
  await new Promise((ok) => setTimeout(ok, 1300)); await line;  // words travel before pictures
  await Promise.all(["s00", "street-yes", "street-no", "s11", "s02", "street-part"].map((n) => pic(n).ready));
  if (!weak()) { await Promise.all(all("a", 14).map((n) => pic(n).ready)); all("s", 12).forEach(pic); }
}
function place(im) {  // which part of the picture is kept when the screen has another shape
  const w = view.width, h = view.height, street = shown.pic.startsWith("street");
  if (tall) { const s = street ? Math.max(w / 390 * 650, h * 0.62) / im.height : w / im.width; return [(w - im.width * s) * (street ? 0.475 : 0.5), 0, im.width * s, im.height * s]; }
  const s = Math.max(w / im.width, h / im.height); return [(w - im.width * s) * (street ? 1 : 0.3), (h - im.height * s) * 0.75, im.width * s, im.height * s];
}
function paint(n, alpha) {
  const im = pic(n); if (!im.ok) return;
  const [x, y, w, h] = place(im); pen.globalAlpha = alpha; pen.drawImage(im, x, y, w, h);
  if (y + h < view.height) pen.drawImage(im, 0, im.height - 3, im.width, 2, x, y + h - 1, w, view.height - y - h + 1);
}
function draw() {
  const r = Math.min(2, devicePixelRatio), w = Math.round(room.clientWidth * r), h = Math.round(room.clientHeight * r), was = tall;
  tall = w / h < 0.85 || innerWidth <= 760;
  if (was !== tall) loadRest();
  if (view.width !== w || view.height !== h) { view.width = w; view.height = h; }
  if (from && fade < 1) paint(from, 1);
  if (drift > 0 && shown.pic === "a00" && !from) { const a = Math.floor(drift), n = "a" + String(a + 1).padStart(2, "0"); paint("a" + String(a).padStart(2, "0"), 1); paint(n, drift - a); } else paint(shown.pic, from ? fade : 1);
  if (alive && !from && !shown.pic.startsWith("street")) glow();
}
// While nobody touches anything the room breathes: the beam goes slowly over the town, the lantern flickers, stars and windows shimmer.
let drift = 0, alive = 0, last = 0;
const SKY = [[.139, .372], [.163, .399], [.322, .371], [.331, .383], [.403, .379], [.46, .43], [.492, .374], [.25, .41], [.205, .43], [.52, .39]];
function glow() {
  const im = pic("a00"); if (!im.ok) return;
  const [x, y, w, h] = place(im), at = tall ? [0.18, 0.575] : [0.1395, 0.848], s = alive / 1000, f = 0.55 + 0.17 * Math.sin(s * 7.3) + 0.12 * Math.sin(s * 12.7 + 1) + 0.10 * Math.sin(s * 3.1), R = h * (tall ? 0.10 : 0.21);
  pen.globalCompositeOperation = "lighter"; pen.globalAlpha = Math.max(0, f);
  const cx = x + w * at[0], cy = y + h * at[1], g = pen.createRadialGradient(cx, cy, 0, cx, cy, R); g.addColorStop(0, "rgba(255,190,90,.75)"); g.addColorStop(0.10, "rgba(255,160,60,.38)"); g.addColorStop(0.4, "rgba(230,120,40,.12)"); g.addColorStop(1, "rgba(200,90,20,0)");
  pen.fillStyle = g; pen.fillRect(cx - R, cy - R, 2 * R, 2 * R);
  if (shown.pic === "a00") for (const [i, [a, b]] of SKY.entries()) {
    const u = tall ? 0.13 + (a - 0.11) * 1.72 : a, v = tall ? 0.31 + (b - 0.36) * 0.7 : b, k = Math.max(0, Math.sin(s * (0.7 + (i % 4) * 0.35) + i * 2)); pen.globalAlpha = k * k * 0.9; pen.fillStyle = "#dcecff"; const d = Math.max(1.5, h * 0.0022); pen.beginPath(); pen.arc(x + w * u, y + h * v, d, 0, 7); pen.fill();
  }
  pen.globalCompositeOperation = "source-over"; pen.globalAlpha = 1;
}
function breathe(now) {
  requestAnimationFrame(breathe);
  if (calm.matches) { if (alive) { alive = drift = 0; draw(); } return; }
  if (now - last < 32 || document.hidden || !onScreen) return;
  alive += Math.min(80, now - last); last = now;
  if (shown.pic === "a00" && !busy && all("a", 7).every((n) => pics[src(n)]?.ok)) drift = 5.99 * (0.5 - 0.5 * Math.cos((idle += 33) / 2600));
  if (!from) draw();
}
let onScreen = true, idle = 0;
new IntersectionObserver((e) => { onScreen = e[0].isIntersecting; }).observe(room);
function run(ms, each) {
  if (calm.matches) { each(1); draw(); return Promise.resolve(); }
  const id = ++moving, t0 = performance.now();
  return new Promise((done) => { const f = (now) => { if (id !== moving) return done(); const u = Math.min(1, (now - t0) / ms); each(u); draw(); u < 1 ? requestAnimationFrame(f) : done(); }; requestAnimationFrame(f); });
}
const ease = (u) => u * u * (3 - 2 * u);
async function cut(n, ms = 700) { if (room.getBoundingClientRect().top < -20) room.scrollIntoView(); await soon(n); from = shown.pic; shown = { pic: n }; fade = 0; view.setAttribute("aria-label", n.startsWith("street") ? t.street[n.slice(7)] : t.room); await run(ms, (u) => { fade = ease(u); }); from = null; fade = 1; draw(); }
const swing = (v) => { shutter = v; from = null; shown = { pic: "s" + String(Math.round(v)).padStart(2, "0") }; };
async function shutters(to) { const a = shutter; if (a === to) { swing(to); draw(); return; } creak(Math.abs(to - a) / LAST); await run(160 + 70 * Math.abs(to - a), (u) => swing(a + (to - a) * ease(u))); if (to === 0) thud(); }

// ---- small sounds, only after a touch, and the header can turn them off
let ear = null, sound = keep.get("faro-sound") !== "off";
function noise(ms, freq, q, level, sweep = 1) {
  if (!sound) return;
  try {
    ear = ear || new AudioContext(); const n = Math.ceil(ear.sampleRate * ms / 1000), b = ear.createBuffer(1, n, ear.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1);
    const s = ear.createBufferSource(), f = ear.createBiquadFilter(), g = ear.createGain(), at = ear.currentTime; s.buffer = b; f.type = "bandpass"; f.Q.value = q;
    f.frequency.setValueAtTime(freq, at); f.frequency.exponentialRampToValueAtTime(freq * sweep, at + ms / 1000);
    g.gain.setValueAtTime(0.0001, at); g.gain.exponentialRampToValueAtTime(level, at + ms / 4000); g.gain.exponentialRampToValueAtTime(0.0001, at + ms / 1000);
    s.connect(f).connect(g).connect(ear.destination); s.start();
  } catch { /* no audio here */ }
}
const creak = (much) => noise(180 + 500 * much, 420, 14, 0.18, 1.7), thud = () => { noise(150, 110, 1.2, 0.5, 0.6); }, swell = () => noise(2200, 180, 0.8, 0.10, 2.6);

// ---- the agent: a private room on the server, with the same code that answers real mail
let journal = null;  // our own copy of this visit: if the server slept, it rebuilds the room from it
// With a bad signal it tries again by itself. An email is never counted twice: the server starts from our copy, which does not have it yet.
async function send(path, options, tries = 3) {
  try { return await fetch("/api/demo" + path, { ...options, signal: AbortSignal.timeout(20000) }); } catch (e) {
    if (!tries) throw e;
    await new Promise((ok) => setTimeout(ok, 1000 * (4 - tries))); return send(path, options, tries - 1);
  }
}
async function post(path, body = {}) {
  const r = await send(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(path === "/reset" ? body : { ...body, journal }) });
  if (!r.ok) throw new Error(r.status);
  const s = await r.json(); journal = s.journal; return s;
}
const inbox = (state, who) => (state.boxes[who.toLowerCase()] || []).filter((m) => m.from === "faro").map((m) => m.text);
let ready = null, line = Promise.resolve();
function prepare() {  // his email is already there before you write yours
  const words = t, p = line.then(async () => { await post("/reset"); await post("/mail", { sender: words.seeker, text: words.search }); });
  line = p.catch(() => {});  // one at a time, also when the language changes in the middle
  p.catch(() => { if (ready === p) ready = null; }); return p;
}
async function open(text) {  // a clean room: he searches, then you write
  await (ready || prepare()); ready = null;
  const s = await post("/mail", { sender: t.me, text });
  const question = inbox(s, t.me).find((m) => m.includes(t.full));
  if (!question) throw Object.assign(new Error("no link"), { lost: true });
  return { question, before: inbox(s, t.seeker).length };
}

// ---- what is written on the wall and on the phone
const words = (h, p) => { say.replaceChildren(el(step === "write" ? "h1" : "h2", "", h), el("p", "", p)); };
const lead = () => { const h = say.firstElementChild; h.tabIndex = -1; h.focus({ preventScroll: true }); };  // keyboard and screen reader follow the story, and no answer is chosen for them
function screen(who, battery, ...nodes) {
  const bar = el("div", "bar"); bar.append(el("span", "", who), el("span", battery < 10 ? "low" : "", battery + "%"));
  const body = el("div", "body"); body.append(...nodes.filter(Boolean)); phone.replaceChildren(bar, body); body.scrollTop = 0;
}
const mail = (who, text, small) => { const m = el("div", "mail"); m.append(el("small", "", who), ...text.split("\n\n").map((x) => el("p", "", x))); m.tabIndex = 0; if (small) m.append(el("small", "tail", small)); return m; };
const lines = () => [{ en: "If YES", es: "Con SÍ", pt: "Com SIM", fr: "Avec OUI" }[Object.keys(T).find((k) => T[k] === t)]];
const faroMail = (text, keepFirst = 3) => { const parts = text.split("\n\n"), tail = parts.length > keepFirst ? parts.splice(-2).join("\n") : ""; return mail(t.faro, parts.join("\n\n"), tail); };
function action(text, go, cls = "send") {
  const b = el("button", cls, text); b.type = "button";
  b.onclick = async () => {
    if (busy) return; busy = true; b.disabled = true; phone.querySelector(".oops")?.remove();
    try { await go(); } catch (e) { b.before(el("p", "oops", e.lost ? t.lost : t.oops)); b.disabled = false; } finally { busy = false; }
  };
  return b;
}
function start() {
  step = "write"; ready = null; clearTimeout(start.later); start.later = setTimeout(() => { if (step === "write" && !busy) ready = prepare(); }, 1200); past = []; choice = null; shutter = 0; moving++; from = null; shown = { pic: "a00" }; room.classList.remove("over"); view.classList.remove("grab"); draw();
  view.setAttribute("aria-label", t.room); words(t.h1, t.p1);
  const area = el("textarea"); area.id = "own"; area.value = t.write; area.maxLength = 600; area.rows = 4;
  const label = el("label", "", `${t.to}: ${t.faro}`); label.htmlFor = "own"; area.setAttribute("aria-label", t.own);
  screen(t.yours, 4, label, area, action(t.send, async () => {
    mine = area.value.trim() || t.write;
    const b = phone.querySelector(".send"), answer = open(mine); b.textContent = t.sending; answer.catch(() => { b.textContent = t.send; });
    if (shown.pic === "a00") { swell(); const d = drift; if (pic("a13").ok) await run(1900, (u) => { from = null; shown = { pic: "a" + String(Math.round(d + ease(u) * (13 - d))).padStart(2, "0") }; }); drift = idle = 0; }
    let o; try { o = await answer; } catch (e) { shown = { pic: "a00" }; draw(); throw e; }
    await ask(o, false);
  }));
}
async function ask(o, twin) {
  step = twin ? "twin" : "ask"; choice = null; shutter = 0;
  words(twin ? t.h4 : t.h2, twin ? t.p4 : t.p2);
  const list = el("div", "choices"); list.setAttribute("role", "radiogroup"); list.setAttribute("aria-label", twin ? t.h4 : t.h2);
  const send = action(t.reply, async () => {
    const k = choice, s = await post("/mail", { sender: t.me, text: t[k] });
    past.push({ k, got: inbox(s, t.seeker).slice(o.before) }); view.classList.remove("grab");
    await (twin ? end() : told());
  });
  send.disabled = true;
  // What each answer shares is the agent's own sentence, moved from its email to the button it belongs to.
  const parts = o.question.split("\n\n"), i = parts.findIndex((x) => x.includes("\n") && x.startsWith(lines()[0])), means = {};
  if (i > 0) { const [yes, no] = parts[i].split("\n"); means.yes = yes; means.no = no; parts.splice(i, 1); }
  // The three answers look alike on purpose: a bright YES would push people to agree.
  for (const k of ["yes", "part", "no"]) {
    const l = el("label"), r = el("input"); r.type = "radio"; r.name = "answer"; r.value = k;
    r.onchange = () => { choice = k; send.disabled = false; if (k === "no" && shutter === 0) thud(); shutters(SHUT[k]); };
    const b = el("span", "", t[k]); if (means[k]) b.append(el("small", "", means[k])); l.append(r, b); list.append(l);
  }
  screen(t.yours, twin ? 2 : 3, twin ? mail(t.seeker, t.search) : faroMail(parts.join("\n\n"), 2), el("small", "hint", t.hint), list, send);
  busy = false; await cut("s00"); if (!twin) thud(); view.classList.add("grab"); lead();
}
const outcome = (r) => (r.got.length ? faroMail(r.got.join("\n\n")) : el("p", "none", t.nothing));
async function told() {
  const r = past[0]; step = "told"; words(t.h3[r.k], t.p3[r.k]);
  screen(t.his, 71, outcome(r), el("p", "turn", t.turn), action(t.again, async () => ask(await open(mine), true)));
  busy = false; await cut("street-" + r.k, 1100); lead();
}
async function end() {
  step = "end"; const r = past[1]; words(t.h3[r.k], t.p3[r.k]); phone.replaceChildren(); await cut("street-" + r.k, 1100); await new Promise((ok) => setTimeout(ok, calm.matches ? 0 : 1300));
  words(t.h5, t.p5); room.classList.add("over");
  const two = el("div", "two");
  past.forEach((x, i) => {
    const f = el("figure"), im = el("img"), c = el("figcaption"); im.src = `/art/street-${x.k}.webp`; im.alt = t.street[x.k];
    c.append(el("b", "", i ? t.second : t.first), el("span", "", `${t.said}: ${t[x.k]}.`), outcome(x)); f.append(im, c); two.append(f);
  });
  const go = el("div", "go"), desk = el("a", "send", t.more); desk.href = "/demo"; go.append(desk, action(t.restart, async () => { start(); room.scrollIntoView(); }, "plain"));
  phone.replaceChildren(two, go); room.scrollIntoView(); draw(); lead();
}

// ---- the shutters are the answer: drag them
let grip = null;
view.addEventListener("pointerdown", (e) => { if (busy || !["ask", "twin"].includes(step)) return; moving++; grip = { x: e.clientX, y: e.clientY, at: shutter, on: false }; });
addEventListener("pointermove", (e) => {
  if (!grip) return; const dx = Math.abs(e.clientX - grip.x), dir = e.clientX - grip.x;
  if (!grip.on && dx < 6) return; if (!grip.on) { grip.on = true; const r = room.getBoundingClientRect(); grip.side = grip.x - r.left < r.width * (tall ? 0.5 : 0.325) ? -1 : 1; creak(0.6); }
  swing(Math.max(0, Math.min(LAST, grip.at + dir * grip.side / (room.clientWidth * (tall ? 0.35 : 0.2)) * LAST))); draw();
});
const drop = () => { if (!grip) return; const g = grip; grip = null; if (!g.on) return; const k = shutter < 1 ? "no" : shutter < 6 ? "part" : "yes", r = phone.querySelector(`input[value=${k}]`); if (r) { r.checked = true; r.onchange(); } };
addEventListener("pointerup", drop); addEventListener("pointercancel", drop);

const bell = document.getElementById("sound");
const label = () => { bell.textContent = sound ? t.quiet : t.loud; bell.setAttribute("aria-pressed", String(sound)); };
bell.onclick = () => { sound = !sound; keep.set("faro-sound", sound ? "on" : "off"); label(); if (sound) thud(); };
addEventListener("faro-lang", (e) => { t = T[e.detail]; label(); start(); });
new ResizeObserver(draw).observe(room);
requestAnimationFrame(breathe);
