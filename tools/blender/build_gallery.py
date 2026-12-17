"""
独立「模型分类检视」场景：把需要的模型按品类分组复制到一个新场景，独立运行。

与 build_showcase.py（总览排布）完全解耦，互不干扰：
  - 每个品类一个 Collection，独立摆放、独立标签
  - 场景按品类切换（通过 scene["gallery_category"] 或命令行参数）
  - 每个品类单独渲染一张检查图
  - 保存为独立 blend：asset-pipeline/blend/AssetGallery.blend

运行：
  blender -b -t 4 --python tools/blender/build_gallery.py -- <category> [out.png]
  category: all | characters | weapons | fx | props | buildings | vehicles | legacy | gear
"""
import bpy
import os
import sys
import math
import traceback
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
MODELS = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models')
PIPE = os.path.join(ROOT, 'asset-pipeline', 'blend')
SHOTS = os.path.join(ROOT, 'screenshots', 'gallery')
os.makedirs(PIPE, exist_ok=True)
os.makedirs(SHOTS, exist_ok=True)

# 品类定义：(类别键, 显示名, [(相对路径, 标签)], 说明文字)
CATEGORIES = {
    'characters': ('CHARACTERS 角色', [
        ('soldier.glb', 'Soldier'),
        ('worker.glb', 'Worker'),
        ('hero.glb', 'Hero'),
    ], 'MakeHuman MPFB 真人解剖网格 + 战术装备 / 53 骨 / 12 段真人动捕'),
    'weapons': ('WEAPONS 武器', [
        ('weapons/rifle.glb', 'Rifle 5.56'),
        ('weapons/sniper.glb', 'Sniper'),
        ('weapons/pistol.glb', 'Pistol'),
    ], '程序化 PBR 武器，真实比例（0.72 / 1.01 / 0.22 m）'),
    'fx': ('FX 特效', [
        ('fx/explosion_fireball.glb', 'Fireball'),
        ('fx/smoke_puff.glb', 'Smoke'),
        ('fx/dust_debris.glb', 'Dust'),
        ('fx/muzzle_flash.glb', 'MuzzleFlash'),
        ('fx/tracer.glb', 'Tracer'),
        ('fx/shell_casing.glb', 'Casing'),
    ], '爆炸火球 / 烟团 / 碎屑 / 枪口火光 / 曳光弹 / 弹壳（自发光 + 透明）'),
    'props': ('PROPS 道具', [], 'Poly Haven CC0 摄影测量扫描件'),
    'buildings': ('BUILDINGS 建筑', [
        ('buildings/hq.glb', 'HQ'),
        ('buildings/barracks.glb', 'Barracks'),
        ('buildings/factory.glb', 'War Factory'),
    ], '程序化写实军用建筑，7 图元 / 混凝土与涂装钢板 PBR'),
    'vehicles': ('VEHICLES 载具', [
        ('vehicles/t64.glb', 'T-64 MBT'),
        ('vehicles/bmpt.glb', 'BMPT'),
    ], 'Defilade 社区 MOD 真实坦克（非商业许可）'),
    'legacy': ('LEGACY PROPS 旧版道具', [], '升级版 PBR 木材 / 钢材 / 麻袋'),
    'gear': ('GEAR 角色装备', [], '从 soldier_equipped.blend 复制的战术穿戴部件'),
}

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ONLY = argv[0] if argv else 'all'
OUT_OVERRIDE = argv[1] if len(argv) > 1 else None


def log(*a):
    print('[GALLERY]', *a)


def new_coll(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def import_glb(path, coll):
    before = set(o.name for o in bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o.name not in before]
    # 过滤导入器产生的骨骼形状占位体（Icosphere / WGT- 等）
    junk = [o for o in new if o.name.startswith(('Icosphere', 'WGT-', 'BoneShape'))]
    for o in junk:
        bpy.data.objects.remove(o, do_unlink=True)
    new = [o for o in new if o not in junk]
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
    roots = [o for o in new if o.parent is None]
    return new, (roots or new)


def world_bbox(objs):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    found = False
    for o in objs:
        if o.type != 'MESH':
            continue
        found = True
        for corner in o.bound_box:
            w = o.matrix_world @ Vector(corner)
            for i in range(3):
                mn[i] = min(mn[i], w[i])
                mx[i] = max(mx[i], w[i])
    if not found:
        return Vector((0, 0, 0)), Vector((0, 0, 0))
    return mn, mx


def list_dir_assets(subdir, prefix=''):
    """列出一个目录下的 GLB（用于 props / legacy 动态类别）。"""
    d = os.path.join(MODELS, subdir) if subdir else MODELS
    if not os.path.isdir(d):
        return []
    out = []
    for fn in sorted(os.listdir(d)):
        if fn.lower().endswith('.glb'):
            if prefix and not fn.startswith(prefix):
                continue
            rel = os.path.join(subdir, fn) if subdir else fn
            out.append((rel.replace(os.sep, '/'), fn[:-4].replace('prop_Prop_', '')))
    return out


def make_material(name, color, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    if emission:
        bsdf.inputs['Emission Color'].default_value = (*color, 1)
        bsdf.inputs['Emission Strength'].default_value = emission
    return mat


def setup_stage(scene):
    """地面 + 三点光 + 世界。"""
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
    g = bpy.context.object
    g.name = 'Gallery_Ground'
    gm = bpy.data.materials.new('M_Gallery_Ground')
    gm.use_nodes = True
    b = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (0.13, 0.14, 0.15, 1)
    b.inputs['Roughness'].default_value = 0.95
    g.data.materials.append(gm)

    def area(name, loc, energy, size, color=(1, 1, 1)):
        d = bpy.data.lights.new(name, 'AREA')
        d.energy = energy; d.size = size; d.color = color
        ob = bpy.data.objects.new(name, d); scene.collection.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = (Vector((0, 0, 1.0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

    area('Key', (6, -8, 9), 3000, 6)
    area('Fill', (-8, -5, 5), 900, 8, (0.82, 0.88, 1.0))
    area('Rim', (2, 9, 7), 1600, 5, (1.0, 0.92, 0.8))

    w = scene.world or bpy.data.worlds.new('World')
    scene.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (0.045, 0.055, 0.075, 1)
    bg.inputs['Strength'].default_value = 0.45

    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.render.image_settings.file_format = 'PNG'
    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        pass


def setup_camera(scene):
    cd = bpy.data.cameras.new('Gallery_Cam')
    cam = bpy.data.objects.new('Gallery_Cam', cd)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cd.lens = 55
    return cam, cd


def add_label(body, size, loc, name):
    curve = bpy.data.curves.new(name, type='FONT')
    curve.body = body
    curve.size = size
    curve.align_x = 'CENTER'
    curve.extrude = 0.001
    ob = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (math.radians(35), 0, 0)
    m = bpy.data.materials.new('M_Gallery_Label_' + name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (0.92, 0.93, 0.88, 1)
    b.inputs['Emission Color'].default_value = (0.8, 0.88, 0.82, 1)
    b.inputs['Emission Strength'].default_value = 0.6
    curve.materials.append(m)
    return ob


def build_category(scene, key, title, items, desc, row_y=0.0, spacing=2.2):
    """构建一个品类分组：等距排布 + 贴地 + 标签。返回该组的网格列表与包围盒。"""
    coll = new_coll('GAL_' + key)
    placed = []
    if not items:
        log('category empty:', key)
        return [], None

    for i, (rel, label) in enumerate(items):
        path = os.path.join(MODELS, rel)
        if not os.path.isfile(path):
            log('MISSING', rel)
            continue
        new, roots = import_glb(path, coll)
        mn, mx = world_bbox(new)
        ctr = (mn + mx) * 0.5
        x = (i - (len(items) - 1) / 2.0) * spacing
        for o in roots:
            o.location.x += x - ctr.x
            o.location.y += row_y - ctr.y
            o.location.z += -mn.z
        bpy.context.view_layer.update()
        placed.extend(new)
        add_label(label, 0.09, (x, row_y - 0.62, 0.01), 'TXT_%s_%d' % (key, i))

    # 行标题（放在内容前方地面，不影响取景范围）
    mn, mx = world_bbox(placed)
    add_label(title, 0.16, ((mn.x + mx.x) * 0.5, row_y - 0.95, 0.01), 'TXT_title_' + key)
    add_label(desc, 0.09, ((mn.x + mx.x) * 0.5, row_y - 1.20, 0.01), 'TXT_desc_' + key)
    return placed, world_bbox(placed)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    setup_stage(scene)
    cam, cd = setup_camera(scene)

    keys = list(CATEGORIES.keys()) if ONLY == 'all' else [ONLY]
    all_meshes = []
    row_y = 0.0
    for key in keys:
        if key not in CATEGORIES:
            log('unknown category', key)
            continue
        title, items, desc = CATEGORIES[key]
        items = list(items)
        if key == 'props':
            items = list_dir_assets('props')
        elif key == 'legacy':
            items = list_dir_assets('', 'prop_Prop_')
        elif key == 'gear':
            items = []
        # 每个品类占一行，行间距按内容大小自适应
        spacing = 2.2
        if key == 'characters':
            spacing = 1.6
        elif key in ('buildings', 'vehicles'):
            spacing = 4.0
        elif key == 'props':
            spacing = 1.8
        placed, bbox = build_category(scene, key, title, items, desc,
                                      row_y=row_y, spacing=spacing)
        all_meshes.extend(placed)
        log('category', key, 'items', len(placed), 'row_y', row_y)
        # 下一行向后移动
        if bbox:
            depth = bbox[1].y - bbox[0].y
        else:
            depth = 2.0
        row_y -= (depth + 3.0)

    if not all_meshes:
        log('nothing built')
        return

    # 相机自动取景：默认聚焦第一行（角色），保证打开时看到最有内容的品类
    first_coll = bpy.data.collections.get('GAL_' + keys[0]) if keys else None
    focus = [o for o in (first_coll.objects if first_coll else []) if o.type == 'MESH']
    label_objs = [o for o in bpy.data.objects if o.name.startswith('TXT_')]
    if focus:
        mn, mx = world_bbox(focus + label_objs)
    else:
        mn, mx = world_bbox(all_meshes + label_objs)
    ctr = (mn + mx) * 0.5
    ctr.z = 0.75
    width = max(mx.x - mn.x, 3.0)
    depth = max(mx.y - mn.y, 2.0)
    fov = 2 * math.atan(0.5 * cd.sensor_width / cd.lens)
    dist = max((width * 0.60) / math.tan(fov * 0.5),
               (depth * 0.60) / math.tan(fov * 0.5), 2.2)
    cam.location = (ctr.x + dist * 0.16, ctr.y - dist * 0.88, ctr.z + dist * 0.32)
    cam.rotation_euler = (ctr - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = 50

    out = os.path.join(SHOTS, ('gallery_%s.png' % ONLY) if ONLY != 'all' else 'gallery_all.png')
    if OUT_OVERRIDE:
        out = OUT_OVERRIDE
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    log('rendered', out)

    # 另存一张「第一行特写」，便于快速查看角色细节
    if ONLY == 'all' and first_coll:
        focus = [o for o in first_coll.objects if o.type == 'MESH']
        if focus:
            mn, mx = world_bbox(focus)
            c2 = (mn + mx) * 0.5
            c2.z = 0.8
            w2 = max(mx.x - mn.x, 3.0)
            fov2 = 2 * math.atan(0.5 * cd.sensor_width / cd.lens)
            d2 = max((w2 * 0.60) / math.tan(fov2 * 0.5), 2.0)
            cam.location = (c2.x + d2 * 0.16, c2.y - d2 * 0.85, c2.z + d2 * 0.30)
            cam.rotation_euler = (c2 - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
            scene.render.filepath = os.path.join(SHOTS, 'gallery_hero_row.png')
            bpy.ops.render.render(write_still=True)
            log('rendered hero row')

    # 为每个品类建一个相机书签（可在 Blender 里快速切换查看）
    for key in keys:
        if key not in CATEGORIES:
            continue
        coll = bpy.data.collections.get('GAL_' + key)
        if not coll:
            continue
        items = [o for o in coll.objects if o.type == 'MESH']
        if not items:
            continue
        mn, mx = world_bbox(items)
        ctr = (mn + mx) * 0.5
        ctr.z = 0.6
        width = max(mx.x - mn.x, 3.0)
        depth = max(mx.y - mn.y, 3.0)
        fov = 2 * math.atan(0.5 * cd.sensor_width / cd.lens)
        d = max((width * 0.62) / math.tan(fov * 0.5), (depth * 0.62) / math.tan(fov * 0.5), 2.5)
        cam.location = (ctr.x + d * 0.18, ctr.y - d * 0.92, ctr.z + d * 0.36)
        cam.rotation_euler = (ctr - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
        scene.timeline_markers.new('CAM_' + key, frame=1)

    setup_viewport(scene)
    blend = os.path.join(PIPE, 'AssetGallery.blend')
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    log('saved', blend)
    log('DONE')


def setup_viewport(scene):
    """视口切到相机视图 + 材质预览，打开时就能看清模型。"""
    screen = getattr(bpy.context, "screen", None)
    for area_ in (getattr(screen, "areas", None) or []):
        if area_.type == "VIEW_3D":
            space = area_.spaces.active
            space.shading.type = "MATERIAL"
            space.overlay.show_overlays = False
            space.region_3d.view_perspective = "CAMERA"
            space.region_3d.view_camera_zoom = 18.0
            space.region_3d.view_camera_offset = (0.0, -0.02)


if __name__ == '__main__':
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
