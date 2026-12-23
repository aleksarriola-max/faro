"use strict";
// Two moving parts of the page: the first night of a whole town, and the family word.
const LIVE = {
  en: {
    play: "Play", stop: "Pause", again: "Play again", next: "Read a story", close: "Close", time: "Time of the night", wrote: "{n} wrote", faro: "FARO answered", other: "Read what {n} wrote",
    safe: "safe", search: "looking for someone", danger: "need help", shut: "said no", found: "families with news",
    word: "{a} knew the family word. {a} got the news at once.", yes: "{b} said yes. Now {a} knows.", child: "{b} is a child. The team said yes too. Now {a} knows.",
    no: "{b} said no. {a} was told nothing.", part: "{b} said: don’t say where I am. {a} knows {b} is alive, and nothing more.", ask: "{a} is looking for {b}. FARO asks {b} first.", help: "{n} is in danger. The team sees it first.",
    begin: "The power is out. The first emails are coming in.", end: "The sun is up. Most of the lights are on.", short: "Use 4 letters or more.", light: "A lighthouse at night. It flashes: {s}.", s: "short", l: "long", line: "Write FARO’s address here",
  },
  es: {
    play: "Ver", stop: "Pausa", again: "Ver otra vez", next: "Leer una historia", close: "Cerrar", time: "Hora de la noche", wrote: "{n} escribió", faro: "FARO contestó", other: "Leer lo que escribió {n}",
    safe: "a salvo", search: "buscan a alguien", danger: "necesitan ayuda", shut: "dijeron que no", found: "familias con noticias",
    word: "{a} sabía la palabra de la familia. Recibió la noticia enseguida.", yes: "{b} dijo que sí. Ahora {a} ya sabe.", child: "{b} es menor de edad. El equipo también dijo que sí. Ahora {a} ya sabe.",
    no: "{b} dijo que no. A {a} no se le dijo nada.", part: "{b} dijo: no digas dónde estoy. {a} sabe que {b} vive, y nada más.", ask: "{a} busca a {b}. FARO le pregunta primero a {b}.", help: "{n} está en peligro. El equipo lo ve primero.",
    begin: "No hay luz. Llegan los primeros correos.", end: "Ya salió el sol. Casi todas las luces están encendidas.", short: "Usa 4 letras o más.", light: "Un faro de noche. Su luz hace: {s}.", s: "corto", l: "largo", line: "Escribe aquí el correo de FARO",
  },
  pt: {
    play: "Ver", stop: "Pausar", again: "Ver de novo", next: "Ler uma história", close: "Fechar", time: "Hora da noite", wrote: "{n} escreveu", faro: "O FARO respondeu", other: "Ler o que {n} escreveu",
    safe: "a salvo", search: "procuram alguém", danger: "precisam de ajuda", shut: "disseram não", found: "famílias com notícias",
    word: "{a} sabia a palavra da família. Recebeu a notícia na hora.", yes: "{b} disse sim. Agora {a} já sabe.", child: "{b} é menor de idade. A equipe também disse sim. Agora {a} já sabe.",
    no: "{b} disse não. Nada foi dito a {a}.", part: "{b} disse: não diga onde estou. {a} sabe que {b} vive, e nada mais.", ask: "{a} procura {b}. O FARO pergunta primeiro a {b}.", help: "{n} está em perigo. A equipe vê primeiro.",
    begin: "Não há luz. Chegam os primeiros e-mails.", end: "O sol nasceu. Quase todas as luzes estão acesas.", short: "Use 4 letras ou mais.", light: "Um farol à noite. A luz faz: {s}.", s: "curto", l: "longo", line: "Escreva aqui o e-mail do FARO",
  },
  fr: {
    play: "Voir", stop: "Pause", again: "Revoir", next: "Lire une histoire", close: "Fermer", time: "Heure de la nuit", wrote: "{n} a écrit", faro: "FARO a répondu", other: "Lire ce que {n} a écrit",
    safe: "en sécurité", search: "cherchent quelqu’un", danger: "ont besoin d’aide", shut: "ont dit non", found: "familles avec des nouvelles",
    word: "{a} connaissait le mot de la famille. La nouvelle est arrivée tout de suite.", yes: "{b} a dit oui. Maintenant {a} sait.", child: "{b} est mineur. L’équipe a dit oui aussi. Maintenant {a} sait.",
    no: "{b} a dit non. On n’a rien dit à {a}.", part: "{b} a dit : ne dites pas où je suis. {a} n’a pas reçu le lieu.", ask: "{a} cherche {b}. FARO demande d’abord à {b}.", help: "{n} est en danger. L’équipe le voit en premier.",
    begin: "Il n’y a plus de courant. Les premiers e-mails arrivent.", end: "Le soleil se lève. Presque toutes les lumières sont allumées.", short: "Il faut 4 lettres ou plus.", light: "Un phare la nuit. Sa lumière fait : {s}.", s: "court", l: "long", line: "Écrivez ici l’adresse de FARO",
  },
};
{
  const $ = (id) => document.getElementById(id), fill = (s, v) => s.replace(/\{(\w+)\}/g, (_, k) => v[k] ?? ""), still = matchMedia("(prefers-reduced-motion: reduce)");
  const make = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; };
  const c = navigator.connection || {}, poor = c.saveData || /2g|3g/.test(c.effectiveType || "");
  let L = LIVE.en;

  // ---- one town, one night ----
  const box = $("town"), stage = $("stage"), go = $("go"), bar = $("hour"), clock = $("clock"), line = $("line"), counts = $("counts"), story = $("story"), nextOne = $("next");
  const PACE = 720 / 66000;  // the whole night takes a little more than a minute
  let scene = null, night = null, minute = 0, playing = false, seen = false, asked = false, loading = null, open = null, before = 0, beats = [], tale = 0;
  const first = (p) => p.n.split(" ")[0], hour = (m) => { const t = Math.floor((19 * 60 + m) % 1440); return `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`; };
  const put = (n, s) => { if (n.textContent !== s) n.textContent = s; };

  function load() {
    return loading ||= (async () => {
      const [m, d] = await Promise.all([import("/town.js"), fetch("/night.json").then((r) => r.json())]);
      night = d; scene = m.town(stage, d, { calm: still.matches });
      for (const l of d.links) { const v = { a: d.people[l.a], b: d.people[l.b] }; if (l.r !== "word") beats.push([l.t, "ask", v]); if (l.u !== null) beats.push([l.u, l.r === "yes" && l.c ? "child" : l.r, v]); }
      for (const p of d.people) if (p.k === "danger") beats.push([p.e[0][0], "help", { n: p }]);
      beats.sort((x, y) => x[0] - y[0]);
      if (still.matches) minute = 420;
      box.classList.add("ready"); requestAnimationFrame(tick);
    })().catch(() => { loading = null; box.classList.add("flat"); });  // no 3D here: the picture and the words stay
  }
  function tell() {
    put(go, playing ? L.stop : minute >= 720 ? L.again : L.play); put(clock, hour(minute)); bar.value = minute; bar.setAttribute("aria-valuetext", hour(minute)); bar.setAttribute("aria-label", L.time); put(nextOne, L.next);
    box.classList.toggle("day", minute > 640);
    if (!night) return;
    let last = null; for (const b of beats) { if (b[0] > minute) break; if (b[1] !== "ask" || !last || minute - last[0] > 9) last = b; }
    const names = last && Object.fromEntries(Object.entries(last[2]).map(([k, p]) => [k, first(p)]));
    put(line, minute >= 716 ? L.end : last ? fill(L[last[1]], names) : L.begin);
    const n = { safe: 0, search: 0, danger: 0, shut: 0, found: 0 };
    for (const p of night.people) if (p.e[0][0] <= minute && n[p.k] !== undefined) n[p.k]++;
    for (const l of night.links) if (l.u !== null && l.u <= minute) n[l.r === "no" ? "shut" : "found"]++;
    if (!counts.children.length) for (const k in n) { const d = make("p", k); d.append(make("b"), make("span")); counts.append(d); }
    Object.keys(n).forEach((k, i) => { put(counts.children[i].firstChild, String(n[k])); put(counts.children[i].lastChild, L[k]); });
  }
  function tick(now) {
    if (!seen || document.hidden) { before = 0; return; }
    const dt = before ? Math.min(100, now - before) : 0; before = now;
    if (playing && !grip) { minute = Math.min(720, minute + dt * PACE); if (minute >= 720) playing = false; }
    scene.render(minute, now); tell(); requestAnimationFrame(tick);
  }
  const wake = () => { if (scene && seen && !before) requestAnimationFrame(tick); };
  go.onclick = async () => { asked = true; await load(); if (!scene) return; if (minute >= 720) minute = 0; if (open !== null) shut(); playing = !playing; tell(); };
  bar.oninput = async () => { asked = true; playing = false; minute = Number(bar.value); await load(); minute = Number(bar.value); tell(); };
  document.addEventListener("visibilitychange", wake);
  new IntersectionObserver((e) => { if (e[0].isIntersecting && !poor) load(); }, { rootMargin: "60% 0px" }).observe(box);
  new IntersectionObserver((e) => {
    seen = e[0].isIntersecting; if (!seen) return;
    if (!asked && !poor && !still.matches) load().then(() => { if (!asked && scene) { asked = true; playing = true; tell(); } });
    wake();
  }, { threshold: 0.3 }).observe(box);

  function read(i, focus) {
    const p = night.people[i]; open = i; playing = false; scene.choose(i); minute = Math.max(minute, p.e[p.e.length - 1][0] + 1); minute = Math.min(720, minute);
    const h = make("h3", "", p.n); h.tabIndex = -1; const list = make("div", "mails"); list.tabIndex = 0;
    for (const [t, out, text] of p.e) { const m = make("div", out ? "faro" : "own"), s = make("small", "", `${out ? L.faro : fill(L.wrote, { n: first(p) })}, ${hour(t)}`); m.append(s, ...text.split("\n\n").map((x) => { const q = make("p", "", x); q.lang = p.l; return q; })); list.append(m); }
    const x = make("button", "x", L.close); x.type = "button"; x.onclick = () => { shut(); nextOne.focus({ preventScroll: true }); };
    const l = scene.linksOf[i].find((k) => k.t <= minute), top = make("div", "head"); top.append(h, x); story.replaceChildren(top, list);
    if (l) { const o = l.a === i ? l.b : l.a, b = make("button", "send", fill(L.other, { n: first(night.people[o]) })); b.type = "button"; b.onclick = () => read(o, true); story.append(b); }
    story.hidden = false; box.classList.add("reading"); if (focus) h.focus({ preventScroll: true }); tell();
  }
  function shut() { open = null; scene?.choose(null); story.hidden = true; box.classList.remove("reading"); }
  box.addEventListener("keydown", (e) => { if (e.key === "Escape" && open !== null) { shut(); nextOne.focus({ preventScroll: true }); } });
  // the stories worth reading first: a yes, a no, a word, a child, a place kept secret
  nextOne.onclick = async () => { asked = true; await load(); if (!scene) return; const want = ["yes", "no", "word", "child", "part"][tale++ % 5], l = night.links.filter((k) => (want === "child" ? k.c : k.r === want && !k.c)); read(l[Math.floor(tale / 5) % l.length].b, true); };

  let grip = null;
  stage.onpointerdown = (e) => { grip = { x: e.clientX, y: e.clientY, far: 0 }; };
  stage.onpointermove = (e) => { if (!scene) return; const r = stage.getBoundingClientRect(); if (!grip) { stage.style.cursor = scene.near(e.clientX - r.left, e.clientY - r.top, minute) === null ? "grab" : "pointer"; return; } const dx = e.clientX - grip.x, dy = e.clientY - grip.y; grip.far += Math.abs(dx) + Math.abs(dy); grip.x = e.clientX; grip.y = e.clientY; if (grip.far > 6) { try { stage.setPointerCapture(e.pointerId); } catch { /* the finger is gone */ } scene.turn(dx, dy); } };
  stage.onpointerup = (e) => { const g = grip; grip = null; if (!g || !scene || g.far > 8) return; const r = stage.getBoundingClientRect(), i = scene.near(e.clientX - r.left, e.clientY - r.top, minute); if (i !== null) { asked = true; read(i); } else if (open !== null) shut(); };
  stage.onpointercancel = () => { grip = null; };

  // ---- the family word: same word, same light ----
  const word = $("own-word"), lit = $("lit"), dots = document.querySelectorAll(".dots"), hint = $("word-hint"), plain = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]/g, "");
  function rhythm(s) {  // six flashes, short or long, that always come out the same for the same word
    let h = 2166136261; for (const ch of plain(s)) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619) >>> 0; }
    h ^= h >>> 15; h = Math.imul(h, 2246822507) >>> 0; h ^= h >>> 13; const f = Array.from({ length: 6 }, (_, i) => (h >>> (i * 3)) & 1); return f.every((x) => x === f[0]) ? f.map((x, i) => (i === 2 ? 1 - x : x)) : f;
  }
  let flashes = [], near = false, beat = 0;
  function flash() {
    clearTimeout(beat); lit.style.opacity = still.matches ? 1 : 0; for (const d of dots) for (const n of d.children) n.classList.remove("on");
    if (!near || !flashes.length || still.matches) return;
    let i = 0; const on = () => { if (i === flashes.length) { i = 0; beat = setTimeout(on, 1700); return; } const k = i++; lit.style.opacity = 1; dots[0].children[k].classList.add("on"); beat = setTimeout(() => { lit.style.opacity = 0; dots[0].children[k].classList.remove("on"); beat = setTimeout(on, 420); }, flashes[k] ? 1150 : 380); };
    beat = setTimeout(on, 500);
  }
  function sign() {
    const ok = plain(word.value).length >= 4; flashes = ok ? rhythm(word.value) : []; hint.textContent = ok ? "" : L.short;
    for (const d of dots) { d.replaceChildren(...flashes.map((x) => make("i", x ? "long" : ""))); d.setAttribute("aria-label", flashes.map((x) => (x ? L.l : L.s)).join(", ")); }
    $("beacon").setAttribute("aria-label", fill(L.light, { s: flashes.map((x) => (x ? L.l : L.s)).join(", ") })); flash();
  }
  word.oninput = sign; $("print").onclick = () => print();
  new IntersectionObserver((e) => { near = e[0].isIntersecting; flash(); }, { threshold: 0.15 }).observe($("beacon"));

  addEventListener("faro-lang", (e) => { L = LIVE[e.detail]; if (open !== null) read(open); tell(); sign(); $("card-line").textContent = L.line; });
  addEventListener("faro-address", (e) => { const n = $("card-to"); n.textContent = e.detail; n.className = "to"; $("card-line").hidden = true; });
}
