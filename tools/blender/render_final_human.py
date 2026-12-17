"""渲染最终游戏版真人模型（soldier.glb）的多角度与动作预览。"""
import bpy
import os
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
GLB = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models', 'soldier.glb')
OUTDIR = os.path.join(ROOT, 'screenshots', 'final_human')
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
scene = bpy.context.scene
arm = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)
print('ARM', arm.name if arm else None, 'actions', [a.name for a in bpy.data.actions])

bpy.ops.mesh.primitive_plane_add(size=16, location=(0, 0, 0))
g = bpy.context.object
gm = bpy.data.materials.new('G')
gm.use_nodes = True
b = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
b.inputs['Base Color'].default_value = (0.15, 0.16, 0.17, 1)
b.inputs['Roughness'].default_value = 0.9
g.data.materials.append(gm)

def area(name, loc, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, 'AREA'); data.energy = energy; data.size = size; data.color = color
    ob = bpy.data.objects.new(name, data); scene.collection.objects.link(ob); ob.location = loc
    ob.rotation_euler = (Vector((0, 0, 1.0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

area('Key', (2.6, -3.2, 3.4), 600, 2.2, (1.0, 0.96, 0.9))
area('Fill', (-2.8, -2.0, 2.2), 220, 3.0, (0.8, 0.88, 1.0))
area('Rim', (0.2, 3.0, 2.8), 450, 2.0, (1.0, 0.93, 0.82))

world = scene.world or bpy.data.worlds.new('World'); scene.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs['Color'].default_value = (0.06, 0.07, 0.09, 1); bg.inputs['Strength'].default_value = 0.5

cam_data = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cam_data)
scene.collection.objects.link(cam); scene.camera = cam; cam_data.lens = 55
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 800; scene.render.resolution_y = 1000
scene.render.image_settings.file_format = 'PNG'
try: scene.view_settings.view_transform = 'AgX'
except Exception: pass

def shot(name, loc, target, lens=55):
    cam.location = loc; cam_data.lens = lens
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(OUTDIR, name)
    bpy.ops.render.render(write_still=True)
    print('SHOT', name)

# 静态
if arm:
    arm.animation_data_create()
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
    scene.frame_set(1)
shot('final_front.png', (0, -4.4, 1.3), (0, 0, 0.95))
shot('final_34.png', (2.6, -3.6, 1.5), (0, 0, 0.95))
shot('final_face.png', (0.3, -1.3, 1.62), (0, 0, 1.62), 85)
shot('final_bust.png', (0.7, -1.9, 1.45), (0, 0, 1.35), 70)

# 动作
if arm:
    for name in ('walk', 'run', 'aim', 'shoot', 'die'):
        act = bpy.data.actions.get(name)
        if not act: continue
        arm.animation_data.action = act
        f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
        scene.frame_set(int((f0 + f1) * 0.4))
        shot(f'final_anim_{name}.png', (2.4, -3.6, 1.45), (0, 0, 0.95))
print('FINAL_RENDER_DONE')