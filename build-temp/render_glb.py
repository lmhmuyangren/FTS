"""Render a GLB from several angles with a studio setup for visual QA."""
import bpy
import os
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODEL = os.path.abspath(argv[0])
OUT = os.path.abspath(argv[1] if len(argv) > 1 else 'build-temp/renders')
os.makedirs(OUT, exist_ok=True)

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)
bpy.ops.import_scene.gltf(filepath=MODEL)
print('MODEL', MODEL)

arm = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)
meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.name != 'Icosphere']
if arm and bpy.data.actions:
    act = bpy.data.actions.get('Idle') or bpy.data.actions[0]
    arm.animation_data_create()
    arm.animation_data.action = act
    bpy.context.scene.frame_set(1)
    print('ACTION', act.name)

# drop Icosphere helper if imported
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name == 'Icosphere':
        bpy.data.objects.remove(o, do_unlink=True)

# ---------- studio ----------
world = bpy.data.worlds.new('Studio')
bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
bg.inputs[0].default_value = (0.035, 0.045, 0.055, 1)
bg.inputs[1].default_value = 0.45

def area(name, loc, energy, size, color, target=(0, 0, 1)):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = energy
    data.shape = 'DISK'
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()
    return obj

area('Key', (2.8, 3.5, 4.2), 1100, 3.0, (1.0, 0.93, 0.82))
area('Fill', (-3.2, 1.6, 2.2), 420, 2.5, (0.72, 0.83, 1.0))
area('Rim', (0.6, -3.6, 3.0), 900, 2.0, (0.95, 0.98, 1.0))

# ground
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
ground = bpy.context.object
gm = bpy.data.materials.new('Ground')
gm.use_nodes = True
gb = gm.node_tree.nodes.get('Principled BSDF')
gb.inputs['Base Color'].default_value = (0.08, 0.085, 0.09, 1)
gb.inputs['Roughness'].default_value = 0.82
ground.data.materials.append(gm)

# camera
cam_data = bpy.data.cameras.new('Cam')
cam = bpy.data.objects.new('Cam', cam_data)
bpy.context.scene.collection.objects.link(cam)
bpy.context.scene.camera = cam
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 2.2

scene = bpy.context.scene
try:
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
except Exception:
    scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 720
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
try:
    scene.eevee.taa_render_samples = 64
except Exception:
    pass
scene.view_settings.look = 'AgX - Medium High Contrast'

T = Vector((0, 0, 0.95))

def shot(name, loc, target=T, ortho=2.2):
    cam.location = loc
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_data.ortho_scale = ortho
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print('SHOT', name)

shot('front_px.png', Vector((0, 5, 1.4)))
shot('front_nx.png', Vector((0, -5, 1.4)))
shot('side_px.png', Vector((5, 0, 1.4)))
shot('isometric.png', Vector((4.2, 4.8, 2.6)), Vector((0, 0, 0.9)), 2.5)
shot('head.png', Vector((0.4, 2.6, 1.85)), Vector((0, 0, 1.62)), 0.65)
print('DONE', OUT)
