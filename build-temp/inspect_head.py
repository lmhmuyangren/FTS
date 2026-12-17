import bpy, sys, math
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
body = bpy.data.objects.get('Human')
ws = bpy.data.objects.get('Human.male_worksuit01')
mw = body.matrix_world
pts = [mw @ v.co for v in body.data.vertices]
head = [p for p in pts if p.z > 1.28]
print('HEAD top z', round(max(p.z for p in pts),4), 'x', round(min(p.x for p in head),3), round(max(p.x for p in head),3), 'y', round(min(p.y for p in head),3), round(max(p.y for p in head),3))
for z in (1.38,1.40,1.42,1.44,1.46,1.48,1.50,1.52,1.54,1.56,1.58,1.60,1.62,1.64,1.66,1.68,1.70,1.72,1.74,1.76,1.78):
    sl = [p for p in pts if abs(p.z-z) < 0.006]
    if sl:
        # front (y min) at center |x|<0.04; back y max; width
        front = min(p.y for p in sl if abs(p.x)<0.05) if any(abs(p.x)<0.05 for p in sl) else 0
        back = max(p.y for p in sl)
        print('z=%.2f n=%3d x[%.3f..%.3f] y[%.3f..%.3f]' % (z, len(sl), min(p.x for p in sl), max(p.x for p in sl), front, back))
# ear: body vertices with |x| max in z 1.50..1.62
for z0,z1 in ((1.48,1.52),(1.52,1.56),(1.56,1.60),(1.60,1.64),(1.64,1.68)):
    sl = [p for p in pts if z0 <= p.z < z1]
    print('earband z[%.2f..%.2f] maxX %.3f at y %.3f z %.3f' % (z0,z1, max(p.x for p in sl), max(sl, key=lambda p:p.x).y, max(sl, key=lambda p:p.x).z))
# worksuit collar extents
wpts = [ws.matrix_world @ v.co for v in ws.data.vertices]
for z in (1.40,1.42,1.44,1.46,1.48):
    sl = [p for p in wpts if abs(p.z-z) < 0.008]
    if sl: print('WS z=%.2f n=%d x[%.3f..%.3f] y[%.3f..%.3f]' % (z, len(sl), min(p.x for p in sl), max(p.x for p in sl), min(p.y for p in sl), max(p.y for p in sl)))
