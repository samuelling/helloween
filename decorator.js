// Helloween decorator: place props and lamps on any surface, move / turn / resize them with a gizmo,
// pose rigged props joint by joint, and save, load or share the layout.
// No interface in here: ui.js draws the bench and calls the functions returned at the bottom.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { TransformControls } from 'three/addons/controls/TransformControls.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { initRig, applyPreset, presetsFor, capturePose, applyPose } from './poses.js?v=20';

export const LIGHTS = {
  spot:     { name: 'Spotlight', type: 'spot', color: '#ff2a12', intensity: 260, angle: 22, penumbra: 0.4, desc: 'Aimable ground spot. Rotate it to aim.' },
  flood:    { name: 'Floodlight', type: 'spot', color: '#ff1c0c', intensity: 700, angle: 55, penumbra: 0.7, desc: 'Wide wash for walls and porches.' },
  uplight:  { name: 'Uplight', type: 'spot', color: '#ff2a12', intensity: 120, angle: 28, penumbra: 0.5, up: true, desc: 'Small can that grazes up a prop or column.' },
  beam:     { name: 'Searchlight beam', type: 'spot', color: '#bfe0ff', intensity: 900, angle: 5, penumbra: 0.2, beam: true, effect: 'sweep', desc: 'Narrow beam with a visible cone. Sweeps the sky.' },
  orb:      { name: 'Glowing orb', type: 'point', color: '#7a3cff', intensity: 25, orb: true, effect: 'pulse', desc: 'Floating point light with a glowing sphere.' },
  torch:    { name: 'Tiki torch', type: 'point', color: '#ff8a2a', intensity: 18, torch: true, effect: 'flicker', desc: 'Flickering firelight on a pole.' },
  strobe:   { name: 'Strobe', type: 'spot', color: '#ffffff', intensity: 900, angle: 50, penumbra: 0.3, effect: 'strobe', desc: 'Strobe flash.' },
  cycle:    { name: 'Colour wash', type: 'spot', color: '#ff00aa', intensity: 500, angle: 45, penumbra: 0.6, effect: 'cycle', desc: 'Wash that slowly cycles hue.' },
  hellfire: { name: 'Hellfire pit', type: 'point', color: '#ff2e08', intensity: 45, pit: true, effect: 'flicker', desc: 'Glowing pit of coals that throws a low, red, flickering light.' },
  blacklight:{ name: 'Blacklight', type: 'spot', color: '#6a1cff', intensity: 450, angle: 40, penumbra: 0.6, desc: 'Violet UV-style wash. Bone and pale robes glow under it.' },
  bloodmoon:{ name: 'Blood moon', type: 'bloodmoon', desc: 'Huge red moon over the house; turns the night sky and fog crimson.' },
  chant:    { name: 'Coven chant', type: 'chant', desc: 'Low droning choir that gets louder as you walk toward it. Click once to enable sound.' },
  lightning:{ name: 'Lightning storm', type: 'lightning', desc: 'Random lightning flashes across the whole sky.' },
  fog:      { name: 'Ground fog', type: 'fog', color: '#b9c2d0', radius: 3, desc: 'A low patch of drifting fog.' },
};
export const EFFECTS = ['steady', 'flicker', 'pulse', 'strobe', 'cycle', 'sweep'];
const ORIGINAL_GROUPS = {
  'Skeletons': /^(Porch_)?Skeleton_/, 'Girls': /^Girl_/, 'Antler staves': /^Stave_/, 'Stone altar': /^Cairn_/,
  'Horned figure and candles': /^(Horned_Figure|Oryx|LED_Candle|Candle)/, 'Wreaths and horns': /^(Wreath|Ram_Horns)/,
  'Porch chairs, stars and baskets': /^(Rocking_Chair|Star_Lantern|Hanging_Baskets)/,
};
const EVERYDAY = 'Porch chairs, stars and baskets';        // stays out all year, so a clean slate keeps it
const OLD_NAMES = { 'Cairn': ['Stone altar'], 'Horned figure + candles': ['Horned figure and candles'], 'Porch props': ['Wreaths and horns', EVERYDAY] };

export function initDecorator(ctx) {
  const emit = () => ctx.onChange?.(), say = t => ctx.say?.(t);
  const { scene, camera, renderer, orbit, root: house, hood, redLights } = ctx;
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const cache = {}, catalog = {};
  const decor = new THREE.Group(); decor.name = 'Decor'; scene.add(decor);
  const tc = new TransformControls(camera, renderer.domElement);
  tc.setSize(0.8);
  scene.add(tc.getHelper());
  let selected = null, placing = null, ghost = null, poseMode = false, jointSel = null;
  let lightning = null, uid = 1;
  const undo = [], redo = [];

  /** Editing is on while the bench shows a step that touches the yard. Off means clicks only turn the camera. */
  function setDecorating(on) {
    document.body.classList.toggle('decorating', on);
    if (!on) { select(null); cancelPlace(); }
  }
  async function loadCatalog() { Object.assign(catalog, await fetch('props/catalog.json?v=20').then(r => r.json())); }

  // ------------------------------------------------------------------ building instances
  async function getGLTF(id) {
    if (!cache[id]) cache[id] = loader.loadAsync(catalog[id].file + '?v=20');
    return cache[id];
  }
  async function makeProp(id) {
    const p = catalog[id], g = await getGLTF(id);
    const obj = SkeletonUtils.clone(g.scene);
    const wrap = new THREE.Group();
    wrap.add(obj);
    wrap.userData = { decor: true, kind: 'prop', id, uid: uid++ };
    obj.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = !o.isSkinnedMesh; } });
    if (p.bones) wrap.userData.rig = initRig(obj, p.bones);
    if (p.light) {
      const L = new THREE.PointLight(p.light.color, p.light.intensity, 12, 2);
      L.position.set(...p.light.offset); obj.add(L);
      wrap.userData.propLight = L; wrap.userData.baseIntensity = p.light.intensity;
    }
    wrap.userData.behaviors = p.behaviors || [];
    wrap.userData.inner = obj;
    const named = {};
    obj.traverse(o => { if (/^(Eye_|Wing_|Bat_|Lid_Hinge|Head$)/.test(o.name)) (named[o.name.split('_')[0]] ||= []).push(o); });
    wrap.userData.named = named;
    obj.traverse(o => { if (o.isMesh && o.material.emissiveIntensity > 0 && o.material.emissive?.getHex()) {
      o.material = o.material.clone(); o.userData.emit0 = o.material.emissiveIntensity; } });
    return wrap;
  }

  function makeLight(kind, s = {}) {
    const d = { ...LIGHTS[kind], ...s };
    const wrap = new THREE.Group();
    wrap.userData = { decor: true, kind: 'light', lkind: kind, uid: uid++,
      color: d.color, intensity: d.intensity, angle: d.angle, penumbra: d.penumbra, effect: d.effect || 'steady',
      beam: !!d.beam, shadow: !!s.shadow, radius: d.radius || 3 };
    const black = new THREE.MeshStandardMaterial({ color: 0x0c0c0c, roughness: 0.5, metalness: 0.4 });
    const lens = new THREE.MeshStandardMaterial({ color: 0x111111, emissive: new THREE.Color(d.color || '#fff'), emissiveIntensity: 2 });
    wrap.userData.lensMat = lens;
    if (d.type === 'spot') {
      const head = new THREE.Group(); wrap.add(head); wrap.userData.head = head;
      const r = kind === 'flood' ? 0.16 : kind === 'beam' ? 0.22 : 0.08;
      const can = new THREE.Mesh(new THREE.CylinderGeometry(r, r * 0.85, r * 2.2, 18), black);
      can.rotation.x = Math.PI / 2; head.add(can);
      const glass = new THREE.Mesh(new THREE.CircleGeometry(r * 0.9, 18), lens); glass.position.z = r * 1.11; head.add(glass);
      const stake = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.25, 6), black); stake.position.y = -0.17; wrap.add(stake);
      head.position.y = 0.06 + r;
      const L = new THREE.SpotLight(d.color, d.intensity, 0, THREE.MathUtils.degToRad(d.angle), d.penumbra, 2);
      L.position.set(0, 0, r * 1.2); L.target.position.set(0, 0, 5);
      head.add(L, L.target);
      L.shadow.mapSize.set(1024, 1024); L.shadow.bias = -0.0005;
      wrap.userData.light = L;
      if (d.up) head.rotation.x = -Math.PI / 2; else head.rotation.x = -0.35;
      const cone = beamCone(d.color); cone.visible = !!d.beam; L.add(cone); wrap.userData.cone = cone;
      updateCone(wrap);
    } else if (d.type === 'point') {
      const L = new THREE.PointLight(d.color, d.intensity, 0, 2);
      wrap.add(L); wrap.userData.light = L;
      if (d.pit) {
        const coals = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.6, 0.08, 24),
          new THREE.MeshStandardMaterial({ color: 0x150404, emissive: 0xff2a00, emissiveIntensity: 1.6, roughness: 1 }));
        coals.position.y = 0.04; wrap.add(coals); wrap.userData.coals = coals;
        const ring = new THREE.Mesh(new THREE.TorusGeometry(0.62, 0.09, 8, 24), new THREE.MeshStandardMaterial({ color: 0x1b1a1a, roughness: 0.9 }));
        ring.rotation.x = Math.PI / 2; ring.position.y = 0.06; wrap.add(ring);
        for (let i = 0; i < 7; i++) {
          const f = new THREE.Mesh(new THREE.ConeGeometry(0.07 + Math.random() * 0.05, 0.3 + Math.random() * 0.35, 8), lens);
          const a = Math.random() * 6.28, r = Math.random() * 0.35;
          f.position.set(Math.cos(a) * r, 0.2, Math.sin(a) * r); f.userData.flick = Math.random() * 10; wrap.add(f);
        }
        L.position.y = 0.5;
      } else if (d.orb) {
        const s1 = new THREE.Mesh(new THREE.SphereGeometry(0.12, 24, 16), lens); s1.position.y = 1.3; wrap.add(s1);
        L.position.y = 1.3;
      } else {
        const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.035, 1.5, 8), new THREE.MeshStandardMaterial({ color: 0x5a3c22 }));
        pole.position.y = 0.75; wrap.add(pole);
        const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.05, 0.16, 10), black); cup.position.y = 1.55; wrap.add(cup);
        const flame = new THREE.Mesh(new THREE.ConeGeometry(0.06, 0.22, 10), lens); flame.position.y = 1.74; wrap.add(flame);
        wrap.userData.flame = flame; L.position.y = 1.8;
      }
    } else if (d.type === 'fog') {
      wrap.add(fogPatch(wrap.userData));
    } else if (d.type === 'bloodmoon') {
      const m = new THREE.Mesh(new THREE.SphereGeometry(0.22, 20, 14), new THREE.MeshStandardMaterial({ color: 0x220000, emissive: 0xc01208, emissiveIntensity: 2 }));
      m.position.y = 1.5; wrap.add(m); wrap.userData.markerOnly = true;
      ensureMoon();
    } else if (d.type === 'chant') {
      const st = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.16, 0.9, 6), new THREE.MeshStandardMaterial({ color: 0x0a0a0c, roughness: 0.3, metalness: 0.4 }));
      st.position.y = 0.45; wrap.add(st);
      const fl = new THREE.Mesh(new THREE.SphereGeometry(0.03, 8, 6), new THREE.MeshStandardMaterial({ color: 0x111, emissive: 0xff8a30, emissiveIntensity: 4 }));
      fl.position.y = 0.95; wrap.add(fl);
      if (!s.ghost) startChant(wrap);
    } else if (d.type === 'lightning') {
      const bolt = new THREE.Mesh(new THREE.OctahedronGeometry(0.25), new THREE.MeshStandardMaterial({ color: 0x223, emissive: 0x8fb0ff, emissiveIntensity: 2 }));
      bolt.position.y = 1.5; wrap.add(bolt); wrap.userData.markerOnly = true;
      ensureLightning();
    }
    wrap.traverse(o => { if (o.isMesh) { o.castShadow = false; } });
    applyLightProps(wrap);
    return wrap;
  }

  function beamCone(color) {
    const geo = new THREE.ConeGeometry(1, 1, 32, 1, true);
    geo.translate(0, -0.5, 0); geo.rotateX(-Math.PI / 2);   // apex at origin, opening along +Z
    const mat = new THREE.ShaderMaterial({
      uniforms: { color: { value: new THREE.Color(color) }, strength: { value: 0.35 } },
      vertexShader: `varying float vZ; void main(){ vZ = position.z; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
      fragmentShader: `uniform vec3 color; uniform float strength; varying float vZ;
        void main(){ float a = strength * pow(1.0 - clamp(vZ,0.,1.), 1.6); gl_FragColor = vec4(color*a, a); }`,
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
    const m = new THREE.Mesh(geo, mat);
    m.raycast = () => {};
    return m;
  }
  function updateCone(w) {
    const u = w.userData, c = u.cone; if (!c) return;
    const len = 30, r = Math.tan(THREE.MathUtils.degToRad(u.angle)) * len;
    c.scale.set(r, r, len);
    c.material.uniforms.color.value.set(u.color);
    c.visible = u.beam;
  }

  function fogPatch(u) {
    const g = new THREE.Group(); g.name = 'FogPatch';
    const cv = document.createElement('canvas'); cv.width = cv.height = 128;
    const x = cv.getContext('2d'), gr = x.createRadialGradient(64, 64, 4, 64, 64, 64);
    gr.addColorStop(0, 'rgba(255,255,255,.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    x.fillStyle = gr; x.fillRect(0, 0, 128, 128);
    const tex = new THREE.CanvasTexture(cv);
    for (let i = 0; i < 16; i++) {
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, color: u.color, opacity: 0.32, depthWrite: false, transparent: true }));
      const a = Math.random() * Math.PI * 2, r = Math.random() * u.radius;
      s.position.set(Math.cos(a) * r, 0.25 + Math.random() * 0.35, Math.sin(a) * r);
      s.scale.setScalar(1.6 + Math.random() * 1.6);
      s.userData.phase = Math.random() * 10;
      s.raycast = () => {};
      g.add(s);
    }
    const hit = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.25, 0.1, 12), new THREE.MeshBasicMaterial({ color: 0x8090a0, transparent: true, opacity: 0.35 }));
    hit.position.y = 0.05; g.add(hit);
    return g;
  }

  let flash = null;
  function ensureLightning() {
    if (lightning) return;
    lightning = new THREE.DirectionalLight(0xc8d8ff, 0);
    lightning.position.set(-30, 60, 40); scene.add(lightning);
    flash = { next: 2, until: 0, bursts: 0 };
  }

  // ---- blood moon: a huge red moon behind the house, crimson sky and fog while any marker exists
  let moon = null, moonSaved = null;
  function ensureMoon() {
    if (moon) return;
    moon = new THREE.Group();
    const disc = new THREE.Mesh(new THREE.SphereGeometry(9, 40, 24), new THREE.MeshBasicMaterial({ color: 0xb3200c, fog: false }));
    const cv = document.createElement('canvas'); cv.width = cv.height = 128;
    const g = cv.getContext('2d'), gr = g.createRadialGradient(64, 64, 20, 64, 64, 64);
    gr.addColorStop(0, 'rgba(255,60,20,.55)'); gr.addColorStop(1, 'rgba(255,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(cv), fog: false, depthWrite: false, blending: THREE.AdditiveBlending }));
    halo.scale.setScalar(60);
    moon.add(disc, halo);
    moon.position.set(-75, 38, -125);
    const ml = new THREE.DirectionalLight(0xff2a10, 0); ml.position.copy(moon.position); moon.userData.light = ml;
    scene.add(moon, ml); moon.visible = false;
  }
  function moonTick() {
    if (!moon) return;
    const on = decor.children.some(o => o.userData.lkind === 'bloodmoon');
    if (on && !moon.visible) { moonSaved = { bg: scene.background.clone(), fog: scene.fog.color.clone() }; }
    moon.visible = on; moon.userData.light.intensity = on ? 0.9 : 0;
    if (on) { scene.background.setRGB(0.05, 0.004, 0.004); scene.fog.color.setRGB(0.08, 0.006, 0.005); }
    else if (moonSaved) { scene.background.copy(moonSaved.bg); scene.fog.color.copy(moonSaved.fog); moonSaved = null; }
  }

  // ---- coven chant: a synthesized droning choir as positional audio
  let listener = null;
  const audioOK = () => listener && listener.context.state === 'running';
  function startChant(wrap) {
    if (!listener) { listener = new THREE.AudioListener(); camera.add(listener); }
    const ctxA = listener.context;
    const out = ctxA.createGain(); out.gain.value = 0.0;
    const voices = [];
    const notes = [73.42, 110.0, 146.83, 174.61, 220.0];   // D minor stack
    for (const [i, f] of notes.entries()) {
      const o = ctxA.createOscillator(); o.type = 'sawtooth'; o.frequency.value = f; o.detune.value = (Math.random() - 0.5) * 14;
      const vib = ctxA.createOscillator(); vib.frequency.value = 4.5 + Math.random(); const vg = ctxA.createGain(); vg.gain.value = 3;
      vib.connect(vg).connect(o.detune);
      const g = ctxA.createGain(); g.gain.value = 0.12 / (1 + i * 0.4);
      for (const [fq, q, amp] of [[650, 9, 1], [1080, 11, 0.5], [2650, 14, 0.15]]) {   // "ah" formants
        const bp = ctxA.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = fq; bp.Q.value = q;
        const ag = ctxA.createGain(); ag.gain.value = amp;
        o.connect(bp).connect(ag).connect(g);
      }
      const swell = ctxA.createOscillator(); swell.frequency.value = 0.07 + i * 0.013; const sg = ctxA.createGain(); sg.gain.value = 0.06 / (1 + i * 0.4);
      swell.connect(sg).connect(g.gain);
      g.connect(out); voices.push(o, vib, swell);
    }
    const drone = ctxA.createOscillator(); drone.type = 'sine'; drone.frequency.value = 36.7;
    const dg = ctxA.createGain(); dg.gain.value = 0.25; drone.connect(dg).connect(out); voices.push(drone);
    voices.forEach(v => v.start());
    const pa = new THREE.PositionalAudio(listener);
    pa.setNodeSource(out); pa.setRefDistance(2.5); pa.setRolloffFactor(1.6); pa.setDistanceModel('inverse');
    pa.position.y = 1; wrap.add(pa);
    out.gain.setTargetAtTime(0.9, ctxA.currentTime + 0.1, 1.5);
    wrap.userData.dispose = () => { try { voices.forEach(v => v.stop()); pa.disconnect(); } catch (e) {} };
  }
  const wakeAudio = () => { if (listener && listener.context.state !== 'running') listener.context.resume(); };
  addEventListener('pointerdown', wakeAudio); addEventListener('keydown', wakeAudio);

  function applyLightProps(w) {
    const u = w.userData, L = u.light;
    if (u.lensMat) u.lensMat.emissive.set(u.color || '#fff');
    if (!L) { w.traverse(o => { if (o.isSprite) { o.material.color.set(u.color); } }); return; }
    L.color.set(u.color);
    if (L.isSpotLight) { L.angle = THREE.MathUtils.degToRad(u.angle); L.penumbra = u.penumbra; }
    L.castShadow = !!u.shadow;
    updateCone(w);
  }

  // ------------------------------------------------------------------ placement
  const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
  function pick(e, objs) {
    const r = renderer.domElement.getBoundingClientRect();
    mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(mouse, camera);
    return ray.intersectObjects(objs, true).filter(h => visibleChain(h.object) && !isGizmo(h.object));
  }
  const visibleChain = o => { if (o.material?.visible === false || o.isSkinnedMesh) return false; for (let p = o; p; p = p.parent) if (!p.visible) return false; return true; };
  const isGizmo = o => { for (let p = o; p; p = p.parent) if (p === ghost) return true; return false; };
  const surfaces = () => [house, ...(hood ? [hood.group] : []), decor];

  let ghostReady = Promise.resolve();
  function startPlace(key) {
    cancelPlace(true); select(null, true);
    placing = key; emit();
    return ghostReady = (async () => {
      let g;
      try { g = LIGHTS[key] ? makeLight(key, { ghost: true }) : await makeProp(key); }
      catch (e) { if (placing === key) cancelPlace(); say("That piece didn't load. Check your connection and try again."); return; }
      if (placing !== key || ghost) return;
      g.traverse(o => { if (o.isMesh && o.material && !o.material.isShaderMaterial) { o.material = o.material.clone(); o.material.transparent = true; o.material.opacity = 0.55; } });
      ghost = g; ghost.visible = false; scene.add(ghost);
    })();
  }
  function cancelPlace(quiet) {
    placing = null;
    if (ghost) { ghost.removeFromParent(); disposeLights(ghost); ghost = null; }
    if (!quiet) emit();
  }
  function disposeLights(o) { o.traverse(x => { if (x.isLight && x.shadow?.map) x.shadow.map.dispose(); }); o.userData.dispose?.(); }

  const el = renderer.domElement;
  let down = null;
  /** move the see-through copy under the pointer; false when there's nothing there to stand on */
  function aim(e) {
    if (!placing || !ghost) return false;
    const h = pick(e, surfaces().filter(s => s !== decor))[0];
    if (!h) { ghost.visible = false; return false; }
    ghost.visible = true;
    ghost.position.copy(h.point);
    if (catalog[placing]?.decal && h.face) {
      const n = h.face.normal.clone().transformDirection(h.object.matrixWorld);
      if (n.dot(ray.ray.direction) > 0) n.negate();
      ghost.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), n);
      ghost.position.addScaledVector(n, 0.012);
    } else {
      const toCam = camera.position.clone().sub(h.point); toCam.y = 0;
      ghost.rotation.set(0, Math.atan2(toCam.x, toCam.z), 0);
    }
    return true;
  }
  /** put the held piece down where the pointer is. keep = stay ready to place another. */
  async function place(e, keep) {
    const key = placing, at = { clientX: e.clientX, clientY: e.clientY }; if (!key) return;
    await ghostReady;
    if (placing !== key) return;
    if (!aim(at)) { say('Nothing to stand it on there. Aim at the lawn, the porch or a wall.'); return; }
    const pos = ghost.position.clone(), q = ghost.quaternion.clone();
    if (!keep) cancelPlace(true);
    const obj = LIGHTS[key] ? makeLight(key) : await makeProp(key);
    obj.position.copy(pos); obj.quaternion.copy(q);
    if (obj.userData.kind === 'light' && obj.userData.head && !LIGHTS[key].up) aimAtHouse(obj);
    decor.add(obj);
    if (obj.userData.rig) groundSnap(obj);
    commit();
    if (!keep) select(obj); else emit();
    return obj;
  }
  el.addEventListener('pointermove', aim);
  el.addEventListener('pointerdown', e => { down = { x: e.clientX, y: e.clientY }; });
  el.addEventListener('pointerup', e => {
    const d = down; down = null;
    if (!document.body.classList.contains('decorating') || !d || e.button) return;
    if (Math.hypot(e.clientX - d.x, e.clientY - d.y) > 6 || tc.dragging) return;
    if (placing) { place(e, e.shiftKey); return; }
    if (poseMode && selected?.userData.rig) {
      const hs = pick(e, [jointGroup]);
      if (hs[0]) { selectJoint(hs[0].object.userData.bone); return; }
    }
    const hits = pick(e, [decor]);
    let o = hits[0]?.object;
    while (o && !o.userData.decor) o = o.parent;
    select(o || null);
  });

  function aimAtHouse(w) {
    w.updateMatrixWorld(true);
    w.userData.head.lookAt(new THREE.Vector3(w.position.x * 0.7, 3.2, -1));
  }

  // ------------------------------------------------------------------ selection + inspector
  tc.addEventListener('dragging-changed', e => { orbit.enabled = !e.value; if (!e.value) commit(); });
  tc.addEventListener('objectChange', () => { if (jointSel) markPosed(); });

  function select(o, quiet) {
    if (jointGroup.parent) jointGroup.removeFromParent();
    poseMode = false; jointSel = null;
    selected = o;
    if (o) { tc.setSpace('world'); tc.setMode(tc.mode === 'rotate' && o.userData.kind === 'prop' ? 'rotate' : 'translate'); tc.attach(o); }
    else tc.detach();
    if (!quiet) emit();
  }

  function setMode(m) {
    if (!selected) return;
    if (poseMode) exitPose();
    tc.attach(selected); tc.setMode(m); tc.setSpace(m === 'translate' ? 'world' : 'local'); emit();
  }
  /** change one property of the selected lamp */
  function setProp(k, v) {
    const u = selected?.userData; if (!u) return;
    if (k === 'shadow' && v && shadowCount() >= 4) { say('Four shadow-casting lamps is the limit. Turn one off first.'); emit(); return; }
    u[k] = v;
    if (k === 'radius') { selected.children.filter(c => c.name === 'FogPatch').forEach(c => selected.remove(c)); selected.add(fogPatch(u)); }
    applyLightProps(selected);
  }
  const shadowCount = () => decor.children.filter(o => o.userData.shadow).length;

  function action(a) {
    if (!selected) return;
    if (a === 'del') { const s = selected; select(null); disposeLights(s); s.removeFromParent(); commit(); }
    if (a === 'dup') duplicate();
    if (a === 'ground') { groundSnap(selected); commit(); }
    if (a === 'pose') { poseMode ? exitPose() : enterPose(); emit(); }
    if (a === 'resetjoint' && jointSel) { jointSel.quaternion.copy(jointSel.userData.rest); commit(); }
    if (a === 'resetall') { setPreset(selected, presetsFor(catalog[selected.userData.id].rig)[0]); }
  }

  async function duplicate() {
    const s = serializeItem(selected);
    s.pos = [s.pos[0] + 0.8, s.pos[1], s.pos[2] + 0.4];
    const o = await buildItem(s);
    decor.add(o); select(o); commit();
  }

  function floorBelow(p) {
    ray.set(new THREE.Vector3(p.x, p.y + 2, p.z), new THREE.Vector3(0, -1, 0));
    const hit = ray.intersectObjects([house, ...(hood ? [hood.group] : [])], true).filter(h => visibleChain(h.object))[0];
    return hit ? hit.point.y : 0;
  }
  function groundSnap(o) {
    if (o.userData.kind === 'light') { o.position.y = floorBelow(o.position) + (o.userData.head ? 0.12 : 0); return; }
    if (catalog[o.userData.id]?.decal) return;
    o.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(o.userData.inner || o, true);
    const c = box.getCenter(new THREE.Vector3());
    ray.set(new THREE.Vector3(c.x, box.max.y + 0.5, c.z), new THREE.Vector3(0, -1, 0));
    const hit = ray.intersectObjects([house, ...(hood ? [hood.group] : [])], true).filter(h => visibleChain(h.object))[0];
    const floor = hit ? hit.point.y : 0;
    o.position.y += floor - box.min.y - (o.userData.bury || 0);
  }

  // ------------------------------------------------------------------ articulator
  const jointGroup = new THREE.Group(); jointGroup.name = 'JointHandles';
  const jointMat = new THREE.MeshBasicMaterial({ color: 0xffd21a, depthTest: false, transparent: true, opacity: 0.85 });
  const jointOn = new THREE.MeshBasicMaterial({ color: 0xff3b2a, depthTest: false });
  function enterPose() {
    const rig = selected.userData.rig;
    poseMode = true; jointSel = null; tc.detach();
    jointGroup.clear();
    const size = Math.max(0.025, new THREE.Box3().setFromObject(selected).getSize(new THREE.Vector3()).length() * 0.012);
    for (const n of rig.order) {
      const b = rig.bones[n];
      const s = new THREE.Mesh(new THREE.SphereGeometry(size, 10, 8), jointMat);
      s.renderOrder = 999; s.userData.bone = b; s.userData.follow = b;
      jointGroup.add(s);
    }
    scene.add(jointGroup);
  }
  function exitPose() { poseMode = false; jointSel = null; if (jointGroup.parent) jointGroup.removeFromParent(); if (selected) tc.attach(selected); }
  function selectJoint(b) {
    jointSel = b;
    jointGroup.children.forEach(s => s.material = s.userData.bone === b ? jointOn : jointMat);
    tc.attach(b); tc.setMode('rotate'); tc.setSpace('local');
    emit();
  }
  function markPosed() { selected.userData.posed = true; selected.userData.posedStamp = (selected.userData.posedStamp || 0) + 1; }
  function setPreset(o, name) {
    const rig = o.userData.rig, kind = catalog[o.userData.id].rig;
    const res = applyPreset(o.userData.inner, rig, kind, name);
    o.userData.bury = res.bury;
    o.userData.inner.rotation.z = res.flip ? Math.PI : 0;
    o.userData.inner.updateMatrixWorld(true);
    o.userData.posed = true;
    o.userData.posedStamp = (o.userData.posedStamp || 0) + 1;
    if (res.snap !== false) groundSnap(o);
    if (poseMode) enterPose();
    commit();
  }

  // ------------------------------------------------------------------ originals on/off
  const hiddenGroups = new Set();
  const lampsNamed = re => (ctx.lights || []).filter(l => re.test(l.userData.name || ''));
  function setOriginal(group, show) {
    if (show) hiddenGroups.delete(group); else hiddenGroups.add(group);
    if (group === 'Red lights') { for (const l of redLights) l.visible = show; house.traverse(o => { if (/^Red_Fixtures/.test(o.name)) o.visible = show; }); }
    else { const re = ORIGINAL_GROUPS[group]; house.traverse(o => { if (re.test(o.name)) o.visible = show; }); }
    if (group === 'Horned figure and candles') lampsNamed(/^Candle_/).forEach(l => { l.visible = show; });
    if (group === EVERYDAY) lampsNamed(/^Star_/).forEach(l => { l.visible = show; });
    scene.userData.clean = hiddenGroups.has('Stone altar') && hiddenGroups.has('Horned figure and candles');
    dispatchEvent(new Event('helloween:relight'));
  }
  const ORIGINALS = [...Object.keys(ORIGINAL_GROUPS), 'Red lights'], SEASONAL = ORIGINALS.filter(g => g !== EVERYDAY);
  function showOriginal(g, on) { setOriginal(g, on); commit(); emit(); }
  /** clean slate: put away everything that only comes out for Halloween, or bring it all back */
  function cleanSlate(on) { for (const g of SEASONAL) setOriginal(g, !on); commit(); emit(); }
  const isClean = () => SEASONAL.every(g => hiddenGroups.has(g));

  // ------------------------------------------------------------------ serialize / undo / share
  const r4 = v => +v.toFixed(4);
  function serializeItem(o) {
    const u = o.userData;
    const s = { kind: u.kind, pos: o.position.toArray().map(r4), quat: o.quaternion.toArray().map(r4), scale: o.scale.toArray().map(r4) };
    if (u.kind === 'prop') {
      s.id = u.id;
      if (u.rig && u.posed) s.pose = capturePose(u.rig);
      if (u.inner.rotation.z) s.flip = true;
      if (u.bury) s.bury = u.bury;
    } else {
      Object.assign(s, { lkind: u.lkind, color: u.color, intensity: u.intensity, angle: u.angle, penumbra: u.penumbra,
        effect: u.effect, beam: u.beam, shadow: u.shadow, radius: u.radius });
      if (u.head) s.aim = u.head.quaternion.toArray().map(r4);
    }
    return s;
  }
  async function buildItem(s) {
    let o;
    if (s.kind === 'prop') {
      if (!catalog[s.id]) return null;
      o = await makeProp(s.id);
      if (s.pose && o.userData.rig) { applyPose(o.userData.rig, s.pose); o.userData.posed = true; o.userData.posedStamp = 1; }
      if (s.flip) o.userData.inner.rotation.z = Math.PI;
      o.userData.bury = s.bury || 0;
    } else {
      o = makeLight(s.lkind, s);
      if (s.aim && o.userData.head) o.userData.head.quaternion.fromArray(s.aim);
    }
    o.position.fromArray(s.pos); o.quaternion.fromArray(s.quat); o.scale.fromArray(s.scale);
    return o;
  }
  function serialize(withStage = false) {        // lighting travels with files and links, but isn't part of undo
    return { v: 1, items: decor.children.map(serializeItem), hidden: [...hiddenGroups], ...(withStage ? { stage: ctx.stage?.serialize(), hour: Math.round(ctx.getHour() * 100) / 100 } : {}) };
  }
  let building = false;
  async function load(state) {
    building = true;
    select(null);
    for (const o of [...decor.children]) { disposeLights(o); o.removeFromParent(); }
    const objs = await Promise.all((state.items || []).map(buildItem));
    objs.forEach(o => o && decor.add(o));
    const away = new Set((state.hidden || []).flatMap(g => OLD_NAMES[g] || [g]));
    for (const g of ORIGINALS) if (away.has(g) === !hiddenGroups.has(g)) setOriginal(g, !away.has(g));
    building = false; emit();
  }
  function commit() {
    if (building) return;
    const s = JSON.stringify(serialize());
    if (undo[undo.length - 1] !== s) { undo.push(s); if (undo.length > 60) undo.shift(); redo.length = 0; emit(); }
    try { localStorage.setItem('helloween-layout', s); } catch (e) {}
  }
  async function doUndo() { if (undo.length < 2) return; redo.push(undo.pop()); await load(JSON.parse(undo[undo.length - 1])); persist(); }
  async function doRedo() { if (!redo.length) return; const s = redo.pop(); undo.push(s); await load(JSON.parse(s)); persist(); }
  function persist() { try { localStorage.setItem('helloween-layout', undo[undo.length - 1]); } catch (e) {} }

  async function toB64(str) {
    const cs = new Blob([str]).stream().pipeThrough(new CompressionStream('gzip'));
    const buf = new Uint8Array(await new Response(cs).arrayBuffer());
    let bin = ''; buf.forEach(b => bin += String.fromCharCode(b));
    return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  async function fromB64(s) {
    const bin = atob(s.replace(/-/g, '+').replace(/_/g, '/'));
    const buf = Uint8Array.from(bin, c => c.charCodeAt(0));
    const ds = new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'));
    return new Response(ds).text();
  }

  async function clear() { await load({ items: [], hidden: [] }); commit(); say('The yard is back to how we built it. Undo brings your pieces back.'); }
  function exportFile() {
    const blob = new Blob([JSON.stringify(serialize(true), null, 1)], { type: 'application/json' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'helloween-layout.json'; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }
  async function importFile(f) {
    let st; try { st = JSON.parse(await f.text()); if (!st || !Array.isArray(st.items)) throw 0; } catch (e) { say("That isn't a Helloween yard file. Look for one named helloween-layout.json."); return; }
    await load(st); ctx.stage?.load(st.stage); if (+st.hour >= 0) ctx.setHour(+st.hour % 24); commit(); say('Yard opened.');
  }
  const shareUrl = async () => location.origin + location.pathname + '#d=' + await toB64(JSON.stringify(serialize(true)));

  // ------------------------------------------------------------------ keys
  addEventListener('keydown', e => {
    if (!document.body.classList.contains('decorating') || /INPUT|SELECT|TEXTAREA/.test(document.activeElement?.tagName)) return;
    const mod = e.metaKey || e.ctrlKey;
    if (mod && e.key.toLowerCase() === 'z') { e.preventDefault(); e.shiftKey ? doRedo() : doUndo(); return; }
    if (e.key === 'Escape') { if (placing) cancelPlace(); else if (poseMode) { exitPose(); emit(); } else select(null); }
    if (!selected) return;
    const k = e.key.toLowerCase();
    if (k === 'w' || k === 'e' || k === 'r') setMode({ w: 'translate', e: 'rotate', r: 'scale' }[k]);
    if (k === 'd' && !mod) duplicate();
    if (mod && k === 'd') { e.preventDefault(); duplicate(); }
    if (k === 'g') { groundSnap(selected); commit(); }
    if (k === 'delete' || k === 'backspace') action('del');
  });

  // ------------------------------------------------------------------ per-frame behaviours + effects
  const tmpV = new THREE.Vector3(), clock = new THREE.Clock();
  function update() {
    const t = clock.getElapsedTime();
    if (jointGroup.parent) jointGroup.children.forEach(s => s.userData.follow.getWorldPosition(s.position));
    moonTick();
    const dec = document.body.classList.contains('decorating');
    for (const o of decor.children) if (o.userData.markerOnly) o.visible = dec;
    for (const o of decor.children) {
      const u = o.userData;
      if (u.kind === 'prop') propBehaviours(o, u, t);
      else lightEffects(o, u, t);
    }
    if (lightning && flash) {
      const any = decor.children.some(o => o.userData.lkind === 'lightning');
      if (!any) lightning.intensity = 0;
      else if (t > flash.next) {
        if (t < flash.until) lightning.intensity = 9 * (0.5 + Math.random() * 0.5);
        else if (flash.bursts > 0) { flash.bursts--; flash.until = t + 0.06 + Math.random() * 0.08; flash.next = t + 0.05 + Math.random() * 0.12; lightning.intensity = 0; }
        else { lightning.intensity = 0; flash.next = t + 4 + Math.random() * 9; flash.bursts = 2 + Math.floor(Math.random() * 3); flash.until = flash.next + 0.08; }
      } else lightning.intensity = 0;
    }
  }
  function propBehaviours(o, u, t) {
    const b = u.behaviors, ph = (u.uid * 1.37) % 6.28;
    const inner = u.inner;
    if (b.includes('bob')) { inner.position.y = 0.15 + 0.12 * Math.sin(t * 1.3 + ph); inner.rotation.z = 0.06 * Math.sin(t * 0.9 + ph); }
    if (b.includes('swing')) inner.rotation.z = 0.05 * Math.sin(t * 1.1 + ph);
    if (b.includes('sway_body')) { inner.rotation.z = 0.02 * Math.sin(t * 0.8 + ph); inner.rotation.x = 0.015 * Math.sin(t * 0.55 + ph * 2); }
    if (b.includes('levitate')) { inner.position.y = 0.12 * Math.sin(t * 0.7 + ph); inner.rotation.y = 0.06 * Math.sin(t * 0.25 + ph); inner.rotation.z = 0.03 * Math.sin(t * 0.4); }
    if (b.includes('pulse') || b.includes('flicker')) {
      const k = b.includes('flicker') ? 0.75 + 0.25 * Math.sin(t * 13 + ph) * Math.sin(t * 7.3) + 0.1 * Math.random() : 0.65 + 0.35 * Math.sin(t * 2.2 + ph);
      if (u.propLight) u.propLight.intensity = u.baseIntensity * k;
      inner.traverse(m => { if (m.userData.emit0) m.material.emissiveIntensity = m.userData.emit0 * k; });
    }
    if (b.includes('eyes_follow') && u.named.Eye) for (const e of u.named.Eye) { e.lookAt(camera.position); e.rotateY(Math.PI); }
    if (b.includes('creak') && u.named.Lid) u.named.Lid[0].rotation.y = -0.6 + 0.45 * Math.sin(t * 0.5 + ph);
    if (b.includes('flap') && u.named.Wing) u.named.Wing.forEach((w, i) => w.rotation.z = (w.name.includes('_L') ? 1 : -1) * 0.7 * Math.sin(t * 14 + i));
    if (b.includes('flutter') && u.named.Wing) u.named.Wing.forEach(w => w.rotation.z = (w.name.includes('_L') ? 1 : -1) * 0.5 * (0.5 + 0.5 * Math.sin(t * 1.6 + ph)));
    if (b.includes('orbit') && u.named.Bat) inner.rotation.y = t * 0.6 + ph;
    if (b.includes('peck') && u.named.Head) { const s = Math.floor(t * 1.4 + ph); u.named.Head[0].rotation.y = Math.sin(s * 12.9898) * 0.9; }
    if (b.includes('sway') && u.rig && !poseMode) {
      for (const n of u.rig.order) {
        const bn = u.rig.bones[n];
        if (!bn.userData.swayBase || u.posedStamp !== bn.userData.stamp) { bn.userData.swayBase = bn.quaternion.clone(); bn.userData.stamp = u.posedStamp; }
        const i = +n.split('_')[1] || 0;
        bn.quaternion.copy(bn.userData.swayBase).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0.05 * Math.sin(t * 1.2 + i * 0.6 + ph), 0, 0.05 * Math.cos(t * 0.9 + i * 0.5 + ph))));
      }
    }
  }
  function lightEffects(o, u, t) {
    const L = u.light; if (!L && !u.lkind) return;
    const ph = (u.uid * 2.1) % 6.28;
    if (u.lkind === 'fog') { o.children.forEach(g => g.name === 'FogPatch' && g.children.forEach(s => { if (s.isSprite) { s.position.x += Math.sin(t * 0.2 + s.userData.phase) * 0.002; s.material.opacity = 0.22 + 0.1 * Math.sin(t * 0.5 + s.userData.phase); } })); return; }
    if (!L) return;
    let k = 1, col = null;
    switch (u.effect) {
      case 'flicker': k = 0.7 + 0.2 * Math.sin(t * 11 + ph) * Math.sin(t * 6.7) + 0.15 * Math.random(); break;
      case 'pulse': k = 0.55 + 0.45 * Math.sin(t * 2 + ph); break;
      case 'strobe': { const hz = matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : window.__hwFast ? 9 : 2.8; k = hz ? ((t * hz + ph) % 1 < 0.2 ? 1 : 0) : 0.5; break; }   // 3 flashes a second unless the lighting desk allows more
      case 'cycle': col = new THREE.Color().setHSL((t * 0.05 + ph) % 1, 1, 0.5); break;
      case 'sweep': if (u.head) { u.head.rotation.y = 0.9 * Math.sin(t * 0.35 + ph); } break;
    }
    L.intensity = u.intensity * k;
    if (col) { L.color.copy(col); u.lensMat.emissive.copy(col); if (u.cone) u.cone.material.uniforms.color.value.copy(col); }
    if (u.lensMat && !col) u.lensMat.emissiveIntensity = 2 * k;
    if (u.flame) u.flame.scale.y = 0.8 + 0.3 * k;
    if (u.coals) { u.coals.material.emissiveIntensity = 1.2 + 0.8 * k; o.children.forEach(c => { if (c.userData.flick !== undefined) c.scale.y = 0.6 + 0.6 * Math.abs(Math.sin(t * 7 + c.userData.flick)); }); }
  }

  // ------------------------------------------------------------------ boot
  const ready = (async () => {
    await loadCatalog();
    let state = null;
    const m = location.hash.match(/#d=([\w-]+)/);
    if (m) { try { state = JSON.parse(await fromB64(m[1])); } catch (e) { console.warn('bad share link', e); } }
    if (!state) { try { state = JSON.parse(localStorage.getItem('helloween-layout') || 'null'); } catch (e) {} }
    if (state) { await load(state); if (state.stage) ctx.stage?.load(state.stage); if (+state.hour >= 0) ctx.setHour(+state.hour % 24); }
    commit();
  })();

  const info = o => ({ uid: o.userData.uid, kind: o.userData.kind, id: o.userData.id || o.userData.lkind, rig: !!o.userData.rig,
    name: o.userData.kind === 'prop' ? catalog[o.userData.id].name : LIGHTS[o.userData.lkind].name });
  return { update, ready, setDecorating, decor, catalog, startPlace, cancelPlace, aim, place, select, setMode, setProp, action, clear, exportFile, importFile, shareUrl,
    undo: doUndo, redo: doRedo, commit, ORIGINALS, showOriginal, cleanSlate, isClean, isShown: g => !hiddenGroups.has(g),
    busy: () => decor.children.length > 0 || !!ghost || !!selected,
    items: () => decor.children.map(info), pickItem: id => select(decor.children.find(o => o.userData.uid === id) || null),
    presets: () => (selected?.userData.rig ? presetsFor(catalog[selected.userData.id].rig) : []), setPreset: n => selected?.userData.rig && setPreset(selected, n),
    joints: () => selected?.userData.rig?.order || [], pickJoint: n => { if (!poseMode) enterPose(); selectJoint(selected.userData.rig.bones[n]); },
    get placing() { return placing; }, get placingName() { return placing && (catalog[placing] || LIGHTS[placing]).name; },
    get selected() { return selected; }, get selectedInfo() { return selected && { ...info(selected), type: LIGHTS[selected.userData.lkind]?.type, u: selected.userData, desc: catalog[selected.userData.id]?.desc }; },
    get mode() { return poseMode ? 'pose' : tc.mode; }, get posing() { return poseMode; }, get joint() { return jointSel?.name || null; },
    get canUndo() { return undo.length > 1; }, get canRedo() { return redo.length > 0; } };
}
