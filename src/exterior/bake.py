"""Bake light into the still geometry and export it for the site.
Three grey channels per vertex: R = red floodlight bounce, G = lamps, candles and lit rooms, B = open sky.
The page multiplies each by its own colour and slider, so the lighting stays adjustable."""
import sys, os, json, time, math, subprocess
sys.path.insert(0, "/home/claude/halloween/h2")
import numpy as np, bpy
import scene as SC, mats
OUT = "/home/claude/webout"; os.makedirs(OUT, exist_ok=True); GT = "/home/claude/tools/node_modules/.bin/gltf-transform"
t0 = time.time(); log = lambda *a: print("LOG", f"{time.time() - t0:.0f}s", *a, flush=True)
O = SC.assemble(9000); SC.setup(48, 100); s = bpy.context.scene
import street
REP = dict(A=12, B=0, C=1, D=14, E=5, F=3, G=17)                                                      # which copy of each design gets baked (lights on, real neighbours either side)
reps = [o for o in O["homes"] if any(o.name.startswith(f"Home_{n}_{k}_") for k, n in REP.items())]; log("homes", len(reps), [o.name for o in reps][::5])
still = O["house"] + O["yard"] + O["bits"] + O["models"] + O["street"] + reps
bpy.context.view_layer.update()
# ---------------------------------------------------------------- probes: one per distinct (point, facing) pair
P, NR, idx, base = [], [], [], 0
for o in still:
    me = o.data; nl = len(me.loops); mw = np.array(o.matrix_world); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
    vi = np.empty(nl, np.int64); me.loops.foreach_get("vertex_index", vi); ls = np.empty(len(me.polygons), np.int64); lt = ls.copy(); me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt); fi = np.repeat(np.arange(len(ls)), lt)
    cn = np.empty(nl * 3); me.corner_normals.foreach_get("vector", cn); rot = mw[:3, :3] / np.cbrt(abs(np.linalg.det(mw[:3, :3]))); cn = cn.reshape(-1, 3) @ rot.T; cen = np.stack([np.bincount(fi, co[vi][:, k]) / lt for k in range(3)], 1)
    d = cen[fi] - co[vi]; L = np.linalg.norm(d, axis=1)[:, None] + 1e-9; p = co[vi] + d * np.minimum(.22, .03 / L)
    if any(k in o.name for k in ("Leaves", "Grass", "Wreath", "Hanging", "Shrub")): p = cen[fi]; cn = np.tile((0, 0, 1.0), (nl, 1)) if "Grass" not in o.name else np.tile((0, -.5, .85), (nl, 1)); key = fi if "Tree" not in o.name else fi // 8
    else: key = np.unique(np.round(np.c_[co[vi] * 500, cn * 4]).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    n = key.max() + 1; c = np.bincount(key, minlength=n); ok = np.maximum(c, 1); pp = np.stack([np.bincount(key, p[:, k], n) / ok for k in range(3)], 1); nn = np.stack([np.bincount(key, cn[:, k], n) / ok for k in range(3)], 1); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-9
    P.append(pp); NR.append(nn); idx.append(key + base); base += n
P, NR = np.concatenate(P), np.concatenate(NR); log("probes", len(P), "loops", sum(map(len, idx)))
a = np.cross(NR, np.where(np.abs(NR[:, 2:]) < .9, (0, 0, 1.0), (1.0, 0, 0))); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(NR, a); c = P + NR * .004; e = .004; V = np.stack([c + a * e, c - a * e * .5 + b * e * .87, c - a * e * .5 - b * e * .87], 1).reshape(-1, 3)
me = bpy.data.meshes.new("probe"); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(len(V)); me.loops.foreach_set("vertex_index", np.arange(len(V))); me.polygons.add(len(P)); me.polygons.foreach_set("loop_start", np.arange(0, len(V), 3)); me.update(calc_edges=True)
pr = bpy.data.objects.new("probe", me); s.collection.objects.link(pr); m = bpy.data.materials.new("probe"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1, 1, 1, 1); m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1; m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0; me.materials.append(m)
for k in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow", "visible_camera"): setattr(pr, k, False)
at = me.color_attributes.new("L", "FLOAT_COLOR", "CORNER"); me.color_attributes.active_color = at; bpy.ops.object.select_all(action="DESELECT"); pr.select_set(True); bpy.context.view_layer.objects.active = pr; s.render.bake.target = "VERTEX_COLORS"; s.render.bake.use_pass_color = False


def emit(on):
    for k, q in mats.SPEC.items():
        if "emit" in q: bpy.data.materials[k].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = q["power"] if (on and k not in ("spotglass", "led_red")) else 0
def clear():
    for o in [o for o in s.objects if o.type == "LIGHT"]: bpy.data.objects.remove(o)
def run(name, direct, spp):
    f = f"{OUT}/pass_{name}.npy"
    if os.path.exists(f) and len(np.load(f)) == len(P): log("reuse", name); return np.load(f)
    s.cycles.samples = spp; s.render.bake.use_pass_direct = direct; s.render.bake.use_pass_indirect = True; bpy.ops.object.bake(type="DIFFUSE"); v = np.empty(len(V) * 4, np.float32); at.data.foreach_get("color", v); v = v.reshape(-1, 3, 4)[..., :3].mean(1); log(name, v.mean(0), np.quantile(v.max(1), (.5, .9, .99))); np.save(f, v); return v
w = bpy.data.worlds.new("k"); s.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]
bg.inputs[1].default_value = 0; emit(False); SC.lights(1, 0, 0, 0); red = run("red", False, 14)[:, 0]; clear()
emit(True); SC.lights(0, 1, 0, 0); warm = run("warm", True, 26); clear()
emit(False); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1; sky = run("sky", True, 26).mean(1)
# ---------------------------------------------------------------- the same house with nothing out for Halloween (candles, altar, figures and wreaths gone)
DECOR = [o for o in O["bits"] if not o.name.startswith(("Star_Lantern", "Hanging_Baskets"))] + [o for o in O["yard"] if o.name == "Red_Fixtures"]
for o in bpy.data.objects:
    if o.type == "MESH" and o is not pr and ((o not in still and o not in O['homes'] and o not in O['extras']) or o in DECOR): o.hide_render = True
log("hidden", sum(o.hide_render for o in bpy.data.objects))
emit(False); sky2 = run("sky_clean", True, 26).mean(1); bg.inputs[1].default_value = 0; emit(True); SC.lights(0, 1, 0, 0)
for o in [o for o in s.objects if o.type == "LIGHT" and o.name in ("Warm_0", "Warm_1", "Warm_2")]: bpy.data.objects.remove(o)
warm2 = run("warm_clean", True, 26); clear()
for o in bpy.data.objects: o.hide_render = False
warm = warm @ np.array((.45, .45, .1)); warm2 = warm2 @ np.array((.45, .45, .1))
R = dict(red=float(np.quantile(red, .997)), warm=float(np.quantile(warm, .985)), sky=1.0)                # range of each channel
enc = np.stack([np.sqrt(np.clip(red / R["red"], 0, 1)), np.sqrt(np.clip(warm / R["warm"], 0, 1)), np.sqrt(np.clip(sky, 0, 1))], 1).astype(np.float32); enc2 = np.stack([np.zeros(len(warm2)), np.sqrt(np.clip(warm2 / R["warm"], 0, 1)), np.sqrt(np.clip(sky2, 0, 1))], 1).astype(np.float32); np.savez(f"{OUT}/bake.npz", enc=enc, enc2=enc2)
bpy.data.objects.remove(pr); json.dump(R, open(f"{OUT}/light.json", "w")); log("ranges", R)
homes = {}
for o, ix in zip(still, idx):
    if o in reps:                                                # back to the drawing board: at the origin, unmirrored, with plain material names
        me = o.data.copy(); q = bpy.data.objects.new(o.name.split("_", 2)[2], me); s.collection.objects.link(q); homes.setdefault(q.name[0], []).append(q); ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); v = np.ones((len(ix), 4), np.float32); v[:, :3] = enc[ix]; v[:, 0] = 0; ca.data.foreach_set("color_srgb", v.ravel()); me.color_attributes.active_color = ca; me.color_attributes.render_color_index = 0; continue
    if o.data.users > 1: o.data = o.data.copy()
    ca = o.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); q = np.ones((len(ix), 4), np.float32); q[:, :3] = enc[ix]; ca.data.foreach_set("color_srgb", q.ravel()); cb = o.data.color_attributes.new("Clean", "BYTE_COLOR", "CORNER"); q = np.ones((len(ix), 4), np.float32); q[:, :3] = enc2[ix]; cb.data.foreach_set("color_srgb", q.ravel()); ca = o.data.color_attributes["Col"]; o.data.color_attributes.active_color = ca; o.data.color_attributes.render_color_index = 0


def gltf(objs, path, **k):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format="GLB", export_yup=True, export_apply=False, export_animations=False, export_draco_mesh_compression_enable=False, export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_tangents=False, **k)
def squash(src, dst, webp=True):
    if webp: subprocess.run([GT, "webp", src, src, "--quality", "82"], capture_output=True)
    r = subprocess.run([GT, "meshopt", src, dst, "--level", "medium", "--quantize-texcoord", "14", "--quantize-color", "8"], capture_output=True, text=True); log(dst, os.path.getsize(dst) // 1024 if os.path.exists(dst) else r.stderr[-500:], "KB")
# ---------------------------------------------------------------- still set: one mesh per material (rooms and removable bits kept apart)
blank = {k: bpy.data.materials.new("m_" + k) for k in mats.SPEC}
def merge(objs, prefix, by_obj=False):
    out = []; bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        for i, sl in enumerate(o.data.materials): o.data.materials[i] = blank.get(sl.name) or blank["trim"]
        o.select_set(True)
    if by_obj: return objs
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); j = bpy.context.view_layer.objects.active; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.separate(type="MATERIAL"); bpy.ops.object.mode_set(mode="OBJECT")
    for o in list(bpy.context.selected_objects):
        nm = o.data.materials[o.data.polygons[0].material_index].name[2:]
        for i in reversed(range(len(o.data.materials))):
            if o.data.materials[i].name != "m_" + nm: o.data.materials.pop(index=i)
        o.name = f"{prefix}{nm}"; o.data.name = o.name; out.append(o)
    return out
rooms = [o for o in O["house"] if o.name == "Room_Placeholder"]; rest = [o for o in O["house"] + O["yard"] if o.name not in ("Room_Placeholder", "Red_Fixtures")]; fix = [o for o in O["yard"] if o.name == "Red_Fixtures"]
A = merge(rooms, "Room_") + merge(rest, "S_") + merge(fix, "", True) + merge(O["bits"], "", True)
gltf(A, "/tmp/house_raw.glb", export_materials="EXPORT"); squash("/tmp/house_raw.glb", f"{OUT}/house.glb", False)
gltf(O["models"], "/tmp/models_raw.glb", export_image_format="JPEG", export_jpeg_quality=92); squash("/tmp/models_raw.glb", f"{OUT}/models.glb")
B = merge(O["street"], "B_"); gltf(B, "/tmp/street_raw.glb", export_materials="EXPORT"); squash("/tmp/street_raw.glb", f"{OUT}/street.glb", False)
split = [(k, [o for o in v if not o.name.endswith("Room")], [o for o in v if o.name.endswith("Room")]) for k, v in sorted(homes.items())]; HM = [q for k, a, r in split for q in merge(a, k + "__") + merge(r, k + "__Room_")]; gltf(HM, "/tmp/homes_raw.glb", export_materials="EXPORT"); squash("/tmp/homes_raw.glb", f"{OUT}/homes.glb", False)
import block
json.dump({"homes": [dict(k=p[0], x=round(q[0], 3), y=round(q[2], 3), z=round(-q[1], 3), turn=round(p[3], 4), mirror=bool(p[4]), paint=p[5], lit=bool(p[6]), s=p[7], path=[round(q[5], 2), round(-q[6], 2)]) for p in street.PLACE for q in (street.spot(p),)], "lamps": [[round(x, 2), round(z, 2), round(-y, 2)] for x, y, z in street.LAMPS],
           "shrubs": [[x, round(float(street.ground(x, y)) - .02, 3), -y, s] for x, y, s in street.SHRUBS], "cars": [[x, round(float(street.ground(x, y)) + .03, 3), -y, round(r, 3)] for x, y, r in street.CARS], "paint": SC.PAINT, "slots": SC.SLOT}, open(f"{OUT}/block.json", "w"), separators=(",", ":"))
json.dump({"tris": {o.name: len(o.data.polygons) for o in A}}, open(f"{OUT}/info.json", "w")); log("done")
