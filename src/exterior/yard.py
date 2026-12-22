"""Lot, street, neighbour, tree, wires, bins and several thousand real leaves."""
from geo import *
import json, house as HS
D = json.load(open("/home/claude/helloween/geo/neighborhood.json")); TR = D["terrain"]; Z = A(TR["z"]); LB = json.load(open("/home/claude/scan/web/leafboxes.json"))
X0, X1, Y0, Y1 = -20.0, 20.0, -20.0, 15.0
def h(x, y):
    fx = min(max((x - TR["x0"]) / TR["step"], 0), TR["nx"] - 1.001); fy = min(max((y - TR["y0"]) / TR["step"], 0), TR["ny"] - 1.001); i, j = int(fx), int(fy); a, b = fx - i, fy - j
    return (1 - a) * (1 - b) * Z[j, i] + a * (1 - b) * Z[j, i + 1] + (1 - a) * b * Z[j + 1, i] + a * b * Z[j + 1, i + 1]
ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(min(max((x - a) / (b - a), 0), 1))
R2 = np.random.default_rng(117)
_g = R2.normal(size=(64, 64))
def nz(x, y, f):
    x, y = (x * f) % 64, (y * f) % 64; i, j = int(x), int(y); a, b = x - i, y - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); g = lambda p, q: _g[q % 64, p % 64]; return (1 - a) * (1 - b) * g(i, j) + a * (1 - b) * g(i + 1, j) + (1 - a) * b * g(i, j + 1) + a * b * g(i + 1, j + 1)
CURB_Y, WALK0, WALK1, BED_Y = -10.82, -8.4, -9.85, -8.22
def edge(x, y): return min(1, max(0, min(x - X0, X1 - x, y - Y0, Y1 - y) / 1.2))
def ground(x, y):
    """Height of whatever you would stand on at (x, y)."""
    b = h(x, y); e = edge(x, y)
    if y < CURB_Y - .14:
        s = ss(-y, 11.2, 14.5); z = (h(x, CURB_Y) - .15) * (1 - s) + (h(x, y) + .02) * s - .035 * (1 - ss(-y, 10.9, 12.2)); return z * e + b * (1 - e)
    if in_bed(x, y): m = min(1, min(x + 6.75, -.42 - x, y + 8.1, -2.75 - y) / .7); return b + .045 + .07 * m + .018 * nz(x, y, 1.6) * e
    if y > BED_Y or WALK1 > y: return b + (.012 * nz(x, y, .9) + .006 * nz(x, y, 3)) * e
    return b
def in_bed(x, y): return -6.8 < x < -.36 and BED_Y + .1 < y < -2.72
PATH = (-.1, 2.9)


def build(display=()):
    G, S, LV, GR = Part("Ground"), Part("Street"), Part("Leaves"), Part("Grass")
    def patch(P, m, x0, x1, y0, y1, st, dz=0.0, fn=None):
        nx, ny = max(1, round((x1 - x0) / st)), max(1, round((y1 - y0) / st)); f = fn or ground
        P.grid(m, lambda i, j: (lambda x, y: (x, y, f(x, y) + dz))(x0 + (x1 - x0) * i, y0 + (y1 - y0) * j), nx, ny, lambda i, j: (x0 + (x1 - x0) * i, y0 + (y1 - y0) * j))
    eps = 1e-4
    # street with crown, far curb and far verge
    patch(S, "asphalt", X0, X1, Y0 + 1.6, CURB_Y - .15, .4); patch(S, "lawn", X0, X1, Y0, Y0 + 1.6, .8)
    # granite curb in lengths, tops not quite level
    x = X0
    while x < X1:
        l = rnd.uniform(1.4, 2.4); q = min(X1, x + l); 
        if not (-11.2 < (x + q) / 2 < -7.4): S.box("granite", ((x + q) / 2, CURB_Y - .07 + rnd.uniform(-.012, .012), h((x + q) / 2, CURB_Y) - .15 + rnd.uniform(-.012, .008)), (q - x - .012, .14, .34), rot("y", -(h(q, CURB_Y) - h(x, CURB_Y)) / (q - x)) @ rot("x", rnd.uniform(-.03, .03)), .4, .014)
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
    for a, b in ((-6.85, -.35), (3.2, 12.9)):
        x = a
        while x < b - .1: q = min(b, x + rnd.uniform(.9, 1.6)); G.box("granite", ((x + q) / 2, BED_Y - .06 + rnd.uniform(-.01, .01), h((x + q) / 2, BED_Y) + .03 + rnd.uniform(-.01, .01)), (q - x - .01, .13, .22), None, .4, .012); x = q
    patch(G, "mulch", -6.82, -.34, BED_Y, -2.68, .22); patch(G, "lawn", PATH[1], 13, BED_Y, -2.68, .3); patch(G, "lawn", X0, -11.2, WALK0, 15, .8); patch(G, "drive", -11.2, -7.4, WALK0, 6.4, .5); patch(G, "drive", -11.2, -7.4, WALK1, WALK0, .5, .014, lambda x, y: h(x, y)); patch(G, "lawn", -7.4, -6.82, WALK0, 15, .29); patch(G, "lawn", -11.2, -7.4, 6.4, 15, .8)
    patch(G, "lawn", -6.82, 13, -2.68, 15, .9); patch(G, "lawn", 13, X1, WALK0, 15, .9); patch(G, "lawn", -.34, PATH[0], WALK0, -2.68, .24); patch(G, "lawn", PATH[1], 13, WALK0, BED_Y, .18); patch(G, "lawn", -6.82, PATH[0], WALK0, BED_Y, .18)
    # front path: old concrete squares
    y = -8.4
    for k in range(5):
        q = y + .97
        for (a, b) in ((PATH[0], 1.4), (1.4, PATH[1])): t = rnd.uniform(-.01, .01); G.box("walk", ((a + b) / 2, (y + q) / 2, -.03 + rnd.uniform(-.004, .01)), (b - a - .014, q - y - .014, .1), rot("x", t) @ rot("y", rnd.uniform(-.006, .006)), .3, .01, "z-")
        y = q
    # ------------------------------------------------ leaves: folded cards cut from scanned leaves
    def leaf(P, m, p, n, s, dry, curl=None, roll=None):
        b = None
        while b is None: b = LB[R2.integers(16, 32) if dry else R2.integers(0, 16)]
        n = A(n, float); n /= np.linalg.norm(n); a = R2.uniform(0, 6.283); t = np.cross(n, (math.cos(a), math.sin(a), .13)); t /= np.linalg.norm(t); bt = np.cross(n, t); w = (b[2] - b[0]) * 2; hh = (b[3] - b[1]); k = s / max(w, hh); w, hh = w * k / 2, hh * k / 2; c = R2.uniform(.1, .5) if curl is None else curl
        q = lambda u, v, l: p + t * u * w + bt * v * hh + n * l * w; um = (b[0] + b[2]) / 2
        o = len(P.V); P.V += [tuple(q(*z)) for z in ((-1, -1, c), (0, -1, 0), (1, -1, c), (-1, 1, c * 1.2), (0, 1, .1), (1, 1, c * .8))]; k = P.mi(m)
        for f, uv in (((o, o + 1, o + 4, o + 3), ((b[0], b[1]), (um, b[1]), (um, b[3]), (b[0], b[3]))), ((o + 1, o + 2, o + 5, o + 4), ((um, b[1]), (b[2], b[1]), (b[2], b[3]), (um, b[3])))): P.F.append(f); P.U += list(uv); P.M.append(k)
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
        if z < .72: x, y = R2.uniform(3.05, 12.8), R2.uniform(-8.05, -2.85)
        elif z < .85: x, y = R2.uniform(-7.35, -6.9), R2.uniform(-8.2, 4)
        else: x, y = R2.uniform(-19, -11.4), R2.uniform(-8.2, 2)
        a = R2.uniform(0, 3.14); W, H = R2.uniform(.16, .3), R2.uniform(.05, .105); c, s = math.cos(a) * W, math.sin(a) * W; g = ground(x, y) - .008; l = R2.normal(0, .02, 2)
        GR.face("grass", [(x - c, y - s, g), (x + c, y + s, g), (x + c + l[0], y + s + l[1], g + H), (x - c + l[0], y - s + l[1], g + H)], [(0, .0), (1, .0), (1, .98), (0, .98)])
    parts = [G, S, LV, GR]
    # ------------------------------------------------ street maple, upper left of the photo
    TB, TL = Part("Tree_Bark"), Part("Tree_Leaves"); tips = []
    def grow(p, d, L, r, lev):
        n = max(3, int(L / (.35 if lev < 3 else .25))); pts, rad = [p], [r]; d = d / np.linalg.norm(d)
        for i in range(n): d = d + R2.normal(0, .09 + .05 * lev, 3) + A((0, 0, .035 if lev else 0)); d /= np.linalg.norm(d); p = p + d * L / n; pts.append(p); rad.append(max(.004, r * (1 - .62 * (i + 1) / n)))
        TB.tube("bark", pts, r, [14, 9, 6, 4, 3][lev], rad)
        if lev >= 3:
            for q in pts[1:]: tips.append((q, d))
        if lev < 4:
            for i in range([6, 5, 4, 3][lev]):
                t = R2.uniform(.45 if lev == 0 else .3, 1); j = min(n, max(1, int(t * n))); ax = R2.normal(size=3); ax -= d * (ax @ d); ax /= np.linalg.norm(ax); an = R2.uniform(.5, 1.0); nd = d * math.cos(an) + ax * math.sin(an)
                if lev == 0: nd[2] = abs(nd[2]) * .6 + .3
                grow(pts[j], nd, L * R2.uniform(.52, .75), rad[j] * .72, lev + 1)
    b = A((-9.6 + 3.1, -10.3, h(-6.5, -10.3) - .15)); b = A((-6.75, -10.35, h(-6.75, -10.35) - .1)); TB.tube("bark", [b, b + (0, 0, .12), b + (0, 0, .4)], .4, 16, [.42, .33, .27]); grow(b + (0, 0, .38), A((.05, .06, 1.0)), 5.4, .27, 0)
    for q, d in tips:
        for k in range(R2.integers(4, 8)): v = R2.normal(size=3); v[2] = -abs(v[2]) * .6; p = q + v * .16; leaf(TL, "leaf", p, R2.normal(size=3) + A((0, 0, .8)), R2.uniform(.09, .15), False)
    parts += [TB, TL]
    # ------------------------------------------------ poles and sagging wires
    U = Part("Utility"); py = -10.45
    for x in (-17.5, 15.5): g = h(x, py); U.tube("pole", [(x, py, g - .3), (x, py, g + 5), (x + .05, py, g + 9.6)], .15, 14, [.16, .14, .11]); U.box("pole", (x + .05, py, g + 9.1), (.1, 2.1, .1), None, .5); [U.lathe("iron", (x + .05, py + o, g + 9.15), [(.02, 0), (.045, .03), (.045, .07), (.03, .1), (.04, .13), (.001, .15)], 12) for o in (-.95, -.5, .5, .95)]; U.lathe("steel", (x + .05, py + .28, g + 7.6), [(.001, 0), (.2, .0), (.2, .8), (.001, .84)], 20) if x > 0 else 0
    for o, z, sg, r in ((-.95, 9.3, .5, .008), (-.5, 9.3, .55, .008), (.5, 9.3, .5, .008), (.95, 9.3, .6, .008), (0, 7.4, .5, .02), (0, 6.9, .65, .028), (0, 6.5, .55, .016)):
        for xa, xb in ((-52.5, -17.5), (-17.5, 15.5), (15.5, 48.5)): za, zb = h(-17.5 if xa < -18 else xa, py) + z, h(min(xb, 15.5), py) + z; U.tube("wire", [(xa + (xb - xa) * t, py + o, za + (zb - za) * t - 4 * sg * t * (1 - t)) for t in np.linspace(0, 1, 15)], r, 5)
    U.tube("wire", [(lambda t: (-17.5 + 11 * t, py + 10.4 * t, h(-17.5, py) + 7.2 + (6.9 - 7.2) * t - 1.2 * t * (1 - t)))(t) for t in np.linspace(0, 1, 12)], .012, 5); parts.append(U)
    # ------------------------------------------------ wheelie bins at the kerb
    BN = Part("Curb_Bins")
    def bin_(x, y, w, d, H, m, ya):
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
    bin_(3.15, -10.3, .62, .76, 1.04, "plastic_black", .06); bin_(2.05, -10.3, .44, .5, .78, "plastic_green", -.12); parts.append(BN)
    # ------------------------------------------------ neighbour on the right (dark clapboard, white trim)
    NW, NT, NG, NR = Part("Neighbor_R_Walls"), Part("Neighbor_R_Trim"), Part("Neighbor_R_Glass"), Part("Neighbor_R_Rooms"); g0 = -.91; nx0, nx1, ny0, ny1 = 13.1, 21.5, -2.7, 10.4; pt = math.radians(42); mid = (nx0 + nx1) / 2; ev = g0 + 6.5; rg = ev + (mid - nx0) * math.tan(pt)
    nf = Face((0, ny0, 0), (1, 0, 0), (0, -1, 0)); nl = Face((nx0, 0, 0), (0, -1, 0), (-1, 0, 0))
    hs = [HS.window(NT, NG, NR, nf, u, z, .85, 1.6, (1, 1), "nb_trim", room=dict(pad=.4, **rm)) for u, z, rm in ((15.2, g0 + 2.3, dict(wall="room_dark", shade=.3)), (19.2, g0 + 2.3, dict(lamp=(0, 1.2), curtain=True)), (15.2, g0 + 5.1, dict(lamp=(.1, 1.2), shade=.5)), (19.2, g0 + 5.1, dict(wall="room_dark")), (mid, g0 + 7.9, dict(wall="room_dark", shade=.4)))]
    cl = lambda v: (nx0, nx1) if v <= ev else (nx0 + (v - ev) / math.tan(pt), nx1 - (v - ev) / math.tan(pt)); HS.siding(NW, nf, nx0, nx1, g0 + .5, rg - .1, hs, cl, "nb_siding", .125, .9)
    hs = [HS.window(NT, NG, NR, nl, u, z, .85, 1.6, (1, 1), "nb_trim", room=dict(pad=.4, **rm)) for u, z, rm in ((.6, g0 + 2.3, dict(lamp=(0, 1.3), shade=.35)), (-3.4, g0 + 2.3, dict(wall="room_dark")), (-7.4, g0 + 2.3, dict(wall="room_dark")), (.6, g0 + 5.1, dict(wall="room_dark", shade=.5)), (-3.4, g0 + 5.1, dict(lamp=(0, 1.3), curtain=True)), (-7.4, g0 + 5.1, dict(wall="room_dark")))]
    HS.siding(NW, nl, -ny1, -ny0, g0 + .5, ev, hs, None, "nb_siding", .125, .9)
    for x, sx in ((nx0, -1), (nx1, 1)): HS.corner_board(NT, x, ny0, g0 + .5, ev, sx, -1)
    NW.quad("nb_siding", (nx1, ny0, g0), (nx1, ny1, g0), (nx1, ny1, ev), (nx1, ny0, ev), 2); NW.quad("nb_siding", (nx1, ny1, g0), (nx0, ny1, g0), (nx0, ny1, ev), (nx1, ny1, ev), 2); NW.quad("stone", (nx0, ny1, g0 - .5), (nx0, ny0, g0 - .5), (nx0, ny0, g0 + .52), (nx0, ny1, g0 + .52), 1); NW.quad("stone", (nx0, ny0, g0 - .5), (nx1, ny0, g0 - .5), (nx1, ny0, g0 + .52), (nx0, ny0, g0 + .52), 1); NW.face("nb_siding", [(nx1, ny1, ev), (nx0, ny1, ev), (mid, ny1, rg)], [(0, 0), (8, 0), (4, 4)])
    NRf = Part("Neighbor_R_Roof"); o = .4; ze = ev - o * math.tan(pt) + .12
    HS.shingles(NRf, (nx0 - o, ny1 + .3, ze), (nx0 - o, ny0 - .4, ze), (mid, ny0 - .4, rg + .12), (mid, ny1 + .3, rg + .12), 1.2); HS.shingles(NRf, (nx1 + o, ny0 - .4, ze), (nx1 + o, ny1 + .3, ze), (mid, ny1 + .3, rg + .12), (mid, ny0 - .4, rg + .12), 1.2)
    for s, e in ((-1, nx0 - o), (1, nx1 + o)): up = A((s * math.sin(pt), 0, math.cos(pt))); NT.beam("nb_trim", A((e, ny0 - .36, ze)) - up * .12, A((mid, ny0 - .36, rg + .12)) - up * .12, .04, .22, up, 1, .005); NT.beam("nb_trim", A((e, ny0 - .02, ze)) - up * .2, A((mid, ny0 - .02, rg + .12)) - up * .2, .04, .26, up, 1, .005)
    NT.box("nb_trim", (nx0 - o + .02, (ny0 + ny1) / 2, ze - .08), (.04, ny1 - ny0 + .6, .2), None, 1); parts += [NW, NT, NG, NR, NRf]
    # simple garage behind the drive
    GA = Part("Garage"); f = Face((0, 6.6, 0), (1, 0, 0), (0, -1, 0)); a, b = -15.6, -9.2; z0 = 0; cm = (a + b) / 2; HS.siding(GA, f, a, b, .1, 4.5, [(-14.6, -10.2, 0, 2.35)], lambda v: (a, b) if v < 2.8 else (a + (v - 2.8) * 1.85, b - (v - 2.8) * 1.85), "nb_siding2", .125, .9)
    for i in range(4): f.box(GA, "nb_trim", -14.5, -10.3, .1 + i * .56, .1 + i * .56 + .545, -.06, -.02, .8, .012)
    GA.quad("nb_siding2", (b, 6.6, 0), (b, 12.3, 0), (b, 12.3, 2.8), (b, 6.6, 2.8), 1); GA.quad("nb_siding2", (a, 12.3, 0), (a, 6.6, 0), (a, 6.6, 2.8), (a, 12.3, 2.8), 1); HS.shingles(GA, (a - .3, 12.6, 2.72), (a - .3, 6.3, 2.72), (cm, 6.3, 4.6), (cm, 12.6, 4.6), 1.2); HS.shingles(GA, (b + .3, 6.3, 2.72), (b + .3, 12.6, 2.72), (cm, 12.6, 4.6), (cm, 6.3, 4.6), 1.2); parts.append(GA)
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
