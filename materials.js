// Photoscanned materials for the still scene, lit by three baked light layers that stay adjustable:
// every vertex carries R = bounce from the red floodlights, G = lamps, candles and lit rooms, B = open sky.
import * as THREE from 'three';

export const light = {           // shared by every baked material; the page's sliders write to these
  uRed: { value: new THREE.Color(0, 0, 0) }, uWarm: { value: new THREE.Color(0, 0, 0) }, uSky: { value: new THREE.Color(0, 0, 0) },
};
const VERT_HEAD = 'attribute vec3 bake;\nvarying vec3 vBake;\n';
const FRAG_HEAD = 'varying vec3 vBake;\nuniform vec3 uRed, uWarm, uSky;\n';

/** Use the baked layers as this material's indirect light, and let the sky layer dim reflections in sheltered places. */
export function bakeLit(m) {
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, light);
    s.vertexShader = VERT_HEAD + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vBake = bake * bake;');
    s.fragmentShader = FRAG_HEAD + s.fragmentShader.replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
      irradiance = max(uRed * vBake.r + uWarm * vBake.g + uSky * vBake.b, vec3(0.0));
      #ifdef USE_ENVMAP
        iblIrradiance = vec3( 0.0 ); radiance *= 0.12 + 0.88 * smoothstep( 0.02, 0.7, vBake.b );
      #endif`);
  };
  m.customProgramCacheKey = () => 'bake';
  return m;
}
/** The rest of the block isn't baked: it only sees the sky, never this yard's floodlights. */
export function skyLit(m) {
  if (m.userData.skyLit || !m.isMeshStandardMaterial) return m; m.userData.skyLit = true;
  m.onBeforeCompile = s => { s.uniforms.uSky = light.uSky; s.fragmentShader = 'uniform vec3 uSky;\n' + s.fragmentShader.replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\n irradiance = uSky * 0.75;\n #ifdef USE_ENVMAP\n iblIrradiance = vec3(0.0); radiance *= 0.3;\n #endif'); };
  m.customProgramCacheKey = () => 'skylit'; return m;
}
/** GLTFLoader files the baked colours under "color"; rename so three doesn't tint with them. */
export function takeBake(geo) {
  const c = geo.attributes.color; if (!c) return false;
  geo.setAttribute('bake', c); geo.deleteAttribute('color'); return true;
}

export async function loadMaterials(aniso = 8) {
  const spec = await fetch('tex/materials.json?v=1').then(r => r.json()), TL = new THREE.TextureLoader(), cache = {}, out = {};
  const wait = [];
  const tex = (set, ch, tile) => {
    const k = `${set}_${ch}`;
    if (!cache[k]) { cache[k] = TL.loadAsync(`tex/${k}.webp`).catch(() => null); wait.push(cache[k]); }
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

/** Night sky: deep blue, thin cloud lit from below, a few stars. Turns to daylight with the slider. */
export function makeSky() {
  const mat = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, toneMapped: true,
    uniforms: { day: { value: 0 }, tint: { value: new THREE.Color(1, 1, 1) } },
    vertexShader: 'varying vec3 d; void main(){ d = normalize(position); vec4 p = projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position, 1.0); gl_Position = p.xyww; }',
    fragmentShader: `varying vec3 d; uniform float day; uniform vec3 tint;
      float h(vec3 p){ p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
      float n(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(mix(h(i), h(i + vec3(1,0,0)), f.x), mix(h(i + vec3(0,1,0)), h(i + vec3(1,1,0)), f.x), f.y), mix(mix(h(i + vec3(0,0,1)), h(i + vec3(1,0,1)), f.x), mix(h(i + vec3(0,1,1)), h(i + vec3(1,1,1)), f.x), f.y), f.z); }
      float f(vec3 p){ float a = 0., w = .5; for (int i = 0; i < 5; i++) { a += w * n(p); p = p * 2.03 + 7.; w *= .5; } return a; }
      void main(){ vec3 v = normalize(d); float y = max(v.y, 0.);
        vec3 nt = mix(vec3(.0075, .0115, .021), vec3(.0012, .0024, .0068), smoothstep(0., .75, y)); float c = smoothstep(.45, .8, f(vec3(v.x, v.y * 4., v.z) * 1.6 + 3.)); nt *= 1. + 1.4 * c;
        vec3 q = floor(v * 90.), o = fract(v * 90.) - .5; float s = step(.988, h(q)) * smoothstep(.09, .02, length(o)) * smoothstep(.12, .45, y) * (1. - c); nt += s * vec3(.16, .17, .2) * h(q + 3.);
        vec3 dy = mix(vec3(.62, .72, .85), vec3(.18, .34, .68), smoothstep(0., .75, y)); dy = mix(dy, vec3(.85), c * .8);
        gl_FragColor = vec4(mix(nt * tint, dy, day), 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` });
  const m = new THREE.Mesh(new THREE.SphereGeometry(300, 48, 24), mat); m.name = 'Sky'; m.frustumCulled = false; m.renderOrder = -10; m.raycast = () => {}; return m;
}
