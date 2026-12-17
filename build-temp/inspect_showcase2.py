import bpy

print('FILE', bpy.data.filepath)
print('SCENE_COLL children', [c.name for c in bpy.context.scene.collection.children], 'direct objs', len(bpy.context.scene.collection.objects))
for c in bpy.data.collections:
    kinds = {}
    for o in c.objects:
        kinds[o.type] = kinds.get(o.type, 0) + 1
    print('COLL', c.name, 'objs', len(c.objects), kinds, 'children', [ch.name for ch in c.children])

print('--- FONT objects')
for o in bpy.data.objects:
    if o.type != 'FONT':
        continue
    loc = o.matrix_world.translation
    print('FONT %-42s colls=%s loc=(%.2f, %.2f, %.2f) parent=%s body=%r' % (
        o.name, [c.name for c in o.users_collection], loc.x, loc.y, loc.z,
        o.parent.name if o.parent else None, o.data.body[:34]))

print('--- meshes in SHOWCASE_FX / Weapons')
for cname in ('SHOWCASE_Weapons', 'SHOWCASE_FX'):
    c = bpy.data.collections.get(cname)
    if not c:
        continue
    for o in c.objects:
        if o.type == 'MESH':
            loc = o.matrix_world.translation
            print('MESH %-18s %-28s loc=(%.2f, %.2f, %.2f) dims=(%.2f, %.2f, %.2f)' % (
                cname, o.name, loc.x, loc.y, loc.z, o.dimensions.x, o.dimensions.y, o.dimensions.z))

cam = bpy.context.scene.camera
if cam:
    print('CAM', cam.name, tuple(round(v, 2) for v in cam.location))
print('RES', bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y)
print('CAMERA_OBJS', [(o.name, tuple(round(v, 2) for v in o.location)) for o in bpy.data.objects if o.type == 'CAMERA'])
