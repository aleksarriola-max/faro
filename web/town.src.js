// The town at night, in 3D. It plays faro/static/night.json, a recording of the real agent.
// Everything on screen is a function of the minute, so the visitor can move through the night in both directions.
// Build: see web/build.sh
import {
  AdditiveBlending, BufferAttribute, BufferGeometry, Color, ConeGeometry, DirectionalLight, DoubleSide, Fog, Group, HemisphereLight, InstancedMesh, LatheGeometry, MathUtils, Matrix4,
  Mesh, MeshBasicMaterial, MeshLambertMaterial, PerspectiveCamera, PlaneGeometry, Points, QuadraticBezierCurve3, Scene, ShaderMaterial, SphereGeometry, SpotLight, TubeGeometry, Vector2, Vector3, WebGLRenderer, BackSide,
} from "three";

const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const V = (x, y, z) => new Vector3(x, z, -y);  // the coast was modelled with z up
function dice(seed) { let s = seed; return () => { s = (s * 16807) % 2147483647; return s / 2147483647; }; }

function ground(x, y) {
  const d = x - (1.6 + 0.9 * Math.sin(y * 0.42 + 0.6) + 0.35 * Math.sin(y * 1.3));
  let h = d < -0.5 ? -0.6 : 0.25 + Math.max(0, d) * 0.30 + 0.32 * Math.sin(x * 0.7 + y * 0.45) * Math.min(1, Math.max(0, d) / 4);
  if (d > 0) h += 0.004 * d * d * (0.7 + 0.3 * Math.sin(y * 0.3));
  const rx = x + 5.2, ry = y + 1.4;
  return Math.max(h, 1.25 - 0.42 * (rx * rx * 0.55 + ry * ry * 0.8) + 0.22 * Math.sin(3.1 * x) * Math.cos(2.7 * y));
}

class Shape {  // loose triangles with a color each: one draw call for the whole town
  constructor() { this.p = []; this.c = []; }
  tri(a, b, c, color) { for (const v of [a, b, c]) { this.p.push(v.x, v.y, v.z); this.c.push(color.r, color.g, color.b); } }
  quad(a, b, c, d, color) { this.tri(a, b, c, color); this.tri(a, c, d, color); }
  mesh(material) {
    const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(new Float32Array(this.p), 3)); g.setAttribute("color", new BufferAttribute(new Float32Array(this.c), 3));
    g.computeVertexNormals(); return new Mesh(g, material);
  }
}

export function town(canvas, night, options) {
  const { calm = false, onFrame = () => {} } = options;
  const gl = new WebGLRenderer({ canvas, antialias: true, powerPreference: "low-power" });
  const scene = new Scene(), cam = new PerspectiveCamera(36, 1, 0.1, 200), rnd = dice(7);
  scene.fog = new Fog(0x0b2334, 34, 88);
  const flat = new MeshLambertMaterial({ vertexColors: true, flatShading: true, side: DoubleSide });

  // land
  const land = new Shape(), nx = 104, ny = 140, pts = [], grass = [new Color("#3d6358"), new Color("#2c4a52")], rock = new Color("#52636c");
  for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) {
    const x = -8.5 + 46 * i / nx + (rnd() - 0.5) * 0.16, y = -34 + 70 * j / ny + (rnd() - 0.5) * 0.16; pts.push(V(x, y, ground(x, y) + (rnd() - 0.5) * 0.1));
  }
  const n1 = new Vector3(), n2 = new Vector3();
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const a = j * (nx + 1) + i;
    for (const [p, q, r] of [[a, a + 1, a + nx + 2], [a, a + nx + 2, a + nx + 1]]) {
      n1.subVectors(pts[q], pts[p]).cross(n2.subVectors(pts[r], pts[p])).normalize();
      if (Math.max(pts[p].y, pts[q].y, pts[r].y) < -0.4) continue;
      land.tri(pts[p], pts[q], pts[r], Math.abs(n1.y) < 0.8 || pts[p].y < 0.3 ? rock : grass[rnd() < 0.6 ? 0 : 1]);
    }
  }
  scene.add(land.mesh(flat));

  // houses
  const WALL = ["#d9dfe0", "#c5d3d8", "#e2d3bd", "#b7c6cf", "#d3b9a6"].map((c) => new Color(c)), ROOF = ["#8a4a3c", "#6e3d3a", "#4d5f6e", "#9a5b45"].map((c) => new Color(c));
  const spots = [], N = night.houses;
  for (let k = 0; k < 40000 && spots.length < N; k++) {
    const x = 3 + rnd() * 18.5, y = -9.5 + rnd() * 33, z = ground(x, y);
    if (z < 0.55 || spots.some((s) => (s.x - x) ** 2 + (s.y - y) ** 2 < 1.75)) continue;
    spots.push({ x, y, z, w: 0.82 + rnd() * 0.33, d: 0.66 + rnd() * 0.24, h: 0.6 + rnd() * 0.45, r: (rnd() < 0.33 ? Math.PI / 2 : 0) + (rnd() - 0.5) * 0.32 });
  }
  const town = new Shape(), panes = [], tops = [];
  spots.forEach((s, k) => {
    const c = Math.cos(s.r), n = Math.sin(s.r), at = (x, y, z) => V(s.x + x * c - y * n, s.y + x * n + y * c, s.z + z), a = s.w / 2, b = s.d / 2, h = s.h, g = h + 0.3 + rnd() * 0.15, w = WALL[k % 5], f = ROOF[(k * 7) % 4], e = 0.09;
    const q = [[-a, -b], [a, -b], [a, b], [-a, b]].map(([x, y]) => [at(x, y, -0.7), at(x, y, h)]);
    for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; town.quad(q[i][0], q[j][0], q[j][1], q[i][1], w); }
    town.tri(q[1][1], q[2][1], at(a, 0, g), w); town.tri(q[3][1], q[0][1], at(-a, 0, g), w);
    const l = h - e * 0.7, r1 = at(-a - e, 0, g + 0.06), r2 = at(a + e, 0, g + 0.06);
    town.quad(at(-a - e, -b - e, l), at(a + e, -b - e, l), r2, r1, f); town.quad(r1, r2, at(a + e, b + e, l), at(-a - e, b + e, l), f);
    const pane = (u, side) => {
      const o = 0.014, W = 0.085, H = 0.12, m = h * 0.55, P = side % 2 ? (d, v) => at(side === 1 ? a + o : -a - o, u + d, m + v) : (d, v) => at(u + d, side === 0 ? -b - o : b + o, m + v);
      panes.push([k, P(-W, -H), P(W, -H), P(W, H), P(-W, H)]);
    };
    for (const side of [0, 1, 2, 3]) for (const u of [-1, 1]) pane(u * (side % 2 ? b : a) * 0.48, side);
    tops.push(at(0, 0, g + 0.25)); s.mid = at(0, 0, h * 0.6);
  });
  scene.add(town.mesh(flat));

  // windows and their glow
  const winPos = [], winHouse = [];
  for (const [k, a, b, c, d] of panes) for (const v of [a, b, c, a, c, d]) { winPos.push(v.x, v.y, v.z); winHouse.push(k); }
  const winGeo = new BufferGeometry(), winCol = new BufferAttribute(new Float32Array(winPos.length), 3);
  winGeo.setAttribute("position", new BufferAttribute(new Float32Array(winPos), 3)); winGeo.setAttribute("color", winCol);
  scene.add(new Mesh(winGeo, new MeshBasicMaterial({ vertexColors: true, side: DoubleSide, fog: false })));
  const glowGeo = new BufferGeometry(), glowCol = new BufferAttribute(new Float32Array(N * 3), 3), glowSize = new BufferAttribute(new Float32Array(N), 1);
  glowGeo.setAttribute("position", new BufferAttribute(new Float32Array(spots.flatMap((s) => [s.mid.x, s.mid.y, s.mid.z])), 3)); glowGeo.setAttribute("color", glowCol); glowGeo.setAttribute("size", glowSize);
  const glowMat = new ShaderMaterial({
    transparent: true, depthWrite: false, depthTest: false, blending: AdditiveBlending, uniforms: { px: { value: 1 } },
    vertexShader: "attribute vec3 color; attribute float size; varying vec3 c; uniform float px; void main(){ c = color; vec4 p = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * p; gl_PointSize = size * px / -p.z; }",
    fragmentShader: "varying vec3 c; void main(){ float d = 1. - min(1., length(gl_PointCoord - .5) * 2.); gl_FragColor = vec4(c * pow(d, 2.6), 1.); }",
  });
  const glow = new Points(glowGeo, glowMat); glow.frustumCulled = false; scene.add(glow);

  // trees
  const trees = [], m4 = new Matrix4();
  for (let i = 0; i < 520; i++) {
    const x = 3.4 + rnd() * 30, y = -30 + rnd() * 62, z = ground(x, y);
    if (z > 0.6 && !spots.some((s) => (s.x - x) ** 2 + (s.y - y) ** 2 < 0.7)) trees.push([x, y, z, 0.16 + rnd() * 0.17]);
  }
  const wood = new InstancedMesh(new ConeGeometry(1, 3, 7), new MeshLambertMaterial({ color: "#2f5b4d", flatShading: true }), trees.length);
  trees.forEach(([x, y, z, r], i) => { const p = V(x, y, z + r * 1.5 + 0.05); m4.makeScale(r, r, r).setPosition(p); wood.setMatrixAt(i, m4); }); scene.add(wood);

  // boats
  const boats = [[-0.6, -4.6, 0.5], [-2.2, 3.4, 2.2], [-4.4, 8.8, 1.1], [-8.6, -6.2, 0.2]].map(([x, y, r], i) => {
    const b = new Shape(), P = (a, c, z) => new Vector3(a, z, -c), hull = [WALL[2], ROOF[0], WALL[1], ROOF[3]][i], A = P(-0.55, 0, 0.17), L = [P(-0.3, -0.18, 0.15), P(0.38, -0.16, 0.15)], R = [P(-0.3, 0.18, 0.15), P(0.38, 0.16, 0.15)], K = [P(-0.3, 0, -0.07), P(0.32, 0, -0.07)];
    b.tri(A, L[0], K[0], hull); b.tri(A, R[0], K[0], hull); b.quad(L[0], L[1], K[1], K[0], hull); b.quad(R[0], R[1], K[1], K[0], hull); b.tri(L[1], R[1], K[1], hull); b.quad(L[0], L[1], R[1], R[0], WALL[2]); b.tri(A, L[0], R[0], WALL[2]);
    const m = b.mesh(flat); m.position.copy(V(x, y, 0)); m.rotation.y = r; scene.add(m); return m;
  });

  // lighthouse
  const LX = -5.2, LY = -1.4, base = ground(LX, LY) - 0.15, H = 4.6, house = new Group(); house.position.copy(V(LX, LY, 0)); scene.add(house);
  const lathe = (profile, color, n = 26) => { const m = new Mesh(new LatheGeometry(profile.map(([r, z]) => new Vector2(r, z)), n), new MeshLambertMaterial({ color, side: DoubleSide })); house.add(m); return m; };
  const rad = (t) => 0.62 - 0.24 * t, top = base + H;
  for (let k = 0; k < 5; k++) lathe([[rad(k / 5), base + H * k / 5], [rad((k + 1) / 5), base + H * (k + 1) / 5]], k % 2 ? "#1a4568" : "#eef2f2");
  lathe([[0.3, top], [0.62, top + 0.02], [0.62, top + 0.13], [0.3, top + 0.13]], "#1a4568"); lathe([[0.42, top + 0.66], [0.4, top + 0.72], [0.06, top + 1.08], [0.03, top + 1.3]], "#1a4568");
  const lamp = new Mesh(new SphereGeometry(0.27, 16, 12), new MeshBasicMaterial({ color: "#ffe9b0", fog: false })); lamp.position.y = top + 0.38; house.add(lamp);
  const pivot = new Group(); pivot.position.copy(lamp.position); house.add(pivot);
  const beamGeo = new LatheGeometry([new Vector2(0.1, 0), new Vector2(2.5, 36)], 32, 0, Math.PI * 2); beamGeo.rotateZ(-Math.PI / 2);
  const beam = new Mesh(beamGeo, new ShaderMaterial({
    transparent: true, depthWrite: false, side: DoubleSide, blending: AdditiveBlending, uniforms: { power: { value: 1 } },
    vertexShader: "varying float x; varying vec3 n, v; void main(){ x = position.x; vec4 p = modelViewMatrix * vec4(position, 1.); n = normalize(normalMatrix * normal); v = normalize(-p.xyz); gl_Position = projectionMatrix * p; }",
    fragmentShader: "uniform float power; varying float x; varying vec3 n, v; void main(){ float e = pow(abs(dot(normalize(n), normalize(v))), 2.6); gl_FragColor = vec4(vec3(1., .85, .52) * e * power * .62 * pow(max(0., 1. - x / 25.), 1.4), 1.); }",
  })); pivot.add(beam);
  const spot = new SpotLight("#ffcf86", 900, 34, 0.13, 0.8, 1.5); pivot.add(spot, spot.target); spot.target.position.set(10, 0, 0);
  const flareGeo = new BufferGeometry(); flareGeo.setAttribute("position", new BufferAttribute(new Float32Array([0, 0, 0]), 3)); flareGeo.setAttribute("color", new BufferAttribute(new Float32Array([1, 0.82, 0.5]), 3)); flareGeo.setAttribute("size", new BufferAttribute(new Float32Array([5.5]), 1));
  const flare = new Points(flareGeo, glowMat); flare.position.copy(lamp.position); house.add(flare);

  // sea, sky, stars
  const sea = new Mesh(new PlaneGeometry(120, 120, 110, 110).rotateX(-Math.PI / 2), new ShaderMaterial({
    uniforms: { time: { value: 0 }, dawn: { value: 0 }, turn: { value: 0 } }, extensions: { derivatives: true },
    vertexShader: "uniform float time; varying vec3 w; float h(vec2 p){ return .06 * sin(p.x * 1.4 + time * .9) + .05 * sin(p.y * 1.9 - time * .7 + p.x * .5) + .035 * sin((p.x + p.y) * 3.1 + time * 1.3); } void main(){ vec4 p = modelMatrix * vec4(position, 1.); p.y += h(p.xz); w = p.xyz; gl_Position = projectionMatrix * viewMatrix * p; }",
    fragmentShader: `uniform float time, dawn, turn; varying vec3 w;
      void main(){ vec3 n = normalize(cross(dFdx(w), dFdy(w))); if (n.y < 0.) n = -n; vec3 v = normalize(cameraPosition - w), r = reflect(-v, n); float f = .06 + .94 * pow(1. - max(0., dot(n, v)), 4.);
      vec3 deep = mix(vec3(.003, .017, .034), vec3(.16, .30, .38), dawn), sky = mix(vec3(.014, .055, .098), vec3(1., .66, .42), dawn), c = mix(deep, sky, f * .85);
      c += vec3(.55, .75, .95) * pow(max(0., dot(r, normalize(vec3(-.35, .55, -.75)))), 60.) * .5 * (1. - dawn);
      vec2 q = w.xz - vec2(-5.2, 1.4); float d = length(q), a = abs(atan(sin(atan(-q.y, q.x) - turn), cos(atan(-q.y, q.x) - turn)));
      c += vec3(1., .74, .38) * (.10 * exp(-d * .22) + .16 * exp(-a * a * 90.) * exp(-d * .06)) * (.5 + .9 * n.x * n.x * 40.) * (1. - dawn * .8);
      float fog = smoothstep(34., 74., length(cameraPosition - w)); gl_FragColor = vec4(mix(c, mix(vec3(.016, .062, .108), vec3(1., .70, .46), dawn), fog), 1.);
      #include <colorspace_fragment>
      }`,
  })); sea.position.set(-6, 0, -8); scene.add(sea);
  const sky = new Mesh(new SphereGeometry(95, 24, 16), new ShaderMaterial({
    side: BackSide, depthWrite: false, uniforms: { dawn: { value: 0 } }, vertexShader: "varying vec3 p; void main(){ p = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }",
    fragmentShader: `uniform float dawn; varying vec3 p; void main(){ float h = max(0., normalize(p).y); vec3 n = mix(vec3(.016, .062, .108), vec3(.0025, .011, .027), smoothstep(0., .42, h)), d = mix(vec3(1., .70, .46), vec3(.30, .52, .66), smoothstep(0., .42, h)); gl_FragColor = vec4(mix(n, d, dawn), 1.);
      #include <colorspace_fragment>
      }`,
  })); scene.add(sky);
  const st = [], sc = [], sz = [];
  for (let i = 0; i < 900; i++) { const a = rnd() * Math.PI * 2, e = 0.03 + rnd() * 1.1, b = 0.35 + rnd() * 0.65; st.push(88 * Math.cos(e) * Math.cos(a), 88 * Math.sin(e), 88 * Math.cos(e) * Math.sin(a)); sc.push(b * 0.85, b * 0.93, b); sz.push(0.22 + rnd() * rnd() * 0.75); }
  const starGeo = new BufferGeometry(); starGeo.setAttribute("position", new BufferAttribute(new Float32Array(st), 3)); starGeo.setAttribute("color", new BufferAttribute(new Float32Array(sc), 3)); starGeo.setAttribute("size", new BufferAttribute(new Float32Array(sz), 1));
  const starMat = glowMat.clone(); starMat.depthTest = true; starMat.uniforms = { px: glowMat.uniforms.px, on: { value: 1 } }; starMat.fragmentShader = "uniform float on; " + glowMat.fragmentShader.replace("pow(d, 2.6)", "on * smoothstep(0., .7, d)");
  scene.add(new Points(starGeo, starMat));

  const hemi = new HemisphereLight("#7fb0d6", "#16303f", 1.15), moon = new DirectionalLight("#a8cdf0", 1.5); moon.position.set(-14, 22, 10); scene.add(hemi, moon);

  // lines between families
  const arcs = night.links.map((l) => {
    const a = tops[night.people[l.a].h], b = tops[night.people[l.b].h], mid = a.clone().lerp(b, 0.5); mid.y += 1.6 + a.distanceTo(b) * 0.42;
    const g = new TubeGeometry(new QuadraticBezierCurve3(a, mid, b), 48, 0.055, 5), m = new MeshBasicMaterial({ transparent: true, blending: AdditiveBlending, depthWrite: false, fog: false }), t = new Mesh(g, m);
    t.visible = false; scene.add(t); return { ...l, mesh: t, count: g.index.count, seg: g.index.count / 48 };
  });

  // who lives where, and when they wrote
  const people = night.people.map((p, i) => ({ ...p, i, first: p.e[0][0] })), byHouse = new Map(people.map((p) => [p.h, p]));
  const linksOf = people.map((p) => arcs.filter((l) => l.a === p.i || l.b === p.i));
  const C = { safe: new Color("#ffb648"), search: new Color("#7fc0ff"), danger: new Color("#ff4a36"), other: new Color("#d9b27a"), gold: new Color("#ffd257"), shut: new Color("#2f9b84"), off: new Color("#142631") }, tmp = new Color();
  function light(p, t, clock) {  // [color, strength] of a house at minute t
    if (!p || t < p.first) return [C.off, 0];
    let color = C[p.k], power = 1;
    const born = 1 + 1.6 * (1 - smooth(p.first, p.first + 14, t));
    if (p.k === "search") power = 0.75 + 0.25 * Math.sin(clock * 2.4 + p.i);
    if (p.k === "danger") power = t < p.first + 70 ? 1.1 + 0.7 * Math.sin(clock * 6) : 0.9;
    for (const l of linksOf[p.i]) {
      if (l.u === null || t < l.u) continue;
      if (l.r === "no") { if (l.b === p.i) { color = C.shut; power = 0.55; } } else { color = C.gold; power = 1.15 + 0.9 * (1 - smooth(l.u, l.u + 26, t)); }
    }
    return [color, power * born];
  }

  // camera
  const HOME = { eye: V(-18.5, -23, 8.6), look: V(4.4, 4.6, 2.2) }, eye = HOME.eye.clone(), look = HOME.look.clone(), wantEye = new Vector3(), wantLook = new Vector3();
  let azimuth = 0, wantAz = 0, lift = 0, wantLift = 0, chosen = null, width = 0, height = 0;
  function size() {
    const w = canvas.clientWidth, h = canvas.clientHeight; if (!w || !h || (w === width && h === height)) return; width = w; height = h;
    gl.setPixelRatio(Math.min(ratio, devicePixelRatio)); gl.setSize(w, h, false); cam.aspect = w / h; cam.fov = w / h < 0.8 ? 52 : w / h < 1.3 ? 44 : 36; cam.updateProjectionMatrix(); glowMat.uniforms.px.value = gl.domElement.height * 0.5 / Math.tan(MathUtils.degToRad(cam.fov / 2)) ;
  }
  let ratio = 1.75, slow = 0, last = 0, clock = 0;
  function render(minute, now) {
    const dt = Math.min(0.1, (now - last) / 1000 || 0.016); last = now; if (!calm) clock += dt;
    if (dt > 0.045 && ++slow > 50 && ratio > 1) { ratio = 1; slow = 0; width = 0; }
    size();
    const dawn = smooth(night.minutes - 125, night.minutes, minute), turn = calm ? 0.35 : clock * 0.42;
    for (let h = 0; h < N; h++) {
      const [c, p] = light(byHouse.get(h), minute, clock), day = 1 - dawn * 0.55; tmp.copy(c).multiplyScalar(p ? 0.9 + p * 0.45 : 0.6);
      for (let i = h * 48; i < h * 48 + 48; i++) winCol.setXYZ(i, tmp.r, tmp.g, tmp.b);
      glowCol.setXYZ(h, c.r * p * 0.42 * day, c.g * p * 0.42 * day, c.b * p * 0.42 * day); glowSize.setX(h, p ? (1.5 + Math.min(2.2, p) * 0.75) * (chosen !== null && people[chosen].h === h ? 1.9 + 0.35 * Math.sin(clock * 3) : 1) : 0);
    }
    winCol.needsUpdate = glowCol.needsUpdate = glowSize.needsUpdate = true;
    for (const l of arcs) {
      const near = chosen === null || chosen === l.a || chosen === l.b; let from = 0, to = 0, alpha = 0;
      if (minute >= l.t) {
        const ask = smooth(l.t, l.t + 9, minute); to = ask; alpha = 0.32; l.mesh.material.color.copy(C.search);
        if (l.u !== null && minute >= l.u) {
          if (l.r === "no") { to = 1 - smooth(l.u, l.u + 16, minute); alpha = 0.4 * to; l.mesh.material.color.copy(C.shut); }
          else { to = 1; from = 1 - smooth(l.u, l.u + 12, minute); alpha = 1 - 0.86 * smooth(l.u + 16, l.u + 75, minute); l.mesh.material.color.copy(C.gold); }
        }
      }
      l.mesh.visible = alpha > 0.01 && to > from; l.mesh.material.opacity = alpha * (near ? 1 : 0.15) * (1 - dawn * 0.35); const a = Math.floor(from * 48) * l.seg; l.mesh.geometry.setDrawRange(a, Math.ceil(to * 48) * l.seg - a);
    }
    pivot.rotation.set(0, turn, -0.03); beam.material.uniforms.power.value = 1 - dawn; spot.intensity = 900 * (1 - dawn);
    sea.material.uniforms.time.value = clock; sea.material.uniforms.dawn.value = sky.material.uniforms.dawn.value = dawn; sea.material.uniforms.turn.value = turn; starMat.uniforms.on.value = 1 - dawn;
    scene.fog.color.setRGB(0.016 + dawn * 0.8, 0.062 + dawn * 0.5, 0.108 + dawn * 0.27); hemi.intensity = 0.62 + dawn * 1.6; hemi.color.setRGB(0.21 + dawn * 0.75, 0.43 + dawn * 0.25, 0.67 - dawn * 0.2); moon.intensity = 0.85 + dawn * 2.2; moon.color.setRGB(0.39 + dawn * 0.61, 0.61, 0.87 - dawn * 0.45); moon.position.set(-14 - dawn * 12, 22 - dawn * 12, 10);
    boats.forEach((b, i) => { b.position.y = 0.05 + 0.045 * Math.sin(clock * 1.1 + i * 2); b.rotation.z = 0.05 * Math.sin(clock * 0.9 + i); });
    // the camera breathes, follows the hand, and comes close to the house that was chosen
    azimuth += (wantAz - azimuth) * Math.min(1, dt * 5); lift += (wantLift - lift) * Math.min(1, dt * 5);
    const p = chosen === null ? null : spots[people[chosen].h].mid, tall = cam.aspect < 0.8;
    wantLook.copy(p || HOME.look); if (tall && !p) wantLook.x -= 1.5; wantEye.copy(HOME.eye); if (p) wantEye.lerp(p, 0.52).add(n1.set(0, 1.6, 0)); if (p && tall) wantLook.y -= 1.9; else if (p) wantLook.add(n1.set(2.2, 0, 1.2));
    n1.subVectors(wantEye, wantLook).applyAxisAngle(n2.set(0, 1, 0), azimuth + (calm ? 0 : 0.10 * Math.sin(clock * 0.11))); n1.y += lift; wantEye.addVectors(wantLook, n1); wantEye.y = Math.max(2.2, wantEye.y);
    const k = calm || !render.began ? 1 : Math.min(1, dt * 2.4); render.began = true; eye.lerp(wantEye, k); look.lerp(wantLook, k); cam.position.copy(eye); cam.lookAt(look); sky.position.copy(eye);
    gl.render(scene, cam); onFrame(minute);
  }

  const v = new Vector3();
  function near(x, y, minute) {  // the lit house closest to a touch
    let best = null, least = 30;
    for (const p of people) { if (minute < p.first) continue; v.copy(spots[p.h].mid).project(cam); if (v.z > 1) continue; const d = Math.hypot((v.x + 1) / 2 * width - x, (1 - v.y) / 2 * height - y); if (d < least) { least = d; best = p.i; } }
    return best;
  }
  return { render, near, choose: (i) => { chosen = i; }, turn: (dx, dy) => { wantAz = MathUtils.clamp(wantAz - dx * 0.005, -0.75, 0.75); wantLift = MathUtils.clamp(wantLift + dy * 0.03, -4, 7); }, links: arcs, people, linksOf };
}
