"""
写实士兵模型生成器 v2（Blender 4.5，零第三方资产依赖）。

相比 v1（方块拼接）的改进：
  * 所有肢体用「变半径放样管」生成，圆润、有肌肉起伏，平滑着色；
  * 现代步兵装备分层：头盔 + NVG 座 + 护目镜 + 面罩、防弹背心 + MOLLE 织带 +
    弹匣袋 / 电台 / 急救包、护肘护膝、战术手套、军靴（鞋底/鞋带/鞋头包边）、
    攻击包 / 电台天线；
  * M4 风格步枪：机匣、护木、M-LOK 槽、枪管、消焰器、弹匣、枪托、握把、
    光学瞄具（英雄版带消音器 + 高倍镜）；
  * 程序化 PBR 贴图（多地形迷彩 / 织物 / 皮革 / 枪金属 / 皮肤 / 头盔），
    以 JPEG 内嵌进 GLB，保证 Three.js 端零外部依赖；
  * 10 个动画片段：idle / walk / run / crouch_idle / crouch_walk / aim /
    shoot / reload / hit / die。

坐标约定：Blender Z 向上，角色面朝 -Y；glTF Y-up 导出后面朝 +Z，
与游戏 `yaw = atan2(dx, dz)` 完全一致。

用法：
  blender -b -t 2 --python tools/blender/generate_soldier_v2.py
"""
import bpy
import math
import os
import sys
import struct
import json
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models')
TEX_OUT = os.path.join(ROOT, 'src', 'renderer', 'assets', 'textures', 'character')
os.makedirs(OUT, exist_ok=True)
os.makedirs(TEX_OUT, exist_ok=True)

sys.path.insert(0, HERE)
import lib_textures  # noqa: E402

TEX = lib_textures.ensure_character_textures(TEX_OUT)
print('TEXTURES', {k: tuple(os.path.basename(p) for p in v) for k, v in TEX.items()})


# ---------------------------------------------------------------- 基础工具
def clear_scene():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.curves):
        for block in list(coll):
            if block.users == 0:
                coll.remove(block)
    for action in list(bpy.data.actions):
        bpy.data.actions.remove(action)
    bpy.context.scene.render.fps = 30
    bpy.context.scene.frame_set(1)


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
    """带真实贴图的 PBR 材质（基础色 + 法线；粗糙度/金属度用标量，glTF 导出稳定）。"""
    albedo, normal, _rough = TEX[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Base Color'].default_value = (*tint, 1.0)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = _load_img(albedo, max_size=1024 if key == 'camo' else 512)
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


def plain_mat(name, color, metallic=0.0, roughness=0.7):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    return m


MATS = {
    'camo': pbr_mat('M_Uniform_Multicam', 'camo', roughness=0.88, normal_strength=1.3),
    'canvas': pbr_mat('M_Uniform_Canvas', 'canvas', roughness=0.92, normal_strength=1.2),
    'vest': pbr_mat('M_Vest_Olive', 'vest', roughness=0.84, normal_strength=1.1),
    'nylon': pbr_mat('M_Nylon_Black', 'nylon', roughness=0.68, normal_strength=0.8),
    'hivis': pbr_mat('M_Vest_HiVis', 'hivis', roughness=0.78, normal_strength=1.0),
    'helmet': pbr_mat('M_Helmet_Cover', 'helmet', roughness=0.72, normal_strength=1.0),
    'leather': pbr_mat('M_Leather', 'leather', roughness=0.58, normal_strength=1.6),
    'metal': pbr_mat('M_Gunmetal', 'metal', metallic=0.75, roughness=0.4, normal_strength=0.7),
    'skin': pbr_mat('M_Skin', 'skin', roughness=0.55, normal_strength=0.5),
    'glass': plain_mat('M_Optic_Glass', (0.03, 0.09, 0.11), metallic=0.25, roughness=0.08),
    'hardhat': plain_mat('M_HardHat_White', (0.72, 0.70, 0.63), roughness=0.42),
    'rubber': plain_mat('M_Rubber', (0.035, 0.035, 0.036), roughness=0.9),
    'patch': plain_mat('M_Patch_IR', (0.10, 0.13, 0.09), roughness=0.9),
    'ant': plain_mat('M_Antenna', (0.02, 0.02, 0.02), metallic=0.2, roughness=0.55),
}

PARTS = []


def register(obj, material):
    if obj.data.materials:
        obj.data.materials[0] = material
    else:
        obj.data.materials.append(material)
    PARTS.append(obj)
    return obj


def finish(obj, material, smooth=True, weighted=True):
    register(obj, material)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    if weighted and smooth:
        mod = obj.modifiers.new('WeightedNormal', 'WEIGHTED_NORMAL')
        mod.keep_sharp = True
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
        except Exception as e:
            print('weighted normal apply failed', obj.name, e)
    return obj


def apply_mods(obj):
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
        except Exception as e:
            print('modifier apply failed', obj.name, mod.name, e)


def cube(name, loc, scale, material, bevel=0.0, segments=3, smooth=False):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = o.modifiers.new('Bevel', 'BEVEL')
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = 'ANGLE'
        apply_mods(o)
    return finish(o, material, smooth=smooth)


def cyl(name, loc, radius, depth, material, verts=20, rot=(0, 0, 0), smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    return finish(o, material, smooth=smooth)


def cyl_between(name, p1, p2, radius, material, verts=20):
    a, b = Vector(p1), Vector(p2)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object
    o.name = name
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return finish(o, material)


def sphere(name, loc, radius, material, seg=28, rings=18, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=radius, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, material)


def torus(name, loc, major, minor, material, rot=(0, 0, 0), maj_seg=32, min_seg=10):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc)
    o = bpy.context.object
    o.name = name
    o.rotation_euler = rot
    return finish(o, material)


def loft(name, points, radii, material, sides=20, cap=True, smooth=True):
    """沿折线生成变半径管（椭圆截面）。radii: [(rx, ry), ...]。"""
    pts = [Vector(p) for p in points]
    n = len(pts)
    verts, faces, uvs = [], [], []
    for i, p in enumerate(pts):
        if i == 0:
            tangent = (pts[1] - pts[0])
        elif i == n - 1:
            tangent = (pts[-1] - pts[-2])
        else:
            tangent = (pts[i + 1] - pts[i - 1])
        tangent.normalize()
        up = Vector((0, 0, 1)) if abs(tangent.z) < 0.92 else Vector((0, 1, 0))
        side = tangent.cross(up)
        if side.length < 1e-5:
            side = tangent.cross(Vector((1, 0, 0)))
        side.normalize()
        normal = side.cross(tangent).normalized()
        rx, ry = radii[i]
        for j in range(sides):
            a = 2 * math.pi * j / sides
            verts.append(tuple(p + side * (math.cos(a) * rx) + normal * (math.sin(a) * ry)))
            uvs.append((j / sides, i / max(1, n - 1)))
    for i in range(n - 1):
        for j in range(sides):
            a = i * sides + j
            b = i * sides + (j + 1) % sides
            c = (i + 1) * sides + (j + 1) % sides
            d = (i + 1) * sides + j
            faces.append((a, b, c, d))
    if cap:
        c0 = len(verts)
        verts.append(tuple(pts[0]))
        uvs.append((0.5, 0.0))
        c1 = len(verts)
        verts.append(tuple(pts[-1]))
        uvs.append((0.5, 1.0))
        for j in range(sides):
            faces.append((c0, (j + 1) % sides, j))
            base = (n - 1) * sides
            faces.append((c1, base + j, base + (j + 1) % sides))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    uv_layer = mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            uv_layer.data[li].uv = uvs[vi] if vi < len(uvs) else (0, 0)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return finish(obj, material, smooth=smooth, weighted=smooth)


def capsule(name, p1, p2, r1, r2, material, sides=20, bulge=1.06):
    a, b = Vector(p1), Vector(p2)
    d = (b - a)
    pts, rad = [], []
    profile = [(0.0, 0.52), (0.06, 0.9), (0.22, 1.0), (0.5, 1.0), (0.78, 1.0), (0.94, 0.9), (1.0, 0.52)]
    for t, k in profile:
        p = a + d * t
        r = (r1 * (1 - t) + r2 * t) * k
        rx = r * (bulge if 0.2 < t < 0.8 else 1.0)
        pts.append(tuple(p))
        rad.append((rx, r))
    return loft(name, pts, rad, material, sides=sides)


# ---------------------------------------------------------------- 骨架
BONE_NAMES = [
    'root', 'pelvis', 'spine', 'chest', 'neck', 'head',
    'shoulder.L', 'upperarm.L', 'forearm.L', 'hand.L',
    'shoulder.R', 'upperarm.R', 'forearm.R', 'hand.R',
    'thigh.L', 'shin.L', 'foot.L',
    'thigh.R', 'shin.R', 'foot.R',
]


def build_armature():
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
    arm = bpy.context.object
    arm.name = 'SoldierArmature'
    arm.data.name = 'SoldierRig'
    edit = arm.data.edit_bones
    for b in list(edit):
        edit.remove(b)

    def bone(name, head, tail, parent=None, roll=0.0):
        b = edit.new(name)
        b.head = head
        b.tail = tail
        b.roll = roll
        if parent:
            b.parent = edit[parent]
        return b

    bone('root', (0, 0, 0.96), (0, 0, 1.03))
    bone('pelvis', (0, 0, 0.98), (0, 0, 1.09), 'root')
    bone('spine', (0, 0, 1.09), (0, 0, 1.31), 'pelvis')
    bone('chest', (0, 0, 1.31), (0, 0, 1.49), 'spine')
    bone('neck', (0, 0, 1.49), (0, 0, 1.585), 'chest')
    bone('head', (0, 0, 1.585), (0, 0, 1.79), 'neck')
    for side, sx in (('L', -1), ('R', 1)):
        bone(f'shoulder.{side}', (sx * 0.055, 0, 1.47), (sx * 0.19, 0, 1.475), 'chest')
        bone(f'upperarm.{side}', (sx * 0.20, 0, 1.465), (sx * 0.255, 0.005, 1.225), f'shoulder.{side}')
        bone(f'forearm.{side}', (sx * 0.255, 0.005, 1.225), (sx * 0.285, 0.018, 0.995), f'upperarm.{side}')
        bone(f'hand.{side}', (sx * 0.285, 0.018, 0.995), (sx * 0.29, 0.026, 0.915), f'forearm.{side}')
        bone(f'thigh.{side}', (sx * 0.098, 0, 0.975), (sx * 0.118, 0.004, 0.555), 'pelvis')
        bone(f'shin.{side}', (sx * 0.118, 0.004, 0.555), (sx * 0.126, 0.014, 0.115), f'thigh.{side}')
        bone(f'foot.{side}', (sx * 0.126, 0.014, 0.115), (sx * 0.126, -0.115, 0.045), f'shin.{side}')
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in arm.data.bones:
        b.use_deform = True
    return arm


def bind(obj, arm, bone_name):
    """刚性蒙皮：对象挂到骨骼，保持世界坐标。现代战术装备分件正好是硬表面。"""
    bpy.context.view_layer.update()
    world = obj.matrix_world.copy()
    obj.parent = arm
    obj.parent_type = 'BONE'
    obj.parent_bone = bone_name
    bpy.context.view_layer.update()
    obj.matrix_parent_inverse = (arm.matrix_world @ arm.pose.bones[bone_name].matrix).inverted()
    obj.matrix_world = world
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- 身体
def build_body(cfg):
    arm = build_armature()
    camo = MATS[cfg['uniform']]
    vest_mat = MATS[cfg['vest']]

    def add(obj, bone):
        bind(obj, arm, bone)
        return obj

    # 躯干：从骨盆到肩部的连续放样，前胸略厚（防弹衣内衬）。
    add(loft('torso', [
        (0, 0.008, 0.96), (0, 0.005, 1.04), (0, 0.0, 1.15),
        (0, -0.008, 1.28), (0, -0.004, 1.39), (0, 0, 1.47),
    ], [(0.165, 0.108), (0.158, 0.104), (0.163, 0.112),
        (0.196, 0.128), (0.218, 0.132), (0.205, 0.122)], camo, sides=24), 'spine')

    # 骨盆 / 臀部
    add(loft('pelvis_mesh', [
        (0, 0.006, 0.90), (0, 0.004, 0.955), (0, 0, 1.035),
    ], [(0.145, 0.098), (0.168, 0.112), (0.162, 0.108)], camo, sides=24), 'pelvis')

    # 颈部（皮肤 + 围脖）
    add(cyl('neck_mesh', (0, 0.006, 1.535), 0.052, 0.11, MATS['skin'], verts=20), 'neck')
    add(torus('neck_gaiter', (0, 0.004, 1.515), 0.064, 0.021, MATS['nylon'], maj_seg=24, min_seg=8), 'neck')

    # 头：球体 + 下颌，面罩遮住下半脸，只露出眼周。
    add(sphere('head_mesh', (0, -0.004, 1.678), 0.093, MATS['skin'], scale=(0.92, 1.0, 1.06)), 'head')
    add(sphere('jaw', (0, -0.042, 1.628), 0.062, MATS['skin'], seg=20, rings=14, scale=(1.0, 0.95, 0.85)), 'head')
    add(cube('face_mask', (0, -0.078, 1.648), (0.135, 0.048, 0.095), MATS['nylon'], bevel=0.026, segments=4), 'head')
    # 护目镜：镜框 + 镜片 + 头带
    add(cube('goggle_frame', (0, -0.094, 1.711), (0.158, 0.035, 0.052), MATS['rubber'], bevel=0.020, segments=4), 'head')
    add(cube('goggle_lens', (0, -0.113, 1.711), (0.138, 0.012, 0.038), MATS['glass'], bevel=0.014, segments=4), 'head')
    add(torus('goggle_strap', (0, 0.0, 1.712), 0.101, 0.010, MATS['rubber'], maj_seg=28, min_seg=8), 'head')
    # 头盔：半球壳 + 帽檐 + 侧轨 + NVG 座
    helmet_mat = MATS['hardhat'] if cfg.get('hardhat') else MATS['helmet']
    add(sphere('helmet_shell', (0, 0.004, 1.742), 0.118, helmet_mat, seg=32, rings=20, scale=(1.0, 1.05, 0.92)), 'head')
    add(torus('helmet_rim', (0, 0.004, 1.690), 0.117, 0.011, helmet_mat if cfg.get('hardhat') else MATS['nylon'], maj_seg=32, min_seg=8), 'head')
    if cfg.get('hardhat'):
        add(torus('hardhat_brim', (0, -0.055, 1.700), 0.132, 0.014, helmet_mat, maj_seg=28, min_seg=8), 'head')
    else:
        add(cube('nvg_mount', (0, -0.126, 1.762), (0.05, 0.028, 0.038), MATS['metal'], bevel=0.008), 'head')
        add(cube('nvg_arm', (0, -0.145, 1.742), (0.022, 0.035, 0.014), MATS['metal'], bevel=0.005), 'head')
        add(cube('helmet_rail_l', (-0.116, -0.012, 1.724), (0.012, 0.09, 0.018), MATS['nylon'], bevel=0.004), 'head')
        add(cube('helmet_rail_r', (0.116, -0.012, 1.724), (0.012, 0.09, 0.018), MATS['nylon'], bevel=0.004), 'head')
        add(cube('helmet_patch_l', (-0.075, -0.096, 1.755), (0.032, 0.008, 0.024), MATS['patch'], bevel=0.002), 'head')
        add(cube('helmet_patch_r', (0.075, -0.096, 1.755), (0.032, 0.008, 0.024), MATS['patch'], bevel=0.002), 'head')

    # 防弹背心：前后插板 + 肩带 + 腰封
    add(cube('plate_front', (0, -0.145, 1.315), (0.305, 0.062, 0.335), vest_mat, bevel=0.045, segments=5, smooth=True), 'spine')
    add(cube('plate_back', (0, 0.143, 1.325), (0.30, 0.058, 0.31), vest_mat, bevel=0.040, segments=5, smooth=True), 'spine')
    for sx in (-1, 1):
        add(cube(f'strap_{sx}', (sx * 0.105, 0.002, 1.455), (0.072, 0.23, 0.042), vest_mat, bevel=0.018, segments=4, smooth=True), 'chest')
        add(cube(f'cummerbund_{sx}', (sx * 0.173, 0.005, 1.19), (0.058, 0.19, 0.15), vest_mat, bevel=0.022, segments=4, smooth=True), 'spine')
    add(cube('belt', (0, 0, 1.065), (0.345, 0.245, 0.062), MATS['nylon'], bevel=0.018, segments=4, smooth=True), 'pelvis')
    add(cube('buckle', (0, -0.128, 1.065), (0.06, 0.018, 0.042), MATS['metal'], bevel=0.008), 'pelvis')

    # MOLLE 织带：横向 3 条 + 纵向短织带（真实背心的识别特征）
    for row in range(3):
        z = 1.405 - row * 0.065
        add(cube(f'molle_h_{row}', (0, -0.181, z), (0.275, 0.008, 0.017), MATS['nylon'], bevel=0.003), 'spine')
        for col in range(6):
            x = -0.115 + col * 0.046
            add(cube(f'molle_v_{row}_{col}', (x, -0.186, z), (0.009, 0.007, 0.052), MATS['nylon'], bevel=0.002), 'spine')
    # 弹匣袋 ×3（带翻盖和按扣）
    for i, x in enumerate((-0.092, 0.0, 0.092)):
        add(cube(f'mag_pouch_{i}', (x, -0.213, 1.275), (0.082, 0.055, 0.115), vest_mat, bevel=0.018, segments=4, smooth=True), 'spine')
        add(cube(f'mag_flap_{i}', (x, -0.226, 1.334), (0.078, 0.032, 0.028), vest_mat, bevel=0.010, segments=3, smooth=True), 'spine')
        add(cube(f'mag_snap_{i}', (x, -0.242, 1.318), (0.014, 0.008, 0.012), MATS['metal'], bevel=0.002), 'spine')
    # 胸前行政袋、电台、急救包
    add(cube('admin_pouch', (0, -0.216, 1.408), (0.135, 0.032, 0.062), vest_mat, bevel=0.012, segments=3, smooth=True), 'chest')
    add(cube('radio_pouch', (-0.145, -0.205, 1.435), (0.075, 0.045, 0.095), MATS['nylon'], bevel=0.014, segments=3, smooth=True), 'chest')
    add(cyl('radio_antenna', (-0.155, -0.19, 1.565), 0.006, 0.19, MATS['ant'], verts=10), 'chest')
    add(cube('ifak_pouch', (0.175, -0.13, 1.205), (0.06, 0.075, 0.10), MATS['nylon'], bevel=0.018, segments=3, smooth=True), 'spine')
    add(cube('ifak_cross_v', (0.175, -0.169, 1.212), (0.012, 0.004, 0.05), plain_mat('M_MedRed', (0.55, 0.05, 0.04), roughness=0.7), bevel=0.001), 'spine')
    add(cube('ifak_cross_h', (0.175, -0.169, 1.212), (0.04, 0.004, 0.012), plain_mat('M_MedRed2', (0.55, 0.05, 0.04), roughness=0.7), bevel=0.001), 'spine')

    # 攻击包（背部）
    if cfg.get('backpack', True):
        add(cube('assault_pack', (0, 0.205, 1.30), (0.225, 0.105, 0.265), MATS[cfg.get('pack_mat', 'canvas')], bevel=0.045, segments=4, smooth=True), 'chest')
        add(cube('pack_lid', (0, 0.212, 1.415), (0.215, 0.115, 0.055), MATS[cfg.get('pack_mat', 'canvas')], bevel=0.02, segments=3, smooth=True), 'chest')
        for sx in (-1, 1):
            add(cube(f'pack_strap_{sx}', (sx * 0.10, 0.155, 1.42), (0.035, 0.10, 0.09), MATS['nylon'], bevel=0.01, segments=3, smooth=True), 'chest')
    if cfg.get('hero'):
        add(cyl('pack_antenna', (0.10, 0.24, 1.60), 0.007, 0.42, MATS['ant'], verts=8), 'chest')

    # 手臂
    for side, sx in (('L', -1), ('R', 1)):
        shoulder = (sx * 0.20, 0, 1.465)
        elbow = (sx * 0.255, 0.005, 1.225)
        wrist = (sx * 0.285, 0.018, 0.995)
        add(sphere(f'shoulder_pad_{side}', (sx * 0.207, 0, 1.452), 0.072, camo, seg=24, rings=16, scale=(1.0, 1.05, 0.9)), f'upperarm.{side}')
        add(capsule(f'upperarm_{side}', shoulder, elbow, 0.060, 0.050, camo), f'upperarm.{side}')
        add(cube(f'elbow_pad_{side}', (sx * 0.257, 0.012, 1.218), (0.085, 0.085, 0.075), MATS['nylon'], bevel=0.026, segments=4, smooth=True), f'forearm.{side}')
        add(capsule(f'forearm_{side}', elbow, wrist, 0.054, 0.042, camo), f'forearm.{side}')
        # 战术手套：掌部 + 4 指 + 拇指 + 护腕
        add(cube(f'glove_{side}', (sx * 0.288, 0.016, 0.958), (0.072, 0.078, 0.085), MATS['leather'], bevel=0.022, segments=4, smooth=True), f'hand.{side}')
        for f in range(4):
            add(capsule(f'finger_{side}_{f}', (sx * 0.288 + (f - 1.5) * 0.016, 0.004, 0.925), (sx * 0.288 + (f - 1.5) * 0.017, 0.010, 0.885), 0.011, 0.009, MATS['leather'], sides=10), f'hand.{side}')
        add(capsule(f'thumb_{side}', (sx * 0.318, 0.004, 0.95), (sx * 0.325, -0.018, 0.925), 0.014, 0.010, MATS['leather'], sides=10), f'hand.{side}')
        add(torus(f'wrist_cuff_{side}', (sx * 0.286, 0.016, 1.005), 0.047, 0.012, MATS['nylon'], maj_seg=20, min_seg=6), f'hand.{side}')
        # 小臂口袋
        add(cube(f'arm_pocket_{side}', (sx * 0.295, -0.035, 1.115), (0.045, 0.032, 0.065), camo, bevel=0.012, segments=3, smooth=True), f'forearm.{side}')

    # 腿
    for side, sx in (('L', -1), ('R', 1)):
        hip = (sx * 0.098, 0, 0.975)
        knee = (sx * 0.118, 0.004, 0.555)
        ankle = (sx * 0.126, 0.014, 0.115)
        add(capsule(f'thigh_{side}', hip, knee, 0.090, 0.070, camo), f'thigh.{side}')
        add(cube(f'knee_pad_{side}', (sx * 0.118, -0.062, 0.565), (0.105, 0.065, 0.14), MATS['nylon'], bevel=0.032, segments=4, smooth=True), f'shin.{side}')
        add(torus(f'knee_strap_{side}', (sx * 0.118, 0.0, 0.60), 0.078, 0.012, MATS['nylon'], maj_seg=20, min_seg=6), f'shin.{side}')
        add(capsule(f'shin_{side}', knee, ankle, 0.072, 0.050, camo), f'shin.{side}')
        # 军靴：靴筒 + 脚背 + 鞋底 + 鞋头 + 鞋带
        add(loft(f'boot_{side}', [
            (sx * 0.126, 0.014, 0.22), (sx * 0.126, 0.010, 0.12),
            (sx * 0.126, -0.020, 0.075), (sx * 0.126, -0.090, 0.055),
            (sx * 0.126, -0.145, 0.050),
        ], [(0.062, 0.058), (0.060, 0.062), (0.066, 0.055), (0.058, 0.043), (0.042, 0.032)],
            MATS['leather'], sides=20), f'foot.{side}')
        add(cube(f'sole_{side}', (sx * 0.126, -0.055, 0.020), (0.125, 0.285, 0.040), MATS['rubber'], bevel=0.012, segments=3, smooth=True), f'foot.{side}')
        add(cube(f'toe_cap_{side}', (sx * 0.126, -0.165, 0.055), (0.095, 0.055, 0.055), MATS['leather'], bevel=0.020, segments=4, smooth=True), f'foot.{side}')
        for l in range(3):
            add(cyl_between(f'lace_{side}_{l}', (sx * 0.126 - 0.045, -0.035 - l * 0.022, 0.09 + l * 0.018),
                            (sx * 0.126 + 0.045, -0.035 - l * 0.022, 0.09 + l * 0.018),
                            0.005, MATS['rubber'], verts=8), f'foot.{side}')
        # 大腿弹匣包 / 腿挂
        if side == 'R' or cfg.get('hero'):
            add(cube(f'drop_pouch_{side}', (sx * 0.185, -0.02, 0.72), (0.075, 0.105, 0.15), MATS['nylon'], bevel=0.022, segments=4, smooth=True), f'thigh.{side}')
            add(torus(f'drop_strap_{side}', (sx * 0.118, 0.0, 0.80), 0.093, 0.011, MATS['nylon'], maj_seg=22, min_seg=6), f'thigh.{side}')

    return arm


def merge_skinned_parts(arm, parts):
    """把「刚性骨骼挂载」的零件转成蒙皮权重并合并为一个 SkinnedMesh。

    glTF 会把每个分件导出为独立节点：士兵原本 130+ 个分件就是 130+ 次 draw call，
    4 个近景士兵就超过 500 次。合并后按材质拆 primitive（约 14 个），近景 20 个
    士兵的 draw call 从 2600+ 降到约 280，同时动作外观与刚性挂载完全一致
    （每个顶点权重 1.0 绑定到原骨骼）。
    """
    bpy.context.view_layer.update()
    bone_of = {}
    for obj in parts:
        if obj.parent_type == 'BONE':
            bone_of[obj.name] = obj.parent_bone
    for obj in parts:
        bone = bone_of.get(obj.name)
        if not bone:
            continue
        world = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = Matrix.Identity(4)
        # 把世界（=骨架空间）坐标烘进网格，之后蒙皮变形直接基于该空间。
        obj.data.transform(world)
        obj.data.update()
        vg = obj.vertex_groups.new(name=bone)
        vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
        mod = obj.modifiers.new('Armature', 'ARMATURE')
        mod.object = arm
    bpy.ops.object.select_all(action='DESELECT')
    for obj in parts:
        obj.select_set(True)
    active = parts[0]
    bpy.context.view_layer.objects.active = active
    bpy.ops.object.join()
    body = bpy.context.object
    body.name = 'SoldierBody'
    body.data.name = 'SoldierBodyMesh'
    # 顶点已在骨架空间：对象父级设为骨架，父逆矩阵保持单位。
    body.parent = arm
    body.parent_type = 'OBJECT'
    body.matrix_parent_inverse = Matrix.Identity(4)
    body.matrix_world = Matrix.Identity(4)
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.material_slot_remove_unused()
    print(f'MERGED parts={len(parts)} -> meshes=1 materials={len(body.data.materials)}')
    return body


# ---------------------------------------------------------------- 步枪（M4 风格）
def build_rifle(cfg):
    """低戒备姿态：枪口朝下（-Z），枪托朝上；抬臂 90° 后枪口自然朝前（-Y）。"""
    parts = []

    def g(name, obj):
        parts.append(obj)
        return obj

    # 握把（贴合右手掌心）
    g('rifle_grip', cube('rifle_grip', (0.292, 0.010, 0.946), (0.038, 0.052, 0.092), MATS['nylon'], bevel=0.010, segments=3, smooth=True))
    # 机匣 + 顶部导轨
    g('rifle_receiver', cube('rifle_receiver', (0.292, 0.004, 1.015), (0.058, 0.20, 0.082), MATS['metal'], bevel=0.012, segments=3, smooth=True))
    g('rifle_rail', cube('rifle_rail', (0.292, 0.0, 1.060), (0.042, 0.215, 0.014), MATS['metal'], bevel=0.004))
    for i in range(8):
        g(f'rail_tooth_{i}', cube(f'rail_tooth_{i}', (0.292, -0.095 + i * 0.027, 1.070), (0.036, 0.010, 0.008), MATS['metal'], bevel=0.001))
    # 护木 + M-LOK 槽
    g('rifle_handguard', cube('rifle_handguard', (0.292, -0.185, 1.010), (0.052, 0.185, 0.060), MATS['metal'], bevel=0.012, segments=3, smooth=True))
    for i in range(3):
        g(f'mlok_{i}', cube(f'mlok_{i}', (0.292, -0.135 - i * 0.055, 0.982), (0.036, 0.032, 0.010), MATS['rubber'], bevel=0.003))
    # 枪管 / 消焰器 / 消音器
    g('rifle_barrel', cyl('rifle_barrel', (0.292, -0.328, 1.010), 0.013, 0.16, MATS['metal'], verts=16, rot=(math.pi / 2, 0, 0)))
    if cfg.get('suppressor'):
        g('rifle_suppressor', cyl('rifle_suppressor', (0.292, -0.46, 1.010), 0.024, 0.16, MATS['metal'], verts=20, rot=(math.pi / 2, 0, 0)))
    else:
        g('rifle_muzzle', cyl('rifle_muzzle', (0.292, -0.425, 1.010), 0.018, 0.055, MATS['metal'], verts=16, rot=(math.pi / 2, 0, 0)))
    # 弹匣（前倾）
    g('rifle_mag', cube('rifle_mag', (0.292, -0.045, 1.006), (0.044, 0.062, 0.15), MATS['nylon'], bevel=0.010, segments=3, smooth=True))
    parts[-1].rotation_euler = (0.18, 0, 0)
    g('rifle_mag_floor', cube('rifle_mag_floor', (0.292, -0.068, 0.930), (0.050, 0.070, 0.014), MATS['metal'], bevel=0.003))
    # 枪托 / 托底 / 贴腮板
    g('rifle_stock', cube('rifle_stock', (0.292, 0.020, 1.145), (0.048, 0.075, 0.20), MATS['nylon'], bevel=0.012, segments=3, smooth=True))
    g('rifle_buttpad', cube('rifle_buttpad', (0.292, 0.028, 1.245), (0.054, 0.082, 0.035), MATS['rubber'], bevel=0.010, segments=3, smooth=True))
    g('rifle_cheek', cube('rifle_cheek', (0.292, 0.010, 1.185), (0.040, 0.055, 0.045), MATS['nylon'], bevel=0.012, segments=3, smooth=True))
    # 光学瞄具
    if cfg.get('scope'):
        g('optic_body', cyl('optic_body', (0.292, 0.0, 1.095), 0.026, 0.16, MATS['metal'], verts=20, rot=(math.pi / 2, 0, 0)))
        g('optic_lens', cyl('optic_lens', (0.292, -0.081, 1.095), 0.022, 0.006, MATS['glass'], verts=20, rot=(math.pi / 2, 0, 0)))
        for i in (-1, 1):
            g(f'optic_mount_{i}', cube(f'optic_mount_{i}', (0.292, i * 0.055, 1.075), (0.034, 0.018, 0.032), MATS['metal'], bevel=0.004))
    else:
        g('optic_base', cube('optic_base', (0.292, -0.02, 1.083), (0.036, 0.075, 0.032), MATS['metal'], bevel=0.006, segments=3, smooth=True))
        g('optic_tube', cyl('optic_tube', (0.292, -0.02, 1.105), 0.021, 0.085, MATS['metal'], verts=18, rot=(math.pi / 2, 0, 0)))
        g('optic_lens', cyl('optic_lens', (0.292, -0.064, 1.105), 0.017, 0.005, MATS['glass'], verts=18, rot=(math.pi / 2, 0, 0)))
    # 前握把（英雄）
    if cfg.get('foregrip'):
        g('foregrip', cube('foregrip', (0.292, -0.235, 0.962), (0.032, 0.038, 0.085), MATS['nylon'], bevel=0.010, segments=3, smooth=True))
    # 背带（简化两段，避免穿模）
    g('sling_front', cube('sling_front', (0.292, -0.255, 0.930), (0.014, 0.012, 0.10), MATS['nylon'], bevel=0.004))

    # 关键姿态变换：上面按「水平瞄准」建模，绕手部枢轴 +90° 旋转成低戒备
    # （枪口朝下）。抬臂约 -90° 时枪口自然指向 -Y（角色正前方）。
    pivot = Vector((0.285, 0.018, 0.955))
    rot = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(90.0), 4, 'X') @ Matrix.Translation(-pivot)
    bpy.context.view_layer.update()
    for o in parts:
        o.matrix_world = rot @ o.matrix_world
        bpy.context.view_layer.update()
    return parts


# ---------------------------------------------------------------- 动画
ANIM_BONES = [b for b in BONE_NAMES if b not in ('shoulder.L', 'shoulder.R')]


def _reset_pose(arm):
    for name in ANIM_BONES:
        pb = arm.pose.bones.get(name)
        if not pb:
            continue
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)


def _apply_pose(arm, pose):
    for name, val in pose.items():
        pb = arm.pose.bones.get(name)
        if not pb:
            continue
        if isinstance(val, dict):
            if 'rot' in val:
                pb.rotation_euler = val['rot']
            if 'loc' in val:
                pb.location = val['loc']
        else:
            pb.rotation_euler = val


def make_action(arm, name, keys):
    """keys: [(frame, {bone: (rx,ry,rz) | {'rot':..., 'loc':...}}), ...]"""
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    arm.animation_data_create()
    arm.animation_data.action = action
    for frame, pose in keys:
        # 先切帧再摆姿势：否则已有关键帧会在切帧时覆盖刚设置的姿态。
        bpy.context.scene.frame_set(frame)
        _reset_pose(arm)
        _apply_pose(arm, pose)
        for bone_name in ANIM_BONES:
            pb = arm.pose.bones.get(bone_name)
            if not pb:
                continue
            pb.keyframe_insert(data_path='rotation_euler', frame=frame, group=bone_name)
            pb.keyframe_insert(data_path='location', frame=frame, group=bone_name)
    # 关闭 action，避免 NLA 轨道叠加
    arm.animation_data.action = None
    return action


def add_clip(arm, name, start, end, keys):
    action = make_action(arm, name, keys)
    track = arm.animation_data.nla_tracks.new()
    track.name = name
    strip = track.strips.new(name, start, action)
    strip.action_frame_start = start
    strip.action_frame_end = end
    track.mute = True
    return action


def pose(**kw):
    """便捷姿态构造：pose(spine=(0.05,0,0), root={'loc':(0,-0.3,0)})"""
    out = {}
    for k, v in kw.items():
        out[k.replace('__', '.')] = v
    return out


def build_animations(arm):
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 120
    # 基础站姿：手臂微微外展，避免与枪/身体穿插
    rest = pose(
        upperarm__L=(0.06, 0, 0.10), upperarm__R=(0.04, 0, -0.10),
        forearm__L=(-0.08, 0, 0), forearm__R=(-0.06, 0, 0),
    )
    aim = pose(
        root={'loc': (0, -0.015, 0)},
        spine=(-0.04, 0, 0), chest=(-0.06, 0, 0.02), neck=(0.06, 0, 0), head=(0.04, 0, 0.02),
        upperarm__R=(-1.18, 0.05, -0.18), forearm__R=(-0.42, 0, -0.10), hand__R=(0.10, 0, 0),
        upperarm__L=(-1.12, -0.10, 0.50), forearm__L=(-0.82, 0, 0.22), hand__L=(0.20, 0, 0),
        thigh__L=(0.05, 0, 0.03), thigh__R=(-0.02, 0, -0.03),
    )
    add_clip(arm, 'idle', 1, 90, [
        (1, rest),
        (23, pose(spine=(0.015, 0, 0.012), chest=(0.018, 0, -0.01), head=(0, 0.02, 0.05),
                  upperarm__L=(0.065, 0, 0.105), upperarm__R=(0.045, 0, -0.105),
                  forearm__L=(-0.085, 0, 0), forearm__R=(-0.065, 0, 0))),
        (46, pose(spine=(-0.008, 0, -0.008), chest=(-0.012, 0, 0.008), head=(0.01, -0.03, 0.02),
                  upperarm__L=(0.055, 0, 0.095), upperarm__R=(0.035, 0, -0.095),
                  forearm__L=(-0.075, 0, 0), forearm__R=(-0.055, 0, 0))),
        (68, pose(spine=(0.012, 0, 0.01), chest=(0.015, 0, -0.008), head=(0, 0.01, -0.03),
                  upperarm__L=(0.06, 0, 0.10), upperarm__R=(0.04, 0, -0.10),
                  forearm__L=(-0.08, 0, 0), forearm__R=(-0.06, 0, 0))),
        (90, rest),
    ])

    walk_keys = []
    for i, f in enumerate((1, 8, 16, 24, 32)):
        phase = i % 4
        s = math.sin(2 * math.pi * phase / 4)
        lift = max(0.0, math.sin(2 * math.pi * phase / 4 + math.pi / 2))
        walk_keys.append((f, pose(
            root={'loc': (0, -0.012 * abs(s), 0)},
            spine=(0.03, 0, -s * 0.025), chest=(0.02, 0, s * 0.03), head=(-0.02, 0, 0),
            thigh__L=(s * 0.55, 0, 0.015), shin__L=(-max(0.0, -s) * 0.75 - 0.05, 0, 0),
            thigh__R=(-s * 0.55, 0, -0.015), shin__R=(-max(0.0, s) * 0.75 - 0.05, 0, 0),
            foot__L=(max(0.0, -s) * 0.45, 0, 0), foot__R=(max(0.0, s) * 0.45, 0, 0),
            upperarm__L=(-s * 0.38 + 0.06, 0, 0.10), upperarm__R=(s * 0.38 + 0.04, 0, -0.10),
            forearm__L=(-0.10 - max(0.0, s) * 0.25, 0, 0), forearm__R=(-0.10 - max(0.0, -s) * 0.25, 0, 0),
            shoulder__L=(0, 0, lift * 0.01), shoulder__R=(0, 0, -lift * 0.01),
        )))
    add_clip(arm, 'walk', 1, 32, walk_keys)

    run_keys = []
    for i, f in enumerate((1, 6, 12, 18, 24)):
        phase = i % 4
        s = math.sin(2 * math.pi * phase / 4)
        run_keys.append((f, pose(
            root={'loc': (0, -0.028 - 0.02 * abs(s), 0)},
            spine=(0.16, 0, -s * 0.045), chest=(0.10, 0, s * 0.05), head=(-0.12, 0, 0),
            thigh__L=(s * 0.92, 0, 0.02), shin__L=(-max(0.0, -s) * 1.35 - 0.10, 0, 0),
            thigh__R=(-s * 0.92, 0, -0.02), shin__R=(-max(0.0, s) * 1.35 - 0.10, 0, 0),
            foot__L=(max(0.0, -s) * 0.55, 0, 0), foot__R=(max(0.0, s) * 0.55, 0, 0),
            upperarm__L=(-s * 0.78 + 0.10, 0, 0.12), upperarm__R=(s * 0.62 + 0.04, 0, -0.12),
            forearm__L=(-0.55 - max(0.0, s) * 0.45, 0, 0), forearm__R=(-0.70 - max(0.0, -s) * 0.35, 0, 0),
        )))
    add_clip(arm, 'run', 1, 24, run_keys)

    crouch_base = pose(
        root={'loc': (0, -0.315, 0)},
        pelvis=(0.10, 0, 0), spine=(0.22, 0, 0), chest=(0.12, 0, 0), head=(-0.18, 0, 0),
        thigh__L=(0.95, 0, 0.10), shin__L=(-1.55, 0, 0), foot__L=(0.62, 0, 0),
        thigh__R=(0.95, 0, -0.10), shin__R=(-1.55, 0, 0), foot__R=(0.62, 0, 0),
        upperarm__R=(-1.05, 0.05, -0.22), forearm__R=(-0.75, 0, -0.08),
        upperarm__L=(-1.00, -0.10, 0.55), forearm__L=(-0.95, 0, 0.20),
    )
    add_clip(arm, 'crouch_idle', 1, 90, [
        (1, crouch_base),
        (30, pose(**{**crouch_base, 'spine': (0.24, 0, 0.015), 'head': (-0.19, 0.03, 0.02),
                     'chest': (0.13, 0, -0.01)})),
        (60, pose(**{**crouch_base, 'spine': (0.20, 0, -0.015), 'head': (-0.17, -0.03, -0.02),
                     'chest': (0.11, 0, 0.01)})),
        (90, crouch_base),
    ])
    crouch_keys = []
    for i, f in enumerate((1, 8, 16, 24, 32)):
        s = math.sin(2 * math.pi * (i % 4) / 4)
        crouch_keys.append((f, pose(
            root={'loc': (0, -0.300 - 0.015 * abs(s), 0)},
            pelvis=(0.10, 0, 0), spine=(0.22, 0, -s * 0.02), chest=(0.12, 0, s * 0.02), head=(-0.18, 0, 0),
            thigh__L=(0.95 - s * 0.25, 0, 0.10), shin__L=(-1.50 + s * 0.20, 0, 0), foot__L=(0.60, 0, 0),
            thigh__R=(0.95 + s * 0.25, 0, -0.10), shin__R=(-1.50 - s * 0.20, 0, 0), foot__R=(0.60, 0, 0),
            upperarm__R=(-1.05, 0.05, -0.22), forearm__R=(-0.75, 0, -0.08),
            upperarm__L=(-1.00, -0.10, 0.55), forearm__L=(-0.95, 0, 0.20),
        )))
    add_clip(arm, 'crouch_walk', 1, 32, crouch_keys)

    add_clip(arm, 'aim', 1, 60, [
        (1, aim),
        (20, pose(**{**aim, 'chest': (-0.065, 0, 0.028), 'head': (0.045, 0.02, 0.03)})),
        (40, pose(**{**aim, 'chest': (-0.055, 0, 0.012), 'head': (0.035, -0.02, 0.01)})),
        (60, aim),
    ])

    recoil = pose(**{**aim, 'spine': (-0.12, 0, 0.02), 'chest': (-0.16, 0, 0.03),
                     'head': (0.12, 0, 0.02), 'upperarm__R': (-1.32, 0.05, -0.20),
                     'forearm__R': (-0.52, 0, -0.12), 'upperarm__L': (-1.24, -0.10, 0.54)})
    add_clip(arm, 'shoot', 1, 14, [(1, aim), (3, recoil), (6, pose(**{**aim, 'spine': (-0.06, 0, 0.01)})), (14, aim)])

    reload_mid = pose(**{**aim, 'spine': (-0.02, 0.05, 0.08), 'chest': (0.02, 0.08, 0.12),
                         'head': (0.18, 0.06, -0.05), 'upperarm__R': (-1.15, 0.10, -0.28),
                         'forearm__R': (-0.55, 0, -0.18), 'upperarm__L': (-0.95, -0.25, 0.62),
                         'forearm__L': (-1.35, 0, 0.42), 'hand__L': (0.35, 0, 0)})
    add_clip(arm, 'reload', 1, 48, [
        (1, aim), (10, pose(**{**aim, 'chest': (-0.02, 0.04, 0.06), 'head': (0.10, 0.04, -0.03)})),
        (22, reload_mid), (34, pose(**{**reload_mid, 'upperarm__L': (-1.15, -0.18, 0.55), 'forearm__L': (-1.05, 0, 0.30)})),
        (48, aim),
    ])

    add_clip(arm, 'hit', 1, 16, [
        (1, rest),
        (4, pose(spine=(-0.18, 0, 0.10), chest=(-0.22, 0, 0.12), head=(-0.20, 0, 0.12),
                 upperarm__L=(0.15, 0, 0.35), upperarm__R=(0.20, 0, -0.30),
                 thigh__L=(-0.15, 0, 0), thigh__R=(0.10, 0, 0))),
        (10, pose(spine=(0.08, 0, -0.03), chest=(0.05, 0, -0.03), head=(0.05, 0, -0.02))),
        (16, rest),
    ])

    die_keys = [
        (1, rest),
        (7, pose(spine=(-0.25, 0, 0.12), chest=(-0.25, 0, 0.10), head=(-0.25, 0, 0.10),
                 upperarm__L=(0.25, 0, 0.45), upperarm__R=(0.30, 0, -0.40),
                 thigh__L=(-0.25, 0, 0), thigh__R=(0.15, 0, 0))),
        (16, pose(root={'loc': (0, -0.22, 0.02), 'rot': (-0.35, 0, 0.05)},
                  spine=(-0.35, 0, 0.15), chest=(-0.25, 0, 0.10), head=(-0.30, 0, 0.10),
                  thigh__L=(0.45, 0, 0.10), shin__L=(-0.85, 0, 0), thigh__R=(0.20, 0, -0.10),
                  shin__R=(-0.65, 0, 0), upperarm__L=(0.55, 0, 0.55), upperarm__R=(0.65, 0, -0.50))),
        (28, pose(root={'loc': (0, -0.52, 0.10), 'rot': (-1.15, 0, 0.12)},
                  spine=(-0.25, 0, 0.10), chest=(-0.15, 0, 0.05), head=(-0.15, 0, 0.05),
                  thigh__L=(0.75, 0, 0.12), shin__L=(-1.10, 0, 0), thigh__R=(0.55, 0, -0.12),
                  shin__R=(-0.95, 0, 0), upperarm__L=(0.85, 0, 0.65), upperarm__R=(0.95, 0, -0.60),
                  forearm__L=(-0.45, 0, 0), forearm__R=(-0.55, 0, 0))),
        (42, pose(root={'loc': (0, -0.60, 0.12), 'rot': (-1.48, 0, 0.16)},
                  spine=(-0.12, 0, 0.06), chest=(-0.08, 0, 0.02), head=(-0.10, 0.15, 0.05),
                  thigh__L=(0.55, 0, 0.15), shin__L=(-0.85, 0, 0), thigh__R=(0.35, 0, -0.15),
                  shin__R=(-0.70, 0, 0), upperarm__L=(0.95, 0, 0.75), upperarm__R=(1.05, 0, -0.70),
                  forearm__L=(-0.30, 0, 0), forearm__R=(-0.35, 0, 0))),
    ]
    add_clip(arm, 'die', 1, 42, die_keys)


# ---------------------------------------------------------------- 导出
def inspect_glb(path):
    with open(path, 'rb') as f:
        data = f.read()
    off = 12
    js = None
    while off + 8 <= len(data):
        clen, ctype = struct.unpack('<II', data[off:off + 8])
        chunk = data[off + 8:off + 8 + clen]
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode('utf-8'))
        off += 8 + clen
    if js is None:
        return
    anims = [a.get('name') for a in js.get('animations', [])]
    tri = 0
    for m in js.get('meshes', []):
        for p in m.get('primitives', []):
            idx = p.get('indices')
            if idx is not None:
                tri += js['accessors'][idx]['count'] // 3
    print(f"GLB {os.path.basename(path)}: {len(data)/1024/1024:.2f} MB, "
          f"animations={anims}, meshes={len(js.get('meshes', []))}, tris≈{tri}, "
          f"images={len(js.get('images', []))}")
    if not anims:
        print('!! WARNING: no animations exported')


def export_glb(objects, arm, filename):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    path = os.path.join(OUT, filename)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format='GLB',
        use_selection=True,
        export_apply=False,
        export_yup=True,
        export_animations=True,
        export_nla_strips=True,
        export_animation_mode='NLA_TRACKS',
        export_bake_animation=True,
        export_optimize_animation_size=False,
        export_anim_slide_to_zero=True,
        export_texcoords=True,
        export_normals=True,
        export_materials='EXPORT',
        export_image_format='JPEG',
        export_jpeg_quality=88,
        export_image_add_webp=False,
    )
    print('EXPORTED', path, os.path.getsize(path))
    inspect_glb(path)


def build_variant(name, cfg):
    global PARTS
    PARTS = []
    clear_scene()
    arm = build_body(cfg)
    if cfg.get('rifle', True):
        rifle_parts = build_rifle(cfg)
        for o in rifle_parts:
            bind(o, arm, 'hand.R')
        PARTS.extend(rifle_parts)
    build_animations(arm)
    # 导出前恢复静止姿态，避免默认帧停在某个动作
    arm.animation_data.action = None
    _reset_pose(arm)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    # 130+ 个刚性挂载分件合并为 1 个蒙皮网格（按材质约 14 个 primitive），
    # 保持原有动作外观，同时把近景士兵 draw call 降低一个数量级。
    body = merge_skinned_parts(arm, PARTS)
    export_glb([arm, body], arm, f'{name}.glb')


VARIANTS = {
    'soldier': dict(uniform='camo', vest='vest', rifle=True, backpack=True, pack_mat='canvas'),
    'worker': dict(uniform='canvas', vest='hivis', rifle=False, hardhat=True, backpack=False),
    'hero': dict(uniform='camo', vest='nylon', rifle=True, hero=True, scope=True,
                 suppressor=True, foregrip=True, backpack=True, pack_mat='nylon'),
}

if __name__ == '__main__':
    for variant_name, variant_cfg in VARIANTS.items():
        print('BUILD VARIANT', variant_name)
        build_variant(variant_name, variant_cfg)
    print('DONE')
