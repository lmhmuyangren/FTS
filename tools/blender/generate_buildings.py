"""
写实军用建筑生成器（Blender 4.5，零第三方模型依赖）。

生成三类建筑，供 RTS 主基地/兵营/工厂使用：
  * hq        指挥掩体：混凝土基座、双层指挥楼、雷达罩、天线、沙袋、岗哨灯；
  * barracks  兵营：混凝土营房、坡屋顶、门廊、水塔、轮胎/木箱、天线；
  * factory   战车工厂：混凝土厂房、弧形波纹钢屋顶、卷帘门、排气管、行车梁。

工艺：
  * 所有构件由参数化几何生成，倒角 + 加权法线；
  * 混凝土/枪金属/帆布使用程序化 PBR 贴图（albedo + normal），
    导出前按材质合并，每栋建筑 4–5 个 draw call；
  * UV 以 2m 为周期做立方投影，保证贴图密度一致；
  * 队伍色由 `M_TeamAccent` 材质承载，运行时由 BuildingRenderer 染色；
  * 面朝 -Y（glTF 导出后 +Z），与游戏 yaw 约定一致。

用法：
  blender -b -t 4 --python tools/blender/generate_buildings.py
"""
import bpy
import bmesh
import math
import os
import sys
import json
import struct
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models', 'buildings')
TEX_OUT = os.path.join(ROOT, 'src', 'renderer', 'assets', 'textures', 'character')
os.makedirs(OUT, exist_ok=True)
os.makedirs(TEX_OUT, exist_ok=True)

sys.path.insert(0, HERE)
import lib_textures  # noqa: E402

TEX = lib_textures.ensure_character_textures(TEX_OUT)
print('TEXTURES', {k: tuple(os.path.basename(p) for p in v) for k, v in TEX.items()})


# ---------------------------------------------------------------- 场景与材质
def clear_scene():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes,):
        for block in list(coll):
            if block.users == 0:
                coll.remove(block)
    bpy.context.scene.render.fps = 30


def _load_img(path, non_color=False, max_size=512):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = 'Non-Color' if non_color else 'sRGB'
    try:
        if img.size[0] > max_size:
            img.scale(max_size, max_size)
    except Exception:
        pass
    if img.packed_file is None:
        img.pack()
    return img


def pbr_mat(name, key, metallic=0.0, roughness=0.8, normal_strength=1.0, tint=(1, 1, 1)):
    albedo, normal, _rough = TEX[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Base Color'].default_value = (*tint, 1.0)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = _load_img(albedo, max_size=512)
    tex.location = (-520, 260)
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    if tint != (1, 1, 1):
        mix = nt.nodes.new('ShaderNodeMixRGB')
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Fac'].default_value = 0.65
        mix.inputs['Color2'].default_value = (*tint, 1.0)
        mix.location = (-260, 260)
        nt.links.new(tex.outputs['Color'], mix.inputs['Color1'])
        nt.links.new(mix.outputs['Color'], bsdf.inputs['Base Color'])
    ntex = nt.nodes.new('ShaderNodeTexImage')
    ntex.image = _load_img(normal, non_color=True)
    ntex.location = (-520, -80)
    nmap = nt.nodes.new('ShaderNodeNormalMap')
    nmap.inputs['Strength'].default_value = normal_strength
    nmap.location = (-250, -80)
    nt.links.new(ntex.outputs['Color'], nmap.inputs['Color'])
    nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def plain_mat(name, color, metallic=0.0, roughness=0.7, emission=None, emission_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    if emission is not None:
        bsdf.inputs['Emission Color'].default_value = (*emission, 1.0)
        bsdf.inputs['Emission Strength'].default_value = emission_strength
    return m


MAT_CONCRETE = pbr_mat('M_Concrete', 'concrete', roughness=0.92, normal_strength=1.3)
MAT_STEEL = pbr_mat('M_PaintedSteel', 'painted_metal', metallic=0.35, roughness=0.58,
                    normal_strength=1.1)
MAT_SANDBAG = pbr_mat('M_SandbagCanvas', 'canvas', roughness=0.95,
                      normal_strength=1.5, tint=(0.95, 0.90, 0.76))
MAT_GLASS = plain_mat('M_WindowGlass', (0.018, 0.028, 0.034), metallic=0.35, roughness=0.12,
                      emission=(0.08, 0.07, 0.05), emission_strength=0.7)
MAT_ACCENT = plain_mat('M_TeamAccent', (0.78, 0.80, 0.82), metallic=0.1, roughness=0.35,
                       emission=(0.85, 0.85, 0.85), emission_strength=0.9)
MAT_WARNING = plain_mat('M_HazardYellow', (0.86, 0.62, 0.045), metallic=0.05, roughness=0.62)
MAT_RUBBER = plain_mat('M_Rubber', (0.032, 0.032, 0.034), roughness=0.9)
MAT_RADOME = plain_mat('M_Radome', (0.46, 0.47, 0.45), metallic=0.05, roughness=0.5)

TEXTURED_MATS = {'M_Concrete', 'M_PaintedSteel', 'M_SandbagCanvas'}
PARTS = []


# ---------------------------------------------------------------- 几何工具
def register(obj, material):
    if obj.data.materials:
        obj.data.materials[0] = material
    else:
        obj.data.materials.append(material)
    PARTS.append(obj)
    return obj


def finish(obj, material, smooth=False):
    register(obj, material)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    return obj


def apply_mods(obj):
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
        except Exception as e:
            print('modifier apply failed', obj.name, mod.name, e)


def cube(name, loc, size, material, bevel=0.0, segments=2, smooth=False, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = o.modifiers.new('Bevel', 'BEVEL')
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = 'ANGLE'
        apply_mods(o)
    return finish(o, material, smooth=smooth)


def cyl(name, loc, radius, depth, material, verts=24, rot=(0, 0, 0), smooth=True,
        scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth,
                                        location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, material, smooth=smooth)


def cyl_between(name, p1, p2, radius, material, verts=12):
    a, b = Vector(p1), Vector(p2)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=d.length,
                                        location=(a + b) / 2)
    o = bpy.context.object
    o.name = name
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return finish(o, material)


def sphere(name, loc, radius, material, seg=28, rings=16, scale=(1, 1, 1), smooth=True):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=radius,
                                         location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, material, smooth=smooth)


def torus(name, loc, major, minor, material, rot=(0, 0, 0), maj_seg=28, min_seg=8):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc,
                                     major_segments=maj_seg, minor_segments=min_seg)
    o = bpy.context.object
    o.name = name
    o.rotation_euler = rot
    return finish(o, material, smooth=True)


def half_cyl(name, loc, radius, depth, material, verts=36, rot=(0, 0, 0),
             scale=(1, 1, 1), smooth=True):
    """上半圆柱（拱顶）：切掉局部 Z<0 的部分，避免完整圆柱盖住墙面。"""
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth,
                                        location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    doomed = [v for v in bm.verts if v.co.z < -0.001]
    bmesh.ops.delete(bm, geom=doomed, context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    return finish(o, material, smooth=smooth)


def radome(name, loc, radius, material, rot=(0, 0, 0)):
    """扁球雷达罩：只保留上半球，形成真实雷达天线的罩体。"""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=18, radius=radius,
                                         location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = (1.0, 1.0, 0.45)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    doomed = [v for v in bm.verts if v.co.z < -0.02]
    bmesh.ops.delete(bm, geom=doomed, context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    o.rotation_euler = rot
    return finish(o, material, smooth=True)


def sandbag(name, loc, rot, w=0.95, d=0.52, h=0.30, material=MAT_SANDBAG):
    return cube(name, loc, (w, d, h), material, bevel=0.13, segments=3, smooth=True,
                rot=(0, 0, rot))


def sandbag_arc(cx, cy, radius, start_deg, end_deg, count, rows=2, mat=MAT_SANDBAG):
    """沿圆弧堆两排沙袋，袋与袋之间留自然缝隙。"""
    for row in range(rows):
        z = 0.18 + row * 0.28
        offset = (row % 2) * 0.5
        for i in range(count):
            t = (i + offset) / max(1, count - 1)
            a = math.radians(start_deg + (end_deg - start_deg) * t)
            x = cx + math.cos(a) * (radius + row * 0.12)
            y = cy + math.sin(a) * (radius + row * 0.12)
            sandbag(f'{mat.name}_Bag_{row}_{i}', (x, y, z),
                    a + math.pi / 2 + (0.08 if i % 2 else -0.05), material=mat)


def crate(name, loc, size, rot=0.0):
    """军用木箱：帆布/木质箱体 + 钢制包角。"""
    cube(name, loc, size, MAT_SANDBAG, bevel=0.05, segments=2, rot=(0, 0, rot))
    w, d, h = size
    for sx in (-1, 1):
        for sy in (-1, 1):
            cube(f'{name}_Corner_{sx}_{sy}',
                 (loc[0] + sx * (w / 2 - 0.035), loc[1] + sy * (d / 2 - 0.035), loc[2]),
                 (0.07, 0.07, h + 0.01), MAT_STEEL, bevel=0.01, rot=(0, 0, rot))


def barrel(name, loc, mat=MAT_STEEL):
    cyl(name, loc, 0.34, 0.92, mat, verts=20)
    for dz in (-0.28, 0.0, 0.28):
        torus(f'{name}_Ring_{dz}', (loc[0], loc[1], loc[2] + dz), 0.345, 0.022, MAT_STEEL,
              maj_seg=20, min_seg=6)
    cyl(f'{name}_Cap', (loc[0], loc[1], loc[2] + 0.47), 0.30, 0.03, MAT_STEEL, verts=20)


def window(name, loc, size, rot=(0, 0, 0), frame=MAT_STEEL):
    """内凹窗：钢框 + 深色玻璃。"""
    cube(name, loc, size, MAT_GLASS, bevel=0.01, rot=rot)
    w, d, h = size
    cube(f'{name}_FrameT', (loc[0], loc[1], loc[2] + h / 2), (w + 0.10, d + 0.05, 0.06),
         frame, bevel=0.01, rot=rot)
    cube(f'{name}_FrameB', (loc[0], loc[1], loc[2] - h / 2), (w + 0.10, d + 0.05, 0.06),
         frame, bevel=0.01, rot=rot)
    cube(f'{name}_FrameL', (loc[0] - w / 2, loc[1], loc[2]), (0.06, d + 0.05, h + 0.10),
         frame, bevel=0.01, rot=rot)
    cube(f'{name}_FrameR', (loc[0] + w / 2, loc[1], loc[2]), (0.06, d + 0.05, h + 0.10),
         frame, bevel=0.01, rot=rot)


def ladder(name, x, y, z0, z1, mat=MAT_STEEL):
    for side in (-0.18, 0.18):
        cyl(f'{name}_Rail_{side}', (x + side, y, (z0 + z1) / 2), 0.025, z1 - z0, mat, verts=8)
    steps = max(2, int((z1 - z0) / 0.32))
    for i in range(steps):
        z = z0 + (i + 0.5) * (z1 - z0) / steps
        cube(f'{name}_Step_{i}', (x, y, z), (0.40, 0.035, 0.025), mat, bevel=0.005)


# ---------------------------------------------------------------- 合并 / UV / 导出
def uv_cube(obj, tile=2.0):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.cube_project(cube_size=tile, correct_aspect=True, clip_to_bounds=False,
                            scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')


def merge_by_material(name):
    """把当前 PARTS 按材质合并，减少 draw call；对带贴图材质做 2m 立方 UV。"""
    if not PARTS:
        return []
    bpy.ops.object.select_all(action='DESELECT')
    for o in PARTS:
        o.select_set(True)
    bpy.context.view_layer.objects.active = PARTS[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    groups = {}
    for o in PARTS:
        key = o.data.materials[0].name if o.data.materials else 'none'
        groups.setdefault(key, []).append(o)
    merged = []
    for key, group in groups.items():
        bpy.ops.object.select_all(action='DESELECT')
        for o in group:
            o.select_set(True)
        bpy.context.view_layer.objects.active = group[0]
        bpy.ops.object.join()
        obj = bpy.context.object
        obj.name = f'{name}_{key}'
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        if key in TEXTURED_MATS:
            uv_cube(obj, 2.0)
        merged.append(obj)
    PARTS.clear()
    return merged


def export_glb(name, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    path = os.path.join(OUT, f'{name}.glb')
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_animations=False,
        export_image_format='JPEG',
        export_jpeg_quality=88,
        export_texcoords=True,
        export_normals=True,
    )
    tris = 0
    for o in objs:
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
    size = os.path.getsize(path)
    print(f'EXPORT {name}: {tris} tris, {len(objs)} primitives, {size / 1024 / 1024:.2f} MB')
    return path


def inspect_glb(path):
    with open(path, 'rb') as f:
        data = f.read()
    magic, version, _length = struct.unpack_from('<III', data, 0)
    assert magic == 0x46546C67, 'not a GLB'
    off = 12
    js = None
    while off < len(data):
        clen, ctype = struct.unpack_from('<II', data, off)
        chunk = data[off + 8: off + 8 + clen]
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode('utf-8'))
            break
        off += 8 + clen + ((4 - clen % 4) % 4)
    assert js is not None
    return {
        'meshes': len(js.get('meshes', [])),
        'materials': len(js.get('materials', [])),
        'images': len(js.get('images', [])),
        'nodes': len(js.get('nodes', [])),
        'animations': len(js.get('animations', [])),
        'glb_version': version,
    }


# ---------------------------------------------------------------- HQ 指挥掩体
def build_hq():
    W, D = 10.4, 10.4
    # 基座与主体
    cube('HQ_Foundation', (0, 0, 0.30), (W, D, 0.60), MAT_CONCRETE, bevel=0.10, segments=2)
    cube('HQ_Main', (0, 0, 2.05), (8.8, 8.8, 3.10), MAT_CONCRETE, bevel=0.18, segments=3)
    cube('HQ_RoofSlab', (0, 0, 3.68), (9.5, 9.5, 0.26), MAT_CONCRETE, bevel=0.05)
    # 二层指挥模块
    cube('HQ_Upper', (0, 0.25, 4.50), (6.2, 6.0, 1.75), MAT_CONCRETE, bevel=0.14, segments=3)
    cube('HQ_UpperRoof', (0, 0.25, 5.46), (6.8, 6.6, 0.20), MAT_CONCRETE, bevel=0.04)
    # 入口：内凹门洞、钢门、雨棚、台阶
    cube('HQ_DoorRecess', (0, -4.42, 1.60), (2.8, 0.18, 2.55), MAT_STEEL, bevel=0.02)
    cube('HQ_Door', (0, -4.52, 1.45), (2.10, 0.10, 2.20), MAT_STEEL, bevel=0.03)
    for i in range(2):
        cube(f'HQ_DoorSeam_{i}', (-0.52 + i * 1.04, -4.58, 1.45),
             (0.05, 0.03, 2.05), MAT_GLASS)
    cube('HQ_Canopy', (0, -5.05, 2.95), (4.2, 1.35, 0.16), MAT_CONCRETE, bevel=0.03)
    for sx in (-1, 1):
        cyl(f'HQ_CanopyPost_{sx}', (sx * 1.85, -5.55, 1.55), 0.07, 2.8, MAT_STEEL, verts=10)
    for i, (w, y, z) in enumerate(((4.4, -5.0, 0.55), (4.0, -5.35, 0.36), (3.6, -5.7, 0.18))):
        cube(f'HQ_Step_{i}', (0, y, z), (w, 0.55, 0.18), MAT_CONCRETE, bevel=0.02)
    # 门侧队伍色识别板 + 顶部警示灯
    for sx in (-1, 1):
        cube(f'HQ_AccentDoor_{sx}', (sx * 1.62, -4.53, 1.55), (0.16, 0.06, 1.95),
             MAT_ACCENT, bevel=0.015)
    cube('HQ_AccentRoof', (0, -4.35, 3.80), (7.8, 0.10, 0.14), MAT_ACCENT, bevel=0.01)
    cyl('HQ_BeaconBase', (0, -4.55, 3.95), 0.10, 0.18, MAT_STEEL, verts=10)
    sphere('HQ_Beacon', (0, -4.55, 4.08), 0.11, MAT_ACCENT, seg=12, rings=8)
    # 侧窗与观察缝
    for sx in (-1, 1):
        window(f'HQ_SideWindow_{sx}', (sx * 4.46, -1.4, 2.35), (0.10, 1.7, 0.55),
               frame=MAT_STEEL)
        window(f'HQ_SideWindow2_{sx}', (sx * 4.46, 1.6, 2.35), (0.10, 1.2, 0.45))
    for i in (-1.55, 1.55):
        window(f'HQ_FrontWindow_{i}', (i, -2.78, 4.55), (1.25, 0.10, 0.55))
    # 屋顶设备：空调、通风、线缆
    for i, x in enumerate((-2.0, 0.6)):
        cube(f'HQ_AC_{i}', (x, 2.0, 3.98), (1.25, 1.0, 0.62), MAT_STEEL, bevel=0.04)
        cyl(f'HQ_AC_Fan_{i}', (x, 2.0, 4.30), 0.36, 0.05, MAT_STEEL, verts=16)
        torus(f'HQ_AC_Grill_{i}', (x, 2.0, 4.33), 0.36, 0.025, MAT_STEEL,
              maj_seg=20, min_seg=6)
    cube('HQ_Vent', (2.0, -1.8, 3.92), (1.3, 0.85, 0.45), MAT_STEEL, bevel=0.03)
    for i in range(5):
        cube(f'HQ_VentSlat_{i}', (2.0, -2.24, 3.76 + i * 0.07), (1.15, 0.03, 0.035),
             MAT_STEEL)
    for i in range(3):
        cyl_between(f'HQ_Conduit_{i}', (-3.4 + i * 0.35, 4.48, 3.85),
                    (-3.4 + i * 0.35, 4.48, 5.0), 0.045, MAT_STEEL, verts=8)
    # 雷达罩 + 桅杆 + 天线
    cyl('HQ_RadarPedestal', (2.1, 1.6, 5.62), 0.34, 0.55, MAT_STEEL, verts=14)
    cyl('HQ_RadarMast', (2.1, 1.6, 6.25), 0.11, 1.35, MAT_STEEL, verts=10)
    radome('HQ_Radome', (2.1, 1.6, 6.95), 0.92, MAT_RADOME, rot=(0.10, 0, 0.18))
    torus('HQ_RadomeRim', (2.1, 1.6, 6.64), 0.90, 0.035, MAT_STEEL, maj_seg=28, min_seg=6)
    cyl('HQ_AntennaMast', (-3.6, 3.4, 6.75), 0.055, 5.3, MAT_STEEL, verts=8)
    for i, z in enumerate((4.5, 5.3, 6.1, 6.9)):
        cube(f'HQ_AntennaBar_{i}', (-3.6, 3.4, z), (1.05 - i * 0.12, 0.035, 0.035),
             MAT_STEEL)
    sphere('HQ_AntennaTip', (-3.6, 3.4, 9.42), 0.07, MAT_ACCENT, seg=10, rings=6)
    for i, a in enumerate((0.0, 2.1, 4.2)):
        x = -3.6 + math.cos(a) * 1.7
        y = 3.4 + math.sin(a) * 1.7
        cyl_between(f'HQ_Guy_{i}', (-3.6, 3.4, 8.6), (x, y, 3.8), 0.010, MAT_STEEL, verts=5)
    # 沙袋、岗哨、补给
    sandbag_arc(0, -0.2, 6.05, 205, 335, 14, rows=2)
    for sx in (-1, 1):
        cube(f'HQ_Bollard_{sx}', (sx * 1.55, -5.55, 0.45), (0.22, 0.22, 0.9),
             MAT_STEEL, bevel=0.04)
        cube(f'HQ_BollardCap_{sx}', (sx * 1.55, -5.55, 0.94), (0.28, 0.28, 0.08),
             MAT_WARNING, bevel=0.02)
    crate('HQ_CrateA', (-5.5, -2.8, 0.62), (1.25, 0.85, 1.05), rot=0.18)
    crate('HQ_CrateB', (-5.55, -2.85, 1.35), (0.95, 0.70, 0.55), rot=0.18)
    crate('HQ_CrateC', (3.8, -4.9, 0.52), (1.05, 0.8, 0.85), rot=-0.25)
    barrel('HQ_BarrelA', (4.6, -3.7, 0.46))
    barrel('HQ_BarrelB', (4.65, -2.9, 0.46), MAT_WARNING)
    # 屋顶杂物：沙袋压顶 + 伪装网
    for i, (x, y) in enumerate(((-2.6, -2.2), (-2.0, -2.4), (-1.4, -2.2),
                                (2.8, 2.6), (3.3, 2.2))):
        sandbag(f'HQ_RoofBag_{i}', (x, y, 3.95), i * 0.7)
    cube('HQ_Tarp', (2.6, -2.7, 4.00), (2.4, 1.5, 0.12), MAT_SANDBAG,
         bevel=0.06, rot=(0.05, 0.03, 0.15))
    # 队伍旗
    cyl('HQ_FlagPole', (-4.2, -5.3, 2.4), 0.045, 4.8, MAT_STEEL, verts=8)
    cube('HQ_Flag', (-3.55, -5.3, 4.35), (1.25, 0.035, 0.72), MAT_ACCENT,
         bevel=0.01, rot=(0, 0, -0.06))
    # 外部爬梯
    ladder('HQ_Ladder', 4.55, 3.2, 0.6, 3.6)


# ---------------------------------------------------------------- 兵营
def build_barracks():
    # 基座与营房主体
    cube('BR_Foundation', (0, 0, 0.20), (7.2, 7.2, 0.40), MAT_CONCRETE, bevel=0.08)
    cube('BR_Main', (0, 0, 1.70), (5.8, 5.4, 2.60), MAT_CONCRETE, bevel=0.14, segments=3)
    # 坡屋顶（脊线沿 X）
    for sy in (-1, 1):
        cube(f'BR_Roof_{sy}', (0, sy * 1.52, 3.35), (6.4, 3.35, 0.16), MAT_STEEL,
             bevel=0.03, rot=(sy * math.radians(24), 0, 0))
    cube('BR_Ridge', (0, 0, 3.90), (6.5, 0.22, 0.16), MAT_STEEL, bevel=0.02)
    # 门廊
    cube('BR_Door', (0, -2.74, 1.25), (1.55, 0.10, 2.15), MAT_STEEL, bevel=0.03)
    cube('BR_DoorSeam', (0, -2.81, 1.25), (0.05, 0.03, 1.95), MAT_GLASS)
    cube('BR_Porch', (0, -3.35, 2.62), (3.0, 1.45, 0.14), MAT_SANDBAG, bevel=0.03)
    for sx in (-1, 1):
        cyl(f'BR_PorchPost_{sx}', (sx * 1.28, -3.95, 1.35), 0.075, 2.55, MAT_STEEL, verts=10)
    for i in range(2):
        cube(f'BR_Step_{i}', (0, -3.05 - i * 0.36, 0.46 - i * 0.18), (2.6, 0.45, 0.18),
             MAT_CONCRETE, bevel=0.02)
    # 窗户
    for sx in (-1, 1):
        for i, y in enumerate((-1.2, 1.3)):
            window(f'BR_Window_{sx}_{i}', (sx * 2.94, y, 1.85), (0.10, 1.15, 0.75))
        cube(f'BR_Shutter_{sx}', (sx * 2.99, 1.3, 1.85), (0.06, 1.35, 0.9),
             MAT_STEEL, bevel=0.01)
    # 烟囱 / 炉管
    cyl('BR_StovePipe', (2.0, 1.9, 3.55), 0.16, 2.6, MAT_STEEL, verts=12)
    cyl('BR_StoveCap', (2.0, 1.9, 4.92), 0.30, 0.10, MAT_STEEL, verts=12)
    cyl('BR_StoveCapTop', (2.0, 1.9, 5.02), 0.12, 0.12, MAT_STEEL, verts=10)
    # 后侧水塔
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(f'BR_TankLeg_{sx}_{sy}', (-2.0 + sx * 0.55, 2.7 + sy * 0.55, 1.45),
                0.07, 2.9, MAT_STEEL, verts=8)
    cyl('BR_WaterTank', (-2.0, 2.7, 3.3), 0.78, 1.15, MAT_STEEL, verts=20)
    sphere('BR_TankTop', (-2.0, 2.7, 3.90), 0.78, MAT_STEEL, seg=20, rings=10,
           scale=(1, 1, 0.42))
    cyl('BR_TankPipe', (-2.0, 2.7, 2.4), 0.07, 1.4, MAT_STEEL, verts=8)
    # 天线与队伍旗
    cyl('BR_Antenna', (2.7, -1.9, 4.45), 0.045, 3.7, MAT_STEEL, verts=8)
    for i, z in enumerate((4.2, 4.9, 5.6)):
        cube(f'BR_AntennaBar_{i}', (2.7, -1.9, z), (0.75 - i * 0.1, 0.03, 0.03), MAT_STEEL)
    sphere('BR_AntennaTip', (2.7, -1.9, 6.32), 0.055, MAT_ACCENT, seg=10, rings=6)
    cyl('BR_FlagPole', (-3.25, -2.3, 2.2), 0.04, 4.4, MAT_STEEL, verts=8)
    cube('BR_Flag', (-2.65, -2.3, 4.05), (1.1, 0.03, 0.62), MAT_ACCENT, bevel=0.01)
    # 门前沙袋、补给、轮胎
    sandbag_arc(0, -3.4, 3.55, 205, 335, 10, rows=2)
    crate('BR_CrateA', (-2.7, -3.2, 0.48), (1.0, 0.75, 0.8), rot=0.2)
    crate('BR_CrateB', (2.6, -3.3, 0.42), (0.9, 0.7, 0.68), rot=-0.3)
    barrel('BR_Barrel', (2.75, -2.2, 0.46), MAT_WARNING)
    for i in range(3):
        torus(f'BR_Tire_{i}', (-2.55, 3.9, 0.18 + i * 0.24), 0.46, 0.15, MAT_RUBBER,
              rot=(0, 0, 0.1 * i), maj_seg=22, min_seg=8)
    # 屋顶通风
    for i, x in enumerate((-1.5, 0.2)):
        cube(f'BR_RoofVent_{i}', (x, 0.6, 4.05), (0.8, 0.7, 0.35), MAT_STEEL, bevel=0.03)
    ladder('BR_Ladder', 3.2, 2.2, 0.5, 3.2)


# ---------------------------------------------------------------- 战车工厂
def build_factory():
    # 基座与厂房
    cube('FA_Foundation', (0, 0, 0.24), (9.6, 9.6, 0.48), MAT_CONCRETE, bevel=0.10)
    cube('FA_Main', (0, 0, 1.75), (8.4, 8.4, 2.65), MAT_CONCRETE, bevel=0.16, segments=3)
    # 弧形屋顶：只保留上半圆柱，架在墙顶；下半部分必须切掉，否则会遮住墙面。
    half_cyl('FA_Roof', (0, 0, 3.075), 4.25, 7.9, MAT_STEEL, verts=36,
             rot=(math.radians(90), 0, 0), scale=(1.0, 1.0, 0.55))
    # 屋脊通风带
    cube('FA_RidgeVent', (0, 0, 5.45), (2.6, 7.6, 0.28), MAT_STEEL, bevel=0.03)
    for i in range(9):
        cube(f'FA_RidgeSlat_{i}', (0, -3.6 + i * 0.9, 5.62), (2.35, 0.18, 0.08), MAT_STEEL)
    # 正面卷帘门
    cube('FA_DoorFrame', (0, -4.22, 1.62), (5.8, 0.18, 3.15), MAT_STEEL, bevel=0.04)
    cube('FA_Door', (0, -4.33, 1.55), (5.35, 0.10, 2.85), MAT_STEEL, bevel=0.03)
    for i in range(13):
        cube(f'FA_DoorRib_{i}', (0, -4.40, 0.22 + i * 0.22), (5.25, 0.04, 0.06), MAT_STEEL)
    # 警示条纹门框
    for sx in (-1, 1):
        for i in range(3):
            cube(f'FA_Hazard_{sx}_{i}', (sx * 2.95, -4.30, 0.5 + i * 0.55),
                 (0.16, 0.06, 0.26), MAT_WARNING, rot=(0, 0, 0.35))
    cube('FA_HazardTop', (0, -4.30, 3.22), (5.8, 0.06, 0.14), MAT_WARNING)
    # 侧窗与观察窗
    for sx in (-1, 1):
        for i, y in enumerate((-1.6, 1.8)):
            window(f'FA_SideWindow_{sx}_{i}', (sx * 4.24, y, 2.55), (0.10, 1.5, 0.55))
    window('FA_FrontWindow', (0, -4.24, 4.35), (2.4, 0.10, 0.6))
    # 排气管
    for sx in (-1, 1):
        cyl(f'FA_Exhaust_{sx}', (sx * 3.2, 3.1, 5.15), 0.26, 3.4, MAT_STEEL, verts=14)
        cyl(f'FA_ExhaustCap_{sx}', (sx * 3.2, 3.1, 6.9), 0.38, 0.10, MAT_STEEL, verts=14)
        cyl(f'FA_ExhaustTop_{sx}', (sx * 3.2, 3.1, 6.99), 0.16, 0.12, MAT_STEEL, verts=10)
    # 行车梁 / 检修平台
    for sx in (-1, 1):
        cube(f'FA_CraneRail_{sx}', (sx * 3.4, 0, 4.55), (0.18, 7.2, 0.22), MAT_STEEL, bevel=0.02)
    cube('FA_CraneBeam', (0, 1.2, 4.55), (6.8, 0.22, 0.20), MAT_STEEL, bevel=0.02)
    cyl('FA_Hoist', (0, 1.2, 4.05), 0.08, 0.9, MAT_STEEL, verts=8)
    cube('FA_Hook', (0, 1.2, 3.55), (0.25, 0.18, 0.22), MAT_WARNING, bevel=0.02)
    cube('FA_Platform', (-4.2, -1.0, 3.3), (0.9, 3.4, 0.12), MAT_STEEL, bevel=0.02)
    for i in range(3):
        cyl(f'FA_PlatformPost_{i}', (-4.2, -2.4 + i * 1.4, 1.7), 0.05, 3.2, MAT_STEEL, verts=8)
    ladder('FA_Ladder', -4.65, -1.0, 0.5, 3.4)
    # 管线与屋顶设备
    for i in range(3):
        cyl_between(f'FA_Pipe_{i}', (4.3, -3.6 + i * 1.2, 2.0), (4.3, -3.6 + i * 1.2, 4.4),
                    0.06, MAT_STEEL, verts=8)
    for i, (x, y) in enumerate(((-2.2, -2.6), (1.8, -2.8), (2.6, 2.4))):
        cube(f'FA_RoofBox_{i}', (x, y, 4.55), (1.0, 0.8, 0.5), MAT_STEEL, bevel=0.03)
    # 队伍色横幅与屋顶旗
    cube('FA_AccentBand', (0, -4.27, 3.55), (6.2, 0.07, 0.20), MAT_ACCENT)
    cube('FA_Banner', (-3.6, -4.28, 2.6), (0.75, 0.05, 1.55), MAT_ACCENT, bevel=0.01)
    cyl('FA_FlagPole', (3.6, -2.4, 5.0), 0.045, 4.2, MAT_STEEL, verts=8)
    cube('FA_Flag', (4.2, -2.4, 6.7), (1.15, 0.035, 0.65), MAT_ACCENT, bevel=0.01)
    # 门前沙袋、油桶、木箱
    sandbag_arc(0, -4.6, 4.35, 205, 335, 12, rows=2)
    crate('FA_CrateA', (-5.7, -1.9, 0.52), (1.15, 0.85, 0.9), rot=0.15)
    crate('FA_CrateB', (-5.65, -1.95, 1.16), (0.9, 0.7, 0.45), rot=0.15)
    crate('FA_CrateC', (5.2, -3.4, 0.46), (0.95, 0.75, 0.78), rot=-0.2)
    barrel('FA_BarrelA', (4.2, -2.8, 0.46), MAT_WARNING)
    barrel('FA_BarrelB', (4.9, -2.1, 0.46))
    # 地勤工具：千斤顶/轮挡
    cube('FA_Jack', (-4.4, 1.8, 0.18), (0.8, 0.45, 0.28), MAT_WARNING, bevel=0.03)
    for i, x in enumerate((-4.0, 4.0)):
        cube(f'FA_Chock_{i}', (x, 3.9, 0.16), (0.5, 0.35, 0.28), MAT_RUBBER, bevel=0.03)


# ---------------------------------------------------------------- 主流程
def main():
    clear_scene()
    os.makedirs(OUT, exist_ok=True)
    for name, builder in (('hq', build_hq), ('barracks', build_barracks), ('factory', build_factory)):
        PARTS.clear()
        builder()
        objs = merge_by_material(name)
        path = export_glb(name, objs)
        print('INSPECT', name, inspect_glb(path))
    print('DONE buildings ->', OUT)


main()
