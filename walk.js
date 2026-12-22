// First-person walking for the Helloween scene: WASD + mouse look (pointer lock), touch sticks on phones,
// BVH-accelerated collision so you can climb the porch steps, bump into skeletons and not walk through walls.
import * as THREE from 'three';
import { PointerLockControls } from 'three/addons/controls/PointerLockControls.js';
import { computeBoundsTree, disposeBoundsTree, acceleratedRaycast } from 'https://cdn.jsdelivr.net/npm/three-mesh-bvh@0.8.3/build/index.module.js';

THREE.BufferGeometry.prototype.computeBoundsTree = computeBoundsTree;
THREE.BufferGeometry.prototype.disposeBoundsTree = disposeBoundsTree;
THREE.Mesh.prototype.raycast = acceleratedRaycast;

import { LOST } from './fog.js?v=1';

const EYE = 1.62, RADIUS = 0.28, STEP_UP = 0.42, WALK = 2.0, RUN = 4.5, GRAV = 18, JUMP = 5.2;
const NO_COLLIDE = /leaf|grass|glass|wire|curtain|shade|Room_|String_Lights|Flame|Candle|Twine|Antler|Basket|Wreath|Star_|Horns|Ghost|__/i;   // '__' = parts of the display, which have simple stand-ins

export function initWalk({ scene, camera, renderer, orbit, root, ui, solid = [], fog, sound }) {
  // ---- collision set (static meshes, world-space BVH)
  const colliders = [];
  root.updateMatrixWorld(true);
  root.traverse(o => {
    if (!o.isMesh || o.isSkinnedMesh || NO_COLLIDE.test(o.name) || NO_COLLIDE.test(o.parent?.name || '')) return;
    o.geometry.computeBoundsTree({ maxLeafTris: 8 });
    colliders.push(o);
  });
  for (const m of solid) { m.updateWorldMatrix(true, false); if (!m.geometry.boundsTree) m.geometry.computeBoundsTree({ maxLeafTris: 8 }); colliders.push(m); }      // the block's houses share geometry, so this runs once a design
  const floorSet = colliders;

  const ray = new THREE.Raycaster();
  const shown = o => { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true; };
  const plc = new PointerLockControls(camera, renderer.domElement);
  const state = { on: false, vel: new THREE.Vector3(), vy: 0, feet: new THREE.Vector3(), keys: {}, grounded: true,
                  touchMove: new THREE.Vector2(), torch: null, lost: 0, carry: null };

  // flashlight (F)
  const torch = new THREE.SpotLight(0xffd7a0, 0, 18, 0.45, 0.6, 2);
  torch.position.set(0, 0, 0); torch.target.position.set(0, 0, -1);
  camera.add(torch); camera.add(torch.target);
  if (!camera.parent) scene.add(camera);

  function floorAt(p, from = 1.0, below = 3) {
    ray.set(new THREE.Vector3(p.x, p.y + from, p.z), new THREE.Vector3(0, -1, 0));
    ray.far = from + below;
    const h = ray.intersectObjects(floorSet, false).find(x => shown(x.object));
    return h ? h.point.y : -Infinity;
  }

  function blocked(p, dir, dist) {
    // three horizontal probes: ankle (above step height), waist, head
    for (const y of [STEP_UP + 0.05, 0.95, 1.55]) {
      ray.set(new THREE.Vector3(p.x, p.y + y, p.z), dir);
      ray.far = dist + RADIUS;
      const h = ray.intersectObjects(colliders, false).find(x => shown(x.object));
      if (h) return h;
    }
    return null;
  }

  const lock = () => { try { renderer.domElement.requestPointerLock()?.catch?.(() => {}); } catch (e) { /* refused: dragging still works */ } };
  function enter(spawn) {
    state.on = true; state.carry = null; fog.walking = true; orbit.enabled = false;
    const s = spawn || { pos: [2.2, 0, 16.2], look: [0.2, 2.9, 0] };
    state.feet.set(s.pos[0], 0, s.pos[2]);
    state.feet.y = floorAt(state.feet.clone().setY(1), 1.5, 9); if (!isFinite(state.feet.y)) state.feet.y = 0; state.vel.set(0, 0, 0); state.vy = 0;
    camera.position.copy(state.feet).add(new THREE.Vector3(0, EYE, 0));
    camera.lookAt(...s.look);
    camera.fov = 70; camera.updateProjectionMatrix();
    if (!matchMedia('(pointer: coarse)').matches) { lock(); setTimeout(() => { if (state.on && !plc.isLocked) ui.onLoose?.(); }, 900); }      // some windows refuse the mouse until you click: dragging looks round meanwhile
    ui.onWalk?.(true);
  }
  function exit() {
    state.on = false; orbit.enabled = true; fog.walking = false; fog.veil = 0; state.carry = null; sound()?.setFog(0);
    orbit.target.copy(camera.position).add(camera.getWorldDirection(new THREE.Vector3()).multiplyScalar(4));
    if (plc.isLocked) plc.unlock();
    ui.onWalk?.(false);
  }
  plc.addEventListener('unlock', () => { if (state.on && !matchMedia('(pointer: coarse)').matches) ui.onPaused?.(); });

  addEventListener('keydown', e => {
    state.keys[e.code] = true;
    if (!state.on) return;
    if (e.code === 'KeyF') torch.intensity = torch.intensity ? 0 : 60;
    if (e.code === 'Space' && state.grounded) { state.vy = JUMP; state.grounded = false; }
  });
  addEventListener('keyup', e => { state.keys[e.code] = false; });

  let drag = null;
  renderer.domElement.addEventListener('pointerdown', e => { if (state.on && !plc.isLocked && e.pointerType === 'mouse') { drag = [e.clientX, e.clientY]; lock(); e.stopImmediatePropagation(); } }, true);      // before the bench's own handles see it
  addEventListener('pointerup', () => { drag = null; });
  addEventListener('pointermove', e => { if (!drag || !state.on || plc.isLocked) return; const q = new THREE.Euler().setFromQuaternion(camera.quaternion, 'YXZ'); q.y -= (e.clientX - drag[0]) * .004; q.x = THREE.MathUtils.clamp(q.x - (e.clientY - drag[1]) * .004, -1.4, 1.4); camera.quaternion.setFromEuler(q); drag = [e.clientX, e.clientY]; });

  // ---- touch: left half = move stick, right half = look
  const touches = new Map();
  const el = renderer.domElement;
  el.addEventListener('touchstart', e => {
    if (!state.on) return;
    for (const t of e.changedTouches) touches.set(t.identifier, { x0: t.clientX, y0: t.clientY, x: t.clientX, y: t.clientY,
      left: t.clientX < innerWidth / 2 });
  }, { passive: true });
  el.addEventListener('touchmove', e => {
    if (!state.on) return;
    for (const t of e.changedTouches) {
      const s = touches.get(t.identifier); if (!s) continue;
      if (s.left) state.touchMove.set((t.clientX - s.x0) / 60, (t.clientY - s.y0) / 60).clampLength(0, 1);
      else {
        const e2 = new THREE.Euler().setFromQuaternion(camera.quaternion, 'YXZ');
        e2.y -= (t.clientX - s.x) * 0.005; e2.x = THREE.MathUtils.clamp(e2.x - (t.clientY - s.y) * 0.005, -1.4, 1.4);
        camera.quaternion.setFromEuler(e2);
      }
      s.x = t.clientX; s.y = t.clientY;
    }
  }, { passive: true });
  el.addEventListener('touchend', e => {
    for (const t of e.changedTouches) { const s = touches.get(t.identifier); if (s?.left) state.touchMove.set(0, 0); touches.delete(t.identifier); }
  });

  const fwd = new THREE.Vector3(), right = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
  function update(dt) {
    if (!state.on) return;
    dt = Math.min(dt, 0.05);
    const k = state.keys;
    let mx = (k.KeyD || k.ArrowRight ? 1 : 0) - (k.KeyA || k.ArrowLeft ? 1 : 0) + state.touchMove.x;
    let mz = (k.KeyW || k.ArrowUp ? 1 : 0) - (k.KeyS || k.ArrowDown ? 1 : 0) - state.touchMove.y;
    const deep = fog.depth(state.feet.x, state.feet.z), thick = THREE.MathUtils.smoothstep(deep, 2, LOST), speed = ((k.ShiftLeft || k.ShiftRight) ? RUN : WALK) * (1 - .35 * thick);
    camera.getWorldDirection(fwd); fwd.y = 0; fwd.normalize();
    right.crossVectors(fwd, up).normalize();
    const want = new THREE.Vector3().addScaledVector(fwd, mz).addScaledVector(right, mx);
    if (want.lengthSq() > 1) want.normalize();
    want.multiplyScalar(speed);
    // the fog walks you out: for a few steps your feet go home whatever you press
    if (state.carry) { const c = state.carry; c.t += dt; const own = THREE.MathUtils.smoothstep(c.t, 2.6, 4.2); want.multiplyScalar(own).addScaledVector(c.dir, WALK * 1.15 * (1 - own)); if (own >= 1) state.carry = null; }
    fog.veil = Math.max(state.carry ? 1 - THREE.MathUtils.smoothstep(state.carry.t, .5, 2.4) : 0, state.carry ? 0 : THREE.MathUtils.smoothstep(deep, LOST - 4.5, LOST - .4));
    sound()?.setFog(Math.max(thick, fog.veil));
    state.vel.lerp(want, 1 - Math.exp(-12 * dt));

    // horizontal move with wall sliding (two passes)
    let step = state.vel.clone().multiplyScalar(dt);
    for (let pass = 0; pass < 2 && step.lengthSq() > 1e-8; pass++) {
      const len = step.length(), dir = step.clone().divideScalar(len);
      const hit = blocked(state.feet, dir, len);
      if (!hit) { state.feet.add(step); break; }
      const n = hit.face ? hit.face.normal.clone().transformDirection(hit.object.matrixWorld) : dir.clone().negate();
      n.y = 0; n.normalize();
      const allowed = Math.max(0, hit.distance - RADIUS);
      state.feet.addScaledVector(dir, allowed);
      step.addScaledVector(dir, -allowed);
      step.addScaledVector(n, -step.dot(n));       // slide along the wall
    }
    // far enough in, nothing is visible: that's when the street turns round under you
    if (!state.carry && fog.depth(state.feet.x, state.feet.z) > LOST) {
      const t = fog.turn(state.feet.x, state.lost++); state.feet.set(t.x, 0, t.z); state.feet.y = floorAt(new THREE.Vector3(t.x, 1, t.z), 1.5, 9); if (!isFinite(state.feet.y)) state.feet.y = 0;
      const dir = new THREE.Vector3(t.look[0] - t.x, 0, t.look[1] - t.z).normalize(); camera.quaternion.setFromEuler(new THREE.Euler(0, Math.atan2(-dir.x, -dir.z), 0, 'YXZ'));
      state.carry = { t: 0, dir }; state.vel.copy(dir).multiplyScalar(WALK); state.vy = 0; state.grounded = true; fog.veil = 1; sound()?.breath(); ui.onTurned?.(state.lost);
    }

    // vertical: step up onto stairs, fall with gravity
    const floor = floorAt(state.feet, STEP_UP + 0.05);
    state.vy -= GRAV * dt;
    state.feet.y += state.vy * dt;
    if (state.feet.y <= floor + 0.001) { state.feet.y = floor; state.vy = 0; state.grounded = true; }
    else if (state.feet.y - floor < 0.06 && state.vy <= 0) { state.feet.y = floor; state.vy = 0; state.grounded = true; }
    else state.grounded = false;
    if (!isFinite(state.feet.y)) state.feet.y = 0;

    const bob = state.grounded ? Math.sin(performance.now() / 160) * 0.025 * (state.vel.length() / RUN) : 0;
    camera.position.set(state.feet.x, state.feet.y + EYE + bob, state.feet.z);
  }

  return { enter, exit, update, state, get on() { return state.on; }, lock, torch };
}
