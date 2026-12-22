"""Our lot: ground, sidewalk, half the street, bins, floodlights and several thousand real leaves. Also the height of the whole block."""
from geo import *
import json, house as HS
TR = json.load(open("/home/claude/halloween/h2/terrain.json")); Z = A(TR["z"]); LB = json.load(open("/home/claude/scan/web/leafboxes.json"))
X0, X1, Y0, Y1 = -13.4, 12.9, -14.6, 15.0                       # our lot; street.py carries on from its edges
def h_raw(x, y):
    fx = min(max((x - TR["x0"]) / TR["step"], 0), TR["nx"] - 1.001); fy = min(max((y - TR["y0"]) / TR["step"], 0), TR["ny"] - 1.001); i, j = int(fx), int(fy); a, b = fx - i, fy - j
    return (1 - a) * (1 - b) * Z[j, i] + a * (1 - b) * Z[j, i + 1] + (1 - a) * b * Z[j + 1, i] + a * b * Z[j + 1, i + 1]
ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(min(max((x - a) / (b - a), 0), 1))
R2 = np.random.default_rng(117)
_g = R2.normal(size=(64, 64))
def nz(x, y, f):
    x, y = (x * f) % 64, (y * f) % 64; i, j = int(x), int(y); a, b = x - i, y - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); g = lambda p, q: _g[q % 64, p % 64]; return (1 - a) * (1 - b) * g(i, j) + a * (1 - b) * g(i + 1, j) + (1 - a) * b * g(i, j + 1) + a * b * g(i + 1, j + 1)
CURB_Y, WALK0, WALK1, BED_Y, FAR_Y = -10.82, -8.4, -9.85, -8.22, -18.4
_xs = np.arange(-95, 95.5, .5); _k = np.exp(-.5 * (np.arange(-40, 41) * .5 / 8) ** 2); _k /= _k.sum(); _sm = np.convolve(np.pad(A([h_raw(x, -9.0) for x in _xs]), 40, "edge"), _k, "valid")
def own(x): return 1 - ss(abs(x), 8.5, 14.5)                      # 1 on our lot, fading into the smoothed slope of the street
def grade(x): return float(np.interp(x, _xs, _sm))
def h(x, y):
    w = own(x); return (w * h_raw(x, y) if w else 0) + (1 - w) * (grade(x) + .012 * (y - CURB_Y))
# side streets, traced from the map: centre line (x, y), half width, and whether it also runs up behind our side
ROADS = [([(-35.05, 102.6), (-37.45, 72.5), (-39.71, 42.9), (-45.12, -7.9), (-45.54, -12.8), (-46.01, -18.2), (-53.69, -106.3)], 4.1, True), ([(29.28, -13.2), (30.17, -19.5), (42.7, -105.5)], 3.2, False), ([(57.7, -13.2), (58.84, -18.9), (72.81, -95.3)], 3.2, False)]
_RD = [(A([p[1] for p in P])[::-1], A([p[0] for p in P])[::-1], hw, up) for P, hw, up in ROADS]
def road_x(k, y): return float(np.interp(y, _RD[k][0], _RD[k][1]))
def road_w(k, y):
    """Half width at y, opening out where it meets our street."""
    e = max(0.0, (y - CURB_Y) if y > -14.6 else (FAR_Y - y)); t = max(0.0, 1 - e / 3.4); return _RD[k][2] + 3.4 * (1 - math.sqrt(max(0, 1 - t * t)))
def kerb(x, y):
    """Metres outside the nearest side street (negative on it). Our own street doesn't count."""
    if FAR_Y + .05 < y < CURB_Y - .05: return 99.0
    return min([abs(x - road_x(k, y)) * .985 - road_w(k, y) for k in range(len(_RD)) if (_RD[k][3] or y < -14.6)] + [99.0])
def edge(x, y): return 1
def ground(x, y):
    """Height of whatever you would stand on at (x, y), anywhere on the block."""
    if y < CURB_Y - .14:
        c = h(x, CURB_Y)
        if y > FAR_Y + .14: t = (y - (CURB_Y + FAR_Y) / 2) / 3.65; return c - .15 + .085 * (1 - t * t) + .006 * nz(x, y, .5)
        return c + min(.35, .02 * (FAR_Y - y)) + (.012 * nz(x, y, .9) if y < -21.1 else 0) - .15 * (1 - ss(kerb(x, y), .02, .5))
    e = 1; b = h(x, y) - (.15 * (1 - ss(kerb(x, y), .02, .5)) if x < -30 else 0)
    if in_bed(x, y): m = min(1, min(x + 6.75, -.42 - x, y + 8.1, -2.75 - y) / .7); return b + .045 + .07 * m + .018 * nz(x, y, 1.6) * e
    if y > BED_Y or WALK1 > y: return b + .012 * nz(x, y, .9) + .006 * nz(x, y, 3)
    return b
def in_bed(x, y): return -6.8 < x < -.36 and BED_Y + .1 < y < -2.72
PATH = (-.1, 2.9)


def leaf(P, m, p, n, s, dry, curl=None, roll=None):
    b = None
    while b is None: b = LB[R2.integers(16, 32) if dry else R2.integers(0, 16)]
    n = A(n, float); n /= np.linalg.norm(n); a = R2.uniform(0, 6.283); t = np.cross(n, (math.cos(a), math.sin(a), .13)); t /= np.linalg.norm(t); bt = np.cross(n, t); w = (b[2] - b[0]) * 2; hh = (b[3] - b[1]); k = s / max(w, hh); w, hh = w * k / 2, hh * k / 2; c = R2.uniform(.1, .5) if curl is None else curl
    q = lambda u, v, l: p + t * u * w + bt * v * hh + n * l * w; um = (b[0] + b[2]) / 2
    o = len(P.V); P.V += [tuple(q(*z)) for z in ((-1, -1, c), (0, -1, 0), (1, -1, c), (-1, 1, c * 1.2), (0, 1, .1), (1, 1, c * .8))]; k = P.mi(m)
    for f, uv in (((o, o + 1, o + 4, o + 3), ((b[0], b[1]), (um, b[1]), (um, b[3]), (b[0], b[3]))), ((o + 1, o + 2, o + 5, o + 4), ((um, b[1]), (b[2], b[1]), (b[2], b[3]), (um, b[3])))): P.F.append(f); P.U += list(uv); P.M.append(k)
def bin_(BN, x, y, w, d, H, m, ya):
    g = ground(x, y); Rz = rot("z", ya); P = lambda a, b, c: A((x, y, g)) + Rz @ A((a, b, c)); sec = lambda z, e=0: (w / 2 * (.82 + .18 * z / H) + e, d / 2 * (.78 + .22 * z / H) + e)
    def ring(z, e=0, r=.05):
        a, b = sec(z, e); out = []
        for cx, cy, t0 in ((a - r, b - r, 0), (-a + r, b - r, 90), (-a + r, -b + r, 180), (a - r, -b + r, 270)): out += [(cx + r * math.cos(math.radians(t0 + t)), cy + r * math.sin(math.radians(t0 + t))) for t in (0, 30, 60, 90)]
        return out + out[:1]
    lv = [(.05, 0), (H * .3, 0), (H * .74, 0), (H * .78, .004), (H * .8, .012), (H * .84, .012), (H * .86, .004), (H * .955, .004), (H * .96, .026), (H, .026)]; RG = [ring(z, e) for z, e in lv]
    BN.grid(m, lambda i, j: (lambda k, q: P(*RG[k][q], lv[k][0]))(round(j * (len(lv) - 1)), round(i * 16)), 16, len(lv) - 1, lambda i, j: (i * 2, j)); BN.face(m, [P(a, b, .05) for a, b in RG[0][:-1]][::-1], [(a, b) for a, b in RG[0][:-1]])
    T = ring(H, .035); prof = [(1.0, 0), (1.0, .03), (.96, .055), (.6, .075), (.001, .08)]; BN.grid(m, lambda i, j: (lambda k, q: P(T[q][0] * prof[k][0], T[q][1] * prof[k][0] , H + .004 + prof[k][1] + .02 * (T[q][1] * prof[k][0] / d)))(round(j * 4), round(i * 16)), 16, 4, lambda i, j: (i * 2, j))
    for s in (-1, 1):
        BN.lathe(m, P(s * w * .43, d * .36, .115), [(.03, -.03), (.115, -.03), (.12, -.02), (.12, .02), (.115, .03), (.03, .03)], 20, Rz @ rot("y", math.pi / 2)); BN.box(m, P(s * w * .33, d / 2 + .05, H - .02), (.035, .12, .06), Rz, None, .006)
        BN.box(m, P(s * w * .22, -d / 2 * (.78 + .22 * .55) - .004, H * .5), (.025, .02, H * .42), Rz, None, .005)
    BN.tube(m, [P(-w * .34, d / 2 + .1, H - .01), P(w * .34, d / 2 + .1, H - .01)], .016, 10); BN.box(m, P(0, -d / 2 * .98, H * .6), (w * .42, .012, .1), Rz, None, .004)

def build(display=()):
    G, S, LV, GR = Part("Ground"), Part("Street"), Part("Leaves"), Part("Grass")
    def patch(P, m, x0, x1, y0, y1, st, dz=0.0, fn=None):
        nx, ny = max(1, round((x1 - x0) / st)), max(1, round((y1 - y0) / st)); f = fn or ground
        P.grid(m, lambda i, j: (lambda x, y: (x, y, f(x, y) + dz))(x0 + (x1 - x0) * i, y0 + (y1 - y0) * j), nx, ny, lambda i, j: (x0 + (x1 - x0) * i, y0 + (y1 - y0) * j))
    eps = 1e-4
    # street with crown, far curb and far verge
    patch(S, "asphalt", X0, X1, Y0, CURB_Y - .15, .4)
    # granite curb in lengths, tops not quite level
    x = X0
    while x < X1:
        l = rnd.uniform(1.4, 2.4); q = min(X1, x + l); 
        if not (-11.2 < (x + q) / 2 < -7.4 or 7.6 < (x + q) / 2 < 10.5): S.box("granite", ((x + q) / 2, CURB_Y - .07 + rnd.uniform(-.012, .012), h((x + q) / 2, CURB_Y) - .15 + rnd.uniform(-.012, .008)), (q - x - .012, .14, .34), rot("y", -(h(q, CURB_Y) - h(x, CURB_Y)) / (q - x)) @ rot("x", rnd.uniform(-.03, .03)), .4, .014)
        x = q
    # verge, sidewalk slabs with joints, yard
    patch(G, "litter", X0, -11.2, CURB_Y, WALK1, .35); patch(G, "litter", -7.4, X1, CURB_Y, WALK1, .35); patch(G, "drive", -11.2, -7.4, CURB_Y - .15, WALK1, .3, fn=lambda x, y: h(x, y) - .14 * ss(-y, 9.9, 10.95))
    x = X0
    while x < X1 - .01:
        q = min(X1, x + 1.52); dz = [rnd.uniform(-.008, .008) for _ in range(4)]
        G.grid("concrete", lambda i, j: (lambda a, b: (a, b, h(a, b) + .012 + (dz[0] * (1 - i) + dz[1] * i) * (1 - j) + (dz[2] * (1 - i) + dz[3] * i) * j))(x + .006 + (q - x - .012) * i, WALK1 + (WALK0 - WALK1) * j), 4, 4, lambda i, j: (x * 1.37 + (q - x) * i, j * 1.45))
        x = q
    patch(G, "mulch", X0, X1, WALK1 - .2, WALK0 + .3, .5, -.035, lambda x, y: h(x, y))
    # granite edging along the front bed and lawn
    for a, b in ((-6.85, -.35), (3.2, 7.7)):
        x = a
        while x < b - .1: q = min(b, x + rnd.uniform(.9, 1.6)); G.box("granite", ((x + q) / 2, BED_Y - .06 + rnd.uniform(-.01, .01), h((x + q) / 2, BED_Y) + .03 + rnd.uniform(-.01, .01)), (q - x - .01, .13, .22), None, .4, .012); x = q
    patch(G, "mulch", -6.82, -.34, BED_Y, -2.68, .22); patch(G, "lawn", PATH[1], X1, BED_Y, -2.68, .3); patch(G, "lawn", X0, -11.2, WALK0, 15, .8); patch(G, "drive", -11.2, -7.4, WALK0, 6.4, .5); patch(G, "drive", -11.2, -7.4, WALK1, WALK0, .5, .014, lambda x, y: h(x, y)); patch(G, "lawn", -7.4, -6.82, WALK0, 15, .29); patch(G, "lawn", -11.2, -7.4, 6.4, 15, .8)
    patch(G, "lawn", -6.82, X1, -2.68, 15, .9); patch(G, "lawn", -.34, PATH[0], WALK0, -2.68, .24); patch(G, "lawn", PATH[1], X1, WALK0, BED_Y, .18); patch(G, "lawn", -6.82, PATH[0], WALK0, BED_Y, .18)
    patch(G, "drive", 7.95, 10.15, WALK0, 13.5, .5, .035); patch(G, "drive", 7.95, 10.15, WALK1, WALK0, .5, .016, lambda x, y: h(x, y)); patch(G, "drive", 7.95, 10.15, CURB_Y - .15, WALK1, .3, .02, fn=lambda x, y: h(x, y) - .14 * ss(-y, 9.9, 10.95))
    # front path: old concrete squares
    y = -8.4
    for k in range(5):
        q = y + .97
        for (a, b) in ((PATH[0], 1.4), (1.4, PATH[1])): t = rnd.uniform(-.01, .01); G.box("walk", ((a + b) / 2, (y + q) / 2, -.03 + rnd.uniform(-.004, .01)), (b - a - .014, q - y - .014, .1), rot("x", t) @ rot("y", rnd.uniform(-.006, .006)), .3, .01, "z-")
        y = q
    # ------------------------------------------------ leaves: folded cards cut from scanned leaves
    n = 0
    while n < 5200:
        z = R2.random()
        if z < .30: x, y = R2.uniform(-6.7, -.4), R2.uniform(-8.1, -2.8)
        elif z < .62: x, y = R2.uniform(-14, 14), R2.uniform(-10.8, -9.7) + R2.normal(0, .1)
        elif z < .74: x, y = R2.uniform(-14, 14), CURB_Y - .16 - abs(R2.normal(0, .35))
        elif z < .84: x, y = R2.uniform(3, 12.5), R2.uniform(-8.1, -2.9)
        elif z < .93: x, y = R2.uniform(-13, 13), R2.uniform(-9.8, -8.4)
        elif z < .97: x, y = R2.uniform(-15, 15), R2.uniform(-18, -11)
        else: x, y = R2.uniform(PATH[0], PATH[1]), R2.uniform(-8.3, -4)
        if -6.6 < x < 7.5 and y > -2.75: continue
        if -.3 < x < 4.1 and y > -3.95: continue
        g = ground(x, y) + (.022 if (-.1 < x < 2.9 and y > -8.4) or -9.85 < y < -8.4 else 0) + .008 + abs(R2.normal(0, .008)); leaf(LV, "leaf_ground", A((x, y, g)), (R2.normal(0, .22), R2.normal(0, .22), 1), R2.uniform(.06, .12), R2.random() < .62); n += 1
    for k in range(170):                                               # blown onto steps, porch and roof edge
        z = R2.random()
        if z < .5: i = R2.integers(1, 5); x, y, zz = R2.choice([R2.uniform(-.2, .5), R2.uniform(2.6, 4.0)]), -2.7 - .3 * i + .06 + R2.uniform(0, .16), 1.1 - .22 * i
        else: x, y, zz = R2.uniform(-6.3, 7.1), -R2.uniform(.08, 1.0) ** 1.0 - (0 if R2.random() < .5 else 1.4), 1.1
        if (-5.6 < x < -1.6 or 3 < x < 6.5) and y > -.8: continue
        leaf(LV, "leaf_ground", A((x, y, zz + .01)), (R2.normal(0, .2), R2.normal(0, .2), 1), R2.uniform(.06, .1), R2.random() < .6)
    # ------------------------------------------------ grass tufts on the front lawn
    for k in range(1500):
        z = R2.random()
        if z < .72: x, y = R2.uniform(3.05, 12.8), R2.uniform(-8.05, -2.85); x += 2.6 if 7.7 < x < 10.3 else 0
        elif z < .85: x, y = R2.uniform(-7.35, -6.9), R2.uniform(-8.2, 4)
        else: x, y = R2.uniform(-13.3, -11.4), R2.uniform(-8.2, 2)
        a = R2.uniform(0, 3.14); W, H = R2.uniform(.16, .3), R2.uniform(.05, .105); c, s = math.cos(a) * W, math.sin(a) * W; g = ground(x, y) - .008; l = R2.normal(0, .02, 2)
        GR.face("grass", [(x - c, y - s, g), (x + c, y + s, g), (x + c + l[0], y + s + l[1], g + H), (x - c + l[0], y - s + l[1], g + H)], [(0, .0), (1, .0), (1, .98), (0, .98)])
    parts = [G, S, LV, GR]
    # ------------------------------------------------ wheelie bins at the kerb
    BN = Part("Curb_Bins")
    bin_(BN, 3.15, -10.3, .62, .76, 1.04, "plastic_black", .06); bin_(BN, 2.05, -10.3, .44, .5, .78, "plastic_green", -.12); parts.append(BN)
    # ------------------------------------------------ the red floodlights themselves
    FL = Part("Red_Fixtures"); sp = [(x, -7.9, (-3.3, -5.3, .4), .055) for x in (-5.7, -4.5, -3.3, -2.1, -.9)] + [(-3.4, -8.02, (-3.2, 0, 4), .085), (2.95, -8.02, (2.6, 0, 4), .085)] + [(x, y, (x, y + .22, 3), .036) for x, y in ((-5.8, -4.85), (-3.95, -3.55), (-1.5, -3.7), (-.75, -6.25), (-3.3, -3.85), (-4.5, -4.0), (-2.1, -4.0))]
    for x, y, t, r in sp:
        g = ground(x, y); zc = g + (.3 if r > .05 else .1); d = A(t, float) - A((x, y, zc)); d /= np.linalg.norm(d); xa = np.cross((0, 0, 1.0), d); xa = A((1.0, 0, 0)) if np.linalg.norm(xa) < .05 else xa / np.linalg.norm(xa); M = np.stack([xa, np.cross(d, xa), d], 1); c = A((x, y, zc)); FL.tube("plastic_black", [(x, y, g - .05), (x, y, zc - r)], .009, 8)
        FL.lathe("plastic_black", c, [(.001, -r * 1.5), (r * .6, -r * 1.45), (r * .95, -r * .8), (r, 0), (r * 1.02, r * .7), (r * .9, r * .7), (r * .88, r * .45)], 20, M); FL.lathe("spotglass", c, [(r * .88, r * .45), (r * .5, r * .5), (.001, r * .52)], 16, M)
    cord = [(-6.7, -2.6, .1), (-6.6, -5, .12), (-6.0, -7.6, .1), (-3.4, -8.0, .1), (-.6, -7.95, .1)]; FL.tube("plastic_black", [(lambda q: (q[0] + .05 * nz(q[0], q[1], 2), q[1], ground(q[0], q[1]) + .012))([a + (b - a) * t for a, b in zip(p, q)]) for p, q in zip(cord[:-1], cord[1:]) for t in np.linspace(0, .95, 9)], .0045, 5); parts.append(FL)
    return parts


if __name__ == "__main__":
    import bpy, time; t = time.time(); n = 0
    for p in build(): k = sum(len(f) - 2 for f in p.F); n += k; print(p.name, k)
    print(n, time.time() - t)
