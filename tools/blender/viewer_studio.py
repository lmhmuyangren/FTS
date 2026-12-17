"""Persistent Blender viewer studio for the asset pipeline.

Keeps the model visible in the open Blender window between pipeline steps.
Call setup_viewer() after rebuilding a model; it never closes Blender.
"""
import os
import tempfile

import bpy
from mathutils import Vector

PROJECT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
TEMP = os.path.join(PROJECT, 'build-temp', 'blender-temp')
os.makedirs(TEMP, exist_ok=True)
tempfile.tempdir = TEMP
os.environ['TEMP'] = TEMP
os.environ['TMP'] = TEMP


def _move(obj, coll):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll.objects.link(obj)


def setup_viewer(target_name=None):
    scene = bpy.context.scene
    old = bpy.data.collections.get('VIEWER')
    if old:
        for obj in list(old.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(old)
    viewer = bpy.data.collections.new('VIEWER')
    scene.collection.children.link(viewer)

    bpy.ops.mesh.primitive_plane_add(size=16, location=(0, 0, 0))
    ground = bpy.context.object
    ground.name = 'VIEWER_Ground'
    _move(ground, viewer)
    gm = bpy.data.materials.get('VIEWER_GroundMat') or bpy.data.materials.new('VIEWER_GroundMat')
    gm.use_nodes = True
    bsdf = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (0.20, 0.21, 0.20, 1)
    bsdf.inputs['Roughness'].default_value = 0.95
    ground.data.materials.append(gm)

    target = Vector((0, 0, 0.45))
    bpy.ops.object.camera_add(location=(2.9, -3.6, 2.0))
    cam = bpy.context.object
    cam.name = 'VIEWER_Camera'
    _move(cam, viewer)
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 58
    scene.camera = cam

    def area(name, loc, energy, size, color):
        bpy.ops.object.light_add(type='AREA', location=loc)
        ob = bpy.context.object
        ob.name = name
        _move(ob, viewer)
        ob.data.energy = energy
        ob.data.shape = 'DISK'
        ob.data.size = size
        ob.data.color = color
        ob.rotation_euler = (target - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

    area('VIEWER_Key', (3.2, -2.8, 4.2), 700, 3.5, (1.0, 0.96, 0.88))
    area('VIEWER_Fill', (-3.4, -2.2, 2.4), 260, 4.0, (0.78, 0.86, 1.0))
    area('VIEWER_Rim', (0.0, 3.6, 3.0), 420, 3.0, (1.0, 0.92, 0.78))

    world = scene.world or bpy.data.worlds.new('World')
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (0.05, 0.06, 0.07, 1)
    bg.inputs['Strength'].default_value = 0.45

    try:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    except TypeError:
        scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'AgX'

    show = bpy.data.objects.get(target_name) if target_name else None
    screen = getattr(bpy.context, 'screen', None)
    if show and screen:
        bpy.ops.object.select_all(action='DESELECT')
        show.select_set(True)
        bpy.context.view_layer.objects.active = show
        for area_ in screen.areas:
            if area_.type == 'VIEW_3D':
                area_.spaces.active.shading.type = 'MATERIAL'
                for region in area_.regions:
                    if region.type == 'WINDOW':
                        try:
                            with bpy.context.temp_override(area=area_, region=region):
                                bpy.ops.view3d.view_selected(use_all_regions=False)
                        except Exception:
                            pass
    print('VIEWER_READY', target_name or '-')


def render_preview(path):
    scene = bpy.context.scene
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scene.render.filepath = path
    scene.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    print('RENDERED', path, os.path.getsize(path))
