"""Read POSITION + indices from a simple GLB (after gltf-transform copy)."""
import json, struct, numpy as np
def glb(p):
    b = open(p, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); bin_ = b[28 + n:]
    def acc(i):
        a = j["accessors"][i]; bv = j["bufferViews"][a["bufferView"]]; o = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a["componentType"]]; c = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
        st = bv.get("byteStride", 0)
        if st and st != c * dt().nbytes:
            raw = np.frombuffer(bin_, np.uint8, a["count"] * st - (st - c * dt().nbytes), o)
            idx = np.arange(a["count"])[:, None] * st + np.arange(c * dt().nbytes)
            return raw[idx].copy().view(dt).reshape(-1, c)
        return np.frombuffer(bin_, dt, a["count"] * c, o).reshape(-1, c)
    pr = j["meshes"][0]["primitives"][0]
    v = acc(pr["attributes"]["POSITION"]).astype(np.float64); f = acc(pr["indices"]).reshape(-1, 3).astype(np.int32)
    k = np.round(v / np.ptp(v, 0).max() * 2e5).astype(np.int64); u, ix, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    f = inv.ravel()[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    return v[ix].astype(np.float32), f.astype(np.int32)
