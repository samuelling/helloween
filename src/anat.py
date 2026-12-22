"""Real anatomy: BodyParts3D bones (MRI-derived human skeleton, CC BY 4.0) and the Smithsonian white-tailed
deer skull (CC0), loaded as plain arrays in metres, facing -Y, Z up."""
import os, json, glob, collections, re, math
import numpy as np
SCAN = "/home/claude/scan"
CACHE = SCAN + "/anat.npz"


def _obj(p):
    V, F = [], []
    for l in open(p):
        if l.startswith("v "):
            V.append(l.split()[1:4])
        elif l.startswith("f "):
            i = [int(t.split("/")[0]) - 1 for t in l.split()[1:]]
            for k in range(1, len(i) - 1):
                F.append((i[0], i[k], i[k + 1]))
    V = np.array(V, np.float32); F = np.array(F, np.int32)
    u, inv = np.unique(np.round(V, 4), axis=0, return_inverse=True)      # weld
    F = inv.ravel()[F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return u.astype(np.float32), F.astype(np.int32)


def build_cache():
    names = json.load(open(SCAN + "/bones.json"))
    byel = collections.defaultdict(list)
    for l in open(SCAN + "/bp_isa.txt").read().splitlines()[1:]:
        a = l.split("\t"); byel[a[2]].append(a[1])
    for e, n in byel.items():
        c = [x for x in n if re.fullmatch(r"(left|right) \w+ costal cartilage", x)]
        if c: names[e] = c[0]
    d = {}
    for e, n in names.items():
        f = glob.glob(f"{SCAN}/bp/*/{e}.obj")[0]
        v, t = _obj(f)
        d[f"{n}|{e}|v"], d[f"{n}|{e}|f"] = v, t
    np.savez_compressed(CACHE, **d)


_D = None
def raw():
    global _D
    if _D is None:
        if not os.path.exists(CACHE): build_cache()
        z = np.load(CACHE); _D = {}
        for k in z.files:
            if k.endswith("|v"):
                n, e, _ = k.split("|"); _D[(n, e)] = (z[k], z[f"{n}|{e}|f"])
    return _D


# =================================================================== rig-ready human skeleton (metres)
K, DY, Z0 = 1.043e-3, 0.062, -70.48
def _t(v): return np.stack([v[:, 0] * K, v[:, 1] * K + DY, (v[:, 2] - Z0) * K], 1)

ORD = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth".split()
CARPALS = "capitate hamate lunate pisiform scaphoid trapezium trapezoid triquetral".split()
FING = ["thumb", "index finger", "middle finger", "ring finger", "little finger"]

def group_of(n):
    s = ".L" if "left" in n else ".R"
    if n in ("hyoid bone",) or "sesamoid" in n: return None
    if "tooth" in n: return "head:tooth"
    if n in ("mandible", "ethmoid", "frontal bone", "occipital bone", "sphenoid bone", "vomer") or re.search(
            r"(concha|lacrimal|maxilla|nasal|palatine|parietal|temporal|zygomatic)", n): return "head:bone"
    if n in ("atlas", "axis") or "cervical vertebra" in n: return "neck:bone"
    if "thoracic vertebra" in n: return ("spine:bone" if ("eleventh" in n or "twelfth" in n) else "chest:bone")
    if "lumbar" in n: return "spine:bone"
    if n == "sacrum" or "hip bone" in n: return "pelvis:bone"
    if "costal cartilage" in n: return "chest:cartilage"
    if " rib" in n or n == "zone of bone organ" or "clavicle" in n or "scapula" in n: return "chest:bone"
    if "humerus" in n: return "upper_arm" + s + ":bone"
    if "radius" in n or "ulna" in n: return "forearm" + s + ":bone"
    if "femur" in n: return "thigh" + s + ":bone"
    if "tibia" in n or "fibula" in n or "patella" in n: return ("shin" if "patella" not in n else "thigh") + s + ":bone"
    if "toe" in n or "metatarsal" in n or re.search(r"(calcaneus|cuboid|cuneiform|navicular|talus)", n): return "foot" + s + ":bone"
    if "phalanx" in n or "metacarpal" in n or any(c in n for c in CARPALS): return "hand" + s + ":bone"
    return None

def cat(ps):
    V, F, o = [], [], 0
    for v, f in ps:
        V.append(v); F.append(f + o); o += len(v)
    return np.concatenate(V), np.concatenate(F)

def one(name):
    return [(_t(v), f) for (n, e), (v, f) in raw().items() if n == name][0]

def _near(a, b):
    from scipy.spatial import cKDTree
    d, i = cKDTree(b).query(a); k = np.argsort(d)[:12]
    return (a[k].mean(0) + b[i[k]].mean(0)) / 2

def _rot(ax, th):
    ax = ax / np.linalg.norm(ax); c, s = math.cos(th), math.sin(th); x, y, z = ax
    return np.array([[c + x*x*(1-c), x*y*(1-c)-z*s, x*z*(1-c)+y*s], [y*x*(1-c)+z*s, c+y*y*(1-c), y*z*(1-c)-x*s],
                     [z*x*(1-c)-y*s, z*y*(1-c)+x*s, c+z*z*(1-c)]])

def hand_parts(side="left", curl=0.25):
    """Carpals, metacarpals and phalanges; fingers flexed joint by joint about real joint centres."""
    out = [one(f"{side} {c}") for c in CARPALS]
    palm_n = np.array((0, -1.0, 0))                   # scan rests palm-forward
    for i, fn in enumerate(FING):
        mc = one(f"{side} {ORD[i]} metacarpal bone")
        chain = [mc] + [one(f"{p} phalanx of {side} {fn}") for p in (("proximal", "distal") if i == 0 else ("proximal", "middle", "distal"))]
        js = [_near(chain[k][0], chain[k + 1][0]) for k in range(len(chain) - 1)]
        out.append(mc)
        Rs, t0 = np.eye(3), np.zeros(3)
        for k in range(1, len(chain)):
            v, f = chain[k]
            d = v.mean(0) - js[k - 1]; ax = np.cross(d, palm_n)
            a = curl * (0.75 if i == 0 else (0.8, 1.0, 0.7)[k - 1]) * (0.8 if i == 0 else 1)
            R1 = _rot(ax, a); j = js[k - 1]
            # accumulate: x' = Rs (R1 (x-j) + j) + t0
            t0 = Rs @ (j - R1 @ j) + t0; Rs = Rs @ R1
            out.append(((v @ Rs.T + t0).astype(np.float32), f))
    return out

_G = None
def groups(curl=0.25):
    G = {}
    for (n, e), (v, f) in raw().items():
        g = group_of(n)
        if g and not g.startswith("hand"): G.setdefault(g, []).append((_t(v), f))
    for s, side in ((".L", "left"), (".R", "right")): G["hand" + s + ":bone"] = hand_parts(side, curl)
    return {k: cat(v) for k, v in G.items()}

def joints():
    J = {}
    def ends(v, frac=0.04):
        z = v[:, 2]; lo, hi = np.quantile(z, frac), np.quantile(z, 1 - frac)
        return v[z <= lo].mean(0), v[z >= hi].mean(0)
    for s, side in (("L", "left"), ("R", "right")):
        hu, ul, ra, fe, ti, ta = (one(f"{side} {b}")[0] for b in ("humerus", "ulna", "radius", "femur", "tibia", "talus"))
        sx = 1 if s == "L" else -1
        J["sh" + s] = ends(hu, .06)[1]; J["el" + s] = _near(hu, np.concatenate([ul, ra]))
        J["wr" + s] = _near(ra, np.concatenate([one(f"{side} scaphoid")[0], one(f"{side} lunate")[0]]))
        J["ht" + s] = one(f"distal phalanx of {side} middle finger")[0].mean(0)
        top = fe[fe[:, 2] > np.quantile(fe[:, 2], .0) + 0.86 * np.ptp(fe[:, 2])]
        J["hip" + s] = top[top[:, 0] * sx < (top[:, 0] * sx).min() + 0.045].mean(0)
        J["kn" + s] = _near(fe, ti); J["an" + s] = _near(ti, ta); J["ft" + s] = one(f"distal phalanx of {side} second toe")[0].mean(0)
    vc = lambda n: one(n)[0].mean(0) * (0, 1, 1) + (0, -0.012, 0)
    J["pel"] = (J["hipL"] + J["hipR"]) / 2 * (0, 1, 1); J["l5"] = vc("fifth lumbar vertebra"); J["t10"] = vc("tenth thoracic vertebra")
    J["t1"] = vc("first thoracic vertebra"); J["c2"] = vc("atlas"); J["top"] = one("left parietal bone")[0]; J["top"] = np.array((0, J["c2"][1], J["top"][:, 2].max()))
    return J

def bones():
    J = joints(); t = lambda p: tuple(float(x) for x in p)
    B = {"pelvis": (t(J["pel"]), t(J["l5"]), None), "spine": (t(J["l5"]), t(J["t10"]), "pelvis"), "chest": (t(J["t10"]), t(J["t1"]), "spine"),
         "neck": (t(J["t1"]), t(J["c2"]), "chest"), "head": (t(J["c2"]), t(J["top"]), "neck")}
    for s in "LR":
        B.update({f"upper_arm.{s}": (t(J["sh"+s]), t(J["el"+s]), "chest"), f"forearm.{s}": (t(J["el"+s]), t(J["wr"+s]), f"upper_arm.{s}"),
                  f"hand.{s}": (t(J["wr"+s]), t(J["ht"+s]), f"forearm.{s}"), f"thigh.{s}": (t(J["hip"+s]), t(J["kn"+s]), "pelvis"),
                  f"shin.{s}": (t(J["kn"+s]), t(J["an"+s]), f"thigh.{s}"), f"foot.{s}": (t(J["an"+s]), t(J["ft"+s]), f"shin.{s}")})
    return B

# =================================================================== mesh nodes used in place of the SDF sculpts
def skull_part(which):
    """Skull space of hq_skull_sdf: origin at the cranium centre."""
    off = np.array((0, 0.082, -1.556), np.float32)
    ps = []
    for (n, e), (v, f) in raw().items():
        g = group_of(n)
        if g == "head:tooth":
            w = "tl" if "lower" in n else "tu"
        elif g == "head:bone":
            w = "jaw" if n == "mandible" else "cran"
        else: continue
        if w == which: ps.append((v * 1e-3 + off, f))
    return cat(ps)

def deer(which="skull"):
    import trimesh_lite as TL
    v, f = TL.glb(f"{SCAN}/si/deer{'' if which == 'skull' else 'jaw'}_d.glb")
    return v, f


# ------------------------------------------------------------------- cached, cleaned, decimated parts
def simplify(v, f, n):
    import fast_simplification as fs
    if len(f) <= n: return v, f
    a, b = fs.simplify(v.astype(np.float32), f.astype(np.int32), target_count=int(n)); return a, b.astype(np.int32)

def cull_hidden(v, f, rays=40, far=0.6):
    """Drop faces that no outside viewer can see (sinuses, inner braincase): fewer, better-spent triangles."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    bvh = BVHTree.FromPolygons(v.tolist(), f.tolist())
    p = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    rng = np.random.default_rng(1); D = rng.normal(size=(rays, 3)); D /= np.linalg.norm(D, axis=1)[:, None]
    keep = np.zeros(len(f), bool)
    for i in range(len(f)):
        o, m = p[i], n[i]
        for d in D:
            if d @ m < 0.05: continue
            if bvh.ray_cast(Vector(o + m * 2e-4 + d * 2e-4), Vector(d), far)[0] is None: keep[i] = True; break
    # grow by one ring so edges stay closed
    vv = np.zeros(len(v), bool); vv[f[keep].ravel()] = True
    f = f[vv[f].any(1)]; u, inv = np.unique(f, return_inverse=True)
    return v[u], inv.reshape(-1, 3).astype(np.int32)

def cached(key, fn):
    p = f"{SCAN}/cache_{key}.npz"
    if not os.path.exists(p):
        v, f = fn(); np.savez(p, v=v, f=f)
    d = np.load(p); return d["v"], d["f"]

def cranium(): return cached("cran", lambda: simplify(*cull_hidden(*skull_part("cran")), 60000))
def deer_bone():
    """Deer skull in the builders' frame: metres at k=1, faces -Y, braincase near the origin."""
    def go():
        v, f = simplify(*deer("skull"), 60000)
        w = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
        return w, f
    return cached("deer", go)
def vertebra(): return cached("vert", lambda: simplify(*one("ninth thoracic vertebra"), 2600))
def femur(): return cached("fem", lambda: one("left femur"))
def forearm_mesh():
    return cached("fore", lambda: cat([one("left radius"), one("left ulna")]))
