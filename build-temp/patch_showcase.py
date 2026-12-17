import io

p = r"C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\rts-game\tools\blender\build_showcase.py"
s = open(p, encoding="utf-8").read()

# 1) collections
old = '''COLLS = {
    "chars": new_coll("Characters"),
    "prop": new_coll("Props_PolyHaven_CC0"),
    "crate": new_coll("SM_SupplyCrate"),
    "legacy": new_coll("Props_Legacy"),
    "weap": new_coll("Weapons"),
    "fx": new_coll("FX"),
    "veh": new_coll("Vehicles_DefiladeMods"),
    "bld": new_coll("Buildings_Procedural"),
}'''
new = '''COLLS = {
    "chars": new_coll("Characters"),
    "cls": new_coll("Characters_Classes"),
    "prop": new_coll("Props_PolyHaven_CC0"),
    "crate": new_coll("SM_SupplyCrate"),
    "legacy": new_coll("Props_Legacy"),
    "weap": new_coll("Weapons"),
    "wsp": new_coll("Weapons_Support"),
    "fx": new_coll("FX"),
    "fxs": new_coll("FX_Support"),
    "veh": new_coll("Vehicles_DefiladeMods"),
    "vehp": new_coll("Vehicles_Procedural_Armor"),
    "veph": new_coll("Vehicles_Procedural_Air_Engineer"),
    "bld": new_coll("Buildings_Procedural"),
    "bldd": new_coll("Buildings_DefiladeSet"),
    "fort": new_coll("Fortifications_DefiladeSet"),
}'''
assert old in s, "colls"
s = s.replace(old, new)

# 2) entries
old = '''for fname, label in [("hq.glb", "HQ"), ("barracks.glb", "Barracks"), ("factory.glb", "War Factory")]:
    entries.append(("bld", os.path.join(MODELS, "buildings", fname), label))'''
new = '''for fname, label in [("hq.glb", "HQ"), ("barracks.glb", "Barracks"), ("factory.glb", "War Factory")]:
    entries.append(("bld", os.path.join(MODELS, "buildings", fname), label))
# ---- Defilade-set additions (new files only; existing weapons/fx untouched) ----
for fname, label in [("medic.glb", "Medic"), ("recon.glb", "Recon"), ("gunner.glb", "Gunner"), ("sniper.glb", "Sniper")]:
    entries.append(("cls", os.path.join(MODELS, fname), label))
for fname, label in [("mg.glb", "MG 7.62"), ("atgm_launcher.glb", "ATGM Launcher"), ("mortar.glb", "Mortar 81mm"),
                     ("rpg.glb", "RPG"), ("grenade.glb", "Grenade")]:
    entries.append(("wsp", os.path.join(MODELS, "weapons", fname), label))
for fname, label in [("airstrike_beacon.glb", "Airstrike Beacon"), ("smoke_screen.glb", "Smoke Screen"),
                     ("shockwave_ring.glb", "Shockwave Ring"), ("explosion_hd.glb", "Explosion HD")]:
    entries.append(("fxs", os.path.join(MODELS, "fx_support", fname), label))
for fname, label in [("mlrs_himars.glb", "M142 HIMARS MLRS"), ("howitzer_d30.glb", "D-30 Howitzer"),
                     ("spaag_pantsir.glb", "Pantsir-S1 SPAAGM")]:
    entries.append(("veh", os.path.join(MODELS, "vehicles", fname), label))
for fname, label, kind in [("supply_truck.glb", "Supply Truck", "vehp"), ("ammo_truck.glb", "Ammo Truck", "vehp"),
                           ("mbt_leopard.glb", "MBT", "vehp"), ("ifv_bradley.glb", "IFV", "vehp"),
                           ("apc_stryker.glb", "APC 8x8", "vehp"), ("spaag_gepard.glb", "SPAAG", "vehp"),
                           ("laser_aa.glb", "Laser AA", "vehp"),
                           ("attack_heli.glb", "Attack Heli", "veph"), ("utility_heli.glb", "Utility Heli", "veph"),
                           ("excavator.glb", "Excavator", "veph")]:
    entries.append((kind, os.path.join(MODELS, "vehicles", fname), label))
for fname, label in [("outpost.glb", "Outpost"), ("field_outpost.glb", "Field Outpost"), ("research.glb", "Research Lab"),
                     ("helipad.glb", "Helipad"), ("medical_tent.glb", "Medical Tent")]:
    entries.append(("bldd", os.path.join(MODELS, "buildings", fname), label))
for fname, label in [("barbed_wire.glb", "Barbed Wire"), ("landmine.glb", "Landmine"), ("camo_net.glb", "Camo Net"),
                     ("tank_trench.glb", "Tank Trench"), ("concrete_wall.glb", "Concrete Wall"),
                     ("mg_nest.glb", "MG Nest"), ("bunker.glb", "Bunker"), ("concrete_bunker.glb", "Concrete Bunker")]:
    entries.append(("fort", os.path.join(MODELS, "fortifications", fname), label))'''
assert old in s, "entries"
s = s.replace(old, new)

# 3) pose classes as characters too
old = '''    if kind == "chars":
        pose_character(new, new_actions)'''
new = '''    if kind in ("chars", "cls"):
        pose_character(new, new_actions)'''
assert old in s, "pose"
s = s.replace(old, new)

# 4) row specs
old = '''ROW_SPECS = [
    ("chars", "CHARACTERS - MPFB humans, 53 bones, 12 clips, PBR tactical gear", 1.7, 1.62),
    ("prop", "PROPS - Poly Haven CC0", 0.7, 1.55),
    ("crate", "NEW PBR ASSET - SM_SupplyCrate (LOD0/1/2 + collision + Cycles renders)", 1.2, 1.55),
    ("legacy", "LEGACY PROPS - upgraded PBR (wood / steel / burlap)", 0.8, 2.20),
    ("weap", "WEAPONS - procedural PBR (rifle / sniper / pistol)", 0.55, 1.75),
    ("fx", "FX - fireball / smoke / dust / muzzle flash / tracer / casing", 0.55, 2.30),
    ("veh", "VEHICLES - Defilade Community Mods", 2.4, 3.60),
    ("bld", "BUILDINGS (procedural, PBR textures)", 3.2, 1.00),
]'''
new = '''ROW_SPECS = [
    ("chars", "CHARACTERS - MPFB humans, 53 bones, 12 clips, PBR tactical gear", 1.7, 1.62),
    ("cls", "CHARACTER CLASSES - medic / recon / gunner / sniper (retextured kits, 53 bones, 12 clips)", 1.4, 1.45),
    ("prop", "PROPS - Poly Haven CC0", 0.7, 1.55),
    ("crate", "NEW PBR ASSET - SM_SupplyCrate (LOD0/1/2 + collision + Cycles renders)", 1.2, 1.55),
    ("legacy", "LEGACY PROPS - upgraded PBR (wood / steel / burlap)", 0.8, 2.20),
    ("weap", "WEAPONS - procedural PBR (rifle / sniper / pistol)", 0.55, 1.75),
    ("wsp", "SUPPORT WEAPONS - MG / ATGM / mortar / RPG / grenade (PBR + LOD + collision)", 1.0, 1.55),
    ("fx", "FX - fireball / smoke / dust / muzzle flash / tracer / casing", 0.55, 2.30),
    ("fxs", "FX SUPPORT - textured RGBA alpha cards (airstrike / smoke screen / shockwave / explosion)", 1.6, 2.6),
    ("veh", "VEHICLES - Defilade Community Mods (T-64 / BMPT / HIMARS / D-30 / Pantsir)", 2.2, 3.2),
    ("vehp", "VEHICLES - procedural PBR set A: trucks / MBT / IFV / APC / SPAAG / laser AA", 2.0, 2.6),
    ("veph", "VEHICLES - procedural PBR set B: attack heli / utility heli / excavator", 2.2, 3.2),
    ("bld", "BUILDINGS (procedural, PBR textures)", 3.2, 1.00),
    ("bldd", "BUILDINGS - Defilade set (outpost / field post / research / helipad / medical tent)", 2.2, 1.2),
    ("fort", "FORTIFICATIONS - Defilade set (wire / mine / camo net / trench / wall / MG nest / bunkers)", 1.6, 1.5),
]'''
assert old in s, "rows"
s = s.replace(old, new)

# 5) docstring update
old = '''- Clears the current scene, then imports every project GLB:
    Characters   Worker / Soldier / Hero (MPFB human + tactical gear + 12 clips)
    Props        Poly Haven CC0 props + SM_SupplyCrate (LOD0 shown, LOD1/2/col hidden)
    Legacy       upgraded PBR props (former v1 placeholders: wood crate, ammo can, tank trap, sandbags)
    Weapons      procedural PBR rifle / sniper / pistol (weapons/*.glb, imported if present)
    FX           explosion fireball / smoke / dust / muzzle flash / tracer / casing (fx/*.glb, imported if present)
    Vehicles     T-64 MBT, BMPT Terminator (Defilade Community Mods)
    Buildings    HQ, Barracks, War Factory (procedural, PBR textures)
- One row per category, near -> far, every asset grounded with a 3D text label'''
new = '''- Clears the current scene, then imports every project GLB:
    Characters   Worker / Soldier / Hero (MPFB human + tactical gear + 12 clips)
    Classes      Medic / Recon / Gunner / Sniper (class kits, same rig + 12 clips)
    Props        Poly Haven CC0 props + SM_SupplyCrate (LOD0 shown, LOD1/2/col hidden)
    Legacy       upgraded PBR props (wood crate, ammo can, tank trap, sandbags)
    Weapons      procedural PBR rifle / sniper / pistol (weapons/*.glb, other app)
    Support Wpn  MG / ATGM launcher / mortar / RPG / grenade (Defilade-set)
    FX           explosion fireball / smoke / dust / muzzle flash / tracer / casing (other app)
    FX support   airstrike beacon / smoke screen / shockwave ring / explosion HD (Defilade-set)
    Vehicles     T-64, BMPT + converted HIMARS / D-30 / Pantsir (Defilade Community Mods)
    Vehicles A   supply truck / ammo truck / MBT / IFV / APC / SPAAG / laser AA (procedural)
    Vehicles B   attack heli / utility heli / excavator (procedural)
    Buildings    HQ, Barracks, War Factory (procedural, PBR textures)
    Buildings D  outpost / field outpost / research / helipad / medical tent (Defilade-set)
    Fortif.      barbed wire / landmine / camo net / tank trench / concrete wall / MG nest / bunker / concrete bunker
- One row per category, near -> far, every asset grounded with a 3D text label'''
assert old in s, "doc"
s = s.replace(old, new)

open(p, "w", encoding="utf-8").write(s)
print("patched build_showcase.py")
