// The yard itself: loads the baked scene, runs the lights, camera and picture. ui.js draws everything around it.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { initWalk } from './walk.js?v=29';
import { addBlock } from './block.js?v=1';
import { FogPass } from './fog.js?v=1';
import { initDecorator } from './decorator.js?v=28';
import { initStage } from './stage.js?v=23';
import { initUI } from './ui.js?v=28';
import { skyAt } from './sun.js?v=23';
import { initSound } from './sound.js?v=28';
import { light as baked, lamps as farLamps, loadMaterials, bakeLit, takeBake, makeSky } from './materials.js?v=28';

const PUBLIC_PHOTOS = new Set(['IMG_9899.jpeg','IMG_0134.jpeg','IMG_0135.jpeg','IMG_0136.jpeg',
  'IMG_0137.jpeg','IMG_0138.jpeg','IMG_0140.jpeg']);

const $ = id => document.getElementById(id);
const view = $('view');
/** picture settings; the bench changes these and calls relight() */
const set = { hour: 20.5, rolling: false, power: 1, bloom: 0.28, exposure: 2.2, photo: false, creep: 0 };
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, matchMedia('(pointer: coarse)').matches ? 1.25 : 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.shadowMap.autoUpdate = false;                 // the display stands still: redraw shadows only when something moves
renderer.toneMapping = THREE.NeutralToneMapping;      // keeps the red floodlights red instead of washing them pink
view.prepend(renderer.domElement);
renderer.domElement.setAttribute('aria-label', 'The yard in 3D');

const scene = new THREE.Scene();
const sky = makeSky(); scene.add(sky);
scene.background = new THREE.Color(0x05070d);
scene.fog = new THREE.FogExp2(0x05070d, 0.008);
const camera = new THREE.PerspectiveCamera(60, 1, 0.05, 400);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.86;           // low views look up at the figure; the floor below keeps the camera out of the ground
controls.maxDistance = 75;
controls.addEventListener('change', () => {});

const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4, depthTexture: new THREE.DepthTexture(1, 1, THREE.UnsignedIntType) }));   // 4x anti-aliasing: clapboards and balusters shimmer without it
composer.addPass(new RenderPass(scene, camera));
const fog = new FogPass(camera); composer.addPass(fog);
// a single not-a-number pixel would spread through the blur and black out the frame: drop them here
composer.addPass(new ShaderPass({ uniforms: { tDiffuse: { value: null } }, vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  fragmentShader: 'varying vec2 u; uniform sampler2D tDiffuse; float k(float x){ return x > 0. ? min(x, 40.) : 0.; } void main(){ vec4 c = texture2D(tDiffuse, u); gl_FragColor = vec4(k(c.r), k(c.g), k(c.b), 1.); }' }));
const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.28, 0.45, 1.0);
composer.addPass(bloom);
composer.addPass(new OutputPass());

const hemi = new THREE.HemisphereLight(0xbfd4ff, 0x2a2018, 0);
scene.add(hemi);
const lights = [];
let info, walk, deco, stageDesk, sound, ui, range = { red: 0, warm: 0, sky: 1 }, envDirty = 2;

function resize() {
  const w = view.clientWidth, h = view.clientHeight; if (!w || !h) return;
  renderer.setSize(w, h); composer.setPixelRatio(renderer.getPixelRatio()); composer.setSize(w, h);
  camera.aspect = w / h; camera.updateProjectionMatrix();
  if (ui) composer.render();       // no blank flash when the bench folds
}
new ResizeObserver(resize).observe(view);

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const NO_SHADOW = /glass|lamp|led_|flame|curtain|shade|Room_|grass|wire/i;
const say = t => { $('loadingText').textContent = t; };
let most = 0; THREE.DefaultLoadingManager.onProgress = (u, n, all) => { most = Math.max(most, n / Math.max(all, 24)); const b = $('loadingBar'); if (b) b.style.width = (100 * most).toFixed(1) + '%'; };

async function loadScene() {
  const root = new THREE.Group(); root.name = 'Scene';
  say('Hanging the clapboards…');
  const [mats, house, models] = await Promise.all([loadMaterials(Math.min(8, renderer.capabilities.getMaxAnisotropy())), loader.loadAsync('house.glb?v=5'), loader.loadAsync('models.glb?v=4')]);
  house.scene.traverse(o => { if (!o.isMesh) return; takeBake(o.geometry); o.material = mats[(o.material.name || '').replace(/^m_/, '')] || o.material;
    o.receiveShadow = true; o.castShadow = !NO_SHADOW.test(o.name + (o.material.name || '')); if (o.material.transparent) o.renderOrder = 5; });
  models.scene.traverse(o => { if (!o.isMesh) return; o.castShadow = o.receiveShadow = true; if (takeBake(o.geometry)) { if (!o.material.userData.b) { bakeLit(o.material); o.material.userData.b = 1; } if (o.material.transparent) { o.material.transparent = false; o.material.alphaTest = 0.4; } } });
  root.add(house.scene, models.scene);
  say('Raising the dead…');
  const disp = await loader.loadAsync('display.glb?v=2');
  disp.scene.traverse(o => { if (!o.isMesh) return; o.castShadow = o.receiveShadow = true; if (o.isSkinnedMesh) o.frustumCulled = false; if (o.material.emissive?.getHex()) o.castShadow = false; });
  root.add(disp.scene);
  // stand-ins so you bump into the skeletons and the altar (posed, skinned bones are slow to test against)
  const spots = await fetch('spots.json?v=1').then(r => r.json()), ghost = new THREE.MeshBasicMaterial({ visible: false });
  const post = (name, x, y, z, r, h) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(r * .8, r, h, 8), ghost); m.name = name; m.position.set(x, z + h / 2, -y); root.add(m); };
  for (const [n, [x, y]] of Object.entries(spots)) if (!n.startsWith('Porch')) post(n + '_body', x, y, 0, .27, 1.2);
  post('Cairn_body', -3.3, -5.3, 0, 1.0, .9);
  scene.add(root);
  say('Waking the neighbours…'); let block = null; try { block = await addBlock(scene, loader, mats, models.scene); fog.setLamps(block.lamps); } catch (e) { console.warn('the block failed to load', e); }
  return { root, block };
}

Promise.all([fetch('scene.json?v=21').then(r => r.json()), fetch('light.json?v=4').then(r => r.json()), loadScene()]).then(async ([json, rng, { root, block }]) => {
  info = json; range = rng;
  info.cameras.push({ name: 'Block', photo: '', pos: [-19, 31, 50], target: [4, 0, 5], vfov: 46 });
  walk = initWalk({ scene, camera, renderer, orbit: controls, root, solid: block ? block.solid : [], fog, sound: () => sound,
    ui: { onWalk: on => ui.walking(on), onPaused: () => ui.paused(), onLoose: () => ui.say('Click the yard, then move the mouse to look around.'), onTurned: n => ui.turned(n) } });
  for (const L of info.lights) {
    const col = new THREE.Color().setRGB(...L.color);
    let l;
    if (L.type === 'SUN') {
      l = new THREE.DirectionalLight(col, 0); l.target.position.set(0, 2, 0); scene.add(l.target);
      l.castShadow = true; l.shadow.mapSize.set(4096, 4096); l.shadow.bias = -0.0004; l.shadow.normalBias = 0.02;
      Object.assign(l.shadow.camera, { left: -50, right: 50, top: 40, bottom: -40, near: 1, far: 170 });
    } else {
      l = L.type === 'SPOT' ? new THREE.SpotLight(col, 0, 0, L.angle, L.blend, 2) : new THREE.PointLight(col, 0, 9, 2);
      l.position.set(...L.pos);
      if (L.type === 'SPOT') { l.target.position.set(...L.target); scene.add(l.target); }
      if (L.shadow) { l.castShadow = true; l.shadow.mapSize.set(2048, 2048); l.shadow.bias = -0.0006; l.shadow.normalBias = 0.012; l.shadow.radius = 2.5; l.shadow.camera.near = 0.2; l.shadow.camera.far = 30; }
    }
    l.userData = L; scene.add(l); lights.push(l);
  }
  scene.traverse(o => { if (o.isMesh && o.material.userData?.power) glows.add(o.material); });
  stageDesk = initStage({ scene, lights, invalidate: () => { envDirty = 12; }, onChange: () => ui?.refresh('stage') });
  let figure = null; root.traverse(o => { if (!figure && /^Horned_Figure/.test(o.name)) figure = o; });
  const mouth = figure && new THREE.Box3().setFromObject(figure), figureAt = mouth && [(mouth.min.x + mouth.max.x) / 2, mouth.min.y + 1.5, (mouth.min.z + mouth.max.z) / 2];
  sound = initSound({ camera, isClean: () => scene.userData.clean, isBlack: () => stageDesk.black, figure: () => figureAt, onChange: () => ui?.refresh('sound'), say: t => ui?.say(t) });
  deco = initDecorator({ lights, sound, getHour: () => set.hour, setHour: h => { set.hour = h; set.rolling = false; applyLighting(); ui?.refresh('view'); }, scene, camera, renderer, orbit: controls, root, hood: block, getCreep: () => set.creep, setCreep: v => { set.creep = v; applyLighting(); }, stage: stageDesk, redLights: lights.filter(l => l.userData.red),
    onChange: () => ui?.refresh('deco'), say: t => ui?.say(t) });
  await deco.ready;
  ui = initUI({ deco, stage: stageDesk, sound, walk, camera, cameras: info.cameras, set, relight: applyLighting, goTo, hasPhoto: c => PUBLIC_PHOTOS.has(c?.photo), get current() { return current; }, updatePhoto,
    snapshot: () => { composer.render(); return new Promise(ok => renderer.domElement.toBlob(ok, 'image/png')); } });
  applyLighting(); resize(); goTo(info.cameras[0], false);
  window.__hw = { fog, block, THREE, scene, camera, deco, walk, stage: stageDesk, renderer, composer, controls, ui, set, sound, goTo: n => goTo(info.cameras.find(c => c.name === n), false), lights };
  ui.ready(); renderer.shadowMap.needsUpdate = true;
  const clock = new THREE.Clock(); let frame = 0, slow = 0.016, since = 0;
  renderer.setAnimationLoop(() => {
    const dt = clock.getDelta();
    if (walk && walk.on) walk.update(dt); else { tween(); controls.update(); if (camera.position.y < .12) camera.position.y = .12; }
    if (set.rolling) { set.hour = (set.hour + dt * 24 / 45) % 24; applyLighting(); }       // a whole day in 45 seconds
    frameLighting();
    deco.update(); ui.update();
    // shadows: every other frame while props are out or being moved, otherwise only when asked
    if (deco.busy?.() ? frame++ % 2 === 0 : frame++ < 6) renderer.shadowMap.needsUpdate = true;
    if (envDirty && --envDirty === 0) captureReflections();
    composer.render();
    // keep it smooth: if frames run long, trade a little sharpness for speed
    if (!document.hidden && !set.rolling && dt < 0.5) { slow = slow * 0.97 + dt * 0.03; if (++since > 120 && slow > 0.030 && renderer.getPixelRatio() > 0.7) { renderer.setPixelRatio(Math.max(0.7, renderer.getPixelRatio() * 0.8)); resize(); since = 0; slow = 0.02; } }
  });
}).catch(e => { console.error(e); if ($('loading') && !ui) say("The yard didn't load. Check your connection, then reload the page."); });

// ------------------------------------------------------------ lighting controls
const PI = Math.PI, glows = new Set(), tmpC = new THREE.Color();
let rollTick = 0, day = 0, sky0 = skyAt(set.hour), nightThings = null;
/** Slow things: sun, sky, fog, exposure. Runs when the clock or a slider moves. */
function applyLighting() {
  const k = sky0 = skyAt(set.hour), d = day = k.day, u = sky.material.uniforms;
  for (const l of lights) if (l.userData.type === 'SUN') {
    l.position.copy(k.dir).multiplyScalar(70).add(l.target.position); const m = Math.max(k.s.r, k.s.g, k.s.b); l.visible = m > .002; l.intensity = PI * m; if (m) l.color.copy(k.s).multiplyScalar(1 / m); }
  u.zen.value.copy(k.z); u.hor.value.copy(k.h); u.glow.value.copy(k.g); u.cloud.value.copy(k.c); u.disc.value.copy(k.s).multiplyScalar(9); u.sun.value.copy(k.dir); u.stars.value = k.stars;
  scene.fog.color.copy(k.f); scene.background.copy(k.f); scene.fog.density = 0.008 * (1 - d) + 0.0025 * d;
  scene.userData.day = d; baked.uClean.value = scene.userData.clean ? 1 : 0;
  if (!nightThings) { nightThings = []; scene.traverse(o => { if (o.userData.nightGlow || o.userData.nightLight) nightThings.push(o); }); }
  for (const o of nightThings) o.isLight ? (o.intensity = o.userData.nightLight * (1 - d)) : (o.material.emissiveIntensity = o.userData.nightGlow * (1 - 0.95 * d));
  // the fog wall takes the colour of the air: grey-blue at night, white by day, gold at either end
  fog.setCreep(set.creep); const F = fog.u; { const c = F.uAir.value.copy(k.h).lerp(k.a, .45), g = c.r * .3 + c.g * .5 + c.b * .2; c.lerp(tmpC.setRGB(g * .96, g * 1.02, g), .66).multiplyScalar(1 + 1.75 * k.stars); } F.uSunC.value.copy(k.s).multiplyScalar(.16); F.uSunD.value.copy(k.dir);
  F.uLampC.value.setRGB(1, .47, .17).multiplyScalar(.95 * (1 - d)); farLamps.uLampC.value.setRGB(1, .397, .102).multiplyScalar(60 * (1 - d));
  bloom.strength = set.bloom * (1 - 0.8 * d);
  renderer.toneMappingExposure = set.exposure * k.e;
  if (!set.rolling || ++rollTick % 4 === 0) renderer.shadowMap.needsUpdate = true;      // a moving sun only needs fresh shadows every few frames
  envDirty = set.rolling ? envDirty || 60 : 12;
}
/** Every frame: the lighting desk moves the lamps, and the baked bounce, windows and lenses follow them. */
function frameLighting() {
  const d = day, k = sky0, R = stageDesk.update(d, set.power);
  baked.uRed.value.copy(R.bounce).multiplyScalar(PI * range.red);
  baked.uWarm.value.setRGB(1.9, 1.24, .70).multiply(R.warm).multiplyScalar(PI * range.warm * (1 - 0.85 * d));
  tmpT.copy(R.sky).lerp(WHITE, 1 - k.stars);                      // the desk's moon colour only counts once it's properly dark
  baked.uSky.value.copy(k.a).multiply(tmpT).multiplyScalar(PI);
  baked.uFill.value.copy(k.a).multiplyScalar(.42).add(tmpC.copy(k.s).multiplyScalar(.055)).multiplyScalar(PI * (1 - k.stars) * THREE.MathUtils.smoothstep(k.el, -4, 8));
  sky.material.uniforms.tint.value.copy(tmpT);
  // things you place aren't in the bake: give them an average of the same light
  hemi.color.copy(k.a).multiply(tmpT).multiplyScalar(1.12 - .38 * d).add(tmpC.copy(R.bounce).multiplyScalar(.03));
  hemi.groundColor.copy(k.a).multiplyScalar(.34).add(tmpC.copy(k.s).multiplyScalar(.02)).add(tmpC.copy(R.bounce).multiplyScalar(.055)); hemi.intensity = PI;
  fog.u.uRed.value.copy(R.bounce).multiplyScalar(1.1 * (1 - .9 * d));
  const w = Math.max(R.warm.r, R.warm.g, R.warm.b);
  for (const m of glows) {
    const red = m.name === 'spotglass' || m.name === 'led_red';
    if (m.name === 'spotglass') { const q = Math.max(R.lens.r, R.lens.g, R.lens.b, 1e-5); m.emissive.copy(R.lens).multiplyScalar(1 / q); m.emissiveIntensity = m.userData.power * Math.min(1.5, q); }
    else m.emissiveIntensity = m.userData.power * (1 - 0.85 * d) * (red ? 1 : w);
  }
  const lum = (R.bounce.r + R.bounce.g + R.bounce.b) + .4 + 6 * (k.h.g - .0115);
  scene.environmentIntensity = envLevel > 0 ? THREE.MathUtils.clamp(lum / envLevel, .1, 2.5) : 1;
  if (envDirty === 1) envLevel = lum;
  sound?.update(R.bounce.r + R.bounce.g + R.bounce.b);
}
const tmpT = new THREE.Color(), WHITE = new THREE.Color(1, 1, 1);
let envLevel = 0;
window.addEventListener('helloween:relight', applyLighting);
// reflections in the wet street and the window glass: a look around from the middle of the road
const cubeRT = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
const cube = new THREE.CubeCamera(0.2, 320, cubeRT), pmrem = new THREE.PMREMGenerator(renderer); cube.position.set(0.5, 1.1, 12.6);
let envRT = null;
function captureReflections() {
  const tm = renderer.toneMapping; renderer.toneMapping = THREE.NoToneMapping; const old = scene.environment; scene.environment = null;
  cube.update(renderer, scene); const rt = pmrem.fromCubemap(cubeRT.texture); renderer.toneMapping = tm;
  scene.environment = rt.texture; envRT?.dispose(); envRT = rt;
}

// ------------------------------------------------------------ camera presets
let anim = null, current = null;
function goTo(c, smooth = true) {
  if (walk && walk.on) walk.exit();
  current = c;
  ui?.refresh('view');
  const to = { pos: new THREE.Vector3(...c.pos), tgt: new THREE.Vector3(...c.target), fov: c.vfov };
  if (!smooth) { camera.position.copy(to.pos); controls.target.copy(to.tgt); camera.fov = to.fov;
    camera.updateProjectionMatrix(); return updatePhoto(); }
  anim = { t0: performance.now(), from: { pos: camera.position.clone(), tgt: controls.target.clone(), fov: camera.fov }, to };
  updatePhoto();
}
function tween() {
  if (!anim) return;
  let t = Math.min(1, (performance.now() - anim.t0) / 1400); const e = t < .5 ? 4*t*t*t : 1 - (-2*t+2)**3/2;
  camera.position.lerpVectors(anim.from.pos, anim.to.pos, e);
  controls.target.lerpVectors(anim.from.tgt, anim.to.tgt, e);
  camera.fov = anim.from.fov + (anim.to.fov - anim.from.fov) * e; camera.updateProjectionMatrix();
  if (t >= 1) anim = null;
}
function updatePhoto() {
  const img = $('photo'), ok = current && PUBLIC_PHOTOS.has(current.photo);
  if (ok) img.src = 'photos/' + current.photo.replace('.jpeg', '.jpg');
  img.style.opacity = (set.photo && ok) ? 0.55 : 0;
}
addEventListener('keydown', e => { if (e.code === 'KeyQ' && walk?.on) walk.exit(); });
controls.addEventListener('start', () => { anim = null; });
