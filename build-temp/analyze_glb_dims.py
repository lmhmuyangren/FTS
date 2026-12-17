import os, json, struct, io
from PIL import Image

root = "src/renderer/assets/models"


def read_glb(p):
    b = open(p, "rb").read()
    jl = struct.unpack_from("<I", b, 12)[0]
    g = json.loads(b[20:20 + jl].decode("utf8"))
    boff = 20 + jl
    bl = struct.unpack_from("<I", b, boff)[0]
    bin_data = b[boff + 8:boff + 8 + bl]
    return g, bin_data


def scan(rel):
    g, bin_data = read_glb(os.path.join(root, rel))
    out = []
    for im in g.get("images") or []:
        bv = g["bufferViews"][im["bufferView"]]
        off = bv.get("byteOffset", 0)
        ln = bv["byteLength"]
        try:
            img = Image.open(io.BytesIO(bin_data[off:off + ln]))
            alpha = "A" in img.getbands()
            out.append((img.size, img.mode, im.get("mimeType"), ln // 1024))
        except Exception as e:
            out.append(("ERR", str(e), im.get("mimeType"), ln // 1024))
    return out


for rel in ["soldier.glb", "hero.glb", "vehicles/bmpt.glb", "props/supply_crate.glb", "prop_Prop_TankTrap.glb", "weapons/rifle.glb"]:
    print("==", rel)
    for r in scan(rel):
        print("  ", r)
