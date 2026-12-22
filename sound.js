// Where the voices are. voices.js makes ten throats; this puts them in the yard, adds the echo off the houses across
// the street, and follows the camera, so walking toward something makes it louder.
import { CAST } from './voices.js?v=25';

export const PARTS = { circle: 'The circle', under: 'Below the altar', porch: 'On the porch', whisper: 'Whispers', wail: 'Wailing, far off' };
export const MOODS = {
  all: { name: 'The whole congregation', mix: { circle: .8, under: .8, porch: .8, whisper: .6, wail: .5 }, growl: .7, unrest: .5, depth: .5, echo: .5 },
  circle: { name: 'The kneeling circle', mix: { circle: 1, under: .6, porch: 0, whisper: 0, wail: 0 }, growl: .55, unrest: .15, depth: .5, echo: .55 },
  pit: { name: 'Something under the altar', mix: { circle: .15, under: 1, porch: .3, whisper: 0, wail: 0 }, growl: 1, unrest: .4, depth: .8, echo: .45 },
  porch: { name: 'Something on the porch', mix: { circle: 0, under: .35, porch: 1, whisper: .5, wail: 0 }, growl: .9, unrest: .75, depth: .55, echo: .3 },
  woods: { name: 'Nobody there', mix: { circle: 0, under: .2, porch: .1, whisper: .8, wail: 1 }, growl: .3, unrest: .6, depth: .4, echo: .9 },
};
const FAR = { circle: [3.2, 1.0], under: [3.6, .9], porch: [3.0, .9], whisper: [1.4, 1.0], wail: [30, .6] };        // [full loudness within this many metres, how fast it falls off]
const LEVEL = { circle: .34, under: .50, porch: .72, whisper: .32, wail: .055 }, SEND = { circle: .16, under: .12, porch: .20, whisper: .10, wail: 1.5 };
const YARD = [[-1.34, .9, 5.08], [-2.82, .9, 3.73], [-4.84, .9, 4.28], [-4.94, .9, 6.39], [-2.75, .9, 7.17], [-3.3, -.8, 5.45], [1.2, 2.6, .4]];
const INSIDE = [[-4.6, 2, -2.6], [-2, 4.6, -2.8], [1, 2, -3.2], [3.4, 4.6, -3], [4.8, 2, -4.5], [0, -.6, -4], [1.2, 2.2, -1.6]];     // clean slate: nobody in the yard, so they're in the house

/** cold night air and the fronts of the houses opposite */
function echo(ac, sec = 6.5) {
  const fs = ac.sampleRate, n = Math.round(fs * sec), b = ac.createBuffer(2, n, fs);
  for (let c = 0; c < 2; c++) {
    const d = b.getChannelData(c); let y = 0, z = 0, lp = .5;
    for (let i = 0; i < n; i++) { const t = i / fs; if (!(i & 63)) lp = .03 + .42 * Math.exp(-t * 1.5); y += ((Math.random() * 2 - 1) - y) * lp; z += (y - z) * .004; d[i] = (y - z) * Math.exp(-t * 1.05) * Math.min(1, t / .06) * (1 + 1.4 * Math.exp(-t * 5)); }
    for (const [t, g] of [[.071, .5], [.083, .42], [.134, .3], [.198, .2]]) { const at = Math.round((t + c * .0037) * fs); for (let i = 0; i < 260; i++) d[at + i] += g * (Math.random() * 2 - 1) * (1 - i / 260); }
  }
  let e = 0; const d = b.getChannelData(0); for (let i = 0; i < n; i++) e += d[i] * d[i]; const k = 1 / Math.sqrt(e); for (let c = 0; c < 2; c++) { const q = b.getChannelData(c); for (let i = 0; i < n; i++) q[i] *= k; } return b;
}
const place = (p, x, y, z, t = 0) => { if (p.positionX) { p.positionX.setTargetAtTime(x, t, .05); p.positionY.setTargetAtTime(y, t, .05); p.positionZ.setTargetAtTime(z, t, .05); } else p.setPosition(x, y, z); };

/** the whole signal path, on any AudioContext (tests use an offline one) */
export async function buildMix(ac, { light = false, seed = (Math.random() * 1e9) | 0 } = {}) {
  await ac.audioWorklet.addModule(new URL('./voices.js?v=25', import.meta.url));
  const node = new AudioWorkletNode(ac, 'choir', { numberOfInputs: 0, numberOfOutputs: CAST.length, outputChannelCount: CAST.map(() => 1), processorOptions: { seed } });
  const G = v => { const g = ac.createGain(); g.gain.value = v; return g; }, sum = G(1), wet = G(.5), conv = ac.createConvolver(); conv.normalize = false; conv.buffer = echo(ac, light ? 3.5 : 6.5); conv.connect(wet).connect(sum);
  const parts = {}; for (const p in PARTS) { const lp = ac.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 20000; lp.Q.value = .3; parts[p] = { gain: G(0), send: G(0), lp }; parts[p].gain.connect(sum); parts[p].send.connect(conv); }
  const pans = CAST.map((c, i) => { const p = ac.createPanner(); p.panningModel = light ? 'equalpower' : 'HRTF'; p.distanceModel = 'inverse'; p.refDistance = FAR[c][0]; p.rolloffFactor = FAR[c][1]; const f = ac.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 20000; f.Q.value = .3;
    node.connect(f, i).connect(p).connect(parts[c].gain); f.connect(parts[c].send); return { p, f, at: [0, 0, 0] }; });
  const hp = ac.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 26; const lim = ac.createDynamicsCompressor(); lim.threshold.value = -6; lim.ratio.value = 20; lim.attack.value = .002; lim.release.value = .12; lim.knee.value = 0; const out = G(0), wool = ac.createBiquadFilter(); wool.type = 'lowpass'; wool.frequency.value = 20000; wool.Q.value = .5;
  // the fog's own sound: slow air, under everything
  const air = ac.createBufferSource(), nb = ac.createBuffer(1, ac.sampleRate * 4, ac.sampleRate), nd = nb.getChannelData(0); let br = 0; for (let i = 0; i < nd.length; i++) { br += ((Math.random() * 2 - 1) - br) * .06; nd[i] = br * 3 * Math.min(1, i / 4000, (nd.length - i) / 4000); }
  air.buffer = nb; air.loop = true; const af = ac.createBiquadFilter(), ag = G(0); af.type = 'bandpass'; af.frequency.value = 210; af.Q.value = .7; air.connect(af).connect(ag).connect(hp); air.start();
  sum.connect(wool).connect(hp).connect(lim).connect(out).connect(ac.destination);
  const circle = G(1); CAST.forEach((c, i) => { if (c === 'circle') pans[i].f.connect(circle); });
  return { ac, node, parts, pans, wet, out, circle, G,
    fog(k) { const t = ac.currentTime; wool.frequency.setTargetAtTime(20000 * (330 / 20000) ** k, t, .25); ag.gain.setTargetAtTime(.16 * k * k, t, .4); },
    breath() { const t = ac.currentTime; ag.gain.cancelScheduledValues(t); ag.gain.setTargetAtTime(.5, t, .18); ag.gain.setTargetAtTime(.1, t + .9, .9); af.frequency.setTargetAtTime(430, t, .3); af.frequency.setTargetAtTime(210, t + 1, 1.1); },
    put(i, x, y, z) { pans[i].at = [x, y, z]; place(pans[i].p, x, y, z, ac.currentTime); },
    ear(p, f, u) { const l = ac.listener, t = ac.currentTime; if (l.positionX) { const s = (k, v) => l[k].setTargetAtTime(v, t, .03); s('positionX', p.x); s('positionY', p.y); s('positionZ', p.z); s('forwardX', f.x); s('forwardY', f.y); s('forwardZ', f.z); s('upX', u.x); s('upY', u.y); s('upZ', u.z); } else { l.setPosition(p.x, p.y, p.z); l.setOrientation(f.x, f.y, f.z, u.x, u.y, u.z); } },
    set(S, clean, hush, ramp = .6) { const t = ac.currentTime;
      for (const p in parts) { const q = hush && (p === 'circle' || p === 'under') ? 0 : S.mix[p] ** 1.5 * LEVEL[p]; parts[p].gain.gain.setTargetAtTime(q, t, hush ? .05 : ramp); parts[p].send.gain.setTargetAtTime(q * SEND[p], t, hush ? .05 : ramp); }
      pans.forEach((v, i) => { if (i < 7) v.f.frequency.setTargetAtTime(clean ? 520 : 20000, t, .4); }); wet.gain.setTargetAtTime(2.2 * S.echo ** 1.3, t, .4);
      node.port.postMessage({ S: { growl: S.growl, unrest: S.unrest, depth: 2 ** (.5 - S.depth) }, mix: Object.fromEntries(Object.keys(parts).map(p => [p, S.mix[p] > .001 ? 1 : 0])) }); } };
}

export function initSound(ctx) {
  const touch = matchMedia('(pointer: coarse)').matches; let on = false, M = null, ac = null, building = null, S = structuredClone(MOODS.all), mood = 'all', vol = .7, energy = 0, last = 0, sent = 0, key = '', circles = new Set();
  S.follow = true; try { const q = JSON.parse(localStorage.getItem('helloween-sound')); if (q) load(q, true); } catch (e) { /* storage off */ }
  const save = () => { try { localStorage.setItem('helloween-sound', JSON.stringify(serialize())); } catch (e) { /* storage off */ } };
  function serialize() { const r = v => Math.round(v * 100) / 100; return { mood, vol: r(vol), growl: r(S.growl), unrest: r(S.unrest), depth: r(S.depth), echo: r(S.echo), follow: S.follow, mix: Object.fromEntries(Object.entries(S.mix).map(([k, v]) => [k, r(v)])) }; }
  function load(q, quiet) { if (!q || typeof q !== 'object') return; const n = (v, d) => (Number.isFinite(+v) ? Math.min(1, Math.max(0, +v)) : d); mood = MOODS[q.mood] ? q.mood : null; vol = n(q.vol, vol); for (const k of ['growl', 'unrest', 'depth', 'echo']) S[k] = n(q[k], S[k]); S.follow = q.follow !== false; for (const p in PARTS) S.mix[p] = n(q.mix?.[p], S.mix[p]); if (!quiet) apply(); }
  function apply() { if (M) { const clean = !!ctx.isClean(), hush = !!ctx.isBlack(); M.set(S, clean, hush); key = `${clean}${hush}`; YARD.forEach((q, i) => M.put(i, ...(clean ? INSIDE[i] : (i === 6 && ctx.figure()) || q))); } ctx.onChange?.(); }
  const roam = i => { const c = ctx.camera.position, a = Math.random() * Math.PI * 2, far = CAST[i] === 'wail', r = far ? 38 + Math.random() * 30 : .9 + Math.random() * 1.8; M.put(i, c.x + Math.cos(a) * r, far ? 3 + Math.random() * 6 : c.y - .15 + Math.random() * .3, c.z + Math.sin(a) * r); };
  async function build() {
    ac = new (window.AudioContext || window.webkitAudioContext)({ latencyHint: 'playback' }); const resumed = ac.resume();      // inside the click, or Safari refuses
    M = await buildMix(ac, { light: touch }); await resumed; M.node.port.onmessage = e => e.data.moved.forEach(roam); CAST.forEach((c, i) => i > 6 && roam(i)); apply(); for (const c of circles) wire(c);
  }
  /** must be called from a click or key press the first time */
  async function setOn(v) {
    on = v; ctx.onChange?.();
    try { if (v) { building ||= build(); await building; if (on) { await ac.resume(); M.out.gain.cancelScheduledValues(ac.currentTime); M.out.gain.setTargetAtTime(vol ** 1.6 * 1.6, ac.currentTime, 1.2); } }
      else if (M) { M.out.gain.cancelScheduledValues(ac.currentTime); M.out.gain.setTargetAtTime(0, ac.currentTime, .18); setTimeout(() => { if (!on) ac.suspend(); }, 1200); } }
    catch (e) { console.error(e); building = null; on = false; ctx.onChange?.(); ctx.say?.("This browser couldn't start the sound. Chrome, Safari and Firefox from the last few years all can."); }
  }
  document.addEventListener('visibilitychange', () => { if (ac && on) document.hidden ? ac.suspend() : ac.resume(); });       // silent when you're in another tab
  // a planted 'Coven chant' is a second place to hear the circle from
  function wire(c) { const p = M.ac.createPanner(); p.panningModel = touch ? 'equalpower' : 'HRTF'; p.distanceModel = 'inverse'; p.refDistance = 2.5; p.rolloffFactor = 1.4; c.g = M.G(.55); M.circle.connect(c.g).connect(p).connect(M.parts.circle.gain); c.p = p; }
  function addCircle(obj) { const c = { obj }; circles.add(c); if (M) wire(c); return () => { circles.delete(c); c.g?.disconnect(); c.p?.disconnect(); }; }

  const V = { f: null, u: null };
  function update(lum) {
    if (!on || !M) return; const t = performance.now(), cam = ctx.camera; V.f ||= cam.position.clone(); V.u ||= cam.position.clone();
    cam.getWorldDirection(V.f); V.u.set(0, 1, 0).applyQuaternion(cam.quaternion); M.ear(cam.position, V.f, V.u);
    for (const c of circles) if (c.p) { const e = c.obj.matrixWorld.elements; place(c.p, e[12], e[13] + 1, e[14], M.ac.currentTime); }
    const jump = Math.max(0, lum - last); last += (lum - last) * .2; energy = Math.min(1, Math.max(energy * .955, S.follow ? jump * .9 : 0));       // a flash of light makes them strain
    if (t - sent > 90) { sent = t; M.node.port.postMessage({ S: { energy } }); if (`${!!ctx.isClean()}${!!ctx.isBlack()}` !== key) apply(); }
  }
  let fogK = 0, hold = 0;
  return { setOn, toggle: () => setOn(!on), update,
    setFog(k) { if (!M || performance.now() < hold || Math.abs(k - fogK) < .02 && k !== 0 || k === fogK) return; fogK = k; M.fog(k); }, breath() { if (M && on) { M.breath(); hold = performance.now() + 1600; fogK = -1; } }, addCircle, serialize, load,
    set(k, v) { if (k === 'vol') { vol = v; if (on && M) M.out.gain.setTargetAtTime(vol ** 1.6 * 1.6, ac.currentTime, .1); } else if (k in S.mix) { S.mix[k] = v; mood = null; } else { S[k] = v; if (k !== 'follow') mood = null; } if (M) M.set(S, !!ctx.isClean(), !!ctx.isBlack(), .15); save(); },
    pick(k) { const f = S.follow; S = structuredClone(MOODS[k]); S.follow = f; mood = k; apply(); save(); },
    get on() { return on; }, get state() { return S; }, get mood() { return mood; }, get vol() { return vol; }, get mixer() { return M; } };
}
