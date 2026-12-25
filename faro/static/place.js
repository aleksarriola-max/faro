// One place, many phones, live. On a big screen: the posts for everyone and the code to join. On a phone: post, search, write.
const W = {
  en: { title: "Did you lose someone here?", big: "Point your phone here to post or to search.", or: "Or open", found: "I found someone", look: "I'm looking for someone", foundq: "For example: I found a boy. His name is Felipe, he is 6. He has a red shirt. We are at the north door.", lookq: "For example: I'm looking for my son Felipe, 6. I'm Daniela.", mineq: "For example: I'm his mom, Daniela. He has a red shirt.", hello: "Write to the person who posted this", hellos: "FARO takes your words to them. The clothes and the name of the family show that you are the family.", empty: "Write something first.", nomatch: "No posts with those words. These are all the posts.",
    post: "Post it", send: "Send", wait: "FARO is reading", opening: "Opening. It can take a few seconds.", say: "Write a message", feed: "What everyone here sees", none: "No posts yet.", search: "Search: Felipe, boy", mine: "Write to them", me: "You", them: "The other person", back: "Back to the posts", safe: "Write all you know. FARO posts only the safe part and keeps the place secret.",
    joined: "We are together", mychat: "See my messages", over: "With the family now", gotit: "I found them", overt: "together", join: "TOGETHER", team: "Someone is waiting for a yes", yes: "Yes. Tell the family the place", enter: "I am the guard. Sign in", as: "You signed in as $1", closed: "This place is closed. Open a new one from the first page.", bad: "It did not work. Try again.", danger: "This is a test. In a real danger, call emergency services and tell a guard.", share: "Send the link", copied: "Link copied", tab: "FARO: lost and found here" },
  es: { title: "¿Perdiste a alguien aquí?", big: "Apunta tu teléfono aquí para publicar o buscar.", or: "O abre", found: "Encontré a alguien", look: "Busco a alguien", foundq: "Por ejemplo: Encontré a un niño. Se llama Felipe, tiene 6 años. Lleva una camisa roja. Estamos en la puerta norte.", lookq: "Por ejemplo: Busco a mi hijo Felipe, 6 años. Soy Daniela.", mineq: "Por ejemplo: Soy su mamá, Daniela. Lleva una camisa roja.", hello: "Escríbele a quien publicó esto", hellos: "FARO le lleva tus palabras. La ropa y el nombre de la familia muestran que eres la familia.", empty: "Primero escribe algo.", nomatch: "No hay nada con esas palabras. Estas son todas.",
    post: "Publicar", send: "Enviar", wait: "FARO está leyendo", opening: "Abriendo. Puede tardar unos segundos.", say: "Escribe un mensaje", feed: "Lo que todos ven aquí", none: "Todavía no hay publicaciones.", search: "Busca: Felipe, niño", mine: "Escribirle", me: "Tú", them: "La otra persona", back: "Volver a las publicaciones", safe: "Escribe todo lo que sabes. FARO publica solo la parte segura y guarda el lugar.",
    joined: "Ya estamos juntos", mychat: "Ver mis mensajes", over: "Ya está con su familia", gotit: "Ya encontré a quien busco", overt: "juntos", join: "JUNTOS", team: "Alguien espera un sí", yes: "Sí. Dale el lugar a la familia", enter: "Soy el guardia. Entrar", as: "Entraste como $1", closed: "Este lugar ya se cerró. Abre otro desde la primera página.", bad: "No funcionó. Intenta otra vez.", danger: "Esto es una prueba. Si hay peligro de verdad, llama a emergencias y avisa a un guardia.", share: "Mandar el enlace", copied: "Enlace copiado", tab: "FARO: perdidos y encontrados aquí" },
};
const code = location.pathname.split("/").pop(), root = document.getElementById("here"), pick = document.getElementById("lang"), wide = matchMedia("(min-width:900px)");
const store = { get: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } } };
let lang = store.get("faro-lang") || (navigator.language.toLowerCase().startsWith("es") ? "es" : "en"), view = null, mode = "", busy = false, bad = "", words = "", drafts = {}, drawn = "", timer = 0, moved = Date.now(), count = -1, to = null;
if (!W[lang]) lang = "en";
const el = (tag, text = "", cls = "") => { const n = document.createElement(tag); n.textContent = text; if (cls) n.className = cls; return n; };
const button = (text, go, cls = "big") => { const b = el("button", text, cls); b.type = "button"; b.disabled = busy; b.onclick = go; return b; };
const plain = (t) => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

async function ask(path = "", body) {
  const r = await fetch(`/api/place/${code}${path}?lang=${lang}`, body && { method: "POST", headers: { "X-Faro": "1", "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw r.status;
  return r.json();
}
async function act(path, body, done = "") {
  if (busy) return;
  busy = true; bad = ""; draw(true);
  try { view = await ask(path, body); drafts = {}; mode = done; to = null; } catch (e) { bad = e === 404 ? W[lang].closed : W[lang].bad; }
  busy = false; draw(true);
}
function feed(w, act1) {
  const out = el("div", "", "list"), want = plain(words).split(/\s+/).filter(Boolean), hits = view.board.filter((p) => want.every((x) => plain(`${p.text} ${p.tags}`).includes(x))), rows = hits.length ? hits : view.board;
  if (rows.length && !hits.length) out.append(el("p", w.nomatch));
  for (const p of rows) {
    const c = el("article", "", `post ${p.kind}`); c.append(el("p", p.text));
    if (act1 && p.kind === "found") c.append(button(w.mine, () => { mode = "look"; to = p; draw(true); }, "act"));
    out.append(c);
  }
  if (!rows.length) out.append(el("p", w.none));
  return out;
}
function shareLink(w) {
  const b = button(w.share, async () => {
    const url = `${location.origin}/p/${code}`;
    try { if (navigator.share) await navigator.share({ title: "FARO", url }); else { await navigator.clipboard.writeText(url); b.textContent = w.copied; } } catch { /* the person closed it */ }
  }, "link");
  return b;
}
function writer(w, key, start) {
  const t = el("textarea"), post = key === "look" && to; t.value = drafts[key] || ""; t.placeholder = post ? w.mineq : start; t.maxLength = 600; t.id = "draft"; t.setAttribute("aria-label", post ? w.hello : w[key]); t.oninput = () => { drafts[key] = t.value; };
  return [button(w.back, () => { mode = ""; draw(true); }, "link"), el("h1", post ? w.hello : w[key]), ...(post ? [el("p", post.text, "quote")] : []), el("p", post ? w.hellos : w.safe), t, button(busy ? w.wait : post ? w.send : w.post, () => { if (t.value.trim()) act("", { text: t.value.trim(), role: key, ...(post ? { to: post.id } : {}) }, "chat"); else { bad = w.empty; draw(true); t.focus(); } })];
}
function chat(w) {
  const log = el("div", "", "chat"), f = el("form", "", "reply"), row = el("div", "", "row"), t = el("input"), b = el("button", busy ? w.wait : w.send, "big");
  log.id = "log"; log.setAttribute("role", "log");
  for (const m of view.chat) { const d = el("div", "", `say ${m.who}`); d.append(el("b", m.who === "me" ? w.me : m.who === "them" ? w.them : "FARO"), m.text); log.append(d); }
  t.id = "line"; t.maxLength = 500; t.placeholder = w.say; t.setAttribute("aria-label", w.say); t.value = drafts.line || ""; t.oninput = () => { drafts.line = t.value; };
  b.disabled = busy; row.append(t, b); f.append(row);
  f.onsubmit = (e) => { e.preventDefault(); if (t.value.trim()) act("", { text: t.value.trim() }, "chat"); };
  const out = [button(w.back, () => { mode = ""; draw(true); }, "link"), log, f];
  if (view.state === "signed") out.push(button(w.joined, () => act("", { text: w.join }, "chat")));
  else if (view.live) out.push(button(view.role === "family" ? w.gotit : w.over, () => act("", { text: w.overt }, "chat"), "link"));
  return out;
}
function guard(w) {
  if (!view.waiting) return [];
  const box = el("section", "", "guard"); box.append(el("h2", w.team));
  if (view.signin && !view.user) { const a = el("a", w.enter, "big"); a.href = "/login"; box.append(a); return [box]; }
  const u = el("ul"); for (const c of view.checks) u.append(el("li", c.text, c.ok ? "" : "no"));
  if (view.user) box.append(el("p", w.as.replace("$1", view.user)));
  box.append(u, button(busy ? w.wait : w.yes, () => act("/yes", {}, mode)));
  return [box];
}
function draw(force) {
  const w = W[lang], key = JSON.stringify([view, mode, busy, bad, lang, wide.matches]);
  if (!force && key === drawn) return;
  drawn = key; document.documentElement.lang = lang; document.title = w.tab; pick.value = lang;
  const at = document.activeElement && document.activeElement.id, spot = at && document.activeElement.selectionStart, out = [];
  if (!view) { root.replaceChildren(el("p", bad || w.opening)); return; }
  if (wide.matches && !view.role && !mode) {
    const left = el("div", "", "join"), img = el("img"); img.src = `/api/place/${code}/qr.svg`; img.alt = w.big;
    left.append(el("h1", w.title), el("p", w.big), img, el("p", `${w.or} ${location.host}/p/${code}`, "small"), button(w.found, () => { mode = "found"; draw(true); }, "link"), button(w.look, () => { mode = "look"; to = null; draw(true); }, "link"), shareLink(w));
    const right = el("div", "", "board"); right.append(el("h2", w.feed), feed(w, false), ...guard(w));
    const two = el("div", "", "two"); two.append(left, right); out.push(two);
  } else if (mode === "found") out.push(...writer(w, "found", w.foundq));
  else if (mode === "look") out.push(...writer(w, "look", w.lookq));
  else if (mode === "chat" && view.chat.length) out.push(...chat(w), ...guard(w));
  else {
    const s = el("input"); s.type = "search"; s.id = "find"; s.placeholder = w.search; s.value = words; s.setAttribute("aria-label", w.search); s.oninput = () => { words = s.value; draw(true); };
    out.push(el("h1", w.title));
    if (view.chat.length) out.push(button(w.mychat, () => { mode = "chat"; draw(true); }));
    else out.push(button(w.found, () => { mode = "found"; draw(true); }), button(w.look, () => { mode = "look"; to = null; draw(true); }));
    out.push(s, el("h2", w.feed), feed(w, true), ...guard(w), shareLink(w));
  }
  if (bad) { const p = el("p", bad); p.setAttribute("role", "alert"); out.push(p); }
  out.push(el("p", w.danger, "small"));
  root.className = wide.matches && !view.role && !mode ? "screen" : "hand"; root.replaceChildren(...out);
  const log = document.getElementById("log"); if (log) log.scrollTop = view.chat.length > 2 ? log.scrollHeight : 0;
  if (at) { const n = document.getElementById(at); if (n) { n.focus({ preventScroll: true }); if (spot != null && n.setSelectionRange) try { n.setSelectionRange(spot, spot); } catch { /* search fields may refuse */ } } }
}
async function look() {
  clearTimeout(timer);
  if (!document.hidden && !busy) {
    try { const had = view && view.chat.length; view = await ask(); bad = ""; if (view.n !== count) { count = view.n; moved = Date.now(); } if (!had && view.chat.length && !mode) mode = "chat"; draw(); } catch (e) { if (e === 404) { view = null; bad = W[lang].closed; draw(true); return; } }
  }
  const quiet = Date.now() - moved;  // a forgotten page asks less and less
  timer = setTimeout(look, quiet < 5 * 60e3 ? 2500 : quiet < 30 * 60e3 ? 10e3 : 60e3);
}
pick.onchange = () => { lang = pick.value; store.set("faro-lang", lang); draw(true); look(); };
document.addEventListener("visibilitychange", () => { if (!document.hidden) look(); });
for (const e of ["pointerdown", "keydown"]) addEventListener(e, () => { const slept = Date.now() - moved > 5 * 60e3; moved = Date.now(); if (slept) look(); });
wide.onchange = () => draw(true);
draw(true); look(); fetch("/api/ready").catch(() => {});
