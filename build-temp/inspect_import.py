import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
before = set(o.name for o in bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=r"C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\rts-game\src\renderer\assets\models\soldier.glb")
new = [o for o in bpy.data.objects if o.name not in before]
roots = [o for o in new if o.parent is None]
print("NEWCOUNT", len(new), "ROOTS", [(o.name, o.type) for o in roots])
for o in new:
    if o.type == 'MESH' and not o.find_armature():
        print("NONSKIN_MESH", o.name, "hide_render", o.hide_render, "hide_viewport", o.hide_viewport, "hide_get", o.hide_get() if o.name in bpy.context.view_layer.objects else 'notinlayer', "dim", tuple(round(v,2) for v in o.dimensions), "verts", len(o.data.vertices), "cols", [c.name for c in o.users_collection])
for o in roots:
    print("ROOT", o.name, o.type, "loc", tuple(round(v,3) for v in o.location), "scale", tuple(round(v,3) for v in o.scale), "dim", tuple(round(v,2) for v in o.dimensions))
