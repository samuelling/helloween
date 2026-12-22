"""The house, all four sides. The front follows the photos; sides, back and roof are invented to match its period."""
from geo import *
HX0, HX1, HD = -6.6, 6.6, 10.0
PORCH_Z, PX0, PX1, PY = 1.1, -6.6, 7.4, -2.7
EAVE, PITCH = 7.15, math.radians(38)
G0 = 7.48                                     # height where the roof plane crosses the front wall
COLS = [-6.4, -1.4, 1.5, 4.1, 7.2]; SX0, SX1 = -.3, 4.1
RISE, TREAD, NT = .22, .30, 4
LAP = .112
BASE = .92
EX0, EX1, HE = -3.0, 5.6, 14.4                 # the wing on the back: the aerial shows it, no photo does
ridge = lambda: G0 + (HD / 2) * math.tan(PITCH)


# ---------------------------------------------------------------- siding
def siding(P, face, u0, u1, v0, v1, holes=(), clip=None, mat="siding", lap=LAP, seg=.42):
    """Real clapboards: each course tilts out over the one below; holes and gables cut the boards."""
    n = math.ceil((v1 - v0) / lap); T0, T1 = .019, .003
    for r in range(n):
        a, b = v0 + r * lap, min(v1, v0 + (r + 1) * lap)
        cuts = sorted({a, b, *[q for h in holes for q in h[2:] if a < q < b]})
        for va, vb in zip(cuts[:-1], cuts[1:]):
            m = (va + vb) / 2; L0, R0 = (u0, u1) if clip is None else clip(va); L1, R1 = (u0, u1) if clip is None else clip(vb)
            if R0 - L0 < .02: continue
            iv = [(L0, R0, L1, R1)]
            for h in holes:
                if h[2] < m < h[3]:
                    nx = []
                    for (l0, r0, l1, r1) in iv:
                        if h[1] <= l0 or h[0] >= r0: nx.append((l0, r0, l1, r1)); continue
                        if h[0] > l0: nx.append((l0, h[0], l1, h[0]))
                        if h[1] < r0: nx.append((h[1], r0, h[1], r1))
                    iv = nx
            over = .014 if (vb == b and b < v1 - 1e-6 and clip is None) else 0      # tuck each board's top edge behind the next: no hairline gaps
            da, db = (T0 + (T1 - T0) * (q - a) / lap for q in (va, vb)); db -= over * .25; vb += over
            random.seed(r * 131 + int(u0 * 10)); jo = random.uniform(0, 3.2)
            for (l0, r0, l1, r1) in iv:
                # butt joints every few metres: the grain changes from board to board
                js = [l0] + [j for j in np.arange(u0 + jo, r0, 3.4) if l0 + .15 < j < r0 - .15] + [r0]; W = r0 - l0
                for ja, jb in zip(js[:-1], js[1:]):
                    ta, tb = (ja - l0) / W, (jb - l0) / W; ua, ub = l1 + (r1 - l1) * ta, l1 + (r1 - l1) * tb; off = (random.random() * 7, r * .37 % 5)
                    P.quad(mat, face.p(ja, va, da), face.p(jb, va, da), face.p(ub, vb, db), face.p(ua, vb, db), None if jb - ja < seg else None, off) if jb - ja < seg else \
                        P.grid(mat, lambda s, t: (1 - t) * face.p(ja + (jb - ja) * s, va, da) + t * face.p(ua + (ub - ua) * s, vb, db), math.ceil((jb - ja) / seg), 1, lambda s, t: (off[0] + (jb - ja) * s, off[1] + (vb - va) * t))
                if va == a and r: P.grid(mat, lambda s, t: face.p(l0 + W * s, va, .003 + (da - .003) * t), max(1, math.ceil(W / seg)), 1, lambda s, t: (W * s, 4 + t * .012))


# ---------------------------------------------------------------- windows
CAS = .115
def window(P, G, R, f, cu, cz, w, h, lites=(2, 1), casing="casing", room=None, cap=True, sill=True, flat=False):
    """Double-hung window: casing, jambs, two offset sashes, muntins, sill, and panes that each sit a hair out of true."""
    a0, a1, b0, b1 = cu - w / 2, cu + w / 2, cz - h / 2, cz + h / 2
    f.box(P, casing, a0 - CAS, a0, b0 - .02, b1, 0, .034, .5, .004); f.box(P, casing, a1, a1 + CAS, b0 - .02, b1, 0, .034, .5, .004)
    f.box(P, casing, a0 - CAS, a1 + CAS, b1, b1 + CAS, 0, .034, .5, .004)
    if cap:
        P.sweep(casing, [(0, .0), (.045, .0), (.05, .008), (.062, .02), (.075, .034), (.075, .046), (0, .056)], f.p(a0 - CAS - .02, b1 + CAS), f.p(a1 + CAS + .02, b1 + CAS), f.n, seg=.5)
    if sill:
        P.sweep(casing, [(-.09, .035), (.075, .012), (.078, -.02), (.0, -.03)], f.p(a0 - CAS - .03, b0 - .015), f.p(a1 + CAS + .03, b0 - .015), f.n, seg=.5)
    D = -.13                                                             # jamb depth
    for (p, q) in (((a0, b0), (a0, b1)), ((a1, b1), (a1, b0)), ((a0, b1), (a1, b1)), ((a1, b0), (a0, b0))):
        P.quad("trim", f.p(*p, 0), f.p(*q, 0), f.p(*q, D), f.p(*p, D), .5)
    mz = cz + .01; st, rl = .044, .05
    for (z0, z1, d, nl) in ((mz - .018, b1, -.03, lites[0]), (b0, mz + .018, -.066, lites[1])):     # upper sash outside, lower inside
        t = .032
        for (x0, x1, y0, y1) in ((a0, a0 + st, z0, z1), (a1 - st, a1, z0, z1), (a0 + st, a1 - st, z1 - rl * .8, z1), (a0 + st, a1 - st, z0, z0 + (rl * 1.4 if z0 == b0 else rl * .7))):
            f.box(P, "trim", x0, x1, y0, y1, d - t, d, None, .003)
        ga0, ga1, gb0, gb1 = a0 + st, a1 - st, z0 + (rl * 1.4 if z0 == b0 else rl * .7), z1 - rl * .8; cols, rows = nl if isinstance(nl, tuple) else (nl, 1)
        for i in range(1, cols): x = ga0 + (ga1 - ga0) * i / cols; f.box(P, "trim", x - .011, x + .011, gb0, gb1, d - t * .8, d - .002, None, .003)
        for j in range(1, rows): z = gb0 + (gb1 - gb0) * j / rows; f.box(P, "trim", ga0, ga1, z - .011, z + .011, d - t * .8, d - .002, None, .003)
        for i in range(cols):
            for j in range(rows):
                x0, x1 = ga0 + (ga1 - ga0) * i / cols, ga0 + (ga1 - ga0) * (i + 1) / cols; y0, y1 = gb0 + (gb1 - gb0) * j / rows, gb0 + (gb1 - gb0) * (j + 1) / rows; tx, ty = rnd.gauss(0, .005), rnd.gauss(0, .005); dd = d - t / 2
                G.quad("glass", *(f.p(x, y, dd + (x - (x0 + x1) / 2) * tx * 2 + (y - (y0 + y1) / 2) * ty * 2) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))), None, (rnd.random() * 3, rnd.random() * 3))
    if room: room_box(R, f, a0, a1, b0, b1, **room)
    return (a0 - CAS + .01, a1 + CAS - .01, b0 - .03, b1 + CAS - .01)


def room_box(R, f, a0, a1, b0, b1, lamp=None, shade=0.0, curtain=False, depth=2.6, pad=.9, floor=None, ceil=None, wall="room_wall", shade_mat="shade", dark=False):
    """Shallow placeholder behind the glass. The real interior (splat scan) replaces every Room_* object."""
    u0, u1 = a0 - pad, a1 + pad; v0 = b0 - .75 if floor is None else floor; v1 = b1 + .35 if ceil is None else ceil; d0, d1 = -.16, -.16 - depth; q = lambda *a: R.quad(*a, .4)
    q(wall, f.p(u0, v0, d1), f.p(u1, v0, d1), f.p(u1, v1, d1), f.p(u0, v1, d1)); q(wall, f.p(u0, v0, d0), f.p(u0, v0, d1), f.p(u0, v1, d1), f.p(u0, v1, d0)); q(wall, f.p(u1, v0, d1), f.p(u1, v0, d0), f.p(u1, v1, d0), f.p(u1, v1, d1))
    q("room_floor", f.p(u0, v0, d0), f.p(u1, v0, d0), f.p(u1, v0, d1), f.p(u0, v0, d1)); q("room_ceil", f.p(u0, v1, d1), f.p(u1, v1, d1), f.p(u1, v1, d0), f.p(u0, v1, d0))
    # wall around the opening, seen from inside; blocks light leaks
    for (x0, x1, y0, y1) in ((u0, a0, v0, v1), (a1, u1, v0, v1), (a0, a1, v0, b0), (a0, a1, b1, v1)): q(wall, f.p(x1, y0, d0), f.p(x0, y0, d0), f.p(x0, y1, d0), f.p(x1, y1, d0))
    if lamp:
        c = f.p((a0 + a1) / 2 + lamp[0], v1 - .13, d0 - lamp[1]); R.lathe("lamp", c, [(.001, -.11), (.08, -.1), (.13, -.06), (.15, 0), (.13, .05), (.1, .07)], 20); R.lathe("brass", c + A((0, 0, .06)), [(.06, 0), (.11, .02), (.11, .05), (.02, .07)], 16)
    if shade:                                                         # roller shade pulled partway down
        zb = b1 - (b1 - b0) * shade; R.grid(shade_mat, lambda i, j: f.p(a0 + .01 + (a1 - a0 - .02) * i, zb + (b1 - zb) * j, d0 + .05 + .004 * math.sin(j * 3)), 3, 4, lambda i, j: (i * (a1 - a0), j * (b1 - zb))); f.box(R, "trim", a0 + .01, a1 - .01, zb - .02, zb + .005, d0 + .045, d0 + .058, None)
    if curtain:
        for s in (-1, 1):
            W = (a1 - a0) * (.34 if curtain is True else curtain); e = a0 if s < 0 else a1
            def c(i, j, s=s, W=W, e=e): sq = .55 + .45 * (1 - min(1, j * 1.15)) ** 2 if j < .5 else .75; x = e - s * W * (i ** 1.0) * (1 - .25 * math.exp(-((j - .42) / .2) ** 2)); return f.p(x + s * .02, b0 - .2 + (b1 - b0 + .3) * j, d0 - .03 + .028 * math.sin(i * 26 + j * 1.5))
            R.grid("curtain", c, 34, 10, lambda i, j: (i * W * 1.6, j * (b1 - b0)))


def shutter(P, f, u0, u1, v0, v1, mat="shutter", d=.012):
    """Louvred shutter: stiles, rails, and every slat."""
    st = .05; t = .032; vm = v0 + (v1 - v0) * .45
    for (a, b, c, e) in ((u0, u0 + st, v0, v1), (u1 - st, u1, v0, v1), (u0 + st, u1 - st, v0, v0 + .085), (u0 + st, u1 - st, v1 - .06, v1), (u0 + st, u1 - st, vm - .035, vm + .035)): f.box(P, mat, a, b, c, e, d, d + t, .6, .004)
    for lo, hi in ((v0 + .085, vm - .035), (vm + .035, v1 - .06)):
        n = round((hi - lo) / .042)
        for i in range(n):
            z = lo + (hi - lo) * (i + .5) / n; P.quad(mat, f.p(u0 + st, z - .024, d + t - .004), f.p(u1 - st, z - .024, d + t - .004), f.p(u1 - st, z + .02, d + .003), f.p(u0 + st, z + .02, d + .003), .6); P.quad(mat, f.p(u1 - st, z - .024, d + t - .004), f.p(u0 + st, z - .024, d + t - .004), f.p(u0 + st, z - .03, d + t - .012), f.p(u1 - st, z - .03, d + t - .012), .6)
    s = f.p(u0 + (.02 if u0 < u1 else 0), vm, d + t)


def corner_board(P, x, y, z0, z1, sx, sy, w=.13):
    P.box("trim", (x + sx * .022 - sx * w / 2 + 0, y + sy * .016, (z0 + z1) / 2), (w, .032, z1 - z0), None, .5, .004); P.box("trim", (x + sx * .016, y + sy * .0 - sy * w / 2, (z0 + z1) / 2), (.032, w, z1 - z0), None, .5, .004)


CROWN = [(0, 0), (.02, 0), (.026, .012), (.05, .03), (.066, .055), (.085, .085), (.12, .1), (.125, .112), (.14, .114), (.14, .135), (0, .135)]
def gutter(P, a, b, out):
    P.sweep("gutter", [(0, .1), (0, 0), (.075, 0), (.098, .045), (.105, .1), (.098, .1), (.09, .05), (.07, .01), (.008, .01)], a, b, out, seg=.6)
def downspout(P, x, y, z0, z1, off, dir_out=(0, -1)):
    ox, oy = dir_out; pts = [(x + ox * off, y + oy * off, z1), (x + ox * off, y + oy * off, z1 - .12), (x + ox * .06, y + oy * .06, z1 - .55), (x + ox * .06, y + oy * .06, z0 + .25), (x + ox * .1, y + oy * .1, z0 + .1), (x + ox * .42, y + oy * .42, z0 + .04)]
    P.tube("gutter", pts, .038, 10)


def shingles(P, a, b, c, d, seg=.6, wob=.006):
    """Roof plane a-b (eave) to d-c (ridge) with a gentle sag and a real thickness at the edges."""
    a, b, c, d = map(A, (a, b, c, d)); n = np.cross(b - a, d - a); n = n / np.linalg.norm(n); L, H = np.linalg.norm(b - a), np.linalg.norm(d - a); nu, nv = math.ceil(L / seg), math.ceil(H / seg)
    def f(i, j): p = (a * (1 - i) + b * i) * (1 - j) + (d * (1 - i) + c * i) * j; return p + n * (.03 + wob * math.sin(i * L * 1.7 + j * 3) * math.sin(j * H * 1.1) - .03 * math.sin(math.pi * i) * math.sin(math.pi * j))
    P.grid("shingle", f, nu, nv, lambda i, j: (i * L, j * H))
    for p, q in ((a, b), (b, c), (c, d), (d, a)): P.quad("shingle_edge", p - n * .012, q - n * .012, q + n * .03, p + n * .03, .6)


# ================================================================ assemble
def build():
    out = {}
    W, T, G, R, RF, SH = (Part(n) for n in ("House_Walls", "House_Trim", "House_Glass", "Room_Placeholder", "Roof", "Shutters"))
    front = Face((0, 0, 0), (1, 0, 0), (0, -1, 0)); back = Face((0, HD, 0), (-1, 0, 0), (0, 1, 0)); wing = Face((0, HE, 0), (-1, 0, 0), (0, 1, 0)); wl = Face((EX0, 0, 0), (0, -1, 0), (-1, 0, 0)); wr = Face((EX1, 0, 0), (0, 1, 0), (1, 0, 0)); left = Face((HX0, 0, 0), (0, -1, 0), (-1, 0, 0)); right = Face((HX1, 0, 0), (0, 1, 0), (1, 0, 0))
    GABLE = lambda f0, f1: (lambda v: (f0, f1) if v <= G0 else (f0 + (v - G0) / math.tan(PITCH), f1 - (v - G0) / math.tan(PITCH)))

    # ---- front, second floor (2-over-1 sashes, dark casings, red shutters: IMG_9899)
    H = []
    for x, rm in ((-3.6, dict(lamp=(-.1, 1.1), shade=0)), (-.4, dict(lamp=(-.2, 1.0), wall="room_red")), (1.4, dict(shade=.42, dark=True, wall="room_dark")), (4.4, dict(shade=.55, lamp=(.3, 1.6)))):
        H.append(window(T, G, R, front, x, 5.6, .92, 1.62, (2, 1), room={**rm, "pad": .42}))
        for s in (-1, 1):
            if (x == -.4 and s > 0): u = (x + .46 + CAS + .015, x + .46 + CAS + .015 + .33)
            elif (x == 1.4 and s < 0): u = (x - .46 - CAS - .015 - .33, x - .46 - CAS - .015)
            else: u = (x + s * (.46 + CAS + .015), x + s * (.46 + CAS + .015 + .47))
            shutter(SH, front, min(u), max(u), 5.6 - .86, 5.6 + .9)
    # ---- first floor: two canted bays, two doors
    for bx, (fw, sw), rm in ((( -5.55, -4.75, -2.45, -1.65), (1.2, .52), dict(lamp=(.25, 1.2), curtain=.16)), ((3.02, 3.75, 5.75, 6.48), (1.0, .46), dict(lamp=(-.5, 1.6), shade=.34))):
        x0, x1, x2, x3 = bx; y = -.65; H.append((x0, x3, PORCH_Z, 3.72)); zt = 3.72
        f = Face((x1, y, 0), (1, 0, 0), (0, -1, 0)); L = x2 - x1; hh = [window(T, G, R, f, L / 2, 2.55, fw, 2.15, (1, 1))]
        siding(W, f, 0, L, PORCH_Z, zt, hh)
        for s in (-1, 1): e = L / 2 + s * (fw / 2 + CAS + .01); shutter(SH, f, min(e, e + s * (sw - .1)), max(e, e + s * (sw - .1)), 2.55 - 1.12, 2.55 + 1.15)
        for (p, q) in (((x0, 0), (x1, y)), ((x2, y), (x3, 0))):
            u = A((q[0] - p[0], q[1] - p[1], 0)); n = A((u[1], -u[0], 0)); fc = Face((*p, 0), u, n); l = np.linalg.norm(u); hw = [window(T, G, R, fc, l / 2, 2.55, .52, 2.0, (1, 1))]; siding(W, fc, 0, l, PORCH_Z, zt, hw)
        for cx in (x1, x2): T.box("trim", (cx, y - .012, (PORCH_Z + zt) / 2), (.07, .05, zt - PORCH_Z), None, .5, .006)
        # one shared room behind the bay
        yb = 2.6; m = "room_wall"; pts = [(x0 + .12, .05), (x1 + .06, y + .17), (x2 - .06, y + .17), (x3 - .12, .05), (x3 - .12, yb), (x0 + .12, yb)]; z0, z1 = PORCH_Z - .02, 3.7
        for i in (3, 4, 5): (ax, ay), (cx, cy) = pts[i], pts[(i + 1) % 6]; R.quad(m, (ax, ay, z0), (cx, cy, z0), (cx, cy, z1), (ax, ay, z1), .4)
        R.face("room_floor", [(p[0], p[1], z0) for p in pts], pts); R.face("room_ceil", [(p[0], p[1], z1) for p in pts[::-1]], pts[::-1])
        fr = f; lx, ly = rm["lamp"]; c = A(((x1 + x2) / 2 + lx, y + .5 + ly, 2.05 if x0 < 0 else z1 - .15))
        if x0 < 0:                                                    # table lamp in the left bay, as in the photo
            R.lathe("lamp", c, [(.1, .1), (.17, -.1)], 24); R.lathe("brass", c - A((0, 0, .1)), [(.012, 0), (.012, -.12), (.07, -.2), (.08, -.32), (.04, -.4), (.09, -.42), (.09, -.44)][::-1], 16); R.box("walnut", c + A((0, .02, -.56)), (1.0, .5, .04), None, .3, .004); [R.box("walnut", c + A((sx * .45, .02 + sy * .2, -.8)), (.05, .05, .46), None, None) for sx in (-1, 1) for sy in (-1, 1)]
            for i, (px, w, h) in enumerate(((-.8, .5, .62), (.75, .42, .34))): R.box("walnut", ((x1 + x2) / 2 + px, yb - .015, 2.55), (w, .03, h), None, None, .004); R.box("art", ((x1 + x2) / 2 + px, yb - .032, 2.55), (w - .1, .006, h - .1), None, None)
        else: R.lathe("lamp", c, [(.001, -.11), (.08, -.1), (.13, -.06), (.15, 0), (.13, .05), (.1, .07)], 20); R.lathe("brass", c + A((0, 0, .06)), [(.06, 0), (.11, .02), (.11, .05), (.02, .07)], 16)
        a0, a1, b1 = L / 2 - fw / 2, L / 2 + fw / 2, 2.55 + 1.075
        if rm.get("shade"): zb = b1 - 2.15 * rm["shade"]; R.quad("shade", f.p(a0, zb, -.115), f.p(a1, zb, -.115), f.p(a1, b1, -.115), f.p(a0, b1, -.115), .3); f.box(R, "trim", a0, a1, zb - .02, zb + .004, -.12, -.108, None)
        if rm.get("curtain"):
            for s in (-1, 1): e = a0 if s < 0 else a1; R.grid("curtain", lambda i, j, s=s, e=e: f.p(e - s * .3 * i * (1 - .35 * math.exp(-((j - .4) / .18) ** 2)), 1.35 + 2.3 * j, -.16 + .025 * math.sin(i * 24 + j)), 30, 12, lambda i, j: (i * .5, j * 2.3))
    # doors: honey-wood nine-light (left), dark single-light (right), both in wide dark casings (IMG_0137)
    DR = Part("Front_Doors")
    for cx, wood, lites in ((.75, "honey", (3, 4)), (2.3, "walnut", (1, 1))):
        w, h, z0 = .92, 2.12, PORCH_Z; a0, a1, z1 = cx - w / 2, cx + w / 2, z0 + h; H.append((a0 - .15, a1 + .15, z0, z1 + .16))
        front.box(T, "casing", a0 - .17, a0 - .045, z0, z1 + .16, 0, .036, .5, .005); front.box(T, "casing", a1 + .045, a1 + .17, z0, z1 + .16, 0, .036, .5, .005); front.box(T, "casing", a0 - .045, a1 + .045, z1 + .045, z1 + .16, 0, .036, .5, .005)
        T.sweep("casing", [(0, 0), (.05, 0), (.07, .02), (.08, .04), (0, .05)], front.p(a0 - .19, z1 + .16), front.p(a1 + .19, z1 + .16), front.n)
        for x in (a0 - .0225, a1 + .0225): front.box(DR, wood, x - .0225, x + .0225, z0, z1 + .045, -.1, .02, .5, .003)
        front.box(DR, wood, a0, a1, z1, z1 + .045, -.1, .02, .5, .003); front.box(T, "granite" if False else "casing", a0 - .02, a1 + .02, z0, z0 + .025, -.1, .05, None, .004)
        st, gz0 = .125, z0 + (.62 if lites[1] > 1 else .5); D0, D1 = -.07, -.028
        for (x0, x1, y0, y1) in ((a0, a0 + st, z0 + .03, z1), (a1 - st, a1, z0 + .03, z1), (a0 + st, a1 - st, z0 + .03, z0 + .24), (a0 + st, a1 - st, z1 - .13, z1), (a0 + st, a1 - st, gz0 - .12, gz0)): front.box(DR, wood, x0, x1, y0, y1, D0, D1, .5, .004)
        front.box(DR, wood, a0 + st, a1 - st, z0 + .24, gz0 - .12, D0 + .008, D1 - .02, .4); front.box(DR, wood, a0 + st + .05, a1 - st - .05, z0 + .28, gz0 - .16, D0 + .01, D1 - .008, .4, .01)
        gx0, gx1, gy0, gy1 = a0 + st, a1 - st, gz0, z1 - .13; c, r = lites
        for i in range(1, c): x = gx0 + (gx1 - gx0) * i / c; front.box(DR, wood, x - .012, x + .012, gy0, gy1, D0 + .004, D1 - .004, None, .004)
        for j in range(1, r): y = gy0 + (gy1 - gy0) * j / r; front.box(DR, wood, gx0, gx1, y - .012, y + .012, D0 + .004, D1 - .004, None, .004)
        for i in range(c):
            for j in range(r):
                x0, x1, y0, y1 = gx0 + (gx1 - gx0) * i / c, gx0 + (gx1 - gx0) * (i + 1) / c, gy0 + (gy1 - gy0) * j / r, gy0 + (gy1 - gy0) * (j + 1) / r; t = rnd.gauss(0, .005), rnd.gauss(0, .005)
                G.quad("glass", *(front.p(x, y, -.05 + (x - x0) * t[0] + (y - y0) * t[1]) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))), None)
        k = front.p(a1 - .065, z0 + .98, D1); DR.lathe("brass", k, [(.03, 0), (.03, .004), (.012, .008), (.01, .03), (.02, .035), (.028, .05), (.026, .065), (.012, .074), (.001, .076)], 18, rot("x", math.pi / 2)); front.box(DR, "iron", a1 - .085, a1 - .045, z0 + .88, z0 + 1.06, D1, D1 + .003, None)
        for z in (.25, 1.0, 1.85): DR.lathe("iron", front.p(a0 - .004, z0 + z, D1 + .008), [(.007, -.05), (.009, -.045), (.009, .045), (.007, .05)], 8)
        room_box(R, Face((0, -.0, 0), (1, 0, 0), (0, -1, 0)), a0, a1, z0 + .02, z1, lamp=(0, 1.3), pad=.12, depth=3.0, floor=z0, ceil=3.7, curtain=False, wall="room_wall" if wood == "honey" else "room_red2")
    out_front = [(-20, -20, 0, 0)]
    siding(W, front, HX0, HX1, BASE, EAVE - .24, H)

    # ---- sides, with gables
    for f, sgn, spec in ((left, -1, [(-2.0, 2.5, .85, 1.7, dict(lamp=(.2, 1.2), curtain=True)), (-5.2, 2.5, .85, 1.7, dict(wall="room_dark", shade=.4)), (-8.2, 2.7, .7, 1.2, dict(lamp=(0, 1.2))), (-2.0, 5.6, .85, 1.62, dict(wall="room_dark", curtain=True)), (-5.2, 5.6, .85, 1.62, dict(shade=.7, lamp=(0, 1.3))), (-8.2, 5.6, .85, 1.62, dict(wall="room_dark", shade=.3)), (-5.0, 8.9, .8, 1.3, dict(lamp=(0, .8), depth=1.6, pad=.3))]),
                         (right, 1, [(2.0, 2.5, .85, 1.7, dict(wall="room_dark", shade=.5)), (5.0, 2.5, .85, 1.7, dict(lamp=(0, 1.3), curtain=True)), (8.2, 2.5, .85, 1.7, dict(wall="room_dark")), (2.0, 5.6, .85, 1.62, dict(lamp=(0, 1.3), shade=.35)), (5.0, 5.8, .6, 1.1, dict(wall="room_dark", shade=.6)), (8.2, 5.6, .85, 1.62, dict(lamp=(.2, 1.2), curtain=True)), (5.0, 8.9, .8, 1.3, dict(wall="room_dark", depth=1.6, pad=.3))])):
        hs = [window(T, G, R, f, u, z, w, h, (2, 1), room={"pad": .4, **rm}) for u, z, w, h, rm in spec]
        a, b = (-HD, 0) if sgn < 0 else (0, HD)
        siding(W, f, a, b, BASE, ridge() - .1, hs, GABLE(a, b))
        for u, z, w, h, rm in spec:
            if z > 3 and z < 8 and w > .7:
                for s in (-1, 1): e = u + s * (w / 2 + CAS + .015); shutter(SH, f, min(e, e + s * .42), max(e, e + s * .42), z - h / 2 - .04, z + h / 2 + .09)
        # rake boards + frieze + returns
        for s0, s1 in (((a - .32), (a + b) / 2), ((b + .32), (a + b) / 2)):
            z0 = G0 - .32 * math.tan(PITCH); p, q = f.p(s0, z0, 0), f.p(s1, ridge(), 0); up = np.cross(q - p, f.n); up = up / np.linalg.norm(up); up = up if up[2] > 0 else -up
            T.beam("trim", p + f.n * .02 - up * .16, q + f.n * .02 - up * .16, .035, .24, up, .5, .004); T.beam("trim", p + f.n * .27 - up * .05, q + f.n * .27 - up * .05, .032, .17, up, .5, .004)
            T.sweep("trim", [(0, 0), (.02, 0), (.05, .035), (.07, .07), (.07, .09), (0, .09)], p + f.n * .286 - up * .055, q + f.n * .286 - up * .055, f.n, up, .5)
            T.quad("trim", *( (p - up * .035, q - up * .035, q + f.n * .28 - up * .035, p + f.n * .28 - up * .035)[::1 if s0 > s1 else -1]), .5)
    # ---- back: door on a small landing, five windows
    hb, hm = [], []
    for u, z, w, h, rm in ((-4.4, 2.5, .85, 1.6, dict(wall="room_dark", shade=.4)), (-1.4, 2.65, 1.3, 1.15, dict(lamp=(0, 1.0), shade=.2)), (4.4, 2.5, .85, 1.6, dict(lamp=(0, 1.2), curtain=True)), (-4.4, 5.6, .85, 1.62, dict(lamp=(0, 1.2), shade=.5)), (-1.2, 5.75, .6, 1.1, dict(wall="room_dark", shade=.6)), (1.6, 5.6, .85, 1.62, dict(wall="room_dark", curtain=True)), (4.4, 5.6, .85, 1.62, dict(wall="room_dark", shade=.3))):
        (hm if u > 3 else hb).append(window(T, G, R, back if u > 3 else wing, u, z, w, h, (2, 1), room={"pad": .4, **rm}))
    bx = 1.7; hb.append((bx - .55, bx + .55, 1.0, 3.25)); wing.box(DR, "paintgreen", bx - .43, bx + .43, 1.05, 3.1, -.06, -.015, .5, .004)
    for (a, b, c, d) in ((bx - .55, bx - .43, 1.0, 3.2), (bx + .43, bx + .55, 1.0, 3.2), (bx - .55, bx + .55, 3.1, 3.24)): wing.box(T, "casing", a, b, c, d, 0, .034, .5, .004)
    for (a, b, c, d) in ((bx - .3, bx + .3, 1.2, 1.75), (bx - .3, bx - .02, 1.9, 2.95), (bx + .02, bx + .3, 1.9, 2.95)): wing.box(DR, "paintgreen", a, b, c, d, -.02, -.004, .4, .012)
    siding(W, wing, -EX1, -EX0, BASE, EAVE - .24, hb); siding(W, back, -EX0, -HX0, BASE, EAVE - .24, hm); siding(W, back, -HX1, -EX1, BASE, EAVE - .24, [])
    for f, us, (a, b) in ((wl, -12.2, (-HE, -HD)), (wr, 12.2, (HD, HE))): siding(W, f, a, b, BASE, EAVE - .24, [window(T, G, R, f, us, z, .85, 1.6, (2, 1), room=dict(pad=.4, wall="room_dark", shade=sh, curtain=cu)) for z, sh, cu in ((2.5, .3, False), (5.6, 0, True))])
    BS = Part("Back_Steps"); wx = -bx
    BS.box("paint_floor", (wx, HE + .65, .98), (1.6, 1.3, .06), None, .35, .006)
    for i in range(4): BS.box("paint_floor", (wx, HE + 1.42 + i * .27, .76 - i * .2), (1.3, .3, .045), None, .35, .006); BS.box("riser", (wx, HE + 1.30 + i * .27, .66 - i * .2), (1.26, .02, .18), None, .35)
    for sx in (-1, 1):
        for y in (.15, 1.22): BS.box("trim", (wx + sx * .75, HE + y, 1.0), (.09, .09, 2.0), None, .4, .006)
        BS.beam("trim", (wx + sx * .75, HE + .15, 1.92), (wx + sx * .75, HE + 1.22, 1.92), .08, .05, ch=.006)
        for k in range(9): BS.box("trim", (wx + sx * .75, HE + .26 + k * .11, 1.48), (.03, .03, .85), None, None)

    # ---- corner boards, frieze, eaves, gutters
    for x, sx in ((HX0, -1), (HX1, 1)):
        for y, sy in ((0, -1), (HD, 1)): corner_board(T, x, y, BASE - .02, EAVE - .2, sx, sy)
    for x, sx in ((EX0, -1), (EX1, 1)): corner_board(T, x, HE, BASE - .02, EAVE - .2, sx, 1)
    for f, (u0, u1) in ((front, (HX0, HX1)), (back, (-HX1, -HX0)), (wing, (-EX1, -EX0)), (wl, (-HE, -HD - .3)), (wr, (HD + .3, HE))):
        f.box(T, "trim", u0 - .02, u1 + .02, EAVE - .36, EAVE - .1, 0, .036, .5, .004)
        T.sweep("trim", CROWN, f.p(u0 - .03, EAVE - .22, .03), f.p(u1 + .03, EAVE - .22, .03), f.n, seg=.5)
        T.quad("trim", f.p(u0 - .3, EAVE - .09, 0), f.p(u1 + .3, EAVE - .09, 0), f.p(u1 + .3, EAVE - .09, .44), f.p(u0 - .3, EAVE - .09, .44), .5); T.quad("trim", f.p(u1 + .3, EAVE - .088, 0), f.p(u0 - .3, EAVE - .088, 0), f.p(u0 - .3, EAVE - .088, .44), f.p(u1 + .3, EAVE - .088, .44), .5)
        f.box(T, "trim", u0 - .3, u1 + .3, EAVE - .115, EAVE + .06, .425, .45, .5, .004); gutter(T, f.p(u0 - .3, EAVE - .03, .45), f.p(u1 + .3, EAVE - .03, .45), f.n)
        f.box(T, "trim", u0 - .02, u1 + .02, BASE - .1, BASE + .015, 0, .045, .5, .006)
    for f, (a, b) in ((left, (-HD, 0)), (right, (0, HD)), (wl, (-HE, -HD)), (wr, (HD, HE))): f.box(T, "trim", a - .02, b + .02, BASE - .1, BASE + .015, 0, .045, .5, .006)
    for x in (HX0 + .1, HX1 - .1): downspout(T, x, HD, 0, EAVE - .02, .5, (0, 1)); 
    for x in (HX0 - .0, HX1 + .0): downspout(T, x + (.12 if x < 0 else -.12), 0, 4.32, EAVE - .02, .5, (0, -1))
    # ---- roof planes, ridge, chimneys
    ov, ex = .45, .32; ze = G0 - ov * math.tan(PITCH) + .1; zr = ridge() + .1; x0, x1 = HX0 - ex, HX1 + ex
    shingles(RF, (x0, -ov, ze), (x1, -ov, ze), (x1, HD / 2, zr), (x0, HD / 2, zr)); shingles(RF, (x1, HD + ov, ze), (x0, HD + ov, ze), (x0, HD / 2, zr), (x1, HD / 2, zr))
    for s in (-1, 1): RF.beam("shingle_edge", (x0, HD / 2 + s * .07, zr + .012), (x1, HD / 2 + s * .07, zr + .012), .16, .02, (0, s * math.sin(PITCH), math.cos(PITCH)), .6)
    xm, hw = (EX0 + EX1) / 2, (EX1 - EX0) / 2; zw = G0 + hw * math.tan(PITCH) + .1; ya, yb = HD - hw, HE - hw; r0, r1 = (xm, ya, zw), (xm, yb, zw); eL, eR, y0, y1 = EX0 - ov, EX1 + ov, HD + ov, HE + ov       # wing roof: hipped at the end, running into the main slope
    shingles(RF, (eL, y1, ze), (eL, y0, ze), r0, r1); shingles(RF, (eR, y0, ze), (eR, y1, ze), r1, r0); shingles(RF, (eR, y1, ze), (eL, y1, ze), r1, r1)
    for p, q in ((r0, r1), (r1, (eL, y1, ze)), (r1, (eR, y1, ze))): RF.beam("shingle_edge", A(p) + A((0, 0, .04)), A(q) + A((0, 0, .04)), .2, .025, seg=.6)
    CH = Part("Chimneys")
    for cx, cy in ((-4.9, HD / 2 + .3), (3.7, HD / 2 + .3)):              # both rise just behind the ridge, about a metre proud of it
        zb = ridge() - abs(cy - HD / 2) * math.tan(PITCH) - .5; zt = ridge() + .85
        CH.box("brick", (cx, cy, (zb + zt) / 2), (.62, .9, zt - zb), None, .3)
        for i, (g, h) in enumerate(((.05, .07), (.09, .07), (.05, .14))): CH.box("brick", (cx, cy, zt + .035 + [0, .07, .175][i]), (.62 + 2 * g, .9 + 2 * g, h), None, .3)
        CH.box("concrete", (cx, cy, zt + .27), (.74, 1.02, .05), None, .3, .012)
        for d in (-.2, .2): CH.lathe("clay", (cx, cy + d, zt + .29), [(.12, 0), (.115, .05), (.1, .3), (.12, .33), (.12, .38), (.09, .38), (.085, 0)], 20)
        CH.box("lead", (cx, cy, zb + .52 + (.35 if cy < 5 else .35)), (.66, .94, .1), None, .4)
    # ---- dormer
    dx, dw, dy, dz1 = -.1, 2.8, .3, 9.62; dp = math.radians(40); da = dz1 + dw / 2 * math.tan(dp); D = Face((dx, dy, 0), (1, 0, 0), (0, -1, 0)); zroof = lambda y: G0 + y * math.tan(PITCH)
    dh = [window(T, G, R, D, -.6, 8.62, .8, 1.34, (2, 1), room=dict(lamp=(.1, .9), depth=1.5, pad=.12, wall="room_wall", floor=7.75, ceil=9.5)), window(T, G, R, D, .6, 8.62, .8, 1.34, (2, 1), room=dict(wall="room_dark", depth=1.5, pad=.12, shade=.45, floor=7.75, ceil=9.5))]
    for u0, u1 in ((-1.33, -1.13), (-.085, .085), (1.13, 1.33)): shutter(SH, D, u0, u1, 7.95, 9.36)
    siding(W, D, -dw / 2, dw / 2, zroof(dy) - .05, dz1 - .12, dh)
    for s, (o, u, n) in ((-1, ((dx - dw / 2, 0, 0), (0, -1, 0), (-1, 0, 0))), (1, ((dx + dw / 2, 0, 0), (0, 1, 0), (1, 0, 0)))):
        fs = Face(o, u, n); yend = (dz1 - G0) / math.tan(PITCH)
        cl = (lambda v: (-max(dy, min(yend, (v - G0) / math.tan(PITCH))), -dy)) if s < 0 else (lambda v: (dy, max(dy, min(yend, (v - G0) / math.tan(PITCH)))))
        siding(W, fs, *((-yend, -dy) if s < 0 else (dy, yend)), zroof(dy) - .05, dz1, (), cl)
        T.box("trim", (dx + s * (dw / 2 - .05), dy - .016, (zroof(dy) + dz1) / 2), (.13, .034, dz1 - zroof(dy)), None, .5, .004)
    # fish-scale shingles in the gable, cut one by one
    T.quad("trim", D.p(-dw / 2, dz1 - .12, .002), D.p(dw / 2, dz1 - .12, .002), D.p(0.01, da, .002), D.p(-.01, da, .002), .4)
    sw, sh = .118, .092
    for r in range(int((da - dz1) / sh) + 1):
        z = dz1 - .02 + r * sh; half = dw / 2 - (z - dz1 + sh) / math.tan(dp); n = int(half * 2 / sw) + 2
        for i in range(-n // 2 - 1, n // 2 + 2):
            u = i * sw + (r % 2) * sw / 2
            if abs(u) + sw * .45 > half + .05: continue
            pts = [(u - sw * .47, z + sh * 1.25), (u - sw * .47, z + .035)] + [(u - sw * .47 * math.cos(t), z + .035 - .05 * math.sin(t)) for t in np.linspace(.35, math.pi - .35, 6)] + [(u + sw * .47, z + .035), (u + sw * .47, z + sh * 1.25)]; o = rnd.random() * 5, rnd.random() * 5; tl = rnd.uniform(.012, .018)
            dd = lambda y: .004 + tl * (1 - (y - z + .02) / (sh * 1.3)); T.face("scale", [D.p(a, b, dd(b)) for a, b in pts], [(o[0] + b, o[1] + a) for a, b in pts])
            for (a, b), (c, d) in zip(pts[1:-2], pts[2:-1]): T.face("scale", [D.p(a, b, dd(b)), D.p(a, b, 0), D.p(c, d, 0), D.p(c, d, dd(d))], [(0, 0), (.01, 0), (.01, .02), (0, .02)])
    # dormer cornice + rakes + roof
    f = D; T.sweep("trim", CROWN, D.p(-dw / 2 - .28, dz1 - .2, .02), D.p(dw / 2 + .28, dz1 - .2, .02), D.n, seg=.4); D.box(T, "trim", -dw / 2 - .02, dw / 2 + .02, dz1 - .3, dz1 - .1, 0, .034, .5, .004)
    ye = lambda z: (z - G0) / math.tan(PITCH) + .1
    for s in (-1, 1):
        e = dw / 2 + .3; z0 = dz1 - .3 * math.tan(dp); p, q = A((dx + s * e, 0, z0)), A((dx, 0, da)); up = A((s * math.sin(dp), 0, math.cos(dp)))
        for (yy, w, h, dn) in ((dy - .02, .035, .22, .13), (dy - .3, .035, .17, .05)): T.beam("trim", p + A((0, yy, 0)) - up * dn, q + A((0, yy, 0)) - up * dn, w, h, up, .4, .004)
        T.sweep("trim", [(0, 0), (.02, 0), (.05, .035), (.07, .07), (.07, .09), (0, .09)], p + A((0, dy - .315, 0)) - up * .06, q + A((0, dy - .315, 0)) - up * .06, (0, -1, 0), up, .4)
        a, b, c, d = p + A((0, dy - .4, .06)), p + A((0, ye(z0), .06)), q + A((0, ye(da), .06)), q + A((0, dy - .4, .06)); shingles(RF, *((b, a, d, c) if s < 0 else (a, b, c, d)), .5, .003)
        T.quad("trim", *([p + A((0, dy, .01)), p + A((0, dy - .32, .01)), q + A((0, dy - .32, .01)), q + A((0, dy, .01))][::s]), .4)
    T.lathe("trim", (dx, dy - .335, da - .17), [(.001, -.02), (.09, -.02), (.09, .02), (.03, .035), (.001, .035)], 20, rot("x", math.pi / 2)); D.box(T, "trim", -.12, .12, da - .2, da + .0, .0, .33, None)
    # ---- foundation, basement windows, meter
    FD = Part("House_Foundation")
    for f, (a, b) in ((left, (-HD, 0)), (right, (0, HD)), (back, (-HX1, -HX0)), (front, (HX0, HX1)), (wing, (-EX1, -EX0)), (wl, (-HE, -HD)), (wr, (HD, HE))): FD.quad("stone", f.p(a - .03, -.6, .03), f.p(b + .03, -.6, .03), f.p(b + .03, BASE - .06, .03), f.p(a - .03, BASE - .06, .03), .4, (a, 0))
    for f, u in ((left, -3.2), (left, -7.4), (right, 3.4), (right, 7.0), (wing, -3.2)):
        f.box(FD, "casing", u - .4, u + .4, .42, .8, .0, .05, None, .004); f.box(FD, "black", u - .34, u + .34, .47, .75, .0, .053, None); G.quad("glass", f.p(u - .34, .47, .056), f.p(u + .34, .47, .056), f.p(u + .34, .75, .056), f.p(u - .34, .75, .056))
    out["parts"] = [W, T, G, R, RF, SH, DR, BS, CH, FD] + porch()
    return out["parts"]


def porch():
    F, T, C, B = Part("Porch_Floor"), Part("Porch_Trim"), Part("Porch_Ceiling"), Part("Porch_Columns")
    # floorboards run front to back, ends proud of the skirt (IMG_0137); each one is its own plank
    w = .086; n = int((PX1 - PX0) / w)
    for i in range(n):
        x = PX0 + (i + .5) * (PX1 - PX0) / n; F.box("paint_floor", (x, PY / 2 - .03 + rnd.uniform(-.006, .006), PORCH_Z - .0125 + rnd.uniform(-.0015, .0012)), ((PX1 - PX0) / n - .004, -PY + .06, .025), None, .45, .003, "z- y+")
    F.quad("black", (PX0, PY, PORCH_Z - .03), (PX1, PY, PORCH_Z - .03), (PX1, 0, PORCH_Z - .03), (PX0, 0, PORCH_Z - .03), .8)
    for (a, b) in (((PX0, PY + .02), (SX0, PY + .02)), ((SX1, PY + .02), (PX1, PY + .02))): T.beam("trim", (*a, PORCH_Z - .125), (*b, PORCH_Z - .125), .04, .19, ch=.004)
    T.beam("trim", (SX0, PY + .02, PORCH_Z - .125), (SX1, PY + .02, PORCH_Z - .125), .03, .19); T.beam("trim", (PX0 + .02, PY, PORCH_Z - .125), (PX0 + .02, 0, PORCH_Z - .125), .04, .19, ch=.004); T.beam("trim", (PX1 - .02, PY, PORCH_Z - .125), (PX1 - .02, 0, PORCH_Z - .125), .04, .19, ch=.004)
    # square lattice skirt, piers behind it
    for (x0, x1) in ((PX0 + .1, SX0 - .05), (SX1 + .05, PX1 - .1)):
        m = round((x1 - x0) / .092)
        for i in range(m + 1): x = x0 + (x1 - x0) * i / m; T.box("lattice", (x, PY + .035, .42), (.03, .008, .92), None, None)
        for j in range(10): T.box("lattice", ((x0 + x1) / 2, PY + .045, .02 + j * .092), (x1 - x0, .008, .03), None, .6)
        T.quad("black", (x0, PY + .5, -.05), (x1, PY + .5, -.05), (x1, PY + .5, .95), (x0, PY + .5, .95), .8)
    for xs in (PX0 + .03, PX1 - .03):
        for i in range(29): T.box("lattice", (xs, PY + .1 + i * .092, .42), (.008, .03, .92), None, None)
        for j in range(10): T.box("lattice", (xs, PY / 2, .02 + j * .092), (.008, -PY - .1, .03), None, .6)
    for x in COLS + [SX0, -4.0, 5.7]: T.box("trim", (x, PY + .02, .48), (.13, .06, .98), None, .3, .006)
    T.beam("trim", (PX0, PY + .02, .03), (SX0, PY + .02, .03), .05, .1, ch=.005); T.beam("trim", (SX1, PY + .02, .03), (PX1, PY + .02, .03), .05, .1, ch=.005)
    # turned posts
    y = PY + .15; z0, z1 = PORCH_Z, 3.5; L = z1 - z0
    prof = [(.062, .30), (.064, .305), (.07, .312), (.064, .32), (.052, .326), (.05, .332), (.06, .345), (.071, .365), (.074, .385), (.07, .41), (.058, .43), (.05, .44), (.056, .446), (.056, .452), (.05, .458), (.053, .5), (.057, .58), (.058, .66), (.054, .72), (.05, .735), (.057, .742), (.057, .75), (.05, .757), (.047, .765), (.056, .775), (.066, .785), (.066, .792), (.062, .8)]
    for x in COLS:
        B.box("trim", (x, y, z0 + .15 * L), (.128, .128, .3 * L), None, .25, .007); B.box("trim", (x, y, z0 + .9 * L), (.128, .128, .2 * L), None, .25, .007); B.box("trim", (x, y, z0 + .02), (.17, .17, .04), None, None, .008)
        B.lathe("trim", (x, y, z0), [(r, v * L) for r, v in prof], 28)
        for s in (-1, 1):                                             # sawn bracket
            if (x == COLS[0] and s < 0) or (x == COLS[-1] and s > 0): continue
            q = [(0, .5), (.52, .5), (.52, .455), (.49, .44), (.46, .452), (.43, .44), (.40, .4), (.36, .385), (.33, .40), (.295, .38), (.27, .33), (.225, .315), (.2, .33), (.17, .31), (.155, .25), (.12, .2), (.105, .205), (.085, .17), (.07, .1), (.045, .075), (.05, .045), (.03, .0), (0, 0)]
            pts = [(x + s * (.064 + a), z1 - .5 + b) for a, b in q]
            for yy, fl in ((y - .024, s > 0), (y + .024, s < 0)): ps = [(a, yy, b) for a, b in pts]; us = [(a, b) for a, b in pts]; B.face("shutter", ps[::-1] if fl else ps, us[::-1] if fl else us)
            for (a, b), (c, d) in zip(pts, pts[1:] + pts[:1]): ps = [(a, y - .024, b), (c, y - .024, d), (c, y + .024, d), (a, y + .024, b)]; B.face("shutter", ps if s < 0 else ps[::-1], [(0, 0), (.05, 0), (.05, .048), (0, .048)])
    # entablature: beam, fascia, crown, gutterless drip (IMG_0137)
    x0, x1 = PX0 - .1, PX1 + .1; ob = lambda z, h, d0, d1, m="trim": T.box(m, ((x0 + x1) / 2, PY + .15 - (d0 + d1) / 2, z + h / 2), (x1 - x0, abs(d1 - d0), h), None, .35, .005)
    ob(3.5, .2, -.085, .085); ob(3.7, .16, -.085, .105); PROF = [(0, 0), (.012, 0), (.018, .012), (.05, .03), (.075, .06), (.1, .1), (.16, .125), (.17, .14), (.2, .142), (.2, .19), (0, .19)]
    T.sweep("trim", PROF, (x0 - .02, PY + .045, 3.86), (x1 + .02, PY + .045, 3.86), (0, -1, 0), seg=.35); T.sweep("trim", [(0, 0), (.012, .004), (.016, .02), (.012, .03), (0, .034)], (x0, PY + .045, 3.69), (x1, PY + .045, 3.69), (0, -1, 0))
    for x, s in ((PX0 - .1, -1), (PX1 + .1, 1)):
        T.box("trim", (x - s * .085, PY / 2 + .05, 3.68), (.17, -PY + .1, .36), None, .35, .005); T.sweep("trim", PROF, *(((x, 0, 3.86), (x, PY + .03, 3.86)) if s < 0 else ((x, PY + .03, 3.86), (x, 0, 3.86))), (s, 0, 0))
        xi = PX1 - .02 if s > 0 else PX0 + .02
    # beadboard ceiling: narrow boards front to back, a groove between each
    zc = 3.72; bw = .083; n = int((PX1 - PX0) / bw)
    for i in range(n):
        xa = PX0 + i * (PX1 - PX0) / n; xb = xa + (PX1 - PX0) / n; o = (rnd.random() * 6, rnd.random() * 6)
        for (a, b, za, zb) in ((xa, xa + .006, zc + .009, zc), (xa + .006, xb - .006, zc, zc), (xb - .006, xb, zc, zc + .009)): C.quad("stain", (b, 0, zb), (b, PY + .1, zb), (a, PY + .1, za), (a, 0, za), .5, (o[0], o[1] + a - xa))
    T.sweep("trim", [(0, 0), (.02, 0), (.028, .02), (.055, .05), (.075, .075), (.08, .09), (0, .09)], (PX0, -.005, zc - .085), (-5.55, -.005, zc - .085), (0, -1, 0))
    for a, b in ((-1.65, 3.02), (6.48, 6.6)): T.sweep("trim", [(0, 0), (.02, 0), (.028, .02), (.055, .05), (.075, .075), (.08, .09), (0, .09)], (a, -.005, zc - .085), (b, -.005, zc - .085), (0, -1, 0))
    for bx in ((-5.55, -4.75, -2.45, -1.65), (3.02, 3.75, 5.75, 6.48)):
        P = [(bx[0], 0), (bx[1], -.65), (bx[2], -.65), (bx[3], 0)]
        for p, q in zip(P[:-1], P[1:]): u = A((q[0] - p[0], q[1] - p[1], 0)); nn = A((u[1], -u[0], 0)); nn /= np.linalg.norm(nn); T.sweep("trim", [(0, 0), (.02, 0), (.028, .02), (.055, .05), (.075, .075), (.08, .09), (0, .09)], (*p, zc - .085), (*q, zc - .085), nn, miter=(.3, .3))
    # porch roof
    RP = Part("Porch_Roof"); shingles(RP, (PX0 - .3, PY - .22, 4.03), (PX1 + .3, PY - .22, 4.03), (PX1 + .3, .02, 4.42), (PX0 - .3, .02, 4.42)); T.box("lead", (.4, -.01, 4.46), (PX1 - PX0 + .1, .03, .12), None, .6)
    # hanging star fixtures are props; here only their canopies
    # railings
    top = PORCH_Z + .88; RL = Part("Railings")
    HR = [(-.045, 0), (.045, 0), (.05, .012), (.046, .03), (.03, .046), (0, .052), (-.03, .046), (-.046, .03), (-.05, .012)]
    def run(p, q, za, zb, bal=True):
        p, q = A(p, float), A(q, float); d = q - p; L = math.hypot(*d); n = A((-d[1], d[0], 0)) / L; P3, Q3 = A((*p, za)), A((*q, zb)); RL.sweep("trim", HR + [HR[0]], P3, Q3, n, seg=.4); RL.beam("trim", P3 - A((0, 0, .74)), Q3 - A((0, 0, .74)), .055, .045, ch=.005)
        m = max(2, round(L / .098)); yaw = rot("z", math.atan2(d[1], d[0]))
        for i in range(1, m): t = i / m; c = p + d * t; z = za + (zb - za) * t; RL.box("trim", (c[0], c[1], z - .355), (.03, .03, .725), yaw, .4)
    e = .064
    run((COLS[0] + e, y), (COLS[1] - e, y), top, top); run((COLS[1] + e, y), (SX0 - .06, y), top, top); run((SX1 + .07 if False else COLS[3] + e, y), (COLS[4] - e, y), top, top); run((COLS[0], y + e), (COLS[0], -.03), top, top); run((COLS[4], y + e), (COLS[4], -.03), top, top)
    ye = PY - TREAD * NT + .04
    for x in (SX0 + .02, SX1 - .02):
        NW = [(.062, .0), (.066, .01), (.062, .02), (.045, .03), (.05, .045), (.07, .075), (.078, .11), (.07, .15), (.045, .178), (.012, .19), (.001, .192)]
        RL.box("trim", (x, ye, .55), (.115, .115, 1.1), None, .3, .007); RL.box("trim", (x, ye, 1.115), (.16, .16, .035), None, None, .008); RL.lathe("trim", (x, ye, 1.13), NW, 24)
        if x < 1: RL.box("trim", (x - .02, y, PORCH_Z + .5), (.115, .115, 1.0), None, .3, .007); RL.box("trim", (x - .02, y, PORCH_Z + 1.01), (.15, .15, .03), None, None, .008); RL.lathe("trim", (x - .02, y, PORCH_Z + 1.02), NW, 24)
        run((x, PY + .1), (x, ye + .058), top, top - RISE * NT * .97)
    # stairs: two-plank treads with worn noses, chipped white risers
    ST = Part("Front_Steps")
    for i in range(1, NT + 1):
        zt = PORCH_Z - RISE * i; ya = PY - TREAD * (i - 1); yb = PY - TREAD * i; d = TREAD + .035
        for k in range(2): ST.box("paint_floor", ((SX0 + SX1) / 2 + rnd.uniform(-.01, .01), ya + .012 - d * (k + .5) / 2, zt - .02 + rnd.uniform(-.002, .001)), (SX1 - SX0 + .05, d / 2 - .005, .04), None, .3, .007)
        ST.quad("riser", (SX0, yb + .012, -.1 if i == NT else zt - RISE), (SX1, yb + .012, -.1 if i == NT else zt - RISE), (SX1, yb + .012, zt - .03), (SX0, yb + .012, zt - .03), .3)
    ST.quad("riser", (SX0, PY - .0, PORCH_Z - RISE), (SX1, PY - .0, PORCH_Z - RISE), (SX1, PY - .0, PORCH_Z - .03), (SX0, PY - .0, PORCH_Z - .03), .3)
    for x, s in ((SX0 - .015, -1), (SX1 + .015, 1)):                  # closed stringers
        pts = [(PY + .02, PORCH_Z - .05), (PY - TREAD * NT + .02, RISE - .05 + .02), (PY - TREAD * NT + .02, -.1), (PY + .02, -.1)]; ST.face("trim", [(x + s * .015, *p) for p in (pts if s < 0 else pts[::-1])], pts if s < 0 else pts[::-1]); ST.beam("trim", (x, PY + .02, PORCH_Z - .06), (x, PY - TREAD * NT + .02, RISE - .06), .035, .05)
    return [F, T, C, B, RP, RL, ST]


if __name__ == "__main__":
    import bpy, time; t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); n = 0
    for p in build():
        o = p.obj(); k = sum(len(f) - 2 for f in p.F); n += k; print(p.name, k)
    print("tris", n, f"{time.time() - t:.0f}s")
