"""Per-asset isolated review renders (Cycles CPU, background Blender 5.3).

Loads one asset per scene, frames its bounding box automatically and renders a set
of studio views so every generated model can be inspected on its own.

Single asset:
  blender -b -t 8 --python tools/blender/render_asset_preview.py -- ^
      --src asset-pipeline/models/SM_SupplyCrate.glb --name SM_SupplyCrate ^
      --views threeq,front,side,back

Batch (one Blender process, fresh scene per asset):
  blender -b -t 8 --python tools/blender/render_asset_preview.py -- ^
      --batch build-temp/review_manifest.json --out screenshots/asset_review

Outputs ``<out>/<name>_<view>.png``. Views: front, threeq, back, side, top, low,
lowback. LOD/collision helper meshes (``_LOD1/_LOD2/_LOD3/Collision/-col``) are
hidden automatically when the file also contains a matching LOD0 mesh.
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))

# direction = unit-ish vector from target towards the camera
VIEW_DIRS = {
    'front': (0.0, -1.0, 0.16),
    'threeq': (0.70, -1.0, 0.40),
    'back': (-0.34, 1.0, 0.36),
    'side': (1.0, -0.10, 0.16),
    'side_l': (-1.0, -0.10, 0.16),
    'top': (0.22, -0.55, 1.0),
    'low': (0.55, -1.0, 0.06),
    'lowback': (-0.55, 1.0, 0.20),
}


def parse_args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default='')
    ap.add_argument('--name', default='')
    ap.add_argument('--batch', default='')
    ap.add_argument('--out', default=os.path.join(ROOT, 'screenshots', 'asset_review'))
    ap.add_argument('--views', default='threeq,front,side,back')
    ap.add_argument('--res', default='800x600')
    ap.add_argument('--samples', type=int, default=28)
    ap.add_argument('--margin', type=float, default=0.86)
    ap.add_argument('--dirs', default='')
    ap.add_argument('--ground', default='1')
    ap.add_argument('--measles', default='')  # unused legacy guard
    return ap.parse_args(argv)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Drop cached node groups that can break glTF material import in live files.
    for ng in list(bpy.data.node_groups):
        if 'glTF' in ng.name:
            bpy.data.node_groups.remove(ng)


def import_asset(src):
    ext = os.path.splitext(src)[1].lower()
    if ext == '.glb' or ext == '.gltf':
        bpy.ops.import_scene.gltf(filepath=src)
    elif ext == '.fbx':
        bpy.ops.import_scene.fbx(filepath=src)
    elif ext == '.blend':
        bpy.ops.wm.open_mainfile(filepath=src)
    elif ext == '.obj':
        bpy.ops.wm.obj_import(filepath=src)
    else:
        raise SystemExit('unsupported source: ' + src)
    # Bone-shape helper meshes created by the glTF importer are not part of the asset.
    for ob in list(bpy.data.objects):
        if ob.type == 'MESH' and ob.parent is None and ob.name.startswith(('Icosphere', 'BoneShape')):
            bpy.data.objects.remove(ob, do_unlink=True)


def mesh_objects():
    out = []
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH':
            continue
        if ob.hide_render or ob.hide_get():
            continue
        # skip helper / collision shapes
        low = ob.name.lower()
        if 'collision' in low or low.endswith('-col') or low.startswith('ucx_'):
            continue
        out.append(ob)
    return out


def pick_primary(obs, name, include=None):
    """If the file contains LOD0 + LOD1/LOD2 meshes, keep only LOD0 (and its parts)."""
    lod_tags = ('_lod1', '_lod2', '_lod3', '_lod4')
    if include:
        inc = [s.lower() for s in include]
        cand = [o for o in obs if any(s in o.name.lower() or s in o.data.name.lower() for s in inc)]
        if cand:
            return cand
    if name:
        pref = name.lower()
        cand = [o for o in obs if o.name.lower().startswith(pref) or o.data.name.lower().startswith(pref)]
        if cand:
            obs = cand
    lod0 = [o for o in obs if '_lod0' in o.name.lower() or '_lod0' in o.data.name.lower()]
    if lod0:
        keep = []
        for o in obs:
            low = o.name.lower()
            if any(t in low for t in lod_tags):
                continue
            keep.append(o)
        obs = keep
    # hide non-primary objects from render
    return obs


def world_bbox(obs):
    dg = bpy.context.evaluated_depsgraph_get()
    lo = Vector((1e18, 1e18, 1e18))
    hi = Vector((-1e18, -1e18, -1e18))
    for ob in obs:
        eo = ob.evaluated_get(dg)
        try:
            me = eo.to_mesh()
        except Exception:  # noqa: BLE001
            continue
        if me is None:
            continue
        mw = eo.matrix_world
        for v in me.vertices:
            p = mw @ v.co
            lo.x, lo.y, lo.z = min(lo.x, p.x), min(lo.y, p.y), min(lo.z, p.z)
            hi.x, hi.y, hi.z = max(hi.x, p.x), max(hi.y, p.y), max(hi.z, p.z)
        eo.to_mesh_clear()
    return lo, hi


def setup_stage(scene, center, radius, res, samples, ground_on):
    w, h = (int(v) for v in res.split('x'))
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.render.film_transparent = False
    try:
        scene.render.threads_mode = 'AUTO'
    except Exception:  # noqa: BLE001
        pass

    world = bpy.data.worlds.new('REVIEW_World')
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (0.075, 0.085, 0.10, 1)
    bg.inputs['Strength'].default_value = 0.65

    r = max(radius, 1e-4)

    def area(name, rel, energy_k, size_k, color):
        loc = center + Vector(rel) * r
        data = bpy.data.lights.new(name, 'AREA')
        dist = (loc - center).length
        data.energy = energy_k * dist * dist / 26.0
        data.shape = 'DISK'
        data.size = size_k * r
        data.color = color
        ob = bpy.data.objects.new(name, data)
        scene.collection.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = (center - loc).to_track_quat('-Z', 'Y').to_euler()
        return ob

    area('REVIEW_Key', (1.2, -1.5, 1.7), 640, 1.05, (1.0, 0.96, 0.90))
    area('REVIEW_Fill', (-1.6, -1.1, 0.9), 240, 1.5, (0.80, 0.88, 1.0))
    area('REVIEW_Rim', (0.3, 1.5, 1.4), 520, 1.0, (1.0, 0.93, 0.82))
    area('REVIEW_Back', (-1.2, 1.3, 0.7), 200, 1.2, (0.86, 0.90, 1.0))

    if ground_on:
        bpy.ops.mesh.primitive_plane_add(size=r * 40.0, location=(center.x, center.y, center.z - radius))
        ground = bpy.context.object
        ground.name = 'REVIEW_Ground'
        gm = bpy.data.materials.new('REVIEW_GroundMat')
        gm.use_nodes = True
        bsdf = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bsdf.inputs['Base Color'].default_value = (0.17, 0.18, 0.19, 1)
        bsdf.inputs['Roughness'].default_value = 0.92
        ground.data.materials.append(gm)

    cam_data = bpy.data.cameras.new('REVIEW_Camera')
    cam_data.lens = 55.0
    cam_data.sensor_width = 36.0
    cam = bpy.data.objects.new('REVIEW_Camera', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def aim(cam, eye, target):
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()


def corners_of(lo, hi):
    return [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]


def fit_distance(scene, cam, target, points, ndc=0.86):
    from bpy_extras.object_utils import world_to_camera_view
    d = 1.0
    last_ok = 1.0
    for _ in range(26):
        aim(cam, target + Vector((0, -d, 0)), target)
        worst = 0.0
        for p in points:
            co = world_to_camera_view(scene, cam, p)
            worst = max(worst, abs(co.x - 0.5) * 2.0, abs(co.y - 0.5) * 2.0)
        if worst <= ndc:
            last_ok = d
            break
        d *= 1.45
    return last_ok


def render_entry(entry, defaults):
    name = entry['name']
    src = entry['src']
    if not os.path.isabs(src):
        src = os.path.join(ROOT, src)
    reset_scene()
    if not os.path.isfile(src):
        print('MISSING_SOURCE', name, src)
        return
    import_asset(src)
    scene = bpy.context.scene
    obs = mesh_objects()
    obs = pick_primary(obs, entry.get('prefix', defaults.get('prefix', '')), entry.get('include'))
    if not obs:
        print('NO_MESH', name, src)
        return
    keep = set(o.name for o in obs)
    for ob in scene.objects:
        if ob.type == 'MESH' and ob.name not in keep:
            ob.hide_render = True
    lo, hi = world_bbox(obs)
    center = (lo + hi) * 0.5
    radius = (hi - lo).length * 0.5
    ground_z = lo.z
    # Radius used for light placement: covered mesh radius.
    res = entry.get('res', defaults.get('res', '800x600'))
    samples = int(entry.get('samples', defaults.get('samples', 28)))
    ground_on = str(entry.get('ground', defaults.get('ground', '1'))) not in ('0', 'false', 'False')
    cam = setup_stage(scene, center, radius, res, samples, ground_on)
    # Re-center ground on true bottom
    g = bpy.data.objects.get('REVIEW_Ground')
    if g is not None:
        g.location.z = ground_z
    pts = corners_of(lo, hi)
    target = center
    if entry.get('target'):
        tx, ty, tz = entry['target']
        target = Vector((center.x + tx * radius, center.y + ty * radius, center.z + tz * radius))
    views = [v.strip() for v in entry.get('views', defaults.get('views', 'threeq,front')).split(',') if v.strip()]
    dirs = dict(VIEW_DIRS)
    if defaults.get('dirs'):
        dirs.update(json.loads(defaults['dirs']))
    if entry.get('dirs'):
        dirs.update(entry['dirs'])
    out_dir = entry.get('out', defaults.get('out'))
    if not os.path.isabs(out_dir):
        out_dir = os.path.join(ROOT, out_dir)
    os.makedirs(out_dir, exist_ok=True)
    lens = float(entry.get('lens', defaults.get('lens', 55.0)))
    cam.data.lens = lens
    ndc = float(entry.get('margin', defaults.get('margin', 0.86)))
    for v in views:
        dvec = Vector(dirs[v])
        # First fit along the front direction to get a starting distance scale.
        base_d = fit_distance(scene, cam, target, pts, ndc)
        # Then move along the requested view direction, keeping the fit distance.
        eye = target + dvec.normalized() * base_d
        aim(cam, eye, target)
        from bpy_extras.object_utils import world_to_camera_view
        # Adjust distance for this direction (binary refine by scaling)
        scale = 1.0
        for _ in range(14):
            worst = 0.0
            for p in pts:
                co = world_to_camera_view(scene, cam, p)
                worst = max(worst, abs(co.x - 0.5) * 2.0, abs(co.y - 0.5) * 2.0)
            if worst <= ndc + 0.015:
                break
            scale *= max(1.03, min(1.3, worst / ndc + 0.01))
            aim(cam, target + dvec.normalized() * base_d * scale, target)
        path = os.path.join(out_dir, '%s_%s.png' % (name, v))
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print('RENDERED', os.path.relpath(path, ROOT).replace('\\', '/'), os.path.getsize(path))


def main():
    args = parse_args()
    defaults = {
        'out': args.out, 'res': args.res, 'samples': args.samples, 'views': args.views,
        'margin': args.margin, 'ground': args.ground, 'dirs': args.dirs,
    }
    entries = []
    if args.batch:
        path = args.batch if os.path.isabs(args.batch) else os.path.join(ROOT, args.batch)
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, dict):
            defaults.update({k: v for k, v in data.get('defaults', {}).items()})
            entries = data.get('assets', [])
        else:
            entries = data
    elif args.src:
        entries = [{'name': args.name or os.path.splitext(os.path.basename(args.src))[0], 'src': args.src}]
    else:
        raise SystemExit('give --src or --batch')
    for e in entries:
        try:
            render_entry(e, defaults)
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print('FAILED', e.get('name'), exc)
    print('DONE', len(entries))


if __name__ == '__main__':
    main()
