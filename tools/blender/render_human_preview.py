"""Render character preview sheets (Cycles CPU, background Blender 5.3).

Accepts either a .blend or a .glb source, so it can render both work-in-progress
blends and the final exported game GLBs:

  blender -b -t 6 --python tools/blender/render_human_preview.py -- ^
      --src src/renderer/assets/models/soldier.glb ^
      --out screenshots/final_human --prefix soldier ^
      [--views front,threeq,side,back,head] [--res 900x1200] [--pose idle]

Views: front / threeq / side / back / head (head close-up).
``--pose <clip>`` evaluates the armature at frame 12 of that action first.
"""
import argparse
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))

VIEWS = {
    'front': ((0.0, -4.3, 1.15), (0.0, 0.0, 0.90), 52.0),
    'threeq': ((2.45, -3.55, 1.45), (0.0, 0.0, 0.92), 52.0),
    'side': ((4.3, -0.25, 1.10), (0.0, 0.0, 0.92), 52.0),
    'back': ((-1.75, 3.95, 1.50), (0.0, 0.0, 0.94), 52.0),
    'head': ((0.42, -1.25, 1.63), (0.0, -0.04, 1.53), 72.0),
    'headq': ((-0.78, -1.05, 1.68), (0.0, -0.04, 1.52), 70.0),
}


def parse():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--out', default=os.path.join(ROOT, 'screenshots', 'final_human'))
    ap.add_argument('--prefix', default='soldier')
    ap.add_argument('--views', default='front,threeq,side,back,head')
    ap.add_argument('--res', default='900x1200')
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--pose', default='')
    ap.add_argument('--frame', type=int, default=12)
    return ap.parse_args(argv)


def load_source(src):
    ext = os.path.splitext(src)[1].lower()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # The MCP addon auto-registers from user prefs; ignore its timers in background.
    if ext == '.blend':
        bpy.ops.wm.open_mainfile(filepath=src)
        for ob in list(bpy.data.objects):
            if ob.type in {'CAMERA', 'LIGHT'} or ob.name.startswith(('PREVIEW_', 'VIEWER_', 'RENDER_')):
                bpy.data.objects.remove(ob, do_unlink=True)
    elif ext == '.glb':
        bpy.ops.import_scene.gltf(filepath=src)
    else:
        raise SystemExit('unsupported source: ' + src)
    # Helper shapes created by the glTF importer for bone display are not part of the model.
    for ob in list(bpy.data.objects):
        if ob.type == 'MESH' and ob.parent is None and ob.name.startswith(('Icosphere', '棱角球', 'BoneShape')):
            bpy.data.objects.remove(ob, do_unlink=True)


def setup_stage(scene, samples):
    bpy.ops.mesh.primitive_plane_add(size=24, location=(0, 0, 0))
    ground = bpy.context.object
    ground.name = 'PREVIEW_Ground'
    gm = bpy.data.materials.new('PREVIEW_GroundMat')
    gm.use_nodes = True
    bsdf = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (0.16, 0.17, 0.18, 1)
    bsdf.inputs['Roughness'].default_value = 0.9
    ground.data.materials.append(gm)

    def area(name, loc, energy, size, color):
        data = bpy.data.lights.new(name, 'AREA')
        data.energy = energy
        data.shape = 'DISK'
        data.size = size
        data.color = color
        ob = bpy.data.objects.new(name, data)
        scene.collection.objects.link(ob)
        ob.location = loc
        target = Vector((0, 0, 1.05))
        ob.rotation_euler = (target - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

    area('PREVIEW_Key', (2.8, -3.4, 3.6), 640, 2.4, (1.0, 0.96, 0.90))
    area('PREVIEW_Fill', (-3.0, -2.2, 2.3), 240, 3.2, (0.80, 0.88, 1.0))
    area('PREVIEW_Rim', (0.4, 3.2, 3.0), 520, 2.2, (1.0, 0.93, 0.82))
    area('PREVIEW_Back', (-2.4, 2.6, 2.0), 200, 2.6, (0.86, 0.9, 1.0))

    world = scene.world or bpy.data.worlds.new('World')
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (0.055, 0.065, 0.08, 1)
    bg.inputs['Strength'].default_value = 0.55

    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    w, h = (int(v) for v in RES.split('x'))
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.render.film_transparent = False

    cam_data = bpy.data.cameras.new('PREVIEW_Camera')
    cam = bpy.data.objects.new('PREVIEW_Camera', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    target = bpy.data.objects.new('PREVIEW_Target', None)
    scene.collection.objects.link(target)
    con = cam.constraints.new('TRACK_TO')
    con.target = target
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'
    return cam, target


def clear_pose():
    """Drop importer-active animation and restore the bind/rest pose."""
    for arm in [o for o in bpy.data.objects if o.type == 'ARMATURE']:
        if arm.animation_data is not None:
            arm.animation_data_clear()
        for pb in arm.pose.bones:
            pb.matrix_basis.identity()
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()


def apply_pose(clip, frame):
    arm = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)
    if not arm or not clip:
        return
    act = bpy.data.actions.get(clip)
    if act is None:
        # glTF importer may prefix actions with the object name.
        act = next((a for a in bpy.data.actions if a.name.endswith(clip) or clip in a.name), None)
    if act is None:
        print('POSE_MISSING', clip, [a.name for a in bpy.data.actions][:6])
        return
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = act
    try:
        slot = getattr(arm.animation_data, 'action_slot', None)
        if slot is None and getattr(act, 'slots', None):
            arm.animation_data.action_slot = act.slots[0]
    except Exception as exc:  # noqa: BLE001
        print('POSE_SLOT_WARN', exc)
    bpy.context.scene.frame_set(frame)
    print('POSE', clip, 'frame', frame, 'action', act.name)
    bpy.context.view_layer.update()


if __name__ == '__main__':
    ARGS = parse()
    RES = ARGS.res
    SRC = ARGS.src if os.path.isabs(ARGS.src) else os.path.join(ROOT, ARGS.src)
    OUT = ARGS.out if os.path.isabs(ARGS.out) else os.path.join(ROOT, ARGS.out)
    os.makedirs(OUT, exist_ok=True)
    load_source(SRC)
    scene = bpy.context.scene
    cam, target = setup_stage(scene, ARGS.samples)
    if ARGS.pose and ARGS.pose != 'rest':
        apply_pose(ARGS.pose, ARGS.frame)
    else:
        clear_pose()
    for view in [v.strip() for v in ARGS.views.split(',') if v.strip()]:
        loc, tgt, lens = VIEWS[view]
        cam.location = Vector(loc)
        target.location = Vector(tgt)
        cam.data.lens = lens
        bpy.context.view_layer.update()
        path = os.path.join(OUT, '%s_%s.png' % (ARGS.prefix, view))
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print('RENDERED', path, os.path.getsize(path))
    print('DONE')
