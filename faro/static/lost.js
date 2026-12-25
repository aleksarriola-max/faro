// A lost child in a mall, played with the real answers of FARO. Each step sends the whole story; the server keeps nothing.
const T = {
  en: { finder: "The man with Felipe", family: "Daniela, on a borrowed phone", send: "Send", wait: "FARO is reading", off: "Notices for everyone: nothing yet", done: "Notices for everyone: empty again. They are together.",
    found: "I found a boy. His name is Felipe, he is 6. He is looking for his mom Daniela. He has a red shirt. We are at the north door.", look: "I'm looking for my son Felipe, 6. I'm Daniela.", wear: "He has a red t-shirt", more: "I'm looking for my son Felipe, 6. I'm Daniela.", join: "TOGETHER",
    team: "You are the guard. Is she his mom?", yes: "Yes. Tell her where he is", stop: "FARO is not sure. It sent this person to a guard.", bad: "FARO did not answer. Try again.", boy: "Felipe", mom: "Daniela", later: "She has not written yet." , idle: "He waits with Felipe." },
  es: { finder: "El señor que está con Felipe", family: "Daniela, con un teléfono prestado", send: "Enviar", wait: "FARO está leyendo", off: "Avisos para todos: todavía nada", done: "Avisos para todos: vacío otra vez. Ya están juntos.",
    found: "Encontré a un niño. Se llama Felipe, tiene 6 años. Busca a su mamá Daniela. Lleva una camisa roja. Estamos en la puerta norte.", look: "Busco a mi hijo Felipe, 6 años. Soy Daniela.", wear: "Lleva una playera roja", more: "Busco a mi hijo Felipe, 6 años. Soy Daniela.", join: "JUNTOS",
    team: "Tú eres el guardia. ¿Es su mamá?", yes: "Sí. Dile dónde está", stop: "FARO no está seguro. Mandó a esta persona con un guardia.", bad: "FARO no contestó. Intenta otra vez.", boy: "Felipe", mom: "Daniela", later: "Todavía no ha escrito.", idle: "Espera con Felipe." },
};
const $ = (i) => document.getElementById(i), calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const lang = () => (T[document.documentElement.lang] ? document.documentElement.lang : "en");
const el = (tag, text = "", cls = "") => { const n = document.createElement(tag); n.textContent = text; if (cls) n.className = cls; return n; };
let story = [], steps = [], busy = false, failed = false, walk = 0;

const now = () => steps[steps.length - 1];
const state = () => (now() ? now().state : "");
const turn = () => (!steps.length ? "finder" : state() === "ready" ? "team" : state() === "together" || state() === "stopped" ? "" : "family");

async function send(letter) {
  if (busy) return;
  busy = true; failed = false; draw();
  try {
    const r = await fetch(`/api/lost?lang=${lang()}`, { method: "POST", headers: { "X-Faro": "1", "Content-Type": "application/json" }, body: JSON.stringify({ letters: [...story, letter] }) });
    if (!r.ok) throw r.status;
    steps = (await r.json()).steps; story.push(letter);
  } catch { failed = true; }
  busy = false; draw();
  if (steps.length === 1 && matchMedia("(max-width:1000px)").matches) $("notice").scrollIntoView({ block: "start", behavior: calm ? "auto" : "smooth" });
}
function phone(who) {
  const w = T[lang()], box = $(who), mine = turn() === who, out = [el("h2", w[who])];
  let last = null, reply = "";
  steps.forEach((s, i) => { if (story[i].who === who) last = story[i].text; if (s.mail[who]) reply = s.mail[who]; });
  if (last) out.push(el("p", last, "said"));
  if (reply) { const g = el("div", reply, "got"); g.tabIndex = 0; out.push(g); }
  if (!last && !mine) out.push(el("p", who === "family" ? w.later : w.idle));
  if (mine) {
    const t = el("textarea"), b = el("button", busy ? w.wait : w.send, "big"), s = state();
    t.value = who === "finder" ? w.found : s === "asking" ? w.wear : s === "signed" ? w.join : w.look;
    t.maxLength = 600; t.setAttribute("aria-label", w[who]); if (t.value.length < 60) t.className = "short";
    b.type = "button"; b.disabled = busy; b.onclick = () => t.value.trim() && send({ who, text: t.value.trim() });
    out.push(t, b);
    if (failed) { const p = el("p", w.bad); p.setAttribute("role", "alert"); out.push(p); }
  }
  // On a phone screen, only the one who is writing is shown; at the end, the mother.
  const shown = mine || (turn() === "" && who === "family") || (turn() === "team" && who === "family");
  box.className = "cell" + (shown ? "" : " idle"); box.replaceChildren(...out);
}
function draw() {
  const w = T[lang()], board = now() ? now().board : [], n = $("notice"), team = $("team");
  phone("finder"); phone("family");
  n.className = board.length ? "" : "off";
  n.textContent = board.length ? board.map((b) => b.text).join(" ") : state() === "together" ? w.done : w.off;
  if (state() === "stopped") n.textContent = w.stop;
  team.replaceChildren();
  if (turn() === "team") {
    const u = el("ul"), b = el("button", busy ? w.wait : w.yes, "big");
    for (const c of now().checks) u.append(el("li", c.text, c.ok ? "" : "no"));
    b.type = "button"; b.disabled = busy; b.onclick = () => send({ who: "team" });
    team.append(el("h2", w.team), u, b);
  }
  if (["signed", "together"].includes(state()) && !walk) walk = performance.now();
  if (calm) paint(performance.now() + 1e6);
}

// The floor: shops, corridors, a crowd, and two people who cannot see each other.
const cv = $("floor"), pen = cv.getContext("2d"), X = [7, 35, 65, 93], Y = [7, 33, 59];
const way = [[93, 59], [65, 59], [65, 33], [35, 33], [35, 7], [11, 7]];  // from Daniela to Felipe
let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const crowd = Array.from({ length: 150 }, () => { const a = [Math.floor(rnd() * 4), Math.floor(rnd() * 3)]; return { a, b: a, u: rnd(), v: 0.05 + rnd() * 0.1, dx: rnd() * 5 - 2.5, dy: rnd() * 5 - 2.5 }; });
function step(p, dt) {
  p.u += p.v * dt;
  if (p.u < 1 && p.a !== p.b) return;
  p.a = p.b; p.u = 0;
  const go = [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([i, j]) => [p.a[0] + i, p.a[1] + j]).filter(([i, j]) => X[i] !== undefined && Y[j] !== undefined);
  p.b = go[Math.floor(rnd() * go.length)];
}
function along(u) {
  const len = way.slice(1).map((q, i) => Math.hypot(q[0] - way[i][0], q[1] - way[i][1])); let d = u * len.reduce((a, b) => a + b);
  for (let i = 0; i < len.length; i++) { if (d <= len[i]) { const k = d / len[i]; return [way[i][0] + (way[i + 1][0] - way[i][0]) * k, way[i][1] + (way[i + 1][1] - way[i][1]) * k]; } d -= len[i]; }
  return way[way.length - 1];
}
let before = 0, seen = true, loop = 0;
function paint(t) {
  const r = Math.min(2, devicePixelRatio), wide = cv.clientWidth, high = cv.clientHeight, w = T[lang()], dt = Math.min(0.05, (t - before) / 1000);
  before = t;
  if (cv.width !== Math.round(wide * r) || cv.height !== Math.round(high * r)) { cv.width = Math.round(wide * r); cv.height = Math.round(high * r); }
  pen.setTransform(cv.width / 100, 0, 0, cv.height / 66, 0, 0);
  pen.fillStyle = "#1c4463"; pen.fillRect(0, 0, 100, 66);
  pen.fillStyle = "#0b2436";
  for (let i = 0; i < 3; i++) for (let j = 0; j < 2; j++) { pen.fillRect(X[i] + 5, Y[j] + 5, X[i + 1] - X[i] - 10, 16); }
  pen.fillStyle = "#f5f8f8"; pen.fillRect(3, 0, 9, 1.1); pen.fillRect(88, 64.9, 9, 1.1);  // the two doors
  const sx = cv.width / 100, sy = cv.height / 66, dot = (x, y, size, color) => { pen.fillStyle = color; pen.beginPath(); pen.ellipse(x, y, size, size * sx / sy, 0, 0, 7); pen.fill(); };
  for (const p of crowd) { if (!calm) step(p, dt); const x = X[p.a[0]] + (X[p.b[0]] - X[p.a[0]]) * p.u + p.dx, y = Y[p.a[1]] + (Y[p.b[1]] - Y[p.a[1]]) * p.u + p.dy; dot(x, y, 0.75, "#7ea2b8"); }
  const u = walk ? Math.min(1, (t - walk) / 7000) : 0, e = u * u * (3 - 2 * u), m = along(e);
  if (walk) { pen.strokeStyle = "#ffc629"; pen.lineWidth = 0.7; pen.setLineDash([1.6, 1.2]); pen.beginPath(); way.forEach((q, i) => (i ? pen.lineTo(...q) : pen.moveTo(...q))); pen.stroke(); pen.setLineDash([]); }
  const pulse = calm ? 0 : Math.sin(t / 500) * 0.35;
  if (steps.length) dot(4.6, 8.5, 1.5, "#ffffff");  // the man who stays with him
  dot(8, 7, 1.5 + pulse * (steps.length ? 0 : 1), "#ffc629"); dot(m[0], m[1], 1.9 + pulse * (walk ? 0 : 1), "#ffc629");
  pen.setTransform(1, 0, 0, 1, 0, 0); pen.fillStyle = "#fff"; pen.font = `600 ${Math.max(14, wide / 34) * r}px "Atkinson Hyperlegible Next",sans-serif`;
  pen.textAlign = "left"; pen.fillText(w.boy, 14 * sx, 6.5 * sy);
  if (u < 1) { pen.textAlign = "right"; pen.fillText(w.mom, Math.min(97, m[0] + 3) * sx, (m[1] - 4) * sy); }
}
const tick = (t) => { if (!seen) { loop = 0; return; } paint(t); loop = requestAnimationFrame(tick); };
new IntersectionObserver((e) => { seen = e[0].isIntersecting && !calm; if (seen && !loop) loop = requestAnimationFrame(tick); }).observe(cv);

$("again").onclick = () => { story = []; steps = []; walk = 0; failed = false; draw(); };
addEventListener("faro-lang", () => { story = []; steps = []; walk = 0; draw(); });
draw(); paint(performance.now()); document.fonts.ready.then(() => paint(performance.now()));
