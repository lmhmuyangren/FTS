"""
生成游戏武器模型（Defilade 品类补齐：武器）。

参照 Defilade 的武器分级，制作可与写实角色/载具搭配的第一人称/第三人称武器：
  - rifle.glb    5.56 mm 突击步枪（枪管/护木/上下机匣/弹匣/枪托/握把/瞄具/消焰器）
  - sniper.glb   狙击步枪（长枪管/高倍镜/两脚架/枪托/弹匣/消音器）
  - pistol.glb   手枪（套筒/套筒座/握把/弹匣/瞄具）

所有部件按材质合并，输出 GLB（Y-up、单位米、含 PBR 贴图）。
材质复用工程程序化贴图：gunmetal / painted_metal / nylon_black / leather / canvas_khaki。

运行： blender -b -t 4 --python tools/blender/generate_weapons.py
输出： src/renderer/assets/models/weapons/{rifle,sniper,pistol}.glb
"""
import bpy
import os
import sys
import traceback
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
TEXDIR = os.path.join(ROOT, 'src', 'renderer', 'assets', 'textures', 'character')
OUTDIR = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models', 'weapons')
os.makedirs(OUTDIR, exist_ok=True)


def log(*a):
    print('[WEAPON]', *a)


def pbr(name, albedo, normal=None, rough=None, metallic=0.0, roughness=None):
    """标准 PBR 材质（与角色管线一致，保证 glTF 导出正确）。"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    def add_tex(fn, non_color=False, target='Base Color'):
        if not fn:
            return
        path = os.path.join(TEXDIR, fn)
        if not os.path.isfile(path):
            log('texture missing:', fn)
            return
        img = bpy.data.images.load(path, check_existing=True)
        if non_color:
            img.colorspace_settings.name = 'Non-Color'
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = img
        tex.interpolation = 'Linear'
        if target == 'Base Color':
            nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        elif target == 'Normal':
            nmap = nt.nodes.new('ShaderNodeNormalMap')
            nt.links.new(tex.outputs['Color'], nmap.inputs['Color'])
            nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
        elif target == 'Roughness':
            nt.links.new(tex.outputs['Color'], bsdf.inputs['Roughness'])

    add_tex(albedo)
    add_tex(normal, non_color=True, target='Normal')
    add_tex(rough, non_color=True, target='Roughness')
    bsdf.inputs['Metallic'].default_value = metallic
    if roughness is not None:
        bsdf.inputs['Roughness'].default_value = roughness
    return mat


def add_box(name, center, size, mat, rot=None):
    """添加一个立方体部件（中心 + 尺寸）。"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    ob = bpy.context.object
    ob.name = name
    ob.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if rot:
        ob.rotation_euler = rot
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    ob.data.materials.append(mat)
    return ob


def add_cyl(name, center, radius, depth, mat, rot=None, verts=16):
    """添加一个圆柱部件（沿局部 Z）。"""
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, vertices=verts,
                                        location=center)
    ob = bpy.context.object
    ob.name = name
    if rot:
        ob.rotation_euler = rot
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    ob.data.materials.append(mat)
    return ob


def merge_by_material(objs, name, origin=(0, 0, 0)):
    """把多个部件按材质合并成一个网格（减少 draw call）。"""
    groups = {}
    for o in objs:
        key = o.data.materials[0].name if o.data.materials else 'none'
        groups.setdefault(key, []).append(o)
    merged = []
    for key, group in groups.items():
        bpy.ops.object.select_all(action='DESELECT')
        for o in group:
            o.select_set(True)
        bpy.context.view_layer.objects.active = group[0]
        bpy.ops.object.join()
        ob = bpy.context.object
        ob.name = name + '_' + key.replace('M_', '').lower()
        merged.append(ob)
    return merged


def finish(objs, name, path, up_axis='Y'):
    """合并、平滑、居中贴地、导出 GLB。"""
    merged = merge_by_material(objs, name)
    # 合并为一个对象（保留材质槽）
    bpy.ops.object.select_all(action='DESELECT')
    for o in merged:
        o.select_set(True)
    bpy.context.view_layer.objects.active = merged[0]
    bpy.ops.object.join()
    ob = bpy.context.object
    ob.name = name
    for poly in ob.data.polygons:
        poly.use_smooth = False
    ob.data.update()
    # 归中 + 贴地（X 为枪口朝向，Z 向上）
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    bpy.context.view_layer.update()
    zs = [v.co.z for v in ob.data.vertices]
    if zs:
        ob.location.z -= min(zs)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=False,
                              export_animations=False, export_skins=False,
                              export_yup=True, export_apply=True,
                              export_image_format='AUTO', export_jpeg_quality=85)
    log('EXPORTED', os.path.basename(path), round(os.path.getsize(path) / 1024 / 1024, 2), 'MB')
    return ob


def build_rifle(mats):
    """5.56 mm 突击步枪：全长约 0.90 m。枪口朝 +X，Z 向上。"""
    parts = []
    g, pm, ny, le = mats['gunmetal'], mats['painted'], mats['nylon'], mats['leather']
    R = (0, 1.5708, 0)  # 绕 Y 旋转 90°：圆柱轴向转到 X
    # 枪管 + 消焰器
    parts.append(add_cyl('rifle_barrel', (0.30, 0, 0.055), 0.011, 0.34, g, R, 12))
    parts.append(add_cyl('rifle_flashhider', (0.485, 0, 0.055), 0.018, 0.055, g, R, 12))
    # 机匣（上/下）
    parts.append(add_box('rifle_upper', (0.115, 0, 0.055), (0.24, 0.05, 0.055), pm))
    parts.append(add_box('rifle_lower', (0.115, 0, 0.018), (0.22, 0.042, 0.030), pm))
    # 护木
    parts.append(add_box('rifle_handguard', (0.29, 0, 0.05), (0.20, 0.056, 0.048), ny))
    # 导轨（顶部细条）
    parts.append(add_box('rifle_rail', (0.10, 0, 0.088), (0.26, 0.022, 0.010), g))
    # 弹匣（弯曲感：两块阶梯）
    parts.append(add_box('rifle_mag', (0.075, 0, -0.055), (0.055, 0.032, 0.16), pm,
                         rot=(0.18, 0, 0)))
    # 握把
    parts.append(add_box('rifle_grip', (0.015, 0, -0.035), (0.055, 0.036, 0.11), ny,
                         rot=(0, -0.28, 0)))
    # 枪托（骨架式）
    parts.append(add_box('rifle_stock', (-0.115, 0, 0.035), (0.16, 0.045, 0.075), ny))
    parts.append(add_box('rifle_buttpad', (-0.195, 0, 0.028), (0.022, 0.05, 0.09), le))
    # 瞄具（筒状 + 镜座）
    parts.append(add_cyl('rifle_sight_tube', (0.135, 0, 0.115), 0.021, 0.10, g, R, 12))
    parts.append(add_box('rifle_sight_mount', (0.135, 0, 0.092), (0.05, 0.03, 0.03), g))
    # 扳机护圈
    parts.append(add_box('rifle_trigger', (0.03, 0, 0.0), (0.02, 0.012, 0.04), g))
    return parts


def build_sniper(mats):
    """狙击步枪：全长约 1.25 m。"""
    parts = []
    g, pm, ny, le = mats['gunmetal'], mats['painted'], mats['nylon'], mats['leather']
    R = (0, 1.5708, 0)
    # 长枪管 + 消音器
    parts.append(add_cyl('sn_barrel', (0.40, 0, 0.06), 0.013, 0.50, g, R, 12))
    parts.append(add_cyl('sn_suppressor', (0.68, 0, 0.06), 0.026, 0.12, g, R, 14))
    # 机匣
    parts.append(add_box('sn_receiver', (0.13, 0, 0.058), (0.26, 0.052, 0.058), pm))
    # 高倍镜（镜筒 + 物镜 + 调节塔）
    parts.append(add_cyl('sn_scope_tube', (0.13, 0, 0.125), 0.027, 0.30, g, R, 14))
    parts.append(add_cyl('sn_scope_bell', (0.30, 0, 0.125), 0.038, 0.06, g, R, 14))
    parts.append(add_cyl('sn_scope_turret', (0.13, 0, 0.152), 0.016, 0.03, g, (0, 0, 0), 10))
    parts.append(add_box('sn_scope_mount_l', (0.03, 0, 0.098), (0.035, 0.026, 0.035), g))
    parts.append(add_box('sn_scope_mount_r', (0.23, 0, 0.098), (0.035, 0.026, 0.035), g))
    # 枪托（带腮托与镂空感）
    parts.append(add_box('sn_stock', (-0.14, 0, 0.05), (0.22, 0.05, 0.09), ny))
    parts.append(add_box('sn_cheekrest', (-0.16, 0, 0.10), (0.13, 0.045, 0.03), ny))
    parts.append(add_box('sn_buttpad', (-0.255, 0, 0.045), (0.025, 0.055, 0.12), le))
    # 弹匣
    parts.append(add_box('sn_mag', (0.06, 0, -0.03), (0.05, 0.034, 0.10), pm))
    # 握把
    parts.append(add_box('sn_grip', (0.0, 0, -0.02), (0.055, 0.038, 0.12), ny,
                         rot=(0, -0.2, 0)))
    # 两脚架（收起状态，两根细杆）
    parts.append(add_cyl('sn_bipod_l', (0.30, 0.03, -0.02), 0.007, 0.20, g, R, 8))
    parts.append(add_cyl('sn_bipod_r', (0.30, -0.03, -0.02), 0.007, 0.20, g, R, 8))
    return parts


def build_pistol(mats):
    """手枪：全长约 0.20 m。"""
    parts = []
    g, pm, ny = mats['gunmetal'], mats['painted'], mats['nylon']
    R = (0, 1.5708, 0)
    # 套筒
    parts.append(add_box('ps_slide', (0.02, 0, 0.045), (0.19, 0.028, 0.038), g))
    # 套筒座
    parts.append(add_box('ps_frame', (0.0, 0, 0.015), (0.15, 0.026, 0.025), pm))
    # 握把
    parts.append(add_box('ps_grip', (-0.045, 0, -0.045), (0.055, 0.028, 0.13), ny,
                         rot=(0, -0.3, 0)))
    # 弹匣（露底）
    parts.append(add_box('ps_mag', (-0.042, 0, -0.105), (0.048, 0.024, 0.03), g))
    # 枪管口
    parts.append(add_cyl('ps_barrel', (0.118, 0, 0.045), 0.009, 0.03, g, R, 10))
    # 瞄具
    parts.append(add_box('ps_rear_sight', (-0.05, 0, 0.068), (0.012, 0.022, 0.012), g))
    parts.append(add_box('ps_front_sight', (0.095, 0, 0.068), (0.012, 0.010, 0.012), g))
    # 扳机护圈
    parts.append(add_box('ps_trigger', (-0.005, 0, 0.0), (0.012, 0.008, 0.03), g))
    return parts


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = {
        'gunmetal': pbr('M_Gun_Gunmetal', 'gunmetal_albedo.png', 'gunmetal_normal.png',
                         'gunmetal_rough.png', metallic=0.95, roughness=0.38),
        'painted': pbr('M_Gun_Painted', 'painted_metal_albedo.png', 'painted_metal_normal.png',
                       'painted_metal_rough.png', metallic=0.35, roughness=0.55),
        'nylon': pbr('M_Gun_Nylon', 'nylon_black_albedo.png', 'nylon_black_normal.png',
                     'nylon_black_rough.png', metallic=0.0, roughness=0.7),
        'leather': pbr('M_Gun_Leather', 'leather_albedo.png', 'leather_normal.png',
                       'leather_rough.png', metallic=0.0, roughness=0.62),
    }

    jobs = [
        ('rifle', build_rifle, '5.56 mm 突击步枪'),
        ('sniper', build_sniper, '狙击步枪'),
        ('pistol', build_pistol, '手枪'),
    ]
    for name, builder, desc in jobs:
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete(use_global=False)
        parts = builder(mats)
        ob = finish(parts, name, os.path.join(OUTDIR, name + '.glb'))
        # 记录包围盒
        dims = ob.dimensions
        log(name, desc, 'dims', tuple(round(x, 3) for x in dims))
    log('DONE')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
