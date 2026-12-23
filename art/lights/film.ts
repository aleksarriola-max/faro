import * as THREE from "three"
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js"
import { CAST, createActor, type Actor, type Clip, type Who } from "./actors"
import { COUNT, createLights, CUE, ease, ramp, seeded } from "./lights"
import { createPost } from "./post"
// The film: a father and his girl send one light, the whole town sends theirs, somebody opens her shutters, and the lights come down around a family.
// Everything is a function of the second, so any frame can be drawn again.
export const LENGTH = 35.5
const C = (h: string) => new THREE.Color(h), V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z), lerp = (a: number, b: number, k: number) => a + (b - a) * k
const NOISE = `float h31(vec3 p) { p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float vnoise(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(mix(h31(i), h31(i + vec3(1,0,0)), f.x), mix(h31(i + vec3(0,1,0)), h31(i + vec3(1,1,0)), f.x), f.y), mix(mix(h31(i + vec3(0,0,1)), h31(i + vec3(1,0,1)), f.x), mix(h31(i + vec3(0,1,1)), h31(i + vec3(1,1,1)), f.x), f.y), f.z); }`

export async function createFilm(canvas: HTMLCanvasElement, W: number, H: number) {
  const [gltf, info] = await Promise.all([new GLTFLoader().loadAsync("village.glb"), fetch("village.json").then((r) => r.json()) as Promise<{ chimneys: number[][]; spots: number[][]; window: { x: number; y: number; w: number; h: number }; hero: { x: number; z: number }; lighthouse: number[] }>])
  const parts = new Map([...gltf.scene.children].map((o) => [o.name, o]))
  const gl = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true }); gl.setPixelRatio(1); gl.setSize(W, H, false)
  gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFShadowMap; gl.toneMapping = THREE.NeutralToneMapping; gl.toneMappingExposure = 1.06; gl.localClippingEnabled = true
  const post = createPost(gl); post.resize(W, H)
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, W / H, 0.2, 160), time = { value: 0 }, dawn = { value: 0 }
  scene.fog = new THREE.Fog("#12305c", 26, 90)
  const skyShader = (extra: string) => new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { time }, vertexShader: "varying vec3 d; void main() { d = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }", fragmentShader: `varying vec3 d; uniform float time; ${NOISE}
    void main() { vec3 v = normalize(d); vec3 c = mix(vec3(.075, .19, .40), vec3(.012, .03, .105), pow(clamp(v.y * 1.25, 0., 1.), .6)); c = mix(c, vec3(.03, .075, .16), smoothstep(0., -.3, v.y)); ${extra} gl_FragColor = vec4(c, 1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    }` })
  const dome = new THREE.Mesh(new THREE.SphereGeometry(120, 40, 24), skyShader(`float cl = vnoise(v * vec3(3., 9., 3.) + 2.) * .6 + vnoise(v * vec3(8., 22., 8.)) * .4; c += vec3(.05, .085, .15) * smoothstep(.5, .85, cl) * smoothstep(.0, .25, v.y) * .7;
      vec3 g = v * 150.; vec3 id = floor(g); float st = step(.9965, h31(id)); float tw = .6 + .4 * sin(time * 2. + h31(id + 3.) * 40.); c += vec3(.8, .9, 1.) * st * tw * smoothstep(.5, .1, length(fract(g) - .5)) * smoothstep(.02, .2, v.y) * (1. - smoothstep(.5, .85, cl) * .8) * 1.4;
      vec3 m = normalize(vec3(.42, .5, -.75)); float md = distance(v, m); c += vec3(1., .96, .85) * (smoothstep(.034, .031, md) * 1.1 + .07 * exp(-md * 9.));`))
  scene.add(dome)
  const envScene = new THREE.Scene(); envScene.add(new THREE.Mesh(new THREE.SphereGeometry(10, 24, 16), skyShader("c *= 2.1;"))); scene.environment = new THREE.PMREMGenerator(gl).fromScene(envScene, 0.02).texture; scene.environmentIntensity = 0.95
  const moon = new THREE.DirectionalLight("#a8c4ff", 1.5), toMoon = V(0.5, 0.78, 0.42).normalize(); moon.castShadow = true; moon.shadow.mapSize.set(4096, 4096); moon.shadow.bias = -0.0008; moon.shadow.normalBias = 0.03; moon.shadow.radius = 3; scene.add(moon, moon.target)

  const paint = (o: THREE.MeshStandardMaterialParameters, color = "") => {
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.84, metalness: 0, ...o })
    m.onBeforeCompile = (s) => {
      s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vAt;").replace("#include <project_vertex>", "#include <project_vertex>\nvAt = (modelMatrix * vec4(transformed, 1.)).xyz;")
      s.fragmentShader = s.fragmentShader.replace("#include <common>", `#include <common>\nvarying vec3 vAt;\n${NOISE}`).replace("#include <color_fragment>", `#include <color_fragment>\nfloat baked = 1., wet = 0.;\n#ifdef USE_COLOR_ALPHA\nbaked = vColor.a; diffuseColor.a = opacity;\n#endif\n${color}`)
        .replace("#include <roughnessmap_fragment>", "#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, .12, wet);").replace("#include <aomap_fragment>", "reflectedLight.indirectDiffuse *= baked * (.45 + .55 * baked); reflectedLight.indirectSpecular *= baked; reflectedLight.directDiffuse *= mix(1., baked, .22);")
    }
    m.customProgramCacheKey = () => color; return m
  }
  const windowOf = (all = false) => new THREE.ShaderMaterial({ uniforms: { on: { value: 0.5 } }, vertexShader: "attribute vec4 color; varying vec3 c, at; void main() { c = color.rgb; vec4 w = modelMatrix * vec4(position, 1.); at = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }", fragmentShader: `varying vec3 c, at; uniform float on; ${NOISE}
    void main() { float lit = ${all ? "1." : "step(.42, h31(floor(at * vec3(.9, .8, .9))))"}; gl_FragColor = vec4(mix(vec3(.035, .06, .11), c * vec3(2.2, 1.45, .75) * .92, clamp(on * mix(.25, 1., lit), 0., 1.5)), 1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    }` })
  const glow = windowOf(), hero = windowOf(true)
  const lampMat = new THREE.MeshBasicMaterial({ vertexColors: true }); lampMat.color.setScalar(3)
  const beacon = new THREE.MeshBasicMaterial({ color: "#fff0c4" }); beacon.color.multiplyScalar(5)
  const materials: Record<string, THREE.Material> = {
    matte: paint({}, "diffuseColor.rgb *= .92 + .15 * vnoise(vAt * vec3(3.1, 1.3, 3.1)) - .06 * step(.8, vnoise(vAt * 23.)); wet = .35 * smoothstep(.35, .0, vAt.y);"), green: paint({ roughness: 0.6 }), satin: paint({ roughness: 0.35, metalness: 0.55 }),
    cobble: paint({ roughness: 0.62 }, "diffuseColor.rgb *= .62 + .3 * vnoise(vAt * 9.); wet = smoothstep(.42, .62, vnoise(vAt * vec3(.75, 1., 1.) + 4.));"), earth: paint({ roughness: 1 }, "diffuseColor.rgb *= .75 + .5 * vnoise(vAt * 4.);"),
    glow, glowhero: hero, lamp: lampMat, beacon, glass: new THREE.MeshStandardMaterial({ color: "#9fc4dd", roughness: 0.04, metalness: 0.7, transparent: true, opacity: 0.25, depthWrite: false }), water: new THREE.MeshStandardMaterial({ color: "#16344c", roughness: 0.08, metalness: 0.4 }),
    skin: paint({ roughness: 0.72 }), prop: paint({ roughness: 0.55 }),
  }
  for (const [name, o] of parts) if (name.startsWith("town_")) { const kind = name.slice(5); o.traverse((c) => { const m = c as THREE.Mesh; if (m.isMesh) { m.material = materials[kind]!; m.castShadow = kind === "matte" || kind === "satin" || kind === "green"; m.receiveShadow = true } }); scene.add(o) }
  const move = (n: string) => { const o = parts.get("move_" + n)!; o.traverse((c) => { const m = c as THREE.Mesh; if (m.isMesh) { m.material = materials.prop!; m.castShadow = m.receiveShadow = true } }); scene.add(o); return o }
  const shutL = move("shutterL"), shutR = move("shutterR"), door = move("door")
  const actors = {} as Record<Who, Actor>, momSkin = paint({ roughness: 0.72 })
  CAST.forEach((who, i) => { const root = parts.get("who_" + who)!; root.traverse((c) => { const m = c as THREE.Mesh; if (m.isMesh) m.material = who === "mom" ? momSkin : materials.skin! }); scene.add(root); actors[who] = createActor(who, root, i + 1) })
  const sill = new THREE.Plane(V(0, 1, 0), -info.window.y)

  // sea
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(220, 160, 1, 1).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ uniforms: { time, beam: { value: 0 } }, vertexShader: "varying vec3 w; void main() { vec4 p = modelMatrix * vec4(position, 1.); w = p.xyz; gl_Position = projectionMatrix * viewMatrix * p; }", fragmentShader: `uniform float time, beam; varying vec3 w; ${NOISE}
    float hh(vec2 p) { return vnoise(vec3(p * .9, time * .35)) * .6 + vnoise(vec3(p * 2.3 + 4., time * .6)) * .28 + vnoise(vec3(p * 6., time * .9)) * .12; }
    void main() { vec2 e = vec2(.06, 0.); float h = hh(w.xz); vec3 n = normalize(vec3(h - hh(w.xz + e), .16, h - hh(w.xz + e.yx))), v = normalize(cameraPosition - w), r = reflect(-v, n); float f = .05 + .95 * pow(1. - max(0., dot(n, v)), 4.);
      vec3 c = mix(vec3(.006, .022, .05), mix(vec3(.075, .19, .40), vec3(.02, .05, .15), clamp(r.y, 0., 1.)), f); c += vec3(.8, .9, 1.) * pow(max(0., dot(r, normalize(vec3(.42, .5, -.75)))), 90.) * .7;
      vec2 q = w.xz - vec2(-10.4, -9.5); float d = length(q), a = abs(atan(sin(atan(-q.y, q.x) - beam), cos(atan(-q.y, q.x) - beam))); c += vec3(1., .74, .38) * (.22 * exp(-d * .25) + .3 * exp(-a * a * 70.) * exp(-d * .05)) * (.4 + 1.2 * h);
      float fog = smoothstep(26., 100., length(cameraPosition - w)); gl_FragColor = vec4(mix(c, vec3(.055, .14, .3), fog), 1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    }` })); sea.position.set(0, -0.32, -20); scene.add(sea)
  // the real lighthouse's beam
  const pivot = new THREE.Group(); pivot.position.set(info.lighthouse[0]!, info.lighthouse[1]! + 6.8, info.lighthouse[2]!); scene.add(pivot)
  const cone = new THREE.LatheGeometry([new THREE.Vector2(0.12, 0), new THREE.Vector2(2.6, 38)], 40).rotateZ(-Math.PI / 2)
  pivot.add(new THREE.Mesh(cone, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, vertexShader: "varying float x; varying vec3 n, v; void main() { x = position.x; vec4 p = modelViewMatrix * vec4(position, 1.); n = normalize(normalMatrix * normal); v = normalize(-p.xyz); gl_Position = projectionMatrix * p; }", fragmentShader: "varying float x; varying vec3 n, v; void main() { float e = pow(abs(dot(normalize(n), normalize(v))), 2.4); gl_FragColor = vec4(vec3(1., .82, .5) * e * .5 * pow(max(0., 1. - x / 32.), 1.3), 1.); }" })))
  const smokeTex = (() => { const n = 32, d = new Uint8Array(n * n * 4); for (let i = 0; i < n * n; i++) { const r = Math.hypot((i % n) - 15.5, Math.floor(i / n) - 15.5) / 15.5; d.set([255, 255, 255, 255 * Math.max(0, 1 - r) ** 1.4], i * 4) } const t = new THREE.DataTexture(d, n, n); t.magFilter = t.minFilter = THREE.LinearFilter; t.needsUpdate = true; return t })()
  const smoke = info.chimneys.filter((_, i) => i % 3 === 0).flatMap((c, k) => Array.from({ length: 6 }, (_, i) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: smokeTex, transparent: true, depthWrite: false, color: "#6f83ad" })); scene.add(s); return { s, c, f: i / 6 + k * 0.17 } }))

  // where the lights start, and where they sit at the end
  const hands = V(0.4, 1.0, 1.12), HUG = { mom: [0.3, 0.62], dad: [0.62, 0.62], girl: [0.46, 0.86] } as const
  const friends: [Who, number, number, number][] = [["gran", -1.75, 1.55, 0.7], ["man", 2.95, 0.55, -0.8], ["teen", -1.35, -0.35, 0.5], ["woman", 2.95, 1.75, -0.9]]
  const starts = [...friends.map(([w, x, z, f]) => V(x + Math.sin(f) * 0.24, w === "gran" ? 0.86 : 0.98, z + Math.cos(f) * 0.24)), ...info.spots.map(([x, y, z]) => V(x!, y! + 0.6, z!)), ...info.spots.map(([x, y, z], i) => V(x! + seeded(i, 1) * 1.4 - 0.7, y! + 0.6, z! + 0.3))]
  const clear = (x: number, z: number) => z > -1.45 && z < 3.95 && Math.abs(x) < 4.7 && Math.hypot(x + 3.3, z - 0.55) > 1.2 && Math.hypot(x - 0.45, z - 0.7) > 0.95 && friends.every(([, a, b]) => Math.hypot(x - a, z - b) > 0.36) && !(x < -2 && z > 1.7 && z < 3) && !(x > 2.6 && z < -0.9) && !(x < -3.7 && z < 0.2) && Math.hypot(x - 3.9, z - 2.9) > 0.3
  const lights = createLights(scene, starts, hands, V(0.52, 0.22, 1.72), V(1.42, 1.16, -1.3), info.spots.slice(5).map(([x, y, z]) => V(x!, y! + 0.12, z!)), clear)

  /** The camera: each shot has a start and an end, and moves between them. */
  type Shot = { from: number; to: number; eye: [THREE.Vector3, THREE.Vector3]; aim: [THREE.Vector3, THREE.Vector3]; fov: [number, number]; blur: number; follow?: number }
  const shots: Shot[] = [
    { from: 0, to: 5.0, eye: [V(-1.6, 5.4, 13.5), V(1.05, 1.05, 4.15)], aim: [V(-1.6, 3.3, -3), V(0.42, 0.88, 0.9)], fov: [40, 30], blur: 1 },
    { from: 5.0, to: 9.4, eye: [V(1.05, 1.05, 4.15), V(1.6, 6.6, 6.0)], aim: [V(0.42, 0.95, 0.9), V(0.4, 7, 0)], fov: [30, 36], blur: 1, follow: 0 },
    { from: 9.4, to: 16.4, eye: [V(0.2, 6.4, 17), V(-0.4, 5.2, 21.5)], aim: [V(0.7, 9.2, -4), V(0.6, 9.6, -5)], fov: [44, 43], blur: 0 },
    { from: 16.4, to: 20.0, eye: [V(1.25, 1.0, 1.35), V(1.55, 1.12, 0.45)], aim: [V(2.02, 1.0, -2.05), V(2.02, 1.04, -2.05)], fov: [34, 30], blur: 0.4 },
    { from: 20.0, to: 24.6, eye: [V(-1.5, 1.25, 4.7), V(-0.55, 1.05, 4.0)], aim: [V(0.65, 0.85, -0.4), V(0.45, 0.78, 0.6)], fov: [34, 30], blur: 0.9 },
    { from: 24.6, to: 28.9, eye: [V(-0.55, 1.05, 4.0), V(0.95, 0.72, 3.75)], aim: [V(0.45, 0.78, 0.6), V(0.5, 0.5, 1.45)], fov: [30, 27], blur: 0.75 }, // the drawing is whole again
    { from: 28.9, to: LENGTH, eye: [V(0.95, 0.72, 3.75), V(-1.3, 4.6, 13.0)], aim: [V(0.5, 0.5, 1.45), V(-0.3, 2.9, -2)], fov: [27, 40], blur: 0.7 },
  ]
  const p = V(0, 0, 0), eye = V(0, 0, 0), aim = V(0, 0, 0)
  let last = -1
  const act = (t: number, dt: number) => {
    const put = (who: Who, x: number, z: number, face: number, clip: Clip, from: number, speed = 1, start?: readonly [number, number], hop = 0) => { // walks to a mark once its moment comes
      const a = actors[who]; a.root.visible = true
      if (start && t < from) { a.place(start[0], 0.03 + hop, start[1], face); a.stepped(0, dt, false) } else { a.root.position.y = 0.03; a.walkTo(x, z, face, speed, dt) }
      a.play(clip); a.lookTo(null)
    }
    const near = t < 5.6 ? "lift" : "gaze"
    if (t < 20.9) { put("dad", 0.06, 1.12, 1.25, near, 0, 1, [0.06, 1.12]); put("girl", 0.72, 1.2, -1.15, near, 0, 1, [0.72, 1.2]) }
    else { put("dad", HUG.dad[0], HUG.dad[1], -1.45, t > 22.9 ? "hug" : "idle", 21.2, 1.5); put("girl", HUG.girl[0], HUG.girl[1], t > 22.9 ? 0.05 : Math.PI, t > 22.9 ? "cling" : "cheer", 21.0, 1.7) }
    const inside = t < 20
    momSkin.clippingPlanes = inside ? [sill] : null
    if (inside) { const m = actors.mom; m.root.visible = t > 16; m.place(info.window.x, 0.47, lerp(info.hero.z - 0.12, info.hero.z + 0.13, ease(ramp(t, 17.35, 17.8))), -0.35); m.play("listen"); m.lookTo(t > 18 ? -0.6 : null); m.stepped(0, dt, false) }
    else put("mom", HUG.mom[0], HUG.mom[1], 1.45, t > 22.9 ? "hug" : "idle", 20.7, 1.45, [0.6, -1.95])
    if (t > 20 && t < 20.7) actors.mom.root.visible = false // still behind the door
    friends.forEach(([who, x, z, f], i) => put(who, x, z, t > 24 ? Math.atan2(0.45 - x, 0.6 - z) : f, t < CUE.free + 0.8 + (i + 1) * 0.35 ? "lift" : t > 25.5 && i % 2 ? "cheer" : t > 24.4 ? "idle" : "gaze", 0, 1, t < 0.1 ? [x, z] : undefined))
    for (const who of CAST) actors[who].update(dt, last < 0 || (who === "mom" && t < 16.2))
    const open = ease(ramp(t, 17.3, 18.7)), swing = 0.02 + open * 2.35; shutL.rotation.y = -swing; shutR.rotation.y = swing
    door.rotation.y = -1.9 * ease(ramp(t, 20.05, 20.8))
    hero.uniforms.on!.value = 0.12 + 1.15 * open; glow.uniforms.on!.value = 0.42 + 0.5 * ease(ramp(t, 22, 28))
  }
  return {
    /** Lets time pass without drawing. */
    step(t: number) { const dt = last < 0 ? 1 / 24 : Math.max(0.001, t - last); time.value = t; act(t, dt); last = t },
    /** Draws the film at one second. Frames must be asked for in order: people walk. */
    frame(t: number) {
      const dt = last < 0 ? 1 / 24 : Math.min(0.1, Math.max(0.001, t - last)); time.value = t
      act(t, dt); last = t
      const s = shots.find((x) => t < x.to) ?? shots.at(-1)!, raw = ramp(t, s.from, s.to), k = s.from === 0 ? 1 - (1 - raw) ** 2.6 : ease(raw)
      lights.update(t, eye, s.follow ?? (t > 20 ? -1 : null))
      eye.lerpVectors(s.eye[0], s.eye[1], k); aim.lerpVectors(s.aim[0], s.aim[1], k)
      if (s.follow !== undefined) { const l = lights.here[s.follow]!, w = ease(ramp(t, s.from, s.from + 1)); aim.lerp(p.set(l.x - 0.05, l.y, l.z), w); eye.lerp(p.set(l.x + 0.7 + raw * 0.9, l.y - 0.15 + raw * 0.5, l.z + 3.0 + raw * 0.9), w) }
      camera.position.copy(eye).add(p.set(Math.sin(t * 0.9) * 0.014, Math.sin(t * 1.3 + 1) * 0.01, 0)); camera.lookAt(aim)
      const dist = eye.distanceTo(aim); camera.near = Math.min(3, Math.max(0.15, dist * 0.08)); camera.far = 170; camera.fov = lerp(s.fov[0], s.fov[1], k); camera.updateProjectionMatrix(); camera.updateMatrixWorld(); dome.position.copy(eye)
      const close = dist < 9, r = close ? 6.5 : 19, sh = moon.shadow.camera; sh.left = sh.bottom = -r; sh.right = sh.top = r; sh.near = 1; sh.far = 80; sh.updateProjectionMatrix(); moon.target.position.set(close ? aim.x : 1, 0, close ? aim.z - 0.4 : -4); moon.position.copy(moon.target.position).addScaledVector(toMoon, 40); moon.target.updateMatrixWorld()
      const turn = 2.35 + t * 0.32; pivot.rotation.set(0, turn, -0.05); (sea.material as THREE.ShaderMaterial).uniforms.beam!.value = turn
      smoke.forEach(({ s: q, c, f }) => { const u = (t * 0.09 + f) % 1; q.position.set(c[0]! + u * 1.0, c[1]! + u * 1.4, c[2]!); q.scale.setScalar(0.14 + u * 0.8); q.material.opacity = Math.min(1, u * 8) * (1 - u) ** 1.4 * 0.28 })
      const u = post.uniforms; u.focus.value = dist; u.blur.value = s.blur * (s.from === 0 ? ramp(t, 1.6, 4) : 1); u.vignette.value = 0.3; u.bloom.value = 0.17
      post.render(scene, camera)
    },
  }
}
Object.assign(window, { createFilm, LENGTH, COUNT })
