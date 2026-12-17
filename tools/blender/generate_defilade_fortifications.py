"""Defilade-set fortifications / defensive structures (8 assets).

    barbed_wire     铁丝网   concertina wire on timber pickets
    landmine        地雷     anti-tank mine + 2 AP mines
    camo_net        伪装网   draped camouflage netting on poles (alpha RGBA)
    tank_trench     坦克壕沟 timber-revetted tank trench block
    concrete_wall   混凝土墙 prefab concrete T-wall section with rebar loops
    mg_nest         机枪阵地 sandbag horseshoe + tripod MG
    bunker          掩体     earth & log bunker with firing slit
    concrete_bunker 混凝土掩体 octagonal reinforced pillbox

Run: blender -b -t 6 --python tools/blender/generate_defilade_fortifications.py
Outputs: src/renderer/assets/models/fortifications/<name>.glb (runtime LOD0)
         asset-pipeline/models/fortifications/SM_<Name>{.glb,.fbx}
         asset-pipeline/blend/fortifications/SM_<Name>.blend
         asset-pipeline/defilade_fortifications_metrics.json
"""
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib_kit as K  # noqa: E402
from lib_kit import Kit, alpha_mat, pbr_mat, plain_mat  # noqa: E402

GROUP = 'fortifications'


def mats():
    return {
        'concrete': pbr_mat('M_FortConcrete', 'concrete', roughness=0.92, normal_strength=1.2),
        'concrete_dark': pbr_mat('M_FortConcreteDark', 'concrete', roughness=0.92, normal_strength=1.2,
                                 tint=(0.70, 0.70, 0.68)),
        'steel': pbr_mat('M_FortSteel', 'painted_metal', metallic=0.35, roughness=0.55, normal_strength=1.0),
        'gunmetal': pbr_mat('M_FortGunmetal', 'metal', metallic=0.85, roughness=0.42),
        'rust': pbr_mat('M_FortRust', 'rust', metallic=0.30, roughness=0.74, normal_strength=1.3),
        'wood': pbr_mat('M_FortWood', 'wood', roughness=0.82, normal_strength=1.2),
        'wood_dark': pbr_mat('M_FortWoodDark', 'wood_dark', roughness=0.84, normal_strength=1.2),
        'earth': pbr_mat('M_FortEarth', 'earth', roughness=0.95, normal_strength=1.4),
        'sandbag': pbr_mat('M_Sandbag', 'canvas', roughness=0.95, normal_strength=1.4, tint=(0.95, 0.90, 0.76)),
        'olive': pbr_mat('M_FortOlive', 'olive_paint', metallic=0.25, roughness=0.6),
        'yellow': pbr_mat('M_FortYellow', 'yellow_paint', metallic=0.15, roughness=0.6),
        'hazard': pbr_mat('M_FortHazard', 'hazard', roughness=0.6),
        'camonet': alpha_mat('M_CamoNet', 'camonet_rgba', roughness=0.9),
        'black': plain_mat('M_DarkVoid', (0.012, 0.012, 0.012), roughness=0.95),
        'amber': plain_mat('M_AmberLight', (0.9, 0.55, 0.08), emission=(1.0, 0.55, 0.08), emission_strength=3.0),
    }


def sandbag(kit, m, loc, rot, size=(0.62, 0.34, 0.20), mat=None):
    kit.box(loc, size, mat or m['sandbag'], bevel=min(size) * 0.42, seg=2, rot=(0, 0, rot))


# ---------------------------------------------------------------- 1. barbed wire
def build_barbed_wire(kit):
    m = mats()
    # timber pickets + rails
    xs = [-1.4, -0.7, 0.0, 0.7, 1.4]
    for i, x in enumerate(xs):
        lean = 0.10 if i % 2 == 0 else -0.10
        kit.cyl((x, 0, 0.66), 0.045, 1.32, m['wood'], verts=10, rot=(0, lean * 0.4, 0))
        kit.cyl((x, 0, 1.38), 0.045, 0.16, m['wood_dark'], verts=10, radius2=0.005, rot=(0, lean * 0.4, 0))
    for z, r in ((0.62, 0.032), (1.02, 0.032)):
        kit.beam((-1.52, 0, z), (1.52, 0, z), r * 2, r * 2, m['wood_dark'], bevel=0.008)
    # concertina coils (3 stacked helices)
    for i, (z, rad, turns) in enumerate(((0.40, 0.36, 8), (0.64, 0.33, 8), (0.88, 0.30, 8))):
        kit.helix((-1.5, 0.02, z), (1.5, 0.02, z), rad, turns, 0.009, m['rust'], sides=5, pts_per_turn=12)
    # straight barbed strands with barbs
    for z in (0.30, 1.12):
        kit.tube((-1.5, -0.05, z), (1.5, -0.05, z), 0.006, m['gunmetal'], verts=4)
        for i in range(11):
            x = -1.3 + i * 0.26
            kit.box((x, -0.05, z), (0.02, 0.09, 0.02), m['gunmetal'], rot=(0.6, 0, 0.5))
            kit.box((x + 0.05, -0.05, z), (0.02, 0.09, 0.02), m['gunmetal'], rot=(-0.6, 0, -0.5))
    # ground stakes at ends
    for x in (-1.55, 1.55):
        kit.cyl((x, 0, 0.18), 0.03, 0.36, m['rust'], verts=8)


# ---------------------------------------------------------------- 2. landmine
def build_landmine(kit):
    m = mats()
    # anti-tank mine
    kit.cyl((0, 0, 0.045), 0.18, 0.09, m['olive'], verts=28, bevel=0.012)
    kit.cyl((0, 0, 0.10), 0.145, 0.035, m['olive'], verts=28, bevel=0.008)
    kit.torus((0, 0, 0.088), 0.165, 0.012, m['yellow'], maj_seg=28, min_seg=6)
    kit.cyl((0, 0, 0.13), 0.05, 0.035, m['gunmetal'], verts=16, bevel=0.005)
    kit.cyl((0, 0, 0.152), 0.028, 0.018, m['yellow'], verts=12)
    # carrying handle (arch)
    pts = [(-0.14 + 0.28 * t / 10.0, 0, 0.105 + 0.07 * math.sin(math.pi * t / 10.0)) for t in range(11)]
    kit.tube_path(pts, 0.012, m['gunmetal'], sides=6)
    # side ribs
    for a in range(0, 360, 60):
        ar = math.radians(a)
        kit.box((math.cos(ar) * 0.172, math.sin(ar) * 0.172, 0.05), (0.03, 0.06, 0.075),
                m['olive'], bevel=0.008, rot=(0, 0, ar))
    # two anti-personnel mines beside (different size)
    for i, (x, y, r) in enumerate(((0.42, 0.12, 0.06), (0.56, -0.06, 0.05))):
        kit.cyl((x, y, 0.03), r, 0.06, m['olive'], verts=16, bevel=0.008)
        kit.cyl((x, y, 0.065), r * 0.55, 0.03, m['gunmetal'], verts=12)
        for k in range(3):
            a = k * 2.094 + i
            kit.tube((x + math.cos(a) * r * 0.6, y + math.sin(a) * r * 0.6, 0.06),
                     (x + math.cos(a) * r * 0.6, y + math.sin(a) * r * 0.6, 0.13), 0.004, m['gunmetal'], verts=4)
    # warning marker stake
    kit.cyl((-0.42, -0.18, 0.16), 0.012, 0.32, m['rust'], verts=6)
    kit.box((-0.42, -0.18, 0.30), (0.16, 0.012, 0.10), m['yellow'], rot=(0, 0, 0.2))


# ---------------------------------------------------------------- 3. camo net
def build_camo_net(kit):
    m = mats()
    # poles + pegs + ropes
    poles = [(-1.9, -1.35), (1.9, -1.35), (-1.9, 1.35), (1.9, 1.35)]
    for i, (px, py) in enumerate(poles):
        kit.cyl((px, py, 1.0), 0.035, 2.0, m['wood'], verts=10)
        kit.sphere((px, py, 2.0), 0.05, m['wood_dark'], seg=8, rings=6)
        # guy ropes to pegs
        kx = px * 1.32
        ky = py * 1.32
        kit.tube((px, py, 1.92), (kx, ky, 0.03), 0.008, m['sandbag'], verts=4)
        kit.cyl((kx, ky, 0.09), 0.022, 0.2, m['rust'], verts=6, rot=(0.25 if py > 0 else -0.25, 0, 0))
    for a, b in ((poles[0], poles[1]), (poles[2], poles[3]), (poles[0], poles[2]), (poles[1], poles[3])):
        kit.tube((a[0], a[1], 1.96), (b[0], b[1], 1.96), 0.012, m['sandbag'], verts=5)

    def deform(u, v):
        x = (u - 0.5) * 4.3
        y = (v - 0.5) * 3.2
        sag = 0.62 * math.sin(math.pi * u) * math.sin(math.pi * v)
        ripple = 0.05 * math.sin(u * 19.0 + v * 7.0) + 0.035 * math.sin(v * 23.0 - u * 5.0)
        edge = 0.22 * (math.sin(math.pi * u) ** 2) * (abs(v - 0.5) * 1.3)
        return (x, y, 2.02 - sag - edge + ripple)

    kit.grid_sheet(26, 18, 4.2, 3.2, deform, m['camonet'])
    # second loose drape hanging at front edge
    def drape(u, v):
        x = (u - 0.5) * 3.9
        z = 1.55 - v * 0.95 - 0.15 * math.sin(math.pi * u) + 0.04 * math.sin(u * 15 + v * 9)
        y = -1.66 - 0.10 * math.sin(v * 6 + u * 4) - 0.05 * v
        return (x, y, z)

    kit.grid_sheet(18, 8, 3.9, 1.0, drape, m['camonet'])


# ---------------------------------------------------------------- 4. tank trench
def build_tank_trench(kit):
    m = mats()
    # earth block with trapezoidal trench notch cut from the top, extruded along X
    profile = [
        (-1.9, 0.0), (-1.9, 1.55), (-1.15, 1.55), (-0.62, 0.04),
        (0.62, 0.04), (1.15, 1.55), (1.9, 1.55), (1.9, 0.0),
    ]
    kit.prism(profile, 6.4, m['earth'], plane='YZ', bevel=0.03)
    # dark muddy floor plate
    kit.box((0, 0, 0.06), (6.36, 1.2, 0.05), m['earth'], bevel=0.01)
    # timber revetment: vertical planks on both slopes (angle ~26 deg)
    slope = math.atan2(1.51, 0.58)
    for side in (-1, 1):
        # slope surface midpoint: from (y=side*0.62, z=0.04) to (y=side*1.15, z=1.55)
        midy = side * 0.885
        midz = 0.80
        rot_x = side * (math.pi / 2 - slope) if side > 0 else -(math.pi / 2 - slope)
        for i in range(11):
            x = -2.9 + i * 0.58
            kit.box((x, midy, midz), (0.50, 0.055, 1.48), m['wood'], bevel=0.012,
                    rot=(rot_x, 0, 0))
        # walers along the slope
        for t in (0.28, 0.72):
            yy = side * (0.62 + (1.15 - 0.62) * t)
            zz = 0.04 + (1.55 - 0.04) * t
            kit.box((0, yy - side * 0.045, zz), (6.2, 0.09, 0.12), m['wood_dark'], bevel=0.015)
        # sandbag parapet on the rim
        for i in range(9):
            x = -2.72 + i * 0.68
            sandbag(kit, m, (x, side * 1.52, 1.6 + 0.01), (0.5 if i % 2 else -0.5) * 0.12)
        for i in range(6):
            x = -2.3 + i * 0.92
            sandbag(kit, m, (x, side * 1.42, 1.82), math.pi / 2 + (0.08 if i % 2 else -0.06))
    # duckboards on the floor
    for sy in (-0.22, 0.22):
        kit.box((0, sy, 0.10), (5.8, 0.10, 0.05), m['wood_dark'], bevel=0.01)
    for i in range(15):
        x = -2.8 + i * 0.4
        kit.box((x, 0, 0.135), (0.30, 0.86, 0.035), m['wood'], bevel=0.008)
    # ladder down the left slope
    for sy in (-0.2, 0.2):
        kit.beam((-2.55, 0.35 + sy * 0.0, 0.06), (-2.55, 1.12 + 0.0, 1.55), 0.035, 0.035, m['wood_dark'])
    for i in range(5):
        t = (i + 0.5) / 5.0
        yy = 0.36 + (1.12 - 0.36) * t
        zz = 0.06 + (1.55 - 0.06) * t
        kit.beam((-2.72, yy, zz), (-2.38, yy, zz), 0.035, 0.03, m['wood_dark'])
    # ammo crate + shovel at rim
    kit.box((2.2, -1.35, 1.7), (0.62, 0.34, 0.28), m['wood_dark'], bevel=0.015, rot=(0, 0, 0.2))
    kit.tube((2.75, -1.5, 1.56), (3.15, -1.28, 1.62), 0.018, m['gunmetal'], verts=6)
    kit.box((3.2, -1.26, 1.62), (0.2, 0.22, 0.03), m['gunmetal'], bevel=0.01, rot=(0.2, 0.3, 0.4))


# ---------------------------------------------------------------- 5. concrete wall
def build_concrete_wall(kit):
    m = mats()
    # footing
    kit.box((0, 0, 0.18), (4.0, 0.64, 0.36), m['concrete'], bevel=0.04, seg=2)
    # main T wall (slight taper via two stacked slabs)
    kit.box((0, 0, 1.42), (4.0, 0.36, 2.12), m['concrete'], bevel=0.025, seg=2)
    kit.box((0, 0, 2.50), (4.04, 0.44, 0.14), m['concrete_dark'], bevel=0.03, seg=2)
    # vertical expansion joints
    for x in (-0.67, 0.67):
        kit.box((x, 0, 1.42), (0.025, 0.375, 2.08), m['black'])
    # lifting rebar loops on top
    for x in (-1.25, 0.0, 1.25):
        kit.torus((x, 0, 2.56), 0.085, 0.016, m['rust'], rot=(math.radians(90), 0, 0),
                  maj_seg=12, min_seg=6, arc=math.pi)
    # protruding rebar at both ends
    for sx in (-1, 1):
        for y, z in ((-0.09, 0.55), (0.09, 0.55), (-0.09, 1.15), (0.09, 1.15)):
            kit.tube((sx * 1.98, y, z), (sx * 2.14, y, z), 0.016, m['rust'], verts=6)
    # hazard / identification plate on the face
    kit.box((0, -0.185, 1.9), (1.14, 0.02, 0.40), m['concrete_dark'], bevel=0.006)
    kit.box((0, -0.198, 1.9), (0.98, 0.02, 0.26), m['hazard'], bevel=0.004)
    # small drainage weep holes
    for x in (-1.5, -0.5, 0.5, 1.5):
        kit.cyl((x, -0.185, 0.55), 0.035, 0.02, m['black'], verts=10, rot=(math.radians(90), 0, 0))


# ---------------------------------------------------------------- 6. MG nest
def build_mg_nest(kit):
    m = mats()
    # floor platform (octagonal timber deck)
    kit.cyl((0, 0, 0.05), 1.5, 0.10, m['wood'], verts=10, bevel=0.02)
    kit.cyl((0, 0, 0.105), 1.42, 0.02, m['wood_dark'], verts=10)
    # sandbag horseshoe wall (3 rows), gap toward -Y (front)
    for row in range(3):
        rad = 1.30 - row * 0.10
        z = 0.14 + row * 0.19
        n = 12 - row
        a0, a1 = math.radians(-35), math.radians(215)
        for i in range(n):
            a = a0 + (a1 - a0) * (i / (n - 1))
            x = math.cos(a) * rad
            y = math.sin(a) * rad
            sandbag(kit, m, (x, y, z), a + math.pi / 2 + (0.07 if (i + row) % 2 else -0.05),
                    size=(0.60, 0.34, 0.20))
    # low front sandbags
    for i, x in enumerate((-0.55, 0.0, 0.55)):
        sandbag(kit, m, (x, -1.16, 0.15), 0.05 * (i - 1), size=(0.58, 0.32, 0.19))
    # tripod machine gun
    hub = (0, -0.10, 0.98)
    for k in range(3):
        a = math.radians(90 + 120 * k + 30)
        kit.tube(hub, (hub[0] + math.cos(a) * 0.48, hub[1] + math.sin(a) * 0.48, 0.11), 0.022, m['gunmetal'], verts=8)
        kit.box((hub[0] + math.cos(a) * 0.48, hub[1] + math.sin(a) * 0.48, 0.10), (0.12, 0.12, 0.03),
                m['gunmetal'], bevel=0.01)
    kit.cyl(hub, 0.055, 0.10, m['gunmetal'], verts=12)
    kit.cyl((0, -0.10, 1.05), 0.04, 0.14, m['gunmetal'], verts=12)
    # receiver / barrel pointing -Y
    kit.box((0, -0.26, 1.09), (0.13, 0.62, 0.17), m['gunmetal'], bevel=0.02, seg=2)
    kit.box((0, 0.12, 1.06), (0.10, 0.30, 0.12), m['olive'], bevel=0.02)
    kit.cyl((0, -0.78, 1.11), 0.032, 0.55, m['gunmetal'], verts=12, rot=(math.radians(90), 0, 0))
    kit.cyl((0, -1.09, 1.11), 0.05, 0.13, m['gunmetal'], verts=12, rot=(math.radians(90), 0, 0))
    kit.cyl((0, -0.62, 1.11), 0.048, 0.16, m['gunmetal'], verts=10, rot=(math.radians(90), 0, 0))
    # top cover / feed tray + ammo box
    kit.box((0, -0.30, 1.20), (0.11, 0.30, 0.06), m['olive'], bevel=0.012)
    kit.box((0.20, -0.28, 0.98), (0.14, 0.26, 0.20), m['olive'], bevel=0.015)
    for i in range(4):
        kit.box((0.12 + i * 0.025, -0.22 + i * 0.055, 1.14), (0.05, 0.03, 0.025), m['yellow'])
    kit.box((0, -0.26, 0.99), (0.07, 0.10, 0.22), m['black'], rot=(0.25, 0, 0))
    # sight
    kit.box((0.09, -0.32, 1.17), (0.045, 0.12, 0.05), m['gunmetal'], bevel=0.008)
    # ammo crates near the entrance
    kit.box((-0.95, -0.65, 0.32), (0.55, 0.34, 0.28), m['olive'], bevel=0.02, rot=(0, 0, 0.4))
    kit.box((-1.02, -0.72, 0.58), (0.50, 0.30, 0.22), m['wood_dark'], bevel=0.02, rot=(0, 0, 0.25))
    kit.box((0.85, -0.80, 0.28), (0.48, 0.30, 0.24), m['wood_dark'], bevel=0.02, rot=(0, 0, -0.3))
    # small camo tarp over the rear bags
    def tarp(u, v):
        x = (u - 0.5) * 2.4
        y = (v - 0.5) * 1.5 + 0.7
        z = 0.88 - 0.30 * math.sin(math.pi * u) * math.sin(math.pi * v) + 0.05 * math.sin(u * 13 + v * 5)
        return (x, y, z)
    kit.grid_sheet(10, 7, 2.4, 1.5, tarp, m['olive'])


# ---------------------------------------------------------------- 7. bunker
def build_bunker(kit):
    m = mats()
    # earth berm body (trapezoid prism extruded along Y)
    prof = [(-2.45, 0.0), (2.45, 0.0), (2.0, 1.55), (-2.0, 1.70)]
    kit.prism(prof, 3.5, m['earth'], plane='XZ', bevel=0.04)
    # dark interior backing
    kit.box((0, -1.70, 0.95), (3.3, 0.06, 1.0), m['black'])
    # front log wall (horizontal logs) with firing slit gap
    for z in (0.18, 0.46, 0.74):
        kit.cyl((0, -1.82, z), 0.135, 3.9, m['wood_dark'], verts=12, rot=(0, math.radians(90), 0))
    for z in (1.24, 1.50):
        kit.cyl((0, -1.82, z), 0.135, 3.9, m['wood'], verts=12, rot=(0, math.radians(90), 0))
    # slit framing posts
    for sx in (-1, 1):
        kit.box((sx * 1.25, -1.84, 0.99), (0.16, 0.22, 0.36), m['wood_dark'], bevel=0.03)
    kit.box((0, -1.80, 1.06), (2.5, 0.16, 0.08), m['wood_dark'], bevel=0.02)
    # roof logs (across X) + earth cover
    for i in range(7):
        y = -1.45 + i * 0.47
        kit.cyl((0, y, 1.72 + 0.03 * i), 0.125, 4.0, m['wood'], verts=12, rot=(0, math.radians(90), 0))
    kit.box((0, 0.05, 2.02), (3.9, 3.3, 0.22), m['earth'], bevel=0.12, seg=2)
    # sandbags at front corners + step
    for sx in (-1, 1):
        for k in range(2):
            sandbag(kit, m, (sx * 1.95, -1.55, 0.12 + k * 0.19), 0.1 * sx, size=(0.62, 0.36, 0.2))
    kit.box((0, -1.98, 0.12), (1.2, 0.4, 0.24), m['earth'], bevel=0.04)
    # steel door on right side (+X)
    kit.box((2.02, 0.6, 0.82), (0.10, 0.92, 1.55), m['steel'], bevel=0.02)
    kit.box((2.08, 0.6, 0.82), (0.04, 0.16, 1.35), m['hazard'])
    kit.torus((2.12, 0.86, 0.86), 0.07, 0.014, m['gunmetal'], rot=(0, math.radians(90), 0),
              maj_seg=10, min_seg=6)
    # roof periscope + antenna
    kit.cyl((-1.1, -0.7, 2.22), 0.07, 0.35, m['gunmetal'], verts=10)
    kit.box((-1.1, -0.78, 2.40), (0.16, 0.14, 0.10), m['gunmetal'], bevel=0.015)
    kit.tube((1.35, 1.1, 2.0), (1.35, 1.1, 3.9), 0.022, m['gunmetal'], verts=6)
    kit.cyl((1.35, 1.1, 3.88), 0.05, 0.06, m['yellow'], verts=8)
    # camo net patch draped over roof
    def net(u, v):
        return ((u - 0.5) * 3.4, (v - 0.5) * 2.6, 2.20 - 0.30 * math.sin(math.pi * u) * math.sin(math.pi * v) + 0.04 * math.sin(u * 15 + v * 9))
    kit.grid_sheet(12, 9, 3.4, 2.6, net, m['camonet'])
    # ammo crate by door
    kit.box((2.2, -0.35, 0.28), (0.5, 0.32, 0.26), m['olive'], bevel=0.02, rot=(0, 0, 0.2))


# ---------------------------------------------------------------- 8. concrete bunker
def build_concrete_bunker(kit):
    m = mats()
    # octagonal base slab
    kit.cyl((0, 0, 0.16), 2.75, 0.32, m['concrete'], verts=8, rot=(0, 0, math.radians(22.5)), bevel=0.03)
    # octagonal walls (slight inward taper)
    kit.cyl((0, 0, 1.14), 2.15, 1.65, m['concrete'], verts=8, rot=(0, 0, math.radians(22.5)),
            radius2=1.98, bevel=0.03)
    # roof slab + cap
    kit.cyl((0, 0, 2.08), 2.38, 0.30, m['concrete_dark'], verts=8, rot=(0, 0, math.radians(22.5)),
            bevel=0.03)
    kit.cyl((0, 0, 2.30), 1.55, 0.14, m['concrete'], verts=8, rot=(0, 0, math.radians(22.5)),
            bevel=0.02)
    # firing slits on three front faces (octagon face centers at 22.5 + 45k degrees)
    for deg in (-67.5, -112.5, -90.0):
        ar = math.radians(deg)
        # face radius for octagon with circumradius 2.06 -> apothem ~ 1.90
        rr = 1.86
        cx, cy = math.cos(ar) * rr, math.sin(ar) * rr
        # place only for real faces: -90 is a corner; use -67.5, -112.5, -22.5, -157.5
    for deg in (-67.5, -112.5, -22.5, -157.5):
        ar = math.radians(deg)
        rr = 1.90
        cx, cy = math.cos(ar) * rr, math.sin(ar) * rr
        rotz = ar + math.pi / 2
        kit.box((cx, cy, 1.42), (1.05, 0.32, 0.24), m['black'], rot=(0, 0, rotz))
        kit.box((cx * 1.01, cy * 1.01, 1.42), (1.30, 0.14, 0.42), m['concrete_dark'],
                bevel=0.02, rot=(0, 0, rotz))
        # slit opening re-cut as dark front plate slightly outside
        ox, oy = math.cos(ar) * (rr + 0.09), math.sin(ar) * (rr + 0.09)
        kit.box((ox, oy, 1.42), (1.0, 0.04, 0.16), m['black'], rot=(0, 0, rotz))
    # steel door on the back (+Y face at 90 deg -> octagon face center at 67.5/112.5; use +Y corner area)
    kit.box((0, 1.86, 0.92), (1.05, 0.18, 1.5), m['steel'], bevel=0.02)
    kit.box((0, 1.97, 0.92), (0.10, 0.04, 1.32), m['hazard'])
    kit.torus((0.34, 2.0, 0.95), 0.075, 0.015, m['gunmetal'], rot=(math.radians(90), 0, 0),
              maj_seg=10, min_seg=6)
    # roof vent, periscope, antenna
    kit.cyl((0.75, 0.5, 2.48), 0.15, 0.42, m['steel'], verts=12)
    kit.cyl((0.75, 0.5, 2.72), 0.22, 0.07, m['steel'], verts=12)
    kit.cyl((-0.8, 0.4, 2.46), 0.07, 0.30, m['gunmetal'], verts=10)
    kit.box((-0.8, 0.34, 2.62), (0.2, 0.18, 0.10), m['gunmetal'], bevel=0.015)
    kit.tube((-1.1, -0.9, 2.35), (-1.1, -0.9, 4.6), 0.025, m['gunmetal'], verts=6)
    kit.cyl((-1.1, -0.9, 4.6), 0.055, 0.06, m['yellow'], verts=8)
    # sandbag ring at front
    for i in range(9):
        a = math.radians(-160 + i * 17.5)
        x, y = math.cos(a) * 2.55, math.sin(a) * 2.55
        if y < 0.4:
            sandbag(kit, m, (x, y, 0.12), a + math.pi / 2, size=(0.62, 0.36, 0.20))
            if i % 2 == 0:
                sandbag(kit, m, (x, y, 0.31), a + math.pi / 2, size=(0.58, 0.34, 0.19))
    # ammo crate
    kit.box((1.7, -1.8, 0.25), (0.52, 0.32, 0.28), m['olive'], bevel=0.02, rot=(0, 0, -0.5))


SPECS = [
    ('barbed_wire', build_barbed_wire),
    ('landmine', build_landmine),
    ('camo_net', build_camo_net),
    ('tank_trench', build_tank_trench),
    ('concrete_wall', build_concrete_wall),
    ('mg_nest', build_mg_nest),
    ('bunker', build_bunker),
    ('concrete_bunker', build_concrete_bunker),
]


def main():
    rows = []
    only = os.environ.get('ONLY')
    for name, fn in SPECS:
        if only and name not in only.split(','):
            continue
        rows.append(K.build_asset(name, GROUP, fn, ratio1=0.45, ratio2=0.16))
    if not only:
        K.write_metrics(GROUP, rows)
    print('DONE fortifications:', [r['name'] for r in rows])


if __name__ == '__main__':
    main()
