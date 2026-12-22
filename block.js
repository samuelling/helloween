// The rest of the street. Its plan is real: every house stands where a real one does, faces the same way and is about
// the same size (block.json). The houses themselves are made up: six designs and a garage, sculpted once each in
// src/exterior/block.py, then mirrored and repainted. Roads, fences, wires and bare trees are street.glb.
import * as THREE from 'three';
import { bakeLit, takeBake, lamps } from './materials.js?v=30';

const SOLID = /^(B_)?(hb_|brick|stone|concrete|paint_floor|granite|pole|bark|steel|plastic|lawn|asphalt|drive|litter|walk|mulch|gutter)/;

export async function addBlock(scene, loader, mats, models) {
  const [plan, homes, street] = await Promise.all([fetch('block.json?v=1').then(r => r.json()), loader.loadAsync('homes.glb?v=1'), loader.loadAsync('street.glb?v=1')]);
  const group = new THREE.Group(); group.name = 'Block'; const solid = [], NO_SHADOW = /glass|lamp|led_|curtain|shade|room_|wire|art$/;
  const put = (o, m) => { o.material = m; o.receiveShadow = true; o.castShadow = !NO_SHADOW.test(m.name); if (m.transparent) o.renderOrder = 5; };

  // ---------------------------------------------------------------- road, yards, fences, trees
  const head = bakeLit(mats.led_warm.clone()); head.name = 'led_street'; head.emissive.setRGB(1, .5, .17); head.emissiveIntensity = 0; street.scene.userData.head = head;      // the lamp heads dim with daylight, not with the desk
  street.scene.traverse(o => { if (!o.isMesh) return; takeBake(o.geometry); const n = (o.material.name || '').replace(/^m_/, ''); put(o, n === 'led_warm' ? head : mats[n] || o.material); if (n === 'led_warm') { o.userData.nightGlow = 4.2; delete head.userData.power; } o.name = 'B_' + n; if (SOLID.test(n)) solid.push(o); });
  group.add(street.scene);

  // ---------------------------------------------------------------- the houses
  const parts = {}, paints = {};
  homes.scene.updateMatrixWorld(true);
  homes.scene.traverse(o => { if (!o.isMesh) return; takeBake(o.geometry); (parts[o.name[0]] ||= []).push({ geo: o.geometry, m: o.matrixWorld.clone(), slot: (o.material.name || '').replace(/^m_/, '') }); });
  const paint = (slot, colour, lit) => {
    const i = plan.slots.indexOf(slot), key = `${slot}@${i < 0 ? '' : colour}@${lit}`; if (paints[key]) return paints[key]; const base = mats[slot]; const inside = /^(room_|shade|curtain|art|walnut)/.test(slot); if (i < 0 && lit && !inside) return base;
    const m = base.clone(); m.name = slot; if (i >= 0) m.color.setRGB(...plan.paint[colour][i]);
    if (!lit && m.userData.power) { delete m.userData.power; m.emissive.set(0); m.color.multiplyScalar(.5); }
    return (paints[key] = bakeLit(m, { uLit: { value: !lit ? 0 : inside ? 2.6 : 1 } }));
  };
  // a plain box just inside each house's walls, so no hairline gap round a door ever lets you through
  const BODY = { A: [8.6, 12.4], B: [9.6, 11.6], C: [9, 11.8], D: [11.8, 9.2], E: [8.8, 13.2], F: [8, 11.4], G: [6.2, 6] }, ghost = new THREE.MeshBasicMaterial({ visible: false });
  for (const h of plan.homes) {
    const g = new THREE.Group(); g.name = 'Home_' + h.k; g.position.set(h.x, h.y, h.z); g.rotation.y = h.turn; g.scale.set(h.mirror ? -h.s : h.s, h.s, h.s);
    for (const p of parts[h.k]) { const o = new THREE.Mesh(p.geo, null); put(o, paint(p.slot, h.paint, h.lit)); o.name = 'Home_' + p.slot; o.matrixAutoUpdate = false; o.matrix.copy(p.m); g.add(o); if (SOLID.test(p.slot)) solid.push(o); }
    const [w, d] = BODY[h.k], b = new THREE.Mesh(new THREE.BoxGeometry(w - .32, 6, d - .32), ghost); b.name = 'Home_body'; b.position.set(0, 2.9, -d / 2); g.add(b); solid.push(b);
    group.add(g);
  }
  // ---------------------------------------------------------------- shrubs and covered cars, borrowed from our own yard without its red light
  const src = {}; models.traverse(o => { if (o.isMesh && /^(Shrub_[0-3]|Driveway_Car)/.test(o.name || o.parent.name)) { const k = /^(Shrub_\d|Driveway_Car)/.exec(o.name) || /^(Shrub_\d|Driveway_Car)/.exec(o.parent.name); (src[k[0]] ||= []).push(o); } });
  const borrow = (k, x, y, z, ry, s) => { for (const o of src[k] || []) {
    if (!o.userData.plain) { const q = o.userData.plain = o.geometry.clone(); for (const a of ['bake', 'bake2']) { const b = q.attributes[a]; if (!b) continue; const c = new Float32Array(b.count * 3); for (let i = 0; i < b.count; i++) { c[i * 3] = 0; c[i * 3 + 1] = b.getY(i) * .3; c[i * 3 + 2] = Math.max(.35, b.getZ(i)); } q.setAttribute(a, new THREE.BufferAttribute(c, 3)); } }
    const m = new THREE.Mesh(o.userData.plain, o.material), f = o.matrixWorld.clone(); f.elements[12] = f.elements[13] = f.elements[14] = 0;
    m.matrixAutoUpdate = false; m.matrix.compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), ry), new THREE.Vector3(s, s, s)).multiply(f); m.name = 'Borrowed_' + k; m.castShadow = m.receiveShadow = true; group.add(m); if (k[0] === 'D') solid.push(m); } };
  models.updateMatrixWorld(true);
  plan.shrubs.forEach(([x, y, z, s], i) => borrow(`Shrub_${i % 4}`, x, y, z, i * 1.7, s / .85)); plan.cars.forEach(([x, y, z, r]) => borrow('Driveway_Car', x, y, z, r, 1));

  // ---------------------------------------------------------------- street lamps: two real ones by our yard, the rest worked out in the shader
  const near = plan.lamps.filter(l => Math.abs(l[0]) < 20), far = plan.lamps.filter(l => Math.abs(l[0]) >= 20);
  for (const [x, y, z] of near) { const l = new THREE.PointLight(0xffa95a, 60, 32, 2); l.position.set(x, y - .1, z); l.userData.nightLight = 60; group.add(l); }
  far.slice(0, 4).forEach((l, i) => lamps.uLamp.value[i].set(...l));
  scene.add(group);
  return { group, solid, lamps: plan.lamps };
}
