import bpy, sys
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\rts-game\asset-pipeline\blend\AssetGallery.blend")
for c in bpy.data.collections:
    if c.name.startswith('GAL_'):
        obs = list(c.objects)
        print("COLL", c.name, len(obs))
        for o in obs[:14]:
            print("   ", o.name, o.type, "hide_render", o.hide_render, "parent", o.parent.name if o.parent else None, "loc", tuple(round(v,2) for v in o.location), "dim", tuple(round(v,2) for v in o.dimensions))
