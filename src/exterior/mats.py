"""One material table for Blender and the website. set = texture trio, tile = metres per repeat, tint = linear multiplier."""
import json, sys
W = "/home/claude/scan/web"
S = dict
SPEC = {
 "siding": S(set="paint", tile=1.9, tint=(.95, .95, .92), rough=1.1), "trim": S(set="paint", tile=1.3, tint=(1.0, .99, .95), rough=.95), "scale": S(set="paint", tile=1.1, tint=(.97, .97, .93)),
 "riser": S(set="paint_worn", tile=.75, tint=(.98, .96, .9)), "casing": S(set="paint", tile=1.0, tint=(.05, .036, .031), rough=.8), "shutter": S(set="paint", tile=1.0, tint=(.27, .026, .022), rough=.85), "lattice": S(set="paint", tile=1.0, tint=(.055, .042, .036)),
 "paintgreen": S(set="paint", tile=1.0, tint=(.03, .07, .05), rough=.8), "gutter": S(set="paint", tile=2.0, tint=(.86, .86, .84), rough=.6, n=.3), "paint_floor": S(set="paint_floor", tile=1.3, tint=(1, 1, 1), rough=.8), "stain": S(set="stain", tile=1.4, tint=(1, 1, 1)),
 "honey": S(set="honey", tile=1.2, tint=(1, 1, 1), rough=.8), "walnut": S(set="walnut", tile=1.2, tint=(1, 1, 1), rough=.8),
 "shingle": S(set="shingle", tile=2.35, tint=(1, 1, 1)), "shingle_edge": S(set="shingle", tile=2.35, tint=(.7, .7, .7)), "brick": S(set="brick", tile=1.6, tint=(.8, .72, .7)), "stone": S(set="stone", tile=1.6, tint=(.8, .8, .82)), "concrete": S(set="concrete", tile=3.0, tint=(1, 1, 1)), "granite": S(set="granite", tile=1.2, tint=(1, 1, 1)),
 "clay": S(tint=(.28, .1, .055), rough=.8), "lead": S(tint=(.12, .12, .125), rough=.55, metal=.7), "iron": S(tint=(.02, .02, .02), rough=.5, metal=.6), "brass": S(tint=(.55, .36, .14), rough=.32, metal=1.0), "black": S(tint=(.006, .006, .007), rough=.9),
 "glass": S(set="glass", tile=1.4, tint=(.02, .025, .025), rough=1.0, glass=True, n=.5),
 "room_wall": S(set="plaster", tile=2.0, tint=(1, .93, .78)), "room_red": S(set="plaster", tile=2.0, tint=(1, .16, .1)), "room_red2": S(set="plaster", tile=2.0, tint=(1, .5, .38)), "room_dark": S(set="plaster", tile=2.0, tint=(.6, .55, .5)), "room_ceil": S(set="plaster", tile=2.0, tint=(1.05, 1.02, .95)), "room_floor": S(set="walnut", tile=1.6, tint=(1.6, 1.5, 1.4)),
 "curtain": S(set="plaster", tile=.9, tint=(1.05, 1.0, .92), n=.4, double=True), "shade": S(set="plaster", tile=1.5, tint=(1.1, 1.05, .92), n=.2, double=True), "art": S(tint=(.16, .15, .1), rough=.4), "lamp": S(tint=(1, .8, .55), rough=.5, emit=(1.0, .62, .3), power=9.0),
 "mulch": S(set="mulch", tile=2.0, tint=(1, 1, 1)), "litter": S(set="litter", tile=1.26, tint=(1, 1, 1)), "lawn": S(set="lawn", tile=2.0, tint=(1, 1, 1)), "asphalt": S(set="asphalt", tile=3.0, tint=(1, 1, 1)), "drive": S(set="asphalt", tile=2.6, tint=(.9, .9, .92)), "walk": S(set="concrete", tile=2.6, tint=(.72, .69, .66)),
 "bark": S(set="bark", tile=1.1, tint=(1, 1, 1)), "leaf": S(set="leaves", tile=1, tint=(1, 1, 1), rough=.62, cut=True, double=True), "leaf_ground": S(set="leaves", tile=1, tint=(.8, .72, .66), rough=.5, cut=True, double=True), "grass": S(set="grass", tile=1, tint=(.8, .85, .75), rough=.7, cut=True, double=True),
 "hb_body": S(set="paint", tile=1.7, tint=(.36, .42, .38)), "hb_shake": S(set="shake", tile=1.5, tint=(.36, .42, .38)), "hb_trim": S(set="paint", tile=1.3, tint=(.92, .9, .84)), "hb_accent": S(set="paint", tile=1.0, tint=(.1, .16, .13), rough=.85), "hb_door": S(set="paint", tile=1.0, tint=(.2, .035, .03), rough=.75), "hb_roof": S(set="shingle", tile=2.35, tint=(1, 1, 1)),
 "plastic_black": S(tint=(.016, .016, .018), rough=.46), "plastic_green": S(tint=(.012, .04, .025), rough=.45), "wire": S(tint=(.012, .012, .012), rough=.6), "pole": S(set="bark", tile=1.6, tint=(.55, .5, .46), n=.5), "steel": S(tint=(.32, .33, .34), rough=.38, metal=.9), "wax": S(tint=(.78, .55, .3), rough=.38, emit=(1.0, .36, .07), power=.26, sss=.4), "flame": S(tint=(1, .7, .3), rough=.5, emit=(1.0, .55, .16), power=26.0), "starglass": S(tint=(.5, .3, .12), rough=.18, emit=(1.0, .5, .14), power=3.2, double=True), "starglass_dim": S(tint=(.35, .14, .08), rough=.18, emit=(1.0, .16, .05), power=.5, double=True),
 "wreath": S(tint=(.022, .038, .018), rough=.7, double=True), "moss": S(tint=(.05, .06, .032), rough=.9), "twig": S(tint=(.018, .014, .012), rough=.8), "wicker": S(set="honey", tile=.12, tint=(.35, .3, .25), rough=1.0), "led_red": S(tint=(.6, .02, .01), rough=.3, emit=(1.0, .03, .012), power=16.0), "led_warm": S(tint=(.8, .5, .2), rough=.3, emit=(1.0, .55, .2), power=12.0),
 "spotglass": S(tint=(.3, .02, .01), rough=.2, emit=(1.0, .02, .008), power=14.0),
}


def web(path):
    json.dump(SPEC, open(path, "w"), separators=(",", ":"))


def blender(only=None):
    import bpy, os
    out = {}
    painted = {}
    for q in list(bpy.data.materials):                          # hb_body@sage and friends: the same surface in another colour
        if '@' in q.name: import scene; b_, c_ = q.name.split('@'); painted[q.name] = {**SPEC[b_], 'tint': scene.PAINT[c_][scene.SLOT.index(b_)]}
    for k, s in {**SPEC, **painted}.items():
        m = bpy.data.materials.get(k)
        if m is None: m = bpy.data.materials.new(k)
        m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
        N = lambda t: nt.nodes.new(t)
        o = N("ShaderNodeOutputMaterial"); b = N("ShaderNodeBsdfPrincipled"); L(b.outputs[0], o.inputs[0]); t = s.get("tint", (1, 1, 1)); b.inputs["Base Color"].default_value = (*t, 1); b.inputs["Roughness"].default_value = s.get("rough", .6); b.inputs["Metallic"].default_value = s.get("metal", 0)
        def img(suffix, nc, vec):
            st = s["set"]; p = f"{W}/{st}_{suffix}.webp"
            if not os.path.exists(p): return None
            im = bpy.data.images.get(os.path.basename(p)) or bpy.data.images.load(p)
            if nc: im.colorspace_settings.name = "Non-Color"
            n = N("ShaderNodeTexImage"); n.image = im; L(vec, n.inputs[0]); return n
        if "set" in s:
            uv = N("ShaderNodeUVMap"); uv.uv_map = "UVMap"; mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / s["tile"],) * 3; L(uv.outputs[0], mp.inputs[0]); v = mp.outputs[0]
            c = img("c", False, v); mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.clamp_result = False; mx.inputs[0].default_value = 1; L(c.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*t, 1); L(mx.outputs[2], b.inputs["Base Color"])
            r = img("r", True, v)
            if r: sp = N("ShaderNodeSeparateColor"); L(r.outputs[0], sp.inputs[0]); ml = N("ShaderNodeMath"); ml.operation = "MULTIPLY"; ml.inputs[1].default_value = s.get("rough", 1.0); L(sp.outputs[1], ml.inputs[0]); L(ml.outputs[0], b.inputs["Roughness"])
            nn = img("n", True, v)
            if nn: nm = N("ShaderNodeNormalMap"); nm.uv_map = "UVMap"; nm.inputs["Strength"].default_value = s.get("n", 1.0); L(nn.outputs[0], nm.inputs["Color"]); L(nm.outputs[0], b.inputs["Normal"])
            if s.get("cut"):
                L(c.outputs["Alpha"], b.inputs["Alpha"]); b.inputs["Transmission Weight"].default_value = 0; tr = N("ShaderNodeBsdfTranslucent"); L(mx.outputs[2], tr.inputs[0]); mm = N("ShaderNodeMixShader"); mm.inputs[0].default_value = .3; L(b.outputs[0], mm.inputs[1]); L(tr.outputs[0], mm.inputs[2]); tp = N("ShaderNodeBsdfTransparent"); ma = N("ShaderNodeMixShader"); L(c.outputs["Alpha"], ma.inputs[0]); L(tp.outputs[0], ma.inputs[1]); L(mm.outputs[0], ma.inputs[2]); L(ma.outputs[0], o.inputs[0]); b.inputs["Alpha"].default_value = 1
                for l in list(b.inputs["Alpha"].links): nt.links.remove(l)
        if s.get("glass"):                                      # thin pane: straight-through light plus a Fresnel reflection
            tp = N("ShaderNodeBsdfTransparent"); tp.inputs[0].default_value = (.93, .95, .94, 1); gl = N("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .02; fr = N("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.6; ms = N("ShaderNodeMixShader"); L(fr.outputs[0], ms.inputs[0]); L(tp.outputs[0], ms.inputs[1]); L(gl.outputs[0], ms.inputs[2]); L(ms.outputs[0], o.inputs[0]); L(nm.outputs[0], gl.inputs["Normal"])
        if s.get("sss"): b.inputs["Subsurface Weight"].default_value = s["sss"]; b.inputs["Subsurface Radius"].default_value = (.02, .008, .003)
        if "emit" in s: b.inputs["Emission Color"].default_value = (*s["emit"], 1); b.inputs["Emission Strength"].default_value = s["power"]
        if k in ("curtain", "shade"): tr = N("ShaderNodeBsdfTranslucent"); L(mx.outputs[2], tr.inputs[0]); mm = N("ShaderNodeMixShader"); mm.inputs[0].default_value = .5; L(b.outputs[0], mm.inputs[1]); L(tr.outputs[0], mm.inputs[2]); L(mm.outputs[0], o.inputs[0])
        out[k] = m
    return out
