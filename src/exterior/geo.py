"""Board-by-board geometry kit: every face gets real-world UVs (metres) with the grain running along the board."""
import math, random
import numpy as np
A = np.array
rnd = random.Random(117)


def rot(ax, t):
    c, s = math.cos(t), math.sin(t)
    return {"x": A([[1, 0, 0], [0, c, -s], [0, s, c]]), "y": A([[c, 0, s], [0, 1, 0], [-s, 0, c]]), "z": A([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[ax]


class Part:
    """One named object; faces sorted into materials."""
    def __init__(self, name):
        self.name, self.V, self.F, self.U, self.M, self.mats = name, [], [], [], [], []

    def mi(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)

    def face(self, m, pts, uvs):
        o = len(self.V); self.V += [tuple(map(float, p)) for p in pts]; self.F.append(tuple(range(o, o + len(pts)))); self.U += [tuple(map(float, u)) for u in uvs]; self.M.append(self.mi(m))

    def grid(self, m, fn, nu, nv, uvf, flip=False):
        """fn(i/nu, j/nv) -> point; shared vertices so shading is smooth."""
        o = len(self.V); k = self.mi(m)
        P = [[fn(i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)]; Q = [[uvf(i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)]
        for r in P: self.V += [tuple(map(float, p)) for p in r]
        w = nu + 1
        for j in range(nv):
            for i in range(nu):
                ix = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
                if flip: ix = ix[::-1]
                self.F.append(tuple(o + a * w + b for a, b in ix)); self.U += [tuple(map(float, Q[a][b])) for a, b in ix]; self.M.append(k)

    def quad(self, m, a, b, c, d, seg=None, off=None):
        """a->b is the grain direction; seg = max edge length in metres (keeps baked light smooth)."""
        a, b, c, d = map(A, (a, b, c, d)); L = np.linalg.norm(b - a); H = np.linalg.norm(d - a)
        nu, nv = (1, 1) if not seg else (max(1, math.ceil(L / seg)), max(1, math.ceil(H / seg)))
        ou, ov = off if off is not None else (rnd.random() * 7, rnd.random() * 7)
        self.grid(m, lambda s, t: (a * (1 - s) + b * s) * (1 - t) + (d * (1 - s) + c * s) * t, nu, nv, lambda s, t: (ou + s * L, ov + t * H))

    def box(self, m, c, size, R=None, seg=.35, ch=0.0, skip=""):
        """Oriented board. ch = chamfer: worn edges are what catch the light on real lumber."""
        c = A(c, float); h = A(size, float) / 2; R = np.eye(3) if R is None else R; ax = int(np.argmax(size)); ou, ov = rnd.random() * 7, rnd.random() * 7
        P = lambda x, y, z: c + R @ A((x, y, z), float)
        ch = min(ch, h.min() * .8)
        for n in range(3):
            u, v = (n + 1) % 3, (n + 2) % 3
            g, w = (u, v) if (u == ax or (n == ax and h[u] >= h[v])) else (v, u)
            for s in (-1, 1):
                if "xyz"[n] + "-+"[s > 0] in skip.split(): continue
                def pt(a, b):
                    q = [0, 0, 0]; q[n] = s * h[n]; q[g] = a * (h[g] - ch); q[w] = b * (h[w] - ch); return P(*q)
                ng = max(1, math.ceil(2 * h[g] / seg)) if seg else 1; nw = max(1, math.ceil(2 * h[w] / seg)) if seg else 1
                right = (np.cross(np.eye(3)[g], np.eye(3)[w])[n] * s) < 0
                self.grid(m, lambda i, j: pt(2 * i - 1, 2 * j - 1), ng, nw, lambda i, j, k=n * 2 + (s > 0): (ou + 2 * h[g] * i, ov + k * .37 + 2 * h[w] * j), flip=right)
        if ch:
            for n in range(3):                                   # chamfer strips along each edge direction n
                u, v = (n + 1) % 3, (n + 2) % 3; ng = max(1, math.ceil(2 * h[n] / seg)) if seg else 1
                for su in (-1, 1):
                    for sv in (-1, 1):
                        def pt(t, k):
                            q = [0, 0, 0]; q[n] = t * (h[n] - ch); q[u] = su * (h[u] - (ch if k else 0)); q[v] = sv * (h[v] - (0 if k else ch)); return P(*q)
                        self.grid(m, lambda i, j: pt(2 * i - 1, j > .5), ng, 1, lambda i, j: (ou + 2 * h[n] * i, ov + 3 + j * ch * 1.4), flip=su * sv > 0) if True else 0

    def beam(self, m, a, b, w, t, up=(0, 0, 1), seg=.35, ch=0.0):
        """Board from a to b, w wide (perpendicular to up), t thick (along up)."""
        a, b = A(a, float), A(b, float); x = b - a; L = np.linalg.norm(x); x = x / L; y = np.cross(A(up, float), x); y /= np.linalg.norm(y); z = np.cross(x, y)
        self.box(m, (a + b) / 2, (L, w, t), np.stack([x, y, z], 1), seg, ch)

    def sweep(self, m, prof, a, b, out, up=(0, 0, 1), seg=.35, caps=True, miter=(0, 0)):
        """Moulding: 2D profile (out, up) pulled from a to b. miter = extra length per unit of 'out' at each end."""
        a, b, out, up = (A(q, float) for q in (a, b, out, up)); d = b - a; L = np.linalg.norm(d); d = d / L; n = max(1, math.ceil(L / seg)); ou = rnd.random() * 7
        cum = np.r_[0, np.cumsum([math.dist(p, q) for p, q in zip(prof[:-1], prof[1:])])]
        flip = np.dot(np.cross(d, out), up) > 0
        def pt(i, k):
            o, u = prof[k]; s = -miter[0] * o + (L + (miter[0] + miter[1]) * o) * i; return a + d * s + out * o + up * u
        for k in range(len(prof) - 1):
            self.grid(m, lambda i, j: pt(i, k + (j > .5)), n, 1, lambda i, j: (ou + L * i, cum[k + (j > .5)]), flip=flip)
        if caps:
            for e, fl in ((0, not flip), (1, flip)):
                ps = [pt(e, k) for k in range(len(prof))]; us = list(prof)
                self.face(m, ps if fl else ps[::-1], us if fl else us[::-1])

    def lathe(self, m, c, prof, seg=24, axis=None, squash=1.0):
        """prof = [(r, z)]; smooth around, creases come from the angle test at export."""
        c = A(c, float); R = np.eye(3) if axis is None else axis; cum = np.r_[0, np.cumsum([math.dist(p, q) for p, q in zip(prof[:-1], prof[1:])])]; ou = rnd.random() * 5
        rm = max(r for r, z in prof)
        self.grid(m, lambda i, j: c + R @ A((prof[round(j * (len(prof) - 1))][0] * math.cos(2 * math.pi * i), prof[round(j * (len(prof) - 1))][0] * math.sin(2 * math.pi * i) * squash, prof[round(j * (len(prof) - 1))][1])),
                  seg, len(prof) - 1, lambda i, j: (ou + cum[round(j * (len(prof) - 1))], i * 2 * math.pi * rm))

    def tube(self, m, pts, r, seg=8, taper=None):
        pts = [A(p, float) for p in pts]; n = len(pts); T = [pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)] for i in range(n)]; T = [t / (np.linalg.norm(t) + 1e-9) for t in T]
        nr = np.cross(T[0], (0, 0, 1.0)); nr = np.cross(T[0], (1.0, 0, 0)) if np.linalg.norm(nr) < .1 else nr; nr /= np.linalg.norm(nr); fr = []
        for t in T:
            nr = nr - t * (nr @ t); nr /= np.linalg.norm(nr); fr.append((nr, np.cross(t, nr)))
        rr = [r] * n if taper is None else taper; cum = np.r_[0, np.cumsum([np.linalg.norm(q - p) for p, q in zip(pts[:-1], pts[1:])])]; ou = rnd.random() * 5
        def f(i, j):
            k = round(j * (n - 1)); a = 2 * math.pi * i; return pts[k] + (fr[k][0] * math.cos(a) + fr[k][1] * math.sin(a)) * rr[k]
        self.grid(m, f, seg, n - 1, lambda i, j: (ou + cum[round(j * (n - 1))], i * 2 * math.pi * max(rr)))

    def obj(self, coll=None, auto=38):
        import bpy
        me = bpy.data.meshes.new(self.name); me.from_pydata(self.V, [], self.F)
        uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", A(self.U, np.float32).ravel())
        me.polygons.foreach_set("material_index", A(self.M, np.int32))
        for k in self.mats: me.materials.append(bpy.data.materials.get(k) or bpy.data.materials.new(k))
        me.update(); me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(auto))
        ob = bpy.data.objects.new(self.name, me); (coll or bpy.context.scene.collection).objects.link(ob); return ob


class Face:
    """Local frame on a wall: u along it, v up, d outward."""
    def __init__(s, o, u, n): s.o, s.u, s.n, s.v = A(o, float), A(u, float) / np.linalg.norm(u), A(n, float) / np.linalg.norm(n), A((0, 0, 1.0)); s.R = np.stack([s.u, -s.n, s.v], 1) if np.dot(np.cross(s.u, -s.n), s.v) > 0 else np.stack([s.u, s.n, s.v], 1)
    def p(s, a, b, d=0.0): return s.o + s.u * a + s.v * b + s.n * d
    def box(s, P, m, u0, u1, v0, v1, d0, d1, seg=.35, ch=0.0): P.box(m, s.p((u0 + u1) / 2, (v0 + v1) / 2, (d0 + d1) / 2), (u1 - u0, abs(d1 - d0), v1 - v0), s.R, seg, ch)
