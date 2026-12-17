"""
把 UAL1.blend 的人形动捕动作重定向到 MPFB 真人模型（game_engine 骨架），导出带动画的 GLB。

方法（标准世界空间增量重定向）：
  delta_world(bone) = ual_pose_world_rot @ ual_rest_world_rot^-1
  mp_target_world_rot(bone) = delta_world @ mp_rest_world_rot
  逐帧按父->子顺序直接设置 pose_bone.matrix（Blender 自动换算 basis），
  位置用父级 pose 传递的 rest 头位置，骨盆额外叠加 UAL 骨盆世界位移（按身高比例缩放）。
  walk/run/sprint/crouch_walk 是原地循环：减去骨盆水平位移的线性趋势（只保留起伏与摆动），
  避免游戏里角色一边被实体位移驱动、一边被动画带着漂移。
导入/重定向完成后把眉毛、睫毛投影贴合到皮肤表面（防止形变后被额头皮肤盖住看不见）。
导出前应用 MASK 修改器（去掉 MPFB 的 helper/关节方块），并清空 pose。
"""
import bpy
import os
import sys
import traceback
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
BLEND = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models', 'human', 'soldier_human.blend')
UAL = os.path.join(ROOT, 'build-temp', 'UAL1.blend')
OUTDIR = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models', 'human')
os.makedirs(OUTDIR, exist_ok=True)

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT_GLB = argv[0] if argv else os.path.join(OUTDIR, 'soldier_rigged.glb')
TARGET = argv[1:] if len(argv) > 1 else ['Idle_Loop', 'Walk_Loop', 'Jog_Fwd_Loop', 'Sprint_Loop',
    'Crouch_Idle_Loop', 'Crouch_Fwd_Loop', 'Pistol_Aim_Neutral', 'Pistol_Shoot',
    'Pistol_Reload', 'Hit_Chest', 'Death01', 'Interact']

MAP = {
    'pelvis': 'pelvis', 'spine_01': 'spine_01', 'spine_02': 'spine_02', 'spine_03': 'spine_03',
    'neck_01': 'neck_01', 'head': 'head',
    'clavicle_l': 'clavicle_l', 'upperarm_l': 'upperarm_l', 'lowerarm_l': 'lowerarm_l', 'hand_l': 'hand_l',
    'clavicle_r': 'clavicle_r', 'upperarm_r': 'upperarm_r', 'lowerarm_r': 'lowerarm_r', 'hand_r': 'hand_r',
    'thigh_l': 'thigh_l', 'calf_l': 'calf_l', 'foot_l': 'foot_l', 'ball_l': 'ball_l',
    'thigh_r': 'thigh_r', 'calf_r': 'calf_r', 'foot_r': 'foot_r', 'ball_r': 'ball_r',
    'index_01_l': 'index_01_l', 'index_02_l': 'index_02_l', 'index_03_l': 'index_03_l',
    'middle_01_l': 'middle_01_l', 'middle_02_l': 'middle_02_l', 'middle_03_l': 'middle_03_l',
    'pinky_01_l': 'pinky_01_l', 'pinky_02_l': 'pinky_02_l', 'pinky_03_l': 'pinky_03_l',
    'ring_01_l': 'ring_01_l', 'ring_02_l': 'ring_02_l', 'ring_03_l': 'ring_03_l',
    'thumb_01_l': 'thumb_01_l', 'thumb_02_l': 'thumb_02_l', 'thumb_03_l': 'thumb_03_l',
    'index_01_r': 'index_01_r', 'index_02_r': 'index_02_r', 'index_03_r': 'index_03_r',
    'middle_01_r': 'middle_01_r', 'middle_02_r': 'middle_02_r', 'middle_03_r': 'middle_03_r',
    'pinky_01_r': 'pinky_01_r', 'pinky_02_r': 'pinky_02_r', 'pinky_03_r': 'pinky_03_r',
    'ring_01_r': 'ring_01_r', 'ring_02_r': 'ring_02_r', 'ring_03_r': 'ring_03_r',
    'thumb_01_r': 'thumb_01_r', 'thumb_02_r': 'thumb_02_r', 'thumb_03_r': 'thumb_03_r',
}
CLIP_RENAME = {
    'Idle_Loop': 'idle', 'Walk_Loop': 'walk', 'Jog_Fwd_Loop': 'run', 'Sprint_Loop': 'sprint',
    'Crouch_Idle_Loop': 'crouch_idle', 'Crouch_Fwd_Loop': 'crouch_walk',
    'Pistol_Aim_Neutral': 'aim', 'Pistol_Shoot': 'shoot', 'Pistol_Reload': 'reload',
    'Hit_Chest': 'hit', 'Death01': 'die', 'Interact': 'interact',
}


def log(*a):
    print('[RETARGET]', *a)


INPLACE_CLIPS = {'walk', 'run', 'sprint', 'crouch_walk'}


def fit_face_attachments(body):
    """Project eyebrows / eyelashes onto the skin surface.

    After macro morphs + shape-key removal the eyebrow strips can end up a few mm
    below the forehead and disappear.  Each vertex is snapped to the nearest body
    surface point and lifted along the surface normal so the brows always show.
    """
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    em = body.evaluated_get(dg)
    me = em.to_mesh()
    mw = em.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    polys = [list(p.vertices) for p in me.polygons]
    em.to_mesh_clear()
    bvh = BVHTree.FromPolygons(verts, polys)
    for name, offset in (('Human.eyebrow001', 0.0018), ('Human.eyelashes01', 0.0012)):
        ob = bpy.data.objects.get(name)
        if ob is None or ob.type != 'MESH':
            continue
        inv = ob.matrix_world.inverted()
        moved = 0
        for v in ob.data.vertices:
            p = ob.matrix_world @ v.co
            loc, nrm, _idx, _dist = bvh.find_nearest(p)
            if loc is None or (p - loc).length > 0.04:
                continue
            v.co = inv @ (loc + nrm * offset)
            moved += 1
        ob.data.update()
        log('face-fit', name, 'verts projected', moved)


def apply_mask_modifiers(obj):
    """应用 MASK 修改器（去掉 helper/关节方块几何），保留 ARMATURE。

    网格带 shape keys 时无法直接应用修改器，先移除 shape keys
    （MPFB 的形变主要靠顶点组与 mask；glTF 也不需要 morph targets）。
    """
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if obj.data.shape_keys:
        try:
            bpy.ops.object.shape_key_remove(all=True)
        except Exception as exc:
            log('shape key remove failed', obj.name, exc)
    for mod in list(obj.modifiers):
        if mod.type == 'MASK':
            # 只应用「隐藏 helper 几何」的 mask；「Delete.*」是为旧衣服挖洞的 mask，
            # 现在衣服换了材质/结构，挖洞会露出反面白斑，因此跳过（改为整体保留身体）。
            if mod.name.lower().startswith('hide'):
                try:
                    bpy.ops.object.modifier_apply(modifier=mod.name)
                except Exception as exc:
                    log('apply mask failed', obj.name, mod.name, exc)
            else:
                obj.modifiers.remove(mod)


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    rig = bpy.data.objects.get('Human.rig')
    if rig is None:
        raise RuntimeError('MPFB rig not found')
    if rig.animation_data is None:
        rig.animation_data_create()

    # rest（armature 空间，两骨架矩阵均为单位，便于直接使用）
    mp_rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    mp_rest_rot = {n: m.to_quaternion() for n, m in mp_rest.items()}
    mp_parent = {b.name: (b.parent.name if b.parent else None) for b in rig.data.bones}
    order = []

    def visit(n):
        if n in order:
            return
        p = mp_parent[n]
        if p:
            visit(p)
        order.append(n)

    for b in rig.data.bones:
        visit(b.name)
    # 只保留映射骨及其祖先
    needed = set(MAP.values())
    changed = True
    while changed:
        changed = False
        for n in list(needed):
            p = mp_parent[n]
            if p and p not in needed:
                needed.add(p)
                changed = True
    order = [n for n in order if n in needed]

    # 追加 UAL
    with bpy.data.libraries.load(UAL, link=False) as (src, dst):
        dst.actions = [n for n in src.actions if n in TARGET]
        dst.objects = ['Armature']
    ual_actions = {a.name: a for a in dst.actions if a is not None}
    ual_arm = dst.objects[0]
    if ual_arm is None:
        raise RuntimeError('UAL armature not loaded')
    bpy.context.scene.collection.objects.link(ual_arm)
    if ual_arm.animation_data is None:
        ual_arm.animation_data_create()
    ual_rest = {b.name: b.matrix_local.copy() for b in ual_arm.data.bones}
    ual_rest_rot = {n: m.to_quaternion() for n, m in ual_rest.items()}
    ual_rest_pos = {n: m.translation.copy() for n, m in ual_rest.items()}
    k = mp_rest['pelvis'].translation.z / max(1e-6, ual_rest_pos['pelvis'].z)
    log('k', round(k, 4), 'actions', list(ual_actions.keys()))

    mp2ual = {v: k2 for k2, v in MAP.items()}
    scene = bpy.context.scene
    scene.render.fps = 30

    for act_name, ual_act in ual_actions.items():
        clip = CLIP_RENAME.get(act_name, act_name)
        ual_arm.animation_data.action = ual_act
        f0, f1 = int(round(ual_act.frame_range[0])), int(round(ual_act.frame_range[1]))
        if f1 <= f0:
            f1 = f0 + 1
        log('baking', act_name, '->', clip, f0, f1)
        new_act = bpy.data.actions.new(clip)
        new_act.use_fake_user = True
        rig.animation_data.action = new_act

        # 原地循环：先采样 UAL 骨盆位移，去掉前进方向的线性趋势（保留起步偏移与竖直起伏）。
        pel_fixed = {}
        if clip in INPLACE_CLIPS:
            raw = {}
            for frame in range(f0, f1 + 1):
                scene.frame_set(frame)
                bpy.context.view_layer.update()
                up = ual_arm.pose.bones.get('pelvis')
                if up is not None:
                    raw[frame] = (up.matrix.translation - ual_rest_pos['pelvis']) * k
            if raw:
                d0, d1 = raw[f0], raw[f1]
                drift = Vector((d1.x - d0.x, d1.y - d0.y, 0.0))
                for frame in range(f0, f1 + 1):
                    t = (frame - f0) / float(f1 - f0)
                    dd = raw[frame]
                    pel_fixed[frame] = Vector((dd.x - drift.x * t, dd.y - drift.y * t, dd.z))
                sway = max((pel_fixed[f] - pel_fixed[f0]).length for f in pel_fixed)
                log('in-place', clip, 'removed travel m', round(drift.length, 3),
                    'remaining sway m', round(sway, 4))

        for frame in range(f0, f1 + 1):
            scene.frame_set(frame)
            bpy.context.view_layer.update()

            # UAL 骨盆位移（armature 空间）；原地循环使用去掉前进趋势后的版本
            if frame in pel_fixed:
                d_pel = pel_fixed[frame]
            else:
                upel = ual_arm.pose.bones.get('pelvis')
                d_pel = (upel.matrix.translation - ual_rest_pos['pelvis']) * k if upel else Vector()

            for bn in order:
                pb = rig.pose.bones[bn]
                pb.rotation_mode = 'QUATERNION'
                par = mp_parent[bn]
                un = mp2ual.get(bn)

                # 方向匹配重定向：把 MPFB 骨骼 rest 朝向直接旋到 UAL 姿态朝向（最短弧）
                if un and ual_arm.pose.bones.get(un) is not None:
                    ual_pose_rot = ual_arm.pose.bones[un].matrix.to_quaternion()
                    ual_dir = ual_pose_rot @ Vector((0, 1, 0))
                    mp_dir = mp_rest_rot[bn] @ Vector((0, 1, 0))
                    q_align = mp_dir.rotation_difference(ual_dir)
                    target_rot = q_align @ mp_rest_rot[bn]
                else:
                    target_rot = mp_rest_rot[bn]

                # 头位置：父级 pose 传递
                if par is not None:
                    par_pose = rig.pose.bones[par].matrix
                    head = (par_pose @ mp_rest[par].inverted() @ mp_rest[bn]).translation
                else:
                    head = mp_rest[bn].translation.copy()
                if bn == 'pelvis':
                    head = head + d_pel

                M = Matrix.Translation(head) @ target_rot.to_matrix().to_4x4()
                pb.matrix = M
                bpy.context.view_layer.update()

            for bn in order:
                pb = rig.pose.bones[bn]
                pb.keyframe_insert(data_path='location', frame=frame)
                pb.keyframe_insert(data_path='rotation_quaternion', frame=frame)

        new_act.use_frame_range = True
        new_act.frame_start, new_act.frame_end = f0, f1
        rig.animation_data.action = None
        n_fc = 0
        for layer in getattr(new_act, 'layers', []):
            for strip in layer.strips:
                for cb in getattr(strip, 'channelbags', []):
                    n_fc += len(cb.fcurves)
        log('baked', clip, 'fcurves', n_fc)

    # 清理 UAL 与辅助对象
    bpy.data.objects.remove(ual_arm, do_unlink=True)
    for o in list(bpy.data.objects):
        keep = (o.name == 'Human' or o.name == 'Human.rig' or o.name.startswith('Human.'))
        if not keep:
            bpy.data.objects.remove(o, do_unlink=True)

    # 应用 MASK 修改器（去掉 helper/关节方块），清空 pose
    for o in list(bpy.data.objects):
        if o.type == 'MESH':
            apply_mask_modifiers(o)
    for pb in rig.pose.bones:
        pb.matrix_basis.identity()
    bpy.context.view_layer.update()
    rig.animation_data.action = None
    body = bpy.data.objects.get('Human')
    if body is not None:
        fit_face_attachments(body)

    blend_out = os.path.join(OUTDIR, 'soldier_rigged.blend')
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    log('saved blend', blend_out)
    bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', use_selection=False,
                              export_animations=True, export_nla_strips=False, export_skins=True,
                              export_yup=True, export_apply=False)
    log('EXPORTED', OUT_GLB, os.path.getsize(OUT_GLB))
    log('DONE')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)