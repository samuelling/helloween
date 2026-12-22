"""Assemble the photoreal exterior in Blender: python3 scene.py <outdir> <samples> <scale%> cam [cam...]"""
import sys, os, json, math, time
sys.path.insert(0, "/home/claude/halloween/h2")
import bpy, numpy as np
from mathutils import Vector as V
import house, yard, mats, display as DP
RED = (1.0, .006, .003)


def assemble(lod=21000, props=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); obs = {"house": [], "yard": [], "bits": [], "models": [], "props": [], "skeletons": []}
    for p in house.build(): obs["house"].append(p.obj())
    for p in yard.build(): obs["yard"].append(p.obj(auto=180 if p.name in ("Ground", "Leaves", "Tree_Leaves") else 38))
    for p in DP.bits(): obs["bits"].append(p.obj())
    mats.blender(); obs["models"] = DP.models()
    if props:
        cache = {}
        for pid, name, x, y, z, rz, s in DP.ITEMS:
            root, new = DP.load(pid); root.name = name; root.location = (x, y, DP.g(x, y) if z is None else z); root.rotation_mode = "XYZ"; tl = dict(Stave_1=(.05, .06), Stave_2=(-.03, -.04), Stave_3=(.04, .05), Stave_4=(-.05, .07)).get(name, (0, 0)); root.rotation_euler = (*tl, rz); root.scale = (s,) * 3; obs["props"].append((pid, name, root, new))
        obs["skeletons"] = DP.skeletons(lod)
    return obs


def light(kind, name, p, t=None, col=(1, 1, 1), e=10, ang=40, blend=.5, size=.05):
    l = bpy.data.lights.new(name, kind); l.color = col; l.energy = e
    if kind == "SPOT": l.spot_size = math.radians(ang); l.spot_blend = blend; l.shadow_soft_size = size
    elif kind == "POINT": l.shadow_soft_size = size
    elif kind == "AREA": l.size = size
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = p
    if t is not None: o.rotation_euler = (V(t) - V(p)).to_track_quat("-Z", "Y").to_euler()
    return o


def lights(red=1.0, warm=1.0, sky=1.0, street=1.0):
    if red:
        for i, x in enumerate((-3.4, 2.95)): light("SPOT", f"Red_Wash_{i + 1}", (x, -8.0, .62), (x * .93, 0, 4.3), RED, 850 * red, 88, .7, .06)
        for i, (x, y) in enumerate(((-5.8, -4.85), (-3.95, -3.55), (-1.5, -3.7), (-.75, -6.25), (-3.3, -3.85), (-4.5, -4.0), (-2.1, -4.0))): light("SPOT", f"Red_Up_{i}", (x, y + .05, DP.g(x, y) + .17), (x, y + .5, 3), RED, 17 * red, 50, .6, .03)
        for i, x in enumerate((-5.7, -4.5, -3.3, -2.1, -.9)): light("SPOT", f"Red_Stake_{i}", (x, -7.8, DP.g(x, -7.9) + .4), (-3.3, -5.3, .4), RED, 24 * red, 62, .7, .05)
    if warm:
        for i, (x, y, z, e) in enumerate(((1.5, -3.05, 1.12, 2.2), (1.5, -3.5, .72, 2.2), (.1, -2.35, 1.4, .8), (.4, -1.3, 3.36, 13), (2.7, -1.3, 3.36, 2))): light("POINT", f"Warm_{i}", (x, y, z), None, (1.0, .56, .24), e * warm, size=.09)
        for (x, y, z, e, c) in ((-3.7, 1.1, 5.95, 34, (1, .72, .42)), (-.6, 1.0, 5.95, 26, (1, .42, .3)), (4.7, 1.3, 5.95, 40, (1, .8, .56)), (-3.35, 1.05, 1.95, 32, (1, .62, .32)), (4.3, 1.5, 3.3, 40, (1, .78, .52)), (.75, 1.4, 3.35, 26, (1, .8, .55)), (2.3, 1.4, 3.35, 10, (1, .5, .36)), (-.6, 1.3, 9.05, 16, (1, .82, .6))): light("POINT", "Room", (x, y, z), None, c, e * warm, size=.12)
        for f, us in ((-1, ((2.2, 2.5), (8.2, 2.7), (5.2, 5.6), (5, 8.9))), (1, ((5, 2.5), (2, 5.6), (8.2, 5.6)))):
            for y, z in us: light("POINT", "Room", (f * 5.4, y, z + .7), None, (1, .72, .44), 26 * warm, size=.12)
        for x, z in ((1.4, 2.7), (-4.4, 2.5), (4.4, 5.6)): light("POINT", "Room", (x, 8.8, z + .6), None, (1, .74, .46), 26 * warm, size=.12)
        for p in ((19.2, -1.4, 2.1), (15.3, -1.4, 4.9), (14.4, -.6, 2.1), (14.4, 3.4, 4.9)): light("POINT", "Room", p, None, (1, .74, .46), 26 * warm, size=.12)
    if street: light("SPOT", "Street_Lamp", (-1.5, -21.5, 8.2), (1, -11, 0), (1, .86, .66), 900 * street, 120, .9, .15); light("SPOT", "Street_Lamp_R", (22, -11.0, 7.2), (12, -9, 0), (1, .74, .46), 700 * street, 125, .9, .15)


def world(day=0, k=1.0):
    s = bpy.context.scene; w = bpy.data.worlds.new("Sky"); s.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]; L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sp.inputs[0]); r = nt.nodes.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position = 0; e[1].position = .75
    e[0].color, e[1].color = (((.0085, .013, .023, 1), (.0013, .0026, .0072, 1)) if not day else ((.62, .72, .85, 1), (.18, .34, .68, 1))); L(sp.outputs["Z"], r.inputs[0])
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.6; n.inputs["Detail"].default_value = 6; mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 4); L(tc.outputs["Generated"], mp.inputs[0]); L(mp.outputs[0], n.inputs["Vector"]); m = nt.nodes.new("ShaderNodeMapRange"); m.inputs["From Min"].default_value = .45; m.inputs["From Max"].default_value = .8; m.inputs["To Min"].default_value = 1; m.inputs["To Max"].default_value = 2.4; L(n.outputs[0], m.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeVectorMath"); mx.operation = "SCALE"; L(r.outputs[0], mx.inputs[0]); L(m.outputs[0], mx.inputs["Scale"]); L(mx.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = k
    if day: o = light("SUN", "Sun", (0, 0, 20), None, (1, .93, .82), 3.2); o.rotation_euler = (math.radians(50), 0, math.radians(38)); o.data.angle = .01


def camera(c):
    s = bpy.context.scene; cd = bpy.data.cameras.new(c["name"]); o = bpy.data.objects.new(c["name"], cd); s.collection.objects.link(o); p, t = c["pos"], c["target"]; p, t = V((p[0], -p[2], p[1])), V((t[0], -t[2], t[1])); o.location = p; o.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler(); cd.sensor_fit = "VERTICAL"; cd.angle_y = math.radians(c["vfov"]); cd.dof.use_dof = c.get("dof", False); cd.dof.focus_distance = (t - p).length; cd.dof.aperture_fstop = 2.2; s.camera = o


CAMS = json.load(open("/home/claude/helloween/scene.json"))["cameras"] + [
    {"name": "Hero", "pos": [2.9, 1.55, 16.6], "target": [-.4, 3.5, 0], "vfov": 46, "land": 1}, {"name": "Yard", "pos": [-.2, 1.15, 10.2], "target": [-3.4, 1.35, 3.5], "vfov": 42, "land": 1, "dof": True}, {"name": "Porch", "pos": [-.9, 2.25, 4.9], "target": [2.3, 2.35, 0], "vfov": 55, "land": 1}, {"name": "Side", "pos": [-12.5, 2.0, 9.5], "target": [-3.5, 4.2, -4], "vfov": 55, "land": 1}, {"name": "Back", "pos": [9.5, 2.2, -21], "target": [0, 4.6, -8], "vfov": 52, "land": 1}]


def setup(samples, pct, exposure=1.15):
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.max_bounces = 7; s.cycles.transparent_max_bounces = 12; s.cycles.sample_clamp_indirect = 4; s.cycles.caustics_reflective = s.cycles.caustics_refractive = False; s.cycles.use_light_tree = True; s.render.resolution_percentage = pct; s.view_settings.view_transform = "Khronos PBR Neutral"; s.view_settings.exposure = exposure; s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 93; s.render.use_persistent_data = True


def shoot(name, out):
    c = [c for c in CAMS if c["name"] == name][0]; camera(c); s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = (1600, 1067) if c.get("land") else (1200, 1600); s.render.filepath = out; t = time.time(); bpy.ops.render.render(write_still=True); print("SHOT", name, round(time.time() - t), "s", flush=True)


if __name__ == "__main__":
    out, sm, pct = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); day = "day" in out; os.makedirs(out, exist_ok=True); t = time.time(); assemble(60000 if not day else 21000); lights(*((0, .15, 1, 0) if day else ())); world(day, 1.0); setup(sm, pct, 0.1 if day else 1.0); print("BUILT", round(time.time() - t), "tris", sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type == "MESH"), flush=True)
    for n in sys.argv[4:]:
        if not os.path.exists(f"{out}/{n}.jpg"): shoot(n, f"{out}/{n}.jpg")
