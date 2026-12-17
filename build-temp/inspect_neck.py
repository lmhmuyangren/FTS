import bpy, sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
body = bpy.data.objects.get('Human')
mw = body.matrix_world
pts = [mw @ v.co for v in body.data.vertices]
for z in (1.40,1.41,1.42,1.43,1.44,1.45,1.46,1.47,1.48,1.49,1.50,1.51,1.52,1.53):
    sl = [p for p in pts if abs(p.z-z) < 0.006 and abs(p.x) < 0.08]
    neck = [p for p in sl if p.y > -0.085]
    face = [p for p in sl if p.y <= -0.085]
    ns = ('neck x[%.3f..%.3f] y[%.3f..%.3f]' % (min(p.x for p in neck), max(p.x for p in neck), min(p.y for p in neck), max(p.y for p in neck))) if neck else 'neck -'
    fs = ('face x[%.3f..%.3f] y[%.3f..%.3f]' % (min(p.x for p in face), max(p.x for p in face), min(p.y for p in face), max(p.y for p in face))) if face else 'face -'
    print('z=%.2f | %s | %s' % (z, ns, fs))
