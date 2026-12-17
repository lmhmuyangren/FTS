"""
用 MPFB2（MakeHuman Blender 扩展）生成真人级写实人体角色（operator 流程，保证骨架与网格对齐）：
  - 真实人体解剖网格（MakeHuman 基础网格：约 19k 顶点，含真实面部/手部）
  - 宏观参数：男性 / 约 30 岁 / 精壮 / 较高
  - MakeHuman 真实皮肤 PBR 贴图（漫反射 + 法线 + 粗糙度）
  - 眼睛 / 眉毛 / 睫毛 / 牙齿 / 头发
  - MakeHuman 系统服装（工装/休闲）与鞋子
  - game_engine 骨架（53 骨，含权重）
运行：
  set BLENDER_USER_RESOURCES=rts-game/build-temp/mpfb-resources
  blender -b -t 4 --python tools/blender/generate_human_mpfb.py
"""
import bpy
import os
import sys
import traceback
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ASSETS = os.path.join(ROOT, 'build-temp', 'makehuman_assets')
OUT = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models', 'human')
OUT_BLEND = os.path.join(OUT, 'soldier_human.blend')
os.makedirs(OUT, exist_ok=True)


def log(*a):
    print('[HUMAN]', *a)


def setup_mpfb():
    import addon_utils
    mods = [m.__name__ for m in addon_utils.modules() if 'mpfb' in m.__name__.lower()]
    if not mods:
        raise RuntimeError('MPFB extension not found; set BLENDER_USER_RESOURCES')
    for m in mods:
        addon_utils.enable(m, default_set=True, persistent=True)
    for k in [k for k in bpy.context.preferences.addons.keys() if 'mpfb' in k.lower()]:
        bpy.context.preferences.addons[k].preferences.mh_user_data = ASSETS
    log('MPFB ready, assets:', ASSETS)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_mpfb()

    # 1) 创建人体（operator 流程，默认保留 helper/joint cubes，骨架才能正确拟合）
    bpy.ops.mpfb.create_human()
    mesh = bpy.context.object
    log('mesh', mesh.name, 'dims', tuple(round(x, 2) for x in mesh.dimensions))

    # 2) 应用宏观身材参数（男 / 成年 / 精壮 / 较高）
    macro = {
        'gender': 1.0, 'age': 0.55, 'muscle': 0.62, 'weight': 0.45,
        'proportions': 0.5, 'height': 0.55, 'cupsize': 0.5, 'firmness': 0.5,
    }
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    from bl_ext.user_default.mpfb.entities.objectproperties import HumanObjectProperties
    try:
        defaults = TargetService.get_default_macro_info_dict()
        for k, v in macro.items():
            HumanObjectProperties.set_value(k, v, entity_reference=mesh)
        # 种族：偏白人
        for race, val in {'asian': 0.15, 'caucasian': 0.75, 'african': 0.10}.items():
            HumanObjectProperties.set_value(race, val, entity_reference=mesh)
        log('macro applied')
    except Exception as exc:
        log('macro failed (continue):', exc)

    # 3) 加 game_engine 骨架（含权重）
    bpy.ops.object.select_all(action='DESELECT')
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = mesh
    bpy.context.scene.MPFB_ADR_standard_rig = 'game_engine'
    bpy.context.scene.MPFB_ADR_import_weights = True
    bpy.ops.mpfb.add_standard_rig()
    rig = bpy.context.object
    log('rig', rig.name, 'bones', len(rig.data.bones))
    for bn in ('pelvis', 'head', 'thigh_l', 'foot_l', 'upperarm_l'):
        b = rig.data.bones.get(bn)
        if b:
            log(' bone', bn, tuple(round(x, 3) for x in b.head_local))

    # 4) 皮肤
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    skin = os.path.join(ASSETS, 'skins', 'young_caucasian_male', 'young_caucasian_male.mhmat')
    if os.path.isfile(skin):
        try:
            HumanService.set_character_skin(skin, mesh, bodyproxy=None, skin_type='MAKESKIN')
            log('skin applied')
        except Exception as exc:
            log('skin failed:', exc)

    # 5) 眼睛 / 眉毛 / 睫毛 / 牙齿 / 头发
    body_parts = [
        ('eyes', os.path.join(ASSETS, 'eyes', 'high-poly', 'high-poly.mhclo'), 'Eyes'),
        ('eyebrows', os.path.join(ASSETS, 'eyebrows', 'eyebrow001', 'eyebrow001.mhclo'), 'Eyebrows'),
        ('eyelashes', os.path.join(ASSETS, 'eyelashes', 'eyelashes01', 'eyelashes01.mhclo'), 'Eyelashes'),
        ('teeth', os.path.join(ASSETS, 'teeth', 'teeth_base', 'teeth_base.mhclo'), 'Teeth'),
        ('hair', os.path.join(ASSETS, 'hair', 'short02', 'short02.mhclo'), 'Hair'),
    ]
    for tag, path, atype in body_parts:
        if not os.path.isfile(path):
            log('MISSING', tag, path)
            continue
        try:
            obj = HumanService.add_mhclo_asset(path, mesh, asset_type=atype,
                                               subdiv_levels=0, material_type='MAKESKIN')
            log('added', tag, '->', obj.name if obj else None)
        except Exception as exc:
            log('FAILED', tag, exc)

    # 6) 服装 + 鞋（工装更接近军事训练服）
    for tag, rel in [('clothes', os.path.join('male_worksuit01', 'male_worksuit01.mhclo')),
                     ('shoes', os.path.join('shoes06', 'shoes06.mhclo'))]:
        path = os.path.join(ASSETS, 'clothes', rel)
        if not os.path.isfile(path):
            log('MISSING', tag, path)
            continue
        try:
            obj = HumanService.add_mhclo_asset(path, mesh, asset_type='Clothes',
                                               subdiv_levels=0, material_type='MAKESKIN')
            log('added', tag, '->', obj.name if obj else None)
        except Exception as exc:
            log('FAILED', tag, exc)

    # 7) 统计
    total_verts = total_faces = 0
    for o in bpy.data.objects:
        if o.type == 'MESH':
            total_verts += len(o.data.vertices)
            total_faces += len(o.data.polygons)
    log('TOTAL verts', total_verts, 'faces', total_faces)

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    log('saved', OUT_BLEND)
    log('DONE')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)