import bpy, sys
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
body = bpy.data.objects.get('Human')
dg = bpy.context.evaluated_depsgraph_get()
bm = body.evaluated_get(dg).to_mesh()
mw = body.matrix_world
verts = [mw @ v.co for v in bm.vertices]
polys = [list(p.vertices) for p in bm.polygons]
bvh = BVHTree.FromPolygons(verts, polys)
for name in ('Human.eyebrow001','Human.eyelashes01','Human.high-poly','Human.short02'):
    o = bpy.data.objects.get(name)
    if not o: print('missing', name); continue
    eo = o.evaluated_get(dg); me = eo.to_mesh(); mwo = o.matrix_world
    ds = []
    for v in me.vertices:
        p = mwo @ v.co
        loc, nrm, idx, dist = bvh.find_nearest(p)
        d = (p - loc).dot(nrm) if loc is not None else 0.0
        ds.append((dist, d))
    ds.sort()
    outer = sum(1 for dist,d in ds if d > 0.0005)
    print(name, 'verts', len(ds), 'outside', outer, 'median_dist', round(ds[len(ds)//2][0],4), 'p10 signed', round(ds[len(ds)//10][1],4), 'p90 signed', round(ds[len(ds)*9//10][1],4), 'mods', [(m.type, m.name) for m in o.modifiers], 'vgroups', len(o.vertex_groups), 'parent', o.parent.name if o.parent else None)
