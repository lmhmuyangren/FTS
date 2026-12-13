"""
Blender 模型生成脚本（免费开源工具链）。
生成：写实比例士兵（带骨骼 + 蒙皮）、步枪、弹药箱、反坦克障碍、沙袋、木箱。
并生成骨骼动画：idle / walk / run / shoot / hit / die。
导出：GLB（含贴图引用），供 Three.js GLTFLoader 加载。

用法：
  blender -b -t 2 --python tools/blender/generate_models.py -- <输出目录>
"""
import bpy
import math
import os
import sys
from mathutils import Vector, Matrix

# ---------- 参数 ----------
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else os.path.join(os.path.dirname(__file__), '..', '..', 'src', 'renderer', 'assets', 'models')
OUT = os.path.abspath(OUT)
os.makedirs(OUT, exist_ok=True)
print('OUTPUT:', OUT)

# ---------- 清空场景 ----------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for block in bpy.data.materials:
    bpy.data.materials.remove(block)

# ---------- 材质（写实 PBR；真实贴图在 textures/pbr/，这里做程序化基础色兜底） ----------
def mat(name, color, metallic=0.0, roughness=0.8):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    return m

MAT_UNIFORM = mat('M_Uniform_Multicam', (0.24, 0.27, 0.18), 0.0, 0.92)
MAT_VEST    = mat('M_Vest_Olive', (0.17, 0.20, 0.14), 0.05, 0.85)
MAT_SKIN    = mat('M_Skin', (0.72, 0.52, 0.40), 0.0, 0.75)
MAT_BOOT    = mat('M_Boot_Leather', (0.10, 0.09, 0.08), 0.05, 0.65)
MAT_METAL   = mat('M_Gun_Metal', (0.12, 0.13, 0.14), 0.78, 0.38)
MAT_PLASTIC = mat('M_Gun_Polymer', (0.08, 0.09, 0.09), 0.05, 0.7)
MAT_SAND    = mat('M_Sandbag', (0.48, 0.42, 0.30), 0.0, 0.95)
MAT_WOOD    = mat('M_Wood', (0.36, 0.26, 0.16), 0.0, 0.9)
MAT_CONCRETE= mat('M_Concrete', (0.42, 0.42, 0.40), 0.0, 0.95)

def assign(obj, material):
    obj.data.materials.append(material)
    return obj

def cube(name, loc, scale, material, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = o.modifiers.new('Bevel', 'BEVEL')
        mod.width = bevel; mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    assign(o, material)
    return o

def cylinder(name, loc, radius, depth, material, verts=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc)
    o = bpy.context.object; o.name = name
    assign(o, material)
    return o

def uv_sphere(name, loc, radius, material, seg=16, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=radius, location=loc)
    o = bpy.context.object; o.name = name
    assign(o, material)
    return o

# ---------- 士兵骨架 ----------
def build_armature():
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
    arm = bpy.context.object
    arm.name = 'SoldierArmature'
    edit = arm.data.edit_bones
    # 清理默认骨
    for b in list(edit): edit.remove(b)
    def bone(name, head, tail, parent=None):
        b = edit.new(name); b.head = head; b.tail = tail
        if parent: b.parent = edit[parent]
        return b
    # 单位：米。脚底 y=0，头顶 y≈1.85（Blender Z 向上，游戏 Y 向上，导出时转换）
    bone('root',        (0, 0, 0.95), (0, 0, 1.02))
    bone('pelvis',      (0, 0, 1.00), (0, 0, 1.12), 'root')
    bone('spine',       (0, 0, 1.12), (0, 0, 1.38), 'pelvis')
    bone('chest',       (0, 0, 1.38), (0, 0, 1.55), 'spine')
    bone('neck',        (0, 0, 1.55), (0, 0, 1.63), 'chest')
    bone('head',        (0, 0, 1.63), (0, 0, 1.82), 'neck')
    bone('shoulder.L',  (-0.20, 0, 1.52), (-0.33, 0, 1.52), 'chest')
    bone('upperarm.L',  (-0.33, 0, 1.52), (-0.38, 0, 1.28), 'shoulder.L')
    bone('forearm.L',   (-0.38, 0, 1.28), (-0.40, 0.02, 1.05), 'upperarm.L')
    bone('hand.L',      (-0.40, 0.02, 1.05), (-0.40, 0.02, 0.98), 'forearm.L')
    bone('shoulder.R',  (0.20, 0, 1.52), (0.33, 0, 1.52), 'chest')
    bone('upperarm.R',  (0.33, 0, 1.52), (0.38, 0, 1.28), 'shoulder.R')
    bone('forearm.R',   (0.38, 0, 1.28), (0.40, 0.02, 1.05), 'upperarm.R')
    bone('hand.R',      (0.40, 0.02, 1.05), (0.40, 0.02, 0.98), 'forearm.R')
    bone('thigh.L',     (-0.12, 0, 1.00), (-0.14, 0, 0.58), 'pelvis')
    bone('shin.L',      (-0.14, 0, 0.58), (-0.15, 0, 0.14), 'thigh.L')
    bone('foot.L',      (-0.15, 0, 0.14), (-0.15, 0.12, 0.08), 'shin.L')
    bone('thigh.R',     (0.12, 0, 1.00), (0.14, 0, 0.58), 'pelvis')
    bone('shin.R',      (0.14, 0, 0.58), (0.15, 0, 0.14), 'thigh.R')
    bone('foot.R',      (0.15, 0, 0.14), (0.15, 0.12, 0.08), 'shin.R')
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm

def parent_to_bone(obj, arm, bone_name):
    """把物体绑定到骨骼并保持世界坐标（否则会散架）。"""
    bpy.context.view_layer.update()
    world = obj.matrix_world.copy()
    obj.parent = arm
    obj.parent_type = 'BONE'
    obj.parent_bone = bone_name
    bpy.context.view_layer.update()
    # 关键：用 parent_inverse 抵消骨骼的世界变换
    obj.matrix_parent_inverse = (arm.matrix_world @ arm.pose.bones[bone_name].matrix).inverted()
    obj.matrix_world = world

# ---------- 构建士兵身体（分件绑定到骨骼，近似蒙皮，导出 GLB 后在 Three.js 用骨骼动画驱动） ----------
def build_soldier():
    arm = build_armature()
    parts = []
    def part(name, loc, scale, material, bone, bevel=0.0):
        o = cube(name, loc, scale, material, bevel)
        parent_to_bone(o, arm, bone)
        parts.append(o)
        return o
    # 躯干
    part('torso', (0, 0, 1.34), (0.46, 0.26, 0.52), MAT_UNIFORM, 'spine', 0.04)
    part('vest', (0, -0.02, 1.36), (0.50, 0.30, 0.42), MAT_VEST, 'spine', 0.03)
    part('pelvis_part', (0, 0, 1.05), (0.40, 0.24, 0.24), MAT_UNIFORM, 'pelvis', 0.03)
    # 头（写实比例：用球+下颌）
    h = uv_sphere('head', (0, 0, 1.72), 0.115, MAT_SKIN, 20, 12)
    parent_to_bone(h, arm, 'head'); parts.append(h)
    part('helmet', (0, 0, 1.79), (0.26, 0.26, 0.13), MAT_VEST, 'head', 0.06)
    part('helmet_brim', (0, 0.10, 1.77), (0.27, 0.10, 0.05), MAT_VEST, 'head', 0.02)
    # 手臂
    for side, sx in [('L', -1), ('R', 1)]:
        part(f'upperarm_{side}', (sx*0.35, 0, 1.40), (0.14, 0.14, 0.28), MAT_UNIFORM, f'upperarm.{side}', 0.04)
        part(f'forearm_{side}', (sx*0.39, 0.02, 1.17), (0.12, 0.12, 0.25), MAT_UNIFORM, f'forearm.{side}', 0.04)
        part(f'hand_{side}', (sx*0.40, 0.02, 1.00), (0.10, 0.09, 0.12), MAT_SKIN, f'hand.{side}', 0.02)
        # 腿
        part(f'thigh_{side}', (sx*0.13, 0, 0.79), (0.18, 0.18, 0.42), MAT_UNIFORM, f'thigh.{side}', 0.04)
        part(f'shin_{side}', (sx*0.145, 0, 0.36), (0.15, 0.15, 0.42), MAT_UNIFORM, f'shin.{side}', 0.04)
        part(f'boot_{side}', (sx*0.15, 0.05, 0.09), (0.17, 0.28, 0.14), MAT_BOOT, f'foot.{side}', 0.04)
    # 战术背心细节（弹匣袋）
    for i in range(3):
        part(f'pouch_{i}', (-0.15 + i*0.15, -0.17, 1.30), (0.12, 0.10, 0.16), MAT_VEST, 'spine', 0.02)
    return arm, parts

# ---------- 步枪（握持在右手） ----------
def build_rifle():
    parts = []
    def gunpart(name, loc, scale, material, bone='hand.R', bevel=0.01):
        o = cube(name, loc, scale, material, bevel)
        parts.append(o)
        return o
    # 机匣
    gunpart('receiver', (0.40, 0.16, 1.06), (0.06, 0.24, 0.10), MAT_METAL)
    # 枪管
    barrel = cylinder('barrel', (0.40, 0.38, 1.06), 0.018, 0.34, MAT_METAL, 12)
    barrel.rotation_euler[0] = math.pi/2
    parts.append(barrel)
    # 弹匣
    mag = gunpart('magazine', (0.40, 0.12, 0.96), (0.05, 0.09, 0.18), MAT_PLASTIC)
    mag.rotation_euler[0] = 0.2
    # 枪托
    gunpart('stock', (0.40, -0.02, 1.06), (0.06, 0.20, 0.09), MAT_PLASTIC)
    # 握把
    grip = gunpart('grip', (0.40, 0.08, 1.00), (0.045, 0.07, 0.13), MAT_PLASTIC)
    grip.rotation_euler[0] = -0.25
    return parts

# ---------- 道具 ----------
def build_props():
    crates = []
    # 木箱
    wood = cube('Prop_WoodCrate', (0, 0, 0), (0.8, 0.8, 0.8), MAT_WOOD, 0.02)
    crates.append(wood)
    # 沙袋堆
    for i in range(3):
        for j in range(2 - i):
            b = uv_sphere(f'Prop_Sandbag_{i}_{j}', ((j - (1-i)/2)*0.45, i*0.22, 0), 0.22, MAT_SAND, 12, 8)
            b.scale = (1.3, 0.75, 0.8)
            crates.append(b)
    # 反坦克障碍（混凝土块）
    tetra = cube('Prop_TankTrap', (0, 0, 0), (1.4, 1.4, 1.4), MAT_CONCRETE, 0.08)
    tetra.rotation_euler = (0.4, 0.6, 0.3)
    crates.append(tetra)
    # 弹药箱（金属）
    ammo = cube('Prop_AmmoBox', (0, 0, 0), (0.6, 0.35, 0.4), MAT_METAL, 0.03)
    crates.append(ammo)
    return crates

# ---------- 动画 ----------
def make_animation(arm, name, frames, func):
    """frames: (start,end); func(frame) -> dict bone->(rx,ry,rz)"""
    anim = bpy.data.actions.new(name)
    arm.animation_data_create()
    arm.animation_data.action = anim
    for f in range(frames[0], frames[1] + 1):
        for bone_name, rot in func(f).items():
            pb = arm.pose.bones.get(bone_name)
            if not pb: continue
            pb.rotation_mode = 'XYZ'
            pb.rotation_euler = rot
            pb.keyframe_insert(data_path='rotation_euler', frame=f, group=bone_name)
    return anim

def anim_idle(f):
    t = f * 0.12
    sway = math.sin(t) * 0.02
    return {'spine': (sway, 0, 0), 'chest': (-sway*0.5, 0, 0), 'head': (0, math.sin(t*0.5)*0.05, 0)}

def anim_walk(f):
    t = f * 0.28
    s = math.sin(t)
    return {
        'thigh.L': (s*0.55, 0, 0), 'shin.L': (max(0, -s)*0.7, 0, 0),
        'thigh.R': (-s*0.55, 0, 0), 'shin.R': (max(0, s)*0.7, 0, 0),
        'upperarm.L': (-s*0.35, 0, 0), 'upperarm.R': (s*0.35, 0, 0),
        'spine': (0.03, 0, s*0.03),
    }

def anim_run(f):
    t = f * 0.42
    s = math.sin(t)
    return {
        'thigh.L': (s*0.85, 0, 0), 'shin.L': (max(0, -s)*1.0, 0, 0),
        'thigh.R': (-s*0.85, 0, 0), 'shin.R': (max(0, s)*1.0, 0, 0),
        'upperarm.L': (-s*0.7, 0, 0), 'upperarm.R': (s*0.7, 0, 0),
        'spine': (0.18, 0, s*0.05), 'head': (-0.1, 0, 0),
    }

def anim_shoot(f):
    t = f * 0.5
    recoil = max(0, math.sin(t)) * 0.12
    return {
        'upperarm.R': (-1.2 - recoil, 0, -0.2), 'forearm.R': (-0.5, 0, 0),
        'upperarm.L': (-1.0, 0, 0.3), 'forearm.L': (-0.7, 0, 0),
        'spine': (recoil*0.3, 0, 0), 'head': (-0.05, 0, 0),
    }

def anim_hit(f):
    t = f * 0.3
    return {'spine': (-0.25*math.sin(t), 0, 0.1*math.sin(t)), 'head': (-0.2*math.sin(t), 0, 0)}

def anim_die(f):
    p = min(1.0, f / 20.0)
    return {
        'root': (-1.55 * p, 0, 0),
        'pelvis': (-0.2*p, 0, 0), 'spine': (-0.3*p, 0, 0),
        'upperarm.L': (-0.8*p, 0, 0.4*p), 'upperarm.R': (-0.9*p, 0, -0.4*p),
        'thigh.L': (0.6*p, 0, 0), 'thigh.R': (-0.4*p, 0, 0),
    }

def add_animations(arm):
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 60
    # 每个动作做成一个独立 NLA 片段（导出 GLB 时会变成 animation clip）
    anims = [
        ('idle', 1, 30, anim_idle),
        ('walk', 1, 24, anim_walk),
        ('run', 1, 16, anim_run),
        ('shoot', 1, 12, anim_shoot),
        ('hit', 1, 12, anim_hit),
        ('die', 1, 20, anim_die),
    ]
    arm.animation_data_create()
    for name, s, e, func in anims:
        action = make_animation(arm, name, (s, e), func)
        track = arm.animation_data.nla_tracks.new()
        track.name = name
        track.strips.new(name, s, action)
        track.mute = True  # 导出时仍会保留
    return anims

# ---------- 执行 ----------
arm, soldier_parts = build_soldier()
rifle_parts = build_rifle()
# 把步枪部件绑定到右手骨骼（需要 armature 存在）
arm_ref = arm
for o in rifle_parts:
    parent_to_bone(o, arm_ref, 'hand.R')
props = build_props()

# 把道具移到单独集合并分散摆放，便于作为图集导出
prop_coll = bpy.data.collections.new('Props')
bpy.context.scene.collection.children.link(prop_coll)
for i, o in enumerate(props):
    for c in list(o.users_collection): c.objects.unlink(o)
    prop_coll.objects.link(o)
    o.location = (i * 2.0, 0, 0)

add_animations(arm)

# ---------- 导出 GLB ----------
def export_glb(objects, filename):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects: o.select_set(True)
    bpy.context.view_layer.objects.active = arm if arm in objects else objects[0]
    path = os.path.join(OUT, filename)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_animations=True,
        export_nla_strips=True,
        export_yup=True,
    )
    print('EXPORTED', path, os.path.getsize(path))

# 士兵（含骨架+动画）
export_glb([arm] + soldier_parts + rifle_parts, 'soldier.glb')
# 道具（独立模型）
for o in props:
    export_glb([o], f'prop_{o.name}.glb')

print('DONE')
