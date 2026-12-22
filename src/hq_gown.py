"""The nightgown from IMG_0135 and IMG_0137: thin cotton, sloped shoulders, a seam under the bust, long loose sleeves,
a skirt that hangs in a few wide folds, and a hem and cuffs that curl. Skirt and sleeves are simulated; the top is sculpted."""
import math, random
import numpy as np, bpy
from mathutils import Matrix
import sdf as S, hq_lib as H, anat as AN, hq_figure as FG
SLIM = .885


def slim(p):
    """The scan is a broad-shouldered man; she isn't. Narrow everything below the neck."""
    p = np.array(p, float); t = np.clip((1.53 - p[..., 2]) / .07, 0, 1); p[..., 0] *= 1 - (1 - SLIM) * t * t * (3 - 2 * t); return p
def ip(z, *kv): k = np.array(kv, float); o = np.argsort(k[:, 0]); return np.interp(z, k[o, 0], k[o, 1])


def bodice(sh, seam):
    """Loft of soft ovals, narrow and sloping at the shoulder, bloused a little over the seam."""
    A = ((1.17, .136), (seam, .139), (seam + .03, .150), (1.29, .153), (1.35, .150), (1.40, .146), (1.43, .143), (1.455, .132), (1.475, .113), (1.495, .089), (1.515, .070), (1.54, .064))
    Fr = ((1.17, .118), (seam, .121), (seam + .03, .136), (1.29, .146), (1.35, .136), (1.40, .116), (1.44, .094), (1.475, .078), (1.52, .066)); Bk = ((1.17, .082), (seam, .085), (seam + .03, .094), (1.32, .106), (1.40, .104), (1.45, .090), (1.48, .076), (1.52, .064))
    def f(P):
        z = P[:, 2]; a = ip(z, *A); x, y = P[:, 0], P[:, 1] + .016; b = np.where(y < 0, ip(z, *Fr), ip(z, *Bk)); q = 2.25; r = (np.abs(x / a) ** q + np.abs(y / b) ** q) ** (1 / q); t = np.arctan2(y, x)
        g = .0034 * np.clip(1 - (z - seam) / .085, 0, 1) ** 1.3 * np.sin(38 * t + 2.2 * np.sin(3 * t)) + .0026 * np.clip((z - 1.405) / .06, 0, 1) * np.sin(30 * t + 1.6 * np.sin(4 * t))       # gathers let out above the seam and under the neckline
        d = (r - 1) * np.minimum(a, b) * .85 - g; return np.maximum(d, seam - .012 - z)
    n = S.N(f, np.array((-.26, -.26, seam - .06)), np.array((.26, .22, 1.62)), .05); caps = []
    for s in "LR": a, d, _ = sh[s]; caps.append(S.cone(a - d * .02, a + d * .085, .051, .0565))
    n = S.union(n, *caps, k=.034); n = S.noisy(n, .0052, 9, 3, stretch=(1.0, 1, .55)); n = S.noisy(n, .0018, 26, 3, stretch=(.8, 1, .7))
    n = S.sub(n, S.cone((0, -.075, 1.468), (0, -.095, 1.60), .062, .10), S.cone((0, .005, 1.495), (0, .005, 1.62), .066, .070), k=.004)
    for s in "LR": a, d, _ = sh[s]; n = S.sub(n, S.cone(a + d * .078, a + d * .16, .051, .056), k=.003)
    return n


def curl(co, nc, rows, depth, amp, wave, seed, normal):
    """Curl the last few centimetres of a cloth tube the way an overlocked edge does."""
    r = random.Random(seed); P = co.reshape(-1, nc, 3); hem = P[-1]; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([hem, hem[:1]]), axis=0), axis=1))]); L = s[-1]; n = max(6, round(L / wave)); s = s[:-1] / L * 2 * math.pi
    ph = s * n + 1.4 * np.sin(s * 3 + r.random() * 6) + .9 * np.sin(s * 7 + r.random() * 6); m = .55 + .45 * np.sin(s * 5 + r.random() * 6)
    tl = np.linalg.norm(P - P[-1:], axis=2); w = np.clip(1 - tl / depth, 0, 1) ** 1.7; return (P + normal(P) * (w * amp * m * np.sin(ph))[..., None] + np.array((0, 0, 1.0)) * (w * amp * .45 * m * np.cos(ph))[..., None]).reshape(-1, 3)


_T = [0]
def lap(n):
    import time; print("GOWN", n, round(time.time() - _T[0]), "s", flush=True); _T[0] = time.time()


def refine(o, nc, rows):
    """Twice the resolution on a smooth surface, keeping the ring-by-ring vertex order."""
    from scipy.ndimage import zoom
    P = np.array([q.co[:] for q in o.data.vertices]).reshape(rows + 1, nc, 3); from scipy.interpolate import CubicSpline
    th = np.arange(nc + 1); A = CubicSpline(th, np.concatenate([P, P[:, :1]], 1), axis=1, bc_type="periodic")(np.arange(nc * 2) / 2); B = CubicSpline(np.arange(rows + 1), A, axis=0)(np.arange(rows * 2 + 1) / 2); m, n = rows * 2 + 1, nc * 2
    me = bpy.data.meshes.new(o.name); me.from_pydata(B.reshape(-1, 3).tolist(), [], [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)]); me.update(); o.data = me; o.vertex_groups.clear(); return n, rows * 2


def effect(kind, **k):
    bpy.ops.object.effector_add(type=kind, location=k.pop("loc", (0, 0, 0)), rotation=k.pop("rot", (0, 0, 0))); o = bpy.context.object
    for a, b in k.items(): setattr(o.field, a, b)
    return o


def figure(M, name, h, hair_len=.42, seed=5, hair_key="hair", seam=1.215):
    lap("start"); v, f = FG.skin(); v = FG.soften(v.copy()); j = FG.J(); hc = np.array((0, -.02, 1.66)); objs = []; mat = M["voile"]; OUT = .035; r = random.Random(seed)
    arm = {s: FG.crop(v, f, FG.arm_mask(v, s) | (FG.seg_d(v, j["sh" + s] + (j["el" + s] - j["sh" + s]) * .35, j["el" + s])[0] < .062)) for s in "LR"}; arm = {s: (slim(FG.swing(a[0], s, OUT)), a[1]) for s, a in arm.items()}
    # what shows: head and throat, forearms and hands, calves and feet
    for (a, b), t, n in ((FG.crop(slim(v), f, (v[:, 2] > 1.42) & ((np.abs(v[:, 0]) < .088) | (v[:, 2] > 1.53))), 9000, "Head"), (FG.crop(slim(v), f, v[:, 2] < .62), 6000, "Legs")): objs.append(FG.to_ob(a, b, f"{name}_{n}", M["skin"], t))
    for s in "LR":
        a, b = arm[s]; e = slim(FG.swing(np.array([j["el" + s]]), s, OUT))[0]; objs.append(FG.to_ob(*FG.crop(a, b, a[:, 2] < e[2] - .02), f"{name}_Hand_{s}", M["skin"], 4200))
    for n, o_, mt, t in (("FJ2811", "_Ears", "skin", 1400), ("FJ2814", "_Lips", "lips", 900)): objs.append(FG.to_ob(slim(FG.soften(FG.extra(n)[0])), FG.extra(n)[1], name + o_, M[mt], t))
    for n in ("FJ1317", "FJ1368"): objs.append(FG.to_ob(*AN.simplify(FG.extra(n)[0], FG.extra(n)[1], 500), name + "_Eye" + n[-1], M["eye_blank"]))
    sh = {}
    for s in "LR":
        p, e, w = (slim(FG.swing(np.array([j[k + s]]), s, OUT))[0] for k in ("sh", "el", "wr")); a = p * (.86, 1, 1) + (0, 0, -.044); d = (e - a) / np.linalg.norm(e - a); sh[s] = (a, d, (e, w))
    bod = S.mesh(bodice(sh, seam), name + "_Bodice", .0042, [mat], target=17000); objs.append(bod); lap("top")
    # ---- colliders: her body from the hips down, and her arms
    m = (v[:, 2] < 1.24) & ~FG.arm_mask(v, "L") & ~FG.arm_mask(v, "R") & (np.abs(v[:, 0]) < .205); lv = slim(v); lv[:, 1] *= .94; legs = FG.to_ob(*AN.simplify(*FG.crop(lv, f, m), 7000), "_legs", M["skin"]); arms = {}
    # ---- skirt: cut as a flared cone, then left to fall
    c, t, R = FG.outline(bod, seam + .004, 240); nc, rows = 240, 70; ph = r.uniform(0, 6); a1, a2, a3 = (r.uniform(0, 6.28) for _ in range(3)); rings = []
    hem = .245 + .024 * np.sin(2 * t + 1.2) + .022 * np.sin(3 * t + ph) + .010 * np.sin(5 * t + 1) - .035 * np.abs(np.cos(t)) ** 2                     # longer at the sides, never level
    for i in range(rows + 1):
        u = i / rows; z = seam + .006 - (seam - hem) * u; drift = .16 * math.sin(2.1 * u + ph)
        tw = t + drift + .26 * np.sin(2 * t + a1) + .12 * np.sin(5 * t + a2 + 1.1 * u) + .05 * np.sin(3 * t + 4 * u + a3)                                  # folds wander and are never evenly spaced
        grow = np.clip((u - .10 - .20 * (.5 + .5 * np.sin(4 * t + a1))) / .9, 0, 1) ** 1.1; wide = .45 + .55 * (.5 + .5 * np.sin(3 * t + a2) * np.cos(2 * t + a3 + u))          # each starts at its own height, some hardly at all
        big = np.abs(np.sin(5.5 * tw)) ** .85 - .60; side = np.abs(np.cos(t)); hip = math.exp(-((u - .24) / .16) ** 2)
        rr = R + .001 + (.008 + .016 * side) * min(1, u * 5) ** .8 + .006 * hip * side + (.050 + .036 * side) * u ** 1.25 + .072 * grow * wide * big + .0074 * np.sin(11 * tw + 3 * u + a3) * min(1, u * 5) * (1 - .4 * u) + .0036 * np.sin(48 * t + 2 * np.sin(3 * t)) * min(1, i / 2) * max(0, 1 - u * 5.5) ** 1.2
        rr = rr + .0042 * np.sin(9 * u * 2.2 + 3 * np.sin(2 * t + a2) + 4 * t) * np.sin(3 * t + a1 + 3 * u) * min(1, u * 4)                                    # faint creases running across, from being folded in a box all year
        rings.append(np.stack([c[0] + np.cos(t) * rr + .022 * u ** 2, c[1] + np.sin(t) * rr - .012 * u ** 2, z], 1))
    sk = FG.cloth_tube(name + "_Skirt", rings, 2)
    co = np.array([q.co[:] for q in sk.data.vertices]); nrm = lambda P: (lambda q: q / (np.linalg.norm(q, axis=2)[..., None] + 1e-9))(np.cross(np.roll(P, -1, 1) - np.roll(P, 1, 1), np.gradient(P, axis=0)))
    co = curl(co, nc, rows, .15, .026, .135, seed, nrm); co = curl(co, nc, rows, .045, .0065, .047, seed + 9, nrm); sk.data.vertices.foreach_set("co", co.ravel()); sk.data.update(); objs.append(FG.finish_cloth(sk, mat, .0016, 15000))
    # ---- sleeves, set into the armhole
    for s in "LR":
        a, d, (e, w) = sh[s]; end = e + (w - e) * .90; P0 = a + d * .058; path = S._catmull(np.array([P0, a + d * .16, e + (end - e) * .04, end]), 20) if hasattr(S, "_catmull") else None; path = np.asarray(path, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); q = np.linspace(0, L[-1], 30); C = np.stack([np.interp(q, L, path[:, i]) for i in range(3)], 1); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
        sg = 1 if s == "L" else -1; n3, m3 = 128, 72; q = np.linspace(0, L[-1], m3 + 1); C = np.stack([np.interp(q, L, path[:, i]) for i in range(3)], 1); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; th = np.linspace(0, 2 * math.pi, n3, endpoint=False); rg = []; p1, p2, p3 = (r.uniform(0, 6.28) for _ in range(3))
        for i in range(m3 + 1):
            u = i / m3; X = np.cross(T[i], (0, 1, 0)); X /= np.linalg.norm(X); Y = np.cross(T[i], X); tw = th + .35 * np.sin(th * 2 + p1) + .9 * u * math.sin(p2); rad = (.0560 + .008 * min(1, u * 5) + .020 * u ** 2.2) * (1 - .12 * np.abs(np.cos(th)))
            fold = (.017 * u ** .8 + .003) * (np.abs(np.sin(3.5 * tw + 1.2 * u)) ** .8 - .6) * (.6 + .4 * np.sin(th + p3)); sag = .0062 * math.exp(-((u - .55) / .17) ** 2) * np.sin(6.5 * math.pi * u * 2.4 + 1.6 * np.sin(th + p2)) * (.5 + .5 * np.cos(th - p3))      # long folds, and creases where the elbow lets it collapse
            rr = rad + fold + sag + .0022 * np.sin(22 * th + 1.5 * np.sin(2 * th)) * max(0, 1 - u * 5) * min(1, i / 3); rg.append(C[i] + (np.cos(th) * rr)[:, None] * X + (np.sin(th) * rr)[:, None] * Y + np.array((0, .010 * u ** 2, -.004 * math.sin(u * 3))))
        o = FG.cloth_tube(f"{name}_Sleeve_{s}", rg, 2)
        co = np.array([q_.co[:] for q_ in o.data.vertices]); co = curl(co, n3, m3, .055, .011, .062, seed + 3, nrm); o.data.vertices.foreach_set("co", co.ravel()); o.data.update(); objs.append(FG.finish_cloth(o, mat, .0016, 4500))
    for o in [legs, *arms.values()]: bpy.data.objects.remove(o)
    # ---- the seam under the bust, covered buttons and a narrow neck binding
    tt = t[::3]; Rt = R[::3]; bd = FG.cloth_tube(name + "_Seam", [np.stack([c[0] + np.cos(tt) * (Rt + o_), c[1] + np.sin(tt) * (Rt + o_), np.full(len(tt), seam + z)], 1) for o_, z in ((.001, -.003), (.0045, .001), (.0048, .006), (.001, .011))]); H.set_mat(bd, mat); bd.data.shade_smooth(); objs.append(bd)
    for i in range(4):
        z = 1.415 - i * .045; y = min((q.co.y for q in bod.data.vertices if abs(q.co.x) < .016 and abs(q.co.z - z) < .010), default=-.13); bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=.0048, location=(0, y - .001, z)); o = bpy.context.object; o.scale = (1, .45, 1); o.name = f"{name}_Button{i}"; H.set_mat(o, mat); objs.append(o)
    bv = np.concatenate([slim(v[(np.abs(v[:, 0]) < .24) & (v[:, 2] > 1.0)]), np.array([q.co[:] for q in bod.data.vertices])]); V, F = FG.hair(bv, hc + (0, .005, 0), hair_len, seed, n=560); ax = np.abs(V[:, 0]); lo = np.clip((hc[2] - .07 - V[:, 2]) / .08, 0, 1); V[:, 0] = np.sign(V[:, 0]) * (ax - lo * np.clip(ax - .088, 0, 1) * .80); me = bpy.data.meshes.new(name + "_Hair"); me.from_pydata(V.tolist(), [], F); me.update(); o = bpy.data.objects.new(name + "_Hair", me); bpy.context.scene.collection.objects.link(o); H.set_mat(o, M[hair_key]); o.data.shade_smooth()
    cap = FG.crop(v, f, (v[:, 2] > hc[2] + .035 + .055 * np.clip(-(v[:, 1] - hc[1]) / .1, -1.6, 1)) & (v[:, 2] > 1.58)); nn = cap[0] - hc; objs += [o, FG.to_ob(cap[0] + nn / np.linalg.norm(nn, axis=1)[:, None] * .003, cap[1], name + "_Scalp", M[hair_key], 1500)]
    k = h / 1.785
    for o in objs: o.data.transform(Matrix.Diagonal((k, k, k, 1)) @ o.matrix_world); o.matrix_world = Matrix()
    return objs, {"hz": float(hc[2] * k), "k": k, "top": h, "hc": hc * k}
