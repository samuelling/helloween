"""Figures with a real body surface (BodyParts3D skin), simulated cloth and strand hair.
Only what shows outside the clothes is kept: head and neck, forearms and hands, calves and feet."""
import math, random, os
import numpy as np, bpy, bmesh
from scipy.spatial import cKDTree
import sdf as S, hq_lib as H, anat as AN
B = "/home/claude/scan/bp/isa_BP3D_4.0_obj_99/"


def _obj(n):
    V, F = [], []
    for l in open(B + n + ".obj"):
        if l[:2] == "v ": V.append([float(x) for x in l.split()[1:4]])
        elif l[:2] == "f ": F.append([int(x.split("/")[0]) - 1 for x in l.split()[1:4]])
    return AN._t(np.array(V, np.float32)), np.array(F, np.int32)
def skin(): return AN.cached("skin", lambda: _obj("FJ2810"))
def extra(n): return AN.cached("x" + n, lambda: _obj(n))
def crop(v, f, m):
    k = m[f].all(1); u, i = np.unique(f[k], return_inverse=True); return v[u], i.reshape(-1, 3).astype(np.int32)
_J = None
def J():
    global _J
    if _J is None: _J = AN.joints()
    return _J
def seg_d(P, a, b):
    ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(P - (a + t[:, None] * ab), axis=1), t


def arm_mask(v, s, start=.0):
    j = J(); a = j["sh" + s]; e, w, h = j["el" + s], j["wr" + s], j["ht" + s] + (j["ht" + s] - j["wr" + s]) * .1
    d1, t1 = seg_d(v, e, w); d2, _ = seg_d(v, w, h); return (d1 < .062) & (t1 > start) | (d2 < .085) & (v[:, 2] < w[2] + .02)


def soften(v):
    """Male scan -> neutral mannequin: narrower jaw and neck, smaller nose, calmer brow."""
    v = v.copy(); z, x, y = v[:, 2], v[:, 0], v[:, 1]
    sm = lambda q, a, b: np.clip((q - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((q - a) / (b - a), 0, 1))
    k = 1 - .13 * (1 - sm(z, 1.55, 1.66)); v[:, 0] = x * k; neck = 1 - sm(z, 1.5, 1.56); v[:, 0] *= 1 - .12 * neck * (np.abs(x) < .09)
    nose = np.exp(-((x / .02) ** 2)) * np.exp(-(((z - 1.625) / .022) ** 2)) * sm(-y, .118, .15); v[:, 1] += .012 * nose
    chin = np.exp(-((x / .035) ** 2)) * np.exp(-(((z - 1.553) / .018) ** 2)) * sm(-y, .09, .12); v[:, 1] += .006 * chin
    return v


def swing(v, s, out=.16, twist=1.15):
    """Arm hanging a little away from the body, palm turned toward the thigh."""
    j = J(); sh, e, w, h = (j[k + s] for k in ("sh", "el", "wr", "ht")); sg = 1 if s == "L" else -1
    t = np.clip(((v - e) @ (w - e)) / ((w - e) @ (w - e)), 0, 1); ax = (w - e) / np.linalg.norm(w - e); p = v - e; a = sg * twist * t
    c, q = np.cos(a)[:, None], np.sin(a)[:, None]; v = e + p * c + np.cross(ax, p) * q + ax * (p @ ax)[:, None] * (1 - c)
    c, q = math.cos(out * sg), math.sin(out * sg); R = np.array([[c, 0, -q], [0, 1, 0], [q, 0, c]]); return (v - sh) @ R.T + sh


def smock(zw, gown, seed, name, mat):
    """Loose gathered top with set-in sleeves (sculpted, so nothing clings)."""
    ng = 30 if gown else 24
    prof = [(.172, zw - .004), (.182, zw + .05), (.198, zw + .13), (.205, 1.30), (.203, 1.38), (.192, 1.435), (.155, 1.478), (.108, 1.502), (.086, 1.512)]
    body = S.revolve((0, .004, 0), prof, S.folds(ng, .0075, zw, 1.36, seed, .0012), sy=.74); body = S.sub(body, S.cone((0, -.012, 1.49), (0, -.03, 1.60), .070, .10), k=.006); ps = [body]
    for s in "LR":
        j = J(); sg = 1 if s == "L" else -1; sh, e, w = (swing(np.array([j[k + s]]), s)[0] for k in ("sh", "el", "wr")); a = sh * (.9, 1, 1) + (0, 0, -.022); d = (e - sh) / np.linalg.norm(e - sh)
        if gown:
            m = e + (w - e) * .42; sl = S.union(S.cone(a, e, .052, .070), S.cone(e, m, .072, .108), k=.03); sl = S.noisy(sl, .009, 11, 2, stretch=(1, 1, .22)); sl = S.sub(sl, S.cone(e + (w - e) * .12, m + (w - e) * .25, .058, .112), k=.004)
        else:
            q = a + d * .13; sl = S.union(S.cone(a, q, .054, .068), S.ellipsoid(a + d * .075, (.064, .066, .07)), k=.03); sl = S.noisy(sl, .006, 16, 2, stretch=(1, 1, .3)); sl = S.sub(sl, S.cone(a + d * .1, q + d * .1, .052, .062), k=.004)
        ps.append(sl)
    n = S.union(*ps, k=.028); n = S.noisy(n, .0045, 7, 3, stretch=(1, 1, .5)); return S.mesh(S.noisy(n, .0012, 45, 2), name + "_Bodice", .0052, [mat], target=11000)


def to_ob(v, f, name, mat, target=None): return S.mesh(S.MeshN(v, f), name, .001, [mat], target=target)


def outline(ob, z, n=200):
    """Smooth closed curve of a garment edge near height z, by angle."""
    v = np.array([q.co[:] for q in ob.data.vertices]); m = np.abs(v[:, 2] - z) < .02; p = v[m]; c = p[:, :2].mean(0); a = np.arctan2(p[:, 1] - c[1], p[:, 0] - c[0]); r = np.hypot(p[:, 0] - c[0], p[:, 1] - c[1])
    t = np.linspace(-math.pi, math.pi, n, endpoint=False); R = np.array([np.median(r[np.abs((a - q + math.pi) % (2 * math.pi) - math.pi) < .2]) if (np.abs((a - q + math.pi) % (2 * math.pi) - math.pi) < .2).any() else r.mean() for q in t]); R = (R + np.roll(R, 3) + np.roll(R, -3)) / 3; return c, t, R


def cloth_tube(name, rings, pin=1):
    n = len(rings[0]); V = np.concatenate(rings); F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rings) - 1) for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F); me.update(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); g = ob.vertex_groups.new(name="pin"); g.add(list(range(n * pin)), 1.0, "REPLACE"); return ob


def finish_cloth(ob, mat, thick=.003, tris=None):
    if tris: H.decimate(ob, tris)
    m = ob.modifiers.new("Sol", "SOLIDIFY"); m.thickness = thick; m.offset = -1; H.apply_mods(ob); H.set_mat(ob, mat); ob.data.shade_smooth(); return ob


def hair(v_body, head_c, L, seed, n=520, part=.0, veil=.35, seg=17):
    """Strand hair: ribbons leave a centre parting, hug the skull, then hang and rest on the shoulders."""
    rng = np.random.default_rng(seed); vb = v_body; tr = cKDTree(vb); cen = head_c
    hd = vb[(vb[:, 2] > cen[2] - .02)]; d = hd - cen; hl = cen[2] + .035 + .055 * np.clip(-d[:, 1] / .1, -1.6, 1) ; scalp = hd[(hd[:, 2] > hl) & ~((np.abs(hd[:, 0]) < .055) & (hd[:, 1] < cen[1] - .085) & (hd[:, 2] < cen[2] + .085))]
    back = vb[(vb[:, 1] > cen[1] + .02) & (vb[:, 2] > cen[2] - .06) & (vb[:, 2] < cen[2] + .05)]; pool = np.concatenate([scalp, scalp, back]); p = pool[rng.integers(0, len(pool), n)] + rng.normal(0, .003, (n, 3))
    out = p - cen; out /= np.linalg.norm(out, axis=1)[:, None]; side = np.sign(p[:, 0] - part + rng.normal(0, .004, n)); v = np.stack([side * .9, .25 + 0 * side, -.25 + 0 * side], 1); lay = rng.uniform(.004, .02, n); ln = L * rng.uniform(.72, 1.05, n); st = ln / seg
    wav = rng.uniform(0, 6.28, n); P = [p + out * lay[:, None]]; N = [out]; fr = (rng.random(n) < veil); fb = np.where((p[:, 1] < cen[1] - .01) | (rng.random(n) < .25), -1.0, 1.0)
    for i in range(seg):
        g = np.array((0, 0, -1.0)) * (.35 if i < 3 else .55); v = v * .72 + g + np.stack([.05 * np.sin(wav + i * .9), .04 * np.cos(wav * 1.7 + i * .7), 0 * wav], 1); v[:, 1] += np.where(fr & (i < 7), -.28, .03 if i < 5 else 0)
        low = (P[-1][:, 2] < cen[2] - .075); x = P[-1][:, 0]; v[:, 0] -= low * np.clip((x - np.clip(x, -.085, .085)) / .03, -1.2, 1.2) * .5; v[:, 1] += low * fb * .3 * (P[-1][:, 2] > cen[2] - .27)
        v /= np.linalg.norm(v, axis=1)[:, None]; q = P[-1] + v * st[:, None]
        for _ in range(2):                                            # stay outside head and shoulders
            dd, ix = tr.query(q, k=6); m = vb[ix].mean(1); o = q - m; on = np.linalg.norm(o, axis=1)[:, None] + 1e-9; c2 = q - np.where((q[:, 2] > cen[2] - .1)[:, None], cen, q - np.stack([.12 * q[:, 0] / .1, fb * .8, 0 * fb + .22], 1)); c2 /= np.linalg.norm(c2, axis=1)[:, None]; need = (1 - (q[:, 2] < cen[2] - .1) * (np.abs(q[:, 0]) > .095)) * np.maximum(0, lay + .004 - np.where((o * c2).sum(1) > 0, on[:, 0], -on[:, 0])); q = q + c2 * need[:, None]
        nn = q - np.array((0, 0, 0)) - np.stack([0 * q[:, 0], 0 * q[:, 0], q[:, 2]], 1); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-9; w = q - P[-1]; v = w / (np.linalg.norm(w, axis=1)[:, None] + 1e-9); P.append(q); N.append(nn)
    P = np.stack(P, 1); N = np.stack(N, 1); T = np.gradient(P, axis=1); T /= np.linalg.norm(T, axis=2)[..., None] + 1e-9; Bn = np.cross(T, N); Bn /= np.linalg.norm(Bn, axis=2)[..., None] + 1e-9
    W = rng.uniform(.0035, .0075, n)[:, None] * np.interp(np.linspace(0, 1, seg + 1), [0, .1, .6, 1], [.5, 1, .95, .12])[None]; tw = rng.normal(0, .5, n)[:, None, None]; Bn = Bn * np.cos(tw) + N * np.sin(tw) * .5
    A_, B_ = P - Bn * W[..., None], P + Bn * W[..., None]; k = seg + 1; V = np.stack([A_, B_], 2).reshape(-1, 3); F = [(s * k * 2 + i * 2, s * k * 2 + i * 2 + 1, s * k * 2 + i * 2 + 3, s * k * 2 + i * 2 + 2) for s in range(n) for i in range(seg)]; return V, F


def figure(M, name, h, style="dress", hair_len=.5, seed=0, cloth="dress", hair_key="hair", eyes=True, head_scale=1.0, frames=46, barefoot=True):
    """Builds at full anatomical size, then scales to height h. Returns (objects, info)."""
    v, f = skin(); v = v.copy(); j = J(); rnd = random.Random(seed); v = soften(v); gown = style == "gown"
    hc = np.array((0, -.02, 1.66))
    if head_scale != 1: t = np.clip((v[:, 2] - 1.49) / .06, 0, 1)[:, None]; v = v * (1 - t) + ((v - (0, -.01, 1.53)) * head_scale + (0, -.01, 1.53)) * t; hc = (hc - (0, -.01, 1.53)) * head_scale + (0, -.01, 1.53)
    zw = 1.12 if gown else 1.06; hem = .13 if gown else .5; objs = []; neck = 1.475
    parts = [crop(v, f, v[:, 2] > 1.43), crop(v, f, v[:, 2] < hem + .16)] + [(lambda q: (swing(q[0], s), q[1]))(crop(v, f, arm_mask(v, s) | (seg_d(v, j["sh" + s] + (j["el" + s] - j["sh" + s]) * (.8 if gown else .6), j["el" + s])[0] < .062))) for s in "LR"]
    for (a, b), t, n in zip(parts, (9000, 5000, 4200, 4200), ("Head", "Legs", "Hand_L", "Hand_R")): objs.append(to_ob(a, b, f"{name}_{n}", M["skin"], t))
    q = lambda a: soften(a) if head_scale == 1 else (soften(a) - (0, -.01, 1.53)) * head_scale + (0, -.01, 1.53)
    objs.append(to_ob(q(extra("FJ2811")[0]), extra("FJ2811")[1], name + "_Ears", M["skin"], 1400)); objs.append(to_ob(q(extra("FJ2814")[0]), extra("FJ2814")[1], name + "_Lips", M["lips"], 900))
    for n in ("FJ1317", "FJ1368"): objs.append(to_ob(*AN.simplify(q(extra(n)[0]), extra(n)[1], 500), name + "_Eye" + n[-1], M["eye_blank"]))
    # ---- clothes
    col = to_ob(*AN.simplify(*crop(v, f, (v[:, 2] < 1.45) & (np.abs(v[:, 0]) < .205) & ~arm_mask(v, "L") & ~arm_mask(v, "R")), 9000), "_col", M["skin"])
    bod = smock(zw, gown, seed, name, M[cloth])
    c, t, R = outline(bod, zw + .012, 220); ng = 30 if gown else 24; ph = rnd.uniform(0, 6); H_ = zw - hem; rows = 54 if gown else 34; rings = []
    for i in range(rows + 1):
        u = i / rows; flare = (.15 if gown else .15) * u ** .85 + .006; amp = (.004 + (.034 if gown else .026) * u ** .75); w = np.sin(t * ng + ph + 1.7 * np.sin(t * 2 + ph) + 1.1 * np.sin(t * 5 + 2 * ph)) * amp * (1 + .55 * np.sin(t * 7 + ph * 3)) + .35 * amp * np.sin(t * (ng // 2 - 1) + ph + 2 * u); rr = R + flare + w; rings.append(np.stack([c[0] + np.cos(t) * rr, c[1] + np.sin(t) * rr, np.full_like(t, zw + .01 - H_ * u)], 1))
    rings[0] = np.stack([c[0] + np.cos(t) * (R + .002), c[1] + np.sin(t) * (R + .002), np.full_like(t, zw + .012)], 1)
    sk = cloth_tube(name + "_Skirt", rings, 2); H.cloth_drape(sk, [], frames=frames, pin_group="pin", mass=.25, tension=16, bending=.12, quality=5, self_collide=False, thickness=.004, air=1.0); objs.append(finish_cloth(sk, M[cloth], .0025, 17000 if gown else 13000))
    # soft creases in the bodice, then a seam where skirt meets bodice
    objs.append(bod)
    band = [np.stack([c[0] + np.cos(t[::4]) * (R[::4] + o), c[1] + np.sin(t[::4]) * (R[::4] + o), np.full(55, zw + z)], 1) for o, z in ((.004, -.004), (.009, .0), (.009, .016), (.003, .022))]; bd = cloth_tube(name + "_Waistband", band); H.set_mat(bd, M[cloth]); bd.data.shade_smooth(); objs.append(bd)
    if gown:
        for i in range(4): z = 1.40 - i * .055; y = min(q.co.y for q in bod.data.vertices if abs(q.co.x) < .02 and abs(q.co.z - z) < .012); bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=.006, location=(0, y - .002, z)); o = bpy.context.object; o.scale = (1, .45, 1); o.name = f"{name}_Button{i}"; H.set_mat(o, M["bone"]); objs.append(o)
    bpy.data.objects.remove(col)
    if hair_len:
        bv = np.concatenate([v[(np.abs(v[:, 0]) < .24) & (v[:, 2] > 1.0)], np.array([q.co[:] for q in bod.data.vertices])]); V, F = hair(bv, hc + (0, .005, .0), hair_len, seed, n=560); me = bpy.data.meshes.new(name + "_Hair"); me.from_pydata(V.tolist(), [], F); me.update(); o = bpy.data.objects.new(name + "_Hair", me); bpy.context.scene.collection.objects.link(o); H.set_mat(o, M[hair_key]); o.data.shade_smooth()
        cap = crop(v, f, (v[:, 2] > hc[2] + .035 + .055 * np.clip(-(v[:, 1] - hc[1]) / .1, -1.6, 1)) & (v[:, 2] > 1.58)); nc = cap[0] - hc; cp = to_ob(cap[0] + nc / np.linalg.norm(nc, axis=1)[:, None] * .003, cap[1], name + "_Scalp", M[hair_key], 1500); objs += [o, cp]
    k = h / (1.785 + (head_scale - 1) * .25)
    from mathutils import Matrix
    for o in objs: o.data.transform(Matrix.Diagonal((k * (.96 if gown else .91), k, k, 1)) @ o.matrix_world); o.matrix_world = Matrix()
    return objs, {"hz": float(hc[2] * k), "k": k, "top": h, "hc": hc * k}


def real_hand(wr, d, nrm, length, side):
    """The scanned hand, wrist at wr, fingers along d, palm facing nrm. side: +1 left, -1 right."""
    j = J(); v, f = skin(); w, h = j["wrL"], j["htL"]; v, f = crop(v, f, (seg_d(v, w, h + (h - w) * .12)[0] < .085) & (v[:, 0] > .2) & (v[:, 2] < w[2] + .035)); v, f = AN.simplify(v, f, 5000)
    ax = (h - w) / np.linalg.norm(h - w); F = np.asarray(S.frame((0, 0, 0), ax, (0, -1, 0)), float); L = (v - w) @ F            # x = palm normal, z = fingers
    if side < 0: L[:, 1] *= -1; f = f[:, ::-1]
    G = np.asarray(S.frame((0, 0, 0), np.asarray(d, float), np.asarray(nrm, float)), float); return S.MeshN(L @ G.T * (length / .19) + np.asarray(wr, float), f)
