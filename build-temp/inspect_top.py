import bpy, sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
rig = bpy.data.objects.get('Human.rig')
body = bpy.data.objects.get('Human')
ws = bpy.data.objects.get('Human.male_worksuit01')
mw = ws.matrix_world
def top(xa, xb, ya, yb, objs):
    best = -9
    for o in objs:
        m = o.matrix_world
        for v in o.data.vertices:
            p = m @ v.co
            if xa <= p.x <= xb and ya <= p.y <= yb and p.z > best and p.z < 1.48:
                best = p.z
    return best
for xa, xb in ((0.06, 0.12), (-0.12, -0.06), (0.0, 0.05), (0.13, 0.19)):
    print('TOPZ x[%.2f..%.2f] body %.3f worksuit %.3f' % (xa, xb, top(xa, xb, -0.10, 0.06, [body]), top(xa, xb, -0.10, 0.06, [ws])))
# tops by y band at x=0.088
for ya, yb in ((-0.16,-0.10), (-0.10,-0.05), (-0.05,0.0), (0.0,0.05), (0.05,0.10)):
    print('TOPZ x[0.06..0.12] y[%.2f..%.2f] body %.3f worksuit %.3f' % (ya, yb, top(0.06,0.12,ya,yb,[body]), top(0.06,0.12,ya,yb,[ws])))
# neck cross sections from worksuit+body, z slices, for |x|<0.1
for z in (1.43, 1.45, 1.47, 1.49, 1.51):
    pts = []
    for o in (body, ws):
        m = o.matrix_world
        for v in o.data.vertices:
            p = m @ v.co
            if abs(p.z - z) < 0.008 and abs(p.x) < 0.11:
                pts.append(p)
    if pts:
        print('NECK z=%.2f n=%d x[%.3f..%.3f] y[%.3f..%.3f]' % (z, len(pts), min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts)))
