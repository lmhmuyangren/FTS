"""
在展示场景（AssetShowcase.blend）上追加「武器」与「特效 FX」两个品类行。

与 build_showcase.py 解耦：先由 build_showcase.py 生成基础场景，
本脚本再打开该 .blend，导入 weapons/ 与 fx/ 下的模型，按行排布、贴地、
加标签文字，并重新取景渲染保存。这样不会与并行开发中的 build_showcase.py 冲突。

运行： blender -b -t 4 --python tools/blender/extend_showcase_gear.py
"""
import bpy
import os
import sys
import traceback
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
MODELS = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models')
SHOWCASE = os.path.join(ROOT, 'asset-pipeline', 'blend', 'AssetShowcase.blend')
SHOTS = os.path.join(ROOT, 'screenshots', 'showcase')
os.makedirs(SHOTS, exist_ok=True)

WEAPONS = [
    ('weapons/rifle.glb', 'Rifle 5.56'),
    ('weapons/sniper.glb', 'Sniper'),
    ('weapons/pistol.glb', 'Pistol'),
]
FX = [
    ('fx/explosion_fireball.glb', 'Fireball'),
    ('fx/smoke_puff.glb', 'Smoke'),
    ('fx/dust_debris.glb', 'Dust'),
    ('fx/muzzle_flash.glb', 'MuzzleFlash'),
    ('fx/tracer.glb', 'Tracer'),
    ('fx/shell_casing.glb', 'Casing'),
]


def log(*a):
    print('[EXTEND]', *a)


def new_coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def world_bbox(objs):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != 'MESH':
            continue
        for corner in o.bound_box:
            w = o.matrix_world @ Vector(corner)
            for i in range(3):
                mn[i] = min(mn[i], w[i])
                mx[i] = max(mx[i], w[i])
    if mn.x > mx.x:
        return Vector((0, 0, 0)), Vector((0, 0, 0))
    return mn, mx


def import_glb(path, coll):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o.name not in before]
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
    roots = [o for o in new if o.parent is None]
    return new, (roots or new)


def add_text(body, size, loc, mat, name, tilt_deg=28.0):
    curve = bpy.data.curves.new(name, type="FONT")
    curve.body = body
    curve.size = size
    curve.align_x = "CENTER"
    curve.extrude = 0.002
    ob = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (radians(tilt_deg), 0, 0)
    curve.materials.append(mat)
    return ob


from math import radians  # noqa: E402  (放在 add_text 之前以免误删)


def main():
    bpy.ops.wm.open_mainfile(filepath=SHOWCASE)
    scene = bpy.context.scene

    # 移除可能存在的旧扩展行（重跑幂等）
    for c in list(bpy.data.collections):
        if c.name in ('SHOWCASE_Weapons', 'SHOWCASE_FX'):
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(c)

    root = bpy.data.collections.get('SHOWCASE') or bpy.context.scene.collection
    cw = new_coll('SHOWCASE_Weapons', root)
    cf = new_coll('SHOWCASE_FX', root)

    # 找到现有行的排布基准：取地面物体与标签
    ground = next((o for o in bpy.data.objects
                   if o.type == 'MESH' and 'Ground' in o.name), None)
    base_y = 0.0
    base_x = 0.0
    if ground:
        mn, mx = world_bbox([ground])
        base_y = mn.y
        base_x = (mn.x + mx.x) * 0.5
        log('ground bounds', tuple(round(v, 2) for v in mn), tuple(round(v, 2) for v in mx))

    # 找现有的标签对象，复用材质
    label_mat = next((m for m in bpy.data.materials if m.name == 'SHOWCASE_LabelMat'), None)
    if label_mat is None:
        label_mat = bpy.data.materials.new('SHOWCASE_LabelMat')
        label_mat.use_nodes = True
        lb = next(n for n in label_mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        lb.inputs['Base Color'].default_value = (0.94, 0.93, 0.86, 1)
        lb.inputs['Emission Color'].default_value = (0.85, 0.9, 0.85, 1)
        lb.inputs['Emission Strength'].default_value = 0.5

    # 现有各行的 y 位置（取标签对象的名字里没有的，按物件最小 y 分组）
    # 简化：把武器放在最靠近相机的一行，FX 放在其后
    # 找到所有已排布网格的 y 范围
    all_meshes = [o for o in bpy.data.objects
                  if o.type == 'MESH' and not _is_ground(o) and not _is_helper(o)]
    if all_meshes:
        mn, mx = world_bbox(all_meshes)
        front_y = mn.y
        log('existing content y range', round(mn.y, 2), round(mx.y, 2))

    # 排布武器行：放在现有内容之前（更靠近相机）
    y_w = front_y - 1.6 if all_meshes else -2.0
    x = base_x - 2.0
    for rel, label in WEAPONS:
        path = os.path.join(MODELS, rel)
        if not os.path.isfile(path):
            log('MISSING', rel)
            continue
        new, roots = import_glb(path, cw)
        mn, mx = world_bbox(new)
        ctr = (mn + mx) * 0.5
        for o in roots:
            o.location.x += (x - ctr.x)
            o.location.y += (y_w - ctr.y)
            o.location.z += (0.05 - mn.z)
        bpy.context.view_layer.update()
        add_text(label, 0.16, (x, y_w - 0.55, 0.02), label_mat, 'TXT_' + label.replace(' ', '_'))
        log('placed', label)
        x += 1.3

    # 排布 FX 行
    y_f = y_w - 1.5
    x = base_x - 2.0
    for rel, label in FX:
        path = os.path.join(MODELS, rel)
        if not os.path.isfile(path):
            log('MISSING', rel)
            continue
        new, roots = import_glb(path, cf)
        mn, mx = world_bbox(new)
        ctr = (mn + mx) * 0.5
        for o in roots:
            o.location.x += (x - ctr.x)
            o.location.y += (y_f - ctr.y)
            o.location.z += (0.05 - mn.z)
        bpy.context.view_layer.update()
        add_text(label, 0.14, (x, y_f - 0.45, 0.02), label_mat, 'TXT_fx_' + label)
        log('placed fx', label)
        x += 0.85

    add_text('WEAPONS - procedural PBR, real-world scale', 0.30,
             (base_x - 1.0, y_w - 0.95, 0.02), label_mat, 'TXT_ROW_Weapons')
    add_text('FX - fireball / smoke / dust / muzzle flash / tracer / casing', 0.24,
             (base_x - 1.0, y_f - 0.78, 0.02), label_mat, 'TXT_ROW_FX')

    bpy.ops.wm.save_as_mainfile(filepath=SHOWCASE)
    log('saved', SHOWCASE)

    # 重新取景渲染
    cam = scene.camera
    if cam:
        all_meshes = [o for o in bpy.data.objects
                      if o.type == 'MESH' and not _is_ground(o) and not _is_helper(o)]
        mn, mx = world_bbox(all_meshes)
        ctr = (mn + mx) * 0.5
        size = mx - mn
        dist = max(size.x, size.y) * 1.15
        cam.location = (ctr.x + dist * 0.75, ctr.y - dist * 1.05, ctr.z + dist * 0.62)
        cam.rotation_euler = (ctr - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.resolution_x = 1600
        scene.render.resolution_y = 1000
        scene.render.filepath = os.path.join(SHOTS, 'asset_showcase.png')
        bpy.ops.render.render(write_still=True)
        log('rendered', scene.render.filepath)
    log('DONE')


def _is_ground(o):
    return 'Ground' in o.name or 'ground' in o.name


def _is_helper(o):
    return o.name.startswith(('Icosphere', 'WGT-', 'Text', 'TXT_'))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
