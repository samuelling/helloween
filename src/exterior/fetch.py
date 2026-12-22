"""fetch.py: download Poly Haven (diff, disp, rough, nor_gl, ao) and ambientCG materials."""
import json,urllib.request,os,sys,io,zipfile
from concurrent.futures import ThreadPoolExecutor as T
UA={'User-Agent':'Mozilla/5.0 (helloween scene build)'}
def g(u,t=90):
    for k in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=t).read()
        except Exception as e: err=e
    raise err
os.makedirs('tx',exist_ok=True)
MAP={'Diffuse':'diff','Displacement':'disp','Rough':'rough','nor_gl':'nor','AO':'ao'}
def ph(a):
    k,res=a; out=[]
    try:
        f=json.loads(g(f'https://api.polyhaven.com/files/{k}'))
        for n,s in MAP.items():
            if n in f and res in f[n]:
                p=f'tx/{k}_{s}.jpg'
                if not os.path.exists(p): open(p,'wb').write(g(f[n][res]['jpg']['url']))
                out.append(s)
        return k,out
    except Exception as e: return k,repr(e)
def acg(a):
    k,res=a
    try:
        z=zipfile.ZipFile(io.BytesIO(g(f'https://ambientcg.com/get?file={k}_{res}-JPG.zip',200)))
        o=[]
        for n in z.namelist():
            for s,t in (('Color','diff'),('Displacement','disp'),('Roughness','rough'),('NormalGL','nor'),('AmbientOcclusion','ao'),('Opacity','op')):
                if n.endswith(f'_{s}.jpg'): open(f'tx/{k}_{t}.jpg','wb').write(z.read(n)); o.append(t)
        return k,o
    except Exception as e: return k,repr(e)
if __name__=='__main__':
    t=json.load(open('ph_tex.json'))
    P1='concrete_wall_004 white_rough_plaster clay_plaster dark_wood rough_wood raw_plank_wall wood_table_001 oak_veneer_01 bark_brown_02 bark_brown_01 granite_tile rock_wall_10 rustic_stone_wall concrete_moss concrete_wall_007 slate_floor_02 rusty_metal_02 rust_coarse_01 metal_plate_02 rusty_metal_04 rough_linen caban wool_boucle cotton_jersey velour_velvet hessian_230 brown_leather leather_white polar_fleece curly_teddy_natural crepe_georgette forest_leaves_02 forrest_ground_01 brown_mud_leaves_01 rock_face_03 weathered_brown_planks terry_cloth marble_01 burned_ground_01 rock_08'.split()
    P2='asphalt_02 brushed_concrete concrete_floor_worn_001 wood_peeling_paint_weathered white_planks_clean dark_planks wood_floor_deck weathered_planks painted_plaster_wall leaves_forest_ground dry_decay_leaves leafy_grass yellow_flower_mulch brick_wall_10 dark_brick_wall rock_wall_10 concrete_pavement tree_bark_03'.split()
    miss=[k for k in P1+P2 if k not in t]; print('missing',miss)
    with T(8) as ex:
        for r in ex.map(ph,[(k,'1k') for k in P1 if k in t]+[(k,'2k') for k in P2 if k in t]): print(*r)
        for r in ex.map(acg,[('WoodSiding009','2K'),('RoofingTiles003','2K'),('RoofingTiles001','1K'),('LeafSet028','2K'),('LeafSet030','2K'),('LeafSet021','2K'),('PaintedWood007A','2K'),('PaintedWood006A','2K'),('PaintedWood001','2K'),('Plastic006','1K')]): print(*r)
    print({k:t[k].get('dimensions') for k in P1+P2 if k in t})
