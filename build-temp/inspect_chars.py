import json, struct, os, sys
def glb_json(p):
    d=open(p,"rb").read()
    jl=struct.unpack_from("<I",d,12)[0]
    return json.loads(d[20:20+jl].decode("utf-8")), len(d)
for name in ["soldier","worker","hero"]:
    p=f"src/renderer/assets/models/{name}.glb"
    g,sz=glb_json(p)
    tris=0
    for m in g["meshes"]:
        for pr in m["primitives"]:
            tris+=g["accessors"][pr["indices"]]["count"]//3 if "indices" in pr else g["accessors"][pr["attributes"]["POSITION"]]["count"]//3
    meshes=[(m.get("name"), len(m["primitives"])) for m in g["meshes"]]
    print("==",name, sz, "tris",tris,"meshes",len(g["meshes"]),"nodes",len(g["nodes"]),"skins",len(g.get("skins",[])),"joints",len(g["skins"][0]["joints"]) if g.get("skins") else 0,"anims",[a.get("name") for a in g.get("animations",[])])
    print("   materials", [m.get("name") for m in g.get("materials",[])])
    print("   images", [(i.get("name"), i.get("mimeType")) for i in g.get("images",[])])
    print("   mesh names", meshes[:8], ("..." if len(meshes)>8 else ""))
    roots=[g["nodes"][i]["name"] for i in g["scenes"][0]["nodes"]]
    print("   scene roots", roots)
