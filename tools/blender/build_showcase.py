"""Build the multi-asset showcase in the ALREADY OPEN Blender 5.3 window (never quits).

- Clears the current scene, then imports every project GLB:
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
- One row per category, near -> far, every asset grounded with a 3D text label
- Category titles float in the gap in front of their row
- Characters are posed with the `idle` clip at frame 12
- Fits a camera to the whole layout, sets up soft studio lighting, saves
  asset-pipeline/blend/AssetShowcase.blend, renders screenshots/showcase/asset_showcase.png
  and leaves the live viewport in CAMERA / MATERIAL mode with the zoomed framing.

Run through MCP execute_blender_code:
  p = r"...\\tools\\blender\\build_showcase.py"
  exec(compile(open(p, encoding="utf-8").read(), p, "exec"), {"__name__": "__main__"})
"""
import math
import os

import bpy
from mathutils import Matrix, Vector

PROJECT = r"C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\rts-game"
MODELS = os.path.join(PROJECT, "src", "renderer", "assets", "models")
CRATE_GLB = os.path.join(PROJECT, "asset-pipeline", "models", "SM_SupplyCrate.glb")
OUT_BLEND = os.path.join(PROJECT, "asset-pipeline", "blend", "AssetShowcase.blend")
OUT_SHOT = os.path.join(PROJECT, "screenshots", "showcase", "asset_showcase.png")

scene = bpy.context.scene

# ---------- clear scene (keep scene / world datablocks) ----------
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for coll in list(bpy.data.collections):
    bpy.data.collections.remove(coll)
for blk in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras,
            bpy.data.lights, bpy.data.armatures, bpy.data.actions):
    for d in list(blk):
        if d.users == 0:
            blk.remove(d)
# Stale "glTF Material Output" node groups from older imports lack 5.3 sockets and make the importer fail.
for ng in list(bpy.data.node_groups):
    if "glTF" in ng.name:
        bpy.data.node_groups.remove(ng, do_unlink=True)

root = bpy.data.collections.new("SHOWCASE")
scene.collection.children.link(root)


def new_coll(name):
    c = bpy.data.collections.new("SHOWCASE_" + name)
    root.children.link(c)
    return c


COLLS = {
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
}

HELPER_PREFIXES = ("Icosphere", "BoneShape", "Sphere")


def _is_helper(ob):
    return ob.parent is None and ob.type == "MESH" and ob.name.startswith(HELPER_PREFIXES)


def import_glb(path, coll):
    before = set(bpy.data.objects)
    before_actions = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    helpers = [o for o in new if _is_helper(o)]
    for h in helpers:
        new.remove(h)
        bpy.data.objects.remove(h, do_unlink=True)
    for ob in new:
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        coll.objects.link(ob)
    new_actions = [a for a in bpy.data.actions if a not in before_actions]
    return new, [o for o in new if o.parent is None], new_actions


def pose_character(new_objects, new_actions, clip_name="idle", frame=12):
    arm = next((o for o in new_objects if o.type == "ARMATURE"), None)
    if arm is None:
        return
    act = None
    for a in new_actions:
        if a.name == clip_name or a.name.split(".")[0] == clip_name:
            act = a
            break
    if act is None:
        for a in new_actions:
            if clip_name in a.name.lower():
                act = a
                break
    if act is None:
        return
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = act
    try:
        if getattr(arm.animation_data, "action_slot", None) is None and getattr(act, "slots", None):
            arm.animation_data.action_slot = act.slots[0]
    except Exception as exc:  # noqa: BLE001
        print("POSE_SLOT_WARN", exc)
    scene.frame_set(frame)
    bpy.context.view_layer.update()


def world_bbox(objs):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    deps = bpy.context.evaluated_depsgraph_get()
    for ob in objs:
        if ob.type not in {"MESH", "CURVE", "SURFACE", "FONT", "META"}:
            continue
        ev = ob.evaluated_get(deps)
        try:
            me = ev.to_mesh()
        except Exception:  # noqa: BLE001
            continue
        if me is None:
            continue
        mw = ev.matrix_world
        for v in me.vertices:
            p = mw @ v.co
            mn.x = min(mn.x, p.x); mn.y = min(mn.y, p.y); mn.z = min(mn.z, p.z)
            mx.x = max(mx.x, p.x); mx.y = max(mx.y, p.y); mx.z = max(mx.z, p.z)
        ev.to_mesh_clear()
    return mn, mx


def shift_objects(roots, dx, dy, dz):
    for r in roots:
        r.location.x += dx
        r.location.y += dy
        r.location.z += dz


# ---------- asset list ----------
entries = []
for fname, label in [("worker.glb", "Worker"), ("soldier.glb", "Soldier"), ("hero.glb", "Hero")]:
    entries.append(("chars", os.path.join(MODELS, fname), label))
props_dir = os.path.join(MODELS, "props")
if os.path.isdir(props_dir):
    for fname in sorted(f for f in os.listdir(props_dir) if f.lower().endswith(".glb")):
        entries.append(("prop", os.path.join(props_dir, fname), fname[:-4]))
for fname in sorted(os.listdir(MODELS)):
    if fname.startswith("prop_Prop_") and fname.endswith(".glb"):
        entries.append(("legacy", os.path.join(MODELS, fname), fname[:-4].replace("prop_Prop_", "")))
if os.path.isfile(CRATE_GLB):
    entries.append(("crate", CRATE_GLB, "SM_SupplyCrate"))
for fname, label in [("rifle.glb", "Rifle 5.56"), ("sniper.glb", "Sniper"), ("pistol.glb", "Pistol")]:
    entries.append(("weap", os.path.join(MODELS, "weapons", fname), label))
for fname, label in [("explosion_fireball.glb", "Fireball"), ("smoke_puff.glb", "Smoke"),
                     ("dust_debris.glb", "Dust"), ("muzzle_flash.glb", "MuzzleFlash"),
                     ("tracer.glb", "Tracer"), ("shell_casing.glb", "Casing")]:
    entries.append(("fx", os.path.join(MODELS, "fx", fname), label))
entries.append(("veh", os.path.join(MODELS, "vehicles", "t64.glb"), "T-64 MBT"))
entries.append(("veh", os.path.join(MODELS, "vehicles", "bmpt.glb"), "BMPT Terminator"))
for fname, label in [("hq.glb", "HQ"), ("barracks.glb", "Barracks"), ("factory.glb", "War Factory")]:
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
    entries.append(("fort", os.path.join(MODELS, "fortifications", fname), label))

# ---------- import ----------
imported = []
for kind, path, label in entries:
    if not os.path.isfile(path):
        print("MISSING", path)
        continue
    new, roots, new_actions = import_glb(path, COLLS[kind])
    if kind in ("chars", "cls"):
        pose_character(new, new_actions)
    if not roots:
        roots = new
    # Multi-LOD / collision assets (SM_SupplyCrate): show LOD0 only.
    lod_like = [o for o in new if o.type == "MESH" and any(
        k in o.name for k in ("_LOD1", "_LOD2", "_LOD3", "Collision", "-col"))]
    if lod_like and any("_LOD0" in o.name for o in new):
        for o in lod_like:
            o.hide_set(True)
            o.hide_render = True
        new = [o for o in new if o not in lod_like]
        roots = [o for o in roots if o not in lod_like]
    mn, mx = world_bbox(new)
    dims = mx - mn
    imported.append({
        "kind": kind, "label": label, "roots": roots, "all": new,
        "size": (max(dims.x, 0.05), max(dims.y, 0.05), max(dims.z, 0.05)),
        "center": (mn + mx) * 0.5,
    })
    print("IMPORTED", kind, label, "%.2f x %.2f x %.2f m" % (dims.x, dims.y, dims.z))

# ---------- layout: near -> far = characters -> props -> legacy -> vehicles -> buildings ----------
ROW_SPECS = [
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
]
TITLE_H = 1.05

label_mat = bpy.data.materials.new("SHOWCASE_LabelMat")
label_mat.use_nodes = True
_lb = next(n for n in label_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
_lb.inputs["Base Color"].default_value = (0.94, 0.93, 0.86, 1)
_lb.inputs["Emission Color"].default_value = (0.85, 0.9, 0.85, 1)
_lb.inputs["Emission Strength"].default_value = 0.5

title_mat = bpy.data.materials.new("SHOWCASE_TitleMat")
title_mat.use_nodes = True
_tb = next(n for n in title_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
_tb.inputs["Base Color"].default_value = (0.45, 0.85, 1.0, 1)
_tb.inputs["Emission Color"].default_value = (0.35, 0.75, 1.0, 1)
_tb.inputs["Emission Strength"].default_value = 1.2


def add_text(body, size, loc, mat, name, tilt_deg=28.0):
    curve = bpy.data.curves.new(name, type="FONT")
    curve.body = body
    curve.size = size
    curve.align_x = "CENTER"
    curve.extrude = 0.0
    ob = bpy.data.objects.new(name, curve)
    root.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (math.radians(90) - math.radians(tilt_deg), 0, 0)
    curve.materials.append(mat)
    return ob


layout_boxes = []
row_infos = []
# Three blocks side by side keep the deep catalogue close to a 16:9 footprint:
#   A: characters / classes / props / crate / legacy / weapons / support weapons / FX / FX support
#   B: mod vehicles / procedural vehicles A / procedural vehicles B
#   C: buildings / Defilade buildings / fortifications
COLUMN_KINDS = [
    ["chars", "cls", "prop", "crate", "legacy", "weap", "wsp", "fx", "fxs"],
    ["veh", "vehp", "veph"],
    ["bld", "bldd", "fort"],
]
spec_by_kind = {r[0]: r for r in ROW_SPECS}
COL_GAP = 7.0
col_x = 0.0
for col_idx, kinds in enumerate(COLUMN_KINDS):
    row_data = []
    col_w = 0.0
    for kind in kinds:
        _k, title, row_gap, y_pad = spec_by_kind[kind]
        items = [it for it in imported if it["kind"] == kind]
        if not items:
            continue
        row_w = sum(it["size"][0] for it in items) + row_gap * (len(items) - 1)
        col_w = max(col_w, row_w)
        row_data.append((kind, title, row_gap, y_pad, items, row_w))
    if not row_data:
        continue
    col_cx = col_x + col_w * 0.5
    row_y = 0.0
    for kind, title, row_gap, y_pad, items, row_w in row_data:
        row_depth = max(it["size"][1] for it in items)
        cur_x = col_cx - row_w * 0.5
        title_size = max(0.30, min(0.78, row_w * 0.032))
        add_text(title, title_size, (col_cx, row_y - TITLE_H * 0.50 - 0.35, 0.05), title_mat,
                 "SHOWCASE_TITLE_" + kind)
        row_y += TITLE_H
        for it in items:
            w, d, h = it["size"]
            cx, cy, cz = it["center"]
            target_center = Vector((cur_x + w * 0.5, row_y + d * 0.5, h * 0.5))
            delta = target_center - Vector((cx, cy, cz))
            shift_objects(it["roots"], delta.x, delta.y, delta.z)
            layout_boxes.append((cur_x, cur_x + w, row_y, row_y + d))
            label_size = max(0.12, min(0.46, h * 0.16, w * 0.70, 0.46))
            add_text(it["label"], label_size, (cur_x + w * 0.5, row_y - 0.28, 0.03), label_mat,
                     "SHOWCASE_LBL_" + kind + "_" + it["label"])
            cur_x += w + row_gap
        row_infos.append((kind, row_y, row_depth, row_w, col_cx))
        row_y += row_depth + y_pad
    col_x += col_w + COL_GAP

# centre the three blocks around x = 0
total_w = col_x - COL_GAP
mid_x = total_w * 0.5
if abs(mid_x) > 1e-6:
    for ob in root.objects:
        if ob.type == "FONT":
            ob.location.x -= mid_x
    for it in imported:
        shift_objects(it["roots"], -mid_x, 0, 0)
    layout_boxes[:] = [(x0 - mid_x, x1 - mid_x, y0, y1) for (x0, x1, y0, y1) in layout_boxes]
    row_infos[:] = [(k, y, d, w, cx - mid_x) for (k, y, d, w, cx) in row_infos]

# ---------- overall bounds ----------
all_min = Vector((1e9, 1e9, 0))
all_max = Vector((-1e9, -1e9, 0))
for x0, x1, y0, y1 in layout_boxes:
    all_min.x = min(all_min.x, x0); all_min.y = min(all_min.y, y0)
    all_max.x = max(all_max.x, x1); all_max.y = max(all_max.y, y1)
for it in imported:
    all_max.z = max(all_max.z, it["size"][2])
span_x = all_max.x - all_min.x
span_y = all_max.y - all_min.y
center = Vector(((all_min.x + all_max.x) * 0.5, (all_min.y + all_max.y) * 0.5, 0))
print("SPAN x=%.1f y=%.1f h=%.1f" % (span_x, span_y, all_max.z))

# ---------- ground ----------
ground_size = max(span_x, span_y) * 2.4
bpy.ops.mesh.primitive_plane_add(size=ground_size, location=(center.x, center.y + span_y * 0.1, -0.01))
ground = bpy.context.object
ground.name = "SHOWCASE_Ground"
for c in list(ground.users_collection):
    c.objects.unlink(ground)
root.objects.link(ground)
gm = bpy.data.materials.new("SHOWCASE_GroundMat")
gm.use_nodes = True
gbsdf = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
gbsdf.inputs["Base Color"].default_value = (0.20, 0.21, 0.22, 1)
gbsdf.inputs["Roughness"].default_value = 0.95
ground.data.materials.append(gm)

# ---------- camera (auto-fit) ----------
cam_data = bpy.data.cameras.new("SHOWCASE_Camera")
cam_data.lens = 38
cam_data.sensor_width = 36
cam = bpy.data.objects.new("SHOWCASE_Camera", cam_data)
root.objects.link(cam)
scene.camera = cam

aspect = 16 / 9
hfov = 2 * math.atan((cam_data.sensor_width * 0.5) / cam_data.lens)
vfov = 2 * math.atan(math.tan(hfov * 0.5) / aspect)

# The 8 rows form a deep block (x ~ 38 m, y ~ 52 m). Swing the camera to the
# front-right and look down steeply so the block uses the 16:9 frame diagonally
# instead of collapsing into a thin vertical strip along the screen centre.
AZ = math.radians(22.0)
EL = math.radians(36.0)
look_dir = Vector((-math.sin(AZ) * math.cos(EL), math.cos(AZ) * math.cos(EL), -math.sin(EL))).normalized()
up_hint = Vector((0, 0, 1))
right = look_dir.cross(up_hint).normalized()
up = right.cross(look_dir).normalized()

# Fit the real content: every asset's world bounding box plus every 3D label /
# title glyph box. (Do NOT fit the axis-aligned box around the whole layout:
# once the camera swings to a diagonal, that box's empty corners would push the
# camera far away.)
bpy.context.view_layer.update()
fit_points = []


def _add_box(mn, mx):
    if mn.x > mx.x:
        return
    for x in (mn.x, mx.x):
        for y in (mn.y, mx.y):
            for z in (mn.z, mx.z):
                fit_points.append(Vector((x, y, z)))


for it in imported:
    imn, imx = world_bbox(it["all"])
    _add_box(imn, imx)
for ob in root.objects:
    if ob.type == "FONT":
        tmn, tmx = world_bbox([ob])
        _add_box(tmn, tmx)

fmin = Vector((min(p.x for p in fit_points), min(p.y for p in fit_points), min(p.z for p in fit_points)))
fmax = Vector((max(p.x for p in fit_points), max(p.y for p in fit_points), max(p.z for p in fit_points)))
print("FIT_POINTS %d  min=%s max=%s" % (len(fit_points), tuple(round(v, 1) for v in fmin), tuple(round(v, 1) for v in fmax)))

target = (fmin + fmax) * 0.5
dist = 30.0
for _ in range(60):
    cam_pos = target - look_dir * dist
    m = Matrix((
        (right.x, up.x, -look_dir.x, cam_pos.x),
        (right.y, up.y, -look_dir.y, cam_pos.y),
        (right.z, up.z, -look_dir.z, cam_pos.z),
        (0, 0, 0, 1),
    ))
    inv = m.inverted()
    min_nx = min_ny = 1e9
    max_nx = max_ny = -1e9
    for p in fit_points:
        q = inv @ p
        depth = -q.z
        if depth <= 0.01:
            continue
        nx = q.x / (depth * math.tan(hfov * 0.5))
        ny = q.y / (depth * math.tan(vfov * 0.5))
        min_nx, max_nx = min(min_nx, nx), max(max_nx, nx)
        min_ny, max_ny = min(min_ny, ny), max(max_ny, ny)
    ext = max(abs(min_nx), abs(max_nx), abs(min_ny), abs(max_ny))
    if ext < 0.001:
        break
    cx = (min_nx + max_nx) * 0.5
    cy = (min_ny + max_ny) * 0.5
    # recentre at the current distance first, then rescale the distance
    target += right * (cx * dist * math.tan(hfov * 0.5)) + up * (cy * dist * math.tan(vfov * 0.5))
    k = ext / 0.92
    dist *= k
    if abs(k - 1.0) < 0.002 and abs(cx) < 0.004 and abs(cy) < 0.004:
        break

cam.location = target - look_dir * dist
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
print("CAMERA loc=%s target=%s dist=%.1f" % (tuple(round(x, 1) for x in cam.location),
                                              tuple(round(x, 1) for x in target), dist))


# ---------- lights ----------
def area(name, loc, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    data.color = color
    ob = bpy.data.objects.new(name, data)
    root.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (target - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


big = max(span_x, 30.0)
_lk = (big / 60.0) ** 2 * 1.8
area("SHOWCASE_Key", (center.x + big * 0.55, center.y - big * 0.65, big * 0.95), 9000 * _lk, big * 0.7, (1.0, 0.96, 0.88))
area("SHOWCASE_Fill", (center.x - big * 0.75, center.y - big * 0.45, big * 0.6), 4000 * _lk, big * 0.85, (0.80, 0.87, 1.0))
area("SHOWCASE_Rim", (center.x, center.y + big * 0.75, big * 0.85), 6500 * _lk, big * 0.75, (1.0, 0.94, 0.82))
area("SHOWCASE_Top", (center.x, center.y + 2.0, big * 0.55), 3200 * _lk, big * 1.1, (1.0, 0.98, 0.95))

world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
if bg:
    bg.inputs["Color"].default_value = (0.07, 0.085, 0.105, 1)
    bg.inputs["Strength"].default_value = 0.9

# ---------- render settings ----------
# Blender 5.3 uses the enum identifier BLENDER_EEVEE (4.2-4.x used BLENDER_EEVEE_NEXT).
for _engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try:
        scene.render.engine = _engine
        break
    except TypeError:
        continue
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
try:
    scene.view_settings.view_transform = "AgX"
except Exception:  # noqa: BLE001
    pass

# ---------- viewport: camera view + zoomed material preview ----------
_screen = getattr(bpy.context, "screen", None)
for area_ in (getattr(_screen, "areas", None) or []):
    if area_.type == "VIEW_3D":
        space = area_.spaces.active
        space.shading.type = "MATERIAL"
        space.overlay.show_overlays = False
        space.region_3d.view_perspective = "CAMERA"
        space.region_3d.view_camera_zoom = 22.0
        space.region_3d.view_camera_offset = (0.0, -0.02)

# ---------- stats / save / render ----------
tris = 0
mesh_count = 0
for it in imported:
    for ob in it["all"]:
        if ob.type == "MESH":
            mesh_count += 1
            tris += sum(max(0, p.loop_total - 2) for p in ob.data.polygons)

os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)
try:
    bpy.context.preferences.filepaths.save_version = 0
except Exception:  # noqa: BLE001
    pass
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("SHOWCASE_SAVED", OUT_BLEND, "items=%d meshes=%d tris~%d" % (len(imported), mesh_count, tris))
print("SHOWCASE_ROWS", [(r[0], round(r[1], 1), round(r[2], 1), round(r[3], 1)) for r in row_infos])

try:
    os.makedirs(os.path.dirname(OUT_SHOT), exist_ok=True)
    scene.render.filepath = OUT_SHOT
    bpy.ops.render.render(write_still=True)
    print("SHOWCASE_RENDERED", OUT_SHOT, os.path.getsize(OUT_SHOT))
except Exception as exc:  # noqa: BLE001
    print("SHOWCASE_RENDER_FAIL", exc)
