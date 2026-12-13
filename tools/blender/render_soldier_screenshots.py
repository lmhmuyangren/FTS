"""
用 Blender 渲染士兵模型截图（多角度 + 动画姿势）。
输出到一个专门文件夹：rts-game/screenshots/soldier/
用法: blender -b -t 2 --python render_soldier_screenshots.py -- <输出目录> <模型路径>
"""
import bpy
import os
import sys
import math

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else 'screenshots/soldier'
MODEL = argv[1] if len(argv) > 1 else 'src/renderer/assets/models/soldier.glb'
OUT = os.path.abspath(OUT)
MODEL = os.path.abspath(MODEL)
os.makedirs(OUT, exist_ok=True)
print('OUT:', OUT)
print('MODEL:', MODEL)

# ---------- 场景清理 ----------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# ---------- 导入 GLB ----------
bpy.ops.import_scene.gltf(filepath=MODEL)
arm = None
for o in bpy.data.objects:
    if o.type == 'ARMATURE':
        arm = o
        break
print('ARMATURE:', arm.name if arm else None)
print('ACTIONS:', [a.name for a in bpy.data.actions])

# ---------- 世界 / 灯光 ----------
world = bpy.data.worlds.new('StudioWorld')
bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = (0.055, 0.07, 0.09, 1)
bg.inputs['Strength'].default_value = 0.8

def area_light(name, loc, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = energy
    data.shape = 'DISK'
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    from mathutils import Vector
    direction = Vector((0, 0, 1.0)) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return obj

area_light('Key',  (3.5, 4.0, 6.0), 900, 5.0, (1.0, 0.95, 0.88))
area_light('Fill', (-4.0, 1.0, 4.0), 450, 6.0, (0.75, 0.85, 1.0))
area_light('Rim',  (0.0, -5.0, 4.5), 700, 4.0, (0.9, 0.95, 1.0))

# 地面（写实水泥色）
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, -0.02))
ground = bpy.context.object
ground.name = 'Ground'
gm = bpy.data.materials.new('GroundConcrete')
gm.use_nodes = True
gbsdf = gm.node_tree.nodes.get('Principled BSDF')
gbsdf.inputs['Base Color'].default_value = (0.13, 0.14, 0.15, 1)
gbsdf.inputs['Roughness'].default_value = 0.9
ground.data.materials.append(gm)

# ---------- 相机 ----------
cam_data = bpy.data.cameras.new('ShotCam')
cam = bpy.data.objects.new('ShotCam', cam_data)
bpy.context.scene.collection.objects.link(cam)
bpy.context.scene.camera = cam
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 2.9

# ---------- 渲染设置 ----------
scene = bpy.context.scene
try:
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
except Exception:
    scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 720
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = False
try:
    scene.eevee.taa_render_samples = 48
except Exception:
    pass

def shot(filename, cam_loc, target, ortho=2.9):
    cam.location = cam_loc
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    cam_data.ortho_scale = ortho
    scene.render.filepath = os.path.join(OUT, filename)
    bpy.ops.render.render(write_still=True)
    print('SHOT:', filename)

from mathutils import Vector
T = Vector((0, 0, 1.0))

# ---------- 多角度静态截图 ----------
# 模型面朝 +Y（枪管方向）。
shot('01_front.png',   Vector((0.0,  5.5, 2.2)), T, 2.9)
shot('02_left.png',    Vector((-5.5, 0.0, 2.2)), T, 2.9)
shot('03_right.png',   Vector((5.5,  0.0, 2.2)), T, 2.9)
shot('04_back.png',    Vector((0.0, -5.5, 2.2)), T, 2.9)
shot('05_isometric.png', Vector((4.0, 5.0, 3.4)), T, 3.2)
shot('06_head_closeup.png', Vector((0.0, 3.0, 1.95)), Vector((0, 0, 1.70)), 1.0)
shot('07_weapon_closeup.png', Vector((1.8, 3.2, 1.5)), Vector((0.3, 0.2, 1.1)), 1.2)

# ---------- 动画姿势截图 ----------
if arm and arm.animation_data:
    # 清除 NLA 静音，直接把 Action 赋给 armature 播放
    for track in arm.animation_data.nla_tracks:
        track.mute = True
    anim_shots = [
        ('08_anim_idle.png',    'idle',  5),
        ('09_anim_walk.png',    'walk',  6),
        ('10_anim_run.png',     'run',   4),
        ('11_anim_shoot.png',   'shoot', 3),
        ('12_anim_hit.png',     'hit',   4),
        ('13_anim_die.png',     'die',   18),
    ]
    for filename, action_name, frame in anim_shots:
        action = bpy.data.actions.get(action_name)
        if not action:
            print('NO ACTION', action_name)
            continue
        arm.animation_data.action = action
        scene.frame_set(frame)
        shot(filename, Vector((0.0, 5.5, 2.2)), T, 2.9)
else:
    print('NO ARMATURE ANIM DATA, skip animation shots')

print('ALL_SCREENSHOTS_DONE')
