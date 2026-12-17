import bpy, sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
for o in bpy.data.objects:
    if o.type == 'MESH' and any(k in o.name.lower() for k in ('high-poly','eyebrow','eyelash','short02','base','worksuit','shoes')):
        me = o.data
        print('OBJ', o.name, 'verts', len(me.vertices), 'polys', len(me.polygons), 'mats', [m.name if m else None for m in me.materials], 'uvs', [u.name for u in me.uv_layers], 'vcols', [c.name for c in me.color_attributes])
        for uvl in me.uv_layers:
            us = [d.uv[0] for d in uvl.data]; vs = [d.uv[1] for d in uvl.data]
            print('   uv', uvl.name, 'u', round(min(us),3), round(max(us),3), 'v', round(min(vs),3), round(max(vs),3))
        for m in me.materials:
            if m and m.use_nodes:
                print('   MAT', m.name, 'nodes', [(n.type, getattr(getattr(n,'image',None),'name',None)) for n in m.node_tree.nodes])
                for l in m.node_tree.links:
                    print('       link', l.from_node.type, l.from_socket.name, '->', l.to_node.type, l.to_socket.name)
