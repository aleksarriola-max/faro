import * as THREE from "three"

const GOLDEN = 2.399963
export const COUNT = 168
const frac = (v: number) => v - Math.floor(v)
export const ease = (k: number) => k * k * (3 - 2 * k)
export const ramp = (v: number, a: number, b: number) => Math.min(1, Math.max(0, (v - a) / (b - a)))
export const seeded = (i: number, k: number) => frac(Math.sin(i * 127.1 + k * 311.7 + 40) * 43758.5453)

/** A lighthouse drawn with a line over the town. Each light has its place on it. */
const SLOTS = (() => {
  type P = [number, number]
  const strokes: P[][] = [
    [[-1.75, 0], [-1.02, 6.3]], [[1.02, 6.3], [1.75, 0]], [[-1.75, 0], [1.75, 0]], [[-1.5, 2.1], [1.5, 2.1]], [[-1.26, 4.2], [1.26, 4.2]], // the tower and its bands
    [[-1.6, 6.3], [1.6, 6.3]], [[-0.8, 6.3], [-0.8, 7.9]], [[0.8, 7.9], [0.8, 6.3]], [[-1.15, 7.9], [0, 9.2], [1.15, 7.9], [-1.15, 7.9]], // the lamp room
    [[1.5, 7.3], [7.4, 8.9]], [[1.5, 6.95], [7.6, 6.3]], [[-1.5, 7.3], [-7.4, 8.9]], [[-1.5, 6.95], [-7.6, 6.3]], // its beam, both ways
  ]
  const len = (a: P, b: P) => Math.hypot(b[0] - a[0], b[1] - a[1]), lamp = 7, n = COUNT - lamp
  const total = strokes.reduce((m, s) => m + s.slice(1).reduce((q, p, i) => q + len(s[i]!, p), 0), 0), out: P[] = []
  let left = 0
  for (const s of strokes) for (let i = 1; i < s.length; i++) { const a = s[i - 1]!, b = s[i]!, L = len(a, b); for (; left < L && out.length < n; left += total / n) out.push([a[0] + ((b[0] - a[0]) * left) / L, a[1] + ((b[1] - a[1]) * left) / L]); left -= L }
  for (let i = out.length; i < COUNT; i++) { const a = i * GOLDEN; out.push([Math.cos(a) * 0.34 * Math.min(1, i % lamp), 7.1 + Math.sin(a) * 0.34 * Math.min(1, i % lamp)]) }
  return out
})()
const FIGURE = new THREE.Vector3(1.2, 8.7, -7.5)

type Kin = { kind: "dad" | "mom" | "girl" | "boy" | "gran"; h: number; gone?: boolean }
const FAMILIES: Kin[][] = [
  [{ kind: "dad", h: 214 }, { kind: "girl", h: 140 }, { kind: "mom", h: 200, gone: true }], [{ kind: "gran", h: 186 }, { kind: "boy", h: 176, gone: true }],
  [{ kind: "mom", h: 204 }, { kind: "boy", h: 128 }, { kind: "girl", h: 146 }, { kind: "dad", h: 216, gone: true }], [{ kind: "girl", h: 176, gone: true }, { kind: "dad", h: 212 }, { kind: "mom", h: 200 }],
]
/** Four families in ink, one per corner. Whoever is missing is only a dotted outline, until the light comes back. */
function painting(found: boolean) {
  const c = document.createElement("canvas"), g = (c.width = c.height = 1024, c.getContext("2d")!), S = 512
  g.fillStyle = "#000"; g.fillRect(0, 0, 1024, 1024); g.lineCap = g.lineJoin = "round"
  FAMILIES.forEach((who, f) => {
    g.save(); g.translate((f % 2) * S, Math.floor(f / 2) * S)
    const gap = Math.min(116, 330 / who.length), base = 396, at = who.map((p, i) => ({ ...p, x: S / 2 + (i - (who.length - 1) / 2) * gap }))
    for (const p of at) {
      const r = p.h * 0.15, y = base - p.h + r, body = p.h * (p.kind === "mom" || p.kind === "gran" ? 0.18 : 0.145), shape = new Path2D()
      shape.arc(p.x, y, r, 0, 7)
      if (p.kind === "mom") { shape.moveTo(p.x + r * 1.16, y + r * 0.6); shape.ellipse(p.x, y + r * 0.6, r * 1.16, r * 1.6, 0, 0, 7) }
      if (p.kind === "gran") { shape.moveTo(p.x + r * 0.5, y - r * 1.2); shape.arc(p.x, y - r * 1.2, r * 0.5, 0, 7) }
      if (p.kind === "girl") for (const s of [-1, 1]) { shape.moveTo(p.x + s * r * 1.3 + r * 0.3, y + r * 0.8); shape.ellipse(p.x + s * r * 1.3, y + r * 0.8, r * 0.27, r * 0.85, s * -0.25, 0, 7) }
      shape.moveTo(p.x - body * 0.62, y + r * 1.1); shape.lineTo(p.x + body * 0.62, y + r * 1.1); shape.lineTo(p.x + body, base - p.h * 0.25); shape.lineTo(p.x + body * 0.62, base - p.h * 0.25); shape.lineTo(p.x + body * 0.6, base); shape.lineTo(p.x + body * 0.25, base); shape.lineTo(p.x + body * 0.2, base - p.h * 0.25); shape.lineTo(p.x - body * 0.2, base - p.h * 0.25); shape.lineTo(p.x - body * 0.25, base); shape.lineTo(p.x - body * 0.6, base); shape.lineTo(p.x - body * 0.62, base - p.h * 0.25); shape.lineTo(p.x - body, base - p.h * 0.25); shape.closePath()
      if (p.gone && !found) { // drawn apart, so its dots don't rub out the others
        const n = document.createElement("canvas"), q = (n.width = n.height = S, n.getContext("2d")!); q.strokeStyle = "#fff"; q.lineJoin = "round"; q.lineWidth = 27; q.lineCap = "butt"; q.setLineDash([17, 13]); q.stroke(shape); q.globalCompositeOperation = "destination-out"; q.fill(shape)
        g.drawImage(n, 0, 0) }
      else { g.fillStyle = "#fff"; g.fill(shape) }
    }
    g.strokeStyle = "#fff"
    for (let i = 1; i < at.length; i++) { const a = at[i - 1]!, b = at[i]!; if (!found && (a.gone || b.gone)) continue; g.lineWidth = 9; g.beginPath(); g.moveTo(a.x + a.h * 0.08, base - a.h * 0.62); g.quadraticCurveTo((a.x + b.x) / 2, base - Math.min(a.h, b.h) * 0.3, b.x - b.h * 0.08, base - b.h * 0.62); g.stroke() }
    for (let i = 0; i < 8; i++) { g.globalAlpha = 0.4 + seeded(i, 9) * 0.6; g.lineWidth = 2 + seeded(i, 8) * 4; g.beginPath(); g.moveTo(74 + seeded(i, 1) * 50, 402 + i * 1.8); g.quadraticCurveTo(256, 410 + i * 1.6, 438 - seeded(i, 2) * 70, 402 + i * 1.9); g.stroke() }
    g.restore()
  })
  const t = new THREE.CanvasTexture(c); t.anisotropy = 8; return t
}
/** Paper over a bamboo ring, with a small electric light inside: nothing here burns. `part` says which is which. */
function shape() {
  const line = new THREE.SplineCurve([[0.108, -0.21], [0.122, -0.15], [0.152, -0.03], [0.176, 0.08], [0.178, 0.15], [0.15, 0.205], [0.085, 0.232], [0.002, 0.238]].map(([x, y]) => new THREE.Vector2(x, y))).getPoints(17)
  const pieces: [THREE.BufferGeometry, number][] = [[new THREE.LatheGeometry(line, 34, Math.PI), 0], [new THREE.TorusGeometry(0.109, 0.006, 6, 26).rotateX(Math.PI / 2).translate(0, -0.211, 0), 1]]
  for (const a of [0, Math.PI / 2]) pieces.push([new THREE.CylinderGeometry(0.0024, 0.0024, 0.216, 4).rotateZ(Math.PI / 2).rotateY(a).translate(0, -0.211, 0), 1])
  pieces.push([new THREE.CylinderGeometry(0.02, 0.024, 0.02, 10).translate(0, -0.202, 0), 1], [new THREE.SphereGeometry(0.027, 12, 8).translate(0, -0.17, 0), 2])
  const pos: number[] = [], nor: number[] = [], uv: number[] = [], part: number[] = [], index: number[] = []
  for (const [g, kind] of pieces) { const n = pos.length / 3; pos.push(...g.attributes.position!.array); nor.push(...g.attributes.normal!.array); uv.push(...g.attributes.uv!.array); for (let i = 0; i < g.attributes.position!.count; i++) part.push(kind); for (const i of g.index!.array) index.push(i + n) }
  return new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)).setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3)).setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)).setAttribute("part", new THREE.Float32BufferAttribute(part, 1)).setIndex(index)
}

/** When things happen, in seconds. */
export const CUE = { free: 5.2, gather: 9.6, drawn: 14.2, flash: 15.2, down: 20.6, landed: 28.4 }
export function createLights(scene: THREE.Scene, starts: THREE.Vector3[], hands: THREE.Vector3, rest: THREE.Vector3, window: THREE.Vector3, homes: THREE.Vector3[], clear: (x: number, z: number) => boolean) {
  const body = shape(), bright = new THREE.InstancedBufferAttribute(new Float32Array(COUNT), 1), home = new THREE.InstancedBufferAttribute(new Float32Array(COUNT), 1)
  body.setAttribute("bright", bright); body.setAttribute("home", home)
  const uniforms = { time: { value: 0 }, before: { value: painting(false) }, after: { value: painting(true) } }
  const mesh = new THREE.InstancedMesh(body, new THREE.ShaderMaterial({ uniforms, side: THREE.DoubleSide,
    vertexShader: `attribute float bright, home, part; varying float l, kind, id, y, back; varying vec2 u; varying vec3 nn, at;
      void main() { l = bright; back = home; kind = part; u = uv; y = position.y; id = float(gl_InstanceID); vec4 w = instanceMatrix * vec4(position, 1.); at = w.xyz; nn = normalize(mat3(instanceMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform float time; uniform sampler2D before, after; varying float l, kind, id, y, back; varying vec2 u; varying vec3 nn, at;
      float h2(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }
      float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
      void main() {
        vec3 view = normalize(cameraPosition - at), n = normalize(nn); bool inside = !gl_FrontFacing; if (inside) n = -n; float breath = .96 + .04 * sin(time * 1.7 + id * 5.);
        if (kind > 1.5) gl_FragColor = vec4(vec3(7., 5.4, 3.2) * l, 1.);
        else if (kind > .5) gl_FragColor = vec4(vec3(.5, .3, .14) * (.12 + l * vec3(1.6, .85, .35)), 1.);
        else {
          float a = fract(u.x * 2. + .5), h = clamp((y + .21) / .448, 0., 1.), fold = smoothstep(.012, .0, abs(fract(u.x * 8.) - .5) * .125), paper = vn(vec2(u.x * 260., y * 190.)) * .5 + vn(vec2(u.x * 60., y * 300.)) * .5, crease = vn(vec2(u.x * 26. + id, y * 21.));
          vec2 d = vec2((a - .5) * 1.4 + .5, (y + .175) / .325); float drawn = 0.;
          if (!inside && d.x > .02 && d.x < .98 && d.y > .02 && d.y < .98) { float f = id < .5 ? 0. : mod(id * 7. + 1., 4.); vec2 q = (vec2(mod(f, 2.), 1. - floor(f / 2.)) + d) * .5; drawn = mix(texture2D(before, q).r, texture2D(after, q).r, back); }
          float tone = h2(vec2(id, 3.)); vec3 dye = mix(mix(vec3(1., .5, .16), vec3(1., .38, .2), smoothstep(.5, .85, tone)), vec3(1., .68, .36), smoothstep(.8, .95, tone));
          float glow = .36 + 1.5 * exp(-pow((h - .18) * 2.2, 2.)) + .3 * smoothstep(.75, 1., h) * (1. - h); glow *= .84 + .32 * paper; glow *= .9 + .2 * crease; glow *= 1. - .3 * fold; glow *= .62 + .38 * pow(max(0., dot(n, view)), .55);
          vec3 on = mix(dye, vec3(1., .82, .5), clamp(glow * .52 - .25, 0., 1.)) * glow * breath * (inside ? 1.9 : 1.25); on *= 1. - drawn * .94;
          gl_FragColor = vec4(on * l, 1.);
        }
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      }` }), COUNT)
  mesh.frustumCulled = false
  const pool = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4,
    vertexShader: "varying vec2 u; varying float k; void main() { u = uv * 2. - 1.; k = instanceMatrix[0][0]; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.); }",
    fragmentShader: "varying vec2 u; varying float k; void main() { float d = max(0., 1. - length(u)); gl_FragColor = vec4(vec3(1., .5, .17) * d * d * d * .5 * smoothstep(0., .4, k), 1.); }" }), COUNT) // the warm circle each one leaves on the stones
  pool.frustumCulled = false
  scene.add(mesh, pool)
  const lamps = [0, 1, 2, 3].map(() => new THREE.PointLight("#ffab55", 0, 9, 1.6)); scene.add(...lamps)
  const seats: THREE.Vector3[] = []
  const near = 58 // the ones that land around the family; the others go back to the doors they came from
  for (let i = 0, n = 0; i < COUNT; n++) {
    if (i > near) { const h = homes[(i - near) % homes.length]!; seats.push(new THREE.Vector3(h.x + (seeded(i, 11) - 0.5) * 1.1, h.y, h.z + seeded(i, 12) * 0.35)); i++; continue } if (i === 0) { seats.push(rest.clone()); i++; continue } const a = n * GOLDEN, r = 1.0 + Math.sqrt(n) * 0.31, x = 0.45 + Math.cos(a) * r * 1.12, z = 0.95 + Math.sin(a) * r * 0.86; if (n > 4000) { seats.push(new THREE.Vector3(x % 4, 0.24, 2)); i++; continue } if (clear(x, z) && Math.hypot(x - rest.x, z - rest.z) > 0.55) { seats.push(new THREE.Vector3(x, 0.19, z)); i++ } }
  const o = new THREE.Object3D(), a = new THREE.Vector3(), b = new THREE.Vector3(), here = Array.from({ length: COUNT }, () => new THREE.Vector3())
  return {
    here, seats,
    update(t: number, eye: THREE.Vector3, subject: number | null) {
      uniforms.time.value = t
      for (let i = 0; i < COUNT; i++) {
        const lead = i === 0, go = lead ? CUE.free : CUE.free + 0.5 + (i < 5 ? i * 0.35 : 0.8 + seeded(i, 1) * 3.2), k = ramp(t, go, go + 5.6), s = ease(k)
        const from = lead ? hands : starts[(i - 1) % starts.length]!, born = lead ? 1 : ease(ramp(t, i < 5 ? 1 : go - 0.9, i < 5 ? 2 : go))
        const an = i * GOLDEN, r = Math.sqrt((i + 0.5) / COUNT), fx = Math.cos(an) * r * 8.5 + 0.6, fy = 9.4 + Math.sin(an) * r * 3, fz = -3 + (seeded(i, 3) - 0.5) * 8
        a.set(from.x + (fx - from.x) * s ** 1.6 + Math.sin(k * 4.4 + i) * (1 - k) * k * 2, from.y + (fy - from.y) * (k * 0.5 + s * 0.5), from.z + (fz - from.z) * s ** 1.4)
        const g = ease(ramp(t, CUE.gather + seeded(i, 2) * 1.6, CUE.gather + 2.6 + seeded(i, 2) * 1.9)), slot = SLOTS[(i * 59 + 11) % COUNT]!
        a.lerp(b.copy(FIGURE).add(o.position.set(slot[0], slot[1], (seeded(i, 8) - 0.5) * 0.6)), g)
        // the news arrives: they come down lit, slowly, turning, and sit on the stones around them
        const seat = seats[i]!, d0 = CUE.down + (lead ? 2.6 : seeded(i, 4) * 3.4), d = ramp(t, d0, d0 + (lead ? 4.6 : 4.4)), e = 1 - (1 - d) ** 2.2, spin = (1 - d) * 1.9
        if (t > CUE.down - 1.5) { b.set(seat.x + Math.cos(an + d * 3) * spin * (0.8 + r), seat.y + (1 - e) * (7 + seeded(i, 5) * 3), seat.z + Math.sin(an + d * 3) * spin * 0.8); a.copy(b) }
        if (lead && t > CUE.down - 5) { // the first one goes to her window, waits, and leads her out
          const w = ease(ramp(t, 15.8, 18.3)); a.set(window.x + (1 - w) * 0.5, window.y + (1 - w) * 1.7, window.z + (1 - w) * 0.6); a.lerp(b.set(seat.x, seat.y + Math.sin(e * Math.PI) * 0.8, seat.z), ease(ramp(t, 20.3, 24.4)))
        }
        const air = k < 0.02 ? 0 : (1 - g * 0.75) * (t > CUE.down - 1.5 ? 1 - e : 1)
        a.x += Math.sin(t * 0.5 + i * 1.3) * 0.14 * air; a.y += Math.sin(t * 0.8 + i * 2.1) * 0.09 * air
        here[i]!.copy(a); o.position.copy(a)
        const near = subject === null || i === subject ? 1 : ease(ramp(a.distanceTo(eye), 1.5, 2.8)), size = (lead ? 1.25 - 0.45 * ramp(t, 14, 16) + 0.12 * ramp(t, 22, 24) : (0.95 + seeded(i, 7) * 0.2) * (t > CUE.down - 1.5 ? 0.74 : 1)) * (1 - g * 0.05 * (t < CUE.down - 1.5 ? 1 : 0)) * born * near
        o.rotation.set(Math.sin(t * 0.7 + i) * 0.09 * air, (lead ? 0.2 - 0.2 * ramp(t, 14, 16) : (seeded(i, 6) - 0.5) * 1.1) + Math.sin(t * 0.25 + i * 1.9) * 0.3 * air, Math.cos(t * 0.6 + i * 1.7) * 0.09 * air)
        o.scale.setScalar(Math.max(1e-4, size)); o.updateMatrix(); mesh.setMatrixAt(i, o.matrix)
        const pulse = t < CUE.down - 1.5 ? 1 + 1.1 * Math.max(0, 1 - Math.abs(t - CUE.flash) / 0.7) : 1
        bright.setX(i, born * pulse); home.setX(i, lead ? ease(ramp(t, CUE.down + 6.0, CUE.down + 7.6)) : ease(ramp(t, d0 + 3, d0 + 5)))
        const low = Math.max(0, 1 - Math.max(0, a.y - 0.24) / 1.5) * born * (t > CUE.down - 1.5 || k < 0.4 ? 1 : 0); o.position.y = 0.036; o.rotation.set(0, 0, 0); o.scale.setScalar(Math.max(1e-4, low * 1.35)); o.updateMatrix(); pool.setMatrixAt(i, o.matrix)
      }
      mesh.instanceMatrix.needsUpdate = pool.instanceMatrix.needsUpdate = bright.needsUpdate = home.needsUpdate = true
      const down = ease(ramp(t, CUE.down + 1.6, CUE.landed - 0.4)), first = here[0]!
      lamps[0]!.position.set(first.x, first.y - 0.1, first.z + 0.16); lamps[0]!.intensity = 2.1 * (t < CUE.gather ? 1 : t > 15.8 ? 0.85 : 0)
      ;[[-1.1, 1.5], [2.0, 1.4], [0.45, 2.3]].forEach(([x, z], i) => { lamps[i + 1]!.position.set(x!, 0.75, z!); lamps[i + 1]!.intensity = 3.4 * down })
    },
  }
}
