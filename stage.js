// Stage lighting for the whole yard. Step 1 pick a look, step 2 tweak it, step 3 string looks into a show.
// The advanced desk exposes every group of fixtures: two colours, level, effect and speed.
// Flashing is held to 3 a second (the photosensitive-epilepsy guideline) unless the viewer opts in.
import * as THREE from 'three';

const GROUPS = {
  wash: { name: 'House floods', hint: 'two big floods on the porch and front wall' },
  ups: { name: 'Uplights', hint: 'staves and girls' },
  stakes: { name: 'Altar spots', hint: 'five stakes aimed at the stone altar' },
  strobe: { name: 'Strobe head', hint: 'wide flood in the middle of the yard' },
  beams: { name: 'Sky beams', hint: 'two searchlights behind the house' },
  warm: { name: 'Windows + candles', hint: 'rooms, lanterns, LED candles' },
  moon: { name: 'Moon + sky', hint: 'soft light from above' },
  street: { name: 'Street lamps', hint: 'over the road' },
};
export const FX = { steady: 'Steady', flicker: 'Flicker', breathe: 'Breathe', heartbeat: 'Heartbeat', strobe: 'Strobe', chase: 'Chase', alternate: 'Alternate', cycle: 'Colour cycle', glitch: 'Failing power', lightning: 'Lightning', sweep: 'Sweep' };
const ch = (c, l = 1, fx = 'steady', s = 1, c2 = '#ff7a1a') => ({ c, c2, l, fx, s });
const base = o => ({ wash: ch('#ff1408'), ups: ch('#ff1408'), stakes: ch('#ff1408'), strobe: ch('#ffffff', 0, 'strobe'), beams: ch('#9fc4ff', 0, 'sweep'), warm: ch('#ffffff'), moon: ch('#ffffff'), street: ch('#ffffff'), haze: 0.12, ...o });
export const LOOKS = {
  yard: { name: 'Our yard', icon: '🩸', look: base({}) },
  hell: { name: 'Hellmouth', icon: '🔥', look: base({ wash: ch('#ff1a00', 1.1, 'flicker', .8), ups: ch('#ff4a08', 1.5, 'flicker', 1.3), stakes: ch('#ff5a10', 1.8, 'flicker', 1.6), street: ch('#ffffff', 0), moon: ch('#ff5a3a', .8), haze: .5 }) },
  heart: { name: 'Heartbeat', icon: '🫀', look: base({ wash: ch('#ff0c06', 1.15, 'heartbeat'), ups: ch('#ff0c06', 1.1, 'heartbeat'), stakes: ch('#ff0c06', 1.3, 'heartbeat'), warm: ch('#ff9a80', .35), street: ch('#ffffff', .15), haze: .3 }) },
  coven: { name: 'Blacklight coven', icon: '🟣', look: base({ wash: ch('#5a16ff', 1.7), ups: ch('#19ff6a', 1.3, 'breathe', .6), stakes: ch('#b020ff', 1.8), warm: ch('#ffb070', .55), street: ch('#ffffff', .1), moon: ch('#8a7cff', 1), haze: .35 }) },
  seance: { name: 'Candles only', icon: '🕯️', look: base({ wash: ch('#ff1408', 0), ups: ch('#ff8a30', .10, 'flicker', .7), stakes: ch('#ff8a30', .28, 'flicker', .9), warm: ch('#ffd9b0', 1.5, 'flicker', .5), street: ch('#ffffff', 0), moon: ch('#a8c4ff', 1.5), haze: .08 }) },
  moon: { name: 'Blue moon', icon: '🌙', look: base({ wash: ch('#2a62ff', .85), ups: ch('#8fd0ff', .9), stakes: ch('#ff1408', 1.1), warm: ch('#ffd2a0', 1.1), street: ch('#ffffff', 0), moon: ch('#9cc0ff', 4), haze: .25 }) },
  swamp: { name: 'Swamp', icon: '🐸', look: base({ wash: ch('#1cff3a', .7, 'breathe', .4, '#b8ff20'), ups: ch('#b8ff20', 1, 'breathe', .5), stakes: ch('#18ffa0', 1.3, 'breathe', .3), warm: ch('#e8ff9a', .5), street: ch('#ffffff', .1), moon: ch('#8affb0', 1.2), haze: .7 }) },
  storm: { name: 'Thunderstorm', icon: '🌩️', look: base({ wash: ch('#1c3cff', .28), ups: ch('#5a80ff', .4), stakes: ch('#ff1408', .7), strobe: ch('#cfe0ff', 1.5, 'lightning'), warm: ch('#ffe0b8', .7, 'glitch', .4), street: ch('#ffffff', .25, 'glitch', .5), moon: ch('#8fa8ff', 1.4, 'lightning'), haze: .3 }) },
  strobe: { name: 'Strobe', icon: '⚡', look: base({ wash: ch('#ff1408', .35), ups: ch('#ff1408', .5), stakes: ch('#ff1408', .7), strobe: ch('#ffffff', 1.6, 'strobe'), warm: ch('#ffffff', .3), street: ch('#ffffff', 0), haze: .35 }) },
  power: { name: 'Failing power', icon: '💡', look: base({ wash: ch('#ffd8a0', .55, 'glitch'), ups: ch('#ff1408', 1, 'glitch', .7), stakes: ch('#ff1408', 1, 'glitch', .5), warm: ch('#ffffff', 1.2, 'glitch', .8), street: ch('#ffffff', .8, 'glitch', .6), haze: .15 }) },
  siren: { name: 'Sirens', icon: '🚨', look: base({ wash: ch('#ff1008', 1.3, 'alternate', 1, '#1a3cff'), ups: ch('#ff1008', 1.2, 'alternate', 1, '#1a3cff'), stakes: ch('#ff1408', .8), warm: ch('#ffffff', .8), street: ch('#ffffff', .6), haze: .3 }) },
  carnival: { name: 'Dead carnival', icon: '🎪', look: base({ wash: ch('#ff20a0', 1, 'cycle', .8), ups: ch('#ffd020', 1.8, 'chase', 1, '#ff1408'), stakes: ch('#20e0ff', 1.8, 'chase', 1.3, '#ff20c0'), beams: ch('#ffd060', .9, 'sweep', 1), warm: ch('#ffffff', 1), street: ch('#ffffff', .1), haze: .55 }) },
};
const clone = o => JSON.parse(JSON.stringify(o));

export function initStage(ctx) {
  const { scene, camera, lights, setRed, invalidate } = ctx;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let look = clone(LOOKS.yard.look), from = null, fadeT = 0, fadeDur = 0, active = 'yard', fast = false, thunder = false, black = 1, blackTo = 1;
  let cues = [], playing = -1, holdUntil = 0, dirty = 0;
  const now = () => performance.now() / 1000, col = new THREE.Color();

  // ---------------------------------------------------------------- extra fixtures: strobe head, sky beams, visible haze
  const strobe = new THREE.SpotLight(0xffffff, 0, 0, 1.05, 0.9, 2); strobe.position.set(-0.3, 2.3, 10.4); strobe.target.position.set(0, 3, 0); scene.add(strobe, strobe.target);
  const coneMat = () => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { c: { value: new THREE.Color() } },
    vertexShader: 'varying float h; varying vec3 n, v; void main(){ h = uv.y; vec4 p = modelViewMatrix * vec4(position, 1.); n = normalize(normalMatrix * normal); v = normalize(-p.xyz); gl_Position = projectionMatrix * p; }',
    fragmentShader: 'varying float h; varying vec3 n, v; uniform vec3 c; void main(){ float e = pow(abs(dot(normalize(n), normalize(v))), 1.8); float q = clamp(h, 0., 1.), a = e * pow(q, 1.7) * smoothstep(1., .9, q); gl_FragColor = vec4(c * a, 1.); }' });
  function cone(pos, target, ang, len) {
    const g = new THREE.CylinderGeometry(0.03, Math.tan(ang) * len, len, 40, 1, true); g.translate(0, -len / 2, 0); g.rotateX(-Math.PI / 2);
    const m = new THREE.Mesh(g, coneMat()); m.position.copy(pos); m.lookAt(target); m.raycast = () => {}; m.renderOrder = 8; m.frustumCulled = false; scene.add(m); return m;
  }
  const rig = { wash: [], ups: [], stakes: [], warm: [], street: [] };
  for (const l of lights) { const n = l.userData.name; const g = /^Red_Wash/.test(n) ? 'wash' : /^Red_Up/.test(n) ? 'ups' : /^Red_Stake/.test(n) ? 'stakes' : /Glow/.test(n) ? 'warm' : /^Street/.test(n) ? 'street' : null; if (g) rig[g].push(l); }
  const hazeCones = [];
  for (const g of ['wash', 'ups', 'stakes']) rig[g].forEach((l, i) => hazeCones.push({ g, i, l, m: cone(l.position, l.target.position, Math.min(l.angle, .42) * (g === 'wash' ? 1 : .8), g === 'wash' ? 9 : g === 'ups' ? 4.2 : 3.2), k: g === 'wash' ? .16 : .22 }));
  const beams = [-1, 1].map(s => cone(new THREE.Vector3(9.5 * s, .2, -12), new THREE.Vector3(9.5 * s, 30, -14), .045, 60));

  // ---------------------------------------------------------------- effects
  const hash = x => { const s = Math.sin(x * 127.1) * 43758.5453; return s - Math.floor(s); };
  const noise = x => { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return hash(i) * (1 - u) + hash(i + 1) * u; };
  const hzMax = () => (fast ? 12 : 2.8);
  let bolt = { next: 0, flashes: [] };
  function boltK(t) {
    if (t > bolt.next + 1.6) { const n = 1 + Math.floor(Math.random() * 3); bolt = { next: t + 3 + Math.random() * 8, flashes: [] }; let q = bolt.next; for (let i = 0; i < n; i++) { bolt.flashes.push([q, .5 + Math.random() * .5]); q += .36 + Math.random() * .3; } if (thunder) clap(bolt.next - t + .5 + Math.random() * 1.6); }
    let k = 0; for (const [q, a] of bolt.flashes) if (t > q) k = Math.max(k, a * Math.exp(-(t - q) * 9)); return k;
  }
  /** brightness and colour of fixture i of n in a channel, as linear light */
  function evalCh(c, i, n, t, out) {
    let k = 1, mix = 0, hue = -1; const s = c.s, ph = i * 1.7;
    switch (reduce && ['strobe', 'lightning', 'glitch', 'alternate'].includes(c.fx) ? 'breathe' : c.fx) {
      case 'flicker': k = .72 + .4 * noise(t * 6 * s + ph * 9) * noise(t * 2.3 * s + ph * 5 + 40) + .16 * noise(t * 11 * s + ph); break;
      case 'breathe': k = .5 + .5 * Math.sin(t * 1.6 * s + ph * .6); k = .12 + .88 * k; mix = .5 + .5 * Math.sin(t * .7 * s + ph); if (c.c2 === '#ff7a1a') mix = 0; break;
      case 'heartbeat': { const q = (t * 1.05 * s) % 1; k = .16 + .84 * Math.max(Math.exp(-Math.pow((q - .08) / .055, 2)), .7 * Math.exp(-Math.pow((q - .30) / .07, 2))); break; }
      case 'strobe': { const hz = Math.min(hzMax(), 2.8 * s); k = (t * hz) % 1 < .16 ? 1 : 0; break; }
      case 'chase': { const p = (t * 1.6 * s) % n, d = Math.min(Math.abs(i - p), n - Math.abs(i - p)); k = .07 + 1.2 * Math.exp(-d * d * 1.6); mix = i % 2; break; }
      case 'alternate': { const q = Math.sin(t * Math.min(fast ? 6 : 1.4, 1.1 * s) * Math.PI * 2 + (i % 2) * Math.PI); k = .35 + .65 * Math.abs(q); mix = q > 0 ? 0 : 1; break; }
      case 'cycle': hue = (t * .045 * s + i * .33) % 1; break;
      case 'glitch': { const b = Math.floor(t * Math.min(2.8, 2.2 * s) + ph * 3); k = hash(b) < .3 ? .06 + .3 * hash(b + 9) : hash(b) < .45 ? .55 : 1; break; }
      case 'lightning': k = boltK(t); break;
    }
    out.set(c.c); if (mix > 0) out.lerp(col.set(c.c2), mix); if (hue >= 0) out.setHSL(hue, 1, .5);
    return out.multiplyScalar(Math.max(0, c.l * k));
  }
  const A = new THREE.Color(), Bc = new THREE.Color();
  function value(g, i, n, t, out) {
    evalCh(look[g], i, n, t, out);
    if (g === 'moon' && look.moon.fx === 'lightning') out.set(look.moon.c).multiplyScalar(look.moon.l * (.35 + 14 * boltK(t)));
    if (from) { const u = Math.min(1, (t - fadeT) / fadeDur); evalCh(from[g], i, n, t, Bc); out.lerp(Bc, 1 - u * u * (3 - 2 * u)); }
    return out.multiplyScalar(black);
  }
  const put = (l, c, cd) => { const m = Math.max(c.r, c.g, c.b, 1e-6); l.color.setRGB(c.r / m, c.g / m, c.b / m); l.intensity = cd * m; };

  /** called every frame: writes all fixtures and returns what the baked light and the props need */
  const R = { bounce: new THREE.Color(), warm: new THREE.Color(), sky: new THREE.Color(), street: new THREE.Color(), lens: new THREE.Color(), haze: 0 };
  function update(day, master) {
    const t = now(); black += (blackTo - black) * .18; if (Math.abs(blackTo - black) < .004) black = blackTo;
    if (from && t - fadeT >= fadeDur) { from = null; invalidate(); }
    if (playing >= 0 && t > holdUntil && !from) next();
    const n = 1 - day; R.bounce.setRGB(0, 0, 0); R.lens.setRGB(0, 0, 0);
    for (const [g, w] of [['wash', .82], ['stakes', .14], ['ups', .04]]) rig[g].forEach((l, i) => {
      const c = value(g, i, rig[g].length, t, A).multiplyScalar(master * n); put(l, c, l.userData.watts / (4 * Math.PI)); if (l.visible) { col.copy(c).multiplyScalar(w / rig[g].length); R.bounce.add(col); col.copy(c).multiplyScalar(1 / (3 * rig[g].length)); R.lens.add(col); } l.userData.now = (l.userData.now || new THREE.Color()).copy(l.visible ? c : col.setRGB(0, 0, 0));
    });
    value('warm', 0, 1, t, R.warm); rig.warm.forEach(l => { l.color.setRGB(1, .56, .24).multiply(col.copy(R.warm)); l.intensity = l.userData.watts / (4 * Math.PI) * n; });
    value('street', 0, 1, t, R.street); rig.street.forEach(l => { l.color.setRGB(...l.userData.color).multiply(R.street); l.intensity = l.userData.watts / (4 * Math.PI) * n; });
    value('moon', 0, 1, t, R.sky);
    const s = value('strobe', 0, 1, t, A).multiplyScalar(n); put(strobe, s, 210); col.copy(s).multiplyScalar(.9); R.bounce.add(col);
    const hz = from ? THREE.MathUtils.lerp(from.haze, look.haze, Math.min(1, (t - fadeT) / fadeDur)) : look.haze; R.haze = hz;
    for (const h of hazeCones) { h.m.visible = hz > .01 && n > .05; h.m.material.uniforms.c.value.copy(h.l.userData.now).multiplyScalar(hz * h.k); }
    beams.forEach((b, i) => { const c = value('beams', i, 2, t, A).multiplyScalar(n * .35); b.visible = Math.max(c.r, c.g, c.b) > .003; b.material.uniforms.c.value.copy(c); const a = t * .32 * look.beams.s + i * 2.4; b.lookAt(b.position.x + Math.sin(a) * 16, 30, b.position.z - 4 + Math.cos(a * .8) * 9); });
    return R;
  }

  // ---------------------------------------------------------------- thunder (synthesised)
  let ac = null;
  function clap(delay) {
    ac ||= new (window.AudioContext || window.webkitAudioContext)(); const t = ac.currentTime + delay, len = 4.5, b = ac.createBuffer(1, ac.sampleRate * len, ac.sampleRate), d = b.getChannelData(0); let y = 0;
    for (let i = 0; i < d.length; i++) { const q = i / ac.sampleRate; y = y * .985 + (Math.random() * 2 - 1) * .1; d[i] = y * (Math.exp(-q * 1.1) + .6 * Math.exp(-Math.pow((q - 1.1) / .4, 2)) + .4 * Math.exp(-Math.pow((q - 2.3) / .5, 2))); }
    const s = ac.createBufferSource(); s.buffer = b; const f = ac.createBiquadFilter(); f.type = 'lowpass'; f.frequency.setValueAtTime(900, t); f.frequency.exponentialRampToValueAtTime(90, t + 3); const g = ac.createGain(); g.gain.value = .9; s.connect(f).connect(g).connect(ac.destination); s.start(t);
  }

  // ---------------------------------------------------------------- looks, cues, saving
  function go(l, dur = 1.6, id = null) { from = dur > 0 ? clone(look) : null; fadeT = now(); fadeDur = Math.max(.01, dur); look = clone(l); active = id; invalidate(); setRed(look.wash.c); draw(); save(); }
  function next() { if (!cues.length) { playing = -1; return; } playing = (playing + 1) % cues.length; const c = cues[playing]; go(c.look, c.fade, null); holdUntil = now() + c.fade + c.hold; draw(); }
  const serialize = () => ({ look, active, cues, fast: false });
  function load(s) { if (!s) return; if (s.look) look = { ...base({}), ...clone(s.look) }; active = s.active ?? null; cues = Array.isArray(s.cues) ? s.cues.map(c => ({ name: String(c.name || 'Cue').slice(0, 40), hold: +c.hold || 8, fade: +c.fade || 0, look: { ...base({}), ...c.look } })) : []; from = null; setRed(look.wash.c); invalidate(); draw(); }
  function save() { clearTimeout(dirty); dirty = setTimeout(() => { try { localStorage.setItem('helloween-stage', JSON.stringify(serialize())); } catch (e) {} }, 400); }

  // ---------------------------------------------------------------- panel
  const css = document.createElement('style'); css.textContent = `
  #desk { position:absolute; left:12px; top:12px; bottom:12px; width:326px; display:none; flex-direction:column; background:rgba(10,8,10,.88); border:1px solid #2a2226; border-radius:10px; backdrop-filter:blur(6px); font:13px/1.4 system-ui,sans-serif; color:#eee6df; z-index:5; overflow:auto; padding:12px 14px; }
  body.staging #desk { display:block; } body.staging header, body.staging #hint { display:none; }
  #desk h4 { margin:14px 0 7px; font:600 13px system-ui; color:#fff; } #desk h4:first-of-type { margin-top:2px; } #desk h4 i { font:700 11px system-ui; color:#000; background:#ff3b2a; border-radius:9px; padding:1px 7px; margin-right:7px; }
  #desk .looks { display:grid; grid-template-columns:repeat(3,1fr); gap:6px; } #desk .looks button { all:unset; cursor:pointer; box-sizing:border-box; border:1px solid #2a2226; border-radius:8px; background:#120e10; padding:7px 4px 6px; text-align:center; font-size:11px; }
  #desk .looks b { display:block; height:20px; border-radius:5px; margin:0 3px 5px; font-size:13px; line-height:20px; } #desk .looks button:hover, #desk .looks button.on { border-color:#ff3b2a; }
  #desk .row { display:flex; align-items:center; justify-content:space-between; gap:8px; margin:6px 0; } #desk input[type=range] { width:150px; accent-color:#ff3b2a; } #desk input[type=color] { width:40px; height:22px; border:none; background:none; padding:0; }
  #desk select, #desk input[type=text], #desk input[type=number] { background:#151013; color:#eee6df; border:1px solid #3a3034; border-radius:6px; padding:3px 6px; font:12px system-ui; } #desk input[type=number] { width:46px; }
  #desk .b { all:unset; cursor:pointer; padding:5px 10px; border:1px solid #3a3034; border-radius:6px; background:#151013; font-size:12px; } #desk .b:hover { border-color:#ff3b2a; } #desk .b.on { background:#ff3b2a; color:#000; border-color:#ff3b2a; }
  #desk .btns { display:flex; flex-wrap:wrap; gap:5px; margin:7px 0; } #desk .cue { display:flex; align-items:center; gap:6px; padding:5px 6px; border:1px solid #2a2226; border-radius:7px; margin:4px 0; font-size:12px; } #desk .cue.on { border-color:#ff3b2a; } #desk .cue span { flex:1; cursor:pointer; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } #desk .cue em { font-style:normal; color:#8d8580; cursor:pointer; padding:0 3px; }
  #desk .muted { color:#8d8580; font-size:11px; } #desk .ch { border-top:1px solid #2a2226; padding:7px 0; } #desk summary { cursor:pointer; margin-top:14px; color:#bdb2ab; }
  #deskBtn { all:unset; cursor:pointer; display:block; box-sizing:border-box; width:100%; text-align:center; margin:0 0 12px; padding:9px 0; border-radius:8px; border:1px solid #ff3b2a; color:#ff3b2a; font:700 14px system-ui; } body.staging #deskBtn { background:#ff3b2a; color:#000; }
  @media (max-width:700px) { #desk { width:auto; right:12px; bottom:auto; height:50vh; } }`; document.head.appendChild(css);
  const desk = document.createElement('div'); desk.id = 'desk'; document.getElementById('stage').appendChild(desk);
  const btn = document.createElement('button'); btn.id = 'deskBtn'; btn.textContent = '🎚 Stage lighting'; document.getElementById('walkBtn').after(btn); btn.onclick = () => open(!document.body.classList.contains('staging'));
  function open(on) { document.body.classList.toggle('staging', on); btn.textContent = on ? '✓ Done lighting' : '🎚 Stage lighting'; if (on) { ctx.onOpen?.(); draw(); } }
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const swatch = l => `linear-gradient(90deg,${l.wash.l > .05 ? l.wash.c : '#1a1416'},${l.ups.l > .05 ? l.ups.c : '#1a1416'},${l.strobe.l > .05 ? l.strobe.c : l.stakes.c})`;
  const flashy = () => Object.keys(GROUPS).some(g => ['strobe', 'lightning', 'alternate', 'glitch'].includes(look[g].fx) && look[g].l > .02);
  let adv = false;
  function draw() {
    if (!document.body.classList.contains('staging')) return;
    const top = desk.scrollTop;
    desk.innerHTML = `<h4><i>1</i>Pick a look</h4><div class="looks">${Object.entries(LOOKS).map(([k, l]) => `<button data-look="${k}" class="${active === k ? 'on' : ''}"><b style="background:${swatch(l.look)}">${l.icon}</b>${l.name}</button>`).join('')}</div>
      ${flashy() ? `<div class="muted" style="margin-top:7px">⚠️ Flashing lights. ${reduce ? 'Your device asks for reduced motion, so flashes are softened.' : fast ? 'Fast strobe is on.' : 'Held under 3 flashes a second.'}</div>` : ''}
      <h4><i>2</i>Tweak it</h4>
      <div class="row">Main colour <input type="color" data-t="c" value="${look.wash.c}"></div>
      <div class="row">Accent colour <input type="color" data-t="a" value="${look.stakes.c}"></div>
      <div class="row">Movement <select data-t="fx">${Object.entries(FX).filter(([k]) => !['lightning', 'sweep'].includes(k)).map(([k, n]) => `<option value="${k}" ${look.wash.fx === k ? 'selected' : ''}>${n}</option>`).join('')}</select></div>
      <div class="row">Speed <input type="range" data-t="s" min=".2" max="3" step=".05" value="${look.wash.s}"></div>
      <div class="row">Strobe <input type="range" data-t="st" min="0" max="2.5" step=".05" value="${look.strobe.l}"></div>
      <div class="row">Haze <input type="range" data-t="h" min="0" max="1" step=".01" value="${look.haze}"></div>
      <div class="btns"><button class="b ${blackTo ? '' : 'on'}" data-a="black">⬛ Blackout (B)</button><button class="b ${thunder ? 'on' : ''}" data-a="thunder">🔊 Thunder sound</button></div>
      <h4><i>3</i>Build a show</h4><div class="muted">Save looks as cues, then play them as a loop. Keys 1–9 fire cues, even while walking.</div>
      ${cues.map((c, i) => `<div class="cue ${playing === i ? 'on' : ''}"><span data-cue="${i}" title="Go to this cue">${i + 1}. ${esc(c.name)}</span>hold <input type="number" data-hold="${i}" min="1" max="600" value="${c.hold}">fade <input type="number" data-fade="${i}" min="0" max="60" step=".5" value="${c.fade}"><em data-up="${i}" title="Move up">↑</em><em data-del="${i}" title="Delete">✕</em></div>`).join('')}
      <div class="btns"><button class="b" data-a="add">＋ Save this look as a cue</button>${cues.length ? `<button class="b ${playing >= 0 ? 'on' : ''}" data-a="play">${playing >= 0 ? '■ Stop' : '▶ Play show'}</button>` : `<button class="b" data-a="demo">Try a sample show</button>`}</div>
      <details ${adv ? 'open' : ''}><summary>Advanced desk: every fixture</summary>
      ${Object.entries(GROUPS).map(([g, i]) => `<div class="ch"><div class="row"><b>${i.name}</b><span class="muted">${i.hint}</span></div><div class="row"><span><input type="color" data-g="${g}" data-p="c" value="${look[g].c}"> <input type="color" data-g="${g}" data-p="c2" value="${look[g].c2}" title="Second colour (chase, alternate, breathe)"></span><select data-g="${g}" data-p="fx">${Object.entries(FX).map(([k, n]) => `<option value="${k}" ${look[g].fx === k ? 'selected' : ''}>${n}</option>`).join('')}</select></div>
        <div class="row">Level <input type="range" data-g="${g}" data-p="l" min="0" max="3" step=".02" value="${look[g].l}"></div><div class="row">Speed <input type="range" data-g="${g}" data-p="s" min=".2" max="3" step=".05" value="${look[g].s}"></div></div>`).join('')}
      <label class="row"><span>Allow fast strobe, up to 12 a second<br><span class="muted">Can trigger seizures in photosensitive people. Turns itself off when the page reloads.</span></span><input type="checkbox" data-a="fast" ${fast ? 'checked' : ''}></label></details>`;
    desk.scrollTop = top;
  }
  const touch = () => { active = null; invalidate(); save(); };
  desk.addEventListener('toggle', e => { if (e.target.tagName === 'DETAILS') adv = e.target.open; }, true);
  desk.addEventListener('input', e => {
    const d = e.target.dataset, v = e.target.value;
    if (d.t === 'c') { for (const g of ['wash', 'ups']) look[g].c = v; setRed(v); } else if (d.t === 'a') look.stakes.c = v;
    else if (d.t === 'fx') { for (const g of ['wash', 'ups', 'stakes']) look[g].fx = v; } else if (d.t === 's') { for (const g of ['wash', 'ups', 'stakes', 'strobe']) look[g].s = +v; }
    else if (d.t === 'st') { look.strobe.l = +v; if (look.strobe.fx === 'steady') look.strobe.fx = 'strobe'; } else if (d.t === 'h') look.haze = +v;
    else if (d.g) { look[d.g][d.p] = ['l', 's'].includes(d.p) ? +v : v; if (d.g === 'wash' && d.p === 'c') setRed(v); } else if (d.hold) { cues[d.hold].hold = Math.max(1, +v || 1); return save(); } else if (d.fade) { cues[d.fade].fade = Math.max(0, +v || 0); return save(); } else return;
    from = null; touch(); if (d.t === 'fx' || d.p === 'fx') draw();
  });
  desk.addEventListener('click', e => {
    const el = e.target.closest('[data-look],[data-a],[data-cue],[data-del],[data-up]'); if (!el) return; const d = el.dataset;
    if (d.look) { playing = -1; go(LOOKS[d.look].look, 1.4, d.look); }
    else if (d.cue) { playing = -1; go(cues[d.cue].look, cues[d.cue].fade); }
    else if (d.del) { cues.splice(+d.del, 1); playing = -1; draw(); save(); } else if (d.up) { const i = +d.up; if (i) [cues[i - 1], cues[i]] = [cues[i], cues[i - 1]]; draw(); save(); }
    else if (d.a === 'add') { cues.push({ name: active ? LOOKS[active].name : `Look ${cues.length + 1}`, hold: 8, fade: 2, look: clone(look) }); draw(); save(); }
    else if (d.a === 'demo') { cues = [['seance', 9, 3], ['heart', 9, 3], ['storm', 12, 2], ['hell', 9, 1], ['strobe', 4, 0], ['yard', 12, 4]].map(([k, hold, fade]) => ({ name: LOOKS[k].name, hold, fade, look: clone(LOOKS[k].look) })); playing = -1; next(); save(); }
    else if (d.a === 'play') { if (playing >= 0) playing = -1; else { playing = -1; next(); } draw(); }
    else if (d.a === 'black') { blackTo = blackTo ? 0 : 1; draw(); } else if (d.a === 'thunder') { thunder = !thunder; if (thunder) clap(.1); draw(); } else if (d.a === 'fast') { fast = el.checked; window.__hwFast = fast; draw(); }
  });
  addEventListener('keydown', e => {
    if (e.target.matches?.('input,select,textarea') || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.code === 'KeyB') { blackTo = blackTo ? 0 : 1; draw(); }
    const m = e.code.match(/^Digit([1-9])$/); if (m) { const i = +m[1] - 1; playing = -1; if (cues.length) { if (cues[i]) go(cues[i].look, cues[i].fade); } else { const k = Object.keys(LOOKS)[i]; go(LOOKS[k].look, 1.4, k); } }
  });
  try { const s = JSON.parse(localStorage.getItem('helloween-stage') || 'null'); if (s) load(s); } catch (e) {}
  return { update, go, load, serialize, open, LOOKS, get look() { return look; }, get moving() { return !!from || Object.keys(GROUPS).some(g => look[g].fx !== 'steady'); },
    setMain(c) { for (const g of ['wash', 'ups', 'stakes']) look[g].c = c; touch(); draw(); } };
}
