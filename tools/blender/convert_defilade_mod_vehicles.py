"""Convert the extra Defilade Community Mods vehicle models into game-ready assets.

Inputs  (build-temp/defilade-mods, captured from the Defilade Community Mods repo):
    himars.glb   M142 HIMARS (US Army, WARNO mod)  author rran81   -> mlrs_himars
    d30.glb      D-30 howitzer                     author 42manako -> howitzer_d30
    pantsir.glb  Pantsir-S1 SPAAGM (WARNO mod)     author rran81   -> spaag_pantsir

For each model:
  * join all meshes -> one object ``SM_Vehicle_<Name>_LOD0`` (existing baked UVs kept!)
  * uniform-scale to real-world length, long axis along Y, origin at ground centre
  * LOD1 / LOD2 (Decimate collapse) + bounding-box collision ``SM_Vehicle_<Name>-col``
  * export runtime GLB (LOD0) -> src/renderer/assets/models/vehicles/<id>.glb
  * export pipeline GLB (LOD0/1/2 + col) + FBX -> asset-pipeline/models/vehicles/
  * source .blend, attribution extras, metrics -> asset-pipeline/defilade_mod_vehicles_metrics.json

Run: blender -b -t 6 --python tools/blender/convert_defilade_mod_vehicles.py
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import lib_kit as K  # noqa: E402

SRC_DIR = os.path.join(ROOT, 'build-temp', 'defilade-mods')
GROUP = 'vehicles'

MODELS = [
    {
        'id': 'mlrs_himars', 'name': 'Vehicle_MLRS_HIMARS', 'src': 'himars.glb',
        'label': 'M142 HIMARS MLRS',
        'length_m': 7.0,
        'author': 'rran81 (https://sketchfab.com/rran81)',
        'source': 'https://sketchfab.com/3d-models/m142-himars-us-army-warno-mod-77813273fa3f4064988284465d452f37',
        'license': 'Sketchfab Standard (via Defilade Community Mods, non-commercial)',
    },
    {
        'id': 'howitzer_d30', 'name': 'Vehicle_Howitzer_D30', 'src': 'd30.glb',
        'label': 'D-30 122mm Howitzer',
        'length_m': 5.4,
        'author': '42manako (https://sketchfab.com/42manako)',
        'source': 'https://sketchfab.com/3d-models/d-30-howitzer-0f37641766054d9c9ff0666158b26426',
        'license': 'CC-BY-4.0',
    },
    {
        'id': 'spaag_pantsir', 'name': 'Vehicle_SPAAG_Pantsir', 'src': 'pantsir.glb',
        'label': 'Pantsir-S1 SPAAGM',
        'length_m': 8.0,
        'author': 'rran81 (https://sketchfab.com/rran81)',
        'source': 'https://sketchfab.com/3d-models/pantsir-s1-spaagm-russian-army-warno-mod-186abc9a365b49f7b5639ae1b7c4416e',
        'license': 'Sketchfab Standard (via Defilade Community Mods, non-commercial)',
    },
]


def join_meshes(name):
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError('no mesh in ' + name)
    # Un-parent keeping world transform
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    for o in [x for x in bpy.context.scene.objects if x.type != 'MESH']:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    ob = bpy.context.object
    ob.name = name
    ob.data.name = name + '_Mesh'
    return ob


def normalize(ob, target_length):
    (mnx, mny, mnz), (mxx, mxy, mxz) = K.bbox(ob)
    sx, sy, sz = mxx - mnx, mxy - mny, mxz - mnz
    # rotate long axis onto Y
    if sx > sy * 1.05:
        rot = Matrix.Rotation(math.radians(90), 4, 'Z')
        ob.data.transform(rot)
        (mnx, mny, mnz), (mxx, mxy, mxz) = K.bbox(ob)
        sx, sy, sz = mxx - mnx, mxy - mny, mxz - mnz
    cur_len = max(sx, sy)
    scale = target_length / max(cur_len, 1e-6)
    ob.data.transform(Matrix.Diagonal((scale, scale, scale, 1.0)))
    K.center_on_ground(ob)
    ob.data.update()
    return scale


def main():
    rows = []
    out_rt = os.path.join(K.MODELS, GROUP)
    out_pipe = os.path.join(K.PIPE_MODELS, GROUP)
    os.makedirs(out_rt, exist_ok=True)
    os.makedirs(out_pipe, exist_ok=True)
    for spec in MODELS:
        src = os.path.join(SRC_DIR, spec['src'])
        if not os.path.isfile(src):
            print('MISSING', src)
            continue
        K.reset_scene()
        bpy.ops.import_scene.gltf(filepath=src)
        name = spec['name']
        ob = join_meshes('SM_' + name + '_LOD0')
        scale = normalize(ob, spec['length_m'])
        (mnx, mny, mnz), (mxx, mxy, mxz) = K.bbox(ob)
        dims = [round(mxx - mnx, 3), round(mxy - mny, 3), round(mxz - mnz, 3)]
        tris0 = K.tri_count(ob)
        # attribution metadata carried through GLB extras
        ob['author'] = spec['author']
        ob['source'] = spec['source']
        ob['license'] = spec['license']
        ob['label'] = spec['label']
        ob['scale_applied'] = round(scale, 4)
        uv = K.uv_stats(ob)

        lod1 = K.make_lod(ob, 'SM_' + name + '_LOD1', 0.5)
        lod2 = K.make_lod(ob, 'SM_' + name + '_LOD2', 0.2)
        col = K.make_collision(ob, 'SM_' + name + '-col', mat=None)
        tris1, tris2 = K.tri_count(lod1), K.tri_count(lod2)

        rt_path = os.path.join(out_rt, spec['id'] + '.glb')
        rt_bytes = K.export_glb([ob], rt_path, jpeg=False)
        pipe_path = os.path.join(out_pipe, 'SM_' + name + '.glb')
        pipe_bytes = K.export_glb([ob, lod1, lod2, col], pipe_path, jpeg=False)
        fbx_path = os.path.join(out_pipe, 'SM_' + name + '.fbx')
        fbx_bytes = K.export_fbx([ob, col], fbx_path)
        blend_path = os.path.join(K.PIPE_BLEND, 'vehicles', 'SM_' + name + '.blend')
        K.save_source_blend(blend_path)
        gj = K.glb_json(pipe_path)
        mats = [m.get('name', '?') for m in gj.get('materials', [])]
        imgs = len(gj.get('images', []))
        prims = sum(len(m.get('primitives', [])) for m in gj.get('meshes', []))
        row = {
            'name': 'SM_' + name, 'group': GROUP, 'source_id': spec['id'],
            'label': spec['label'], 'source_file': os.path.relpath(src, ROOT).replace('\\', '/'),
            'author': spec['author'], 'license': spec['license'], 'source_url': spec['source'],
            'runtime_glb': os.path.relpath(rt_path, ROOT).replace('\\', '/'),
            'pipeline_glb': os.path.relpath(pipe_path, ROOT).replace('\\', '/'),
            'fbx': os.path.relpath(fbx_path, ROOT).replace('\\', '/'),
            'blend': os.path.relpath(blend_path, ROOT).replace('\\', '/'),
            'runtime_bytes': rt_bytes, 'pipeline_bytes': pipe_bytes, 'fbx_bytes': fbx_bytes,
            'dimensions_m': dims,
            'triangles': {'LOD0': tris0, 'LOD1': tris1, 'LOD2': tris2},
            'lod_ratios': [round(tris1 / max(1, tris0), 3), round(tris2 / max(1, tris0), 3)],
            'vertices': len(ob.data.vertices), 'primitives': prims,
            'materials': mats, 'images': imgs, 'uv': uv,
            'units': 'meters',
            'axis': 'Blender Z-up front -Y; glTF Y-up front +Z; origin at ground centre',
            'collision': 'bbox box (SM_%s-col)' % name,
            'uv_note': 'keeps the author baked UV layout (may repeat outside [0,1] / atlas tiles)',
        }
        rows.append(row)
        print('MOD_ASSET', json.dumps({k: row[k] for k in ('name', 'triangles', 'lod_ratios', 'dimensions_m',
                                                             'materials', 'images', 'uv', 'runtime_bytes')},
                                       ensure_ascii=False))
    out = os.path.join(K.PIPE_METRICS, 'defilade_mod_vehicles_metrics.json')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'generator': 'tools/blender/convert_defilade_mod_vehicles.py',
                   'group': 'vehicles_mod', 'count': len(rows),
                   'total_triangles_lod0': sum(r['triangles']['LOD0'] for r in rows),
                   'assets': rows}, f, ensure_ascii=False, indent=2)
    print('DONE mod vehicles:', [r['name'] for r in rows], '->', out)


if __name__ == '__main__':
    main()
