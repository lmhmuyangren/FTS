"""渲染武器与 FX 模型预览（用于人工检查外观）。"""
import bpy
import os
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
MODELS = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models')
OUTDIR = os.path.join(ROOT, 'screenshots', 'weapons_fx')
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# 地面
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, 0))
g = bpy.context.object
gm = bpy.data.materials.new('G'); gm.use_nodes = True
b = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
b.inputs['Base Color'].default_value = (0.16, 0.17, 0.18, 1)
b.inputs['Roughness'].default_value = 0.9
g.data.materials.append(gm)
GROUND = g.name

# 灯光
def area(name, loc, energy, size):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size
    ob = bpy.data.objects.new(name, d); scene.collection.objects.link(ob); ob.location = loc
    ob.rotation_euler = (Vector((0, 0, 0.1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

area('Key', (0.8, -1.2, 1.4), 220, 1.2)
area('Fill', (-1.0, -0.8, 0.9), 90, 1.5)
area('Rim', (0.2, 1.0, 1.2), 160, 1.0)

w = scene.world or bpy.data.worlds.new('W'); scene.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs['Color'].default_value = (0.05, 0.06, 0.08, 1); bg.inputs['Strength'].default_value = 0.6

# 相机
cd = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cd)
scene.collection.objects.link(cam); scene.camera = cam; cd.lens = 55
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 900; scene.render.resolution_y = 560
scene.render.image_settings.file_format = 'PNG'
try: scene.view_settings.view_transform = 'AgX'
except Exception: pass


def clear_models():
    """删除除地面/灯光/相机外的所有对象。"""
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o.name != GROUND:
            bpy.data.objects.remove(o, do_unlink=True)


def import_at(rel, x, z):
    """导入 GLB 并整体平移。"""
    before = set(o.name for o in bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, rel))
    for o in bpy.data.objects:
        if o.name not in before and o.type == 'MESH':
            o.location.x += x
            o.location.z = z


def shot(name, loc, target, lens=55):
    cam.location = loc; cd.lens = lens
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(OUTDIR, name)
    bpy.ops.render.render(write_still=True)
    print('SHOT', name)


# 武器：三个排成一行
clear_models()
for fn, x in (('weapons/rifle.glb', -0.55), ('weapons/sniper.glb', 0.25), ('weapons/pistol.glb', 0.62)):
    import_at(fn, x, 0.06)
shot('weapons_lineup.png', (0.0, -2.4, 1.05), (0.0, 0.0, 0.06), 45)
shot('weapons_closeup.png', (-0.35, -0.95, 0.42), (-0.45, 0.0, 0.06), 60)

# FX：排成一行
clear_models()
for fn, x in (('fx/explosion_fireball.glb', -0.75), ('fx/smoke_puff.glb', -0.25),
              ('fx/dust_debris.glb', 0.2), ('fx/muzzle_flash.glb', 0.5),
              ('fx/tracer.glb', 0.85), ('fx/shell_casing.glb', 1.05)):
    import_at(fn, x, 0.12)
shot('fx_lineup.png', (0.1, -2.6, 1.15), (0.1, 0.0, 0.1), 40)
print('WEAPON_FX_RENDER_DONE')
