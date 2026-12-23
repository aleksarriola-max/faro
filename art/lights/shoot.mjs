// Films the scene frame by frame, or takes stills. Needs three, esbuild, puppeteer-core, Chrome and ffmpeg. See build.sh
//   node shoot.mjs DIR film out.mp4 [width] [height] [first frame] [last frame]     node shoot.mjs DIR stills OUTDIR 1.5 6 14 ...
import { spawn } from "node:child_process"
import { createServer } from "node:http"
import { mkdirSync, readFileSync, writeFileSync } from "node:fs"
import puppeteer from "puppeteer-core"
const [dir, mode, out, ...rest] = process.argv.slice(2), W = mode === "film" ? +(rest[0] ?? 1280) : 1280, H = mode === "film" ? +(rest[1] ?? 720) : 720, FPS = 24
const type = { html: "text/html", js: "text/javascript", json: "application/json", glb: "model/gltf-binary" }
const server = createServer((q, r) => { try { const f = q.url.slice(1).split("?")[0]; r.setHeader("content-type", type[f.split(".").pop()] ?? "application/octet-stream"); r.end(readFileSync(`${dir}/${f}`)) } catch { r.statusCode = 404; r.end() } }).listen(4320)
const browser = await puppeteer.launch({ executablePath: process.env.CHROME ?? "/usr/bin/google-chrome", protocolTimeout: 900000, args: ["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] })
try {
  const page = await browser.newPage(); page.on("pageerror", (e) => console.log("ERROR", e.message)); page.on("console", (m) => /error|warn/.test(m.type()) && !/ReadPixels|favicon|404/.test(m.text()) && console.log(m.text().slice(0, 900)))
  await page.setViewport({ width: W, height: H }); await page.goto("http://localhost:4320/film.html"); await page.waitForFunction(() => window.createFilm)
  const length = await page.evaluate(async (w, h) => { window.film = await window.createFilm(document.getElementById("c"), w, h); return window.LENGTH }, W, H)
  const shot = (t, q = 0.93) => page.evaluate((t, q) => { window.film.frame(t); return document.getElementById("c").toDataURL("image/jpeg", q).split(",")[1] }, t, q)
  if (mode === "stills") { mkdirSync(out, { recursive: true }); let at = 0; for (const s of rest.map(Number)) { await page.evaluate((a, b) => { window.quiet = true; for (let t = a; t < b; t += 1 / 12) window.film.step?.(t) }, at, s); at = s; writeFileSync(`${out}/${s}.jpg`, Buffer.from(await shot(s), "base64")); console.log(s) } }
  else {
    const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", String(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], { stdio: ["pipe", "inherit", "inherit"] })
    const first = +(rest[2] ?? 0), end = +(rest[3] ?? length * FPS); await page.evaluate((n, f) => { for (let i = 0; i < n; i++) window.film.step(i / f) }, first, FPS)
    for (let i = first; i < end; i++) { if (!ff.stdin.write(Buffer.from(await shot(i / FPS, 0.96), "base64"))) await new Promise((r) => ff.stdin.once("drain", r)); if (i % 96 === 0) console.log(i) }
    ff.stdin.end(); await new Promise((r) => ff.on("close", r))
  }
} finally { await browser.close(); server.close() }
