import bpy, sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
for oname in ('Human','Human.male_worksuit01'):
    o = bpy.data.objects.get(oname)
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    print('OBJ', oname)
    for z in (1.36,1.38,1.40,1.41,1.42,1.43,1.44,1.45,1.46,1.47,1.48):
        sl = [p for p in pts if abs(p.z-z) < 0.005 and abs(p.x) < 0.10]
        if sl:
            print('  z=%.2f n=%3d x[%.3f..%.3f] y[%.3f..%.3f]' % (z, len(sl), min(p.x for p in sl), max(p.x for p in sl), min(p.y for p in sl), max(p.y for p in sl)))
