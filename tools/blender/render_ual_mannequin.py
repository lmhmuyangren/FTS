"""渲染 UAL1.blend 原始 Mannequin 在几个 action 下的姿态，确认 UAL 动作正常，作为重定向对比基准。"""
import bpy
import os
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
UAL = os.path.join(ROOT, 'build-temp', 'UAL1.blend')
OUTDIR = os.path.join(ROOT, 'screenshots', 'ual_ref')
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=UAL)
scene = bpy.context.scene
# 隐藏所有 WGT- 控件网格
for o in bpy.data.objects:
    if o.name.startswith('WGT-'):
        o.hide_render = True
arm = bpy.data.objects.get('Armature')
man = bpy.data.objects.get('Mannequin')
print('ARM', arm.name if arm else None, 'MAN', man.name if man else None)

bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 0, 0))
ground = bpy.context.object
gm = bpy.data.materials.new('G'); gm.use_nodes = True
b = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
b.inputs['Base Color'].default_value = (0.16, 0.17, 0.18, 1)
ground.data.materials.append(gm)

def area(name, loc, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, 'AREA'); data.energy = energy; data.size = size; data.color = color
    ob = bpy.data.objects.new(name, data); scene.collection.objects.link(ob); ob.location = loc
    ob.rotation_euler = (Vector((0, 0, 1.0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

area('Key', (2.6, -3.2, 3.4), 500, 2.2); area('Fill', (-2.8, -2.0, 2.2), 180, 3.0); area('Rim', (0.2, 3.0, 2.8), 380, 2.0)
world = scene.world or bpy.data.worlds.new('World'); scene.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs['Color'].default_value = (0.06, 0.07, 0.09, 1); bg.inputs['Strength'].default_value = 0.5

cam_data = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cam_data)
scene.collection.objects.link(cam); scene.camera = cam; cam_data.lens = 50
cam.location = (2.4, -3.9, 1.5)
cam.rotation_euler = (Vector((0, 0, 0.95)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 720; scene.render.resolution_y = 900
scene.render.image_settings.file_format = 'PNG'
try: scene.view_settings.view_transform = 'AgX'
except Exception: pass

if arm:
    arm.animation_data_create()
    for name in ['Walk_Loop', 'Pistol_Aim_Neutral', 'Death01', 'Idle_Loop']:
        act = bpy.data.actions.get(name)
        if not act:
            print('MISSING', name); continue
        arm.animation_data.action = act
        f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
        f = int((f0 + f1) * 0.4)
        scene.frame_set(f)
        scene.render.filepath = os.path.join(OUTDIR, f'ual_{name}.png')
        bpy.ops.render.render(write_still=True)
        print('RENDERED', name, f)
print('UAL_REF_DONE')
