import json,os,sys
from fetch import g
from concurrent.futures import ThreadPoolExecutor as T
def m(k):
    f=json.loads(g(f'https://api.polyhaven.com/files/{k}'))['gltf']['1k']['gltf']; d=f'mod/{k}'; os.makedirs(d,exist_ok=True)
    open(f'{d}/{k}.gltf','wb').write(g(f['url']))
    for p,i in f['include'].items():
        os.makedirs(os.path.dirname(f'{d}/{p}') or '.',exist_ok=True); open(f'{d}/{p}','wb').write(g(i['url']))
    j=json.load(open(f'{d}/{k}.gltf')); return k,sum(j['accessors'][p['indices']]['count']//3 for q in j['meshes'] for p in q['primitives']),[n.get('name') for n in j['nodes']][:12]
with T(6) as ex:
    for r in ex.map(lambda k:(lambda:m(k))(),'Rockingchair_01 shrub_01 shrub_02 shrub_03 shrub_04 covered_car power_box_01 utility_box_01 security_light garden_hose_wall_mounted_01 modular_metal_gutter wicker_basket_01 fern_02 potted_plant_02 dead_tree_trunk'.split()): print(r)
