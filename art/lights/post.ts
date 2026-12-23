import * as THREE from "three"
import { FullScreenQuad } from "three/addons/postprocessing/Pass.js"

const vertexShader = "varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }"
const pass = (uniforms: Record<string, THREE.IUniform>, fragmentShader: string, toneMapped = false) => new FullScreenQuad(new THREE.ShaderMaterial({ uniforms, vertexShader, fragmentShader: "varying vec2 vUv;\n" + fragmentShader, depthTest: false, depthWrite: false, toneMapped }))

/** The lens: shallow focus, light that blooms, and a colour grade. One pass for the picture, a few small ones for the glow. */
export function createPost(gl: THREE.WebGLRenderer) {
  const rt = (samples = 0) => new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples, depthBuffer: !!samples })
  const picture = rt(4)
  picture.depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType)
  const down = [rt(), rt(), rt(), rt(), rt()], up = [rt(), rt(), rt(), rt()]
  const shrink = pass({ map: { value: null }, texel: { value: new THREE.Vector2() }, first: { value: 0 } }, `
    uniform sampler2D map; uniform vec2 texel; uniform float first;
    vec3 tap(vec2 o) { vec3 c = min(texture2D(map, vUv + o * texel).rgb, vec3(12.)); if (first > .5) { float l = max(c.r, max(c.g, c.b)); c *= smoothstep(.95, 1.9, l); } return c; }
    void main() { gl_FragColor = vec4(tap(vec2(0.)) * .25 + (tap(vec2(1., 1.)) + tap(vec2(-1., 1.)) + tap(vec2(1., -1.)) + tap(vec2(-1., -1.))) * .1875, 1.); }`)
  const grow = pass({ map: { value: null }, base: { value: null }, texel: { value: new THREE.Vector2() } }, `
    uniform sampler2D map; uniform sampler2D base; uniform vec2 texel;
    void main() { vec3 s = vec3(0.); for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) s += texture2D(map, vUv + vec2(x, y) * texel).rgb * (x == 0 ? 2. : 1.) * (y == 0 ? 2. : 1.); gl_FragColor = vec4(s / 16. * .9 + texture2D(base, vUv).rgb, 1.); }`)
  // How out of focus each pixel is: negative in front of the subject, positive behind. Softened so edges don't crawl.
  const sharp = rt(), focusing = pass({ depth: { value: picture.depthTexture }, near: { value: 1 }, far: { value: 100 }, focus: { value: 40 }, texel: { value: new THREE.Vector2() } }, `
    uniform sampler2D depth; uniform float near, far, focus; uniform vec2 texel;
    float coc(vec2 p) { float d = near * far / (far - texture2D(depth, p).x * (far - near)); float k = (d - focus) / d * 2.3; return clamp(sign(k) * max(0., abs(k) - .14), -1., 1.); }
    void main() { float s = coc(vUv) * 2.; for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) s += coc(vUv + vec2(x, y) * texel * 1.2); gl_FragColor = vec4(s / 11., 0., 0., 1.); }`)
  const uniforms = {
    coc: { value: sharp.texture }, map: { value: picture.texture }, glow: { value: up[0]!.texture }, focus: { value: 40 }, blur: { value: 0 },
    size: { value: new THREE.Vector2(1, 1) }, bloom: { value: 0.22 }, vignette: { value: 0.3 }, seed: { value: 0 },
  }
  const lens = pass(uniforms, `
    uniform sampler2D map, glow, coc; uniform float blur, bloom, vignette, seed; uniform vec2 size;
    float grain(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + seed) * 43758.5453); }
    void main() {
      vec3 c = texture2D(map, vUv).rgb;
      if (blur > .001) {
        float here = texture2D(coc, vUv).x * blur, total = 1.; 
        for (int i = 1; i < 40; i++) {
          float k = sqrt(float(i) / 40.), a = float(i) * 2.39996; vec2 p = vUv + vec2(cos(a), sin(a)) * k / size * size.y * .015 * blur;
          float s = texture2D(coc, p).x * blur, r = abs(s); if (s > here) r = min(r, abs(here) * 1.3); // what is behind can't spill over what is in front
          float w = smoothstep(k * blur - .2, k * blur + .1, r); vec3 t = min(texture2D(map, p).rgb, vec3(6.)); w *= 1. + dot(t, vec3(.12)); c += t * w; total += w;
        }
        c /= total;
      }
      c += texture2D(glow, vUv).rgb * bloom;
      vec2 q = (vUv - .5) * vec2(1., .92); c *= 1. - vignette * smoothstep(.25, .85, length(q));
      float l = dot(c, vec3(.2126, .7152, .0722)); c = max(vec3(0.), mix(vec3(l), c, 1.06));
      c = mix(c, c * mix(vec3(.95, .99, 1.07), vec3(1.02, 1.0, .98), smoothstep(.02, .55, l)), .75);
      gl_FragColor = vec4(c, 1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      gl_FragColor.rgb += (grain(gl_FragCoord.xy) - .5) / 160.;
    }`, true)
  const run = (q: FullScreenQuad, to: THREE.WebGLRenderTarget | null) => { gl.setRenderTarget(to); q.render(gl) }
  const set = (q: FullScreenQuad) => (q.material as THREE.ShaderMaterial).uniforms
  return {
    uniforms,
    resize(w: number, h: number) {
      picture.setSize(w, h); sharp.setSize(w, h); uniforms.size.value.set(w, h)
      down.forEach((t, i) => t.setSize(Math.max(2, w >> (i + 1)), Math.max(2, h >> (i + 1)))); up.forEach((t, i) => t.setSize(Math.max(2, w >> (i + 1)), Math.max(2, h >> (i + 1))))
    },
    render(scene: THREE.Scene, camera: THREE.PerspectiveCamera) {
      gl.setRenderTarget(picture); gl.render(scene, camera)
      let from = picture
      down.forEach((to, i) => { set(shrink).map!.value = from.texture; set(shrink).texel!.value.set(1 / from.width, 1 / from.height); set(shrink).first!.value = i ? 0 : 1; run(shrink, to); from = to })
      for (let i = 3; i >= 0; i--) { set(grow).map!.value = from.texture; set(grow).base!.value = down[i]!.texture; set(grow).texel!.value.set(1 / from.width, 1 / from.height); run(grow, up[i]!); from = up[i]! }
      if (uniforms.blur.value > 0.001) { const f = set(focusing); f.near!.value = camera.near; f.far!.value = camera.far; f.focus!.value = uniforms.focus.value; f.texel!.value.set(1 / picture.width, 1 / picture.height); run(focusing, sharp) }
      uniforms.seed.value = (uniforms.seed.value + 0.137) % 6
      run(lens, null)
    },
    dispose() { for (const t of [picture, sharp, ...down, ...up]) t.dispose(); picture.depthTexture?.dispose(); for (const q of [shrink, grow, focusing, lens]) { q.material.dispose(); q.dispose() } },
  }
}
