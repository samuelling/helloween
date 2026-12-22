// The sky over the yard for any time on October 31: where the sun is, what colour everything turns, and when lamps come on.
// The house front faces east-southeast, so the porch gets the sunrise and the sun sets behind the house.
import * as THREE from 'three';

const R = Math.PI / 180, LAT = 42.4 * R, DECL = -14.1 * R, SOLAR_NOON = 12.47, RIGHT = 22.6 * R;     // RIGHT: compass bearing of the model's +x (along the street)
export const SUNRISE = 7.33, SUNSET = 17.6;
export const TIMES = [['Sunrise', 7.6], ['Morning', 9.5], ['Noon', 12.5], ['Golden hour', 16.6], ['Sunset', 17.45], ['Dusk', 18.05], ['Night', 20.5]];
export const clock = h => { let m = Math.round((h % 24) * 12) * 5; const H = Math.floor(m / 60) % 24; m %= 60; return `${H % 12 || 12}:${String(m).padStart(2, '0')} ${H < 12 ? 'am' : 'pm'}`; };

/** unit vector toward the sun in the page's axes (x along the street, y up, z toward the street) */
export function sunDir(hour, out = new THREE.Vector3()) {
  const H = 15 * R * (hour - SOLAR_NOON), e = -Math.cos(DECL) * Math.sin(H), n = Math.sin(DECL) * Math.cos(LAT) - Math.cos(DECL) * Math.cos(H) * Math.sin(LAT), u = Math.sin(LAT) * Math.sin(DECL) + Math.cos(LAT) * Math.cos(DECL) * Math.cos(H);
  return out.set(n * Math.cos(RIGHT) + e * Math.sin(RIGHT), u, -n * Math.sin(RIGHT) + e * Math.cos(RIGHT));
}
// how everything looks at a given height of the sun, in degrees. Light is linear; `e` scales the exposure like an eye adjusting.
const K = [
  { el: -18, z: [.0012, .0024, .0068], h: [.0075, .0115, .021], g: [0, 0, 0], c: [.018, .027, .046], a: [.0088, .0122, .0185], s: [0, 0, 0], f: [.0015, .0021, .004], e: 1 },
  { el: -9, z: [.004, .009, .027], h: [.021, .029, .053], g: [.045, .022, .018], c: [.03, .033, .055], a: [.015, .021, .040], s: [0, 0, 0], f: [.007, .010, .019], e: .92 },
  { el: -5, z: [.013, .028, .078], h: [.060, .070, .112], g: [.22, .085, .045], c: [.115, .085, .115], a: [.040, .048, .082], s: [0, 0, 0], f: [.030, .035, .056], e: .76 },
  { el: -1, z: [.040, .080, .185], h: [.170, .165, .205], g: [.80, .32, .115], c: [.52, .27, .22], a: [.115, .120, .165], s: [0, 0, 0], f: [.11, .11, .14], e: .60 },
  { el: 3, z: [.090, .180, .380], h: [.380, .370, .380], g: [1.15, .56, .21], c: [.92, .60, .42], a: [.27, .275, .34], s: [1.9, .74, .24], f: [.27, .27, .29], e: .48 },
  { el: 10, z: [.140, .280, .580], h: [.540, .610, .700], g: [.75, .55, .34], c: [.90, .80, .68], a: [.42, .47, .57], s: [2.55, 1.76, 1.04], f: [.38, .44, .54], e: .40 },
  { el: 30, z: [.180, .340, .680], h: [.620, .720, .850], g: [.32, .30, .25], c: [.85, .85, .85], a: [.52, .60, .73], s: [2.6, 2.4, 2.08], f: [.40, .52, .72], e: .355 },
];
const st = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const S = { dir: new THREE.Vector3(), z: new THREE.Color(), h: new THREE.Color(), g: new THREE.Color(), c: new THREE.Color(), a: new THREE.Color(), s: new THREE.Color(), f: new THREE.Color(), e: 1, el: 0, day: 0, stars: 1 };
export function skyAt(hour) {
  sunDir(hour, S.dir); const el = S.el = Math.asin(S.dir.y) / R, x = Math.min(30, Math.max(-18, el)); let i = 0; while (i < K.length - 2 && x > K[i + 1].el) i++;
  const A = K[i], B = K[i + 1], t = (x - A.el) / (B.el - A.el);
  for (const k of ['z', 'h', 'g', 'c', 'a', 'f']) S[k].setRGB(...A[k].map((v, j) => Math.exp(Math.log(v + 1e-4) * (1 - t) + Math.log(B[k][j] + 1e-4) * t) - 1e-4));     // blend by ratio, the way eyes see it
  S.s.setRGB(...A.s.map((v, j) => v * (1 - t) + B.s[j] * t)).multiplyScalar(st(-.8, 1.2, el)); S.e = Math.exp(Math.log(A.e) * (1 - t) + Math.log(B.e) * t);
  S.day = st(1, 13, el); S.stars = 1 - st(-13, -6, el); return S;       // day: how far the lamps have been switched off
}
