"""The made-up street around our lot: where each house stands, and the road, walks, drives, fences, wires, trees and leaves between them."""
from geo import *
import json, yard as Y, block
from yard import ground, h, R2, leaf, CURB_Y, WALK0, WALK1, FAR_Y
from yard import ROADS, road_x, road_w, kerb
XE = 86.0; FW0, FW1 = -19.65, -21.1                       # how far the ground goes; far sidewalk
S_, N_, W_, E_ = 0.0, math.pi, -math.pi / 2, math.pi / 2       # which way a house faces: S is toward our street from our side
# Where each building stands, which way it faces and how big it is follow the real footprints round our lot; the houses themselves are made up.
# design, x, y of the front wall's middle, facing, mirrored, paint, lights on, scale
PLACE = [("B", 17.7, -.3, S_, 0, "grey", 1, 1), ("C", 32.6, -.4, S_, 0, "yellow", 1, 1), ("D", 50.6, -2.8, S_, 0, "barn", 0, 1), ("F", 68.4, -.2, S_, 0, "sage", 1, 1),          # our side, to the right
         ("A", -31.6, 2.1, W_, 0, "ochre", 1, 1), ("E", -30.9, 20.0, W_, 0, "slate", 1, 1), ("C", -29.2, 38.5, W_, 1, "taupe", 0, 1),                                               # the corner house and the two behind it face the side street
         ("B", -60.3, 3.6, S_, 1, "blue", 1, 1), ("F", -58.6, 27.6, E_, 0, "white", 0, 1),                                                                                     # over the side street
         ("B", 5.0, 57.0, N_, 0, "brown", 1, 1), ("A", 23.2, 57.2, N_, 0, "grey", 0, 1), ("E", 38.0, 57.0, N_, 0, "white", 1, 1),                                                  # the backs of the next street
         ("A", -1.9, -26.8, N_, 0, "blue", 1, 1), ("B", 14.9, -26.9, N_, 1, "ochre", 0, 1), ("D", -30.4, -26.9, N_, 0, "white", 1, 1), ("F", -36.6, -50.0, W_, 0, "barn", 1, 1), ("A", -60.4, -28.7, E_, 0, "taupe", 0, 1),   # across the street; right of these is the green
         ("G", -14.4, -35.2, E_, 0, "white", 0, 1.05), ("G", -14.6, -44.6, E_, 0, "slate", 0, 1.0), ("G", 19.4, 30.2, S_, 0, "taupe", 0, 1.25), ("G", -13.6, 1.8, S_, 0, "grey", 0, .5), ("G", -8.0, 33.2, S_, 0, "brown", 0, .68)]          # garages and sheds
DRIVES = [(24.2, 2.6, -9.6, 14.8), (40.6, 2.8, -9.6, 15.0), (60.4, 2.8, -9.6, 12.0), (6.1, 2.9, -46.0, -19.7), (-20.6, 2.7, -30, -19.7)]      # x, width, from, to
LOTS = [(12.7, 25.5, 14.6, 29.9), (1.0, 9.0, -52, -45.0)]                                                                           # paved yards
NEAR, FAR = -.6, -26.8
POLES = [(-56.0, 1), (-36.5, 0), (-17.5, 1), (15.5, 1), (48.5, 1)]; PY = -10.45
LAMPS = []                                                 # street lamp heads, filled in by build()
SHRUBS = [(13.5, -3.4, .8), (15.0, -3.5, .7), (21.9, -3.5, .85), (28.6, -4.0, .85), (30.2, -4.1, .7), (36.8, -4.0, .9), (46.4, -4.7, .9), (54.6, -4.7, .85), (-27.8, -3.6, .9), (-24.6, -3.7, .8), (-21.8, -3.5, .85), (-5.7, -23.6, .8), (-4.1, -23.7, .75), (-2.4, -23.6, .7), (10.8, -25.0, .9), (13.6, -25.1, .8), (18.7, -23.7, .8), (-35.4, -25.0, .9), (-25.6, -25.0, .85), (-33.6, -24.9, .7)]
CARS = [(40.6, 1.5, 0), (6.1, -34.0, math.pi), (16.0, 21.0, math.pi / 2)]
# trees stand where the aerial shows them, except that nothing grows in front of our own house
TREES = [(0.4, 22.8, 1, 1.3), (-8.4, 19.0, 2, 1.0), (-12.2, 26.2, 3, 1.05), (-36.2, -22.6, 4, 1.05), (-25.4, -22.4, 5, .95), (-13.0, -24.4, 6, .9), (23.6, -19.05, 7, 1.0), (24.6, -30.4, 8, 1.1), (22.8, -39.5, 9, 1.15), (46.2, -31.5, 10, 1.2), (39.9, -40.0, 11, 1.0), (53.0, -41.0, 12, 1.05), (50.6, -27.6, 13, .85), (-52.2, -23.5, 14, 1.0), (-53.0, -5.2, 15, 1.0), (45.0, 17.5, 16, 1.1), (55.0, 14.5, 17, 1.0), (-19.0, 45.5, 18, 1.2)]
GREEN = [(41.2, -60), (38.9, -45), (37.3, -31), (37.9, -26.6), (40.8, -23.6), (45.8, -22.2), (50.8, -23.5), (54.1, -26.6), (55.4, -31), (57.4, -45), (59.8, -60)]                # the horseshoe path round the green
_H = {}
def houses():
    for k in block.HOUSES:
        if k not in _H: _H[k] = block.HOUSES[k]()
    return _H
def spot(p):
    """World transform of a placed house, and where its front steps land."""
    k, x, y, t, m, *_ = p; H = houses()[k]; cx, ye, w = H.path[0]; s = p[7]; c, n = math.cos(t), math.sin(t); a, b = cx * (-1 if m else 1) * s, ye * s; px, py = x + a * c - b * n, y + a * n + b * c; return x, y, float(ground(px, py)), t, m, px, py, w


def tree(P, x, y, seed, sc):
    r = random.Random(seed * 7 + 1); g = float(ground(x, y)); tips = []
    def limb(p, d, L, r0, depth):
        n = max(3 if depth < 3 else 2, int(L / (.38 if depth < 3 else .55))); pts, rad = [p], [r0]; q, e = A(p, float), A(d, float); r1 = r0 * (.62 if depth else .55); kids = []
        for i in range(n):
            t = (i + 1) / n; e = e + A((r.gauss(0, .09), r.gauss(0, .09), .035 + r.gauss(0, .05))); e /= np.linalg.norm(e); q = q + e * L / n; pts.append(tuple(q)); rad.append(r0 + (r1 - r0) * t)
            if t > (.42 if depth == 0 else .25) and depth < 4: kids.append((tuple(q), e.copy(), rad[-1], t))
        P.tube("bark", pts, r0, 9 if depth == 0 else 6 if depth < 2 else 4 if depth < 3 else 3, rad)
        if depth >= 4: return
        k = {0: 4, 1: 4, 2: 3, 3: 3}[depth]; r.shuffle(kids); base = r.uniform(0, 6.28)
        for j, (c, e2, rr, t) in enumerate(kids[:k] + [(tuple(q), e, r1, 1)]):
            az = base + j * 2.4 + r.uniform(-.4, .4); side = np.cross(e2, (math.cos(az), math.sin(az), .2)); side /= np.linalg.norm(side); sp = r.uniform(.45, .95) if t < 1 else r.uniform(.05, .3); nd = e2 * math.cos(sp) + side * math.sin(sp); nd[2] += .12; nd /= np.linalg.norm(nd); limb(c, nd, L * r.uniform(.58, .8), min(rr * r.uniform(.5, .7) if t < 1 else rr, r0 * .75), depth + 1)
    for i in range(6): a = i * 1.05 + r.random() * .4; P.tube("bark", [(x, y, g + .35 * sc), (x + .28 * sc * math.cos(a), y + .28 * sc * math.sin(a), g + .1), (x + .62 * sc * math.cos(a), y + .62 * sc * math.sin(a), g - .1)], .14 * sc, 6, [.15 * sc, .11 * sc, .03])
    limb((x, y, g - .1), (r.gauss(0, .04), r.gauss(0, .04), 1), 4.6 * sc, .23 * sc, 0)


def build():
    G, S, LV, GR, TR, FN, U = (Part("Block_" + n) for n in ("Ground", "Street", "Leaves", "Grass", "Trees", "Fences", "Utility")); hz = [spot(p) for p in PLACE]
    def patch(P, m, x0, x1, y0, y1, st, dz=0.0, sy=None):
        nx, ny = max(1, round((x1 - x0) / st)), max(1, round((y1 - y0) / (sy or st))); P.grid(m, lambda i, j: (lambda x, y: (x, y, float(ground(x, y)) + dz))(x0 + (x1 - x0) * i, y0 + (y1 - y0) * j), nx, ny, lambda i, j: (x0 + (x1 - x0) * i, y0 + (y1 - y0) * j)); cull(P, nx * ny)
    def cull(P, n, d=-.4, dy=0):                                  # drop the last n quads that are wholly on a side street
        o = len(P.F) - n; keep = [f for f in range(o, len(P.F)) if max(kerb(P.V[v][0], P.V[v][1] + dy) for v in P.F[f]) > d]
        if len(keep) == n: return
        F, M, U = [P.F[f] for f in keep], [P.M[f] for f in keep], [u for f in keep for u in P.U[len(P.U) - 4 * n + 4 * (f - o):len(P.U) - 4 * n + 4 * (f - o) + 4]]; del P.F[o:], P.M[o:], P.U[len(P.U) - 4 * n:]; P.F += F; P.M += M; P.U += U
    for x0, x1 in ((-XE, -58), (-58, Y.X0), (Y.X1, 58), (58, XE)):   # our side of the road, minus our lot
        st = .75 if abs(x0) < 58 or abs(x1) < 58 else 2.0
        patch(S, "asphalt", x0, x1, Y.Y0, CURB_Y - .15, st, sy=.6); patch(G, "litter", x0, x1, CURB_Y, WALK1, st, sy=.5); patch(G, "lawn", x0, x1, WALK0, 0, st); patch(G, "lawn", x0, x1, 0, 15, st * 2); patch(G, "mulch", x0, x1, WALK1 - .1, WALK0 + .1, st, -.05)
    for x0, x1, st in ((-XE, -58, 2.0), (-58, 66, .75), (66, XE, 2.0)):
        patch(S, "asphalt", x0, x1, FAR_Y + .15, Y.Y0, st, sy=.6); patch(G, "litter", x0, x1, FW0, FAR_Y, st, sy=.5); patch(G, "mulch", x0, x1, FW1 - .1, FW0 + .1, st, -.05); patch(G, "lawn", x0, x1, FAR, FW1, st); patch(G, "lawn", x0, x1, -46, FAR, max(st, 1.2))
    patch(G, "lawn", -58, -14, 15, 46, 1.0); patch(G, "lawn", -14, 58, 15, 46, 1.5); patch(G, "lawn", -XE, -58, 15, 46, 3); patch(G, "lawn", 58, XE, 15, 46, 3); patch(G, "lawn", -XE, XE, 46, 78, 2); patch(G, "lawn", -XE, XE, -74, -46, 2)
    dn, df = [d[0] for d in DRIVES if d[3] > -15], [d[0] for d in DRIVES if d[3] < -15]
    # the side streets, their curbs and sidewalks, and the green between the two on the right
    for k, (P_, hw, up) in enumerate(ROADS):
        for sg, y0, y1 in ((-1, FAR_Y + .2, -72.0),) + (((1, CURB_Y - .2, 76.0),) if up else ()):
            ny = 70; yy = lambda j: y0 + (y1 - y0) * j ** 1.5
            S.grid("asphalt", lambda i, j: (lambda y: (lambda x: (x, y, float(ground(x, y)) + .018 + .05 * (1 - (2 * i - 1) ** 2) * min(1, abs(y - y0) / 4)))(road_x(k, y) + (2 * i - 1) * (road_w(k, y) + .06)))(yy(j)), 8, ny, lambda i, j: (i * 2 * hw, yy(j)), flip=sg < 0)
            for sd in (-1, 1):
                y = y0 + sg * .1
                while abs(y - y0) < 48:                     # granite, short pieces round the corner
                    l = (.45 if abs(y - y0) < 3.6 else rnd.uniform(1.5, 2.4)); q = y + sg * l; a, b = (road_x(k, y) + sd * (road_w(k, y) + .1), y), (road_x(k, q) + sd * (road_w(k, q) + .1), q); c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); L = math.dist(a, b)
                    S.box("granite", (*c, h(c[0], c[1] if up and sg > 0 else CURB_Y) + (.02 * min(17, FAR_Y - c[1]) if sg < 0 else 0) - .15 + rnd.uniform(-.01, .008)), (L - .012, .15, .34), rot("z", math.atan2(b[1] - a[1], b[0] - a[0])), .9, .014); y = q
                if (k, sd) in ((1, 1), (2, -1)): continue   # the green has its own path
                y = WALK0 if sg > 0 else FW1
                while abs(y - y0) < 48:
                    q = y + sg * 1.52; z4 = [rnd.uniform(-.01, .01) for _ in range(4)]; f = lambda i, j: (lambda yy_: (lambda x: (x, yy_, float(ground(x, yy_)) + .035 + (z4[0] * (1 - i) + z4[1] * i) * (1 - j) + (z4[2] * (1 - i) + z4[3] * i) * j))(road_x(k, yy_) + sd * (hw + 1.2 + 1.45 * i)))(y + (q - y - sg * .012) * j); G.grid("concrete", f, 2, 2, lambda i, j: (y * 1.37 + 1.5 * j, i * 1.45), flip=(sd * sg) < 0); y = q
    pts = [A(p, float) for p in GREEN]; cr = []
    for a, b, c, d in zip([pts[0]] + pts[:-2], pts[:-1], pts[1:], pts[2:] + [pts[-1]]):
        for t in np.linspace(0, 1, 7)[:-1]: cr.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    cr = A(cr); tg = np.gradient(cr, axis=0); nn = np.stack([-tg[:, 1], tg[:, 0]], 1) / np.linalg.norm(tg, axis=1)[:, None]; cu = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cr, axis=0), axis=1))]
    G.grid("concrete", lambda i, j: (lambda p: (p[0], p[1], float(ground(*p)) + .035))(cr[round(j * (len(cr) - 1))] + nn[round(j * (len(cr) - 1))] * (i * 1.8 - .9)), 3, len(cr) - 1, lambda i, j: (cu[round(j * (len(cr) - 1))], i * 1.8), flip=True)
    for bx_, by_, a in ((40.9, -28.6, -1.45), (52.6, -30.6, 1.5)):        # two benches on it
        g = float(ground(bx_, by_)); Rz = rot("z", a); q = lambda u, v, w: tuple(A((bx_, by_, g)) + Rz @ A((u, v, w)))
        for v in (-.18, -.06, .06, .18): FN.box("stain", q(0, v, .46), (1.7, .1, .035), Rz, None, .004)
        for w in (.62, .74, .86): FN.box("stain", q(0, .25 + (w - .62) * .25, w), (1.7, .03, .1), Rz, None, .004)
        for u in (-.7, .7): FN.box("iron", q(u, 0, .22), (.05, .44, .44), Rz, None); FN.box("iron", q(u, .27, .62), (.05, .04, .6), Rz, None)
    def walk(x0, x1, ya, yb):
        x = x0
        while x < x1 - .01:
            q = min(x1, x + 1.52); dz = [rnd.uniform(-.012, .012) for _ in range(4)]; m = "concrete"; b = .011
            if min(kerb(x, ya), kerb(q, ya), kerb(x, yb), kerb(q, yb)) < .12: x = q; continue
            G.grid(m, lambda i, j: (lambda a, c: (a, c, h(a, c if c > -15 else CURB_Y) + b + (.0 if c > -15 else .02 * (FAR_Y - c)) + (dz[0] * (1 - i) + dz[1] * i) * (1 - j) + (dz[2] * (1 - i) + dz[3] * i) * j))(x + .006 + (q - x - .012) * i, ya + (yb - ya) * j), 2, 2, lambda i, j: (x * 1.37 + (q - x) * i, j * 1.45)); x = q
    walk(-70, Y.X0, WALK1, WALK0); walk(Y.X1, 72, WALK1, WALK0); walk(-70, 72, FW1, FW0)
    def curb(x0, x1, y, drives):
        x = x0
        while x < x1:
            l = rnd.uniform(1.5, 2.5); q = min(x1, x + l); c = (x + q) / 2
            if not any(abs(c - d) < 1.6 for d in drives) and kerb(c, y) > .25: S.box("granite", (c, y + rnd.uniform(-.012, .012), h(c, CURB_Y) - .15 + rnd.uniform(-.012, .008)), (q - x - .012, .14, .34), rot("y", -(h(q, CURB_Y) - h(x, CURB_Y)) / (q - x)), .9, .014)
            x = q
    curb(-70, Y.X0, CURB_Y - .07, dn); curb(Y.X1, 72, CURB_Y - .07, dn); curb(-70, 72, FAR_Y + .07, df)
    for e, sg in ((CURB_Y, 1), (FAR_Y, -1)):                # the gutter runs on under the curb, so a dropped curb is never a hole
        pr = [(-.24, -.155), (-.1, -.14), (.0, -.09), (.14, .0)]; S.grid("drive", lambda i, j: (lambda x, q: (x, e + sg * q[0], h(x, CURB_Y) + q[1]))(-70 + 142 * i, pr[round(j * 3)]), 190, 3, lambda i, j: (142 * i, j * .45), flip=sg < 0); cull(S, 570, .3, sg * .4)
    S.grid("drive", lambda i, j: (lambda x, y: (x, y, h(x, CURB_Y) - .42))(-60 + 120 * i, -24 + 26 * j), 60, 8, lambda i, j: (120 * i, 26 * j))
    for d, w, a, b in DRIVES:                              # drives and their aprons
        far = b < -15; ny = round((b - a) / .6); G.grid("drive", lambda i, j: (lambda x, y: (x, y, float(ground(x, y)) + .03 + .004 * math.sin(y * 3 + x)))(d - w / 2 + w * i, a + (b - a) * j), 5, ny, lambda i, j: (d + w * i, a + (b - a) * j))
        y0, y1 = (CURB_Y - .2, WALK1) if not far else (FW0, FAR_Y + .2); e = CURB_Y if not far else FAR_Y
        G.grid("drive", lambda i, j: (lambda x, y: (x, y, h(x, CURB_Y) - .12 * (1 - min(1, abs(y - e) / .9)) + .02 + (.02 * (FAR_Y - y) if far and y < FAR_Y else 0)))(d - w / 2 + w * i, y0 + (y1 - y0) * j), 5, 4, lambda i, j: (d + w * i, y0 + (y1 - y0) * j))
    for a, b, c, d in LOTS: G.grid("drive", lambda i, j: (lambda x, y: (x, y, float(ground(x, y)) + .036))(a + (b - a) * i, c + (d - c) * j), round((b - a) / .8), round((d - c) / .8), lambda i, j: (a + (b - a) * i, c + (d - c) * j))
    for p, (x, y, z, t, m, px, py, w) in zip(PLACE, hz):      # front paths, down to whichever sidewalk the house faces
        if p[0] == "G" or p[2] > 50: continue
        f = round(t / (math.pi / 2)); k0 = road_x(0, py); L = {0: py + .1 - WALK0, 2: -FW1 * -1 - (-py) if False else abs(py) * 0 + (FW1 - py) * -1 if False else 0}.get(f, 0)
        if f == 0: a, b = (px, py + .1), (px, WALK0)
        elif f == 2: a, b = (px, py - .1), (px, FW1)
        elif f == -1: a, b = (px + .1, py), (k0 + ROADS[0][1] + 2.65, py)
        else: a, b = (px - .1, py), (k0 - ROADS[0][1] - 2.65, py)
        L = math.dist(a, b); n = max(1, round(L / .95)); w = min(w, 1.5)
        for k in range(n): q = [(k + .5) / n]; cx, cy = a[0] + (b[0] - a[0]) * q[0], a[1] + (b[1] - a[1]) * q[0]; sz = (w, L / n - .015, .1) if f in (0, 2) else (L / n - .015, w, .1); G.box("walk", (cx, cy, float(ground(cx, cy)) - .02 + rnd.uniform(-.004, .01)), sz, rot("x", rnd.uniform(-.01, .01)), .7, .01, "z-")
    # stockade fences between back yards, a picket fence or two in front
    def boards(xa, ya, xb, yb, hgt, m, w=.135, gap=.006, point=False):
        L = math.hypot(xb - xa, yb - ya); n = int(L / (w + gap)); yaw = rot("z", math.atan2(yb - ya, xb - xa)); u = A(((xb - xa) / L, (yb - ya) / L))
        for i in range(n):
            c = A((xa, ya)) + u * (i + .5) * (w + gap); gz = float(ground(*c)); hh = hgt + rnd.uniform(-.02, .02); FN.box(m, (*c, gz + hh / 2 + .04), (w, .018, hh), yaw @ rot("y", rnd.uniform(-.012, .012)), None if hgt < 1.2 else 1.0, skip="z-")
            if point: FN.box(m, (*c, gz + hh + .04), (w * .5, .018, .05), yaw, None, skip="z-")
        for i in range(int(L / 2.4) + 1): c = A((xa, ya)) + u * min(L, i * 2.4); gz = float(ground(*c)); FN.box(m, (*c, gz + hgt / 2), (.1, .1, hgt + .12), yaw, 1.0)
        for i in range(int(L / 2.4)):
            for f in (.2, .8): p, q = A((xa, ya)) + u * i * 2.4, A((xa, ya)) + u * (i + 1) * 2.4; FN.beam(m, (*p, float(ground(*p)) + hgt * f), (*q, float(ground(*q)) + hgt * f), .05, .08, seg=None)
    boards(-11.75, -3.6, -11.75, 10.4, 1.75, "pole", .145); boards(-11.75, 10.4, -15.2, 10.4, 1.75, "pole", .145); boards(-14.6, 10.6, -14.6, 29.6, 1.8, "pole", .145); boards(-14.6, 29.6, 12.4, 29.6, 1.8, "pole", .145)       # round our own lot, as the aerial has it
    boards(12.45, 14.6, 12.45, 29.6, 1.7, "hb_trim", .145); boards(25.75, .5, 25.75, 29.9, 1.7, "hb_trim", .145); boards(43.0, 6, 43.0, 29.6, 1.8, "pole", .145); boards(25.75, 29.9, 58, 29.9, 1.8, "pole", .145); boards(-8.8, -40, -8.8, -24.2, 1.7, "pole", .145)
    for a, b in ((27.3, 30.6), (32.4, 38.4)): boards(a, -8.1, b, -8.1, .85, "hb_trim", .07, .06, True)
    # poles, crossarms, transformer, lamps on arms, sagging wires
    for i, (x, _) in enumerate(POLES):
        g = float(ground(x, PY)); U.tube("pole", [(x, PY, g - .3), (x, PY, g + 5), (x + .05, PY, g + 9.6)], .15, 14, [.16, .14, .11]); U.box("pole", (x + .05, PY, g + 9.1), (.1, 2.1, .1), None, .5); [U.lathe("iron", (x + .05, PY + o, g + 9.15), [(.02, 0), (.045, .03), (.045, .07), (.03, .1), (.04, .13), (.001, .15)], 12) for o in (-.95, -.5, .5, .95)]
        if i in (1, 3): U.lathe("steel", (x + .05, PY + .28, g + 7.6), [(.001, 0), (.2, .0), (.2, .8), (.001, .84)], 20)
        z = g + 7.1
        if _: U.tube("steel", [(x, PY - .1, z - .5), (x, PY - .6, z - .1), (x, PY - 1.4, z + .15), (x, PY - 2.1, z + .2)], .028, 8); U.box("steel", (x, PY - 2.35, z + .2), (.24, .62, .12), None, None, .03); U.box("led_warm", (x, PY - 2.4, z + .135), (.17, .4, .02), None, None); LAMPS.append((x, PY - 2.4, z + .05))
        for k in range(5): U.box("steel", (x + .16 * (1 if k % 2 else -1), PY, g + 2.6 + k * .4), (.14, .02, .02), None, None)
    for x, y in ((-32.5, -19.0), (45.8, -19.2)):            # the lamps across the road stand on their own steel poles
        g = float(ground(x, y)); U.lathe("steel", (x, y, g), [(.16, 0), (.16, .25), (.1, .4), (.085, 3), (.065, 7)], 14); U.tube("steel", [(x, y, g + 6.9), (x, y + .5, g + 7.2), (x, y + 1.6, g + 7.3)], .03, 8); U.box("steel", (x, y + 1.85, g + 7.3), (.24, .62, .12), None, None, .03); U.box("led_warm", (x, y + 1.9, g + 7.235), (.17, .4, .02), None, None); LAMPS.append((x, y + 1.9, g + 7.15))
    xs = [-88] + [x for x, _ in POLES] + [86]
    for o, zz, sg, r in ((-.95, 9.3, .5, .008), (-.5, 9.3, .55, .008), (.5, 9.3, .5, .008), (.95, 9.3, .6, .008), (0, 7.8, .5, .02), (0, 6.6, .65, .028), (0, 6.3, .55, .016)):
        for xa, xb in zip(xs[:-1], xs[1:]): za, zb = float(ground(xa, PY)) + zz, float(ground(xb, PY)) + zz; U.tube("wire", [(xa + (xb - xa) * t, PY + o, za + (zb - za) * t - 4 * sg * t * (1 - t)) for t in np.linspace(0, 1, 13)], r, 4)
    def drop(px, tx, ty, tz): a = A((px, PY, float(ground(px, PY)) + 7.2)); b = A((tx, ty, tz)); U.tube("wire", [tuple(a + (b - a) * t - A((0, 0, 4 * .35 * t * (1 - t)))) for t in np.linspace(0, 1, 10)], .012, 4)
    drop(-17.5, -6.5, -.05, 6.7)
    for px, k in ((-17.5, 4), (15.5, 0), (48.5, 2), (15.5, 12), (15.5, 13), (-36.5, 14), (-36.5, 4)): x, y, z, *q = hz[k]; drop(px, x + (1.5 if k in (12, 13) else 0 if px > 0 else 3 if k == 4 else 0), (y - .3 if k < 3 else y + .4 if k > 9 else -2.4), z + 6.3)
    # small things: hydrant, manholes, drains, bins
    x, y = 27.6, -10.3; g = float(ground(x, y)); U.lathe("hb_door", (x, y, g), [(.15, 0), (.15, .05), (.1, .07), (.1, .5), (.13, .52), (.13, .56), (.11, .62), (.06, .7), (.03, .71), (.03, .76), (.001, .77)], 16)
    for s in (-1, 1): U.lathe("hb_door", (x + s * .09, y, g + .38), [(.055, 0), (.055, .07), (.03, .08), (.03, .1), (.001, .1)], 10, rot("y", s * math.pi / 2))
    U.lathe("hb_door", (x, y - .09, g + .36), [(.075, 0), (.075, .08), (.035, .09), (.035, .12), (.001, .12)], 12, rot("x", math.pi / 2))
    for x, y in ((-24.5, -13.2), (8.4, -16.0), (24.0, -13.0), (-45.6, -14.4)): g = float(ground(x, y)); S.lathe("lead", (x, y, g - .004), [(.36, 0), (.35, .014), (.3, .012), (.001, .014)], 28)
    for x, y, m, w, a in ((-24.6, -10.35, "plastic_black", .62, .1), (-23.7, -10.35, "plastic_green", .46, -.2), (29.4, -10.35, "plastic_black", .62, -.1), (9.4, -19.1, "plastic_black", .62, math.pi + .1), (10.3, -19.1, "plastic_green", .46, math.pi - .15), (-17.4, -19.1, "plastic_black", .62, math.pi)): Y.bin_(U, x, y, w, w * 1.2, 1.04 if w > .5 else .78, m, a)
    for t in TREES: tree(TR, *t)
    # leaves in gutters, along walks and round the trees; grass where you'd notice it
    n = 0; tr = [t for t in TREES if abs(t[0]) < 48 and -34 < t[1] < 30]
    while n < 5200:
        z = R2.random(); far = R2.random() < .5; x = R2.uniform(-46, 46)
        if z < .34: y = (CURB_Y - .16 - abs(R2.normal(0, .3))) if not far else FAR_Y + .16 + abs(R2.normal(0, .3))
        elif z < .52: y = R2.uniform(-10.8, -8.4) if not far else R2.uniform(-21.1, -18.5)
        elif z < .74: y = R2.uniform(-8.3, -4) if not far else R2.uniform(-25.5, -21.2)
        elif z < .94: t = tr[R2.integers(len(tr))]; d = abs(R2.normal(0, 2.4)); a = R2.uniform(0, 6.283); x, y = t[0] + d * math.cos(a), t[1] + d * math.sin(a)
        else: y = R2.uniform(-18, -11)
        if Y.X0 - .1 < x < Y.X1 + .1 and y > Y.Y0: continue
        if (y > -3.8 and y < 13) or (y < -23.8 and x < 21): continue
        g = float(ground(x, y)) + (.03 if (WALK1 < y < WALK0 or FW1 < y < FW0) else .012) + abs(R2.normal(0, .008)); leaf(LV, "leaf_ground", A((x, y, g)), (R2.normal(0, .22), R2.normal(0, .22), 1), R2.uniform(.07, .14), R2.random() < .62); n += 1
    for k in range(2600):
        far = R2.random() < .45; x = R2.uniform(-40, 40); y = R2.uniform(-8.2, -4) if not far else R2.uniform(-25.3, -21.3)
        if (Y.X0 < x < Y.X1 and not far) or any(abs(x - d) < 1.6 for d in (df if far else dn)) or any(math.hypot(x - q[5], 0) < 1.1 and abs(q[6] - y) < 7 for q in hz) or kerb(x, y) < .4: continue
        a = R2.uniform(0, 3.14); W, H = R2.uniform(.16, .3), R2.uniform(.05, .12); c, s = math.cos(a) * W, math.sin(a) * W; g = float(ground(x, y)) - .008; l = R2.normal(0, .02, 2); GR.face("grass", [(x - c, y - s, g), (x + c, y + s, g), (x + c + l[0], y + s + l[1], g + H), (x - c + l[0], y - s + l[1], g + H)], [(0, .0), (1, .0), (1, .98), (0, .98)])
    return [G, S, LV, GR, TR, FN, U]


if __name__ == "__main__":
    import time; t = time.time(); n = 0
    for p in build(): k = sum(len(f) - 2 for f in p.F); n += k; print(p.name, k)
    print(n, time.time() - t, LAMPS); [print(p[0], p[5], [round(float(v), 2) for v in spot(p)]) for p in PLACE]
