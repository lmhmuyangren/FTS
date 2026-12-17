import bpy, os, sys
from mathutils import Vector
print('BLENDER', bpy.app.version_string)
print('OBJECTS:')
for ob in bpy.data.objects:
    par = ob.parent.name if ob.parent else None
    mats = [s.material.name if s.material else None for s in ob.material_slots] if hasattr(ob,'material_slots') else []
    extra = ''
    if ob.type == 'MESH':
        tris = sum(len(p.vertices)-2 for p in ob.data.polygons)
        extra = f'tris={tris} verts={len(ob.data.vertices)} uv={len(ob.data.uv_layers)} vg={len(ob.vertex_groups)} mods={[m.type for m in ob.modifiers]}'
    print(f'  {ob.type:8} {ob.name:26} par={par} hide={ob.hide_get()} hide_render={ob.hide_render} {extra} mats={mats}')
rig = bpy.data.objects.get('Human.rig')
print('RIG', rig, 'loc', tuple(round(v,3) for v in rig.location), 'scale', tuple(rig.scale))
if rig:
    for b in rig.data.bones:
        h = rig.matrix_world @ b.head_local
        t = rig.matrix_world @ b.tail_local
        print(f'  bone {b.name:18} head=({h.x:.3f},{h.y:.3f},{h.z:.3f}) tail=({t.x:.3f},{t.y:.3f},{t.z:.3f}) parent={b.parent.name if b.parent else None}')
# body bbox from evaluated mesh
deps = bpy.context.evaluated_depsgraph_get()
for name in ('Human','Human.male_worksuit01','Human.shoes06','Human.short02'):
    ob = bpy.data.objects.get(name)
    if not ob: continue
    ev = ob.evaluated_get(deps); me = ev.to_mesh()
    xs=[(ev.matrix_world @ v.co) for v in me.vertices]
    mn=Vector((min(p.x for p in xs),min(p.y for p in xs),min(p.z for p in xs)))
    mx=Vector((max(p.x for p in xs),max(p.y for p in xs),max(p.z for p in xs)))
    print('BBOX', name, [round(v,3) for v in mn], [round(v,3) for v in mx])
    ev.to_mesh_clear()
print('actions', len(bpy.data.actions), sorted(a.name for a in bpy.data.actions)[:20])
print('images', [(i.name, tuple(i.size), i.packed_file is not None, i.filepath[:60]) for i in bpy.data.images][:30])
