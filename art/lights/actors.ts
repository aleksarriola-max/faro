import * as THREE from "three"

export const CAST = ["dad", "girl", "mom", "gran", "man", "teen", "woman"] as const
export type Who = (typeof CAST)[number]
export const SIZE: Record<Who, number> = { dad: 0.86, girl: 0.58, mom: 0.82, gran: 0.76, man: 0.88, teen: 0.74, woman: 0.83 }
const BONES = ["hips", "spine", "chest", "head", "armL", "foreL", "handL", "armR", "foreR", "handR", "legL", "shinL", "footL", "legR", "shinR", "footR"] as const
type Bone = (typeof BONES)[number]
type V3 = readonly [number, number, number]
/** A pose is the angle of a few joints. The rest hangs naturally. `up` lifts the body, `sad` turns the smile. */
type Pose = Partial<Record<Bone, V3>> & { up?: number; sad?: number; brow?: number }
export type Clip = "idle" | "talk" | "listen" | "read" | "worry" | "sad" | "cheer" | "wave" | "offer" | "firm" | "point" | "shake" | "count" | "play" | "phone" | "carry" | "lift" | "gaze" | "hug" | "cling"

const S = Math.sin
/** Every clip is written by hand as motion over time: weight, overlap and small mistakes, so nobody moves like a machine. */
const CLIPS: Record<Clip, (t: number) => Pose> = {
  idle: (t) => ({ hips: [0, S(t * 0.5) * 0.06, S(t * 0.7) * 0.025], chest: [S(t * 1.6) * 0.018, S(t * 0.43) * 0.06, S(t * 0.7) * -0.02], head: [S(t * 0.8) * 0.05, S(t * 0.37) * 0.35 + S(t * 0.91) * 0.1, S(t * 0.6) * 0.03], armL: [S(t * 0.7) * 0.05, 0, -0.1], armR: [S(t * 0.7 + 1) * 0.05, 0, 0.1], foreL: [-0.22, 0, 0], foreR: [-0.26, 0, 0], up: S(t * 1.6) * 0.002 }),
  talk: (t) => ({ hips: [0, S(t * 0.8) * 0.08, 0], chest: [0.04 + S(t * 2.3) * 0.03, S(t * 1.1) * 0.1, 0], head: [S(t * 4.2) * 0.07, S(t * 1.3) * 0.14, S(t * 1.9) * 0.05], armL: [-0.42 + S(t * 2.1) * 0.16, 0, 0.02 + S(t * 1.7) * 0.1], foreL: [-1.35 + S(t * 3.4) * 0.35, 0, 0.1], handL: [S(t * 3.4 + 1) * 0.3, 0, 0], armR: [-0.38 + S(t * 1.8 + 2) * 0.16, 0, -0.02], foreR: [-1.2 + S(t * 2.9 + 1.5) * 0.4, 0, -0.1], handR: [S(t * 2.9) * 0.3, 0, 0] }),
  listen: (t) => ({ hips: [0, 0, S(t * 0.6) * 0.03], chest: [0.05, S(t * 0.5) * 0.04, 0], head: [0.06 + Math.max(0, S(t * 1.1)) * Math.max(0, S(t * 5)) * 0.16, S(t * 0.7) * 0.07, 0.09 + S(t * 0.4) * 0.05], armL: [0.04, 0, -0.1], armR: [-0.3, 0, 0.12], foreR: [-1.0, 0, -0.45], foreL: [-0.25, 0, 0] }),
  read: (t) => ({ spine: [0.05, 0, 0], chest: [0.08, 0, 0], head: [0.36, S(t * 1.5) * 0.12, S(t * 0.5) * 0.03], armL: [-0.62, 0, -0.18], foreL: [-1.28, 0, -0.3], armR: [-0.62, 0, 0.18], foreR: [-1.28, 0, 0.3], hips: [0, 0, S(t * 0.6) * 0.02] }),
  worry: (t) => ({ hips: [0, S(t * 0.7) * 0.05, 0.03], chest: [0.1, S(t * 0.6) * 0.06, 0], head: [0.2 + S(t * 1.3) * 0.04, S(t * 0.9) * 0.2, 0.08], armR: [-1.15, 0, 0.28], foreR: [-2.15 + S(t * 2.2) * 0.06, 0, 0.35], armL: [-0.45, 0, -0.1], foreL: [-1.45, 0, -0.75], sad: 1, brow: 0.35 }),
  sad: (t) => ({ spine: [0.08, 0, 0], chest: [0.16 + S(t * 1.2) * 0.02, 0, 0], head: [0.42 + S(t * 0.6) * 0.05, S(t * 0.4) * 0.14, 0.04], armL: [-0.06, 0, -0.14], armR: [-0.06, 0, 0.14], foreL: [-0.12, 0, 0], foreR: [-0.12, 0, 0], sad: 1, brow: 0.42, up: -0.006 }),
  cheer: (t) => { const j = Math.abs(S(t * 5.2)), c = 1 - j; return { up: j * 0.085 - c * 0.012, spine: [-0.05, 0, 0], chest: [-0.08, S(t * 2.6) * 0.12, 0], head: [-0.16, S(t * 2.6) * 0.15, 0], armL: [-2.75 + c * 0.35, 0, 0.32], armR: [-2.75 + c * 0.35, 0, -0.32], foreL: [-0.35 * c, 0, 0], foreR: [-0.35 * c, 0, 0], legL: [-0.5 * c, 0, 0], legR: [-0.5 * c, 0, 0], shinL: [1.0 * c, 0, 0], shinR: [1.0 * c, 0, 0], footL: [-0.5 * c + 0.4 * j, 0, 0], footR: [-0.5 * c + 0.4 * j, 0, 0], brow: -0.2 } },
  wave: (t) => ({ ...CLIPS.idle(t), armR: [-0.3, 0, -2.45], foreR: [-0.25, 0, S(t * 7) * 0.42 - 0.2], head: [-0.05, S(t * 0.8) * 0.08, -0.1] }),
  offer: (t) => ({ hips: [0, 0.05, 0], spine: [0.07, 0, 0], chest: [0.1, S(t * 0.9) * 0.08, 0], head: [0.02 + S(t * 3.2) * 0.05, S(t * 1.2) * 0.1, S(t * 1.6) * 0.06], armR: [-1.12 + S(t * 1.4) * 0.05, 0, 0.05], foreR: [-0.55, 0, 0], handR: [-0.5, 0, 0], armL: [-0.35, 0, 0.1], foreL: [-1.45 + S(t * 4) * 0.2, 0, -0.2], brow: -0.1 }),
  firm: (t) => ({ chest: [-0.03, S(t * 0.5) * 0.04, 0], head: [0.05, S(t * 0.6) * 0.1, -0.05], armL: [-0.55, 0, -0.18], foreL: [-1.5, 0, -1.05], armR: [-0.62, 0, 0.18], foreR: [-1.42, 0, 1.05], legL: [0, 0, 0.06], legR: [0, 0, -0.06], sad: 0.8, brow: -0.35 }),
  point: (t) => ({ chest: [0.06, 0.12, 0], head: [0.05, S(t * 1.1) * 0.07, 0], armR: [-1.42 + S(t * 2.4) * 0.07, 0, -0.1], foreR: [-0.12, 0, 0], armL: [-0.1, 0, 0.5], foreL: [-1.2, 0, -1.2], sad: 1, brow: -0.4 }),
  shake: (t) => ({ spine: [0.05, 0, 0], chest: [0.05, 0.1, 0], head: [S(t * 2.6) * 0.09, 0, 0.04], armR: [-0.82 + S(t * 8) * 0.07, 0, 0.08], foreR: [-0.75 + S(t * 8) * 0.1, 0, 0], armL: [0, 0, -0.1], foreL: [-0.3, 0, 0], brow: -0.15 }),
  count: (t) => ({ chest: [0.08, 0, 0], head: [0.32, S(t * 0.6) * 0.1, 0], armL: [-0.55, 0, -0.1], foreL: [-1.35, 0, -0.3], armR: [-0.6 + S(t * 6) * 0.06, 0, 0.1], foreR: [-1.35 + S(t * 6) * 0.14, 0, 0.3] }),
  play: (t) => { const j = Math.max(0, S(t * 4.6)); return { up: j * 0.07, chest: [0.04, S(t * 2.3) * 0.3, 0], head: [-0.06, S(t * 2.3 + 0.6) * 0.3, S(t * 1.7) * 0.1], armL: [-0.5 - j * 1.3, 0, 0.5], armR: [-0.5 - S(t * 3.1) * 0.7, 0, -0.5], foreL: [-0.6, 0, 0], foreR: [-0.7, 0, 0], legL: [-0.35 * j, 0, 0], shinL: [0.7 * j, 0, 0], brow: -0.15 } },
  phone: (t) => ({ chest: [0.05, 0, 0], head: [0.12, S(t * 0.8) * 0.12, -0.16], armR: [-1.2, 0, -0.12], foreR: [-2.25, 0, 0.3], armL: [-0.3 + S(t * 1.7) * 0.12, 0, 0.1], foreL: [-1.1 + S(t * 2.6) * 0.3, 0, 0] }),
  lift: (t) => ({ spine: [-0.02, 0, 0], chest: [-0.05, 0, 0], head: [-0.3 + S(t * 0.9) * 0.04, S(t * 0.7) * 0.05, 0], armL: [-1.75 + S(t * 1.4) * 0.05, 0, -0.1], armR: [-1.75 + S(t * 1.4) * 0.05, 0, 0.1], foreL: [-0.5, 0, 0], foreR: [-0.5, 0, 0], brow: -0.15, up: S(t * 1.4) * 0.004 }),
  hug: (t) => ({ spine: [0.1, 0, S(t * 0.9) * 0.03], chest: [0.14 + S(t * 1.5) * 0.015, 0, 0], head: [0.24, 0.3, 0.2], armL: [-1.25, 0, -0.12], foreL: [-0.85, 0, -0.75], armR: [-1.05, 0, 0.12], foreR: [-0.95, 0, 0.75], hips: [0, S(t * 0.8) * 0.05, S(t * 0.9) * 0.03], brow: -0.12 }),
  cling: (t) => ({ spine: [0.08, 0, 0], chest: [0.08, 0, 0], head: [-0.22 + S(t * 0.7) * 0.05, -0.15, 0.16], armL: [-1.7, 0, -0.1], foreL: [-0.5, 0, -0.5], armR: [-1.6, 0, 0.1], foreR: [-0.55, 0, 0.5], up: Math.abs(S(t * 2.4)) * 0.012, brow: -0.2 }),
  gaze: (t) => ({ hips: [0, S(t * 0.4) * 0.05, S(t * 0.6) * 0.02], chest: [-0.09, 0, 0], head: [-0.52 + S(t * 0.6) * 0.05, S(t * 0.33) * 0.22, S(t * 0.5) * 0.04], armL: [0.04, 0, -0.1], armR: [0.04, 0, 0.1], foreL: [-0.25, 0, 0], foreR: [-0.25, 0, 0], brow: -0.2 }),
  carry: (t) => ({ ...CLIPS.idle(t), armR: [0, 0, 0.04], foreR: [-0.04, 0, 0] }),
}
/** Legs roll, arms follow late, the chest turns against the hips. Faster means a longer stride and a forward lean. */
const walk = (a: number, fast: number): Pose => {
  const w = 0.52 + fast * 0.3, s = S(a), bend = (p: number) => Math.max(0, S(p)) ** 1.4
  return {
    up: Math.abs(S(a + 0.35)) * 0.018 - 0.012 + fast * 0.012, hips: [0, s * 0.12, Math.cos(a) * 0.035], spine: [0.03 + fast * 0.14, -s * 0.08, 0], chest: [0.02 + fast * 0.08, -s * 0.16, Math.cos(a) * -0.03], head: [-0.04 - fast * 0.14, s * 0.1, 0],
    legL: [-s * w, 0, 0], legR: [s * w, 0, 0], shinL: [0.1 + bend(a + 1.9) * (0.95 + fast * 0.7), 0, 0], shinR: [0.1 + bend(a + 1.9 + Math.PI) * (0.95 + fast * 0.7), 0, 0], footL: [S(a + 0.5) * 0.28, 0, 0], footR: [-S(a + 0.5) * 0.28, 0, 0],
    armL: [S(a - 0.25) * (0.5 + fast * 0.4), 0, -0.08], armR: [-S(a - 0.25) * (0.5 + fast * 0.4), 0, 0.08], foreL: [-0.35 - fast - Math.max(0, -S(a - 0.4)) * 0.45, 0, 0], foreR: [-0.35 - fast - Math.max(0, S(a - 0.4)) * 0.45, 0, 0],
  }
}

export type Actor = ReturnType<typeof createActor>
export function createActor(who: Who, root: THREE.Object3D, seed: number) {
  const bone = (n: string) => root.getObjectByName(`${who}_${n}`)!
  const joints = BONES.map((n) => ({ n, b: bone(n), now: new THREE.Vector3() }))
  const hips = bone("hips"), restY = hips.position.y
  const eyes = bone("eyes"), brows = [bone("browL"), bone("browR")], browY = brows[0]!.position.y, smile = bone("smile"), frown = bone("frown")
  const hands = { L: bone("handL"), R: bone("handR") }
  root.scale.setScalar(SIZE[who])
  root.traverse((o) => { if ((o as THREE.Mesh).isMesh) { o.castShadow = o.receiveShadow = true; o.frustumCulled = false } })
  let clip: Clip = "idle", stride = 0, moving = 0, fast = 0, up = 0, sad = 0, brow = 0, heading = 0, t = seed * 7.3, look: number | null = null
  return {
    who, root, hands,
    get moving() { return moving > 0.3 },
    play(c: Clip) { clip = c },
    /** Turns the head toward an angle in the world, or lets it wander. */
    lookTo(a: number | null) { look = a },
    place(x: number, y: number, z: number, face: number) { root.position.set(x, y, z); heading = face; root.rotation.y = face },
    /** Moves to a point and turns the way it is going. Returns what is left to walk. */
    walkTo(x: number, z: number, face: number, speed: number, step: number) {
      const dx = x - root.position.x, dz = z - root.position.z, far = Math.hypot(dx, dz), go = Math.min(far, speed * step)
      if (far > 0.004) { root.position.x += (dx / far) * go; root.position.z += (dz / far) * go }
      const busy = far > 0.05
      this.stepped(go, step, busy)
      this.turn(busy ? Math.atan2(dx, dz) : face, step)
      return far - go
    },
    turn(face: number, step: number, rate = 8) { heading += Math.atan2(S(face - heading), Math.cos(face - heading)) * Math.min(1, step * rate); root.rotation.y = heading },
    stepped(moved: number, step: number, busy: boolean) {
      const speed = moved / Math.max(step, 1e-3)
      stride += Math.min((moved / (SIZE[who] * 0.8)) * Math.PI * 2, step * 21)
      fast += ((speed > 1.9 ? Math.min(1, (speed - 1.9) / 1.5) : 0) - fast) * Math.min(1, step * 6)
      moving += ((busy ? 1 : 0) - moving) * Math.min(1, step * 9)
    },
    update(step: number, quick = false) {
      t += step
      const k = quick ? 1 : Math.min(1, step * 10), pose = CLIPS[clip](t), legs = moving > 0.01 ? walk(stride, fast) : null, m = quick && moving > 0.5 ? 1 : moving
      for (const j of joints) {
        const p = pose[j.n] ?? [0, 0, 0], w = legs?.[j.n] ?? [0, 0, 0], keep = clip === "carry" && (j.n === "armR" || j.n === "foreR") ? 0.25 : m
        j.now.set(j.now.x + (p[0] - j.now.x) * k, j.now.y + (p[1] - j.now.y) * k, j.now.z + (p[2] - j.now.z) * k)
        let y = j.now.y * (1 - keep) + w[1] * keep
        if (j.n === "head" && look !== null) y = Math.max(-1, Math.min(1, Math.atan2(S(look - heading), Math.cos(look - heading)))) * 0.75 + y * 0.35
        j.b.rotation.set(j.now.x * (1 - keep) + w[0] * keep, y, j.now.z * (1 - keep) + w[2] * keep)
      }
      up += ((pose.up ?? 0) - up) * Math.min(1, k * 2.5)
      hips.position.y = restY + up * (1 - m) + (legs?.up ?? 0) * m
      sad += ((pose.sad ?? 0) - sad) * k; brow += ((pose.brow ?? 0) - brow) * k
      smile.scale.setScalar(Math.max(0.001, 1 - sad * 2)); frown.scale.setScalar(Math.max(0.001, sad * 2 - 1))
      const talking = clip === "talk" || clip === "offer" || clip === "point" || clip === "phone" ? 1 + Math.abs(S(t * 9) * S(t * 5.3)) * 1.4 : 1
      ;(sad > 0.5 ? frown : smile).scale.y *= talking
      const blink = (t * 0.31 + seed * 0.37) % 1, shut = blink < 0.035 ? 1 - S((blink / 0.035) * Math.PI) * 0.92 : 1
      eyes.scale.y = shut
      brows[0]!.rotation.z = brow * -1.1; brows[1]!.rotation.z = brow * 1.1
      brows.forEach((b) => { b.position.y = browY + (brow > 0 ? 0.006 : brow * 0.03) * Math.abs(brow) * 3 })
    },
  }
}
