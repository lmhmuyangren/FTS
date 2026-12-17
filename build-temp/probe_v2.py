import bpy
from mathutils import Vector
from collections import defaultdict
rig = bpy.data.objects["Human.rig"]
body = bpy.data.objects["Human"]
suit = bpy.data.objects["Human.male_worksuit01"]
print("BONES")
for b in rig.data.bones:
    h = rig.matrix_world @ b.head_local
    t = rig.matrix_world @ b.tail_local
    print("  %-16s head=(%.3f,%.3f,%.3f) tail=(%.3f,%.3f,%.3f)" % (b.name, h.x,h.y,h.z, t.x,t.y,t.z))
print("SUIT_GROUPS", [g.name for g in suit.vertex_groups])
def bands(ob, z0, z1, step, xlim=None, ylim=None):
    vs = [v.co for v in ob.data.vertices if (xlim is None or abs(v.co.x) < xlim) and (ylim is None or ylim[0] <= v.co.y <= ylim[1])]
    z = z0
    while z < z1:
        pts = [p for p in vs if z <= p.z < z + step]
        if pts:
            print("  z[%.2f,%.2f) n=%4d x[%+.3f,%+.3f] y[%+.3f,%+.3f]" % (z, z+step, len(pts), min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts)))
        z += step
print("HEAD (body z>1.48 |x|<0.16)")
bands(body, 1.48, 1.82, 0.03, xlim=0.16)
print("TORSO worksuit (all |x|<0.30)")
bands(suit, 0.90, 1.46, 0.04, xlim=0.30)
print("TORSO worksuit |x|<0.17 (core)")
bands(suit, 0.90, 1.46, 0.04, xlim=0.17)
# shoulder top: worksuit verts near x in [0.06,0.13]
for side in (1,-1):
    pts = [v.co for v in suit.data.vertices if side*0.055 < v.co.x < side*0.135 and v.co.z > 1.30]
    if pts:
        print("SHOULDER side", side, "n", len(pts), "zmax", round(max(p.z for p in pts),3), "at y range of top:", [(round(p.y,3), round(p.z,3)) for p in sorted(pts, key=lambda p:-p.z)[:5]])
# arm geometry for sleeve: body verts x>0.2
print("ARM RIGHT body x>0.18")
for z in [0.9, 1.0, 1.1, 1.2, 1.3, 1.36, 1.4]:
    pts = [v.co for v in body.data.vertices if v.co.x > 0.2 and abs(v.co.z - z) < 0.04]
    if pts: print("  z~%.2f n=%d x[%.3f,%.3f] y[%.3f,%.3f] z[%.3f,%.3f]" % (z, len(pts), min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts)))
# knees front: body thigh/calf verts near knee
for bn in ("calf_l","calf_r","thigh_l","thigh_r","foot_l","foot_r","hand_l","hand_r","lowerarm_l","lowerarm_r"):
    b = rig.data.bones.get(bn)
    if b:
        h = rig.matrix_world @ b.head_local
        print("BONE", bn, "(%.3f,%.3f,%.3f)" % (h.x,h.y,h.z))
suit2 = suit
pts = [v.co for v in suit.data.vertices if 0.36 < v.co.z < 0.54 and abs(v.co.x) > 0.05]
if pts:
    for side in (-1,1):
        q = [p for p in pts if p.x*side > 0]
        print("KNEE suit side", side, "x[%.3f,%.3f] y[%.3f,%.3f] z[%.3f,%.3f] ymin_at_z:" % (min(p.x for p in q), max(p.x for p in q), min(p.y for p in q), max(p.y for p in q), min(p.z for p in q), max(p.z for p in q)))
