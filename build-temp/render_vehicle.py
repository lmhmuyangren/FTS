"""临时：自动包围盒的工作室渲染，用于评估 Defilade 社区 MOD 载具真实度。"""
import bpy
import os
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODEL = os.path.abspath(argv[0])
OUT = os.path.abspath(argv[1] if len(argv) > 1 else 'build-temp/renders/vehicles')
os.makedirs(OUT, exist_ok=True)

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=MODEL)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
center = (lo + hi) / 2
size = hi - lo
print('BBOX', tuple(round(v, 3) for v in lo), tuple(round(v, 3) for v in hi), 'SIZE', tuple(round(v, 3) for v in size))

world = bpy.data.worlds.new('Studio')
bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
bg.inputs[0].default_value = (0.05, 0.06, 0.07, 1)
bg.inputs[1].default_value = 0.5


def area(name, loc, energy, shape_size, color):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = energy
    data.shape = 'DISK'
    data.size = shape_size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()


r = max(size)
area('Key', center + Vector((r, -r, r * 1.3)), 2600, r * 1.2, (1.0, 0.94, 0.86))
area('Fill', center + Vector((-r, r * 0.6, r * 0.8)), 900, r, (0.75, 0.85, 1.0))
area('Rim', center + Vector((r * 0.2, r, r * 1.1)), 1800, r * 0.8, (1, 1, 1))

bpy.ops.mesh.primitive_plane_add(size=max(20, r * 6), location=(0, 0, lo.z - 0.01))
gm = bpy.data.materials.new('Ground')
gm.use_nodes = True
gm.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (0.09, 0.09, 0.085, 1)
bpy.context.object.data.materials.append(gm)

cam_data = bpy.data.cameras.new('Cam')
cam = bpy.data.objects.new('Cam', cam_data)
bpy.context.scene.collection.objects.link(cam)
bpy.context.scene.camera = cam
cam_data.type = 'ORTHO'
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 900
scene.render.resolution_y = 650
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.look = 'AgX - Medium High Contrast'


def shot(name, direction, scale):
    cam.location = center + Vector(direction) * r * 2.2
    cam.rotation_euler = (center - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_data.ortho_scale = scale
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print('SHOT', name)


shot('front.png', (0, -1, 0.35), max(size.x, size.z) * 1.25)
shot('side.png', (1, 0, 0.35), max(size.x, size.z) * 1.25)
shot('iso.png', (1, -1, 0.7), max(size) * 1.5)
print('DONE', OUT)
