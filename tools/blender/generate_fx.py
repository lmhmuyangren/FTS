"""
生成游戏特效模型（Defilade 品类补齐：效果渲染）。

Defilade 的爆炸/烟雾/弹壳是「物理化 FX + 实体模型」：既有粒子，也有一批
可复用的实体特效模型。本脚本生成这类可复用 FX 模型（GLB）：
  - explosion_fireball.glb   火球（多层球壳，渐变自发光材质）
  - smoke_puff.glb          烟团（多球团簇，alpha 软边）
  - dust_debris.glb         尘土碎屑（散布小碎块）
  - shell_casing.glb        弹壳（黄铜管 + 锥形弹头）
  - muzzle_flash.glb        枪口火光（星形闪片 + 锥形气浪）
  - tracer.glb              曳光弹（细长发光条）

材质使用自发光/透明程序化材质，保证 glTF 导出后仍可用（emissive + alpha）。
输出： src/renderer/assets/models/fx/*.glb
"""
import bpy
import os
import sys
import math
import traceback

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUTDIR = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models', 'fx')
os.makedirs(OUTDIR, exist_ok=True)


def log(*a):
    print('[FX]', *a)


def emissive_mat(name, color, emission=0.6, alpha=1.0):
    """自发光材质（可带 alpha）。"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Emission Color'].default_value = (*color, 1.0)
    bsdf.inputs['Emission Strength'].default_value = emission
    bsdf.inputs['Roughness'].default_value = 0.9
    if alpha < 1.0:
        bsdf.inputs['Alpha'].default_value = alpha
        mat.blend_method = 'BLEND'
        mat.show_transparent_back = False
    return mat


def plain_mat(name, color, roughness=0.8, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    return mat


def export(name):
    ob = bpy.context.object
    ob.name = name
    for poly in ob.data.polygons:
        poly.use_smooth = True
    ob.data.update()
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    bpy.context.view_layer.update()
    zs = [v.co.z for v in ob.data.vertices]
    if zs:
        ob.location.z -= min(zs)
    path = os.path.join(OUTDIR, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=False,
                              export_animations=False, export_skins=False,
                              export_yup=True, export_apply=True,
                              export_image_format='AUTO', export_jpeg_quality=85)
    log('EXPORTED', name, round(os.path.getsize(path) / 1024 / 1024, 2), 'MB',
        'dims', tuple(round(x, 3) for x in ob.dimensions))


def build_fireball():
    """火球：外层橙 + 内层亮黄，双层球壳。"""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0)
    outer = bpy.context.object
    outer.name = 'fx_fireball_outer'
    outer.scale = (1.0, 1.0, 0.85)
    outer.data.materials.append(emissive_mat('M_FX_FireballOuter', (1.0, 0.35, 0.05), 1.6))
    bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.55)
    inner = bpy.context.object
    inner.name = 'fx_fireball_inner'
    inner.data.materials.append(emissive_mat('M_FX_FireballInner', (1.0, 0.85, 0.45), 2.6))
    bpy.ops.object.shade_smooth()
    bpy.ops.object.select_all(action='DESELECT')
    outer.select_set(True)
    inner.select_set(True)
    bpy.context.view_layer.objects.active = outer
    bpy.ops.object.join()
    export('explosion_fireball')


def build_smoke():
    """烟团：多个偏移球体组成一簇。"""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    smoke = emissive_mat('M_FX_Smoke', (0.42, 0.40, 0.38), 0.0, alpha=0.55)
    offsets = [((0, 0, 0), 0.55), ((0.35, 0.15, 0.1), 0.38), ((-0.28, -0.18, 0.05), 0.42),
               ((0.1, 0.42, 0.22), 0.3), ((-0.15, 0.35, -0.12), 0.26)]
    objs = []
    for (off, r) in offsets:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=off)
        o = bpy.context.object
        o.data.materials.append(smoke)
        bpy.ops.object.shade_smooth()
        objs.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    export('smoke_puff')


def build_debris():
    """尘土碎屑：散布的小碎块。"""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    dust = plain_mat('M_FX_Dust', (0.45, 0.40, 0.33), 0.95)
    objs = []
    for i in range(14):
        ang = (i / 14.0) * math.tau
        rad = 0.35 + (i % 3) * 0.22
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.07 + (i % 4) * 0.02,
                                              location=(math.cos(ang) * rad,
                                                        math.sin(ang) * rad,
                                                        0.05 + (i % 5) * 0.05))
        o = bpy.context.object
        o.scale = (1.0, 1.0, 0.6)
        o.data.materials.append(dust)
        objs.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    export('dust_debris')


def build_casing():
    """弹壳：黄铜管身 + 锥形弹头。"""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    brass = plain_mat('M_FX_Brass', (0.72, 0.55, 0.22), 0.32, metallic=1.0)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0045, depth=0.045, vertices=12)
    body = bpy.context.object
    body.name = 'fx_casing_body'
    body.data.materials.append(brass)
    bpy.ops.mesh.primitive_cone_add(radius1=0.0045, radius2=0.001, depth=0.014,
                                    vertices=12, location=(0, 0, 0.0295))
    tip = bpy.context.object
    tip.name = 'fx_casing_tip'
    tip.data.materials.append(brass)
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True)
    tip.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    export('shell_casing')


def build_muzzle():
    """枪口火光：星形闪片 + 前向锥形气浪。"""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    flash = emissive_mat('M_FX_MuzzleFlash', (1.0, 0.78, 0.35), 3.2)
    objs = []
    # 星形：4 片交叉薄片
    for i in range(4):
        bpy.ops.mesh.primitive_plane_add(size=0.16, location=(0, 0, 0))
        o = bpy.context.object
        o.rotation_euler = (0, 0, i * math.pi / 4)
        o.data.materials.append(flash)
        objs.append(o)
    # 前向锥
    bpy.ops.mesh.primitive_cone_add(radius1=0.055, radius2=0.012, depth=0.11,
                                    vertices=10, location=(0, 0, 0.055))
    cone = bpy.context.object
    cone.data.materials.append(flash)
    objs.append(cone)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    export('muzzle_flash')


def build_tracer():
    """曳光弹：细长发光条。"""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    tracer = emissive_mat('M_FX_Tracer', (1.0, 0.75, 0.25), 2.2)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.5, vertices=8)
    ob = bpy.context.object
    ob.name = 'fx_tracer'
    ob.data.materials.append(tracer)
    bpy.ops.object.shade_smooth()
    export('tracer')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_fireball()
    build_smoke()
    build_debris()
    build_casing()
    build_muzzle()
    build_tracer()
    log('DONE')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)


