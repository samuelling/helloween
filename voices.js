// Throats. Every voice here is a small physical model: a pair of vocal folds buzzing into a tube shaped like a windpipe,
// tongue and lips (a Kelly-Lochbaum waveguide). Nothing is recorded. Runs as an AudioWorklet, one output per voice.
const TAU = Math.PI * 2, clamp = (x, a, b) => (x < a ? a : x > b ? b : x), mix = (a, b, t) => a + (b - a) * t;

export class Throat {
  constructor(fs, n, rnd) {
    this.fs = fs; this.n = n; this.rnd = rnd; this.R = new Float32Array(n); this.L = new Float32Array(n); this.jr = new Float32Array(n + 1); this.jl = new Float32Array(n + 1); this.k = new Float32Array(n + 1);
    this.ph = 0; this.cyc = 0; this.amp1 = 1; this.f1 = 1; this.lip = 0; this.asp = 0; this.rough = 0; this.dc = 0; this.z = (rnd() * 4294967295) | 1; this.hiss = 0;
    // what the performer moves. now = where the muscles are, go = where they're heading
    this.go = { f: 55, v: 0, breath: .1, sub: .4, fry: 0, rough: .3, tongue: .55, tight: 1.6, lips: 1.2, squeeze: 1, open: .62 };
    this.now = { ...this.go }; this.rate = { f: 6, v: 5, breath: 5, sub: 3, fry: 4, rough: 4, tongue: 2.2, tight: 2.2, lips: 2.5, squeeze: 2.5, open: 4 }; this.drive = 1.1; this.neck = Math.round(n * .3);
  }
  shape() {                                               // muscles to tube widths to reflections
    const { n, k, now: q } = this, c = q.tongue * n, w = n * .23; let A0 = 0;
    for (let i = 0; i < n; i++) {
      const x = i / n; let d = x < .09 ? .62 : x < .26 ? .62 + (q.squeeze - .62) * Math.min(1, (x - .09) * 9) : 1.55; if (x >= .26 && x < .36) d = mix(q.squeeze, 1.55, (x - .26) * 10);
      const u = Math.abs(i - c) / w; if (u < 1) { const b = .5 + .5 * Math.cos(Math.PI * u); d = mix(d, Math.min(d, q.tight), b); }
      if (i >= n - 3) d = Math.min(d, q.lips); d = Math.max(.02, d); const A = d * d; if (i) k[i] = (A0 - A) / (A0 + A); A0 = A;
    }
    this.noiseAt = clamp(Math.round(c) + 2, 2, n - 2); this.lipD = q.lips; this.pinch = clamp((.62 - q.tight) / .5, 0, 1) * clamp(q.tight / .12, 0, 1); this.lipPinch = clamp((.5 - q.lips) / .4, 0, 1) * clamp(q.lips / .1, 0, 1);
  }
  render(out, i0, n0, gain) {
    const { fs, n, R, L, jr, jl, k, now, go, rate, rnd } = this, dt = n0 / fs;
    for (const p in now) now[p] += (go[p] - now[p]) * (1 - Math.exp(-dt * rate[p]));
    this.shape(); const q = now, te = q.open, tp = te * .64, a = Math.PI / tp, b = Math.PI / 2 / (te - tp), ta = .018 + .05 * q.breath, edge = b * te * 2 / Math.PI;
    for (let s = 0; s < n0; s++) {
      this.ph += q.f * this.f1 / fs;
      if (this.ph >= 1) {                                   // a new opening of the folds: no two are alike
        this.ph -= 1; this.cyc++; const r = rnd() - .5;
        this.f1 = 1 + r * (.012 + .05 * q.rough + .55 * q.fry); this.amp1 = 1 + (rnd() - .5) * (.12 + .5 * q.rough);
        if (this.cyc & 1) { this.amp1 *= 1 - .82 * q.sub; this.f1 *= 1 + .05 * q.sub; }      // the false folds close on every other beat: the octave-down of throat singing
        if (this.cyc % 3 === 0) this.amp1 *= 1 - .3 * q.rough;
        if (rnd() < q.fry * .45) this.amp1 *= .12;
      }
      const p = this.ph; let g = p < tp ? .5 * a * Math.sin(a * p) : p < te ? -b * Math.sin(b * (p - tp)) : -edge * 1.05 * Math.exp(-(p - te) / ta);
      this.z ^= this.z << 13; this.z ^= this.z >>> 17; this.z ^= this.z << 5; const w = this.z * 4.656612875e-10; this.hiss += (w - this.hiss) * .55; this.rough += (w * 7 - this.rough) * .008;                          // shaped air, and a slow flutter
      g = g * .16 * this.amp1 * (1 + q.rough * this.rough * 1.6); const air = this.hiss * (p < te ? 1 : .35);
      const src = q.v * (g * (1 - .75 * q.breath) + air * (.012 + .30 * q.breath));
      // the tube
      jr[0] = L[0] * .72 + src; const lipIn = R[n - 1]; this.lip += (lipIn - this.lip) * .72; jl[n] = -.86 * this.lip;
      for (let i = 1; i < n; i++) { const z = k[i] * (R[i - 1] + L[i]); jr[i] = R[i - 1] - z; jl[i] = L[i] + z; }
      for (let i = 0; i < n; i++) { R[i] = jr[i] * .9965; L[i] = jl[i + 1] * .9965; }
      if (this.pinch > 0) { const t = this.hiss * this.pinch * q.v * .16; R[this.noiseAt] += t; L[this.noiseAt] += t * .5; }
      if (this.lipPinch > 0) R[n - 1] += this.hiss * this.lipPinch * q.v * .06;
      let o = lipIn * clamp(this.lipD * 1.2, .16, 1) + (R[this.neck] + L[this.neck]) * .16;      // what leaves the lips, plus what comes through the neck and chest
      this.dc += (o - this.dc) * .0012; o -= this.dc; o = Math.tanh(o * this.drive);
      out[i0 + s] += o * gain;
    }
  }
}

// ------------------------------------------------------------------ performers: who breathes, when, and what comes out
const VOWEL = {                                            // [tongue, tight, lips, squeeze]
  oo: [.60, .75, .42, .95], oh: [.50, .95, .75, .85], aw: [.40, .85, 1.25, .62], ah: [.42, 1.0, 1.7, .60], ur: [.56, .62, 1.0, .70], ee: [.74, .48, 1.2, 1.3], mm: [.50, 1.3, .20, .90], ng: [.62, .26, 1.1, .75],
};
const SAFE = [1, 1, 1.4983, .75, 1.4983, 1], SOUR = [1, 1.0595, 1.4142, .7492, 1.0293, 1.5874];           // unisons and fifths, or minor seconds and tritones

class Performer {
  constructor(fs, n, rnd, i) { this.t = new Throat(fs, n, rnd); this.rnd = rnd; this.i = i; this.wait = rnd() * 3; this.plan = []; this.level = 1; this.bias = 1 + (rnd() - .5) * .018; }
  vowel(v, wob = .06) { const V = VOWEL[v], r = () => 1 + (this.rnd() - .5) * wob * 2, g = this.t.go; g.tongue = V[0] * r(); g.tight = V[1] * r(); g.lips = V[2] * r(); g.squeeze = V[3] * r(); }
  pick(a) { return a[Math.floor(this.rnd() * a.length)]; }
  tick(dt, S) { this.wait -= dt; let guard = 0; while (this.wait <= 0 && guard++ < 8) { if (!this.plan.length) this.compose(S); const [d, f] = this.plan.shift(); this.wait += d; f?.(this.t.go, this.t); } this.each?.(dt, S); }
}
class Chanter extends Performer {                          // kneels in the circle and holds one long low note per breath
  compose(S) {
    const r = this.rnd, base = 55 * S.depth * (r() < S.unrest ? this.pick(SOUR) : SAFE[this.i % 6]) * this.bias, len = 7 + r() * 8, path = r() < .5 ? ['mm', 'oo', 'oh', 'aw'] : this.pick([['oh', 'ur', 'aw', 'ng'], ['mm', 'ur', 'ee', 'ur'], ['aw', 'oh', 'oo', 'mm'], ['ng', 'ur', 'ah', 'aw']]);
    this.plan = [
      [.9 + r() * .7, g => { g.v = .55; g.breath = 1; g.sub = 0; g.fry = 0; this.vowel('ur'); }],                            // the breath in, through the teeth
      [.25, g => { g.v = 0; }],
      [.7, g => { g.f = base * .80; g.v = .8; g.breath = .10; g.sub = .35 + .6 * S.growl; g.rough = .12 + .55 * S.growl; g.fry = .25 * S.growl; g.open = .66 - .16 * S.growl; this.vowel(path[0]); }],
      ...path.map((v, j) => [len / 4, g => { g.f = base * (1 + (r() - .5) * .02 * (1 + 3 * S.unrest)); g.v = [.95, 1.05, 1.1, .85][j] * (1 + .5 * S.energy); g.fry = j === 3 ? .35 * S.growl : .04; g.rough = .12 + .6 * S.growl * (.7 + .5 * r()) + .3 * S.energy; this.vowel(v); }]),
      [1.3, g => { g.f = base * .62; g.v = .5; g.fry = .75; g.sub = .5; }],                                                 // and it falls apart at the end
      [.8 + r() * 3.2, g => { g.v = 0; }],
    ];
  }
}
class Under extends Performer {                            // something very large, below the altar. It hardly stops.
  compose(S) {
    const r = this.rnd, f = 27.5 * S.depth * (r() < S.unrest * .6 ? 1.0595 : 1);
    this.plan = [[4 + r() * 4, g => { g.f = f; g.v = 1.05 + .5 * S.energy; g.breath = .08; g.sub = .2 + .5 * S.growl; g.rough = .25 + .6 * S.growl; g.fry = .08; g.open = .5; this.vowel(this.pick(['oh', 'aw', 'ur']), .12); }],
      [3 + r() * 4, g => { g.f = f * (.94 + r() * .1); g.v = .55; this.vowel(this.pick(['oo', 'ng', 'mm']), .12); }], ...(r() < .35 ? [[1.6, g => { g.v = .5; g.breath = .95; this.vowel('ah'); }]] : [])];
  }
}
class Porch extends Performer {                            // the one on the steps: rattles, growls, and nearly talks
  constructor(...a) { super(...a); this.t.drive = .55; }
  compose(S) {
    const r = this.rnd, gap = mix(13, 2.5, S.unrest) * (.5 + r()), kind = this.pick(['rattle', 'rattle', 'growl', 'growl', 'gurgle', 'speak', 'breath']); this.gurgle = 0;
    const hush = [[.5, g => { g.v = 0; }], [gap, () => { this.gurgle = 0; }]];
    if (kind === 'rattle') { const n = 1.6 + r() * 2.8; this.plan = [[n * .6, g => { g.f = 34 + r() * 10; g.v = 1.25; g.breath = .06; g.sub = .15; g.fry = .95; g.rough = .5; g.open = .34; this.vowel('ah'); }], [n * .4, g => { g.f = 17; this.vowel('ur'); }], ...hush]; }
    if (kind === 'growl') { const f = (38 + r() * 26) * S.depth; this.plan = [[.8, g => { g.f = f * .7; g.v = .7; g.breath = .1; g.sub = .9; g.rough = 1; g.fry = .3; g.open = .45; this.vowel('ng'); }], [1 + r() * 1.6, g => { g.f = f * 1.5; g.v = 1.5; this.vowel('ah'); }], [1.2, g => { g.f = f * .6; g.v = .9; g.fry = .7; this.vowel('ur'); }], ...hush]; }
    if (kind === 'gurgle') this.plan = [[2 + r() * 2, g => { g.f = 48 * S.depth; g.v = 1.1; g.breath = .3; g.sub = .7; g.rough = .9; g.fry = .3; this.vowel('aw'); this.gurgle = 7 + r() * 5; }], ...hush];
    if (kind === 'breath') this.plan = [[1.8, g => { g.v = .9; g.breath = 1; g.rough = .2; this.vowel('ah'); }], [.3, g => { g.v = .1; }], [2.6, g => { g.v = .8; g.breath = .85; g.f = 30; g.fry = .8; this.vowel('ur'); }], ...hush];
    if (kind === 'speak') { const f = (44 + r() * 14) * S.depth, n = 3 + Math.floor(r() * 5); this.plan = [];
      for (let i = 0; i < n; i++) this.plan.push([.07 + r() * .09, g => { g.f = f * (1.2 - .5 * i / n); g.v = 1.1; g.breath = .15; g.sub = .8; g.rough = .8; g.fry = .2; if (r() < .5) g.lips = .03; else { g.tight = .06; g.tongue = this.pick([.55, .7]); } }], [.16 + r() * .34, () => this.vowel(this.pick(['ah', 'aw', 'ur', 'oh', 'ee']))]);
      this.plan.push(...hush); }
    const fast = kind === 'speak'; for (const p of ['tongue', 'tight', 'lips', 'squeeze']) this.t.rate[p] = fast ? 16 : 3.5;
  }
  each(dt) { if (this.gurgle) { this.gp = (this.gp || 0) + dt * this.gurgle; this.t.now.tight = .55 + .45 * Math.sin(TAU * this.gp); this.t.now.squeeze = .55 + .22 * Math.sin(TAU * this.gp * .73); } }
}
class Whisperer extends Performer {                        // words with no voice in them, close by
  constructor(...a) { super(...a); for (const p of ['tongue', 'tight', 'lips', 'squeeze']) this.t.rate[p] = 26; this.t.rate.v = 24; this.t.drive = .9; }
  compose(S) {
    const r = this.rnd, n = 5 + Math.floor(r() * 12); this.plan = [];
    for (let i = 0; i < n; i++) { const hard = r();
      this.plan.push([.04 + r() * .06, g => { g.breath = 1; g.fry = 0; g.v = hard < .4 ? .12 : .8; if (hard < .3) g.lips = .02; else { g.tongue = this.pick([.58, .74, .82]); g.tight = hard < .55 ? .03 : .30; } }], [.08 + r() * .15, g => { g.v = .9 + r() * .4; this.vowel(this.pick(['ah', 'ee', 'oh', 'ur', 'oo', 'ee']), .15); }]);
      if (r() < .12) this.plan.push([.25 + r() * .5, g => { g.v = 0; }]); }
    this.plan.push([.3, g => { g.v = 0; }], [mix(15, 2, S.unrest) * (.4 + r()), g => { g.v = 0; this.moved = true; }]);
  }
}
class Wailer extends Performer {                           // a long way off, and not in words either
  constructor(...a) { super(...a); this.t.drive = 1.1; this.t.rate.f = 1.1; this.t.rate.v = .9; this.t.rate.tight = this.t.rate.tongue = this.t.rate.lips = 1.2; this.wait = 4 + this.rnd() * 8; }
  compose(S) {
    const r = this.rnd, f = 220 * S.depth * this.pick([1, 1.0595, 1.1892, 1.4142, 1.5874]), up = 1.12 + r() * .5;
    this.plan = [[1.2, g => { g.f = f * .8; g.v = .25; g.breath = .45; g.sub = 0; g.fry = 0; g.rough = .1; g.open = .7; this.vowel('oo'); }], [2 + r() * 2, g => { g.f = f * up; g.v = 1; g.breath = .25; g.rough = .15 + .4 * S.growl; this.vowel('ah'); }],
      [1.5 + r() * 2.5, g => { g.f = f * up * (.94 + r() * .1); g.sub = .5 * S.growl; }], [2.6, g => { g.f = f * .55; g.v = .3; g.breath = .5; this.vowel('oh'); }], [mix(20, 4, S.unrest) * (.5 + r()), g => { g.v = 0; g.sub = 0; this.moved = true; }]];
  }
  each(dt) { this.vp = (this.vp || 0) + dt * (4.2 + this.i * .4); this.t.now.f *= 1 + .0013 * Math.sin(TAU * this.vp); }
}

/** outputs, in order: five chanters, the one below, the one on the porch, two whisperers, one wailer */
export const CAST = ['circle', 'circle', 'circle', 'circle', 'circle', 'under', 'porch', 'whisper', 'whisper', 'wail'];
const TRIM = { circle: 1, under: 1, porch: 1, whisper: 1, wail: 1 };
export class Choir {
  constructor(fs, seed = 7) {
    let s = seed >>> 0; const rnd = () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    const N = cm => Math.max(12, Math.round(cm / 100 * fs / 350)), make = { circle: i => new Chanter(fs, N([19, 18.2, 20.5, 17.6, 19.6][i]), rnd, i), under: i => new Under(fs, N(31), rnd, i), porch: i => new Porch(fs, N(22), rnd, i), whisper: i => new Whisperer(fs, N(i % 2 ? 16.5 : 15), rnd, i), wail: i => new Wailer(fs, N(14.6), rnd, i) };
    this.fs = fs; this.voices = CAST.map((c, i) => make[c](i)); this.S = { growl: .65, unrest: .45, depth: 1, energy: 0 }; this.mix = { circle: 1, under: 1, porch: 1, whisper: 1, wail: 1 }; this.lv = { ...this.mix };
  }
  process(outs, n) {
    const dt = 32 / this.fs, moved = [];
    for (let v = 0; v < CAST.length; v++) {
      const c = CAST[v], P = this.voices[v], out = outs[v]; if (!out) continue; if (this.mix[c] <= .001 && P.level < .001) continue;
      for (let i = 0; i < n; i += 32) { P.level += ((this.mix[c] > .001 ? 1 : 0) - P.level) * .004; P.tick(dt, this.S); P.t.render(out, i, Math.min(32, n - i), TRIM[c] * P.level); }
      if (P.moved) { P.moved = false; moved.push(v); }
    }
    return moved;
  }
}
if (typeof registerProcessor !== 'undefined') registerProcessor('choir', class extends AudioWorkletProcessor {
  constructor(o) { super(); this.c = new Choir(sampleRate, o.processorOptions?.seed); this.port.onmessage = e => { if (e.data.S) Object.assign(this.c.S, e.data.S); if (e.data.mix) Object.assign(this.c.mix, e.data.mix); }; }
  process(_, outs) { const m = this.c.process(outs.map(o => o[0]), outs[0][0].length); if (m.length) this.port.postMessage({ moved: m }); return true; }
});
