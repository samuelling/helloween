"""The rest of the street: six invented two- and three-families in the style of Watertown's streetcar-era blocks.
Each is built once, facing -y with its front wall on y=0 and the ground at z=0; the page repeats, mirrors and repaints them."""
from geo import *
import house as HS
F1, STY = .95, 2.86                              # first floor above ground, storey height
OUTK = .11                                       # casing width


class Plan:
    """Collects the pieces of one house, plus where its lit rooms and porch lights are."""
    def __init__(s, key, seed):
        s.key = key; s.r = random.Random(seed); s.W, s.T, s.G, s.R, s.X = (Part(f"{key}_{n}") for n in ("Walls", "Trim", "Glass", "Room", "Bits")); s.lamps = []; s.porch = []; s.path = []; s.drive = 1
    @property
    def parts(s): return [s.W, s.T, s.G, s.R, s.X]


def bx(P, m, f, u0, u1, v0, v1, d0, d1, seg=None):
    """Plain board on a wall: five faces, no back."""
    a, b, c, d = (f.p(u, v, d1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))); e, g, h, i = (f.p(u, v, d0) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
    if u1 - u0 >= v1 - v0: P.quad(m, a, b, c, d, seg)
    else: P.quad(m, b, c, d, a, seg)
    P.quad(m, e, g, b, a, seg); P.quad(m, i, d, c, h, seg); P.quad(m, e, a, d, i, seg); P.quad(m, b, g, h, c, seg)


def flat(P, m, f, u0, u1, v0, v1, holes=(), clip=None, st=.9, d=0.0):
    """Shingled or plain wall with openings and a gable outline; UVs run straight through so courses line up."""
    vs = sorted({v0, v1, *[q for h in holes for q in h[2:] if v0 < q < v1], *np.arange(v0, v1, st)})
    for va, vb in zip(vs[:-1], vs[1:]):
        if vb - va < 1e-4: continue
        L0, R0 = clip(va) if clip else (u0, u1); L1, R1 = clip(vb) if clip else (u0, u1); m_ = (va + vb) / 2; cuts = [(L0, R0, L1, R1)]
        for h in holes:
            if h[2] < m_ < h[3]:
                nx = []
                for l0, r0, l1, r1 in cuts:
                    if h[1] <= l0 or h[0] >= r0: nx.append((l0, r0, l1, r1)); continue
                    if h[0] > l0: nx.append((l0, h[0], l1, h[0]))
                    if h[1] < r0: nx.append((h[1], r0, h[1], r1))
                cuts = nx
        for l0, r0, l1, r1 in cuts:
            if r0 - l0 < .01: continue
            n = max(1, math.ceil((r0 - l0) / st)); P.grid(m, lambda s, t: f.p((l0 + (r0 - l0) * s) * (1 - t) + (l1 + (r1 - l1) * s) * t, va + (vb - va) * t, d), n, 1, lambda s, t: ((l0 + (r0 - l0) * s) * (1 - t) + (l1 + (r1 - l1) * s) * t, va + (vb - va) * t))


def clap(P, f, u0, u1, v0, v1, holes=(), clip=None, mat="hb_body", lap=.125): HS.siding(P, f, u0, u1, v0, v1, holes, clip, mat, lap, 1.05)


def room(H, f, a0, a1, b0, b1, lit, shade=0, curtain=False, depth=1.9, pad=.5, wall="room_wall"):
    R = H.R; u0, u1, v0, v1, d0, d1 = a0 - pad, a1 + pad, b0 - (.6 if pad > .1 else .12), b1 + (.3 if pad > .1 else .08), -.15, -.15 - depth; q = lambda m, *p: R.quad(m, *p, 1.0); m = wall if lit else "room_dark"
    q(m, f.p(u0, v0, d1), f.p(u1, v0, d1), f.p(u1, v1, d1), f.p(u0, v1, d1)); q(m, f.p(u0, v0, d0), f.p(u0, v0, d1), f.p(u0, v1, d1), f.p(u0, v1, d0)); q(m, f.p(u1, v0, d1), f.p(u1, v0, d0), f.p(u1, v1, d0), f.p(u1, v1, d1))
    q("room_floor", f.p(u0, v0, d0), f.p(u1, v0, d0), f.p(u1, v0, d1), f.p(u0, v0, d1)); q("room_ceil", f.p(u0, v1, d1), f.p(u1, v1, d1), f.p(u1, v1, d0), f.p(u0, v1, d0))
    for x0, x1, y0, y1 in ((u0, a0, v0, v1), (a1, u1, v0, v1), (a0, a1, v0, b0), (a0, a1, b1, v1)): q(m, f.p(x1, y0, d0), f.p(x0, y0, d0), f.p(x0, y1, d0), f.p(x1, y1, d0))
    if pad > .1 and H.r.random() < .5: w = H.r.uniform(.4, .8); x = (a0 + a1) / 2 + H.r.uniform(-.3, .3); bx(R, "walnut", f, x - w / 2, x + w / 2, b0 + .5, b0 + 1.1, d1, d1 + .03); bx(R, "art", f, x - w / 2 + .05, x + w / 2 - .05, b0 + .55, b0 + 1.05, d1 + .03, d1 + .032)
    if lit:
        c = f.p((a0 + a1) / 2 + H.r.uniform(-.25, .25), v1 - .13, d0 - depth * .55); R.lathe("lamp", c, [(.001, -.1), (.1, -.08), (.15, 0), (.1, .07)], 10); H.lamps.append(tuple(c - A((0, 0, .32))))
    if shade: zb = b1 - (b1 - b0) * shade; R.quad("shade", f.p(a0, zb, d0 + .05), f.p(a1, zb, d0 + .05), f.p(a1, b1, d0 + .05), f.p(a0, b1, d0 + .05), .8)
    if curtain:
        W = (a1 - a0) * .33
        for s, e in ((1, a0), (-1, a1)): R.grid("curtain", lambda i, j: f.p(e + s * W * i * (1 - .3 * math.exp(-((j - .4) / .2) ** 2)), b0 - .1 + (b1 - b0 + .2) * j, d0 + .03 + .025 * math.sin(i * 17)), 9, 4, lambda i, j: (i * W * 1.6, j * (b1 - b0)))


def win(H, f, cu, cz, w=.86, h=1.55, lit=None, lites=(1, 1), hood=False, shut=False, shade=None, curtain=None, sill=True, mat="hb_trim", box=True, ac=False, tight=False):
    """Double-hung window with real sashes; returns the hole it needs."""
    T, r = H.T, H.r; a0, a1, b0, b1 = cu - w / 2, cu + w / 2, cz - h / 2, cz + h / 2; c = OUTK
    bx(T, mat, f, a0 - c, a0, b0, b1, 0, .03); bx(T, mat, f, a1, a1 + c, b0, b1, 0, .03); bx(T, mat, f, a0 - c - .015, a1 + c + .015, b1, b1 + c + .02, 0, .036)
    if hood: T.sweep(mat, [(0, 0), (.05, .005), (.085, .045), (.085, .06), (0, .075)], f.p(a0 - c - .04, b1 + c + .02), f.p(a1 + c + .04, b1 + c + .02), f.n, seg=3)
    if sill: bx(T, mat, f, a0 - c - .03, a1 + c + .03, b0 - .05, b0, 0, .075)
    D = -.13
    for p, q in (((a0, b0), (a0, b1)), ((a1, b1), (a1, b0)), ((a0, b1), (a1, b1)), ((a1, b0), (a0, b0))): T.quad(mat, f.p(*p, 0), f.p(*q, 0), f.p(*q, D), f.p(*p, D))
    st = .042
    for z0, z1, d, n in ((cz - .02, b1, -.03, lites[0]), (b0, cz + .02, -.066, lites[1])):
        bx(T, mat, f, a0, a0 + st, z0, z1, d - .03, d); bx(T, mat, f, a1 - st, a1, z0, z1, d - .03, d); bx(T, mat, f, a0 + st, a1 - st, z1 - .04, z1, d - .03, d); bx(T, mat, f, a0 + st, a1 - st, z0, z0 + (.065 if z0 == b0 else .035), d - .03, d)
        cols, rows = n if isinstance(n, tuple) else (n, 1)
        for i in range(1, cols): x = a0 + st + (w - 2 * st) * i / cols; bx(T, mat, f, x - .011, x + .011, z0 + .03, z1 - .03, d - .026, d - .002)
        for j in range(1, rows): z = z0 + (z1 - z0) * j / rows; bx(T, mat, f, a0 + st, a1 - st, z - .011, z + .011, d - .026, d - .002)
        t = r.gauss(0, .006), r.gauss(0, .006); H.G.quad("glass", *(f.p(x, y, d - .016 + (x - cu) * t[0] + (y - cz) * t[1]) for x, y in ((a0 + st, z0 + .03), (a1 - st, z0 + .03), (a1 - st, z1 - .03), (a0 + st, z1 - .03))), None, (r.random() * 3, r.random() * 3))
    if box:
        lit = r.random() < .36 if lit is None else lit; room(H, f, a0, a1, b0, b1, lit, (r.choice((0, .25, .4, .55, .75)) if shade is None else shade), r.random() < .4 if curtain is None else curtain, *((.8, .06) if tight else (1.9, .5)), wall=r.choice(("room_wall", "room_wall", "room_red2")))
    if shut:
        for s in (-1, 1): e = cu + s * (w / 2 + c + .012); HS.shutter(T, f, min(e, e + s * .36), max(e, e + s * .36), b0 - .02, b1 + c, "hb_accent")
    if ac: bx(H.X, "gutter", f, cu - .27, cu + .27, b0 + .02, b0 + .4, -.06, .3); [bx(H.X, "iron", f, cu - .24, cu + .24, b0 + .06 + k * .05, b0 + .075 + k * .05, .3, .302) for k in range(6)]; bx(T, mat, f, a0 + .02, a1 - .02, b0 + .01, b0 + .42, -.07, -.05)
    return (a0 - c + .01, a1 + c - .01, b0 - .03, b1 + c + .01)


def door(H, f, cu, z0, w=.9, h=2.1, mat="hb_door", lit=False, glass=(1, 1), num=True):
    T, X = H.T, H.X; a0, a1, z1 = cu - w / 2, cu + w / 2, z0 + h
    bx(T, "hb_trim", f, a0 - .13, a0, z0, z1 + .02, 0, .04); bx(T, "hb_trim", f, a1, a1 + .13, z0, z1 + .02, 0, .04); bx(T, "hb_trim", f, a0 - .16, a1 + .16, z1, z1 + .16, 0, .045); T.sweep("hb_trim", [(0, 0), (.05, .005), (.085, .04), (.085, .055), (0, .07)], f.p(a0 - .19, z1 + .16), f.p(a1 + .19, z1 + .16), f.n, seg=3)
    for p, q in (((a0, z0), (a0, z1)), ((a1, z1), (a1, z0)), ((a0, z1), (a1, z1))): T.quad("hb_trim", f.p(*p, 0), f.p(*q, 0), f.p(*q, -.12), f.p(*p, -.12))
    st, g0 = .12, z0 + .95; D0, D1 = -.1, -.055
    for u0, u1, v0, v1 in ((a0, a0 + st, z0, z1), (a1 - st, a1, z0, z1), (a0 + st, a1 - st, z0, z0 + .2), (a0 + st, a1 - st, g0 - .12, g0), (a0 + st, a1 - st, z1 - .13, z1)): bx(X, mat, f, u0, u1, v0, v1, D0, D1)
    m = (a0 + a1) / 2
    for u0, u1 in ((a0 + st, m - .02), (m + .02, a1 - st)): bx(X, mat, f, u0, u1, z0 + .2, g0 - .12, D0, D1 - .02); bx(X, mat, f, u0 + .05, u1 - .05, z0 + .25, g0 - .17, D0, D1 - .008)
    bx(X, mat, f, m - .02, m + .02, z0 + .2, g0 - .12, D0, D1); c, r = glass; ga, gb, gc, gd = a0 + st, a1 - st, g0, z1 - .13
    for i in range(1, c): x = ga + (gb - ga) * i / c; bx(X, mat, f, x - .012, x + .012, gc, gd, D0, D1 - .004)
    for j in range(1, r): y = gc + (gd - gc) * j / r; bx(X, mat, f, ga, gb, y - .012, y + .012, D0, D1 - .004)
    H.G.quad("glass", f.p(ga, gc, D0 + .015), f.p(gb, gc, D0 + .015), f.p(gb, gd, D0 + .015), f.p(ga, gd, D0 + .015), None); H.R.quad("shade", f.p(ga, gc, D0 - .02), f.p(gb, gc, D0 - .02), f.p(gb, gd, D0 - .02), f.p(ga, gd, D0 - .02), None)
    X.lathe("brass", f.p(a1 - .06, z0 + 1.0, D1), [(.028, 0), (.028, .005), (.011, .01), (.011, .03), (.028, .05), (.012, .073), (.001, .075)], 10, HS_axis(f)); bx(X, "granite", f, a0 - .05, a1 + .05, z0 - .02, z0 + .025, -.12, .07)
    if num: bx(X, "iron", f, a1 + .19, a1 + .36, z0 + 1.35, z0 + 1.63, 0, .09); bx(X, "iron", f, a1 + .18, a1 + .37, z0 + 1.62, z0 + 1.65, 0, .11)           # letter box
    return (a0 - .12, a1 + .12, z0 - .05, z1 + .15)


def HS_axis(f):                                  # lathe axis pointing out of the wall
    z = f.n; x = f.u; return np.stack([x, np.cross(z, x), z], 1)


def doorroom(H, f, u0, u1, z0, z1, lit=False): room(H, f, u0 + .2, u1 - .2, z0 + .6, z1 - .3, lit, 0, False)


def column(P, x, y, z0, z1, kind="square", m="hb_trim"):
    if kind == "square":
        for w, a, b in ((.30, z0, z0 + .16), (.215, z0 + .16, z1 - .2), (.27, z1 - .2, z1 - .16), (.24, z1 - .16, z1 - .06), (.31, z1 - .06, z1)): P.box(m, (x, y, (a + b) / 2), (w, w, b - a), None, 1.2)
    else:
        s = lambda t: .115 + .02 * math.sin(math.pi * min(1, t * 1.1) * .75); H = z1 - z0; P.box(m, (x, y, z0 + .04), (.32, .32, .08), None, None); P.box(m, (x, y, z1 - .035), (.31, .31, .07), None, None)
        P.lathe(m, (x, y, z0), [(.155, .08), (.165, .11), (.155, .14), (.13, .15), (.13, .17)] + [(s(1 - k / 5), .17 + (H - .39) * k / 5) for k in range(6)] + [(.12, H - .2), (.12, H - .17), (.15, H - .1), (.15, H - .07)], 16)


def rail(P, p, q, z, h=.86, m="hb_trim", solid=None, gap=.115, foot=.1):
    """Railing between two posts: turned-looking square balusters, or a shingled half wall."""
    p, q = A(p, float), A(q, float); d = q - p; L = math.hypot(*d); yaw = rot("z", math.atan2(d[1], d[0])); c = (p + q) / 2
    if solid: P.box(solid, (*c, z + h / 2), (L, .13, h), yaw, .9); P.box(m, (*c, z + h + .02), (L, .2, .05), yaw, 1.2); return
    P.box(m, (*c, z + h), (L, .085, .06), yaw, 1.2); P.box(m, (*c, z + foot), (L, .06, .05), yaw, 1.2); n = max(2, round(L / gap))
    for i in range(1, n): x, y = p + d * i / n; P.box(m, (x, y, z + (h + foot) / 2), (.036, .036, h - foot - .04), yaw, None, skip="z- z+")


def deck(H, x0, x1, y0, y1, z, skirt=True, lat=True):
    """Porch floor with its joists' skirt, and lattice down to the ground."""
    X = H.X; X.box("paint_floor", ((x0 + x1) / 2, (y0 + y1) / 2, z - .02), (x1 - x0 + .08, y1 - y0 + .06, .04), None, .8); fr = Face((0, y0, 0), (1, 0, 0), (0, -1, 0))
    for f, a, b in ((fr, x0, x1), (Face((x0, 0, 0), (0, -1, 0), (-1, 0, 0)), -y1, -y0), (Face((x1, 0, 0), (0, 1, 0), (1, 0, 0)), y0, y1)):
        if skirt: bx(H.T, "hb_trim", f, a - .01, b + .01, z - .28, z - .04, -.03, .0, 1.2)
        if lat and z < 2:
            H.X.quad("black", f.p(a, -1.2, -.12), f.p(b, -1.2, -.12), f.p(b, z - .28, -.12), f.p(a, z - .28, -.12), 3)
            for u in np.arange(a + .06, b, .14): bx(H.X, "lattice", f, u - .022, u + .022, -.9, z - .28, -.06, -.04)
            for v in np.arange(.08, z - .3, .14): bx(H.X, "lattice", f, a, b, v - .022, v + .022, -.045, -.03)


def ceiling(H, x0, x1, y0, y1, z): H.T.quad("hb_trim", (x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z), .8)


def beamring(H, x0, x1, y0, y1, z0, z1, m="hb_trim"):
    """Entablature round three sides of a porch: box beam, then a small crown."""
    P = H.T; t = .13
    P.box(m, ((x0 + x1) / 2, y0, (z0 + z1) / 2), (x1 - x0 + .26, .26, z1 - z0), None, 1.0)
    for x in (x0, x1): P.box(m, (x, (y0 + y1) / 2 + .06, (z0 + z1) / 2), (.26, y1 - y0 - .12, z1 - z0), None, 1.0)
    pr = [(0, 0), (.02, 0), (.05, .035), (.09, .06), (.1, .09), (0, .09)]
    P.sweep(m, pr, (x0 - t, y0 - t, z1 - .09), (x1 + t, y0 - t, z1 - .09), (0, -1, 0), seg=1.5, miter=(1, 1)); P.sweep(m, pr, (x0 - t, y1, z1 - .09), (x0 - t, y0 - t, z1 - .09), (-1, 0, 0), seg=1.5, miter=(0, 1)); P.sweep(m, pr, (x1 + t, y0 - t, z1 - .09), (x1 + t, y1, z1 - .09), (1, 0, 0), seg=1.5, miter=(1, 0))


def steps(H, cx, w, y, z, n=None, mat="paint_floor", rails="wood", conc=False):
    """Front steps going down from y (porch edge) toward the street; they run on below grade so a sloping yard never shows a gap."""
    X, T = H.X, H.T; R_, TR = .19, .28; n = n or round(z / R_); r = z / n
    for i in range(1, n + 3):
        zt = z - r * i; yb = y - TR * i
        if conc: X.box("concrete", (cx, yb + TR / 2 + (0), (zt - 1.0) / 2 + 0 if False else zt - .5), (w, TR + (.02), 1.0), None, .7)
        else: X.box(mat, (cx, yb + TR / 2 - .015, zt - .02), (w + .04, TR + .03, .04), None, .8); X.quad("hb_trim", (cx - w / 2, yb + .01, zt - r), (cx + w / 2, yb + .01, zt - r), (cx + w / 2, yb + .01, zt - .04), (cx - w / 2, yb + .01, zt - .04), .9)
    ye = y - TR * n
    for s in (-1, 1):
        x = cx + s * (w / 2 + (.02 if not conc else -.07))
        if not conc: X.beam("hb_trim", (x, y + .02, z - .2), (x, ye - TR * 2, -.2 - r * 2), .045, .26, (0, 0, 1), 1.0)
        if rails == "wood":
            T.box("hb_trim", (x, ye + .05, .3), (.12, .12, 1.7), None, 1.0); T.box("hb_trim", (x, ye + .05, 1.17), (.16, .16, .05), None, None); T.lathe("hb_trim", (x, ye + .05, 1.19), [(.05, 0), (.07, .05), (.06, .11), (.001, .14)], 10)
            a, b = A((x, y - .02, z + .84)), A((x, ye + .08, .96 + r * .2)); T.beam("hb_trim", a, b, .075, .055); T.beam("hb_trim", a - A((0, 0, .7)), b - A((0, 0, .7)), .055, .045); m = max(3, round(np.linalg.norm(b - a) / .13))
            for i in range(1, m): p = a + (b - a) * i / m; T.box("hb_trim", (p[0], p[1], p[2] - .35), (.034, .034, .7), None, None, skip="z- z+")
        elif rails == "iron":
            a, b = A((x, y - .06, z + .86)), A((x, ye + .1, .88 + r * .4)); X.tube("iron", [a - A((0, 0, .86)), a, b, b - A((0, 0, .95))], .02, 8); X.tube("iron", [a - A((0, 0, .72)), b - A((0, 0, .72))], .012, 6); m = max(4, round(np.linalg.norm(b - a) / .13))
            for i in range(1, m): p = a + (b - a) * i / m; X.tube("iron", [p, p - A((0, 0, .72))], .0075, 5)
    H.path.append((cx, ye, w))


def sconce(H, p, n=(0, -1, 0), on=True):
    p = A(p, float); X = H.X; c = p + A(n) * .12; X.box("iron", p + A(n) * .02, (.09, .09, .13), None, None); X.box("iron", p + A(n) * .07 + A((0, 0, .09)), (.03, .12, .02), None, None); X.lathe("iron", c, [(.001, .13), (.075, .1), (.08, .08)], 8); X.lathe("lamp" if on else "shade", c, [(.05, .08), (.065, -.06), (.03, -.09), (.001, -.09)], 8)
    if on: H.porch.append(tuple(c + A(n) * .16 - A((0, 0, .04))))
def flush(H, x, y, z, on=True):
    H.X.lathe("brass", (x, y, z), [(.12, 0), (.12, -.025), (.1, -.03)], 12); H.X.lathe("lamp" if on else "shade", (x, y, z), [(.1, -.03), (.115, -.08), (.07, -.13), (.001, -.145)], 12)
    if on: H.porch.append((x, y, z - .3))


def bay(H, f, u0, u1, dep, zs, w=.9, sw=.5, floors=1, h=1.6, shake=False, cap=True, lits=(None,), z_top=None):
    """Canted bay through one or more floors. Returns its hole in the wall."""
    ins = .62; z0 = zs - .28; z1 = z_top or zs + STY * floors - .22; P = [(u0, 0), (u0 + ins, dep), (u1 - ins, dep), (u1, 0)]; W3 = lambda u, d: f.p(u, 0, d)
    for k, (p, q) in enumerate(zip(P[:-1], P[1:])):
        a, b = W3(*p), W3(*q); n = np.cross(b - a, (0, 0, 1.0)); L = np.linalg.norm(b - a); n = n / np.linalg.norm(n); n = n if n @ f.n >= -1e-6 and (k == 1 or n @ f.u * (1 if k == 2 else -1) > 0) else -n; fc = Face(a, b - a, n); hs = []
        for i in range(floors):
            lt = lits[i % len(lits)]; zc = zs + STY * i + 1.42
            if k == 1: m = max(1, round((L - .5) / 1.15)); hs += [win(H, fc, L * (j + .5) / m, zc, min(w, L / m - .3), h, lt, hood=False, tight=True) for j in range(m)]
            else: hs.append(win(H, fc, L / 2, zc, min(sw, L - .3), h, False, shade=.5, tight=True))
        (flat(H.W, "hb_shake", fc, 0, L, z0, z1, hs) if shake else clap(H.W, fc, 0, L, z0, z1, hs))
        if k < 2: c = W3(*q); H.T.box("hb_trim", (c[0], c[1], (z0 + z1) / 2), (.1, .1, z1 - z0), None, 1.2)
        for zz, hh, o in ((z0 - .02, .2, .03), (z1 - .1, .24, .04)): bx(H.T, "hb_trim", fc, -.03, L + .03, zz, zz + hh, 0, o, 1.0)
        if floors > 1:
            for i in range(1, floors): bx(H.T, "hb_trim", fc, -.02, L + .02, zs + STY * i - .22, zs + STY * i - .02, 0, .035, 1.0)
        if cap: H.T.sweep("hb_trim", [(0, 0), (.05, .02), (.12, .08), (.2, .12), (.22, .17), (0, .17)], fc.p(-.02, z1 + .1), fc.p(L + .02, z1 + .1), fc.n, seg=1.2, miter=(.25, .25))
    pts = [W3(*p) for p in P]; low = [tuple(p[:2]) for p in pts]; F_ = lambda m, z, up: H.T.face(m, [(x, y, z) for x, y in (low if up else low[::-1])], (low if up else low[::-1])); s = np.cross(pts[1] - pts[0], pts[2] - pts[0])[2] > 0; F_("hb_trim", z0, not s)
    if cap:
        o = 1.16; mid = np.mean(pts, 0); out = [mid + (p - mid) * o for p in pts]; zc = z1 + .27; ap = [(x * .55 + mid[0] * .45, y * .55 + mid[1] * .45) for x, y in low]
        for i in range(3): a, b = out[i], out[i + 1]; c, d = ap[i + 1], ap[i]; Q = [(a[0], a[1], zc), (b[0], b[1], zc), (*c, zc + .32), (*d, zc + .32)]; H.X.quad("hb_roof", *(Q if s else [Q[1], Q[0], Q[3], Q[2]]), .8)
        H.X.face("hb_roof", [(*p, zc + .32) for p in (ap if s else ap[::-1])], ap if s else ap[::-1])
    return (u0, u1, z0, z1)


def foundation(H, x0, x1, D, z, mat="stone"):
    fs = (Face((0, 0, 0), (1, 0, 0), (0, -1, 0)), x0, x1), (Face((x0, 0, 0), (0, -1, 0), (-1, 0, 0)), -D, 0), (Face((x1, 0, 0), (0, 1, 0), (1, 0, 0)), 0, D), (Face((0, D, 0), (-1, 0, 0), (0, 1, 0)), -x1, -x0)
    for k, (f, a, b) in enumerate(fs):
        H.X.quad(mat, f.p(a - .03, -1.6, .03), f.p(b + .03, -1.6, .03), f.p(b + .03, z, .03), f.p(a - .03, z, .03), .9, (a, 0)); bx(H.T, "hb_trim", f, a - .02, b + .02, z - .04, z + .13, 0, .045, 1.2)
        if k in (1, 2):
            for t in (.25, .7): u = a + (b - a) * t; bx(H.X, "hb_trim", f, u - .42, u + .42, z - .52, z - .1, 0, .05); bx(H.X, "black", f, u - .36, u + .36, z - .47, z - .15, .05, .052); H.G.quad("glass", f.p(u - .36, z - .47, .056), f.p(u + .36, z - .47, .056), f.p(u + .36, z - .15, .056), f.p(u - .36, z - .15, .056))
    return [f for f, *_ in fs]


def corners(H, x0, x1, D, z0, z1, m="hb_trim"):
    for x, sx in ((x0, -1), (x1, 1)):
        for y, sy in ((0, -1), (D, 1)): H.T.box(m, (x + sx * .022 - sx * .07, y + sy * .016, (z0 + z1) / 2), (.14, .032, z1 - z0), None, 1.2); H.T.box(m, (x + sx * .016, y - sy * .07, (z0 + z1) / 2), (.032, .14, z1 - z0), None, 1.2)


def roofplane(H, a, b, c, d, seg=1.0): HS.shingles(H.X, a, b, c, d, seg, .004); fix(H.X)
def fix(P):                                      # our kit names its shingles for our own house; the block's are repainted per house
    for a, b in (("shingle", "hb_roof"), ("shingle_edge", "hb_roof")):
        if a in P.mats:
            i = P.mi(a); j = P.mi(b) if b in P.mats else None
            if j is None: P.mats[i] = b
            else: P.M = [j if k == i else k for k in P.M]; P.mats[i] = a + "_"


def eave(H, f, u0, u1, z, out=.42, ex=.3):
    """Boxed eave: frieze, crown, soffit, fascia and gutter along a level roof edge."""
    T = H.T; bx(T, "hb_trim", f, u0, u1, z - .34, z - .06, 0, .035, 1.2); T.sweep("hb_trim", HS.CROWN, f.p(u0, z - .2, .03), f.p(u1, z - .2, .03), f.n, seg=1.5); T.quad("hb_trim", f.p(u1 + ex, z - .065, 0), f.p(u0 - ex, z - .065, 0), f.p(u0 - ex, z - .065, out), f.p(u1 + ex, z - .065, out), 1.2); bx(T, "hb_trim", f, u0 - ex, u1 + ex, z - .09, z + .08, out - .02, out, 1.5); HS.gutter(T, f.p(u0 - ex, z - .02, out), f.p(u1 + ex, z - .02, out), f.n)


def rake(H, y, pts, out=.32, dy=-1):
    """Bargeboards up a gable: a deep board on the wall, a lighter one and a moulding at the roof edge."""
    for a, b in zip(pts[:-1], pts[1:]):
        p, q = A((a[0], y, a[1])), A((b[0], y, b[1])); d = q - p; up = A((-d[2], 0, d[0])); up /= np.linalg.norm(up); up = up if up[2] > 0 else -up
        H.T.beam("hb_trim", p + A((0, dy * .02, 0)) - up * .17, q + A((0, dy * .02, 0)) - up * .17, .04, .26, up, 1.2); H.T.beam("hb_trim", p + A((0, dy * (out - .02), 0)) - up * .06, q + A((0, dy * (out - .02), 0)) - up * .06, .035, .18, up, 1.2); H.T.sweep("hb_trim", [(0, 0), (.03, .01), (.07, .06), (.07, .085), (0, .085)], p + A((0, dy * out, 0)) - up * .06, q + A((0, dy * out, 0)) - up * .06, (0, dy, 0), up, 1.5)
        Q = [p - up * .02, q - up * .02, q - up * .02 + A((0, dy * out, 0)), p - up * .02 + A((0, dy * out, 0))]; n = np.cross(Q[1] - Q[0], Q[3] - Q[0]); H.T.quad("hb_trim", *(Q if n[2] < 0 else Q[::-1]), 1.2)


def chimney(H, x, y, z0, z1, w=.6, d=.75):
    X = H.X; X.box("brick", (x, y, (z0 + z1) / 2), (w, d, z1 - z0), None, .8)
    for i, (g, h, z) in enumerate(((.05, .07, .035), (.09, .07, .105), (.05, .13, .2))): X.box("brick", (x, y, z1 + z), (w + 2 * g, d + 2 * g, h), None, .8)
    X.box("concrete", (x, y, z1 + .29), (w + .12, d + .12, .05), None, None); X.lathe("clay", (x, y, z1 + .31), [(.12, 0), (.1, .3), (.12, .34), (.12, .38), (.09, .38)], 12)


def meters(H, f, u, z=1.2):
    X = H.X; X.tube("steel", [f.p(u, z + .4, .05), f.p(u, z + 4.4, .05), f.p(u, z + 4.6, .14)], .025, 6)
    for k in (-.17, .17): bx(X, "steel", f, u + k - .13, u + k + .13, z - .1, z + .3, 0, .11); X.lathe("steel", f.p(u + k, z + .12, .11), [(.09, 0), (.09, .06), (.07, .09), (.001, .1)], 12, HS_axis(f))
def dish(H, p, n):
    p = A(p, float); M = HS_axis(Face(p, np.cross((0, 0, 1.0), n), A(n, float))) @ rot("x", -.45); H.X.lathe("gutter", p + A(n) * .35, [(.001, 0), (.15, .02), (.27, .08), (.28, .085)], 16, M); H.X.lathe("gutter", p + A(n) * .35, [(.28, .085), (.15, .015), (.001, -.005)], 16, M); H.X.tube("steel", [p, p + A(n) * .2, p + A(n) * .34], .018, 6)
def downs(H, x, y, z1, d): HS.downspout(H.T, x, y, 0, z1, .42, d)


FRONT = lambda y=0: Face((0, y, 0), (1, 0, 0), (0, -1, 0))
def sides(x0, x1, D): return Face((x0, 0, 0), (0, -1, 0), (-1, 0, 0)), Face((x1, 0, 0), (0, 1, 0), (1, 0, 0)), Face((0, D, 0), (-1, 0, 0), (0, 1, 0))
def sidewins(H, fl, fr, D, lv, skip=lambda s, u, i: False, **k):
    """Windows down both flanks, a little irregular, as they always are."""
    out = ([], [])
    for s, f in ((0, fl), (1, fr)):
        for i, z in enumerate(lv):
            for t in (.14, .38, .62, .86):
                u = D * t + H.r.uniform(-.15, .15)
                if skip(s, u, i) or H.r.random() < .1: continue
                sm = H.r.random() < .2; out[s].append(win(H, f, u if s else -u, z + (.25 if sm else 0), .6 if sm else .84, 1.05 if sm else 1.5, ac=(not sm and H.r.random() < .12), **k))
    return out


# ================================================================ the six houses
def gable(front_gable_z, half, pitch): return lambda x0, x1: (lambda v: (x0, x1) if v <= front_gable_z else (x0 + (v - front_gable_z) / math.tan(pitch), x1 - (v - front_gable_z) / math.tan(pitch)))
def back_wall(H, fb, x0, x1, z0, z1, clip=None, lv=(F1 + 1.45, F1 + STY + 1.45), shake=False):
    hs = [win(H, fb, u, z, .84, 1.45) for z in lv for u in (-(x0 + x1) / 2 - 2.6, -(x0 + x1) / 2 + 2.4)]; cl = None if clip is None else (lambda v: tuple(sorted((-clip(v)[0], -clip(v)[1])))); (flat(H.W, "hb_shake", fb, -x1, -x0, z0, z1, hs, cl) if shake else clap(H.W, fb, -x1, -x0, z0, z1, hs, cl, lap=.14))


def house_A():
    """Gable-front two-family with stacked full-width porches."""
    H = Plan("A", 11); x0, x1, D = -4.3, 4.3, 12.4; ev = F1 + 2 * STY + .28; pt = math.radians(43); rg = ev + 4.3 * math.tan(pt); f = FRONT(); fl, fr, fb = sides(x0, x1, D); z2 = F1 + STY; foundation(H, x0, x1, D, F1 - .1); B = F1
    hs = [door(H, f, -3.35, F1, lit=True), door(H, f, -2.2, F1, glass=(3, 3)), win(H, f, .55, F1 + 1.42, 1.0, 1.7, True, hood=False, shade=.3, curtain=True), win(H, f, 2.6, F1 + 1.42, 1.0, 1.7, True, shade=0, curtain=True), door(H, f, -2.6, z2, num=False), win(H, f, .55, z2 + 1.42, 1.0, 1.65, False), win(H, f, 2.6, z2 + 1.42, 1.0, 1.65, False, curtain=True)]
    cl = gable(ev, 4.3, pt)(x0, x1); clap(H.W, f, x0, x1, B, ev, hs); att = [win(H, f, s * .56, ev + 1.55, .8, 1.35, s < 0, lites=((3, 2), 1), shade=.35, tight=True) for s in (-1, 1)]; flat(H.W, "hb_shake", f, x0, x1, ev, rg - .05, att, cl); bx(H.T, "hb_trim", f, x0 - .02, x1 + .02, ev - .14, ev + .1, 0, .05, 1.2); H.T.sweep("hb_trim", [(0, 0), (.06, .02), (.1, .06), (.1, .08), (0, .1)], f.p(x0, ev + .1), f.p(x1, ev + .1), f.n, seg=1.5)
    bz = (6.2, 9.0); by = bay(H, fr, *bz, .75, F1, floors=2, h=1.55, lits=(True, None)); L, R = sidewins(H, fl, fr, D, (F1 + 1.45, z2 + 1.45), lambda s, u, i: s and 5.3 < u < 9.9)
    clap(H.W, fl, -D, 0, B, ev, L); clap(H.W, fr, 0, D, B, ev, R + [by]); back_wall(H, fb, x0, x1, B, rg - .1, cl); corners(H, x0, x1, D, F1 - .05, ev - .1)
    o = .42; ze = ev - o * math.tan(pt) + .16; zr = rg + .16; ya, yb = -.34, D + .34; roofplane(H, (x0 - o, yb, ze), (x0 - o, ya, ze), (0, ya, zr), (0, yb, zr)); roofplane(H, (x1 + o, ya, ze), (x1 + o, yb, ze), (0, yb, zr), (0, ya, zr))
    for y, dy in ((0, -1), (D, 1)): rake(H, y, [(x0 - o, ze - .03), (0, zr - .03)], dy=dy); rake(H, y, [(x1 + o, ze - .03), (0, zr - .03)], dy=dy)
    eave(H, fl, -D, 0, ev - .16); eave(H, fr, 0, D, ev - .16); downs(H, x0, .12, ev - .2, (-1, 0)); downs(H, x1, D - .2, ev - .2, (1, 0)); chimney(H, -1.3, 7.5, rg - 2, rg + .9)
    # porches
    py = -2.35; cx = (-4.1, -1.35, 1.4, 4.1); deck(H, x0, x1, py, 0, F1); 
    for i, z in enumerate((F1, z2)):
        t = z + STY - .32
        for c in cx: column(H.T, c, py + .17, z + (.0 if i == 0 else .0), t, "square")
        for a, b in zip(cx[:-1], cx[1:]):
            if not (i == 0 and a == cx[0]): rail(H.T, (a + .12, py + .17), (b - .12, py + .17), z)
        for x in (cx[0], cx[-1]): rail(H.T, (x, py + .3), (x, -.02), z)
        beamring(H, cx[0], cx[-1], py + .17, 0, t, t + .3); ceiling(H, x0, x1, py + .1, 0, t + .12)
    deck(H, x0, x1, py, 0, z2, True, False); zt = z2 + STY - .02; ex = .3; a, b, c, d = (x0 - ex, py - .28, zt), (x1 + ex, py - .28, zt), (x1 + ex - .9, 0, zt + .72), (x0 - ex + .9, 0, zt + .72); roofplane(H, a, b, c, d); roofplane(H, (x0 - ex, 0, zt), a, d, (x0 - ex + .9, .0, zt + .72)); roofplane(H, b, (x1 + ex, 0, zt), c, (x1 + ex - .9, 0, zt + .72)) ; HS.gutter(H.T, A(a) - A((0, .02, .08)), A(b) - A((0, .02, .08)), A((0, -1, 0)))
    steps(H, -2.75, 1.9, py, F1); flush(H, -2.75, -1.2, F1 + STY - .2); flush(H, 1.3, -1.2, z2 + STY - .2, False); [doorroom(H, f, a, b, z, z + 2.6, l) for a, b, z, l in ((-4.0, -1.6, F1, True), (-3.3, -1.9, z2, False))]; meters(H, fl, -1.9); dish(H, (x1, 1.2, ev - 1.2), (1, 0, 0)); return H


def hip(H, x0, x1, D, z, pt, o=.5, seg=1.1):
    """Hip roof; returns (ridge height, y of the ridge ends)."""
    w = (x1 - x0) / 2 + o; t = math.tan(pt); ze, zr = z + .1, z + .1 + w * t; m = (x0 + x1) / 2; ya, yb = -o, D + o; p, q = ya + w, yb - w
    a, b, c, d = (x0 - o, ya, ze), (x1 + o, ya, ze), (x1 + o, yb, ze), (x0 - o, yb, ze); R0, R1 = (m, p, zr), (m, q, zr)
    for Q in ((a, b, R0, R0), (b, c, R1, R0), (c, d, R1, R1), (d, a, R0, R1)): roofplane(H, *Q, seg)
    for e, r in ((a, R0), (b, R0), (c, R1), (d, R1), (R0, R1)): H.X.beam("hb_roof", A(e) + A((0, 0, .045)), A(r) + A((0, 0, .045)), .2, .03, seg=1.5)
    return zr, p, q


def house_B():
    """Hip-roofed two-family: two-storey bay beside a two-tier porch, dormer above."""
    H = Plan("B", 23); x0, x1, D = -4.8, 4.8, 11.6; ev = F1 + 2 * STY + .22; f = FRONT(); fl, fr, fb = sides(x0, x1, D); z2 = F1 + STY; foundation(H, x0, x1, D, F1 - .1, "brick"); B = F1
    by = bay(H, f, -4.45, -.75, .95, F1, w=.86, floors=2, h=1.65, lits=(True, True), cap=True, z_top=ev - .66); hs = [by, door(H, f, 1.1, F1, glass=(3, 3)), door(H, f, 2.35, F1, lit=True), win(H, f, 3.9, F1 + 1.42, .8, 1.6, False), door(H, f, 1.4, z2, num=False), win(H, f, 3.3, z2 + 1.42, 1.0, 1.6, None)]
    clap(H.W, f, x0, x1, B, z2 - .06, [h for h in hs]); flat(H.W, "hb_shake", f, x0, x1, z2 - .06, ev, hs); s2 = fr; bs = bay(H, fl, -8.8, -6.0, .7, F1, floors=1, lits=(None,)); L, R = sidewins(H, fl, fr, D, (F1 + 1.45, z2 + 1.45), lambda s, u, i: not s and i == 0 and 5.2 < u < 9.6)
    for g, a, b, w in ((fl, -D, 0, L + [bs]), (fr, 0, D, R)): clap(H.W, g, a, b, B, z2 - .06, w); flat(H.W, "hb_shake", g, a, b, z2 - .06, ev, w)
    for g, a, b in ((f, x0, x1), (fl, -D, 0), (fr, 0, D)): bx(H.T, "hb_trim", g, a - .02, b + .02, z2 - .16, z2 - .02, 0, .045, 1.2)
    back_wall(H, fb, x0, x1, B, ev); corners(H, x0, x1, D, F1 - .05, z2 - .1); zr, p, q = hip(H, x0, x1, D, ev, math.radians(33), .55)
    for g, a, b in ((f, x0, x1), (fl, -D, 0), (fr, 0, D), (fb, -x1, -x0)): eave(H, g, a, b, ev + .02, .52, .52)
    # dormer
    dz = ev + .75; dy = .9; Df = Face((0, dy, 0), (1, 0, 0), (0, -1, 0)); dw = 1.35; dh = [win(H, Df, u, dz + .85, .62, 1.05, u < 0, lites=((2, 2), 1), shade=.3, tight=True) for u in (-.78, 0, .78)]; flat(H.W, "hb_shake", Df, -dw, dw, dz - .3, dz + 1.55, dh); tz = dz + 1.55; sl = lambda z: (z - ev - .1) / math.tan(math.radians(33)) - .55
    for s in (-1, 1):
        for a, b in zip(np.linspace(dy, sl(tz), 5)[:-1], np.linspace(dy, sl(tz), 5)[1:]):
            r_ = lambda y: ev + .1 + (y + .55) * math.tan(math.radians(33)); Q = [(s * dw, a, r_(a) - .1), (s * dw, b, r_(b) - .1), (s * dw, b, tz), (s * dw, a, tz)]; H.W.quad("hb_shake", *(Q if s > 0 else [Q[1], Q[0], Q[3], Q[2]]), None, (a, 0))
    H.T.box("hb_trim", (0, dy + .4, tz + .04), (2 * dw + .5, 1.6, .16), None, 1.0); rt = tz + .12; e = dw + .32; yb = sl(rt + .75) ; roofplane(H, (-e, dy - .34, rt), (e, dy - .34, rt), (.35, dy + 1.0, rt + .78), (-.35, dy + 1.0, rt + .78)); roofplane(H, (e, dy - .34, rt), (e, sl(rt) + .2, rt), (.35, sl(rt + .78) + .2, rt + .78), (.35, dy + 1.0, rt + .78)); roofplane(H, (-e, sl(rt) + .2, rt), (-e, dy - .34, rt), (-.35, dy + 1.0, rt + .78), (-.35, sl(rt + .78) + .2, rt + .78)); roofplane(H, (-.35, dy + 1, rt + .775), (.35, dy + 1, rt + .775), (.35, sl(rt + .78) + .2, rt + .78), (-.35, sl(rt + .78) + .2, rt + .78))
    # porch
    py, a, b = -2.3, .1, 4.62; deck(H, a - .1, x1, py, 0, F1); deck(H, a - .1, x1, py, 0, z2, True, False)
    for i, z in enumerate((F1, z2)):
        t = z + STY - .32; cs = (a + .05, 2.95 if i == 0 else 2.35, b)
        for c in cs: column(H.T, c, py + .17, z, t, "round")
        for u, v in zip(cs[:-1], cs[1:]):
            if i or u > 1: rail(H.T, (u + .12, py + .17), (v - .12, py + .17), z)
        for x in (cs[0], cs[-1]): rail(H.T, (x, py + .3), (x, -.02 if x > 1 else -.9 if False else -.02), z)
        beamring(H, cs[0], cs[-1], py + .17, 0, t, t + .3); ceiling(H, a - .05, x1 - .05, py + .1, 0, t + .12)
    zt = z2 + STY - .02; H.X.box("lead", ((a + x1) / 2, py / 2 - .1, zt + .03), (x1 - a + .6, -py + .4, .06), None, 1.0); steps(H, 1.55, 1.8, py, F1, rails="wood"); flush(H, 1.7, -1.2, F1 + STY - .2); flush(H, 2.6, -1.2, z2 + STY - .2, False)
    doorroom(H, f, .5, 3.0, F1, F1 + 2.6, True); doorroom(H, f, .8, 2.0, z2, z2 + 2.6, False); chimney(H, 2.2, 6.6, zr - 2.2, zr + .7); meters(H, fr, 1.4); downs(H, x1, D - .2, ev, (1, 0)); downs(H, x0, .2, ev, (-1, 0)); H.path[-1] = (1.55, H.path[-1][1], 1.8); return H


def house_C():
    """Dutch gambrel, shingled above, with a deep porch on stone piers."""
    H = Plan("C", 37); x0, x1, D = -4.5, 4.5, 11.8; kz, kx = F1 + 2 * STY + .1, 3.05; ev = F1 + STY + .1; rg = kz + kx * math.tan(math.radians(31)); f = FRONT(); fl, fr, fb = sides(x0, x1, D); z2 = F1 + STY; foundation(H, x0, x1, D, F1 - .1); B = F1
    def cl(v):
        if v <= ev: return x0, x1
        if v <= kz: t = (v - ev) / (kz - ev); w = 4.5 + (kx - 4.5) * t; return -w, w
        w = kx * (rg - v) / (rg - kz); return -w, w
    hs = [door(H, f, -1.75, F1), door(H, f, -.6, F1, lit=True, glass=(2, 3)), win(H, f, 1.5, F1 + 1.42, .95, 1.6, False, lites=((3, 2), 1)), win(H, f, 3.2, F1 + 1.42, .95, 1.6, False, lites=((3, 2), 1)), win(H, f, -3.4, F1 + 1.42, .9, 1.6, True, lites=((3, 2), 1))]
    clap(H.W, f, x0, x1, B, ev, hs); up = [win(H, f, u, z2 + 1.5, .86, 1.5, l, lites=((3, 2), 1), hood=True) for u, l in ((-2.15, None), (0, True), (2.15, False))] + [win(H, f, s * .5, kz + .72, .6, .95, False, lites=((2, 2), 1), tight=True) for s in (-1, 1)]; flat(H.W, "hb_shake", f, x0, x1, ev, rg - .05, up, cl, .7); bx(H.T, "hb_trim", f, x0, x1, ev - .1, ev + .12, 0, .05, 1.2); bx(H.T, "hb_trim", f, -kx - .1, kx + .1, kz - .1, kz + .1, 0, .06, 1.2)
    L, R = sidewins(H, fl, fr, D, (F1 + 1.45,)); clap(H.W, fl, -D, 0, B, ev, L); clap(H.W, fr, 0, D, B, ev, R); cb = [win(H, fb, u, F1 + 1.45, .84, 1.45) for u in (-2.4, 2.2)] + [win(H, fb, u, z2 + 1.45, .84, 1.45) for u in (-1.6, 1.6)]; flat(H.W, "hb_shake", fb, x0, x1, ev, rg - .05, cb, cl, .9); clap(H.W, fb, x0, x1, B, ev, cb); corners(H, x0, x1, D, F1 - .05, ev)
    o = .38; k = (kz - ev) / (4.5 - kx); sx = 4.5 + o * .55; se = ev - .1; ya, yb = -.36, D + .36; zk, zr = kz + .14, rg + .18
    for s in (-1, 1):
        e, q, r_ = (s * (sx + .22), se - .02), (s * (kx + .14), zk), (0, zr); fl_ = lambda *p: roofplane(H, *(p if s > 0 else (p[1], p[0], p[3], p[2])), 1.0); fl_((e[0], ya, e[1]), (e[0], yb, e[1]), (q[0], yb, q[1]), (q[0], ya, q[1])); fl_((q[0] + s * .12, ya, q[1] - .02), (q[0] + s * .12, yb, q[1] - .02), (0, yb, zr), (0, ya, zr))
        for y, dy in ((0, -1), (D, 1)): rake(H, y, [(e[0], e[1] - .02), (q[0], q[1] - .02), (0, zr - .02)], .34, dy)
        g = fr if s > 0 else fl; eave(H, g, *((0, D) if s > 0 else (-D, 0)), ev - .1, .3)
        # shed dormer
        dx = s * 4.05; Df = Face((dx, 0, 0), (0, s, 0), (s, 0, 0)); u0, u1 = (3.2, 8.2) if s > 0 else (-8.2, -3.2); zt = kz + .05; dh = [win(H, Df, u, z2 + 1.55, .84, 1.35, tight=True) for u in np.linspace(u0 + .9, u1 - .9, 3)]; flat(H.W, "hb_shake", Df, u0, u1, z2 + .45, zt, dh, None, .8); xr = lambda z: s * (4.5 + (kx - 4.5) * (z - ev) / (kz - ev))
        for y, n in ((3.2, -1), (8.2, 1)): Q = [(xr(z2 + .5), y, z2 + .5), (dx, y, z2 + .5), (dx, y, zt), (xr(zt), y, zt)]; Q = Q if (np.cross(A(Q[1]) - A(Q[0]), A(Q[3]) - A(Q[0]))[1] * n) > 0 else [Q[1], Q[0], Q[3], Q[2]]; H.W.quad("hb_shake", *Q, .8, (0, 0))
        P_ = [(dx + s * .4, 2.9, zt + .02), (dx + s * .4, 8.5, zt + .02), (s * 1.7, 8.5, zt + .92), (s * 1.7, 2.9, zt + .92)]; roofplane(H, *(P_ if s > 0 else [P_[1], P_[0], P_[3], P_[2]])); H.T.box("hb_trim", (dx + s * .2, 5.7, zt - .05), (.4, 5.5, .1), None, 1.2)
    py = -2.7; deck(H, x0, x1, py, 0, F1, True, False); 
    for a, b in ((x0, x1),): fq = FRONT(py + .06); H.X.quad("stone", fq.p(a, -1.4), fq.p(b, -1.4), fq.p(b, F1 - .28), fq.p(a, F1 - .28), .9)
    for x, s in ((x0 + .05, -1), (x1 - .05, 1)): fq = Face((x, 0, 0), (0, s, 0), (s, 0, 0)); u = (py, 0) if s > 0 else (0, -py); H.X.quad("stone", fq.p(u[0], -1.4), fq.p(u[1], -1.4), fq.p(u[1], F1 - .28), fq.p(u[0], F1 - .28), .9)
    cx = (-4.2, -2.35, .05, 4.2); t = F1 + STY - .42
    for c in cx: H.X.box("stone", (c, py + .28, F1 - .3 + .35), (.66, .66, 1.9), None, .7); H.X.box("concrete", (c, py + .28, F1 + 1.03), (.76, .76, .08), None, None); column(H.T, c, py + .28, F1 + 1.07, t, "square")
    rail(H.X, (cx[0] + .28, py + .28), (cx[1] - .28, py + .28), F1, .84, "hb_trim", "hb_shake"); rail(H.X, (cx[2] + .28, py + .28), (cx[3] - .28, py + .28), F1, .84, "hb_trim", "hb_shake")
    for x in (cx[0], cx[-1]): rail(H.X, (x, py + .5), (x, -.02), F1, .84, "hb_trim", "hb_shake")
    beamring(H, cx[0], cx[-1], py + .28, 0, t, t + .34); ceiling(H, x0, x1, py + .1, 0, t + .14); zt = t + .36; ex = .38; a, b, c, d = (x0 - ex, py - .3, zt), (x1 + ex, py - .3, zt), (x1 + ex - .8, 0, zt + .78), (x0 - ex + .8, 0, zt + .78); roofplane(H, a, b, c, d); roofplane(H, (x0 - ex, 0, zt), a, d, d); roofplane(H, b, (x1 + ex, 0, zt), c, c); HS.gutter(H.T, A(a) - A((0, .02, .08)), A(b) - A((0, .02, .08)), A((0, -1, 0)))
    steps(H, -1.15, 1.85, py, F1, conc=True, rails="iron"); sconce(H, (-1.18, -.0, F1 + 1.75)); doorroom(H, f, -2.3, -.1, F1, F1 + 2.6, True); chimney(H, 1.9, 8.6, rg - 2.6, rg + .8); meters(H, fl, -1.6); return H


def house_D():
    """Side-by-side duplex: twin bays, twin doors under one portico, three gabled dormers."""
    H = Plan("D", 41); x0, x1, D = -5.9, 5.9, 9.2; ev = F1 + 2 * STY + .2; pt = math.radians(40); rg = ev + D / 2 * math.tan(pt); f = FRONT(); fl, fr, fb = sides(x0, x1, D); z2 = F1 + STY; foundation(H, x0, x1, D, F1 - .1, "brick"); B = F1; hs = []
    for s in (-1, 1): a, b = sorted((s * 5.5, s * 2.3)); hs.append(bay(H, f, a, b, .8, F1, w=.95, floors=1, h=1.65, lits=(s > 0,))); hs.append(win(H, f, s * 3.9, z2 + 1.45, .9, 1.55, None, lites=((2, 1), (2, 1)), hood=True, shut=True)); hs.append(win(H, f, s * 1.35, z2 + 1.45, .8, 1.55, s < 0, lites=((2, 1), (2, 1)), hood=True, shut=False)); hs.append(door(H, f, s * .78, F1, w=.88, glass=(2, 2), num=False))
    clap(H.W, f, x0, x1, B, ev - .1, hs); cl = lambda a, b: (lambda v: (a, b) if v <= ev else (a + (v - ev) / math.tan(pt), b - (v - ev) / math.tan(pt))); L, R = sidewins(H, fl, fr, D, (F1 + 1.45, z2 + 1.45), lites=((2, 1), (2, 1)))
    for g, a, b, w, s in ((fl, -D, 0, L, -1), (fr, 0, D, R, 1)): w = w + [win(H, g, (a + b) / 2, ev + 1.35, .8, 1.35, None, lites=((2, 1), (2, 1)), tight=True)]; clap(H.W, g, a, b, B, rg - .08, w, cl(a, b))
    back_wall(H, fb, x0, x1, B, ev); corners(H, x0, x1, D, F1 - .05, ev - .1); o = .4; ze = ev - o * math.tan(pt) + .14; zr = rg + .14; ex = .34; roofplane(H, (x0 - ex, -o, ze), (x1 + ex, -o, ze), (x1 + ex, D / 2, zr), (x0 - ex, D / 2, zr)); roofplane(H, (x1 + ex, D + o, ze), (x0 - ex, D + o, ze), (x0 - ex, D / 2, zr), (x1 + ex, D / 2, zr)); eave(H, f, x0, x1, ev - .14, .4); eave(H, fb, -x1, -x0, ev - .14, .4)
    for x, dx in ((x0, -1), (x1, 1)):                                    # rakes on the flanks
        for ya in (-o, D + o):
            p, q = A((x, ya, ze - .03)), A((x, D / 2, zr - .03)); d = q - p; up = A((0, -d[2], d[1])); up = up / np.linalg.norm(up); up = up if up[2] > 0 else -up; H.T.beam("hb_trim", p + A((dx * .02, 0, 0)) - up * .17, q + A((dx * .02, 0, 0)) - up * .17, .04, .26, up, 1.2); H.T.beam("hb_trim", p + A((dx * (ex - .02), 0, 0)) - up * .06, q + A((dx * (ex - .02), 0, 0)) - up * .06, .035, .18, up, 1.2); Q = [p - up * .02, q - up * .02, q - up * .02 + A((dx * ex, 0, 0)), p - up * .02 + A((dx * ex, 0, 0))]; n = np.cross(Q[1] - Q[0], Q[3] - Q[0]); H.T.quad("hb_trim", *(Q if n[2] < 0 else Q[::-1]), 1.2)
    for c in (-3.6, 0, 3.6):                                             # dormers
        dy = .75; w = .82; z0 = ev + dy * math.tan(pt); dz = z0 + 1.55; dp = math.radians(42); pk = dz + w * math.tan(dp); Df = Face((c, dy, 0), (1, 0, 0), (0, -1, 0)); dh = [win(H, Df, 0, z0 + .85, .78, 1.2, c == 0, lites=((2, 1), (2, 1)), shade=.3, tight=True)]; flat(H.W, "hb_shake", Df, -w, w, z0 - .2, pk, dh, lambda v: (-w, w) if v <= dz else (-w + (v - dz) / math.tan(dp), w - (v - dz) / math.tan(dp)), .6)
        yr = lambda z: (z - ev - .14) / math.tan(pt) + .1
        for s in (-1, 1):
            Q = [(c + s * w, dy, z0 - .15), (c + s * w, yr(dz) + .1, dz), (c + s * w, dy, dz)]; Q = Q if s > 0 else [Q[1], Q[0], Q[2]]; H.W.face("hb_shake", Q, [(p[1], p[2]) for p in Q]); e, zz = w + .2, dz - .2 * math.tan(dp) + .08; P_ = [(c + s * e, dy - .3, zz), (c + s * e, yr(zz) + .15, zz), (c, yr(pk + .08) + .15, pk + .08), (c, dy - .3, pk + .08)]; roofplane(H, *(P_ if s > 0 else [P_[1], P_[0], P_[3], P_[2]])); rake(H, dy, [(c + s * e, zz - .02), (c, pk + .06)], .28)
    # portico
    py = -1.75; w = 1.75; deck(H, -w, w, py, 0, F1); t = F1 + 2.55
    for x in (-w + .15, w - .15): column(H.T, x, py + .17, F1, t, "round"); H.T.box("hb_trim", (x, -.05, (F1 + t) / 2), (.22, .1, t - F1), None, 1.0); rail(H.T, (x, py + .3), (x, -.1), F1)
    beamring(H, -w + .15, w - .15, py + .17, 0, t, t + .3); ceiling(H, -w, w, py + .1, 0, t + .1); zt = t + .32; pk = zt + .85
    for s in (-1, 1): P_ = [(s * (w + .3), py - .3, zt), (s * (w + .3), 0, zt), (0, 0, pk), (0, py - .3, pk)]; roofplane(H, *(P_ if s > 0 else [P_[1], P_[0], P_[3], P_[2]]), .8); rake(H, py + .06, [(s * (w + .3), zt - .02), (0, pk - .02)], .34)
    H.T.face("hb_shake", [(-w - .1, py + .05, zt), (w + .1, py + .05, zt), (0, py + .05, pk - .08)], [(0, 0), (2 * w, 0), (w, .8)]); steps(H, 0, 2.3, py, F1, conc=True, rails="iron"); flush(H, 0, -.9, t + .1); doorroom(H, f, -1.5, 1.5, F1, F1 + 2.6, True)
    for x in (-4.2, 4.2): chimney(H, x, D / 2 + .5, rg - 1.2, rg + 1.0)
    meters(H, fr, 1.2); downs(H, x0 + .15, 0, ev - .2, (0, -1)); downs(H, x1 - .15, 0, ev - .2, (0, -1)); return H


def house_E():
    """Triple-decker: flat roof, bracketed cornice, three stacked porches beside a full-height bay."""
    H = Plan("E", 53); x0, x1, D = -4.4, 4.4, 13.2; top = F1 + 3 * STY + .45; f = FRONT(); fl, fr, fb = sides(x0, x1, D); zs = [F1 + STY * i for i in range(3)]; foundation(H, x0, x1, D, F1 - .1); B = F1
    by = bay(H, f, .55, 4.25, .95, F1, w=.86, floors=3, h=1.65, lits=(None, True, False), cap=False, z_top=top - .55); hs = [by, door(H, f, -3.3, F1, lit=True), door(H, f, -2.1, F1)]
    hs += [q for i in (1, 2) for q in (door(H, f, -3.2, zs[i], num=False), win(H, f, -1.35, zs[i] + 1.42, .9, 1.6, i == 2))] + [win(H, f, -.55, F1 + 1.42, .7, 1.6, False)]
    clap(H.W, f, x0, x1, B, top, hs); L, R = sidewins(H, fl, fr, D, [z + 1.45 for z in zs]); clap(H.W, fl, -D, 0, B, top, L); clap(H.W, fr, 0, D, B, top, R); back_wall(H, fb, x0, x1, B, top, None, [z + 1.45 for z in zs]); corners(H, x0, x1, D, F1 - .05, top - .5)
    for g, a, b in ((f, x0, x1), (fl, -D, 0), (fr, 0, D)):              # cornice
        bx(H.T, "hb_trim", g, a - .02, b + .02, top - .62, top - .1, 0, .05, 1.2); H.T.sweep("hb_trim", [(0, 0), (.42, .0), (.42, .05), (.47, .09), (.52, .16), (.52, .2), (0, .24)], g.p(a - .0, top - .1), g.p(b + .0, top - .1), g.n, seg=1.4, miter=(1, 1))
        for u in np.arange(a + .3, b, .78 if g is f else 1.3): H.T.sweep("hb_trim", [(0, 0), (.06, 0), (.16, .14), (.34, .3), (.36, .4), (0, .4)], g.p(u - .06, top - .5, .05), g.p(u + .06, top - .5, .05), g.n, seg=None or 2)
    H.X.quad("lead", (x0 - .3, -.3, top + .1), (x1 + .3, -.3, top + .1), (x1 + .3, D + .1, top + .1), (x0 - .3, D + .1, top + .1), 2); fc = by
    # the bay's own cornice line
    H.T.box("hb_trim", (2.4, -.5, top - .33), (3.1, 1.0, .46), None, 1.0)
    py = -2.3; a, b = -4.2, .2
    for i, z in enumerate(zs):
        deck(H, x0, b + .1, py, 0, z, True, i == 0); t = z + STY - .32
        for c in (a, -1.55, b): column(H.T, c, py + .17, z, t, "square")
        if i: rail(H.T, (a + .12, py + .17), (-1.67, py + .17), z)
        rail(H.T, (-1.43, py + .17), (b - .12, py + .17), z); [rail(H.T, (x, py + .3), (x, -.02 if x < 0 else -.55), z) for x in (a, b)]; beamring(H, a, b, py + .17, 0, t, t + .3); ceiling(H, x0, b, py + .1, 0, t + .12)
    zt = zs[2] + STY - .02; H.T.box("hb_trim", ((a + b) / 2, py / 2 - .05, zt + .06), (b - a + .8, -py + .5, .14), None, 1.0); H.X.box("lead", ((a + b) / 2, py / 2 - .05, zt + .15), (b - a + .7, -py + .4, .05), None, 1.0)
    steps(H, -2.85, 1.9, py, F1); flush(H, -2.7, -1.2, F1 + STY - .2); flush(H, -2, -1.2, zs[1] + STY - .2, False); flush(H, -2, -1.2, zs[2] + STY - .2, False); doorroom(H, f, -3.9, -1.5, F1, F1 + 2.6, True); [doorroom(H, f, -3.8, -2.6, z, z + 2.6, False) for z in zs[1:]]; meters(H, fl, -2.2); dish(H, (x0, 3.4, zs[1] + 1.6), (-1, 0, 0)); chimney(H, 1.2, 8, top, top + 1.3); downs(H, x1, .3, top - .6, (1, 0)); return H


def house_F():
    """Gable-front with glazed sun porches on both floors, brick base, striped awning over the doors."""
    H = Plan("F", 67); x0, x1, D = -4.0, 4.0, 11.4; ev = F1 + 2 * STY + .22; pt = math.radians(35); rg = ev + 4.0 * math.tan(pt); f = FRONT(); fl, fr, fb = sides(x0, x1, D); z2 = F1 + STY; foundation(H, x0, x1, D, F1 - .1, "brick"); B = F1; cl = gable(ev, 4, pt)(x0, x1); q0, q1 = -3.7, 1.35
    hs = [door(H, f, 2.05, F1, w=.84, num=False), door(H, f, 3.2, F1, w=.84, lit=True), win(H, f, 2.65, z2 + 1.45, .95, 1.5, True, shut=True), (q0, q1, F1 - .1, z2 + 2.55)]; clap(H.W, f, x0, x1, B, rg - .06, hs + [win(H, f, 0, ev + 1.1, .9, 1.25, None, lites=((2, 2), 1), shut=True, tight=True)], cl, "hb_body", .15)
    L, R = sidewins(H, fl, fr, D, (F1 + 1.45, z2 + 1.45)); clap(H.W, fl, -D, 0, B, ev, L, None, "hb_body", .15); clap(H.W, fr, 0, D, B, ev, R, None, "hb_body", .15); back_wall(H, fb, x0, x1, B, rg - .1, cl); corners(H, x0, x1, D, F1 - .05, ev - .1)
    o = .36; ze = ev - o * math.tan(pt) + .14; zr = rg + .14; ya, yb = -.32, D + .32; roofplane(H, (x0 - o, yb, ze), (x0 - o, ya, ze), (0, ya, zr), (0, yb, zr)); roofplane(H, (x1 + o, ya, ze), (x1 + o, yb, ze), (0, yb, zr), (0, ya, zr))
    for y, dy in ((0, -1), (D, 1)): rake(H, y, [(x0 - o, ze - .03), (0, zr - .03)], .3, dy); rake(H, y, [(x1 + o, ze - .03), (0, zr - .03)], .3, dy)
    eave(H, fl, -D, 0, ev - .14, .36); eave(H, fr, 0, D, ev - .14, .36); chimney(H, 1.4, 6, rg - 1.8, rg + 1.0)
    # sun porch, two floors of ganged sash
    dp = 2.2; zt = z2 + 2.6; faces = ((Face((q0, -dp, 0), (1, 0, 0), (0, -1, 0)), q1 - q0, 4), (Face((q0, 0, 0), (0, -1, 0), (-1, 0, 0)), dp, 2), (Face((q1, -dp, 0), (0, 1, 0), (1, 0, 0)), dp, 2))
    for k, (g, W_, n) in enumerate(faces):
        hh = [win(H, g, W_ * (i + .5) / n, z + 1.6, W_ / n - .26, 1.35, False, lites=(1, 1), box=False) for z in (F1, z2) for i in range(n)]; clap(H.W, g, 0, W_, F1, zt, hh, None, "hb_body", .15); H.X.quad("brick", g.p(-.02, -1.5, .03), g.p(W_ + .02, -1.5, .03), g.p(W_ + .02, F1 + .02, .03), g.p(-.02, F1 + .02, .03), .9)
        for z in (F1, z2 - .12, zt - .2): bx(H.T, "hb_trim", g, -.03, W_ + .03, z, z + .2, 0, .045, 1.2)
    for x in (q0, q1): H.T.box("hb_trim", (x, -dp, (F1 + zt) / 2), (.13, .13, zt - F1), None, 1.2)
    for z, l in ((F1, True), (z2, False)):                               # one room per floor behind all that glass
        a, b, y0, y1 = q0 + .14, q1 - .14, -dp + .14, 1.2; m = "room_wall" if l else "room_dark"; H.R.quad(m, (a, y1, z), (b, y1, z), (b, y1, z + 2.5), (a, y1, z + 2.5), 1); H.R.quad(m, (a, 0, z), (a, y1, z), (a, y1, z + 2.5), (a, 0, z + 2.5), 1); H.R.quad(m, (b, y1, z), (b, 0, z), (b, 0, z + 2.5), (b, y1, z + 2.5), 1); H.R.quad("room_floor", (a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z), .9); H.R.quad("room_ceil", (a, y1, z + 2.5), (b, y1, z + 2.5), (b, y0, z + 2.5), (a, y0, z + 2.5), .9)
        for g, W_, n in faces: H.R.quad(m, g.p(W_, z, -.14), g.p(0, z, -.14), g.p(0, z + .9, -.14), g.p(W_, z + .9, -.14), 1.1)
        H.R.box("walnut", (-2.6, .5, z + .42), (1.6, .7, .12), None, None); H.R.box("walnut", (-2.6, .85, z + .7), (1.6, .14, .7), None, None); H.R.box("walnut", (-.3, -.6, z + .3), (.55, .55, .6), None, None); c = A((-.3, -.6, z + .98)); H.R.lathe("brass", c, [(.07, -.38), (.02, -.3), (.012, -.1)], 8)
        if l: H.R.lathe("lamp", c, [(.17, -.12), (.1, .12)], 12); H.lamps.append((-.3, -.95, z + 1.35))
        for x in (-3.0, -1.7, -.4): H.R.quad("shade", (x - .5, y0 + .02, z + (1.75 if x > -2 else 1.4)), (x + .5, y0 + .02, z + (1.75 if x > -2 else 1.4)), (x + .5, y0 + .02, z + 2.3), (x - .5, y0 + .02, z + 2.3), .9)
    ez = zt; a, b, c, d = (q0 - .35, -dp - .35, ez), (q1 + .35, -dp - .35, ez), (q1 + .35 - .5, 0, ez + .55), (q0 - .35 + .5, 0, ez + .55); H.T.box("hb_trim", ((q0 + q1) / 2, -dp / 2, ez - .05), (q1 - q0 + .7, dp + .7, .1), None, 1.2); roofplane(H, a, b, c, d); roofplane(H, (q0 - .35, 0, ez), a, d, d); roofplane(H, b, (q1 + .35, 0, ez), c, c)
    # entry: concrete stoop, iron rails, aluminium awning
    H.X.box("concrete", (2.72, -.75, F1 / 2 - .52), (2.6, 1.5, F1 + 1.0), None, .8); steps(H, 2.72, 2.3, -1.5, F1, conc=True, rails="iron"); az = F1 + 2.55; w0, w1 = 1.5, 3.95; n = 14
    for i in range(n):
        u, v = w0 + (w1 - w0) * i / n, w0 + (w1 - w0) * (i + 1) / n; m = "hb_accent" if i % 2 else "gutter"; dz = .02 * (i % 2); H.X.quad(m, (u, -1.45, az - .1 + dz), (v, -1.45, az - .1 + dz), (v, -.02, az + .42 + dz), (u, -.02, az + .42 + dz), .8); H.X.quad(m, (v, -1.45, az - .11 + dz), (u, -1.45, az - .11 + dz), (u, -.02, az + .41 + dz), (v, -.02, az + .41 + dz), .8); H.X.quad(m, (u, -1.45, az - .3), (v, -1.45, az - .3), (v, -1.45, az - .1 + dz), (u, -1.45, az - .1 + dz), None); H.X.quad(m, (v, -1.44, az - .3), (u, -1.44, az - .3), (u, -1.44, az - .1 + dz), (v, -1.44, az - .1 + dz), None)
    for x in (w0 + .04, w1 - .04): H.X.tube("iron", [(x, -1.42, az - .14), (x, -.03, az - .55)], .013, 6); H.X.tube("iron", [(x, -1.42, az - .12), (x, -.03, az + .38)], .013, 6)
    sconce(H, (2.63, 0, F1 + 1.8)); doorroom(H, f, 1.6, 3.7, F1, F1 + 2.6, True); meters(H, fr, 1.0); downs(H, x0, .2, ev - .2, (-1, 0)); dish(H, (x1, 2.6, z2 + 1.8), (1, 0, 0)); return H


def house_G():
    """One-car garage, gable to the front; at half size it does for a garden shed."""
    H = Plan("G", 71); x0, x1, D = -3.1, 3.1, 6.0; ev = 2.5; pt = math.radians(36); rg = ev + 3.1 * math.tan(pt); f = FRONT(); fl, fr, fb = sides(x0, x1, D); cl = gable(ev, 3.1, pt)(x0, x1); w = 1.35
    clap(H.W, f, x0, x1, .1, rg - .05, [(-w - .1, w + .1, 0, 2.3), win(H, f, 0, ev + .85, .6, .7, False, tight=True)], cl); clap(H.W, fb, x0, x1, .1, rg - .05, (), cl); hs = [win(H, g, s * 3.0, 1.45, .7, .9, False) for g, s in ((fl, -1), (fr, 1))]; clap(H.W, fl, -D, 0, .1, ev, hs[:1]); clap(H.W, fr, 0, D, .1, ev, hs[1:]); corners(H, x0, x1, D, .05, ev - .05)
    for a, b, c, d in ((-w - .12, -w, 0, 2.32), (w, w + .12, 0, 2.32), (-w - .12, w + .12, 2.2, 2.34)): bx(H.T, "hb_trim", f, a, b, c, d, 0, .04)
    for i in range(4):
        z = .04 + i * .54; bx(H.X, "hb_accent", f, -w, w, z, z + .52, -.09, -.05)
        for j in range(4): u = -w + .1 + j * .65; (bx(H.X, "hb_accent", f, u, u + .55, z + .09, z + .43, -.05, -.036) if i < 3 else (H.X.quad("black", f.p(u, z + .09, -.048), f.p(u + .55, z + .09, -.048), f.p(u + .55, z + .43, -.048), f.p(u, z + .43, -.048)), H.G.quad("glass", f.p(u, z + .09, -.044), f.p(u + .55, z + .09, -.044), f.p(u + .55, z + .43, -.044), f.p(u, z + .43, -.044))))
    o = .3; ze = ev - o * math.tan(pt) + .12; zr = rg + .12; ya, yb = -.28, D + .28; roofplane(H, (x0 - o, yb, ze), (x0 - o, ya, ze), (0, ya, zr), (0, yb, zr)); roofplane(H, (x1 + o, ya, ze), (x1 + o, yb, ze), (0, yb, zr), (0, ya, zr))
    for y, dy in ((0, -1), (D, 1)): rake(H, y, [(x0 - o, ze - .03), (0, zr - .03)], .26, dy); rake(H, y, [(x1 + o, ze - .03), (0, zr - .03)], .26, dy)
    for g, a, b in ((f, x0, x1), (fl, -D, 0), (fr, 0, D), (fb, x0, x1)): H.X.quad("concrete", g.p(a - .02, -1, .02), g.p(b + .02, -1, .02), g.p(b + .02, .12, .02), g.p(a - .02, .12, .02), 1)
    H.path.append((0, -.4, 2.4)); return H


HOUSES = dict(A=house_A, B=house_B, C=house_C, D=house_D, E=house_E, F=house_F, G=house_G)
if __name__ == "__main__":
    import time
    for k, fn in HOUSES.items():
        t = time.time(); H = fn(); print(k, sum(len(f) - 2 for p in H.parts for f in p.F), {p.name: sum(len(f) - 2 for f in p.F) for p in H.parts}, "lamps", len(H.lamps), H.path, round(time.time() - t, 1))
