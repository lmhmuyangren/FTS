"""
把下载到 build-temp/polyhaven 的 Poly Haven CC0 摄影测量道具转成游戏用 GLB。

流程：导入 glTF 1k -> 高模减面（保留轮廓）-> 归中/贴地 -> 贴图 JPEG 重打包 -> GLB。
输出：src/renderer/assets/models/props/*.glb + manifest.json（尺寸/面数/许可/来源）。

用法：blender -b -t 4 --python tools/blender/convert_props.py
"""
import bpy
import json
import os
import sys
import math
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
IN = os.path.join(ROOT, 'build-temp', 'polyhaven')
OUT = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models', 'props')
os.makedirs(OUT, exist_ok=True)

MAX_TRIS = 16000
# fir_tree_01 源模型 7M 面 / 478 MB bin，超出浏览器实时渲染预算，暂不纳入；
# 地图用岩石与掩体代替，后续如有需要可单独做 LOD 版本。
SKIP = {'fir_tree_01'}


def clear_scene():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for block in list(coll):
            if block.users == 0:
                coll.remove(block)


def apply_modifiers(obj):
    # 导入的 glTF 常把多个对象共享同一份 mesh 数据（multi-user），
    # 这种数据不能直接应用修改器；先复制成单用户副本再减面。
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    bpy.context.view_layer.objects.active = obj
    for m in list(obj.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=m.name)
        except Exception as e:
            print('modifier apply failed', obj.name, m.name, e)


def world_bbox(objects):
    pts = []
    for o in objects:
        for c in o.bound_box:
            pts.append(o.matrix_world @ Vector(c))
    if not pts:
        return None
    return ([min(p[i] for p in pts) for i in range(3)],
            [max(p[i] for p in pts) for i in range(3)])


def convert(entry):
    asset_id = entry['id']
    gltf = os.path.join(IN, asset_id, entry['gltf'])
    if not os.path.exists(gltf):
        print('SKIP missing', asset_id)
        return None
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=gltf)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    if not meshes:
        print('SKIP no mesh', asset_id)
        return None

    tris_before = sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons)
    if tris_before > MAX_TRIS:
        ratio = MAX_TRIS / tris_before
        for o in meshes:
            mod = o.modifiers.new('Decimate', 'DECIMATE')
            mod.ratio = ratio
            mod.use_collapse_triangulate = True
            apply_modifiers(o)
    tris_after = sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons)

    # 归中并贴地：只移动顶层对象，保持导入层级不被破坏。
    bb = world_bbox(meshes)
    if bb:
        lo, hi = bb
        dx, dy, dz = -(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]
        for o in bpy.data.objects:
            if o.parent is None:
                o.location.x += dx
                o.location.y += dy
                o.location.z += dz
    bpy.context.view_layer.update()
    bb = world_bbox(meshes)
    size = [round(bb[1][i] - bb[0][i], 4) for i in range(3)] if bb else [0, 0, 0]

    # 重新计算包围盒后进行导出
    bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.data.objects:
        if o.type in ('MESH', 'ARMATURE', 'EMPTY'):
            o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    dest = os.path.join(OUT, f'{asset_id}.glb')
    bpy.ops.export_scene.gltf(
        filepath=dest,
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_image_format='JPEG',
        export_jpeg_quality=88,
        export_materials='EXPORT',
        export_texcoords=True,
        export_normals=True,
    )
    print(f'PROP {asset_id}: {tris_before} -> {tris_after} tris, size={size}, '
          f'{os.path.getsize(dest)/1024/1024:.2f} MB')
    return {
        'id': asset_id,
        'role': entry['role'],
        'file': f'props/{asset_id}.glb',
        'license': entry['license'],
        'source': entry['source'],
        'tier': entry['tier'],
        'triangles': tris_after,
        'sizeMeters': size,
    }


def main():
    with open(os.path.join(IN, 'index.json'), 'r', encoding='utf-8') as f:
        index = json.load(f)
    manifest = []
    for entry in index:
        if entry['id'] in SKIP:
            print('SKIP oversized', entry['id'])
            continue
        result = convert(entry)
        if result:
            manifest.append(result)
    with open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump({
            'generator': 'tools/blender/convert_props.py',
            'source': 'https://polyhaven.com (CC0)',
            'note': 'Poly Haven 1k glTF -> decimated GLB, textures repacked as JPEG.',
            'assets': manifest,
        }, f, ensure_ascii=False, indent=2)
    print('DONE', len(manifest), 'props ->', OUT)


if __name__ == '__main__':
    main()
