import bpy, sys
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
rig = bpy.data.objects.get('Human.rig')
for bn in ('pelvis','spine_01','spine_02','spine_03','neck_01','head','clavicle_l','upperarm_l','lowerarm_l','hand_l','thigh_l','calf_l','foot_l','ball_l'):
    b = rig.data.bones.get(bn)
    if b: print('BONE %-12s head (%.3f, %.3f, %.3f) tail (%.3f, %.3f, %.3f)' % ((bn,) + tuple(b.head_local) + tuple(b.tail_local)))
body = bpy.data.objects.get('Human')
dg = bpy.context.evaluated_depsgraph_get()
mw = body.matrix_world
for z in (1.42,1.45,1.48,1.50,1.52,1.54,1.56,1.58,1.60,1.63,1.66,1.70):
    xs=[]; ys=[]
    for v in body.data.vertices:
        p = mw @ v.co
        if abs(p.z - z) < 0.012:
            xs.append(p.x); ys.append(p.y)
    if xs:
        print('BODY z=%.2f n=%3d x[%.3f..%.3f] y[%.3f..%.3f]' % (z, len(xs), min(xs), max(xs), min(ys), max(ys)))
for name in ('Human.male_worksuit01','Human.short02','Human.high-poly','Human.eyebrow001','Human.eyelashes01'):
    o = bpy.data.objects.get(name)
    if not o: continue
    ps = [o.matrix_world @ v.co for v in o.data.vertices]
    print('EXT %-22s x[%.3f..%.3f] y[%.3f..%.3f] z[%.3f..%.3f]' % (name, min(p.x for p in ps), max(p.x for p in ps), min(p.y for p in ps), max(p.y for p in ps), min(p.z for p in ps), max(p.z for p in ps)))
# body shoulder region extents
for z in (1.30, 1.34, 1.38, 1.42, 1.44, 1.46):
    xs=[(mw @ v.co).x for v in body.data.vertices if abs((mw @ v.co).z - z) < 0.012]
    ys=[(mw @ v.co).y for v in body.data.vertices if abs((mw @ v.co).z - z) < 0.012]
    if xs: print('SHOULDER z=%.2f x[%.3f..%.3f] y[%.3f..%.3f]' % (z, min(xs), max(xs), min(ys), max(ys)))
