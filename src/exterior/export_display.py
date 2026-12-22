"""The 2026 display as one file: lighter copies of the finished props where they stand, and twelve posable skeletons."""
import sys, os, subprocess, json; sys.path.insert(0, "/home/claude/halloween/h2")
import bpy, display as DP
OUT = "/home/claude/webout"; bpy.ops.wm.read_factory_settings(use_empty=True)
KEEP = dict(stone_cairn=.42, mannequin_girl=.42, jawbone_girl=.45, horned_figure=.45, antler_stave=.6); done = {}; allo = []; LEAN = dict(Stave_1=(.05, .06), Stave_2=(-.03, -.04), Stave_3=(.04, .05), Stave_4=(-.05, .07))
for pid, name, x, y, z, rz, s in DP.ITEMS:
    if pid not in done:
        root, new = DP.load(pid); ms = [o for o in new if o.type == "MESH"]; seen = {}
        for o in ms:
            d = o.data
            if d in seen: continue
            n = len(d.polygons); seen[d] = 1
            if n > 400:                                               # simplify the shared mesh once
                t = bpy.data.objects.new("t", d.copy()); bpy.context.scene.collection.objects.link(t); m = t.modifiers.new("d", "DECIMATE"); m.ratio = KEEP[pid]; bpy.context.view_layer.objects.active = t; bpy.ops.object.select_all(action="DESELECT"); t.select_set(True); bpy.ops.object.modifier_apply(modifier="d"); nd = t.data; bpy.data.objects.remove(t)
                for q in ms:
                    if q.data == d: q.data = nd
        done[pid] = (root, new)
    else:
        r0, n0 = done[pid]; mp = {o: o.copy() for o in n0}
        for o, c in mp.items(): bpy.context.scene.collection.objects.link(c); c.parent = mp.get(o.parent); c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        root, new = mp[r0], list(mp.values())
    root.name = name; root.location = (x, y, DP.g(x, y) if z is None else z); root.rotation_mode = "XYZ"; root.rotation_euler = (*LEAN.get(name, (0, 0)), rz); root.scale = (s,) * 3; allo += new
    for o in new:
        if o is not root: o.name = f"{name}__{o.name.split('.')[0]}"
sk = DP.skeletons(21000)
for r, o in sk: allo += [r, o]
bpy.ops.object.select_all(action="DESELECT")
for o in allo: o.select_set(True)
bpy.ops.export_scene.gltf(filepath="/tmp/disp_raw.glb", use_selection=True, export_format="GLB", export_yup=True, export_animations=False, export_rest_position_armature=False, export_draco_mesh_compression_enable=False, export_vertex_color="NONE", export_image_format="JPEG", export_jpeg_quality=93)
subprocess.run([DP.GT, "webp", "/tmp/disp_raw.glb", "/tmp/disp_w.glb", "--quality", "82"], capture_output=True); r = subprocess.run([DP.GT, "meshopt", "/tmp/disp_w.glb", f"{OUT}/display.glb", "--level", "medium"], capture_output=True, text=True); print("DISP", os.path.getsize(f"{OUT}/display.glb") // 1024, "KB", r.stderr[-300:])
json.dump({r.name[:-4]: [round(r.location.x, 3), round(r.location.y, 3)] for r, o in sk}, open(f"{OUT}/spots.json", "w"))
