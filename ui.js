// The bench: six steps on a cutting mat (look, dress, pose, light, show, keep), a paper tag on whatever is
// selected, and a workshop with every control. All drawing of controls happens here; app.js, decorator.js and
// stage.js do the work and call refresh() when something changes.
import * as THREE from 'three';
import { LIGHTS, EFFECTS } from './decorator.js?v=28';
import { MOODS, PARTS } from './sound.js?v=28';
import { LOOKS, GROUPS, FX } from './stage.js?v=23';
import { TIMES, SUNRISE, SUNSET, clock } from './sun.js?v=23';

const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const jointName = j => esc(j.replace(/_/g, ' ').replace(/ ?([LR])$/, (m, s) => (s === 'L' ? ' (left)' : ' (right)')));
const VIEWS = { Cam_01_Street_Wide: 'From the street', Cam_02_Yard_Front: 'Front yard', Cam_03_Ritual: 'The circle', Cam_04_Horned_Figure: 'On the steps', Cam_05_Low_Angle: 'Looking up',
  Cam_06_Horns_Closeup: 'The horns', Cam_07_Jawbone_Girl: 'Jawbone girl', Cam_08_Overhead: 'From above', Porch: 'Porch', Side: 'Side', Back: 'Back', Block: 'The block' };
const STEPS = [
  ['look', 'Look', 'Drag to turn the yard, scroll or pinch to get closer.'],
  ['dress', 'Dress', 'Drag a piece up into the yard, or click it and then click a spot.'],
  ['pose', 'Pose', 'Pick a body, then a pose. Bend joints one at a time for the rest.'],
  ['light', 'Light', 'Pick a look for the whole yard. Then adjust it, or plant lamps of your own.'],
  ['sound', 'Sound', 'Every sound here comes from a made-up throat. Walk toward one and it gets closer.'],
  ['show', 'Show', 'String looks together as cues. They play in order, then start over.'],
  ['keep', 'Keep', 'Your yard saves itself in this browser. Take it further from here.'],
];
const EDITS = ['dress', 'pose', 'light'];
const CATS = ['Occult', 'Bones', 'Creatures', 'Ghouls', 'Graveyard', 'Spooky stuff', '2026 display'];
const EFFECT_NAMES = { steady: 'Steady', flicker: 'Flicker', pulse: 'Pulse', strobe: 'Strobe', cycle: 'Colour cycle', sweep: 'Sweep' };

// ---- lamps, drawn as card cut-outs
const K = '#12221f';
const can = (x, y, r, w = 15, h = 20) => `<g transform="translate(${x} ${y}) rotate(${r})"><rect x="${-w / 2}" y="${-h / 2}" width="${w}" height="${h}" rx="2" fill="${K}"/><rect x="${-w / 2 - 2}" y="${-h / 2 - 4}" width="${w + 4}" height="5" fill="${K}"/></g>`;
const DRAW = {
  spot: c => `<path d="M26 44 40 4 66 14Z" fill="${c}" opacity=".85"/>${can(22, 50, 32)}<path d="M20 58v14" stroke="${K}" stroke-width="4"/>`,
  flood: c => `<path d="M8 38 4 4h64l-4 34Z" fill="${c}" opacity=".85"/><rect x="8" y="38" width="56" height="20" rx="2" fill="${K}"/><path d="M36 56v16M24 72h24" stroke="${K}" stroke-width="5"/>`,
  uplight: c => `<path d="M28 48 16 4h40L44 48Z" fill="${c}" opacity=".85"/>${can(36, 58, 0, 18, 22)}`,
  beam: c => `<path d="M24 50 58 2l10 8-36 46Z" fill="${c}"/>${can(24, 54, 38, 24, 24)}<path d="M10 72h32" stroke="${K}" stroke-width="5"/>`,
  orb: c => `<circle cx="36" cy="32" r="24" fill="${c}"/><circle cx="29" cy="24" r="7" fill="#fff" opacity=".55"/><path d="M36 56v16" stroke="${K}" stroke-width="3"/>`,
  torch: c => `<path d="M36 2c14 14 14 24 0 32-14-8-14-18 0-32Z" fill="${c}"/><path d="M26 30h20l-4 12H30Z" fill="${K}"/><path d="M36 42v30" stroke="#6b4526" stroke-width="5"/>`,
  strobe: () => `<path d="M36 2l5 14 14-6-6 14 15 5-15 5 6 14-14-6-5 14-5-14-14 6 6-14-15-5 15-5-6-14 14 6Z" fill="#fff" stroke="${K}" stroke-width="2.5"/><rect x="20" y="58" width="32" height="14" fill="${K}"/>`,
  cycle: () => ['#ff3030', '#ffc02a', '#36d06a', '#2f7dff', '#b43cff'].map((c, i) => `<path d="M36 50 ${4 + i * 13} 4h13Z" fill="${c}"/>`).join('') + can(36, 58, 0, 20, 20),
  hellfire: c => `<path d="M18 54c-6-18 8-22 8-36 8 8 6 14 10 20 2-12 8-18 6-28 14 14 20 28 12 44Z" fill="${c}"/><path d="M30 54c-2-9 5-12 6-19 6 6 8 12 6 19Z" fill="#ffc64a"/><path d="M8 54h56l-7 14H15Z" fill="${K}"/>`,
  blacklight: c => `<path d="M10 34 2 4h68l-8 30Z" fill="${c}" opacity=".8"/><rect x="8" y="34" width="56" height="12" rx="6" fill="#c9b4ff" stroke="${K}" stroke-width="3"/><path d="M16 46v26M56 46v26" stroke="${K}" stroke-width="4"/>`,
  bloodmoon: () => `<circle cx="36" cy="38" r="31" fill="#b3200c"/><circle cx="26" cy="30" r="7" fill="#8c1508"/><circle cx="46" cy="48" r="9" fill="#8c1508"/><circle cx="48" cy="24" r="4" fill="#8c1508"/>`,
  chant: () => [16, 36, 56].map((x, i) => `<path d="M${x - 12} 72c0-26 2-${i === 1 ? 52 : 42} 12-${i === 1 ? 62 : 50} 10 ${i === 1 ? 10 : 8} 12 ${i === 1 ? 36 : 24} 12 ${i === 1 ? 62 : 50}Z" fill="${i === 1 ? '#2b3d39' : K}"/><ellipse cx="${x}" cy="${i === 1 ? 28 : 38}" rx="4" ry="6" fill="#ff9a3a"/>`).join(''),
  lightning: () => `<path d="M42 2 14 42h18l-6 30 32-42H40Z" fill="#cfe0ff" stroke="${K}" stroke-width="3" stroke-linejoin="round"/>`,
  fog: () => `<path d="M6 62h58a10 10 0 0 0 0-20 14 14 0 0 0-22-12 16 16 0 0 0-28 10A11 11 0 0 0 6 62Z" fill="#b9c8d0"/><path d="M12 70h46" stroke="#b9c8d0" stroke-width="5"/>`,
};
const lampArt = k => `<svg viewBox="-4 -2 80 78" aria-hidden="true">${DRAW[k](LIGHTS[k].color)}</svg>`;

export function initUI(ctx) {
  const { deco, stage, sound, walk, camera, cameras, set, relight, goTo } = ctx;
  let step = 'look', shop = false, knot = null, knotY = .3, link = null, sayTimer = 0;
  const { catalog } = deco, work = $('work'), note = $('note'), tag = $('tag'), shopEl = $('shop'), view = $('view'), body = document.body;
  const touch = matchMedia('(pointer: coarse)').matches;

  // ------------------------------------------------------------------ small pieces
  const btn = (act, label, o = {}) => `<button class="btn ${o.cls || 'small'} ${o.on ? 'on' : ''}" data-act="${act}" ${o.v !== undefined ? `data-v="${esc(o.v)}"` : ''} ${o.press ? `aria-pressed="${!!o.on}"` : ''} ${o.title ? `title="${esc(o.title)}"` : ''} ${o.off ? 'disabled' : ''}>${label}</button>`;
  const range = (key, label, v, min, max, st) => `<label class="field">${label}<input type="range" data-set="${key}" min="${min}" max="${max}" step="${st}" value="${v}"></label>`;
  const color = (key, label, v) => `<label class="field">${label}<input type="color" data-set="${key}" value="${v}"></label>`;
  const pickOne = (key, label, v, opts) => `<label class="field">${label}<select data-set="${key}">${opts.map(([k, n]) => `<option value="${esc(k)}" ${k === v ? 'selected' : ''}>${esc(n)}</option>`).join('')}</select></label>`;
  const check = (key, label, on, off) => `<label class="field">${label}<input type="checkbox" data-set="${key}" ${on ? 'checked' : ''} ${off ? 'disabled' : ''}></label>`;
  const cut = (k, cls = '') => { const p = catalog[k] || LIGHTS[k]; return `<button class="cut ${cls}" data-k="${k}" aria-pressed="${deco.placing === k}" title="${esc(p.desc || p.name)}">${catalog[k] ? `<img src="props/cut/${k}.webp?v=26" alt="" loading="lazy" draggable="false">` : lampArt(k)}<span>${esc(p.name)}</span></button>`; };
  const band = l => { const s = [l.wash, l.ups, l.strobe.l > .05 ? l.strobe : l.stakes].map(c => `#${new THREE.Color(c.c).lerp(new THREE.Color('#0c1614'), 1 - Math.min(1, .25 + c.l * .75) * (c.l > .05 ? 1 : 0)).getHexString()}`); return `linear-gradient(${s[0]} 0 46%, ${s[1]} 46% 74%, ${s[2]} 74%)`; };

  const houseButtons = () => { const c = deco.isClean(); return btn('slate', 'Halloween 2026', { v: 0, on: deco.ORIGINALS.every(deco.isShown), press: 1 }) + btn('slate', 'Clean slate', { v: 1, on: c, press: 1 }); };
  /** the clock slider, with the night shaded and the sun's hours left clear */
  const dayRule = () => `<div class="day" style="--up:${(SUNRISE / 24 * 100).toFixed(1)}%;--down:${(SUNSET / 24 * 100).toFixed(1)}%"><input type="range" data-set="view:hour" min="0" max="23.95" step=".05" value="${set.hour}" aria-label="Time of day" aria-valuetext="${clock(set.hour)}"></div>`;
  /** repaint a box without losing scroll, focus or half-typed text */
  function paint(box, html) {
    const f = document.activeElement, inside = box.contains(f);
    if (inside && f.matches('input[type=text],input[type=number]')) { box.stale = true; return; }
    const key = inside && [...box.querySelectorAll('button,input,select')].indexOf(f), mark = inside && (f.dataset.act || f.dataset.set || f.dataset.k) + (f.dataset.v || '');
    const keep = [box, ...box.querySelectorAll('[data-scroll]')].map(e => [e === box ? '' : `[data-scroll="${e.dataset.scroll}"]`, e.scrollLeft, e.scrollTop]);
    box.innerHTML = html; box.stale = false;
    for (const [q, x, y] of keep) { const e = q ? box.querySelector(q) : box; if (e) { e.scrollLeft = x; e.scrollTop = y; } }
    if (inside) { const all = [...box.querySelectorAll('button,input,select')]; (all.find(e => (e.dataset.act || e.dataset.set || e.dataset.k) + (e.dataset.v || '') === mark) || all[Math.min(key, all.length - 1)])?.focus({ preventScroll: true }); }
  }
  for (const b of [work, shopEl]) b.addEventListener('focusout', () => setTimeout(() => { if (b.stale) refresh(); }));

  // ------------------------------------------------------------------ the six steps
  const draw = {
    look: () => `<section style="width:372px"><h3>Time of day, <span id="clock">${clock(set.hour)}</span></h3>${dayRule()}
        <div class="btns">${TIMES.map(([n, h]) => btn('time', n, { v: h, on: Math.abs(set.hour - h) < .06 && !set.rolling, press: 1 })).join('')}${btn('roll', set.rolling ? 'Stop the clock' : 'Run a whole day', { on: set.rolling })}</div></section>
      <section style="width:250px"><h3>The house</h3><div class="btns">${houseButtons()}</div><p class="fine" style="margin:7px 0 4px">${deco.isClean() ? 'Nothing out for Halloween. Pieces you placed yourself stay put.' : 'Everything we had out this year.'}</p>
        ${check('view:photo', 'Real photo', set.photo, !ctx.hasPhoto(ctx.current))}${range('view:creep', 'Fog creeps in', set.creep, 0, 1, .01)}</section>
      <section><h3>Stand here</h3><div class="row top">${cameras.map(c => `<button class="print" data-act="view" data-v="${c.name}" aria-pressed="${ctx.current === c}"><img src="prints/${c.name}.webp?v=28" alt="" loading="lazy">${esc(VIEWS[c.name] || c.name.replace(/_/g, ' '))}</button>`).join('')}</div></section>`,
    dress: () => `<section style="width:190px"><h3>Start from</h3><div class="btns">${houseButtons()}</div></section>` + CATS.map(c => `<section data-cat="${c}"><h3>${c}</h3><div class="row">${Object.keys(catalog).filter(k => catalog[k].cat === c).map(k => cut(k)).join('')}</div></section>`).join('') +
      `<section style="width:400px"><h3>Our display, piece by piece</h3><p class="fine" style="margin-bottom:8px">Click to put a part away or bring it back.</p><div class="btns">${deco.ORIGINALS.map(g => btn('original', g, { v: g, on: deco.isShown(g), press: 1 })).join('')}</div></section>`,
    pose: () => {
      const bodies = deco.items().filter(i => i.rig), s = deco.selectedInfo;
      if (!bodies.length) return `<section><h3>Nothing here bends yet</h3><p class="fine">These can. Put one in the yard first.</p><div class="row">${Object.keys(catalog).filter(k => catalog[k].rig).map(k => cut(k, 'mini')).join('')}</div></section>`;
      return `<section><h3>Bodies in the yard</h3><div class="row top">${bodies.map(b => `<button class="cut mini" style="cursor:pointer" data-act="pick" data-v="${b.uid}" aria-pressed="${s?.uid === b.uid}"><img src="props/cut/${b.id}.webp?v=22" alt=""><span>${esc(b.name)}</span></button>`).join('')}</div></section>` +
        (s?.rig ? `<section style="width:330px"><h3>Poses</h3><div class="btns">${deco.presets().map(p => btn('preset', esc(p), { v: p })).join('')}</div></section>
          <section style="width:270px"><h3>Joints</h3><div class="btns">${btn('bend', deco.posing ? 'Done bending' : 'Bend joints', { on: deco.posing })}${deco.posing ? btn('resetjoint', 'Straighten this joint', { off: !deco.joint }) + btn('resetall', 'Start the pose over') : ''}</div>
          <p class="fine" style="margin-top:9px">${!deco.posing ? 'Puts a dot on every joint.' : deco.joint ? `Bending ${jointName(deco.joint)}. Drag the rings, or click another dot.` : 'Click a dot, then drag the rings that appear.'}</p></section>`
        : `<section style="width:240px"><h3>Poses</h3><p class="fine">Pick a body on the left, or click one in the yard.</p></section>`);
    },
    light: () => { const l = stage.look; return `<section><h3>Looks</h3><div class="row">${Object.entries(LOOKS).map(([k, L]) => `<button class="gel" data-act="gel" data-v="${k}" aria-pressed="${stage.active === k}"><i style="background:${band(L.look)}"></i><span>${L.name}</span></button>`).join('')}</div></section>
      <section class="adjust"><h3>Adjust the look</h3><div class="fields">${color('q:main', 'Main colour', l.wash.c)}${range('q:strobe', 'Strobe', l.strobe.l, 0, 2.5, .05)}${color('q:accent', 'Altar colour', l.stakes.c)}${range('q:haze', 'Haze', l.haze, 0, 1, .01)}
        ${pickOne('q:fx', 'Movement', l.wash.fx, Object.entries(FX).filter(([k]) => !['lightning', 'sweep'].includes(k)))}${range('q:speed', 'Speed', l.wash.s, .2, 3, .05)}</div>
        <div class="btns" style="margin-top:8px">${btn('black', stage.black ? 'Lights back on' : 'Blackout', { on: stage.black, title: 'B' })}${btn('thunder', stage.thunder ? 'Thunder sound on' : 'Thunder sound off', { on: stage.thunder })}</div></section>
      <section><h3>Plant a lamp</h3><div class="row">${Object.keys(LIGHTS).map(k => cut(k)).join('')}</div></section>`; },
    sound: () => { const s = sound.state; return `<section style="width:210px"><h3>Voices</h3><div class="btns" style="margin-bottom:6px">${btn('sound', sound.on ? 'Turn the sound off' : 'Turn the sound on', { cls: sound.on ? '' : 'main', title: 'M' })}</div>${range('s:vol', 'Volume', sound.vol, 0, 1, .01)}${check('s:follow', 'React to lights', s.follow)}</section>
      <section style="width:392px"><h3>Who's out there</h3><div class="btns">${Object.entries(MOODS).map(([k, m]) => btn('mood', m.name, { v: k, on: sound.mood === k, press: 1 })).join('')}</div></section>
      <section><h3>How they sound</h3><div style="width:260px">${range('s:growl', 'Growl', s.growl, 0, 1, .01)}${range('s:depth', 'Depth', s.depth, 0, 1, .01)}${range('s:unrest', 'Unrest', s.unrest, 0, 1, .01)}${range('s:echo', 'Echo', s.echo, 0, 1, .01)}</div></section>
      <section><h3>How much of each</h3><div class="fields" style="--w:150px">${Object.entries(PARTS).map(([p, n]) => range('s:' + p, n, s.mix[p], 0, 1, .01)).join('')}</div></section>`; },
    show: () => {
      const q = stage.cues, px = q.length ? Math.min(34, Math.max(13, 176 / Math.min(...q.map(c => c.hold + c.fade)))) : 0;
      return `<section style="width:200px"><h3>${q.length ? `${q.length} cue${q.length > 1 ? 's' : ''}, ${Math.round(q.reduce((a, c) => a + c.hold + c.fade, 0))} seconds` : 'No cues yet'}</h3><div class="btns">${q.length ? btn('play', stage.playing >= 0 ? 'Stop the show' : 'Play the show', { cls: 'main' }) : btn('sample', 'Play a sample show', { cls: 'main' })}${btn('addcue', 'Add this look')}${q.length ? btn('clearcues', 'Remove all') : ''}</div></section>
      <section><div class="row" style="align-items:stretch">${q.map((c, i) => { const s = c.hold + c.fade, w = Math.max(176, s * px); return `<div class="cue ${stage.playing === i ? 'on' : ''}" data-i="${i}" style="width:${w}px;--sec:${(w / s).toFixed(2)}px"><div class="tick"></div><button class="band" data-act="cue" data-v="${i}" aria-label="Go to ${esc(c.name)}" title="Go to this look" style="background:${band(c.look)}"></button>
        <input type="text" data-cue="name" data-i="${i}" value="${esc(c.name)}" maxlength="40" aria-label="Cue name"><div class="t"><label>Hold <input type="number" data-cue="hold" data-i="${i}" min="1" max="600" value="${c.hold}"></label><label>Fade <input type="number" data-cue="fade" data-i="${i}" min="0" max="60" step=".5" value="${c.fade}"></label></div>
        <div class="m">${i ? `<button data-act="cueup" data-v="${i}">Earlier</button>` : ''}${i < q.length - 1 ? `<button data-act="cuedown" data-v="${i}">Later</button>` : ''}<button data-act="cuedel" data-v="${i}">Remove</button></div></div>`; }).join('')}</div></section>`;
    },
    keep: () => `<section class="keep"><h3>Send it</h3><p>One link holds every piece, pose, lamp and cue.</p><div class="btns">${btn('link', 'Copy link', { cls: 'main' })}</div>${link ? `<input id="linkOut" type="text" readonly value="${esc(link)}" aria-label="Link to your yard">` : ''}</section>
      <section class="keep"><h3>Take a picture</h3><p>Saves the yard as you see it now, without the bench.</p><div class="btns">${btn('snap', 'Save picture')}</div></section>
      <section class="keep"><h3>Keep a file</h3><p>For a yard you want back next year, or on another computer.</p><div class="btns">${btn('export', 'Save yard file')}${btn('import', 'Open yard file')}</div></section>
      <section class="keep"><h3>Start over</h3><p>Puts the yard back to how we built it. You can undo this.</p><div class="btns">${btn('clear', 'Clear my pieces', { off: !deco.items().length && deco.ORIGINALS.every(deco.isShown) })}</div></section>`,
  };

  function drawTabs() {
    paint($('tabs'), STEPS.map(([k, n], i) => `<button role="tab" data-act="step" data-v="${k}" aria-selected="${step === k && !shop}"><b>${i + 1}</b>${n}</button>`).join('') +
      `<span class="gap"></span><button class="plain ${shop ? 'on' : ''}" data-act="shop">Workshop</button><button class="plain" data-act="fold">${body.classList.contains('folded') ? 'Unfold' : 'Fold'}</button>`);
  }
  function drawNote() {
    const i = STEPS.findIndex(s => s[0] === step), nx = STEPS[i + 1];
    let html = esc(touch ? STEPS[i][2].replace('scroll or pinch', 'pinch').replace('click it and then click a spot', 'tap it and then tap a spot') : STEPS[i][2]);
    if (deco.placing) html = `In hand: ${esc(deco.placingName)}. ${touch ? 'Tap a spot in the yard.' : 'Click a spot in the yard. Hold Shift to put down several.'}`;
    else if ((step === 'light' || step === 'show') && stage.flashy) html = `<span class="warn">This look flashes. ${stage.reduce ? 'Your device asks for less motion, so it is softened.' : stage.fast ? 'Fast strobe is on.' : 'Flashes stay under three a second.'}</span>`;
    const jump = step === 'dress' && !deco.placing ? `<div class="jump" data-scroll="jump">${CATS.map(c => `<button data-act="jump" data-v="${c}">${c}</button>`).join('')}<button data-act="jump" data-v="">Our display</button></div>` : '';
    paint(note, `<p ${jump ? 'style="flex:0 1 auto"' : ''}>${html}</p>${jump}${jump ? '<span style="flex:1"></span>' : ''}${deco.placing ? btn('drop', 'Put it back') : nx ? btn('step', `Next: ${nx[1]}`, { v: nx[0], cls: 'small' }) : ''}`);
    markJump();
  }
  let drawn = '';
  function drawWork() {
    // the tray of props is big, so once it's down only the pressed states change
    if (step === 'dress' && drawn === 'dress') {
      work.querySelectorAll('[data-k]').forEach(b => b.setAttribute('aria-pressed', deco.placing === b.dataset.k));
      work.querySelectorAll('[data-act=slate]').forEach(b => { const on = +b.dataset.v ? deco.isClean() : deco.ORIGINALS.every(deco.isShown); b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
      work.querySelectorAll('[data-act=original]').forEach(b => { const on = deco.isShown(b.dataset.v); b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
      return;
    }
    const fresh = drawn !== step; drawn = step; paint(work, draw[step]()); if (fresh) work.scrollLeft = 0;
  }
  function markJump() {
    if (step !== 'dress') return; const x = work.scrollLeft + 60; let cur = null;
    work.querySelectorAll('section').forEach(s => { if (s.offsetLeft - work.offsetLeft <= x) cur = s.dataset.cat ?? (s === work.firstElementChild ? CATS[0] : ''); });
    note.querySelectorAll('.jump button').forEach(b => b.classList.toggle('on', b.dataset.v === cur));
  }
  work.addEventListener('scroll', markJump, { passive: true });

  function drawTag() {
    const s = deco.selectedInfo; tag.hidden = !s; $('string').style.visibility = s ? '' : 'hidden'; if (!s) return;
    if (knot !== deco.selected) { knot = deco.selected; const b = new THREE.Box3().setFromObject(knot.userData.inner || knot); knotY = Number.isFinite(b.max.y) ? Math.min(1.3, (b.max.y - knot.position.y) * .65) : .3; }
    const u = s.u, lamp = s.kind === 'light', m = deco.mode;
    paint(tag, `<i class="hole"></i><h2>${esc(s.name)}</h2><p>${esc(lamp ? LIGHTS[u.lkind].desc : s.desc || '')}</p>
      <div class="btns">${btn('mode', 'Move', { v: 'translate', on: m === 'translate', title: 'W' })}${btn('mode', 'Turn', { v: 'rotate', on: m === 'rotate', title: 'E' })}${btn('mode', 'Resize', { v: 'scale', on: m === 'scale', title: 'R' })}${s.rig && step !== 'pose' ? btn('step', 'Pose', { v: 'pose' }) : ''}</div>
      ${lamp ? `<div style="margin:9px 0 3px">${u.light || s.type === 'fog' ? color('p:color', 'Colour', u.color) : ''}${u.light ? range('p:intensity', 'Brightness', u.intensity, 0, s.type === 'point' ? 120 : 2500, 1) + pickOne('p:effect', 'Movement', u.effect, EFFECTS.map(e => [e, EFFECT_NAMES[e]])) : ''}
        ${u.light?.isSpotLight ? range('p:angle', 'Width', u.angle, 2, 80, 1) + range('p:penumbra', 'Soft edge', u.penumbra, 0, 1, .01) + check('p:beam', 'Visible beam', u.beam) + check('p:shadow', 'Shadows', u.shadow) : ''}${s.type === 'fog' ? range('p:radius', 'Spread', u.radius, 1, 8, .5) : ''}</div>` : ''}
      <div class="btns" style="margin-top:8px">${btn('dup', 'Copy', { title: 'D' })}${btn('ground', 'Set down', { title: 'G. Drops it onto whatever is below.' })}${btn('del', 'Remove', { title: 'Delete' })}</div>`);
  }

  function drawShop() {
    shopEl.hidden = !shop; if (!shop) return;
    const l = stage.look, items = deco.items(), s = deco.selectedInfo;
    paint(shopEl, `<header><h2>Workshop</h2>${btn('shop', 'Close')}</header><p class="fine">Every control in one place.</p>
      <section><h3>Picture</h3>${range('view:hour', 'Time of day', set.hour, 0, 23.95, .05)}${range('view:power', 'Lamp power', set.power, 0, 3, .01)}${range('view:bloom', 'Glow', set.bloom, 0, 2, .01)}${range('view:exposure', 'Exposure', set.exposure, .4, 6, .01)}${range('q:haze', 'Haze', l.haze, 0, 1, .01)}${range('view:creep', 'Fog creeps in', set.creep, 0, 1, .01)}<div class="btns" style="margin-top:6px">${btn('viewreset', 'Reset the picture')}</div></section>
      <section><h3>Sound</h3><div class="btns" style="margin-bottom:6px">${btn('sound', sound.on ? 'Turn the sound off' : 'Turn the sound on', { on: sound.on })}</div>${range('s:vol', 'Volume', sound.vol, 0, 1, .01)}${['growl', 'depth', 'unrest', 'echo'].map(k => range('s:' + k, k[0].toUpperCase() + k.slice(1), sound.state[k], 0, 1, .01)).join('')}${Object.entries(PARTS).map(([k, n]) => range('s:' + k, n, sound.state.mix[k], 0, 1, .01)).join('')}${check('s:follow', 'React to lights', sound.state.follow)}</section>
      <section><h3>Fixtures</h3><p class="fine">The second colour is used by chase, alternate and breathe.</p>${Object.entries(GROUPS).map(([g, i]) => `<div class="fix"><b title="${esc(i.hint)}">${i.name}</b><input type="color" data-set="g:${g}:c" value="${l[g].c}" aria-label="${i.name} colour"><input type="color" data-set="g:${g}:c2" value="${l[g].c2}" aria-label="${i.name} second colour"><select data-set="g:${g}:fx" aria-label="${i.name} movement">${Object.entries(FX).map(([k, n]) => `<option value="${k}" ${l[g].fx === k ? 'selected' : ''}>${n}</option>`).join('')}</select>
        <div class="ends">Level<input type="range" data-set="g:${g}:l" min="0" max="3" step=".02" value="${l[g].l}" aria-label="${i.name} level">Speed<input type="range" data-set="g:${g}:s" min=".2" max="3" step=".05" value="${l[g].s}" aria-label="${i.name} speed"></div></div>`).join('')}
        <label class="check"><input type="checkbox" data-set="fast:on" ${stage.fast ? 'checked' : ''}><span>Allow fast strobe, up to 12 a second<br><span class="fine">Can trigger seizures in photosensitive people. Turns itself off when the page reloads.</span></span></label></section>
      ${s?.rig ? `<section><h3>Joints of the ${esc(s.name.toLowerCase())}</h3><div class="btns">${deco.joints().map(j => btn('joint', jointName(j), { v: j, on: deco.joint === j })).join('')}</div></section>` : ''}
      <section><h3>Placed pieces</h3>${items.length ? items.map(i => `<div class="placed"><button data-act="pick" data-v="${i.uid}" class="${s?.uid === i.uid ? 'on' : ''}">${esc(i.name)}</button><button data-act="removeitem" data-v="${i.uid}" aria-label="Remove ${esc(i.name)}">Remove</button></div>`).join('') : '<p class="fine">Nothing placed yet. Step 2 has the pieces.</p>'}</section>
      <section><h3>Our 2026 display</h3>${deco.ORIGINALS.map(g => `<label class="check"><input type="checkbox" data-set="orig:${esc(g)}" ${deco.isShown(g) ? 'checked' : ''}>${g}</label>`).join('')}<div class="btns" style="margin-top:6px">${houseButtons()}</div></section>
      <section><h3>Keys</h3><dl><dt>W, E, R</dt><dd>Move, turn, resize</dd><dt>D</dt><dd>Copy the piece</dd><dt>G</dt><dd>Set it down</dd><dt>Delete</dt><dd>Remove it</dd><dt>Esc</dt><dd>Let go</dd><dt>Ctrl or ⌘ + Z</dt><dd>Undo, with Shift to redo</dd><dt>1 to 9</dt><dd>Your cues, or the first nine looks</dd><dt>B</dt><dd>Blackout (the circle stops too)</dd><dt>M</dt><dd>Sound on or off</dd><dt>Q</dt><dd>Stop walking</dd><dt>F</dt><dd>Flashlight while walking</dd></dl></section>`);
  }

  let queued = false;
  function refresh() { if (queued) return; queued = true; queueMicrotask(() => { queued = false; drawWork(); drawNote(); drawTag(); drawShop(); const sb = $('soundBtn'); sb.textContent = sound.on ? 'Sound on' : 'Sound off'; sb.setAttribute('aria-pressed', sound.on); $('undo').disabled = !deco.canUndo; $('redo').disabled = !deco.canRedo; }); }
  function open(k) {
    const was = step; step = k; body.classList.remove('folded'); link = null;
    if (deco.placing && was !== k) deco.cancelPlace(true);
    deco.setDecorating(EDITS.includes(k) || shop);
    if (deco.posing && k !== 'pose') deco.setMode('translate');
    drawTabs(); refresh();
    $('tabs').querySelector('[aria-selected=true]')?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  }
  function openShop(on) { shop = on; body.classList.toggle('shop', on); body.classList.toggle('folded', on); deco.setDecorating(on || EDITS.includes(step)); drawTabs(); refresh(); if (on) shopEl.querySelector('button')?.focus({ preventScroll: true }); else $('tabs').querySelector('[data-act=shop]')?.focus({ preventScroll: true }); }

  // ------------------------------------------------------------------ what buttons do
  const file = Object.assign(document.createElement('input'), { type: 'file', accept: '.json,application/json' });
  file.onchange = () => { if (file.files[0]) deco.importFile(file.files[0]); file.value = ''; };
  const ACT = {
    step: v => { if (shop) openShop(false); if (v === step && !body.classList.contains('folded') && document.activeElement?.closest('#tabs')) return ACT.fold(); open(v); },
    fold: () => { if (shop) return openShop(false); body.classList.toggle('folded'); drawTabs(); },
    shop: () => openShop(!shop),
    view: v => goTo(cameras.find(c => c.name === v)),
    jump: v => { const s = v ? work.querySelector(`[data-cat="${v}"]`) : work.lastElementChild; work.scrollTo({ left: s.offsetLeft - work.offsetLeft - 20, behavior: 'smooth' }); },
    drop: () => deco.cancelPlace(),
    original: v => deco.showOriginal(v, !deco.isShown(v)), slate: v => { deco.cleanSlate(!!+v); if (!+v) deco.ORIGINALS.forEach(g => deco.isShown(g) || deco.showOriginal(g, true)); },
    time: v => { set.hour = +v; set.rolling = false; relight(); refresh(); }, roll: () => { set.rolling = !set.rolling; relight(); refresh(); },
    pick: v => deco.pickItem(+v), removeitem: v => { deco.pickItem(+v); deco.action('del'); },
    preset: v => deco.setPreset(v), bend: () => deco.action('pose'), resetjoint: () => deco.action('resetjoint'), resetall: () => deco.action('resetall'), joint: v => deco.pickJoint(v),
    mode: v => deco.setMode(v), dup: () => deco.action('dup'), ground: () => deco.action('ground'), del: () => deco.action('del'),
    sound: () => sound.toggle(), mood: v => { sound.pick(v); if (!sound.on) sound.setOn(true); },
    gel: v => stage.pickLook(v), black: () => stage.setBlack(!stage.black), thunder: () => stage.setThunder(!stage.thunder),
    play: () => (stage.playing >= 0 ? stage.show.stop() : stage.show.play()), sample: () => stage.show.sample(), addcue: () => { stage.show.add(); setTimeout(() => { work.scrollLeft = 1e5; }, 30); }, clearcues: () => { stage.show.clear(); say('Cues removed.'); },
    cue: v => stage.show.jump(+v), cueup: v => stage.show.move(+v, -1), cuedown: v => stage.show.move(+v, 1), cuedel: v => stage.show.remove(+v),
    viewreset: () => { Object.assign(set, { hour: 20.5, rolling: false, power: 1, bloom: .28, exposure: 2.2, creep: 0 }); relight(); refresh(); },
    link: async () => { const url = await deco.shareUrl(); try { await navigator.clipboard.writeText(url); say('Link copied.'); } catch (e) { link = url; refresh(); await 0; setTimeout(() => $('linkOut')?.select()); say("This browser won't let us copy. The link is in the box, ready for you to copy."); } },
    snap: async () => { const blob = await ctx.snapshot(), a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'helloween-yard.png'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); say('Picture saved.'); },
    export: () => { deco.exportFile(); say('Yard file saved.'); }, import: () => file.click(), clear: () => deco.clear(),
  };
  let dragged = false;
  for (const box of [$('tabs'), note, work, tag, shopEl]) {
    box.addEventListener('click', e => {
      const b = e.target.closest('[data-act],[data-k]'); if (!b || b.disabled) return;
      if (b.dataset.k) { if (dragged) { dragged = false; return; }
        if (deco.placing === b.dataset.k) return deco.cancelPlace();
        deco.startPlace(b.dataset.k);
        if (e.detail === 0) { const r = view.getBoundingClientRect(); deco.place({ clientX: r.left + r.width / 2, clientY: r.top + r.height * .86 }); }   // from the keyboard: straight into the middle of the view
        return; }
      ACT[b.dataset.act](b.dataset.v, b);
    });
    const change = (e, done) => {
      const t = e.target, d = t.dataset;
      if (d.cue) { if (done) { stage.show.edit(+d.i, d.cue, t.value); t.blur(); refresh(); } return; }
      if (!d.set) return;
      const [kind, a, b] = d.set.split(':'), v = t.type === 'checkbox' ? t.checked : t.type === 'range' ? +t.value : t.value;
      if (kind === 'view') { set[a] = v; if (a === 'hour') { set.rolling = false; showClock(); } a === 'photo' ? ctx.updatePhoto() : relight(); }
      if (kind === 's') sound.set(a, v);
      if (kind === 'q') stage.quick(a, v);
      if (kind === 'g') stage.set(a, b, v);
      if (kind === 'p') { deco.setProp(a, v); if (done) deco.commit(); }
      if (kind === 'orig' && done) deco.showOriginal(d.set.slice(5), v);
      if (kind === 'fast' && done) stage.setFast(v);
      if (done && kind !== 'fast') refresh();
    };
    box.addEventListener('input', e => change(e, false)); box.addEventListener('change', e => change(e, true));
  }
  $('soundBtn').onclick = () => sound.toggle();
  addEventListener('keydown', e => { if (e.code === 'KeyM' && !e.repeat && !e.metaKey && !e.ctrlKey && !e.altKey && !e.target.matches?.('input[type=text],input[type=number],select')) sound.toggle(); });
  $('undo').onclick = () => deco.undo(); $('redo').onclick = () => deco.redo();
  work.addEventListener('wheel', e => { if (Math.abs(e.deltaY) > Math.abs(e.deltaX) && work.scrollWidth > work.clientWidth) { work.scrollLeft += e.deltaY; e.preventDefault(); } }, { passive: false });
  $('tabs').addEventListener('keydown', e => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!d) return; const all = [...$('tabs').querySelectorAll('button')], i = all.indexOf(document.activeElement); all[(i + d + all.length) % all.length]?.focus(); e.preventDefault(); });

  // ------------------------------------------------------------------ dragging a piece up off the mat
  let drag = null;
  work.addEventListener('pointerdown', e => { dragged = false; const b = e.target.closest('[data-k]'); if (b && !e.button) drag = { k: b.dataset.k, x: e.clientX, y: e.clientY, art: b.querySelector('img,svg') }; });
  const overYard = e => { const r = view.getBoundingClientRect(); return e.clientX > r.left && e.clientX < r.right && e.clientY > r.top && e.clientY < r.bottom - 6; };
  addEventListener('pointermove', e => {
    if (!drag) return;
    if (!drag.held) {
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y; if (Math.hypot(dx, dy) < 9) return;
      if (e.pointerType === 'touch' && -dy < Math.abs(dx)) return;
      drag.held = drag.art.cloneNode(true); drag.held.id = 'held'; body.append(drag.held); deco.startPlace(drag.k);
    }
    drag.held.style.left = e.clientX + 'px'; drag.held.style.top = e.clientY + 'px';
    drag.held.style.opacity = overYard(e) && deco.aim(e) ? 0 : 1;
  });
  const endDrag = (e, ok) => {
    if (!drag) return; const d = drag; drag = null; if (!d.held) return;
    d.held.remove(); dragged = true; setTimeout(() => { dragged = false; }, 60);
    ok && overYard(e) ? deco.place(e, false) : deco.cancelPlace();
  };
  addEventListener('pointerup', e => endDrag(e, true)); addEventListener('pointercancel', e => endDrag(e, false));

  // ------------------------------------------------------------------ walking
  $('walkBtn').onclick = () => walk.enter(); $('walkStop').onclick = $('walkOff').onclick = () => walk.exit();
  $('walkOn').onclick = () => { $('paused').hidden = true; walk.lock(); };
  $('walkHelp').textContent = touch ? 'Left thumb walks, right thumb looks.' : 'W A S D to walk, mouse to look, Shift to run, F for a flashlight, M for sound. Q to decorate the yard';
  function walking(on) { $('paused').hidden = true; body.classList.toggle('walking', on); deco.setDecorating(!on && (EDITS.includes(step) || shop)); }

  /** you walked into the fog and it gave you back */
  const LINES = ["You don't remember turning around.", "That's our house again.", 'The street only goes one way.', 'You were walking away from it.', 'Something in there is patient.', "It's the same leaves on the ground."];
  function turned(n) { setTimeout(() => walk.on && say(LINES[(n - 1) % LINES.length]), 2300); }

  function say(t) { const s = $('say'); s.textContent = t; s.classList.add('up'); clearTimeout(sayTimer); sayTimer = setTimeout(() => s.classList.remove('up'), Math.max(2600, t.length * 65)); }

  function showClock() { const c = $('clock'); if (c) c.textContent = clock(set.hour); }

  // ------------------------------------------------------------------ every frame: the tag's string, the show's playhead
  const p = new THREE.Vector3(), path = $('string').firstElementChild;
  function update() {
    const o = deco.selected;
    if (o && !tag.hidden && !walk.on) {
      p.setFromMatrixPosition(o.matrixWorld); p.y += knotY; p.project(camera);
      const x1 = tag.offsetLeft + 19, y1 = tag.offsetTop + 34, x2 = (p.x + 1) / 2 * view.clientWidth, y2 = (1 - p.y) / 2 * view.clientHeight;
      path.setAttribute('d', p.z < 1 ? `M${x1} ${y1}Q${((x1 + x2) / 2).toFixed(1)} ${(Math.max(y1, y2) + 30).toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}` : '');
    }
    if (set.rolling) { showClock(); document.querySelectorAll('[data-set="view:hour"]').forEach(r => { r.value = set.hour; }); }
    if (step === 'show' && stage.playing >= 0) work.querySelectorAll('.cue').forEach(c => { const on = +c.dataset.i === stage.playing; c.classList.toggle('on', on); if (on) c.style.setProperty('--p', stage.progress.toFixed(3)); });
  }

  // ------------------------------------------------------------------ the prints further down the page
  const pic = (src, alt) => `<button aria-label="Enlarge: ${alt}"><img loading="lazy" src="${src}" alt="${alt}"></button>`;
  $('pairs').innerHTML = [['Cam_01_Street_Wide', 'IMG_9899'], ['Cam_03_Ritual', 'IMG_0134'], ['Cam_04_Horned_Figure', 'IMG_0135'], ['Cam_05_Low_Angle', 'IMG_0137'], ['Cam_08_Overhead', 'IMG_0140'], ['Cam_01_Street_Wide'], ['Cam_03_Ritual']]
    .map(([r, ph]) => `<figure><div>${pic(`renders/${r}.jpg?v=27`, 'Render')}${ph ? pic(`photos/${ph}.jpg`, 'Our photo') : pic(`renders/${r}_day.jpg?v=27`, 'Render by day')}</div><figcaption>${VIEWS[r]}, ${ph ? 'render and photo' : 'night and day'}</figcaption></figure>`).join('');
  $('stills').innerHTML = [['Fog', 'Three houses down, the fog starts (straight from the page)'], ['Street_night', 'Our street at night: real layout, made-up houses'], ['Street_morning', 'The same street on a foggy morning'], ['Yard', 'Ten worshippers at the stone altar'], ['Porch', 'The porch'], ['Hero', 'From across the street'], ['Side', 'The side nobody photographed, so we invented it']].map(([f, t]) => `<figure>${pic(`renders/${f}.jpg?v=30`, t)}<figcaption>${t}</figcaption></figure>`).join('');
  $('making').addEventListener('click', e => { const i = e.target.closest('figure button')?.firstElementChild; if (i) { $('lightbox').querySelector('img').src = i.src; $('lightbox').showModal(); } });
  $('lightbox').onclick = () => $('lightbox').close();

  /** loaded: browsers only allow sound after a click, so the way in is also the choice */
  function ready() {
    const L = $('loading'), go = loud => { if (loud) sound.setOn(true); L.remove(); if (location.hash !== '#decorate') walk.enter(); };       // you arrive on foot; #decorate goes straight to the bench
    L.classList.add('ready'); $('loadingText').textContent = 'Something in the yard is humming.'; $('gate').hidden = false;
    $('enterLoud').onclick = () => go(true); $('enterQuiet').onclick = () => go(false); $('enterLoud').focus({ preventScroll: true });
  }
  drawTabs(); refresh();
  return { refresh, ready, update, say, walking, turned, open, openShop, paused: () => { $('paused').hidden = false; }, get step() { return step; } };
}
