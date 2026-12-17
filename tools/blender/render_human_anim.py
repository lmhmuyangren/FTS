"""渲染重定向后的真人动画预览（每动作一帧）。"""
import bpy
import os
import sys
import math
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
GLB = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models', 'human', 'soldier_rigged.glb')
OUTDIR = os.path.join(ROOT, 'screenshots', 'human_anim')
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
scene = bpy.context.scene

# 找骨骼对象和 action
arm = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)
print('ARM', arm.name if arm else None, 'actions', [a.name for a in bpy.data.actions])

# 地面 + 灯光 + 相机
bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 0, 0))
ground = bpy.context.object
gm = bpy.data.materials.new('G')
gm.use_nodes = True
b = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
b.inputs['Base Color'].default_value = (0.16, 0.17, 0.18, 1)
b.inputs['Roughness'].default_value = 0.92
ground.data.materials.append(gm)

def area(name, loc, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = energy; data.size = size; data.color = color; data.shape = 'DISK'
    ob = bpy.data.objects.new(name, data); scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector((0, 0, 1.0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

area('Key', (2.6, -3.2, 3.4), 500, 2.2, (1.0, 0.96, 0.9))
area('Fill', (-2.8, -2.0, 2.2), 180, 3.0, (0.8, 0.88, 1.0))
area('Rim', (0.2, 3.0, 2.8), 380, 2.0, (1.0, 0.93, 0.82))

world = scene.world or bpy.data.worlds.new('World')
scene.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs['Color'].default_value = (0.06, 0.07, 0.09, 1)
bg.inputs['Strength'].default_value = 0.5

cam_data = bpy.data.cameras.new('Cam')
cam = bpy.data.objects.new('Cam', cam_data)
scene.collection.objects.link(cam); scene.camera = cam
cam_data.lens = 50
cam.location = (2.4, -3.9, 1.5)
cam.rotation_euler = (Vector((0, 0, 0.95)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 720
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
try:
    scene.view_settings.view_transform = 'AgX'
except Exception:
    pass

# 对每个 action 设 active 并渲染中间帧
if arm:
    arm.animation_data_create()
    for act in bpy.data.actions:
        arm.animation_data.action = act
        f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
        f = int((f0 + f1) * 0.4)
        scene.frame_set(f)
        scene.render.filepath = os.path.join(OUTDIR, f'anim_{act.name}.png')
        bpy.ops.render.render(write_still=True)
        print('RENDERED', act.name, 'frame', f)
print('ANIM_PREVIEW_DONE')
