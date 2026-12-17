import json
from collections import Counter

d = json.load(open(r"C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\rts-game\asset-pipeline\asset_audit.json", encoding="utf-8"))
rows = d["assets"]
NEW_KEYS = ("fortifications", "buildings/outpost", "buildings/field_outpost", "buildings/research",
            "buildings/helipad", "buildings/medical_tent", "vehicles/supply", "vehicles/ammo",
            "vehicles/mbt", "vehicles/ifv", "vehicles/apc", "vehicles/spaag_gepard", "vehicles/laser",
            "vehicles/attack", "vehicles/utility", "vehicles/excavator", "mlrs_himars", "howitzer_d30",
            "spaag_pantsir", "weapons/mg", "weapons/atgm", "weapons/mortar", "weapons/rpg", "weapons/grenade",
            "fx_support", "characters/medic", "characters/recon", "characters/gunner", "characters/sniper",
            "src/renderer/assets/models/medic.glb", "recon.glb", "gunner.glb", "sniper.glb")
new = []
for r in rows:
    f = r["file"].replace("\\", "/")
    if any(k in f for k in NEW_KEYS) or f.endswith(("models/medic.glb", "models/recon.glb", "models/gunner.glb", "models/sniper.glb")):
        new.append(r)
print("new rows", len(new))
issues = []
for r in new:
    f = r["file"]
    if not r.get("ok"):
        issues.append(("PARSE", f)); continue
    if not r.get("hasUV"):
        issues.append(("NO_UV", f))
    if not r.get("hasNormal"):
        issues.append(("NO_NORMAL", f))
    if not r.get("hasTangent"):
        issues.append(("NO_TANGENT", f))
    if r.get("uvOutside01"):
        issues.append(("UV_OUT", f))
    ch = r["channels"]
    if ch["baseColor"] == 0 and "Fx" not in f and "Collision" not in f and "characters" not in f:
        issues.append(("NO_BASECOLOR_TEX", f))
    if ch["metallicRoughness"] == 0 and "Fx" not in f and "Collision" not in f and "characters" not in f and "fx" not in f:
        issues.append(("NO_MR_TEX", f))
print(Counter(i[0] for i in issues))
for i in issues[:40]:
    print(" ", i)
for x in new:
    if x["file"].endswith(("fortifications/concrete_wall.glb", "SM_concrete_wall.glb", "vehicles/mbt_leopard.glb",
                           "fortifications/SM_mbt_leopard.glb", "fx_support/SM_Fx_ExplosionHD.glb", "medic.glb")):
        print(x["file"], x["triangles"], "mat", x["materialCount"], "img", x["images"], "tan", x["hasTangent"],
              "ch", x["channels"], "uv", x["uvRange"], "lod", x["lodNodes"], "col", x["collisionNodes"])
print("TOTAL tris", sum(r["triangles"] for r in rows if r.get("ok")))
