import bpy
for im in bpy.data.images:
    print("IMG", im.name, tuple(im.size), im.filepath[:110], "packed" if im.packed_file else "ext")
for m in bpy.data.materials:
    if m.use_nodes:
        imgs=[n.image.name for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if imgs: print("MAT", m.name, imgs)
ob = bpy.data.objects["Human.male_worksuit01"]
print("worksuit bbox", [tuple(round(c,3) for c in v[:]) for v in (ob.bound_box[0], ob.bound_box[6])])
print("mods", [(m.name, m.type) for m in ob.modifiers])
