"""Transparent, die-cut thumbnails of every prop for the cutting-mat tray."""
import sys,subprocess,os,bpy,json,glob,cv2,numpy as np
from mathutils import Vector as V
GT='/home/claude/tools/node_modules/.bin/gltf-transform'; OUT='/home/claude/helloween/props/cut'; os.makedirs(OUT,exist_ok=True)
FRONT={'wall_sigil','sigil_banner','spider_web','shrouded_mirror'}
for f in sorted(glob.glob('/home/claude/helloween/props/*.glb')):
    k=os.path.basename(f)[:-4]; o=f'{OUT}/{k}.webp'
    if os.path.exists(o): continue
    subprocess.run([GT,'copy',f,'/home/claude/cut/_c.glb'],capture_output=True)
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='/home/claude/cut/_c.glb'); s=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
    lo,hi=V((1e9,)*3),V((-1e9,)*3)
    for q in [q for q in s.objects if q.name.startswith('Icosphere')]: bpy.data.objects.remove(q)
    for q in s.objects:
        if q.type=='MESH':
            e=q.evaluated_get(dg)
            for c in e.bound_box: p=e.matrix_world@V(c); lo=V(map(min,lo,p)); hi=V(map(max,hi,p))
    c=(lo+hi)/2; r=(hi-lo).length/2
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(.8,.9,1,1); b.inputs[1].default_value=.75
    def L(p,col,e,sz):
        l=bpy.data.lights.new('l','AREA'); l.color=col; l.energy=e*r*r; l.size=sz*r; x=bpy.data.objects.new('l',l); s.collection.objects.link(x); x.location=c+V(p)*r; x.rotation_euler=(c-x.location).to_track_quat('-Z','Y').to_euler()
    L((-1.7,-2,2.2),(1,.95,.86),190,.6); L((2.2,-1.2,.4),(.75,.88,1),60,1)
    s.render.engine='CYCLES'; s.cycles.samples=20; s.cycles.use_denoising=True; s.render.film_transparent=True; s.render.resolution_x=s.render.resolution_y=380; s.view_settings.view_transform='AgX'; s.view_settings.exposure=.45; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'
    cd=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cd); s.collection.objects.link(co); s.camera=co; cd.type='ORTHO'; cd.ortho_scale=2.02*r
    d=V((0,-1,.05) if k in FRONT else (-.42,-1,.24)).normalized(); co.location=c+d*r*5; co.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); s.render.filepath='/home/claude/cut/_o.png'; bpy.ops.render.render(write_still=True)
    im=cv2.imread('/home/claude/cut/_o.png',-1); a=im[...,3]; ys,xs=np.nonzero(a>40); im=im[ys.min():ys.max()+1,xs.min():xs.max()+1]; h,wd=im.shape[:2]; K=200/max(h,wd); im=cv2.resize(im,(max(1,int(wd*K)),max(1,int(h*K))),interpolation=cv2.INTER_AREA); im=cv2.copyMakeBorder(im,9,9,9,9,cv2.BORDER_CONSTANT,value=(0,0,0,0))
    al=im[...,3].astype(np.float32)/255; m=(al>.25).astype(np.uint8); m=cv2.morphologyEx(cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11))),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9))); m=cv2.GaussianBlur(m.astype(np.float32),(0,0),.9); m=np.clip((m-.3)/.4,0,1)
    A=al[...,None]; rgb=im[...,:3]*A+np.array((232,240,238))*(1-A); out=np.dstack([rgb,np.maximum(m,al)*255]).astype(np.uint8); cv2.imwrite(o,out,[cv2.IMWRITE_WEBP_QUALITY,86]); print('CUT',k,out.shape,flush=True)
print('ALLCUT')
