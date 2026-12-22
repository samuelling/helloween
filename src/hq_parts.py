"""Sculpted HQ building blocks shared by many props: skulls, bones, horns, hands, drapery."""
import bpy, math, random
from mathutils import Vector as V, Matrix, Euler
from lib import MB
import hq_lib as H


def _e(c, r, rot=(0, 0, 0), segs=(28, 16)):
    return H.ellipsoid(c, r, rot, segs=segs)


def _mirror(fn):
    return [fn(s) for s in (-1, 1)]


# ------------------------------------------------------------------ human skull
def human_skull(name="Skull", M=None, s=1.0, jaw_open=0.0, voxel=0.0022, target=22000, teeth=True, worn=False):
    """Life-size human skull (~19 cm long), face toward -Y, origin at the centre of the cranium.
    Returns a list of objects (skull+mandible fused shell, teeth)."""
    parts = []
    parts.append(_e((0, 0.012, 0.022), (0.069, 0.092, 0.064)))           # cranial vault (parietal width)
    parts.append(_e((0, -0.04, 0.018), (0.06, 0.055, 0.058)))            # frontal bone: steep forehead
    parts.append(_e((0, 0.06, -0.008), (0.05, 0.04, 0.05)))              # occipital bulge
    parts.append(_e((0, -0.074, -0.004), (0.054, 0.022, 0.014)))         # brow ridge
    parts.append(_e((0, -0.066, -0.03), (0.05, 0.03, 0.032)))            # mid-face plate (orbits sit in it)
    parts.append(_e((0, -0.074, -0.062), (0.036, 0.026, 0.026)))         # maxilla
    parts.append(_e((0, -0.084, -0.08), (0.028, 0.017, 0.012)))          # alveolar ridge
    for sx in (-1, 1):
        parts.append(_e((sx * 0.05, -0.062, -0.034), (0.017, 0.02, 0.02)))              # cheekbone
        parts.append(H.capsule((sx * 0.058, -0.05, -0.036), (sx * 0.064, 0.0, -0.034), 0.0065, 0.006))  # zygomatic arch
        parts.append(_e((sx * 0.056, 0.012, -0.045), (0.011, 0.014, 0.018)))           # mastoid
        parts.append(_e((sx * 0.052, -0.05, 0.0), (0.016, 0.03, 0.03)))                # temporal line / lateral orbit wall
    sk = H.fuse(parts, voxel * s, name + "_shell", smooth=3)
    cut = []
    for sx in (-1, 1):
        cut.append(_e((sx * 0.031, -0.092, -0.022), (0.019, 0.035, 0.017), (0.12, 0, -0.18 * sx)))   # orbit
        cut.append(_e((sx * 0.06, -0.022, -0.036), (0.008, 0.022, 0.011)))                         # under the arch
        cut.append(_e((sx * 0.046, 0.02, -0.03), (0.003, 0.004, 0.004)))                            # ear canal
    cut.append(_e((0, -0.1, -0.054), (0.0115, 0.03, 0.016), (0.2, 0, 0)))                           # nasal aperture
    cut.append(_e((0, 0.03, -0.07), (0.015, 0.02, 0.03)))                                          # foramen magnum
    H.carve(sk, cut)
    mp = []
    mp.append(_e((0, -0.082, -0.122), (0.024, 0.014, 0.014)))                                       # chin
    for sx in (-1, 1):
        mp.append(H.sweep([(sx * 0.01, -0.086, -0.112), (sx * 0.03, -0.068, -0.112), (sx * 0.047, -0.03, -0.114),
                           (sx * 0.05, -0.008, -0.112)], [0.013, 0.012, 0.011, 0.01], ring=12, flat=0.55, up=V((0, 0, 1))))
        mp.append(H.sweep([(sx * 0.05, -0.008, -0.114), (sx * 0.053, -0.006, -0.09), (sx * 0.056, 0.004, -0.06)],
                          [0.014, 0.013, 0.008], ring=12, flat=0.35, up=V((0, 0, 1))))
        mp.append(H.capsule((sx * 0.054, -0.012, -0.08), (sx * 0.05, -0.024, -0.062), 0.006, 0.004))   # coronoid
    jaw = H.fuse(mp, voxel * s, name + "_jaw", smooth=3)
    if jaw_open:
        piv = V((0, 0.004, -0.06))
        jaw.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(-jaw_open, 4, "X") @ Matrix.Translation(-piv)
    objs = [sk, jaw]
    for o in objs:
        H.displace(o, 0.0012 * s, 0.012 * s, depth=3)
        H.decimate(o, target // 2)
        H.set_mat(o, (M or {}).get("bone_old" if worn else "bone") or H.library()["bone"])
    if teeth:
        mb = MB()
        for row, z, ry, jaw_row in ((0, -0.088, -0.086, False), (1, -0.1, -0.083, True)):
            n = 14
            for i in range(n):
                a = math.pi * (i + 0.5) / n
                x = 0.026 * math.cos(a)
                y = ry - 0.012 * math.sin(a) + 0.024 * (1 - math.sin(a))
                w = 0.0036 if abs(x) < 0.012 else 0.0048
                hgt = 0.0085 if abs(x) < 0.015 else 0.0065
                zz = z + (-hgt / 2 if not jaw_row else hgt / 2) * 0.6
                mb.sphere((x * 1.02, y, zz), 1, (w, 0.0035, hgt * 0.55), (0, 0, -(a - math.pi / 2)), (10, 6))
        t = mb.obj(name + "_teeth", [(M or {}).get("tooth") or H.library()["tooth"]])
        objs.append(t)
    if s != 1.0:
        for o in objs:
            o.matrix_world = Matrix.Scale(s, 4) @ o.matrix_world
    return objs


def place(objs, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, parent=None):
    T = Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Scale(scale, 4)
    for o in objs:
        o.matrix_world = T @ o.matrix_world
        if parent:
            mw = o.matrix_world.copy(); o.parent = parent; o.matrix_world = mw
    return objs


def bake_into(objs):
    """Apply object transforms into the mesh (keeps world placement, identity matrix)."""
    for o in objs:
        o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
    return objs
