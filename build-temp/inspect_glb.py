"""Inspect a GLB in Blender and print object/material/animation metadata."""
import bpy
import sys
import os
import json

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
path = os.path.abspath(argv[0])
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=path)
print('=== FILE', path, os.path.getsize(path))
for o in bpy.data.objects:
    if o.type == 'MESH':
        print('MESH', o.name, 'verts', len(o.data.vertices), 'polys', len(o.data.polygons),
              'mats', [m.name for m in o.data.materials], 'parent', o.parent.name if o.parent else None,
              'parent_type', o.parent_type, 'parent_bone', o.parent_bone,
              'loc', tuple(round(v, 3) for v in o.location),
              'dims', tuple(round(v, 3) for v in o.dimensions))
    elif o.type == 'ARMATURE':
        print('ARMATURE', o.name, 'bones', len(o.data.bones), [b.name for b in o.data.bones])
        if o.animation_data:
            print('  nla', [t.name for t in o.animation_data.nla_tracks], 'action', o.animation_data.action.name if o.animation_data.action else None)
print('ACTIONS', [(a.name, tuple(round(v, 2) for v in a.frame_range), len(a.fcurves)) for a in bpy.data.actions])
for m in bpy.data.materials:
    print('MAT', m.name, 'nodes', [(n.type, n.name) for n in m.node_tree.nodes] if m.use_nodes else None)
print('IMAGES', [(i.name, i.size[:], i.source) for i in bpy.data.images])
