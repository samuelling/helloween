// The fog that walls off the block. It is marched through as real volume: thin at the third house down, solid a few
// metres later, rolling, and lit by the street lamps and the red of our own yard. walk.js asks turn() where you end up.
import * as THREE from 'three';
import { Pass, FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

export const LOST = 15;                      // metres into the fog where you stop knowing which way you were going
const FARBOX = { x0: -47, x1: 46, z0: -28, z1: 40 }, NEARBOX = { x0: -14, x1: 15, z0: -14, z1: 19 };      // where it starts, from three houses down to our own hedge

function noise3(n = 32) {
  const d = new Uint8Array(n ** 3); let s = 9; const r = () => ((s = (s * 48271) % 2147483647) / 2147483647); for (let i = 0; i < d.length; i++) d[i] = r() * 255;
  const t = new THREE.Data3DTexture(d, n, n, n); t.format = THREE.RedFormat; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}
const VERT = 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }';
const MARCH = `precision highp float; precision highp sampler3D; varying vec2 u; uniform sampler2D tDepth; uniform sampler3D tNoise; uniform mat4 uInv, uCam; uniform vec4 uBox; uniform vec3 uAir, uLampC, uRed, uLamp[6], uSunC, uSunD; uniform float uTime, uClear, uVeil;
  float dBox(vec2 p){ vec2 c = .5 * (uBox.xy + uBox.zw), h = .5 * (uBox.zw - uBox.xy) - 6., q = abs(p - c) - h; return length(max(q, 0.)) + min(max(q.x, q.y), 0.) - 6.; }
  float gN = .5;
  float dens(vec3 p, float s){
    if (s < -9.) return 0.; vec3 w = vec3(uTime * .16, -uTime * .05, uTime * .10);
    float n = texture(tNoise, (p + w * 2.) * .0061).r * .55 + texture(tNoise, (p * vec3(1., 1.7, 1.) - w * 3.) * .0147).r * .30 + texture(tNoise, (p * vec3(1., 1.5, 1.) + w * 5.) * .041).r * .15;
    n = smoothstep(.34, .66, n); gN = n; s += 9. * (n - .45) * (1. - smoothstep(2., 12., s)); float r = clamp((s + 3.) / 16., 0., 1.); if (r <= 0.) return 0.;      // the edge isn't straight: tongues of it reach in along the ground
    float y = p.y + max(0., p.x - 10.) * .055, top = 2.6 + 8. * n + r * 10.;
    return 1.25 * r * r * mix(.18 + 1.25 * n, 1., r) * (1. - smoothstep(top * .55, top * 1.25 + 1., y)); }
  void main(){
    float z = texture2D(tDepth, u).r; vec4 v = uInv * vec4(u * 2. - 1., z * 2. - 1., 1.); v.xyz /= v.w; float D = z >= 1. ? 400. : length(v.xyz); vec3 rd = normalize((uCam * vec4(v.xyz, 0.)).xyz), ro = uCam[3].xyz;
    // skip the clear air inside the block: go straight to where the ray leaves it
    vec2 b0 = uBox.xy + 8., b1 = uBox.zw - 8., iv = 1. / (rd.xz + vec2(1e-5)), ta = (b0 - ro.xz) * iv, tb = (b1 - ro.xz) * iv, lo = min(ta, tb), hi = max(ta, tb); float tn = max(lo.x, lo.y), tf = min(hi.x, hi.y); bool hit = tf > max(tn, 0.), inside = hit && tn < 0.;
    // la metres of fog before the clear air (none if you're standing in it), then lb after it
    float la = inside ? 0. : min(D, hit ? min(tn, 60.) : 60.), a0 = hit && !inside ? max(0., tn - 60.) : 0., lb = hit ? clamp(D - tf, 0., 48.) : 0., S = la + lb;
    vec3 L = vec3(0.); float T = 1.;
    if (S > 0.) {
      float jit = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); const int N = 20;
      for (int i = 0; i < N; i++) {
        float f0 = float(i) / float(N), f1 = float(i + 1) / float(N), t1 = S * f1 * (.35 + .65 * f1), t0 = S * f0 * (.35 + .65 * f0), dt = t1 - t0, t = t0 + dt * jit; t = t < la ? a0 + t : tf + t - la; vec3 p = ro + rd * t; float s = dBox(p.xz), k = dens(p, s); if (k <= 0.) continue;
        k *= smoothstep(0., uClear, t);
        vec3 c = uAir * (.72 + .5 * clamp((p.y + 1.) / 14., 0., 1.)); for (int j = 0; j < 6; j++) { vec3 q = uLamp[j] - p; float d2 = dot(q, q); c += uLampC * (1. / (3. + d2)) * (.35 + .65 * smoothstep(-.2, .7, q.y / sqrt(d2 + .01))); }
        vec3 h = p - vec3(0., 3., 3.); c += uRed / (90. + dot(h, h) * .5) + uSunC * (.35 + .9 * pow(max(dot(rd, uSunD), 0.), 6.)) * exp(-max(0., 7. - p.y) * .12);
        c *= .72 + .6 * gN; float A = exp(-k * dt); L += T * (1. - A) * c; T *= A; if (T < .004) { T = 0.; break; }
      } }
    if (uVeil > 0.) { float n = texture(tNoise, vec3(u * 1.4 + uTime * vec2(.013, -.02), uTime * .021)).r * .6 + texture(tNoise, vec3(u * 3.1 - uTime * vec2(.02, .03), uTime * .034)).r * .4; vec3 c = uAir * (.8 + .5 * n) ; float A = uVeil; L = mix(L, c, A); T *= 1. - A; }
    gl_FragColor = vec4(L, T); }`;
const JOIN = `varying vec2 u; uniform sampler2D tDiffuse, tFog, tDepth; uniform vec2 uPx; uniform float uNear, uFar;
  float lin(float z){ return uNear * uFar / (uFar - z * (uFar - uNear)); }
  void main(){ float d = lin(texture2D(tDepth, u).r), W = 0.; vec4 s = vec4(0.);
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 q = u + vec2(x, y) * uPx; float e = lin(texture2D(tDepth, q).r), w = 1e-4 + exp(-abs(d - e) / (.02 * d + .15) * 2.); s += texture2D(tFog, q) * w; W += w; }
    s /= W; gl_FragColor = vec4(texture2D(tDiffuse, u).rgb * s.a + s.rgb, 1.); }`;

export class FogPass extends Pass {
  constructor(camera) {
    super(); this.camera = camera; this.box = { ...FARBOX }; this.creep = 0; this.veil = 0; this.walking = false; this.time = 0;
    this.rt = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false });
    const c = () => ({ value: new THREE.Color(0, 0, 0) });
    this.march = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: MARCH, depthTest: false, depthWrite: false, uniforms: { tDepth: { value: null }, tNoise: { value: noise3() }, uInv: { value: new THREE.Matrix4() }, uCam: { value: new THREE.Matrix4() }, uBox: { value: new THREE.Vector4() }, uAir: c(), uLampC: c(), uRed: c(), uSunC: c(), uSunD: { value: new THREE.Vector3(0, 1, 0) }, uLamp: { value: Array.from({ length: 6 }, () => new THREE.Vector3(0, -999, 0)) }, uTime: { value: 0 }, uClear: { value: .01 }, uVeil: { value: 0 } } });
    this.join = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: JOIN, depthTest: false, depthWrite: false, uniforms: { tDiffuse: { value: null }, tFog: { value: this.rt.texture }, tDepth: { value: null }, uPx: { value: new THREE.Vector2() }, uNear: { value: .05 }, uFar: { value: 400 } } });
    this.quad = new FullScreenQuad(this.march);
  }
  get u() { return this.march.uniforms; }
  setLamps(l) { l.slice(0, 6).forEach((p, i) => this.u.uLamp.value[i].set(...p)); }
  /** 0: three houses down. 1: at our own hedge. */
  setCreep(k) { this.creep = k = Math.min(1, Math.max(0, +k || 0)); for (const i in FARBOX) this.box[i] = FARBOX[i] + (NEARBOX[i] - FARBOX[i]) * k; }
  /** metres past the edge of the clear air (negative inside it); the same shape the shader draws */
  depth(x, z) { const b = this.box, qx = Math.abs(x - (b.x0 + b.x1) / 2) - ((b.x1 - b.x0) / 2 - 6), qz = Math.abs(z - (b.z0 + b.z1) / 2) - ((b.z1 - b.z0) / 2 - 6); return Math.hypot(Math.max(qx, 0), Math.max(qz, 0)) + Math.min(Math.max(qx, qz), 0) - 6; }
  /** Where the fog lets you out: always back on the road, at one end or the other, facing our house. */
  turn(x, times) { const b = this.box, same = times === 0 || Math.random() < .55, left = (x < 0) === same; return { x: left ? b.x0 - LOST + 1.5 : b.x1 + LOST - 1.5, z: 13.4, look: [0, 10] }; }
  setSize(w, h) { const k = w * h > 1.4e6 ? .5 : .6, a = Math.max(1, Math.round(w * k)), b = Math.max(1, Math.round(h * k)); this.rt.setSize(a, b); this.join.uniforms.uPx.value.set(1 / a, 1 / b); }
  render(renderer, write, read, dt) {
    const c = this.camera, u = this.u, j = this.join.uniforms; this.time += Math.min(.1, dt || 0); u.uTime.value = this.time; u.tDepth.value = j.tDepth.value = read.depthTexture; u.uInv.value.copy(c.projectionMatrixInverse); u.uCam.value.copy(c.matrixWorld); u.uBox.value.set(this.box.x0, this.box.z0, this.box.x1, this.box.z1); u.uVeil.value = this.veil;
    u.uClear.value = this.walking ? .01 : Math.max(.01, Math.min(26, this.depth(c.position.x, c.position.z) + 10));       // looking in from outside, the fog right in front of the lens parts for you
    j.uNear.value = c.near; j.uFar.value = c.far; j.tDiffuse.value = read.texture;
    this.quad.material = this.march; renderer.setRenderTarget(this.rt); this.quad.render(renderer);
    this.quad.material = this.join; renderer.setRenderTarget(this.renderToScreen ? null : write); this.quad.render(renderer);
  }
}
