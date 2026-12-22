// Photoscanned materials for the still scene, lit by three baked light layers that stay adjustable:
// every vertex carries R = bounce from the red floodlights, G = lamps, candles and lit rooms, B = open sky.
import * as THREE from 'three';

export const light = {           // shared by every baked material; the page's sliders write to these
  uRed: { value: new THREE.Color(0, 0, 0) }, uWarm: { value: new THREE.Color(0, 0, 0) }, uSky: { value: new THREE.Color(0, 0, 0) },
  uFill: { value: new THREE.Color(0, 0, 0) },     // daylight bounced off the ground and the street, which reaches under the porch roof
  uClean: { value: 0 },          // 1 = the Halloween display is away: use the light baked without its candles and shadows
};
/** the street lamps too far off to be worth a real light: position in the page's axes, and their colour right now */
export const lamps = { uLamp: { value: Array.from({ length: 4 }, () => new THREE.Vector3(0, -999, 0)) }, uLampC: { value: new THREE.Color(0, 0, 0) } };
const VERT_HEAD = 'attribute vec3 bake, bake2;\nuniform float uClean, uLit;\nvarying vec3 vBake, vWp;\n';
const FRAG_HEAD = 'varying vec3 vBake, vWp;\nuniform vec3 uRed, uWarm, uSky, uFill, uLamp[4], uLampC;\n';

const LIT = { uLit: { value: 1 } };
/** Use the baked layers as this material's indirect light, and let the sky layer dim reflections in sheltered places. */
export function bakeLit(m, own = LIT) {        // own.uLit: 0 for a house with nobody home
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, light, lamps, own);
    s.vertexShader = VERT_HEAD + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vBake = vec3(bake.r * bake.r, mix(bake.gb * bake.gb, bake2.gb * bake2.gb, uClean)); vBake.g *= uLit; vWp = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    s.fragmentShader = FRAG_HEAD + s.fragmentShader.replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
      irradiance = max(uRed * vBake.r + uWarm * vBake.g + uSky * vBake.b + uFill * sqrt(vBake.b), vec3(0.0));
      if (uLampC.r > 0.0) { vec3 wn = inverseTransformDirection(normal, viewMatrix); for (int i = 0; i < 4; i++) { vec3 q = uLamp[i] - vWp; float d2 = dot(q, q), k = 1.0 - smoothstep(300.0, 900.0, d2); if (k > 0.0) { q *= inversesqrt(d2); irradiance += uLampC * (k * max(dot(wn, q), 0.0) * smoothstep(-0.05, 0.35, q.y) / d2) * smoothstep(0.0, 0.5, vBake.b); } } }
      #ifdef USE_ENVMAP
        iblIrradiance = vec3( 0.0 ); radiance *= 0.12 + 0.88 * smoothstep( 0.02, 0.7, vBake.b );
        { float far = smoothstep( 12.0, 32.0, distance( vWp.xz, vec2( 0.5, 12.6 ) ) ); radiance = mix( radiance, vec3( dot( radiance, vec3( 0.08, 0.5, 0.42 ) ) ) * 0.7, far ); }      // reflections are captured outside our house: down the block, keep their brightness but not its red
      #endif`);
  };
  m.customProgramCacheKey = () => 'bake';
  return m;
}
/** GLTFLoader files the baked colours under "color"; rename so three doesn't tint with them. */
export function takeBake(geo) {
  const c = geo.attributes.color; if (!c) return false;
  geo.setAttribute('bake', c); geo.deleteAttribute('color'); geo.setAttribute('bake2', geo.attributes.color_1 || c); geo.deleteAttribute('color_1'); return true;
}

export async function loadMaterials(aniso = 8) {
  const spec = await fetch('tex/materials.json?v=3').then(r => r.json()), TL = new THREE.TextureLoader(), cache = {}, out = {};
  const wait = [];
  const tex = (set, ch, tile) => {
    const k = `${set}_${ch}`;
    if (!cache[k]) { cache[k] = TL.loadAsync(`tex/${k}.webp?v=23`).catch(() => null); wait.push(cache[k]); }
    return cache[k].then(t => {
      if (!t) return null;
      const c = t.clone(); c.wrapS = c.wrapT = THREE.RepeatWrapping; c.repeat.set(1 / tile, 1 / tile); c.anisotropy = aniso;
      if (ch === 'c') c.colorSpace = THREE.SRGBColorSpace; c.needsUpdate = true; return c;
    });
  };
  await Promise.all(Object.entries(spec).map(async ([name, s]) => {
    const m = new THREE.MeshStandardMaterial({ name, roughness: s.rough ?? (s.set ? 1 : 0.6), metalness: s.metal ?? 0 });
    m.color.setRGB(...(s.tint || [1, 1, 1]));
    if (s.double) m.side = THREE.DoubleSide;
    if (s.set) {
      const [c, n, r] = await Promise.all([tex(s.set, 'c', s.tile), s.set === 'grass' ? null : tex(s.set, 'n', s.tile), s.cut ? null : tex(s.set, 'r', s.tile)]);
      m.map = c; if (n) { m.normalMap = n; m.normalScale.setScalar(s.n ?? 1); } if (r) m.roughnessMap = r;
    }
    if (s.cut) { m.alphaTest = s.set === 'grass' ? 0.55 : 0.42; m.shadowSide = THREE.DoubleSide; }
    if (s.emit) { m.emissive.setRGB(...s.emit); m.emissiveIntensity = s.power; m.userData.power = s.power; }
    if (s.glass) Object.assign(m, { map: null, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, roughness: 0.05, roughnessMap: null, envMapIntensity: 1.6 }), m.color.set(0);
    out[name] = bakeLit(m);
  }));
  return out;
}

/** The sky dome: gradient, thin cloud, stars, and a glow that follows the sun. sun.js supplies the colours. */
export function makeSky() {
  const col = () => ({ value: new THREE.Color() });
  const mat = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, toneMapped: true,
    uniforms: { zen: col(), hor: col(), glow: col(), cloud: col(), disc: col(), tint: { value: new THREE.Color(1, 1, 1) }, stars: { value: 1 }, sun: { value: new THREE.Vector3(0, -1, 0) } },
    vertexShader: 'varying vec3 d; void main(){ d = normalize(position); vec4 p = projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position, 1.0); gl_Position = p.xyww; }',
    fragmentShader: `varying vec3 d; uniform vec3 zen, hor, glow, cloud, disc, tint, sun; uniform float stars;
      float h(vec3 p){ p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
      float n(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(mix(h(i), h(i + vec3(1,0,0)), f.x), mix(h(i + vec3(0,1,0)), h(i + vec3(1,1,0)), f.x), f.y), mix(mix(h(i + vec3(0,0,1)), h(i + vec3(1,0,1)), f.x), mix(h(i + vec3(0,1,1)), h(i + vec3(1,1,1)), f.x), f.y), f.z); }
      float f(vec3 p){ float a = 0., w = .5; for (int i = 0; i < 5; i++) { a += w * n(p); p = p * 2.03 + 7.; w *= .5; } return a; }
      void main(){ vec3 v = normalize(d); float y = max(v.y, 0.), c = smoothstep(.45, .8, f(vec3(v.x, v.y * 4., v.z) * 1.6 + 3.));
        float a = max(dot(v, normalize(vec3(sun.x, max(sun.y, .02), sun.z))), 0.);
        vec3 k = mix(hor, zen, smoothstep(0., .75, y));
        k += glow * (.62 * pow(a, 3.) * exp(-y * 4.2) + .30 * pow(a, 24.));
        k = mix(k, cloud * (.65 + .6 * pow(a, 4.)), c * .8);
        k += disc * smoothstep(.99990, .99997, dot(v, sun)) * (1. - .7 * c);
        vec3 q = floor(v * 90.), o = fract(v * 90.) - .5; k += stars * step(.988, h(q)) * smoothstep(.09, .02, length(o)) * smoothstep(.12, .45, y) * (1. - c) * vec3(.16, .17, .2) * h(q + 3.);
        gl_FragColor = vec4(k * tint, 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` });
  const m = new THREE.Mesh(new THREE.SphereGeometry(300, 48, 24), mat); m.name = 'Sky'; m.frustumCulled = false; m.renderOrder = -10; m.raycast = () => {}; return m;
}
