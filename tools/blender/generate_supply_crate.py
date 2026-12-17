"""SM_SupplyCrate - procedurally modelled, baked and exported military supply crate.

Full asset pipeline (run inside Blender, or headless with ``blender -b --python``):

1. build_asset(): clean low-poly parts -> single LOD0 mesh -> UV smart-project +
   pack -> high-poly detail copy (bevel + subdivide + dents + rivets).
2. bake_maps(): BaseColor / Roughness / Metallic / AO / Normal (high -> low,
   tangent space) + derived Curvature and ORM (R=AO, G=Roughness, B=Metallic).
3. finalize(): one canonical PBR material ``M_SupplyCrate_PBR`` (glTF occlusion
   wired), LOD0 / LOD1 / LOD2 (45% / 16%) + ``SM_SupplyCrate-col`` collision box,
   GLB + FBX export and asset-pipeline/crate_metrics.json.

Conventions: Blender Z-up, front faces -Y, units in meters, origin at ground
centre; glTF export is Y-up with front +Z. Rebuild from a clean scene with:
``blender -b -t 4 --python tools/blender/generate_supply_crate.py``.
"""
from __future__ import annotations

import json
import math
import os
import struct
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
PIPE = os.path.join(ROOT, 'asset-pipeline')
BLEND_DIR = os.path.join(PIPE, 'blend')
MODEL_DIR = os.path.join(PIPE, 'models')
TEX_DIR = os.path.join(PIPE, 'textures')
RENDER_DIR = os.path.join(PIPE, 'renders')
for d in (BLEND_DIR, MODEL_DIR, TEX_DIR, RENDER_DIR):
    os.makedirs(d, exist_ok=True)

sys.path.insert(0, HERE)
import lib_textures  # noqa: E402

NAME = 'SM_SupplyCrate'
SIZE = 1024
BLEND_PATH = os.path.join(BLEND_DIR, NAME + '.blend')
GLB_PATH = os.path.join(MODEL_DIR, NAME + '.glb')
FBX_PATH = os.path.join(MODEL_DIR, NAME + '.fbx')
METRICS_PATH = os.path.join(PIPE, 'crate_metrics.json')

# 低模部件集合，join 后得??LOD0
_LOW_PARTS = []
_MATS = {}


def _select(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def _apply_mods(obj):
    _select(obj)
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def _cube(name, loc, dims, mat, bevel=0.0, segments=2, smooth=False):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = o.modifiers.new('Bevel', 'BEVEL')
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = 'ANGLE'
        _apply_mods(o)
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = smooth
    _LOW_PARTS.append(o)
    return o


def _cyl(name, loc, radius, depth, mat, verts=16, rot=(0, 0, 0), smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = smooth
    _LOW_PARTS.append(o)
    return o


def _sphere(name, loc, radius, mat, seg=20, rings=12, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=radius, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    _LOW_PARTS.append(o)
    return o


def _text(name, body, loc, size, mat, extrude=0.0015, rot_z=0.0):
    bpy.ops.object.text_add(location=loc, rotation=(math.pi / 2, 0, rot_z))
    t = bpy.context.object
    t.name = name
    t.data.body = body
    t.data.align_x = 'CENTER'
    t.data.align_y = 'CENTER'
    t.data.size = size
    # 字体曲线分辨率降??2，控制低模面数；喷字细节主要靠贴图法线表??
    t.data.resolution_u = 2
    t.data.extrude = extrude
    t.data.bevel_depth = 0.0003
    t.data.bevel_resolution = 0
    _select(t)
    bpy.ops.object.convert(target='MESH')
    t = bpy.context.object
    t.data.materials.append(mat)
    for p in t.data.polygons:
        p.use_smooth = False
    _LOW_PARTS.append(t)
    return t


def _paint_material():
    """带程序化斑驳的军绿涂装。烘??DIFFUSE 时会被写??BaseColor??"""
    m = bpy.data.materials.new('M_Crate_Paint')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Metallic'].default_value = 0.05
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 13.0
    noise.inputs['Detail'].default_value = 5.0
    noise.inputs['Roughness'].default_value = 0.62
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.34
    ramp.color_ramp.elements[0].color = (0.095, 0.125, 0.072, 1)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.205, 0.245, 0.135, 1)
    nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    # 粗糙度随噪声起伏，模拟旧??积灰
    rnoise = nt.nodes.new('ShaderNodeTexNoise')
    rnoise.inputs['Scale'].default_value = 32.0
    rmap = nt.nodes.new('ShaderNodeMapRange')
    rmap.inputs['From Min'].default_value = 0.0
    rmap.inputs['From Max'].default_value = 1.0
    rmap.inputs['To Min'].default_value = 0.62
    rmap.inputs['To Max'].default_value = 0.9
    nt.links.new(rnoise.outputs['Fac'], rmap.inputs['Value'])
    nt.links.new(rmap.outputs['Result'], bsdf.inputs['Roughness'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    m.diffuse_color = (0.16, 0.20, 0.11, 1)
    return m


def _metal_material():
    m = bpy.data.materials.new('M_Crate_Metal')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Metallic'].default_value = 0.92
    bsdf.inputs['Roughness'].default_value = 0.34
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 26.0
    noise.inputs['Detail'].default_value = 4.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.075, 0.085, 0.09, 1)
    ramp.color_ramp.elements[1].color = (0.23, 0.245, 0.25, 1)
    nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    m.diffuse_color = (0.12, 0.13, 0.14, 1)
    return m


def _rubber_material():
    m = bpy.data.materials.new('M_Crate_Rubber')
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (0.018, 0.020, 0.017, 1)
    bsdf.inputs['Roughness'].default_value = 0.93
    bsdf.inputs['Metallic'].default_value = 0.0
    m.diffuse_color = (0.02, 0.02, 0.017, 1)
    return m


def _stencil_material():
    m = bpy.data.materials.new('M_Crate_Stencil')
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (0.66, 0.56, 0.26, 1)
    bsdf.inputs['Roughness'].default_value = 0.82
    bsdf.inputs['Metallic'].default_value = 0.0
    m.diffuse_color = (0.66, 0.56, 0.26, 1)
    return m


def _make_materials():
    global _MATS
    _MATS = {
        'paint': _paint_material(),
        'metal': _metal_material(),
        'rubber': _rubber_material(),
        'stencil': _stencil_material(),
    }


def _clear_scene():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    # 直接移除全部对象，包括隐藏的高模，避免 .001 重名残留
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.curves, bpy.data.armatures):
        for block in list(coll):
            if block.users == 0:
                coll.remove(block)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)


def build_asset():
    """阶段 1：低模 + 高模 + UV。"""
    global _LOW_PARTS
    _clear_scene()
    _LOW_PARTS = []
    _make_materials()
    paint, metal = _MATS['paint'], _MATS['metal']
    rubber, stencil = _MATS['rubber'], _MATS['stencil']

    # 主箱体：1.10 × 0.70 × 0.78 m（含脚垫??
    _cube('crate_body', (0, 0, 0.405), (1.10, 0.70, 0.63), paint, bevel=0.022, segments=2)
    _cube('crate_lid', (0, 0, 0.735), (1.12, 0.72, 0.075), paint, bevel=0.014, segments=2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _cube(f'foot_{sx}_{sy}', (sx * 0.45, sy * 0.25, 0.03), (0.18, 0.18, 0.06),
                  rubber, bevel=0.012, segments=1)
            _cube(f'corner_{sx}_{sy}', (sx * 0.53, sy * 0.33, 0.405), (0.075, 0.075, 0.63),
                  metal, bevel=0.010, segments=1)
            for z in (0.12, 0.69):
                _cyl(f'corner_bolt_{sx}_{sy}_{z}', (sx * 0.57, sy * 0.33, z), 0.014, 0.012,
                     metal, verts=12, rot=(0, math.pi / 2, 0))
    # 上下包边
    for z in (0.10, 0.70):
        _cube(f'rim_front_{z}', (0, -0.355, z), (1.12, 0.055, 0.055), metal, bevel=0.008, segments=1)
        _cube(f'rim_back_{z}', (0, 0.355, z), (1.12, 0.055, 0.055), metal, bevel=0.008, segments=1)
    for z in (0.10, 0.70):
        for sx in (-1, 1):
            _cube(f'rim_side_{sx}_{z}', (sx * 0.555, 0, z), (0.055, 0.72, 0.055), metal, bevel=0.008, segments=1)
    # 前部锁扣
    for x in (-0.36, 0.0, 0.36):
        _cube(f'latch_base_{x}', (x, -0.365, 0.665), (0.16, 0.045, 0.10), metal, bevel=0.008, segments=1)
        _cube(f'latch_clasp_{x}', (x, -0.385, 0.615), (0.10, 0.030, 0.13), metal, bevel=0.006, segments=1)
        _cyl(f'latch_pin_{x}', (x, -0.385, 0.735), 0.020, 0.13, metal, verts=12, rot=(0, math.pi / 2, 0))
    # 后部铰链
    for x in (-0.36, 0.36):
        _cyl(f'hinge_{x}', (x, 0.36, 0.718), 0.022, 0.18, metal, verts=10, rot=(0, math.pi / 2, 0))
    # 侧提手（U 形）
    for sx in (-1, 1):
        _cube(f'handle_mount_a_{sx}', (sx * 0.565, -0.12, 0.47), (0.045, 0.06, 0.10), metal, bevel=0.008, segments=1)
        _cube(f'handle_mount_b_{sx}', (sx * 0.565, 0.12, 0.47), (0.045, 0.06, 0.10), metal, bevel=0.008, segments=1)
        _cyl(f'handle_grip_{sx}', (sx * 0.605, 0, 0.47), 0.018, 0.30, metal, verts=10, rot=(math.pi / 2, 0, 0))
        _cyl(f'handle_end_a_{sx}', (sx * 0.59, -0.13, 0.47), 0.016, 0.07, metal, verts=12, rot=(0, math.pi / 2, 0))
        _cyl(f'handle_end_b_{sx}', (sx * 0.59, 0.13, 0.47), 0.016, 0.07, metal, verts=12, rot=(0, math.pi / 2, 0))
    # 侧面通气??/ 橡胶防滑
    for sx in (-1, 1):
        for i in range(4):
            _cube(f'vent_{sx}_{i}', (sx * 0.556, -0.10 + i * 0.07, 0.23), (0.012, 0.035, 0.13),
                  rubber, bevel=0.003, segments=1)
    # 正面标牌（军绿底??+ 黄色喷字??
    _cube('stencil_plate', (0, -0.354, 0.405), (0.50, 0.012, 0.20), paint, bevel=0.005, segments=1)
    _text('stencil_762', '7.62x51', (0, -0.362, 0.432), 0.085, stencil, extrude=0.001)
    _text('stencil_lot', 'LOT 04-26', (0, -0.362, 0.352), 0.040, stencil, extrude=0.001)
    _text('stencil_arrow', '^', (0, -0.362, 0.500), 0.045, stencil, extrude=0.001)
    # 小型冲压厂标（背面，朝 +Y，绕 Z 转 180° 保证从背面看文字方向正确）
    _text('stencil_maker', 'A.M.C. 2026', (0, 0.362, 0.30), 0.032, stencil, extrude=0.001, rot_z=math.pi)

    # 合并低模
    _select(_LOW_PARTS[0])
    for o in _LOW_PARTS:
        o.select_set(True)
    bpy.ops.object.join()
    low = bpy.context.object
    low.name = NAME + '_LOD0'
    low.data.name = NAME + '_LOD0_Mesh'
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    _SHADE(low, 35)

    # 只保留一个 UV 层并命名 UVMap，确保烘焙与导出使用同一套 UV
    me = low.data
    while len(me.uv_layers) > 1:
        me.uv_layers.remove(me.uv_layers[len(me.uv_layers) - 1])
    me.uv_layers[0].name = 'UVMap'
    me.uv_layers[0].active_render = True
    me.uv_layers.active_index = 0

    # UV 展开 + 打包
    _select(low)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.018,
                             area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin=0.004, scale=True, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    uv_stats = validate_uv(low)
    print('UV_STATS', json.dumps(uv_stats))

    # 高模：细??+ 倒角 + 噪声凹陷 + 额外铆钉，用于烘焙法??
    high = low.copy()
    high.data = low.data.copy()
    bpy.context.collection.objects.link(high)
    high.name = NAME + '_High'
    high.data.name = NAME + '_High_Mesh'
    _select(high)
    bevel = high.modifiers.new('HighBevel', 'BEVEL')
    bevel.width = 0.004
    bevel.segments = 2
    bevel.limit_method = 'ANGLE'
    _apply_mods(high)
    sub = high.modifiers.new('HighSubdiv', 'SUBSURF')
    sub.subdivision_type = 'SIMPLE'
    sub.levels = 1
    _apply_mods(high)
    disp = high.modifiers.new('HighDents', 'DISPLACE')
    tex = bpy.data.textures.new('CrateDentNoise', 'CLOUDS')
    tex.noise_scale = 0.12
    tex.noise_depth = 2
    disp.texture = tex
    disp.strength = 0.0022
    disp.mid_level = 0.5
    _apply_mods(high)
    # 高模额外铆钉（投影后增加边缘高光细节??
    rivets = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (0.10, 0.26, 0.55, 0.70):
                bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.009, depth=0.010,
                                                    location=(sx * 0.568, sy * 0.355, z),
                                                    rotation=(0, math.pi / 2, 0))
                r = bpy.context.object
                r.name = f'high_rivet_{sx}_{sy}_{z}'
                r.data.materials.append(_MATS['metal'])
                rivets.append(r)
    _select(high)
    for r in rivets:
        r.select_set(True)
    bpy.ops.object.join()
    high = bpy.context.object
    high.name = NAME + '_High'
    high.data.name = NAME + '_High_Mesh'
    high.hide_render = True
    high.hide_set(True)

    # 记录尺寸/面数
    metrics = {
        'name': NAME,
        'units': 'meters',
        'axis': 'Blender Z-up, front -Y; glTF Y-up, front +Z',
        'dimensions_m': [round(v, 4) for v in low.dimensions],
        'low_tris': int(sum(len(p.vertices) - 2 for p in low.data.polygons)),
        'low_verts': len(low.data.vertices),
        'high_tris': int(sum(len(p.vertices) - 2 for p in high.data.polygons)),
        'uv': uv_stats,
    }
    print('BUILD_METRICS', json.dumps(metrics))

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    with open(os.path.join(PIPE, 'crate_build.json'), 'w', encoding='utf-8') as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    return low, high


def _SHADE(obj, angle_deg):
    """按角度平滑：倒角/圆柱面平滑，超过阈值的硬边标记 sharp。"""
    import bmesh
    for p in obj.data.polygons:
        p.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for edge in bm.edges:
        if len(edge.link_faces) == 2:
            try:
                sharp = edge.calc_face_angle() > math.radians(angle_deg)
            except ValueError:
                sharp = False
            edge.smooth = not sharp
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def validate_uv(obj, res=1024):
    """栅格??UV 三角形，统计覆盖??重叠像素，证??UV 无实质重叠??"""
    me = obj.data
    me.calc_loop_triangles()
    uv = me.uv_layers.active.data
    count = np.zeros((res, res), np.int32)
    area = 0.0
    bounds = [1.0, 1.0, 0.0, 0.0]
    for tri in me.loop_triangles:
        try:
            a, b, c = [uv[li].uv for li in tri.loops]
        except Exception:
            continue
        pts = np.array([[a.x, a.y], [b.x, b.y], [c.x, c.y]], dtype=np.float64)
        for x, y in pts:
            bounds[0] = min(bounds[0], x)
            bounds[1] = min(bounds[1], y)
            bounds[2] = max(bounds[2], x)
            bounds[3] = max(bounds[3], y)
        area += abs((pts[1, 0] - pts[0, 0]) * (pts[2, 1] - pts[0, 1]) -
                    (pts[2, 0] - pts[0, 0]) * (pts[1, 1] - pts[0, 1])) * 0.5
        xmin = max(0, int(math.floor(pts[:, 0].min() * res)) - 1)
        xmax = min(res - 1, int(math.ceil(pts[:, 0].max() * res)) + 1)
        ymin = max(0, int(math.floor(pts[:, 1].min() * res)) - 1)
        ymax = min(res - 1, int(math.ceil(pts[:, 1].max() * res)) + 1)
        if xmax < xmin or ymax < ymin:
            continue
        xs = (np.arange(xmin, xmax + 1) + 0.5) / res
        ys = (np.arange(ymin, ymax + 1) + 0.5) / res
        xx, yy = np.meshgrid(xs, ys)
        d = (pts[1, 0] - pts[0, 0]) * (pts[2, 1] - pts[0, 1]) - (pts[2, 0] - pts[0, 0]) * (pts[1, 1] - pts[0, 1])
        if abs(d) < 1e-12:
            continue
        w0 = ((pts[1, 0] - xx) * (pts[2, 1] - yy) - (pts[2, 0] - xx) * (pts[1, 1] - yy)) / d
        w1 = ((pts[2, 0] - xx) * (pts[0, 1] - yy) - (pts[0, 0] - xx) * (pts[2, 1] - yy)) / d
        w2 = 1.0 - w0 - w1
        inside = (w0 >= 1e-4) & (w1 >= 1e-4) & (w2 >= 1e-4)
        if inside.any():
            count[ymin:ymax + 1, xmin:xmax + 1][inside] += 1
    covered = int((count > 0).sum())
    overlap = int((count > 1).sum())
    return {
        'resolution': res,
        'uv_area_sum': round(float(area), 5),
        'coverage_px': covered,
        'coverage_ratio': round(covered / (res * res), 4),
        'overlap_px': overlap,
        'overlap_ratio_of_covered': round(overlap / max(1, covered), 6),
        'bounds': [round(v, 4) for v in bounds],
        'outside_0_1': bool(bounds[0] < -1e-5 or bounds[1] < -1e-5 or bounds[2] > 1 + 1e-5 or bounds[3] > 1 + 1e-5),
    }


# ---------------------------------------------------------------- 烘焙
def _new_image(name, non_color, fill=(0, 0, 0, 1)):
    img = bpy.data.images.get(name)
    if img:
        bpy.data.images.remove(img)
    img = bpy.data.images.new(name, width=SIZE, height=SIZE, alpha=False, float_buffer=False)
    img.generated_color = fill
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    return img


def _target_nodes(obj, image):
    """为每个材质添??激活烘焙目标图像节点??"""
    for slot in obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        node = nt.nodes.get('BAKE_TARGET')
        if node is None:
            node = nt.nodes.new('ShaderNodeTexImage')
            node.name = 'BAKE_TARGET'
            node.location = (-1000, -500)
        node.image = image
        for n in nt.nodes:
            n.select = False
        node.select = True
        nt.nodes.active = node


def _save_img(img, path):
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    print('SAVED', path, os.path.getsize(path))


def _select_only(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def bake_maps():
    """阶段 2：烘??BaseColor / Roughness / Metallic / AO / Normal??"""
    low = bpy.data.objects[NAME + '_LOD0']
    high = bpy.data.objects[NAME + '_High']
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.render.bake.margin = 8
    scene.render.bake.use_clear = True
    scene.render.bake.use_selected_to_active = False
    scene.world.light_settings.distance = 0.2

    base = _new_image('T_SupplyCrate_BaseColor', False, (0.25, 0.25, 0.25, 1))
    rough = _new_image('T_SupplyCrate_Roughness', True, (0.7, 0.7, 0.7, 1))
    metal = _new_image('T_SupplyCrate_Metallic', True, (0.0, 0.0, 0.0, 1))
    ao = _new_image('T_SupplyCrate_AO', True, (1.0, 1.0, 1.0, 1))
    normal = _new_image('T_SupplyCrate_Normal', True, (0.5, 0.5, 1.0, 1))

    paths = {
        'base': os.path.join(TEX_DIR, NAME + '_BaseColor.png'),
        'rough': os.path.join(TEX_DIR, NAME + '_Roughness.png'),
        'metal': os.path.join(TEX_DIR, NAME + '_Metallic.png'),
        'ao': os.path.join(TEX_DIR, NAME + '_AO.png'),
        'normal': os.path.join(TEX_DIR, NAME + '_Normal.png'),
    }

    _select_only(low)
    # 高模暂时移出场景，避免 AO / 颜色烘焙被外壳遮挡（隐藏对象仍可能参与光线求交）
    high_collections = list(high.users_collection) if high else []
    if high:
        for coll in high_collections:
            coll.objects.unlink(high)
    high_was_hidden_render = bool(high.hide_render) if high else False
    if high:
        high.hide_render = False
    _target_nodes(low, base)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_clear=True)
    _save_img(base, paths['base'])

    _target_nodes(low, rough)
    bpy.ops.object.bake(type='ROUGHNESS', use_clear=True)
    _save_img(rough, paths['rough'])

    _target_nodes(low, ao)
    bpy.ops.object.bake(type='AO', use_clear=True)
    _save_img(ao, paths['ao'])

    # Metallic 无独??bake pass：临时把每个材质??metallic 标量接到 Emission
    surfaces = {}
    for slot in low.material_slots:
        mat = slot.material
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        surfaces[mat.name] = out.inputs['Surface'].links[0].from_socket
        em = nt.nodes.new('ShaderNodeEmission')
        em.name = 'MCP_METAL_BAKE'
        mval = float(bsdf.inputs['Metallic'].default_value)
        em.inputs['Color'].default_value = (mval, mval, mval, 1)
        em.inputs['Strength'].default_value = 1.0
        nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    _target_nodes(low, metal)
    bpy.ops.object.bake(type='EMIT', use_clear=True)
    _save_img(metal, paths['metal'])
    for slot in low.material_slots:
        mat = slot.material
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        em = nt.nodes.get('MCP_METAL_BAKE')
        if em:
            nt.nodes.remove(em)
        nt.links.new(surfaces[mat.name], out.inputs['Surface'])

    # 高模 -> 低模法线
    _target_nodes(low, normal)
    bpy.ops.object.select_all(action='DESELECT')
    if high:
        for coll in high_collections:
            coll.objects.link(high)
        high.hide_set(False)
        high.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    scene.render.bake.use_selected_to_active = True
    bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', cage_extrusion=0.04,
                        max_ray_distance=0.2, use_clear=True)
    _save_img(normal, paths['normal'])
    if high:
        high.hide_render = high_was_hidden_render
        high.hide_set(True)
    scene.render.bake.use_selected_to_active = False

    # Curvature 由烘焙法线的切线空间梯度推导（辅助贴图，不进 glTF 标准通道??
    px = np.array(normal.pixels[:], dtype=np.float32).reshape(SIZE, SIZE, 4)
    nxy = px[..., :2] * 2.0 - 1.0
    gx = np.gradient(nxy[..., 0], axis=1)
    gy = np.gradient(nxy[..., 1], axis=0)
    curv = np.clip(np.sqrt(gx * gx + gy * gy) * 5.0, 0.0, 1.0)
    curv_rgb = np.repeat(curv[..., None], 3, axis=2)
    curv_path = os.path.join(TEX_DIR, NAME + '_Curvature.png')
    lib_textures.write_png(curv_path, curv_rgb[::-1])
    print('SAVED', curv_path, os.path.getsize(curv_path))

    # ORM: R=AO, G=Roughness, B=Metallic（Godot/glTF 标准??
    ao_px = np.array(ao.pixels[:], dtype=np.float32).reshape(SIZE, SIZE, 4)[..., 0]
    r_px = np.array(rough.pixels[:], dtype=np.float32).reshape(SIZE, SIZE, 4)[..., 0]
    m_px = np.array(metal.pixels[:], dtype=np.float32).reshape(SIZE, SIZE, 4)[..., 0]
    orm = np.stack([ao_px, r_px, m_px], axis=-1)
    orm_path = os.path.join(TEX_DIR, NAME + '_ORM.png')
    lib_textures.write_png(orm_path, np.clip(orm, 0, 1)[::-1])
    print('SAVED', orm_path, os.path.getsize(orm_path))

    info = {
        'textures': {k: os.path.relpath(v, ROOT).replace('\\', '/') for k, v in paths.items()},
        'orm': os.path.relpath(orm_path, ROOT).replace('\\', '/'),
        'curvature': os.path.relpath(curv_path, ROOT).replace('\\', '/'),
        'resolution': SIZE,
        'normal_bake': 'high-poly -> low-poly, tangent space, cage 0.04 m',
        'ao_bake': 'Cycles AO, 0.2 m',
        'metallic_bake': 'emission scalar pass',
    }
    with open(os.path.join(PIPE, 'crate_bake.json'), 'w', encoding='utf-8') as f:
        json.dump(info, f, ensure_ascii=False, indent=2)
    print('BAKE_METRICS', json.dumps(info))
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    return info


# ---------------------------------------------------------------- 组装/导出
def _image_node(nt, path, non_color):
    img = bpy.data.images.load(path, check_existing=True)
    # 同名文件在多次重建之间会命中旧数据块，必须从磁盘重新加载最新烘焙结果
    try:
        img.reload()
    except Exception:
        pass
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    n = nt.nodes.new('ShaderNodeTexImage')
    n.image = img
    return n


def pbr_material():
    m = bpy.data.materials.new('M_SupplyCrate_PBR')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    base = _image_node(nt, os.path.join(TEX_DIR, NAME + '_BaseColor.png'), False)
    bsdf.inputs['Base Color'].default_value = (1, 1, 1, 1)
    nt.links.new(base.outputs['Color'], bsdf.inputs['Base Color'])
    normal_tex = _image_node(nt, os.path.join(TEX_DIR, NAME + '_Normal.png'), True)
    nmap = nt.nodes.new('ShaderNodeNormalMap')
    nmap.inputs['Strength'].default_value = 1.0
    nt.links.new(normal_tex.outputs['Color'], nmap.inputs['Color'])
    nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    orm = _image_node(nt, os.path.join(TEX_DIR, NAME + '_ORM.png'), True)
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(orm.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
    nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
    # glTF occlusion：识别名??glTF Material Output 的节点组 + Occlusion 输入
    group = bpy.data.node_groups.get('glTF Material Output')
    if group is None:
        group = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
    if not any(getattr(item, 'name', '') == 'Occlusion' for item in group.interface.items_tree):
        group.interface.new_socket(name='Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    gout = nt.nodes.new('ShaderNodeGroup')
    gout.node_tree = group
    nt.links.new(sep.outputs['Red'], gout.inputs['Occlusion'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    m.diffuse_color = (0.16, 0.20, 0.11, 1)
    return m


def _duplicate_lod(src, name, ratio):
    dup = src.copy()
    dup.data = src.data.copy()
    bpy.context.collection.objects.link(dup)
    dup.name = name
    dup.data.name = name + '_Mesh'
    _select(dup)
    dec = dup.modifiers.new('Decimate', 'DECIMATE')
    dec.ratio = ratio
    dec.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=dec.name)
    # 三角化，保证 glTF 切线可计算
    tri = dup.modifiers.new('Triangulate', 'TRIANGULATE')
    tri.quad_method = 'BEAUTY'
    tri.ngon_method = 'BEAUTY'
    bpy.ops.object.modifier_apply(modifier=tri.name)
    return dup


def _collision_mesh(material=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.37))
    col = bpy.context.object
    col.name = NAME + '-col'
    col.data.name = NAME + '_Collision'
    col.scale = (1.06, 0.66, 0.74)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mat = material or _MATS.get('paint') or bpy.data.materials.get('M_Crate_Paint')
    if mat:
        col.data.materials.append(mat)
    return col


def _glb_json(path):
    with open(path, 'rb') as f:
        data = f.read()
    jlen = struct.unpack_from('<I', data, 12)[0]
    return json.loads(data[20:20 + jlen].decode('utf-8'))


def _triangulate(obj):
    _select(obj)
    mod = obj.modifiers.new('Triangulate', 'TRIANGULATE')
    mod.quad_method = 'BEAUTY'
    mod.ngon_method = 'BEAUTY'
    bpy.ops.object.modifier_apply(modifier=mod.name)


def finalize():
    """阶段 3：单 PBR 材质、LOD、碰撞体、GLB/FBX 导出、GLB 指标。"""
    # 幂等：先移除上次运行残留的 LOD/碰撞体/旧 PBR 材质
    for obj_name in (NAME + '_LOD1', NAME + '_LOD2', NAME + '-col'):
        old = bpy.data.objects.get(obj_name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        if not mesh.users:
            bpy.data.meshes.remove(mesh)
    low = bpy.data.objects[NAME + '_LOD0']
    # 清掉旧材质槽和旧 PBR 材质，避免新材质被命名为 M_SupplyCrate_PBR.001
    low.data.materials.clear()
    for old_mat in list(bpy.data.materials):
        if old_mat.name.startswith('M_SupplyCrate_PBR'):
            bpy.data.materials.remove(old_mat)
    mat = pbr_material()
    # 所有 LOD 共享同一个材质
    low.data.materials.append(mat)
    _triangulate(low)
    lod1 = _duplicate_lod(low, NAME + '_LOD1', 0.45)
    lod2 = _duplicate_lod(low, NAME + '_LOD2', 0.16)
    for ob in (lod1, lod2):
        ob.data.materials.clear()
        ob.data.materials.append(mat)
    for old_mat in list(bpy.data.materials):
        if old_mat.name.startswith('M_SupplyCrate_PBR') and old_mat is not mat and old_mat.users == 0:
            bpy.data.materials.remove(old_mat)
    col = _collision_mesh(mat)
    high = bpy.data.objects.get(NAME + '_High')
    if high:
        high.hide_set(True)
        high.hide_render = True

    # 导出 GLB（??LOD0/1/2 + 碰撞体）
    bpy.ops.object.select_all(action='DESELECT')
    for ob in (low, lod1, lod2, col):
        ob.select_set(True)
    bpy.context.view_layer.objects.active = low
    bpy.ops.export_scene.gltf(
        filepath=GLB_PATH,
        export_format='GLB',
        use_selection=True,
        export_apply=False,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials='EXPORT',
        export_image_format='AUTO',
        export_animations=False,
        export_extras=True,
        export_cameras=False,
        export_lights=False,
    )
    print('EXPORTED_GLB', GLB_PATH, os.path.getsize(GLB_PATH))

    # FBX：LOD0 + 碰撞体，米制，Y-up??Z forward（FBX 约定??
    bpy.ops.object.select_all(action='DESELECT')
    low.select_set(True)
    col.select_set(True)
    bpy.context.view_layer.objects.active = low
    bpy.ops.export_scene.fbx(
        filepath=FBX_PATH,
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z',
        axis_up='Y',
        object_types={'MESH'},
        use_mesh_modifiers=True,
        mesh_smooth_type='FACE',
        bake_anim=False,
    )
    print('EXPORTED_FBX', FBX_PATH, os.path.getsize(FBX_PATH))

    # GLB 结构指标
    gltf = _glb_json(GLB_PATH)
    tris = {}
    for mesh in gltf.get('meshes', []):
        count = 0
        for prim in mesh.get('primitives', []):
            if 'indices' in prim:
                count += gltf['accessors'][prim['indices']]['count'] // 3
            else:
                count += gltf['accessors'][prim['attributes']['POSITION']]['count'] // 3
        tris[mesh.get('name', 'mesh')] = count
    metrics = {
        'glb': os.path.relpath(GLB_PATH, ROOT).replace('\\', '/'),
        'fbx': os.path.relpath(FBX_PATH, ROOT).replace('\\', '/'),
        'glb_bytes': os.path.getsize(GLB_PATH),
        'fbx_bytes': os.path.getsize(FBX_PATH),
        'nodes': [n.get('name') for n in gltf.get('nodes', [])],
        'meshes': [m.get('name') for m in gltf.get('meshes', [])],
        'materials': [m.get('name') for m in gltf.get('materials', [])],
        'images': [i.get('name') for i in gltf.get('images', [])],
        'textures': len(gltf.get('textures', [])),
        'triangles': tris,
        'total_triangles': sum(tris.values()),
        'lod_ratios': [round(tris.get(NAME + '_LOD1_Mesh', 0) / max(1, tris.get(NAME + '_LOD0_Mesh', 1)), 3),
                       round(tris.get(NAME + '_LOD2_Mesh', 0) / max(1, tris.get(NAME + '_LOD0_Mesh', 1)), 3)],
    }
    with open(METRICS_PATH, 'w', encoding='utf-8') as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    print('GLB_METRICS', json.dumps(metrics))
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    return metrics


if __name__ == '__main__':
    build_asset()
    bake_maps()
    finalize()
