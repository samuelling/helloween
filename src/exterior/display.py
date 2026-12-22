"""The 2026 display: where every prop stands, plus the small porch pieces that are built in place."""
import sys, math, random, json, os, subprocess
sys.path.insert(0, "/home/claude/halloween"); sys.path.insert(0, "/home/claude/halloween/h2")
import numpy as np, bpy
from mathutils import Vector as V, Matrix, Euler
from geo import *
import yard as Y
HQ = "/home/claude/hq2"; GT = "/home/claude/tools/node_modules/.bin/gltf-transform"
CAIRN = V((-3.3, -5.3, 0))
# Ten worshippers kneeling round the altar, facing it (IMG_0134, IMG_0140): angle, pose, bow
CIRC = [(8, "pray", .10), (43, "pray", .30), (76, "pray_heels", .22), (108, "pray", .16), (141, "pray_heels", .34), (178, "pray", .24), (214, "pray_heels", .14), (250, "pray", .36), (286, "pray_heels", .26), (324, "pray", .18)]
g = lambda x, y: float(Y.ground(x, y))
# id, object name (matched by the decorator's "Originals" switches), x, y, z, heading, scale
ITEMS = [("stone_cairn", "Cairn_Pile", -3.3, -5.3, None, 0, 1), ("mannequin_girl", "Girl_Left_LongHair", -4.5, -3.45, None, .15, 1), ("jawbone_girl", "Girl_Center_Jawbone", -3.3, -3.3, None, 0, 1), ("mannequin_girl", "Girl_Right_LongHair", -2.1, -3.45, None, -.15, 1.015),
         ("antler_stave", "Stave_1", -5.85, -4.55, None, .4, 1), ("antler_stave", "Stave_2", -4.0, -3.15, None, .1, 1.05), ("antler_stave", "Stave_3", -1.55, -3.3, None, -.15, 1.05), ("antler_stave", "Stave_4", -.75, -5.9, None, -.6, 1), ("horned_figure", "Horned_Figure", 1.5, -2.86, .88, 0, 1)]


def load(pid):
    """Import a finished prop; returns its root (all children parented)."""
    t = f"/tmp/_dsp_{pid}.glb"; src = f"{HQ}/{pid}.glb"
    if not os.path.exists(t) or os.path.getmtime(t) < os.path.getmtime(src): subprocess.run([GT, "copy", src, t], capture_output=True)
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=t); new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.name.startswith("Icosphere")]: new.remove(o); bpy.data.objects.remove(o)
    root = [o for o in new if o.parent is None][0]; return root, new


def kneel(r, style, bow, rnd):
    """Kneeling, spine bowed toward the altar, head down, forearms up and palms together at the breastbone."""
    from build_props import aim
    J = lambda k=.04: rnd.uniform(-k, k); heels = style == "pray_heels"; b = bow
    aim(r, "pelvis", (J(.03), -.35 * b - (.10 if heels else 0), 1)); aim(r, "spine", (J(.03), -.9 * b, 1)); aim(r, "chest", (J(.03), -1.3 * b - .06, 1)); aim(r, "neck", (J(.04), -1.5 * b - .34, 1)); aim(r, "head", (J(.08), -.42 - 1.3 * b, 1))
    for s, sg in (("L", 1), ("R", -1)):
        aim(r, f"thigh.{s}", ((.20 + J()) * sg, -1, -.42 + J()) if heels else ((.10 + J()) * sg, -.16 + J(), -1)); aim(r, f"shin.{s}", ((-.05 + J(.03)) * sg, 1, -.05 if not heels else -.03)); aim(r, f"foot.{s}", (.04 * sg, 1, -.42))
    # hands meet on the midline in front of the sternum: solve each arm to the shared target
    pb = r.pose.bones; mid = (pb["upper_arm.L"].head + pb["upper_arm.R"].head) / 2; up = (pb["neck"].head - pb["chest"].head).normalized(); fw = V((0, -1, 0)); fw = (fw - up * fw.dot(up)).normalized(); tgt = mid + fw * .235 - up * (.10 + J(.02))
    for s, sg in (("L", 1), ("R", -1)):
        sh = pb[f"upper_arm.{s}"].head.copy(); l1, l2 = pb[f"upper_arm.{s}"].length, (pb[f"hand.{s}"].head - pb[f"forearm.{s}"].head).length; w = tgt + V((.030 * sg, 0, 0)); d = w - sh; L = min(d.length, (l1 + l2) * .985); n = d.normalized(); a = (l1 * l1 - l2 * l2 + L * L) / (2 * L); hgt = math.sqrt(max(0, l1 * l1 - a * a)); pole = V((.75 * sg, .25, -1)); pole = (pole - n * pole.dot(n)).normalized(); el = sh + n * a + pole * hgt
        aim(r, f"upper_arm.{s}", el - sh); aim(r, f"forearm.{s}", w - pb[f"forearm.{s}"].head); aim(r, f"hand.{s}", up * 1.0 + fw * .32 + V((-.05 * sg, 0, 0)))
        # turn the palm inward; the forearm takes part of the twist, as a real one does
        h = pb[f"hand.{s}"]; rest = h.bone.matrix_local.to_3x3(); pal = (h.matrix.to_3x3() @ rest.inverted()) @ V((0, -1, 0)); ax = (h.matrix.to_3x3() @ V((0, 1, 0))).normalized(); want = V((-sg, 0, 0)); pal = (pal - ax * pal.dot(ax)).normalized(); want = (want - ax * want.dot(ax)).normalized(); an = math.atan2(ax.dot(pal.cross(want)), pal.dot(want))
        for nm, f in ((f"forearm.{s}", .45), (f"hand.{s}", None)):
            q = pb[nm]
            if f is None:                                              # recompute what is left after the forearm moved
                aim(r, nm, up * 1.0 + fw * .32 + V((-.05 * sg, 0, 0))); pal = (q.matrix.to_3x3() @ rest.inverted()) @ V((0, -1, 0)); ax = (q.matrix.to_3x3() @ V((0, 1, 0))).normalized(); pal = (pal - ax * pal.dot(ax)).normalized(); w2 = (V((-sg, 0, 0)) - ax * V((-sg, 0, 0)).dot(ax)).normalized(); t = math.atan2(ax.dot(pal.cross(w2)), pal.dot(w2))
            else: t = an * f; ax = (q.matrix.to_3x3() @ V((0, 1, 0))).normalized()
            o = q.head.copy(); q.matrix = Matrix.Translation(o) @ Matrix.Rotation(t, 4, ax) @ Matrix.Translation(-o) @ q.matrix; bpy.context.view_layer.update()


def skeletons(lod=21000):
    """Twelve posed copies of the scanned skeleton sharing one mesh."""
    import build_props as BP
    root, new = load("skeleton"); rig = [o for o in new if o.type == "ARMATURE"][0]; body = [o for o in new if o.type == "MESH"][0]
    if lod:
        for m in list(body.modifiers): body.modifiers.remove(m)
        n = len(body.data.polygons); d = body.modifiers.new("d", "DECIMATE"); d.ratio = lod / n; bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier="d")
    me, arm = body.data, rig.data; names = [v.name for v in body.vertex_groups]; out = []; rnd = random.Random(117)
    def one(name, x, y, rz, pose, bury, z=None):
        r = bpy.data.objects.new(name + "_Rig", arm); bpy.context.scene.collection.objects.link(r); r.location = (x, y, 0); r.rotation_euler.z = rz; o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = r
        for n in names: o.vertex_groups.new(name=n)
        o.modifiers.new("Armature", "ARMATURE").object = r; bpy.context.view_layer.update(); (kneel(r, *pose, rnd) if isinstance(pose, tuple) else BP.pose_rig(r, pose, .06, rnd)); bpy.context.view_layer.update()
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = ev.to_mesh(); co = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation); ev.to_mesh_clear()
        if z is None: low = co[co[:, 2] < co[:, 2].min() + .02]; r.location.z = max(g(p[0], p[1]) - p[2] for p in low[::max(1, len(low) // 12)]) - bury - .008
        else: r.location.z = z
        out.append((r, o)); return r
    for i, (a, pose, bow) in enumerate(CIRC):
        t = math.radians(a); x, y = CAIRN.x + 1.98 * math.cos(t), CAIRN.y + (1.62 if math.sin(t) > 0 else 1.95) * math.sin(t); one(f"Skeleton_{i + 1:02d}", x, y, math.atan2(CAIRN.x - x, -(CAIRN.y - y)), (pose, bow), .012)
    for i, x in enumerate((-4.95, -2.25)): one(f"Porch_Skeleton_{i + 1}", x, -1.62, 0, "sit_chair", 0, 1.1 + .43 - .885)
    bpy.data.objects.remove(body); bpy.data.objects.remove(rig); bpy.data.objects.remove(root); return out


# ------------------------------------------------------------------ small porch pieces, built where they hang
def bits():
    P = []; R = np.random.default_rng(3); rr = random.Random(9)
    # LED candles stepping down under the horned figure (IMG_0137), wax rims slumped to one side
    W, F = Part("LED_Candles"), Part("LED_Candle_Flames"); rows = {0: [-.62, -.42, .42, .62], 1: [-.55, -.32, .32, .55], 2: [-.4, -.15, .15, .4], 3: [-.28, 0, .28], 4: [-.14, .14]}
    def candle(x, y, z, h, r):
        a = rr.uniform(0, 6.28); sl = rr.uniform(.008, .02); top = lambda t: h + sl * math.cos(t - a) + .003 * math.sin(3 * t + a); lv = [(1, 0, 0), (1, .02, 0), (.985, .5, 0), (.99, .97, 0), (.955, 1, 0), (.86, 1, -.004), (.72, 1, -.022), (.4, 1, -.028), (.001, 1, -.03)]
        W.grid("wax", lambda i, j: (lambda q, t: (x + r * q[0] * math.cos(t), y + r * q[0] * math.sin(t), z + top(t) * q[1] + q[2]))(lv[round(j * 8)], 2 * math.pi * i), 24, 8, lambda i, j: (i * r * 6.28, j * h))
        F.lathe("flame", (x, y, z + h - .022), [(.001, 0), (.004, .004), (.0052, .012), (.004, .022), (.0018, .032), (.0004, .038)], 8)
    for st, xs in rows.items():
        zz = 1.1 - .22 * st; yy = -2.52 if st == 0 else -2.7 - .3 * (st - .5)
        for dx in xs: candle(1.5 + dx + rr.uniform(-.03, .03), yy + rr.uniform(-.04, .04), zz, rr.choice([.1, .13, .15, .2, .24]), rr.choice([.035, .04, .045]))
    for x in (-.1, .12, .3): candle(x, -2.45 + rr.uniform(0, .15), 1.1, rr.choice([.08, .1, .13]), .035)
    P += [W, F]
    # Moravian star lanterns: glass points leaded in black
    gold = (1 + 5 ** .5) / 2; ico = np.array([(a, b * gold, 0) for a in (-1, 1) for b in (-1, 1)] + [(0, a, b * gold) for a in (-1, 1) for b in (-1, 1)] + [(b * gold, 0, a) for a in (-1, 1) for b in (-1, 1)], float); ico /= np.linalg.norm(ico[0])
    for k, x in enumerate((.4, 2.7)):
        S_ = Part(f"Star_Lantern_{k + 1}"); c = A((x, -1.3, 3.36)); nb = [[j for j in range(12) if 0 < np.linalg.norm(ico[i] - ico[j]) < 1.1] for i in range(12)]; tri = [(i, j, l) for i in range(12) for j in nb[i] for l in nb[i] if i < j < l and l in nb[j]]
        for (i, j, l) in tri:
            fc = (ico[i] + ico[j] + ico[l]) / 3; fc /= np.linalg.norm(fc); tip = c + fc * .15; b = [c + ico[q] * .068 for q in (i, j, l)]
            for p, q in ((0, 1), (1, 2), (2, 0)):
                t = [b[p], b[q], tip]; n = np.cross(t[1] - t[0], t[2] - t[0]); t = t if n @ ((t[0] + t[1] + t[2]) / 3 - c) > 0 else [t[1], t[0], t[2]]; S_.face("starglass" if k == 0 else "starglass_dim", t, [(0, 0), (.05, 0), (.02, .08)]); S_.tube("iron", [b[p], tip], .0022, 5)
            for p, q in ((0, 1), (1, 2), (2, 0)): S_.tube("iron", [b[p], b[q]], .0022, 5)
        S_.tube("iron", [c + (0, 0, .13), c + (0, 0, .33)], .006, 8); S_.lathe("iron", c + A((0, 0, .325)), [(.01, -.02), (.05, -.012), (.055, 0), (.055, .03)], 18); P.append(S_)
    # wreaths: bay window (green with moss drips) and black twigs beside the door
    G = Part("Wreath_Bay_Window"); c = A((-3.6, -.83, 3.1))
    for i in range(520):
        t = R.uniform(0, 6.283); ra = .25 + R.normal(0, .035); p = c + A((ra * math.cos(t), R.normal(0, .03), ra * math.sin(t))); d = A((-math.sin(t), 0, math.cos(t))) * R.uniform(.3, 1) + R.normal(size=3) * .55 + A((math.cos(t), -.5, math.sin(t))) * .35; d /= np.linalg.norm(d); L = R.uniform(.05, .1); s = np.cross(d, R.normal(size=3)); s /= np.linalg.norm(s); w = L * .16; m = p + d * L * .5
        G.face("wreath", [p, m + s * w, p + d * L, m - s * w], [(0, .5), (.05, 1), (.1, .5), (.05, 0)])
    for i in range(70): x = R.uniform(-.24, .24); z = -math.sqrt(max(0, .25 ** 2 - x * x)); L = R.uniform(.12, .45); q = c + A((x, R.normal(-.02, .02), z)); G.tube("moss", [q + A((R.normal(0, .008) * k, R.normal(0, .006) * k, -L * k / 4)) for k in range(5)], .004, 4, [.007, .006, .005, .003, .001])
    for i in range(9): G.tube("iron", [c + A((.25 * math.cos(t + i) + .012 * math.sin(5 * t + i), .012 * math.cos(4 * t + i), .25 * math.sin(t + i) + .012 * math.cos(6 * t))) for t in np.linspace(0, 6.283, 40)], .003, 4)
    G.tube("iron", [c + (0, 0, .24), c + (0, .1, .62)], .0015, 4); P.append(G)
    T = Part("Wreath_Twig_Door"); c = A((-.36, -.07, 2.6))
    for i in range(24): ph = R.uniform(0, 6.283); T.tube("twig", [c + A(((.19 + .016 * math.sin(3 * t + i) + .012 * R.normal()) * math.cos(t + ph), -.012 + .014 * math.sin(4 * t + i), (.19 + .016 * math.cos(5 * t + i)) * math.sin(t + ph))) for t in np.linspace(0, R.uniform(3, 5.8), 22)], .004, 5, list(np.linspace(.0045, .0015, 22)))
    for i in range(120): t = R.uniform(0, 6.283); p = c + A((.19 * math.cos(t), -.015, .19 * math.sin(t))); d = A((math.cos(t), R.normal(-.25, .3), math.sin(t))) + A((-math.sin(t), 0, math.cos(t))) * R.uniform(.2, 1.3); d /= np.linalg.norm(d); L = R.uniform(.05, .17); b = R.normal(0, .02, 3); T.tube("twig", [p, p + d * L * .5 + b, p + d * L], .002, 4, [.0026, .002, .0008])
    P.append(T)
    # hanging baskets under the beam
    for k, x in enumerate((-4.6, -2.9 + .3, 5.0, 6.35)):
        B_ = Part(f"Hanging_Baskets_{k + 1}"); c = A((x, -2.35, 2.92)); B_.lathe("wicker", c, [(.001, -.15), (.09, -.145), (.14, -.09), (.165, 0), (.172, .012), (.16, .012), (.15, -.01), (.001, -.02)], 28)
        for a in range(3): B_.tube("iron", [c + A((.165 * math.cos(a * 2.09), .165 * math.sin(a * 2.09), .01)), c + A((0, 0, .5))], .0016, 4)
        B_.tube("iron", [c + A((0, 0, .5)), c + A((0, 0, .6))], .002, 4)
        for i in range(150):
            t = R.uniform(0, 6.283); q = c + A((.1 * math.cos(t), .1 * math.sin(t), 0)) * R.uniform(.2, 1); d = A((math.cos(t), math.sin(t), R.uniform(.1, 1.3))); d /= np.linalg.norm(d); L = R.uniform(.1, .26); m = q + d * L * .6; e = m + A((d[0], d[1], -.7)) * L * .5; B_.tube("moss", [q, m, e], .0015, 3)
            for _ in range(2): Y_leaf(B_, "leaf", e + R.normal(0, .02, 3), R.normal(size=3) + A((0, 0, .7)), R.uniform(.045, .075), R)
        P.append(B_)
    # red and warm fairy lights through the cairn
    L_ = Part("Cairn_String_Lights"); pts = []
    for j in range(70): t = j * .47; ra = 1.12 - 1.0 * (j / 70) ** .9; z = max(.05, .92 * (1 - ra / 1.08)) + .085 + g(CAIRN.x, CAIRN.y) - .06; pts.append(A((CAIRN.x + ra * math.cos(t), CAIRN.y + ra * math.sin(t), z + R.normal(0, .015))))
    L_.tube("wire", pts, .0016, 4)
    for j, p in enumerate(pts): L_.lathe("led_warm" if j % 3 == 0 else "led_red", p, [(.001, -.008), (.0055, -.004), (.006, .003), (.003, .009), (.001, .011)], 7)
    P.append(L_)
    return P


def Y_leaf(P, m, p, n, s, R):
    b = Y.LB[R.integers(0, 16)]
    if b is None: return
    n = n / np.linalg.norm(n); t = np.cross(n, (.3, .9, .1)); t /= np.linalg.norm(t); bt = np.cross(n, t); P.face(m, [p - t * s / 2 - bt * s / 2, p + t * s / 2 - bt * s / 2, p + t * s / 2 + bt * s / 2, p - t * s / 2 + bt * s / 2], [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])])


def scan_model(k, name, loc, rz=0, s=1.0, tint=None, sub=None, tris=None):
    """Poly Haven model, joined, placed, optionally recoloured."""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f"/home/claude/scan/mod/{k}/{k}.gltf"); new = [o for o in bpy.data.objects if o not in before]; ms = [o for o in new if o.type == "MESH" and (sub is None or o.name.startswith(sub))]
    for o in new:
        if o not in ms: bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in ms: o.select_set(True); mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if sub:
        c = np.array([v.co[:] for v in o.data.vertices]); o.data.transform(Matrix.Translation((-(c[:, 0].min() + c[:, 0].max()) / 2, -(c[:, 1].min() + c[:, 1].max()) / 2, -c[:, 2].min())))
    if tris and len(o.data.polygons) > tris: d = o.modifiers.new("d", "DECIMATE"); d.ratio = tris / len(o.data.polygons); bpy.ops.object.modifier_apply(modifier="d")
    o.name = name; o.location = loc; o.rotation_euler = (0, 0, rz); o.scale = (s,) * 3
    if tint:
        for m in o.data.materials:
            nt = m.node_tree; b = nt.nodes["Principled BSDF"]; l = b.inputs["Base Color"].links
            if l:
                mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MIX"; mx.inputs[0].default_value = tint[3]; nt.links.new(l[0].from_socket, mx.inputs[6]); mx.inputs[7].default_value = (*tint[:3], 1); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    return o


def extras():
    """Shrubs and covered cars at the other houses (the page repeats ours; this is for renders)."""
    import street as ST
    src = [bpy.data.objects[f"Shrub_{i}"] for i in range(4)]; car = bpy.data.objects["Driveway_Car"]; out = []
    def put(o, n, x, y, r, s, dz): q = bpy.data.objects.new(n, o.data); bpy.context.scene.collection.objects.link(q); q.location = (x, y, g(x, y) + dz); q.rotation_euler.z = r; q.scale = (s,) * 3; out.append(q)
    for i, (x, y, s) in enumerate(ST.SHRUBS): put(src[i % 4], f"Shrub_B{i}", x, y, i * 1.7, s, -.02)
    for i, (x, y, r) in enumerate(ST.CARS): put(car, f"Car_B{i}", x, y, r, car.scale[0], .03)
    return out


def models():
    out = []; ch = None
    for i, x in enumerate((-4.95, -2.25)):
        if ch is None: ch = scan_model("Rockingchair_01", "Rocking_Chair_1", (x, -1.55, 1.1), 0, 1.0, (.72, .7, .66, .82)); o = ch
        else: o = bpy.data.objects.new("Rocking_Chair_2", ch.data); bpy.context.scene.collection.objects.link(o); o.location = (x, -1.55, 1.1); o.rotation_euler.z = -.12
        out.append(o)
    out.append(scan_model("covered_car", "Driveway_Car", (-9.35, -3.6, g(-9.35, -3.6)), 0, 1.0))
    rs = random.Random(4); base = {}
    for i, (x, y, s) in enumerate([(4.75, -3.35, .8), (5.6, -3.3, .95), (6.5, -3.35, .85), (7.3, -3.2, .9), (-7.0, -1.2, .8), (-7.05, 1.4, .95), (8.2, -1.5, .9), (4.35, -5.2, .5), (-7.0, 5, 1.0)]):
        k = "abcd"[i % 4]
        if k not in base: o = base[k] = scan_model("shrub_03", f"Shrub_{i}", (x, y, g(x, y) - .02), rs.uniform(0, 6), s, sub=f"shrub_03_{k}")
        else: o = bpy.data.objects.new(f"Shrub_{i}", base[k].data); bpy.context.scene.collection.objects.link(o); o.location = (x, y, g(x, y) - .02); o.rotation_euler.z = rs.uniform(0, 6); o.scale = (s,) * 3
        out.append(o)
    out.append(scan_model("power_box_01", "Meter_Box", (6.67, 1.0, 1.55), math.pi / 2, 1.0)); out.append(scan_model("garden_hose_wall_mounted_01", "Garden_Hose", (-6.66, -3.0 + 7.2, .95), -math.pi / 2, 1.0)); return out
