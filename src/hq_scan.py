"""Photoscanned surface library (Poly Haven / ambientCG, CC0) for every prop material.
Each entry: material -> (scan, tile size in metres, how much of the scan's own hue survives, relief in mm)."""
import os, json, numpy as np, cv2, bpy
TX = os.environ.get("HW_TX", "/home/claude/scan/tx")
SCAN = {
 "HQ_Bone": ("concrete_wall_004", .55, .25, .5), "HQ_Bone_Weathered": ("concrete_wall_007", .5, .35, .8), "HQ_Tooth": ("marble_01", .12, .2, .06),
 "HQ_Horn": ("dark_wood", .35, .2, .8), "HQ_Ram_Horn": ("bark_brown_01", .4, .3, 1.6), "HQ_Antler": ("bark_brown_02", .22, .35, 1.0),
 "HQ_Wood_Dark": ("wood_table_001", .9, .5, .4), "HQ_Walnut": ("dark_wood", 1.2, .5, .5), "HQ_Coffin_Wood": ("wood_table_001", 1.1, .5, .4),
 "HQ_Wood_Raw": ("rough_wood", .5, .6, 1.6), "HQ_Timber": ("raw_plank_wall", 1.6, .5, 2.0), "HQ_Bark": ("bark_brown_02", .7, .6, 7),
 "HQ_Stone": ("rock_08", 1.0, .6, 5), "HQ_Stone_Dark": ("rock_wall_10", 1.4, .4, 5), "HQ_Fieldstone": ("rock_08", .9, .8, 5),
 "HQ_Altar_Stone": ("slate_floor_02", 1.6, .4, 4), "HQ_Slate": ("concrete_moss", 1.5, .7, 3), "HQ_Granite": ("concrete_moss", 1.8, .8, 3),
 "HQ_Iron": ("rusty_metal_02", .5, .7, .7), "HQ_Cast_Iron": ("rust_coarse_01", .9, .7, .9), "HQ_Gold": ("rusty_metal_04", .7, .2, .4), "HQ_Gilt": ("rusty_metal_04", .6, .2, .4),
 "HQ_Robe_Black": ("caban", .27, .2, 0.4), "HQ_Robe_Crimson": ("velour_velvet", .28, .2, 0.32), "HQ_Robe_Bone": ("rough_linen", .27, .4, 0.36),
 "HQ_Linen_Tan": ("rough_linen", .27, .5, 0.36), "HQ_Velvet_Purple": ("velour_velvet", .28, .1, .8), "HQ_Tufted_Velvet": ("velour_velvet", .28, .1, .8),
 "HQ_Muslin": ("hessian_230", .27, .5, 0.36), "HQ_Burlap": ("hessian_230", .3, .7, 1.4), "HQ_Sheet": ("cotton_jersey", .26, .2, 0.2), "HQ_Dress_Peach": ("crepe_georgette", .26, .1, 0.2),
 "HQ_Gown_Ivory": ("rough_linen", .27, .4, 0.28), "HQ_Mannequin": ("clay_plaster", .8, .15, .12), "HQ_Pale_Skin": ("leather_white", .2, .15, .15),
 "HQ_Felt": ("wool_boucle", .33, .3, 1.0), "HQ_Shoe": ("brown_leather", .3, .1, .3), "HQ_Goat_Fur": ("curly_teddy_natural", .33, .3, 4), "HQ_Moth_Fuzz": ("curly_teddy_natural", .25, .4, 3),
 "HQ_Bat_Skin": ("brown_leather", .22, .3, .5), "HQ_Dirt": ("brown_mud_leaves_01", 1.0, .8, 14), "HQ_Moss": ("forrest_ground_01", 1.0, .6, 10), "HQ_Char": ("burned_ground_01", .8, .4, 5),
 "HQ_Pumpkin_Skin": ("clay_plaster", .5, .15, .5), "HQ_Pumpkin": ("clay_plaster", .5, .15, .5), "HQ_Stem": ("bark_brown_01", .15, .5, 1.5), "HQ_Straw": ("hessian_230", .5, .4, 1.5),
 "HQ_Chitin": ("brown_leather", .35, .2, .5), "HQ_Flesh": ("brown_leather", .3, .2, .7), "HQ_Gum": ("brown_leather", .25, .15, .5), "HQ_Wax_Ivory": ("white_rough_plaster", .4, .1, .25), "HQ_Wax_Black": ("white_rough_plaster", .4, .1, .25),
 "HQ_Twine": ("hessian_230", .15, .5, .8), "HQ_Beak": ("dark_wood", .3, .1, .3), "HQ_Cartilage": ("leather_white", .2, .3, .2), "HQ_Parchment": ("painted_plaster_wall", .6, .4, .2)}
GRAIN_UP = {"HQ_Wood_Raw", "HQ_Timber", "HQ_Bark", "HQ_Wood_Dark", "HQ_Walnut", "HQ_Coffin_Wood", "HQ_Antler", "HQ_Stem"}
_st = {}


def stats(scan):
    if scan not in _st:
        im = cv2.imread(f"{TX}/{scan}_diff.jpg"); im = cv2.resize(im, (256, 256), interpolation=cv2.INTER_AREA)[..., ::-1] / 255.0
        im = np.where(im <= .04045, im / 12.92, ((im + .055) / 1.055) ** 2.4); lum = im @ (.2126, .7152, .0722)
        r = cv2.resize(cv2.imread(f"{TX}/{scan}_rough.jpg", 0), (128, 128), interpolation=cv2.INTER_AREA) / 255.0
        _st[scan] = (np.quantile(lum, .03), np.quantile(lum, .97), im.reshape(-1, 3).mean(0), np.quantile(r, .05), np.quantile(r, .95))
    return _st[scan]


def tex(nt, vec, scan, ch, tile, blend=.25):
    p = f"{TX}/{scan}_{ch}.jpg"
    im = bpy.data.images.get(os.path.basename(p)) or bpy.data.images.load(p)
    if ch != "diff": im.colorspace_settings.name = "Non-Color"
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = im; n.projection = "BOX"; n.projection_blend = blend
    m = nt.nodes.new("ShaderNodeMapping"); m.inputs["Scale"].default_value = (1 / tile,) * 3
    nt.links.new(vec, m.inputs["Vector"]); nt.links.new(m.outputs["Vector"], n.inputs["Vector"])
    return n.outputs["Color"]


def dress(m, b, tc, c1, c2, rough, rough2, name, size=1.0):
    """Wire the scan for material `name` into Principled BSDF `b`: palette c1..c2 keeps the design, the scan
    supplies the real distribution of light and dark, its gloss and its relief."""
    scan, tile, hue, mm = SCAN[name]; tile *= size; mm *= size
    nt = m.node_tree; L = nt.links.new
    def N(t, **k):
        n = nt.nodes.new(t)
        for a, v in k.items(): setattr(n, a, v)
        return n
    lo, hi, mean, r0, r1 = stats(scan)
    if name in GRAIN_UP:    # scans of boards run along V; box projection already maps V to Z on the sides
        pass
    col = tex(nt, tc, scan, "diff", tile)
    bw = N("ShaderNodeRGBToBW"); L(col, bw.inputs[0])
    t = N("ShaderNodeMapRange"); t.inputs["From Min"].default_value = lo; t.inputs["From Max"].default_value = hi; L(bw.outputs[0], t.inputs["Value"])
    nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.5 / size; nz.inputs["Detail"].default_value = 5; L(tc, nz.inputs["Vector"])
    nr = N("ShaderNodeMapRange"); nr.inputs["From Min"].default_value = .32; nr.inputs["From Max"].default_value = .68; L(nz.outputs["Fac"], nr.inputs["Value"])
    mx = N("ShaderNodeMath", operation="MULTIPLY_ADD"); mx.inputs[1].default_value = .8; L(t.outputs[0], mx.inputs[0])
    m2 = N("ShaderNodeMath", operation="MULTIPLY"); m2.inputs[1].default_value = .2; L(nr.outputs[0], m2.inputs[0]); L(m2.outputs[0], mx.inputs[2])
    r = N("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position = .04; e[1].position = .96
    e[0].color = (*[v * .8 for v in c1], 1); e[1].color = (*[min(1, v * 1.04) for v in c2], 1); L(mx.outputs[0], r.inputs["Fac"])
    mid = [(a + c) / 2 for a, c in zip(c1, c2)]; lm = .2126 * mid[0] + .7152 * mid[1] + .0722 * mid[2]; sm = float(mean @ (.2126, .7152, .0722))
    sc = N("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); sc.inputs[0].default_value = 1; L(col, sc.inputs[6]); sc.inputs[7].default_value = (*(lm / sm,) * 3, 1)
    mixc = N("ShaderNodeMix", data_type="RGBA"); mixc.inputs[0].default_value = hue; L(r.outputs["Color"], mixc.inputs[6]); L(sc.outputs[2], mixc.inputs[7])
    # worn, paler raised edges
    g = N("ShaderNodeNewGeometry"); pr = N("ShaderNodeMapRange"); pr.inputs["From Min"].default_value = .52; pr.inputs["From Max"].default_value = .62
    pr.inputs["To Max"].default_value = .22; L(g.outputs["Pointiness"], pr.inputs["Value"])
    ed = N("ShaderNodeMix", data_type="RGBA"); L(pr.outputs[0], ed.inputs[0]); L(mixc.outputs[2], ed.inputs[6]); ed.inputs[7].default_value = (*[min(1, v * 1.25) for v in c2], 1)
    L(ed.outputs[2], b.inputs["Base Color"])
    ro = tex(nt, tc, scan, "rough", tile); rm = N("ShaderNodeMapRange"); rm.inputs["From Min"].default_value = r0; rm.inputs["From Max"].default_value = max(r1, r0 + .04)
    hi_r = rough2 if rough2 is not None else min(1, rough + .18); rm.inputs["To Min"].default_value = max(.08, rough - .06); rm.inputs["To Max"].default_value = hi_r
    L(ro, rm.inputs["Value"]); L(rm.outputs[0], b.inputs["Roughness"])
    d = tex(nt, tc, scan, "disp", tile); bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1.0; bp.inputs["Distance"].default_value = mm * 1e-3
    L(d, bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
