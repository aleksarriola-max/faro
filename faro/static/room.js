// Real emails, live. The visitor writes from a phone and this page shows what arrives, what FARO answers and what waits for a signature.
const ROOM = {
  en: { scan: "Phone 1", scan2: "Phone 2", point: "Point the camera here. The email opens ready to send.", open: "Write the email", wait: "Waiting for your email. It can take a minute.",
    wrote: "Phone $1 wrote", faro: "FARO answered phone $1", took: "after $1 seconds", more: "Read it all", out: { queued: "on its way", sent: "sent", delivered: "delivered", bounced: "it came back", failed: "it did not go out" },
    held: "This email is written, but it has not gone out", why: "A person must read it and say yes. Only someone who signed in can do that.", enter: "Sign in to sign it", sign: "I read it. Send it", signing: "Sending",
    as: "You signed in as $1", next: "Now answer FARO's email from phone $1.", moved: "Someone wrote again. Read it before you sign.", bad: "It did not work. Try again.", over: "This page stopped looking. Open it again to go on.", yes: "YES", all: "What everyone can see:", knows: "What FARO checked:" },
  es: { scan: "Teléfono 1", scan2: "Teléfono 2", point: "Apunta la cámara aquí. El correo se abre listo para mandar.", open: "Escribir el correo", wait: "Esperando tu correo. Puede tardar un minuto.",
    wrote: "El teléfono $1 escribió", faro: "FARO le contestó al teléfono $1", took: "en $1 segundos", more: "Leer todo", out: { queued: "va en camino", sent: "enviado", delivered: "entregado", bounced: "regresó", failed: "no salió" },
    held: "Este correo está escrito, pero no ha salido", why: "Una persona debe leerlo y decir que sí. Solo puede hacerlo alguien que inició sesión.", enter: "Entrar para firmarlo", sign: "Ya lo leí. Mándalo", signing: "Mandando",
    as: "Entraste como $1", next: "Ahora contesta el correo de FARO desde el teléfono $1.", moved: "Alguien escribió otra vez. Léelo antes de firmar.", bad: "No funcionó. Intenta otra vez.", over: "Esta página dejó de mirar. Ábrela otra vez para seguir.", yes: "SÍ", all: "Lo que todos pueden ver:", knows: "Lo que FARO revisó:" },
};
const panel = document.getElementById("talk"), phones = document.getElementById("phones"), wire = document.getElementById("wire"), kinds = [...document.querySelectorAll("#kinds button")];
let view = null, timer = 0, began = 0, drawn = "", said = "";
const say = () => ROOM[document.documentElement.lang] || ROOM.en;
const make = (tag, text = "", cls = "") => { const n = document.createElement(tag); n.textContent = text; if (cls) n.className = cls; return n; };
const ask = async (path, more) => {
  const r = await fetch(`/api/letters${path}?lang=${document.documentElement.lang}`, more && { method: "POST", headers: { "X-Faro": "1", "Content-Type": "application/json" }, body: JSON.stringify(more) });
  if (!r.ok) throw r.status;
  return r.json();
};

function show() {
  const w = say(), key = JSON.stringify([view, said, w.scan]);
  if (key === drawn) return;  // nothing new: do not move what somebody is reading
  drawn = key; panel.hidden = false;
  for (const b of kinds) b.setAttribute("aria-pressed", String(b.dataset.kind === view.kind));
  phones.replaceChildren(...view.links.map((l, i) => {
    const f = make("figure"), img = make("img"), c = make("figcaption"), a = make("a", w.open);
    img.src = `/api/letters/qr/${i}.svg?lang=${document.documentElement.lang}&c=${view.code}`; img.alt = w.point;
    a.href = l.href;
    c.append(make("b", i ? w.scan2 : w.scan), make("q", l.text), a); f.append(img, c);
    return f;
  }), make("p", w.point, "small"));
  const open = new Set([...wire.querySelectorAll("details[open]")].map((d) => d.dataset.i));
  const out = view.lines.map((m, i) => {
    const a = make("article", "", m.from_faro ? "faro" : "mine");
    if (!m.from_faro) { a.append(make("h4", w.wrote.replace("$1", m.who)), m.text); return a; }
    const asked = view.lines.slice(0, i).filter((x) => !x.from_faro).pop(), s = asked ? Math.round(m.at - asked.at) : 0;
    a.append(make("h4", [w.faro.replace("$1", m.who), s > 0 && s < 600 ? w.took.replace("$1", s) : ""].filter(Boolean).join(" ")));
    const parts = m.text.split("\n\n"), d = make("details"); d.dataset.i = i; d.open = open.has(String(i));
    a.append(parts.slice(0, 3).join("\n\n")); d.append(make("summary", w.more), parts.slice(3).join("\n\n"));
    if (parts.length > 3) a.append(d);
    if (w.out[m.status]) a.append(make("div", w.out[m.status], "late"));
    return a;
  });
  if (view.board && view.board.length) { const a = make("article", "", "board"); a.append(make("h4", w.all), view.board.map((b) => b.text).join("\n")); out.push(a); }
  if (view.checks && view.checks.length) { const a = make("article"); a.append(make("h4", w.knows), view.checks.map((c) => `${c.ok ? "✓" : "?"} ${c.text}`).join("\n")); out.push(a); }
  if (view.held.length) {
    const a = make("article", "", "held");
    a.append(make("h4", w.held), w.why + "\n\n", ...view.held.map((text) => make("blockquote", text)));
    if (view.user) {
      const b = make("button", w.sign, "big"); b.type = "button";
      b.onclick = async () => { b.disabled = true; b.textContent = w.signing; try { view = await ask("/sign", {}); said = ""; } catch (e) { said = e === 409 ? w.moved : w.bad; drawn = ""; } show(); look(); };
      a.append(make("div", w.as.replace("$1", view.user), "late"), b);
    } else if (view.can_sign_in) { const l = make("a", w.enter, "big"); l.href = "/login"; a.append(l); }
    out.push(a);
  }
  if (!view.lines.length) out.push(make("p", w.wait));
  const last = view.lines[view.lines.length - 1];
  if (last && last.from_faro && !view.held.length && last.text.includes(w.yes)) out.push(make("p", w.next.replace("$1", last.who), "late"));
  if (said) { const p = make("p", said); p.setAttribute("role", "alert"); out.push(p); }
  wire.replaceChildren(...out);
}
async function look() {
  clearTimeout(timer);
  if (!view) return;
  if (!document.hidden) {
    if (Date.now() - began > 20 * 60e3) { said = say().over; show(); return; }
    try { const v = await ask(""); if (!v.code) { view = null; panel.hidden = true; return; } view = v; } catch { /* the next look tries again */ }
    show();
  }
  timer = setTimeout(look, 4000);
}
for (const b of kinds) b.onclick = async () => {
  began = Date.now(); said = "";
  try { view = await ask("/start", { kind: b.dataset.kind }); show(); timer = setTimeout(look, 4000); } catch { said = say().bad; panel.hidden = false; wire.replaceChildren(make("p", said)); }
};
addEventListener("faro-room", async () => {  // back from signing in, or after a reload: the same room goes on
  try { view = await ask(""); } catch { return; }
  if (!view.code) { view = null; return; }
  began = Date.now(); show(); look();
  if (location.hash === "#letters") document.getElementById("letters").scrollIntoView();
});
addEventListener("faro-lang", () => { if (view) { drawn = ""; look(); } });
document.addEventListener("visibilitychange", () => { if (!document.hidden && view) look(); });
