import re
p = r'tools/blender/generate_supply_crate.py'
s = open(p, encoding='utf-8').read()
new = '''def _SHADE(obj, angle_deg):
    """按角度平滑：倒角/圆柱面平滑，超过阈值的硬边标记 sharp。"""
    import bmesh
    for p in obj.data.polygons:
        p.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for edge in bm.edges:
        if len(edge.link_faces) == 2:
            try:
                sharp = edge.calc_face_angle() > math.radians(angle_deg)
            except ValueError:
                sharp = False
            edge.smooth = not sharp
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


'''
s2, n = re.subn(r'def _SHADE\(obj, angle_deg\):.*?\n\n\ndef validate_uv', new + 'def validate_uv', s, flags=re.S)
print('replaced', n)
open(p, 'w', encoding='utf-8', newline='\n').write(s2)
compile(s2, p, 'exec')
print('compiles')
