"""Render evidence images for SM_SupplyCrate from the saved asset .blend.

Run headless with Blender 5.3 (does not touch the live showcase window):

  "D:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b ^
      asset-pipeline/blend/SM_SupplyCrate.blend ^
      --python tools/blender/render_supply_crate.py -- [hero] [front] [back] [lods]

Outputs to asset-pipeline/renders/:
  crate_final.png  - 3/4 hero shot of LOD0 with the baked PBR material
  crate_front.png  - low front close-up showing the stencil markings
  crate_back.png   - rear 3/4 view (hinges, handles)
  crate_lods.png   - LOD0 / LOD1 / LOD2 side by side with triangle counts
"""
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import viewer_studio  # noqa: E402

PROJECT = viewer_studio.PROJECT
RENDERS = os.path.join(PROJECT, 'asset-pipeline', 'renders')
NAME = 'SM_SupplyCrate'
LODS = [NAME + '_LOD0', NAME + '_LOD1', NAME + '_LOD2']
EXTRA = [NAME + '-col', NAME + '_High']

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
views = [a.lower() for a in args] or ['hero', 'front', 'back', 'lods']

scene = bpy.context.scene
viewer_studio.setup_viewer(None)

# Cycles CPU renders reliably in background mode (EEVEE needs a GPU window).
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'
scene.render.film_transparent = False

cam = scene.camera
target_empty = bpy.data.objects.new('VIEWER_Target', None)
scene.collection.objects.link(target_empty)
track = cam.constraints.new('TRACK_TO')
track.target = target_empty
track.track_axis = 'TRACK_NEGATIVE_Z'
track.up_axis = 'UP_Y'


def set_camera(loc, target, lens=55.0):
    cam.location = Vector(loc)
    target_empty.location = Vector(target)
    cam.data.lens = lens
    bpy.context.view_layer.update()


def set_visible(names):
    for ob in bpy.data.objects:
        if ob.type == 'MESH' and (ob.name.startswith(NAME) or ob.name in EXTRA):
            show = ob.name in names
            ob.hide_render = not show
            ob.hide_set(not show)


def render(path):
    os.makedirs(RENDERS, exist_ok=True)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('RENDERED', path, os.path.getsize(path))


def label(text, loc, size=0.085):
    curve = bpy.data.curves.new('LBL_' + text, 'FONT')
    curve.body = text
    curve.align_x = 'CENTER'
    curve.size = size
    ob = bpy.data.objects.new('LBL_' + text, curve)
    ob.location = Vector(loc)
    ob.rotation_euler = (1.5707963, 0.0, 0.0)
    mat = bpy.data.materials.get('VIEWER_LabelMat')
    if mat is None:
        mat = bpy.data.materials.new('VIEWER_LabelMat')
        mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bsdf.inputs['Base Color'].default_value = (0.92, 0.92, 0.90, 1)
        bsdf.inputs['Roughness'].default_value = 0.6
    curve.materials.append(mat)
    scene.collection.objects.link(ob)
    return ob


if 'hero' in views or 'final' in views:
    set_visible({LODS[0]})
    set_camera((2.55, -3.05, 1.85), (0.0, 0.0, 0.40), 58.0)
    render(os.path.join(RENDERS, 'crate_final.png'))

if 'front' in views:
    set_visible({LODS[0]})
    set_camera((0.42, -1.85, 0.92), (0.0, -0.15, 0.44), 62.0)
    render(os.path.join(RENDERS, 'crate_front.png'))

if 'back' in views:
    set_visible({LODS[0]})
    set_camera((-2.25, 2.75, 1.65), (0.0, 0.0, 0.40), 58.0)
    render(os.path.join(RENDERS, 'crate_back.png'))

if 'lods' in views:
    # Show the three exported LOD meshes side by side for visual comparison.
    spacing = 1.62
    labels = []
    for i, lod_name in enumerate(LODS):
        src = bpy.data.objects.get(lod_name)
        if src is None:
            continue
        dup = src.copy()
        dup.data = src.data.copy()
        dup.name = 'RENDER_' + lod_name
        dup.location.x = (i - 1) * spacing
        scene.collection.objects.link(dup)
        dup.hide_render = False
        dup.hide_set(False)
        tris = sum(len(p.vertices) - 2 for p in dup.data.polygons)
        labels.append(label(f'{lod_name.split("_")[-1]}  {tris} tris', (dup.location.x, -0.02, 1.02)))
    for lod_name in LODS:
        ob = bpy.data.objects.get(lod_name)
        if ob:
            ob.hide_render = True
    for extra in EXTRA:
        ob = bpy.data.objects.get(extra)
        if ob:
            ob.hide_render = True
    set_camera((0.0, -7.4, 2.55), (0.0, 0.0, 0.42), 62.0)
    render(os.path.join(RENDERS, 'crate_lods.png'))
    for ob in labels:
        bpy.data.objects.remove(ob, do_unlink=True)
    for ob in [o for o in bpy.data.objects if o.name.startswith('RENDER_')]:
        bpy.data.objects.remove(ob, do_unlink=True)

print('DONE')
