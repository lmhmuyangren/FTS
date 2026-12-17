import os, json, struct, io
from PIL import Image

root = "src/renderer/assets/models"
rows = []
for dp, dn, fn in os.walk(root):
    parts = dp.replace(os.sep, "/").split("/")
    if "human" in parts:
        continue
    for f in fn:
        if not f.endswith(".glb"):
            continue
        p = os.path.join(dp, f)
        b = open(p, "rb").read()
        jl = struct.unpack_from("<I", b, 12)[0]
        g = json.loads(b[20:20 + jl].decode("utf8"))
        imgs = g.get("images") or []
        total_img = 0
        png = 0
        png_bytes = 0
        dims = {}
        for im in imgs:
            bv = g["bufferViews"][im["bufferView"]]
            ln = bv["byteLength"]
            total_img += ln
            if im.get("mimeType") == "image/png":
                png += 1
                png_bytes += ln
                try:
                    off = bv.get("byteOffset", 0)
                    w, h = Image.open(io.BytesIO(b[off:off + ln])).size
                    dims[(w, h)] = dims.get((w, h), 0) + 1
                except Exception:
                    dims["err"] = dims.get("err", 0) + 1
        if png > 0 or len(b) > 2_000_000:
            rows.append((len(b), os.path.relpath(p, root), len(imgs), png, round(png_bytes / 1048576, 2), round(total_img / 1048576, 2), dims))
rows.sort(reverse=True)
for r in rows[:45]:
    print(f"{r[0]/1048576:6.2f}MB {r[1]:45s} imgs={r[2]:2d} png={r[3]:2d} pngMB={r[4]:5.2f} imgMB={r[5]:5.2f} dims={r[6]}")
