// A lost child in a mall, played with the real answers of FARO. Each step sends the whole story; the server keeps nothing.
const T = {
  en: { finder: "The man with Felipe", family: "Daniela, on a borrowed phone", post: "Post it", send: "Send", wait: "FARO is reading",
    found: "I found a boy. His name is Felipe, he is 6. He is looking for his mom Daniela. He has a red shirt. We are at the north door.", look: "I'm looking for my son Felipe, 6. I'm Daniela.", wear: "He has a red t-shirt", coming: "I'm coming. I have a green dress.", join: "TOGETHER", joined: "We are together",
    you: "What you wrote", feed: "What everyone sees", kept: "FARO keeps this secret:", search: "Search: Felipe, boy, mall", near: "Near you", all: "The whole city", none: "No posts with those words. Post that you are looking.", mine: "This is my family", saw: "I saw this person", iam: "Post that I'm looking", back: "Back to the posts", fresh: "now", ago: "$1 min ago", here: "Central Mall", end: "They are together. FARO took the post down.", waits: "He waits with Felipe.", sample: "This post is only an example. Look for Felipe.",
    team: "You are the guard. Is she his mom?", yes: "Yes. Tell her where he is", stop: "FARO is not sure. It sent this person to a guard.", bad: "FARO did not answer. Try again.", boy: "Felipe", mom: "Daniela" },
  es: { finder: "El señor que está con Felipe", family: "Daniela, con un teléfono prestado", post: "Publicar", send: "Enviar", wait: "FARO está leyendo",
    found: "Encontré a un niño. Se llama Felipe, tiene 6 años. Busca a su mamá Daniela. Lleva una camisa roja. Estamos en la puerta norte.", look: "Busco a mi hijo Felipe, 6 años. Soy Daniela.", wear: "Lleva una playera roja", coming: "Ya voy. Llevo un vestido verde.", join: "JUNTOS", joined: "Ya estamos juntos",
    you: "Lo que escribiste", feed: "Lo que todos ven", kept: "FARO guarda en secreto:", search: "Busca: Felipe, niño, mall", near: "Cerca de ti", all: "Toda la ciudad", none: "No hay nada con esas palabras. Publica que lo buscas.", mine: "Es mi familia", saw: "Vi a esta persona", iam: "Publicar que lo busco", back: "Volver a las publicaciones", fresh: "ahora", ago: "hace $1 min", here: "Mall Central", end: "Ya están juntos. FARO quitó la publicación.", waits: "Espera con Felipe.", sample: "Esta publicación es solo un ejemplo. Busca a Felipe.",
    team: "Tú eres el guardia. ¿Es su mamá?", yes: "Sí. Dile dónde está", stop: "FARO no está seguro. Mandó a esta persona con un guardia.", bad: "FARO no contestó. Intenta otra vez.", boy: "Felipe", mom: "Daniela" },
};
// Made-up posts around the story: [found or lost, near, minutes, English, Spanish, place in English, place in Spanish]
const POSTS = [
  ["lost", 1, 4, "The family is looking for Lucia, 9 years old.", "Su familia busca a Lucía, 9 años.", "Central Mall", "Mall Central"],
  ["found", 1, 7, "A girl about 4 years old. Someone is there too. We don't know the name yet.", "Una niña de unos 4 años. Alguien está ahí también. Aún no sabemos su nombre.", "Lake Park", "Parque del Lago"],
  ["lost", 1, 15, "The family is looking for Ernest, 78 years old. He forgets the way home.", "Su familia busca a Ernesto, 78 años. Se le olvida el camino a casa.", "Main Street", "Calle Mayor"],
  ["found", 0, 21, "A man about 80 years old. He does not remember his house. Someone is there too.", "Un señor de unos 80 años. No recuerda su casa. Alguien está ahí también.", "Train station", "Estación del tren"],
  ["lost", 0, 38, "The family is looking for Nico, 5 years old.", "Su familia busca a Nico, 5 años.", "South Beach", "Playa Sur"],
];
const $ = (i) => document.getElementById(i), calm = matchMedia("(prefers-reduced-motion: reduce)").matches, small = matchMedia("(max-width:1000px)");
const lang = () => (T[document.documentElement.lang] ? document.documentElement.lang : "en");
const el = (tag, text = "", cls = "") => { const n = document.createElement(tag); n.textContent = text; if (cls) n.className = cls; return n; };
const button = (text, go, cls = "big") => { const b = el("button", text, cls); b.type = "button"; b.disabled = busy; b.onclick = go; return b; };
const plain = (t) => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
let story = [], steps = [], busy = false, failed = false, walk = 0, words = "", near = true, open = false, hint = "", drafts = {};

const now = () => steps[steps.length - 1], state = () => (now() ? now().state : ""), wrote = (who) => story.some((m) => m.who === who);

async function send(letter) {
  if (busy) return;
  busy = true; failed = false; hint = ""; draw();
  try {
    const r = await fetch(`/api/lost?lang=${lang()}`, { method: "POST", headers: { "X-Faro": "1", "Content-Type": "application/json" }, body: JSON.stringify({ letters: [...story, letter] }) });
    if (!r.ok) throw r.status;
    steps = (await r.json()).steps; story.push(letter); drafts = {};
  } catch { failed = true; }
  busy = false; draw();
  if (small.matches && letter.who === "finder") $("family").scrollIntoView({ block: "start", behavior: calm ? "auto" : "smooth" });
  if (small.matches && state() === "ready" && letter.who === "family") $("team").scrollIntoView({ block: "center", behavior: calm ? "auto" : "smooth" });
  if (small.matches && letter.who === "team") $("floor").scrollIntoView({ block: "start", behavior: calm ? "auto" : "smooth" });
}
function write(who, key, value, label, more) {
  const w = T[lang()], t = el("textarea"), out = [t, button(busy ? w.wait : label, () => t.value.trim() && send({ who, text: t.value.trim() }))];
  t.value = drafts[key] ?? value; t.maxLength = 600; t.setAttribute("aria-label", w[who]); t.oninput = () => { drafts[key] = t.value; };
  if (value.length < 60) t.className = "short";
  if (more) out.push(more);
  if (failed) { const p = el("p", w.bad); p.setAttribute("role", "alert"); out.push(p); }
  return out;
}
function last(who) {
  let said = "", got = "";
  steps.forEach((s, i) => { if (story[i].who === who) said = story[i].text; if (s.mail[who]) got = s.mail[who]; });
  return [said, got];
}
function card(p, w, act) {
  const c = el("article", "", `post ${p.kind}`);
  c.append(el("p", p.text), el("small", `${p.place}, ${p.min ? w.ago.replace("$1", p.min) : w.fresh}`));
  if (act) c.append(act);
  return c;
}
const posts = (w) => [
  ...(now() ? now().board.map((b) => ({ ...b, near: 1, min: 0, place: w.here, real: true })) : []),
  ...POSTS.map(([kind, n, min, en, es, pe, ps]) => ({ kind, near: n, min, text: lang() === "es" ? es : en, place: lang() === "es" ? ps : pe })),
];
function finder(w) {
  if (!wrote("finder")) return write("finder", "found", w.found, w.post);
  const [, got] = last("finder"), mine = now().board.find((b) => b.kind === "found"), g = el("div", got, "got"), out = [];
  if (mine) {
    out.push(el("h3", w.feed), card({ ...mine, place: w.here, min: 0 }, w));
    if (now().kept.length) out.push(el("h3", w.kept), el("p", now().kept.join(", "), "secret"));
  }
  g.tabIndex = 0; out.push(g);
  return out;
}
function talk(w) {
  const [said, got] = last("family"), s = state(), out = [button(w.back, () => { open = false; draw(); }, "link")];
  if (said) out.push(el("p", said, "said"));
  if (got) { const g = el("div", got, "got"); g.tabIndex = 0; out.push(g); }
  if (s === "asking" && wrote("family")) out.push(...write("family", "wear", w.wear, w.send));
  else if (s === "signed") out.push(...(story.some((m, i) => m.who === "family" && steps[i].state === "signed") ? [button(w.joined, () => send({ who: "family", text: w.join }))] : write("family", "coming", w.coming, w.send)));
  else if (!wrote("family")) out.push(...write("family", "look", w.look, w.send));
  return out;
}
function feed(w) {
  const box = el("input"), chips = el("div", "", "chips"), list = el("div", "", "list");
  box.type = "search"; box.id = "find"; box.placeholder = w.search; box.value = words; box.setAttribute("aria-label", w.search);
  const fill = () => {
    const want = plain(words).split(/\s+/).filter(Boolean), all = posts(w).filter((p) => (!near || p.near) && want.every((x) => plain(`${p.text} ${p.place}`).includes(x)));
    list.replaceChildren(...all.map((p) => card(p, w, button(p.kind === "found" ? w.mine : w.saw, () => { if (p.real && p.kind === "found") { open = true; hint = ""; } else hint = w.sample; draw(); }, "act"))));
    if (!all.length) list.append(el("p", w.none));
  };
  box.oninput = () => { words = box.value; fill(); };
  for (const [on, text] of [[true, w.near], [false, w.all]]) { const b = button(text, () => { near = on; draw(); }, ""); b.setAttribute("aria-pressed", String(near === on)); chips.append(b); }
  fill();
  const out = [box, chips];
  if (hint) { const p = el("p", hint, "hint"); p.setAttribute("role", "status"); out.push(p); }
  if (state() === "together") out.push(el("p", w.end, "hint"));
  out.push(list);
  if (!wrote("family")) out.push(button(w.iam, () => { open = true; draw(); }, "link"));
  return out;
}
function draw() {
  const w = T[lang()], team = $("team"), s = state(), at = document.activeElement && document.activeElement.id;
  if (["ready", "signed", "stopped"].includes(s)) open = true;
  $("finder").replaceChildren(el("h2", w.finder), ...finder(w));
  $("family").replaceChildren(el("h2", w.family), ...(open ? talk(w) : feed(w)));
  if (s === "stopped") $("family").append(el("p", w.stop, "hint"));
  team.replaceChildren();
  if (s === "ready") {
    const u = el("ul");
    for (const c of now().checks) u.append(el("li", c.text, c.ok ? "" : "no"));
    team.append(el("h2", w.team), u, button(busy ? w.wait : w.yes, () => send({ who: "team" })));
  }
  if (at === "find" && $("find")) $("find").focus();
  if (["signed", "together"].includes(s) && !walk) walk = performance.now();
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
  if (wrote("finder")) dot(4.6, 8.5, 1.5, "#ffffff");  // the man who stays with him
  dot(8, 7, 1.5 + pulse * (steps.length ? 0 : 1), "#ffc629"); dot(m[0], m[1], 1.9 + pulse * (walk ? 0 : 1), "#ffc629");
  pen.setTransform(1, 0, 0, 1, 0, 0); pen.fillStyle = "#fff"; pen.font = `600 ${Math.max(14, wide / 34) * r}px "Atkinson Hyperlegible Next",sans-serif`;
  pen.textAlign = "left"; pen.fillText(w.boy, 14 * sx, 6.5 * sy);
  if (u < 1) { pen.textAlign = "right"; pen.fillText(w.mom, Math.min(97, m[0] + 3) * sx, (m[1] - 4) * sy); }
}
const tick = (t) => { if (!seen) { loop = 0; return; } paint(t); loop = requestAnimationFrame(tick); };
new IntersectionObserver((e) => { seen = e[0].isIntersecting && !calm; if (seen && !loop) loop = requestAnimationFrame(tick); }).observe(cv);

const reset = () => { story = []; steps = []; walk = 0; failed = false; open = false; words = ""; hint = ""; near = true; drafts = {}; draw(); };
$("again").onclick = reset; addEventListener("faro-lang", reset);
draw(); paint(performance.now()); document.fonts.ready.then(() => paint(performance.now()));
