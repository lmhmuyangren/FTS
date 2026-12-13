import bpy, sys, os
out = sys.argv[sys.argv.index('--')+1]
src = os.path.join(out, 'soldier.glb')
for name, color in [('worker', (0.30,0.26,0.12,1)), ('hero', (0.12,0.25,0.38,1))]:
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=src)
    for m in bpy.data.materials:
        bsdf = m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
        if bsdf and ('Uniform' in m.name or 'Vest' in m.name):
            bsdf.inputs['Base Color'].default_value = color
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, name+'.glb'), export_format='GLB', export_animations=True, export_yup=True)
    print('VARIANT', name)
