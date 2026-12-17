import bpy
deps = bpy.context.evaluated_depsgraph_get()
def band_report(name, step=0.06):
    ob = bpy.data.objects.get(name)
    me = ob.data
    print('===', name, 'verts', len(me.vertices), 'polys', len(me.polygons))
    zs = [v.co.z for v in me.vertices]
    zmin, zmax = min(zs), max(zs)
    z = zmin
    while z < zmax:
        pts = [v.co for v in me.vertices if z <= v.co.z < z + step]
        if pts:
            print(f'  z[{z:.2f},{z+step:.2f}) n={len(pts):5d} x[{min(p.x for p in pts):+.3f},{max(p.x for p in pts):+.3f}] y[{min(p.y for p in pts):+.3f},{max(p.y for p in pts):+.3f}]')
        z += step
band_report('Human', 0.05)
band_report('Human.male_worksuit01', 0.05)
band_report('Human.short02', 0.03)
# vertex groups on human: count verts by dominant group
ob = bpy.data.objects['Human']
gn = {g.index: g.name for g in ob.vertex_groups}
from collections import Counter
dom = Counter()
for v in ob.data.vertices:
    if v.groups:
        g = max(v.groups, key=lambda x: x.weight)
        dom[gn[g.group]] += 1
print('Human dominant groups (top 30):', dom.most_common(30))
ob2 = bpy.data.objects['Human.male_worksuit01']
gn2 = {g.index: g.name for g in ob2.vertex_groups}
print('worksuit groups:', [g.name for g in ob2.vertex_groups])
dom2 = Counter()
for v in ob2.data.vertices:
    if v.groups:
        g = max(v.groups, key=lambda x: x.weight)
        dom2[gn2[g.group]] += 1
print('worksuit dominant:', dom2.most_common(20))
# check hand verts count and forearm
for side in ('l','r'):
    for gname in (f'lowerarm_{side}', f'hand_{side}'):
        g = ob.vertex_groups.get(gname)
        if g:
            idx = g.index
            cnt = sum(1 for v in ob.data.vertices if any(x.group==idx and x.weight>0.5 for x in v.groups))
            print('body verts', gname, 'w>0.5:', cnt)
# UV layers and color attrs on body / worksuit
for n in ('Human','Human.male_worksuit01','Human.short02'):
    o = bpy.data.objects[n]
    print(n, 'uv', [u.name for u in o.data.uv_layers], 'col', [c.name for c in o.data.color_attributes], 'mat', [m.name for m in o.data.materials])
