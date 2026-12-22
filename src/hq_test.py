import sys, time, os, bpy
sys.path.insert(0, os.path.dirname(__file__))
import hq_lib as H, hq_parts as P

bpy.ops.wm.read_factory_settings(use_empty=True)
t0 = time.time()
M = H.library()
objs = P.human_skull("Skull", M, jaw_open=0.12)
print("sculpt", round(time.time() - t0, 1), "s", [(o.name, H.tris(o)) for o in objs])
t1 = time.time()
H.bake_atlas(objs, "skull", 1024)
print("bake", round(time.time() - t1, 1), "s")
out = sys.argv[-1]
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=out + "/skull.glb", export_format="GLB", use_selection=True,
                          export_image_format="JPEG", export_jpeg_quality=82, export_apply=True)
print("glb kb", os.path.getsize(out + "/skull.glb") // 1024)
# thumbnail
sc = bpy.context.scene
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
cam.location = (-0.32, -0.42, 0.08); sc.camera = cam
from lib import look_at
look_at(cam, (0, -0.01, -0.03))
cam.data.lens = 70
l = bpy.data.objects.new("key", bpy.data.lights.new("key", "AREA")); sc.collection.objects.link(l)
l.data.energy = 30; l.data.size = 0.5; l.location = (-0.4, -0.5, 0.5); look_at(l, (0, 0, 0))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.02, 0.025, 1)
sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.render.resolution_x = sc.render.resolution_y = 512
sc.render.filepath = out + "/skull.png"
bpy.ops.render.render(write_still=True)
print("total", round(time.time() - t0, 1))
