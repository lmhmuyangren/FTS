"""Defilade-set vehicles (10 procedural PBR vehicles, meters, front -Y, origin ground centre).

    supply_truck    补给卡车   6x6 cargo truck with canvas tilt
    ammo_truck      弹药卡车   6x6 flatbed ammo truck with crates + rear crane
    mbt_leopard     主战坦克   modern MBT: 7 road wheels, wedge turret, 120 mm gun, smoke launchers
    ifv_bradley     步兵战车   tracked IFV: turret, autocannon, twin ATGM launcher
    apc_stryker     装甲车     8x8 wheeled APC with remote weapon station
    spaag_gepard    防空炮车   tracked twin-35mm SPAAG with search / tracking radars
    laser_aa        激光防空车 8x8 truck-based directed-energy air-defence vehicle
    attack_heli     武装直升机 attack helicopter: tandem canopy, stub wings, rocket pods, chin gun
    utility_heli    通用直升机 utility helicopter: wide cabin, 16 m rotor, tail wheel
    excavator       挖掘机     tracked military engineer excavator with articulated arm + bucket

Run: blender -b -t 6 --python tools/blender/generate_defilade_vehicles.py
"""
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib_kit as K  # noqa: E402
from lib_kit import pbr_mat, plain_mat  # noqa: E402

GROUP = 'vehicles'


def mats():
    return {
        'olive': pbr_mat('M_VehOlive', 'olive_paint', metallic=0.30, roughness=0.58, normal_strength=0.9),
        'tan': pbr_mat('M_VehTan', 'tan_paint', metallic=0.30, roughness=0.6, normal_strength=0.9),
        'gray': pbr_mat('M_VehGray', 'gray_paint', metallic=0.35, roughness=0.55, normal_strength=0.9),
        'yellow': pbr_mat('M_VehYellow', 'yellow_paint', metallic=0.25, roughness=0.6),
        'woodland': pbr_mat('M_VehCamoWoodland', 'camo_woodland', metallic=0.25, roughness=0.62, normal_strength=0.9),
        'desert': pbr_mat('M_VehCamoDesert', 'camo_desert', metallic=0.25, roughness=0.64, normal_strength=0.9),
        'dark_camo': pbr_mat('M_VehCamoDark', 'camo_sniper', metallic=0.25, roughness=0.66, normal_strength=0.9),
        'gunmetal': pbr_mat('M_VehGunmetal', 'metal', metallic=0.85, roughness=0.42, normal_strength=1.0),
        'steel': pbr_mat('M_VehSteel', 'painted_metal', metallic=0.4, roughness=0.52, normal_strength=1.0),
        'canvas': pbr_mat('M_VehCanvas', 'canvas_green', roughness=0.9, normal_strength=1.2),
        'hazard': pbr_mat('M_VehHazard', 'hazard', roughness=0.6),
        'black': plain_mat('M_VehRubber', (0.028, 0.028, 0.03), roughness=0.9),
        'glass': plain_mat('M_VehGlass', (0.015, 0.028, 0.04), metallic=0.6, roughness=0.1),
        'dark': plain_mat('M_VehDarkVoid', (0.01, 0.01, 0.01), roughness=0.95),
        'accent': plain_mat('M_TeamAccent', (0.78, 0.80, 0.82), metallic=0.1, roughness=0.35,
                            emission=(0.85, 0.85, 0.85), emission_strength=0.9),
        'lamp': plain_mat('M_VehLamp', (1.0, 0.9, 0.7), emission=(1.0, 0.88, 0.65), emission_strength=4.0),
        'amber': plain_mat('M_VehAmber', (1.0, 0.55, 0.1), emission=(1.0, 0.5, 0.08), emission_strength=3.5),
        'red_light': plain_mat('M_VehRedLight', (1.0, 0.12, 0.08), emission=(1.0, 0.12, 0.08), emission_strength=4.0),
        'laser': plain_mat('M_VehLaserLens', (0.1, 0.8, 1.0), emission=(0.1, 0.8, 1.0), emission_strength=8.0),
        'laser_core': plain_mat('M_VehLaserCore', (0.9, 0.98, 1.0), emission=(0.9, 0.98, 1.0), emission_strength=12.0),
        'white': pbr_mat('M_VehWhite', 'white_paint', roughness=0.55),
    }


# ---------------------------------------------------------------- shared parts
def wheel(kit, m, x, y, z, r, w, tire_mat=None, hub_mat=None, bolts=True, axis='X'):
    """Road wheel with tire, rim, hub and lug bolts.  axis 'X' = rolling along Y."""
    tm = tire_mat or m['black']
    hm = hub_mat or m['olive']
    rot = (0, math.pi / 2, 0) if axis == 'X' else (math.pi / 2, 0, 0)
    kit.cyl((x, y, z), r, w, tm, verts=20, rot=rot, bevel=min(0.05, r * 0.16), seg=2)
    kit.cyl((x, y, z), r * 0.60, w + 0.02, hm, verts=14, rot=rot, bevel=0.015, seg=1)
    kit.cyl((x, y, z), r * 0.22, w + 0.08, m['gunmetal'], verts=10, rot=rot)
    if bolts:
        for k in range(5):
            a = 2 * math.pi * k / 5
            sgn = 1 if x >= 0 else -1
            if axis == 'X':
                kit.cyl((x + sgn * (w * 0.5 + 0.01), y + math.cos(a) * r * 0.42, z + math.sin(a) * r * 0.42),
                        0.03, 0.04, m['gunmetal'], verts=6, rot=rot)
            else:
                kit.cyl((x + math.cos(a) * r * 0.42, y + sgn * (w * 0.5 + 0.01), z + math.sin(a) * r * 0.42),
                        0.03, 0.04, m['gunmetal'], verts=6, rot=rot)


def track_unit(kit, m, x, y0, y1, r, n_wheels, width=0.55, top_z=0.95, wheel_mat=None,
               sprocket=True):
    """One track side: road wheels, drive sprocket / idler, track band + cleats."""
    wm = wheel_mat or m['olive']
    half = width * 0.5
    # road wheels
    for i in range(n_wheels):
        t = i / max(1, n_wheels - 1)
        y = y0 + 0.42 + (y1 - y0 - 0.84) * t
        wheel(kit, m, x, y, r, r, width * 0.82, tire_mat=m['gunmetal'], hub_mat=wm, bolts=False)
        kit.cyl((x + (0.03 if x >= 0 else -0.03) * 0, y, r), r * 0.20, width * 0.86, m['gunmetal'],
                verts=10, rot=(0, math.pi / 2, 0))
    # drive sprocket (rear) + idler (front)
    if sprocket:
        kit.cyl((x, y1 - 0.26, top_z - 0.20), 0.30, width * 0.86, m['gunmetal'], verts=14,
                rot=(0, math.pi / 2, 0), bevel=0.02)
        kit.cyl((x, y0 + 0.30, top_z - 0.20), 0.27, width * 0.86, m['gunmetal'], verts=14,
                rot=(0, math.pi / 2, 0), bevel=0.02)
    # track band: bottom + sloped ends + top run (boxes/beams)
    th = 0.075
    kit.box((x, (y0 + y1) * 0.5, th * 0.5), (width, y1 - y0, th), m['gunmetal'], bevel=0.015)
    kit.beam((x, y0 + 0.02, th * 0.5), (x, y0 + 0.10, top_z), width, th, m['gunmetal'], bevel=0.015)
    kit.beam((x, y1 - 0.02, th * 0.5), (x, y1 - 0.10, top_z), width, th, m['gunmetal'], bevel=0.015)
    kit.box((x, (y0 + y1) * 0.5, top_z), (width * 0.94, y1 - y0 - 0.5, th * 0.8), m['gunmetal'], bevel=0.012)
    # cleats along the bottom run
    n = int((y1 - y0 - 0.3) / 0.34)
    for i in range(n):
        yy = y0 + 0.2 + i * (y1 - y0 - 0.4) / max(1, n - 1)
        kit.box((x, yy, 0.03), (width * 0.98, 0.09, 0.045), m['black'])


def truck_cab(kit, m, body_mat, y_front=-3.55, z_floor=0.95, width=2.3):
    """Forward-control military truck cab: sloped windshield, doors, glass, mirrors."""
    # cab body profile in YZ (front is -Y)
    prof = [(y_front, z_floor), (y_front, z_floor + 1.15), (y_front + 0.28, z_floor + 1.62),
            (y_front + 2.05, z_floor + 1.62), (y_front + 2.05, z_floor)]
    kit.prism(prof, width, body_mat, plane='YZ', bevel=0.09, seg=2)
    # windshield (two panes on the sloped front)
    ws_ang = math.atan2(0.47, 0.28)
    wy, wz = y_front + 0.135, z_floor + 1.385
    for sx in (-0.52, 0.52):
        kit.box((sx, wy - 0.055, wz), (0.94, 0.04, 0.60), m['glass'], rot=(-ws_ang, 0, 0))
        kit.box((sx, wy - 0.03, wz + 0.32), (1.0, 0.05, 0.05), m['gunmetal'], rot=(-ws_ang, 0, 0))
    kit.box((0, wy - 0.06, wz), (0.07, 0.05, 0.62), m['gunmetal'], rot=(-ws_ang, 0, 0))
    # side windows + door seams + handles
    for sx in (-1, 1):
        kit.box((sx * (width / 2 + 0.005), y_front + 1.05, z_floor + 1.15), (0.04, 0.95, 0.52), m['glass'])
        kit.box((sx * (width / 2 + 0.008), y_front + 1.05, z_floor + 0.55), (0.03, 0.04, 0.95), m['gunmetal'])
        kit.box((sx * (width / 2 + 0.008), y_front + 1.56, z_floor + 0.55), (0.03, 0.04, 0.95), m['gunmetal'])
        kit.box((sx * (width / 2 + 0.02), y_front + 1.42, z_floor + 0.78), (0.04, 0.16, 0.05), m['gunmetal'])
        # mirror arm + mirror
        kit.tube((sx * width / 2, y_front + 0.25, z_floor + 1.35), (sx * (width / 2 + 0.28), y_front + 0.15, z_floor + 1.45),
                 0.02, m['gunmetal'], verts=5)
        kit.box((sx * (width / 2 + 0.30), y_front + 0.14, z_floor + 1.42), (0.05, 0.16, 0.26), m['gunmetal'], bevel=0.01)
        # accent stripe on the door
        kit.box((sx * (width / 2 + 0.015), y_front + 1.05, z_floor + 0.80), (0.03, 0.86, 0.08), m['accent'])
    # front: bumper, grille, slats, headlights, hazard
    kit.box((0, y_front - 0.12, z_floor - 0.10), (width + 0.1, 0.24, 0.34), m['steel'], bevel=0.04)
    kit.box((0, y_front - 0.03, z_floor + 0.55), (1.35, 0.06, 0.52), m['gunmetal'], bevel=0.02)
    for i in range(5):
        kit.box((0, y_front - 0.065, z_floor + 0.34 + i * 0.10), (1.25, 0.03, 0.05), m['gunmetal'])
    for sx in (-0.88, 0.88):
        kit.cyl((sx, y_front - 0.02, z_floor + 0.50), 0.125, 0.06, m['lamp'], verts=14, rot=(math.pi / 2, 0, 0))
        kit.torus((sx, y_front - 0.04, z_floor + 0.50), 0.135, 0.02, m['gunmetal'], rot=(math.pi / 2, 0, 0),
                  maj_seg=14, min_seg=5)
    for sx in (-0.7, 0.7):
        kit.torus((sx, y_front - 0.25, z_floor - 0.10), 0.07, 0.018, m['gunmetal'], rot=(math.pi / 2, 0, 0),
                  maj_seg=10, min_seg=5)
    # roof marker lights + sun visor
    kit.box((0, y_front + 0.30, z_floor + 1.66), (width * 0.94, 0.16, 0.06), body_mat, bevel=0.02)
    for sx in (-0.6, -0.2, 0.2, 0.6):
        kit.box((sx, y_front + 0.28, z_floor + 1.70), (0.10, 0.07, 0.045), m['amber'], bevel=0.01)


def truck_chassis(kit, m, y0, y1, width=0.92):
    for sx in (-width / 2, width / 2):
        kit.box((sx, (y0 + y1) * 0.5, 0.80), (0.14, y1 - y0, 0.24), m['gunmetal'], bevel=0.02)
    for i in range(5):
        y = y0 + 0.4 + (y1 - y0 - 0.8) * i / 4
        kit.box((0, y, 0.80), (width, 0.12, 0.18), m['gunmetal'], bevel=0.015)


# ---------------------------------------------------------------- 1. supply truck
def build_supply_truck(kit):
    m = mats()
    truck_chassis(kit, m, -3.4, 3.5)
    truck_cab(kit, m, m['olive'], y_front=-3.55, z_floor=0.98)
    # cargo bed + side boards + tailgate
    kit.box((0, 0.95, 1.05), (2.45, 4.35, 0.16), m['olive'], bevel=0.03)
    for sx in (-1.22, 1.22):
        kit.box((sx, 0.95, 1.36), (0.08, 4.35, 0.50), m['olive'], bevel=0.02)
        for i in range(4):
            kit.box((sx * 1.01, -1.0 + i * 1.28, 1.38), (0.05, 0.10, 0.56), m['gunmetal'])
    kit.box((0, 3.12, 1.36), (2.45, 0.08, 0.50), m['olive'], bevel=0.02)
    kit.box((0, -1.22, 1.36), (2.45, 0.08, 0.50), m['olive'], bevel=0.02)
    # canvas tilt (arched cover)
    arch = [(-1.20, 1.62), (-1.16, 2.55), (-0.72, 2.92), (0.72, 2.92), (1.16, 2.55), (1.20, 1.62)]
    kit.prism(arch, 4.25, m['canvas'], plane='XZ', loc=(0, 0.95, 0), bevel=0.05)
    for i in range(5):
        y = -0.9 + i * 0.9
        kit.box((0, y, 2.945), (1.5, 0.06, 0.06), m['canvas'], bevel=0.015)
        kit.box((-1.175, y, 2.58), (0.06, 0.06, 0.95), m['canvas'], bevel=0.015, rot=(0, 0.16, 0))
        kit.box((1.175, y, 2.58), (0.06, 0.06, 0.95), m['canvas'], bevel=0.015, rot=(0, -0.16, 0))
    # tail canvas roll
    kit.cyl((0, -1.25, 1.68), 0.05, 2.3, m['canvas'], verts=8, rot=(0, math.pi / 2, 0))
    # wheels (6x6): front axle + two rear axles
    for ax_y in (-2.55, 1.50, 2.60):
        for sx in (-1, 1):
            wheel(kit, m, sx * 1.08, ax_y, 0.52, 0.52, 0.36, hub_mat=m['olive'])
            kit.box((sx * 1.12, ax_y, 1.08), (0.42, 1.08, 0.06), m['olive'], bevel=0.02)  # mudguard
    # fuel tank, exhaust stack, spare wheel, antenna, jerrycan
    kit.cyl((-1.14, -1.15, 0.72), 0.26, 1.05, m['olive'], verts=14, rot=(math.pi / 2, 0, 0), bevel=0.02)
    kit.tube((1.05, -1.38, 0.95), (1.05, -1.38, 2.95), 0.055, m['gunmetal'], verts=8)
    kit.cyl((1.05, -1.38, 2.97), 0.075, 0.12, m['gunmetal'], verts=10)
    wheel(kit, m, 0, 3.22, 1.35, 0.47, 0.26, hub_mat=m['olive'], axis='Y')
    kit.tube((-1.0, -1.6, 2.6), (-1.0, -1.6, 4.1), 0.018, m['gunmetal'], verts=5)
    kit.box((-1.18, -0.1, 0.85), (0.20, 0.34, 0.46), m['woodland'], bevel=0.03)
    kit.box((1.18, 2.0, 0.85), (0.2, 0.9, 0.5), m['steel'], bevel=0.03)
    kit.box((0, 3.18, 0.78), (2.3, 0.12, 0.18), m['steel'], bevel=0.02)


# ---------------------------------------------------------------- 2. ammo truck
def build_ammo_truck(kit):
    m = mats()
    truck_chassis(kit, m, -3.3, 3.4)
    truck_cab(kit, m, m['tan'], y_front=-3.45, z_floor=0.98)
    # flatbed deck + drop sides + rear bumper
    kit.box((0, 0.95, 1.02), (2.45, 4.4, 0.14), m['olive'], bevel=0.03)
    for sx in (-1.20, 1.20):
        kit.box((sx, 0.95, 1.27), (0.07, 4.4, 0.36), m['tan'], bevel=0.02)
        for i in range(4):
            kit.box((sx * 1.01, -1.0 + i * 1.3, 1.28), (0.05, 0.10, 0.42), m['gunmetal'])
    kit.box((0, 3.13, 1.27), (2.45, 0.07, 0.36), m['tan'], bevel=0.02)
    kit.box((0, 3.22, 0.82), (2.4, 0.14, 0.2), m['steel'], bevel=0.02)
    kit.box((0, 3.20, 0.95), (2.2, 0.04, 0.14), m['hazard'])
    # ammo crates: 2 rows x 3, stacked 2 high, two types
    for ix, x in enumerate((-0.74, 0.0, 0.74)):
        for iy, y in enumerate((-0.55, 0.45, 1.45)):
            mat = m['woodland'] if (ix + iy) % 2 == 0 else m['olive']
            kit.box((x, y, 1.33), (0.68, 0.86, 0.46), mat, bevel=0.03, seg=2)
            kit.box((x, y - 0.435, 1.33), (0.50, 0.02, 0.12), m['gunmetal'])
            kit.box((x, y - 0.44, 1.33), (0.20, 0.02, 0.26), m['yellow'])
            if (ix + iy) % 3 != 1:
                kit.box((x, y, 1.79), (0.66, 0.84, 0.44), m['woodland'], bevel=0.03, seg=2)
                kit.box((x, y - 0.425, 1.79), (0.20, 0.02, 0.24), m['yellow'])
    # tarp draped over the rear stack
    kit.box((0, 2.05, 1.78), (2.1, 1.2, 0.10), m['canvas'], bevel=0.05, rot=(0.04, 0.02, 0.02))
    # rear crane: column, slew, boom, hydraulic ram, hook + cable
    cx, cy = 0.0, 2.75
    kit.cyl((cx, cy, 1.45), 0.16, 0.75, m['gunmetal'], verts=12)
    kit.box((cx, cy, 1.9), (0.34, 0.34, 0.34), m['yellow'], bevel=0.04)
    kit.beam((cx, cy, 2.05), (cx, cy + 1.6, 3.25), 0.20, 0.2, m['yellow'], bevel=0.03)
    kit.beam((cx, cy, 2.0), (cx, cy + 0.7, 2.6), 0.11, 0.11, m['gunmetal'], bevel=0.02)
    kit.tube((cx, cy + 1.6, 3.2), (cx, cy + 1.6, 2.15), 0.012, m['gunmetal'], verts=4)
    kit.box((cx, cy + 1.6, 2.06), (0.12, 0.08, 0.18), m['hazard'], bevel=0.01)
    kit.torus((cx, cy + 1.6, 3.28), 0.09, 0.02, m['gunmetal'], maj_seg=10, min_seg=5)
    # outrigger legs at rear corners
    for sx in (-1, 1):
        kit.box((sx * 1.15, 2.9, 0.86), (0.16, 0.16, 0.7), m['steel'], bevel=0.02)
        kit.box((sx * 1.15, 2.9, 0.5), (0.3, 0.3, 0.05), m['steel'], bevel=0.01)
    # wheels
    for ax_y in (-2.45, 1.45, 2.55):
        for sx in (-1, 1):
            wheel(kit, m, sx * 1.08, ax_y, 0.52, 0.52, 0.36, hub_mat=m['tan'])
            kit.box((sx * 1.12, ax_y, 1.08), (0.42, 1.08, 0.06), m['tan'], bevel=0.02)
    # fuel tank, exhaust, antenna
    kit.cyl((-1.14, -1.1, 0.72), 0.26, 1.0, m['olive'], verts=14, rot=(math.pi / 2, 0, 0), bevel=0.02)
    kit.tube((1.05, -1.3, 0.95), (1.05, -1.3, 2.95), 0.055, m['gunmetal'], verts=8)
    kit.tube((-1.0, -1.5, 2.6), (-1.0, -1.5, 4.0), 0.018, m['gunmetal'], verts=5)
    kit.box((-1.18, 0.2, 0.86), (0.2, 0.34, 0.46), m['woodland'], bevel=0.03)


# ---------------------------------------------------------------- 3. MBT
def build_mbt_leopard(kit):
    m = mats()
    camo = m['woodland']
    # --- running gear
    for sx in (-1, 1):
        track_unit(kit, m, sx * 1.48, -3.45, 3.35, 0.36, 7, width=0.60, top_z=0.95, wheel_mat=camo)
        # side skirts (5 spaced armour panels)
        for i in range(5):
            kit.box((sx * 1.86, -2.6 + i * 1.26, 1.02), (0.09, 1.18, 1.02), camo, bevel=0.02)
        kit.box((sx * 1.86, -3.25, 1.0), (0.09, 0.50, 0.95), camo, bevel=0.02, rot=(0.25, 0, 0))
        # mud flaps
        kit.box((sx * 1.48, 3.42, 0.55), (0.62, 0.05, 0.9), m['black'], rot=(0.15, 0, 0))
    # --- hull (side profile extruded along X)
    hull = [(-3.55, 0.50), (-3.55, 1.05), (-2.55, 1.52), (2.70, 1.56), (3.40, 1.18), (3.40, 0.50)]
    kit.prism(hull, 2.70, camo, plane='YZ', bevel=0.07, seg=2)
    # upper hull roof plate + engine deck grilles
    kit.box((0, 0.4, 1.575), (2.6, 5.2, 0.08), camo, bevel=0.02)
    for i in range(4):
        kit.box((0, 2.0 + i * 0.28, 1.63), (1.9, 0.18, 0.03), m['gunmetal'])
    # glacis extras: driver hatch, headlights, tow hooks, spare track blocks
    kit.cyl((-0.55, -2.95, 1.56), 0.28, 0.06, camo, verts=14, rot=(-0.52, 0, 0), bevel=0.01)
    for sx in (-1, 1):
        kit.box((sx * 1.05, -3.45, 1.12), (0.28, 0.12, 0.16), m['lamp'], bevel=0.02)
        kit.torus((sx * 0.55, -3.62, 0.72), 0.08, 0.022, m['gunmetal'], rot=(math.pi / 2, 0, 0), maj_seg=10, min_seg=5)
    kit.box((0, -3.60, 0.78), (2.75, 0.14, 0.28), m['gunmetal'], bevel=0.03)
    for i in range(4):
        kit.box((0.0, -3.68, 1.02 + i * 0.0), (2.5, 0.05, 0.05), m['gunmetal'])
    # --- turret
    turret = [(-2.35, 1.60), (-2.60, 2.10), (-1.35, 2.66), (1.10, 2.70), (2.35, 2.46), (2.55, 1.78), (2.15, 1.60)]
    kit.prism(turret, 2.35, camo, plane='YZ', loc=(0, 0.25, 0), bevel=0.09, seg=2)
    # turret roof + basket
    kit.box((0, 0.3, 2.70), (2.1, 2.6, 0.06), camo, bevel=0.02)
    kit.box((0, 2.95, 2.12), (2.1, 0.85, 0.42), camo, bevel=0.04)  # bustle stowage
    kit.box((0.5, 3.05, 2.4), (0.6, 0.55, 0.22), m['olive'], bevel=0.03)
    # gun mantlet + barrel (120 mm, thermal sleeve, bore evacuator, muzzle)
    kit.box((0, -2.72, 2.18), (0.95, 0.62, 0.50), camo, bevel=0.06)
    kit.cyl((0, -3.05, 2.18), 0.135, 0.35, m['gunmetal'], verts=14, rot=(math.pi / 2, 0, 0))
    kit.cyl((0, -4.95, 2.18), 0.085, 3.30, m['gunmetal'], verts=14, rot=(math.pi / 2, 0, 0))
    kit.cyl((0, -4.4, 2.18), 0.125, 2.1, camo, verts=14, rot=(math.pi / 2, 0, 0))  # thermal sleeve
    kit.cyl((0, -5.35, 2.18), 0.155, 0.72, m['gunmetal'], verts=14, rot=(math.pi / 2, 0, 0), bevel=0.03)
    kit.cyl((0, -6.35, 2.18), 0.12, 0.36, m['gunmetal'], verts=14, rot=(math.pi / 2, 0, 0), bevel=0.02)
    kit.cyl((0, -6.55, 2.18), 0.07, 0.08, m['dark'], verts=12, rot=(math.pi / 2, 0, 0))
    # commander cupola + MG, loader hatch
    kit.cyl((0.52, -0.15, 2.86), 0.40, 0.24, camo, verts=16, bevel=0.03)
    kit.cyl((0.52, -0.15, 3.0), 0.30, 0.06, m['gunmetal'], verts=16)
    kit.tube((0.52, -0.35, 3.06), (0.52, -1.15, 3.16), 0.03, m['gunmetal'], verts=6)
    kit.box((0.52, -0.55, 3.06), (0.12, 0.5, 0.1), m['gunmetal'], bevel=0.02)
    kit.box((0.52, -0.95, 3.03), (0.26, 0.2, 0.12), m['olive'], bevel=0.02)
    kit.cyl((-0.55, -0.05, 2.82), 0.34, 0.12, camo, verts=16, bevel=0.02)
    kit.torus((-0.55, -0.05, 2.9), 0.22, 0.025, m['gunmetal'], maj_seg=14, min_seg=5)
    # gunner sight + periscopes
    kit.box((0.42, -1.35, 2.78), (0.32, 0.36, 0.22), m['gunmetal'], bevel=0.03)
    kit.box((0.42, -1.54, 2.78), (0.22, 0.03, 0.16), m['glass'])
    for sx in (-0.75, 0.0, 0.75):
        kit.box((sx, -1.9, 2.70), (0.2, 0.14, 0.09), m['gunmetal'], bevel=0.01)
    # smoke launchers 2 x 4
    for sx in (-1, 1):
        for k in range(4):
            a = math.radians(20 + k * 14)
            kit.cyl((sx * (1.12 + 0.0), -1.55 + k * 0.18, 2.35), 0.062, 0.32, m['gunmetal'],
                    verts=10, rot=(math.radians(62), 0, sx * 0.5))
            kit.cyl((sx * (1.12 + 0.03), -1.62 + k * 0.18, 2.50), 0.066, 0.04, m['black'],
                    verts=10, rot=(math.radians(62), 0, sx * 0.5))
    # antennas + crosswind sensor + accent band
    for sx in (-0.75, 0.75):
        kit.tube((sx, 2.15, 2.55), (sx, 2.35, 4.25), 0.02, m['gunmetal'], verts=5)
    kit.tube((0.0, 1.9, 2.7), (0.0, 1.9, 3.6), 0.025, m['gunmetal'], verts=5)
    kit.cyl((0.0, 1.9, 3.62), 0.05, 0.08, m['gunmetal'], verts=8)
    for sx in (-1, 1):
        kit.box((sx * 1.19, 0.2, 2.2), (0.03, 0.9, 0.14), m['accent'])
    # tow cable along hull side
    kit.tube_path([(-1.68, -2.8, 1.5), (-1.7, -1.5, 1.58), (-1.7, 0.5, 1.6), (-1.7, 2.4, 1.56)], 0.03, m['gunmetal'], sides=6)


# ---------------------------------------------------------------- 4. IFV
def build_ifv_bradley(kit):
    m = mats()
    camo = m['desert']
    for sx in (-1, 1):
        track_unit(kit, m, sx * 1.36, -3.05, 3.0, 0.34, 6, width=0.56, top_z=0.98, wheel_mat=camo)
        for i in range(4):
            kit.box((sx * 1.70, -2.1 + i * 1.35, 1.06), (0.07, 1.28, 0.72), camo, bevel=0.02)
    hull = [(-3.25, 0.45), (-3.25, 1.05), (-2.55, 1.95), (-1.2, 2.20), (2.6, 2.20), (3.25, 1.75), (3.25, 0.45)]
    kit.prism(hull, 2.55, camo, plane='YZ', bevel=0.08, seg=2)
    # rear ramp + hatch details
    kit.box((0, 3.27, 1.25), (1.7, 0.07, 1.45), camo, bevel=0.03)
    kit.box((0, 3.31, 1.25), (0.9, 0.03, 0.1), m['gunmetal'])
    # driver hatch + periscopes on front
    kit.box((-0.45, -2.3, 2.05), (0.6, 0.55, 0.08), camo, bevel=0.02, rot=(-0.35, 0, 0))
    for i in range(3):
        kit.box((-0.65 + i * 0.2, -2.68, 1.92), (0.14, 0.08, 0.09), m['glass'], rot=(-0.35, 0, 0))
    # turret
    tur = [(-1.35, 2.15), (-1.20, 2.80), (0.55, 2.92), (1.35, 2.58), (1.35, 2.15)]
    kit.prism(tur, 1.45, camo, plane='YZ', loc=(0, -0.15, 0), bevel=0.07, seg=2)
    # 25 mm autocannon
    kit.box((0.05, -1.55, 2.52), (0.32, 0.36, 0.30), m['gunmetal'], bevel=0.04)
    kit.cyl((0.05, -2.2, 2.52), 0.05, 1.05, m['gunmetal'], verts=10, rot=(math.pi / 2, 0, 0))
    kit.cyl((0.05, -2.75, 2.52), 0.075, 0.22, m['gunmetal'], verts=10, rot=(math.pi / 2, 0, 0))
    kit.cyl((0.05, -1.85, 2.52), 0.085, 0.4, m['steel'], verts=10, rot=(math.pi / 2, 0, 0))
    # twin ATGM launcher box on the left
    kit.box((-0.62, -1.25, 2.85), (0.52, 0.82, 0.52), camo, bevel=0.04)
    for sx in (-0.14, 0.14):
        kit.cyl((-0.62 + sx, -1.68, 2.85), 0.11, 0.08, m['gunmetal'], verts=12, rot=(math.pi / 2, 0, 0))
        kit.cyl((-0.62 + sx, -1.71, 2.85), 0.08, 0.03, m['dark'], verts=12, rot=(math.pi / 2, 0, 0))
    # optics + smoke launchers + antennas
    kit.box((0.38, -0.75, 2.96), (0.30, 0.34, 0.20), m['gunmetal'], bevel=0.03)
    kit.box((0.38, -0.93, 2.96), (0.2, 0.03, 0.13), m['glass'])
    for sx in (-1, 1):
        for k in range(3):
            kit.cyl((sx * 0.86, -0.7 + k * 0.16, 2.55), 0.055, 0.26, m['gunmetal'], verts=8,
                    rot=(math.radians(62), 0, sx * 0.5))
    kit.tube((0.55, 0.85, 2.7), (0.55, 1.0, 4.1), 0.018, m['gunmetal'], verts=5)
    kit.tube((-0.55, 0.85, 2.7), (-0.55, 1.0, 3.8), 0.018, m['gunmetal'], verts=5)
    # hull side stowage + headlights + accent
    for sx in (-1, 1):
        kit.box((sx * 1.31, 0.6, 1.7), (0.12, 1.6, 0.34), camo, bevel=0.03)
        kit.box((sx * 1.08, -2.97, 1.42), (0.26, 0.12, 0.16), m['lamp'], bevel=0.02)
        kit.box((sx * 1.30, -1.5, 1.7), (0.04, 0.8, 0.12), m['accent'])
    kit.box((0, -3.28, 0.78), (2.6, 0.14, 0.24), m['gunmetal'], bevel=0.03)


# ---------------------------------------------------------------- 5. APC (8x8)
def build_apc_stryker(kit):
    m = mats()
    camo = m['tan']
    # hull profile
    hull = [(-3.45, 0.55), (-3.45, 1.08), (-2.75, 1.88), (-1.4, 2.18), (2.5, 2.18), (3.45, 1.88), (3.45, 0.55)]
    kit.prism(hull, 2.35, camo, plane='YZ', bevel=0.10, seg=2)
    # 8 wheels, 4 per side
    for sx in (-1, 1):
        for ax_y in (-2.55, -1.25, 1.05, 2.35):
            wheel(kit, m, sx * 1.26, ax_y, 0.53, 0.53, 0.36, hub_mat=camo)
            kit.box((sx * 1.30, ax_y, 1.12), (0.46, 1.08, 0.06), camo, bevel=0.02)
        # slat-armour hint: vertical bars along the hull side
        for i in range(8):
            kit.box((sx * 1.42, -2.6 + i * 0.72, 1.22), (0.03, 0.05, 0.62), m['gunmetal'])
        kit.box((sx * 1.42, 0.0, 1.52), (0.04, 5.8, 0.04), m['gunmetal'])
        kit.box((sx * 1.42, 0.0, 0.92), (0.04, 5.8, 0.04), m['gunmetal'])
        kit.box((sx * 1.22, 0.9, 1.75), (0.16, 1.4, 0.34), camo, bevel=0.03)
    # front: driver vision blocks, headlights, bumper
    for i in range(3):
        kit.box((-0.45 + i * 0.45, -3.18, 1.82), (0.30, 0.08, 0.10), m['glass'], rot=(-0.5, 0, 0))
    for sx in (-0.95, 0.95):
        kit.box((sx, -3.45, 1.15), (0.30, 0.10, 0.18), m['lamp'], bevel=0.02)
    kit.box((0, -3.55, 0.72), (2.3, 0.16, 0.26), m['gunmetal'], bevel=0.03)
    # roof hatches + rear ramp + periscopes
    for sy in (-0.4, 0.9):
        kit.cyl((0.0, sy, 2.22), 0.34, 0.08, camo, verts=14, bevel=0.02)
    kit.box((0, 3.47, 1.3), (1.7, 0.07, 1.35), camo, bevel=0.03)
    kit.box((0, 3.52, 1.3), (0.9, 0.04, 0.08), m['gunmetal'])
    # RWS (remote weapon station)
    kit.cyl((0, -0.45, 2.28), 0.24, 0.18, m['gunmetal'], verts=12)
    kit.box((0, -0.45, 2.56), (0.62, 0.66, 0.36), camo, bevel=0.04)
    kit.box((0, -0.72, 2.60), (0.28, 0.32, 0.22), m['gunmetal'], bevel=0.03)
    kit.cyl((0, -1.35, 2.58), 0.04, 0.95, m['gunmetal'], verts=8, rot=(math.pi / 2, 0, 0))
    kit.cyl((0, -1.86, 2.58), 0.055, 0.16, m['gunmetal'], verts=8, rot=(math.pi / 2, 0, 0))
    kit.box((0.24, -0.85, 2.70), (0.22, 0.26, 0.18), m['gunmetal'], bevel=0.02)
    kit.box((0.24, -0.99, 2.70), (0.15, 0.03, 0.11), m['glass'])
    kit.box((-0.25, -0.55, 2.74), (0.2, 0.34, 0.2), m['olive'], bevel=0.02)
    # antennas + accent + tow cable
    for sx in (-0.6, 0.6):
        kit.tube((sx, 2.4, 2.18), (sx, 2.5, 3.9), 0.018, m['gunmetal'], verts=5)
    for sx in (-1, 1):
        kit.box((sx * 1.18, -1.6, 1.62), (0.04, 0.9, 0.14), m['accent'])
    kit.box((-1.22, 2.6, 1.7), (0.14, 0.9, 0.42), camo, bevel=0.03)


# ---------------------------------------------------------------- 6. SPAAG
def build_spaag_gepard(kit):
    m = mats()
    camo = m['woodland']
    for sx in (-1, 1):
        track_unit(kit, m, sx * 1.44, -3.2, 3.1, 0.35, 7, width=0.58, top_z=0.95, wheel_mat=camo)
        for i in range(5):
            kit.box((sx * 1.80, -2.55 + i * 1.25, 1.0), (0.08, 1.16, 0.92), camo, bevel=0.02)
    hull = [(-3.45, 0.48), (-3.45, 1.02), (-2.60, 1.52), (2.75, 1.56), (3.35, 1.18), (3.35, 0.48)]
    kit.prism(hull, 2.62, camo, plane='YZ', bevel=0.07, seg=2)
    kit.box((0, 0.4, 1.575), (2.5, 5.1, 0.08), camo, bevel=0.02)
    for i in range(3):
        kit.box((0, 2.15 + i * 0.3, 1.63), (1.8, 0.18, 0.03), m['gunmetal'])
    # turret (set back)
    tur = [(-1.85, 1.60), (-1.55, 2.45), (0.85, 2.55), (2.0, 2.22), (2.05, 1.78), (1.6, 1.60)]
    kit.prism(tur, 2.55, camo, plane='YZ', loc=(0, 0.35, 0), bevel=0.08, seg=2)
    # twin 35 mm guns
    for sx in (-0.33, 0.33):
        kit.box((sx, -1.35, 2.12), (0.26, 0.62, 0.36), camo, bevel=0.04)
        kit.cyl((sx, -2.15, 2.12), 0.085, 1.0, m['steel'], verts=12, rot=(math.pi / 2, 0, 0))
        kit.cyl((sx, -3.05, 2.12), 0.055, 1.25, m['gunmetal'], verts=12, rot=(math.pi / 2, 0, 0))
        kit.cyl((sx, -3.75, 2.12), 0.085, 0.28, m['gunmetal'], verts=12, rot=(math.pi / 2, 0, 0), bevel=0.015)
        kit.cyl((sx, -3.90, 2.12), 0.045, 0.08, m['dark'], verts=10, rot=(math.pi / 2, 0, 0))
    # search radar dish at turret rear (flattened ellipsoid + frame)
    kit.tube((0, 1.5, 2.45), (0, 1.95, 2.75), 0.11, m['gunmetal'], verts=8)
    kit.box((0, 2.25, 2.95), (1.5, 0.16, 1.25), m['white'], bevel=0.05)
    kit.sphere((0, 2.4, 2.95), 1.0, m['white'], seg=16, rings=8, scale=(0.95, 0.16, 0.78))
    for i in range(4):
        kit.box((-0.55 + i * 0.37, 2.52, 2.95), (0.04, 0.06, 1.25), m['gunmetal'])
    # tracking radar on turret roof front
    kit.cyl((0, -0.45, 2.72), 0.15, 0.28, m['gunmetal'], verts=10)
    kit.box((0, -0.45, 3.0), (0.75, 0.16, 0.62), m['white'], bevel=0.04, rot=(-0.25, 0, 0))
    kit.sphere((0, -0.4, 3.08), 0.5, m['white'], seg=14, rings=8, scale=(0.82, 0.22, 0.66))
    # hatches, optics, smoke launchers, antennas, accent
    kit.cyl((0.55, 0.3, 2.6), 0.32, 0.1, camo, verts=14, bevel=0.02)
    kit.cyl((-0.55, 0.3, 2.6), 0.32, 0.1, camo, verts=14, bevel=0.02)
    kit.box((0.42, -0.8, 2.6), (0.3, 0.34, 0.2), m['gunmetal'], bevel=0.03)
    kit.box((0.42, -0.98, 2.6), (0.2, 0.03, 0.13), m['glass'])
    for sx in (-1, 1):
        for k in range(4):
            kit.cyl((sx * 1.18, -0.4 + k * 0.18, 2.35), 0.06, 0.3, m['gunmetal'], verts=8,
                    rot=(math.radians(62), 0, sx * 0.5))
        kit.tube((sx * 0.7, 1.9, 2.3), (sx * 0.7, 2.1, 3.9), 0.018, m['gunmetal'], verts=5)
        kit.box((sx * 1.24, 0.4, 1.85), (0.04, 0.8, 0.13), m['accent'])
        kit.box((sx * 1.05, -3.38, 1.1), (0.26, 0.12, 0.16), m['lamp'], bevel=0.02)
    kit.box((0, -3.5, 0.76), (2.65, 0.14, 0.26), m['gunmetal'], bevel=0.03)


# ---------------------------------------------------------------- 7. laser AA
def build_laser_aa(kit):
    m = mats()
    base = m['gray']
    # 8x8 truck chassis: cab front + flatbed rear
    for sx in (-0.5, 0.5):
        kit.box((sx, 0.2, 0.82), (0.14, 7.0, 0.24), m['gunmetal'], bevel=0.02)
    for i in range(5):
        kit.box((0, -2.8 + i * 1.5, 0.82), (1.0, 0.12, 0.18), m['gunmetal'], bevel=0.015)
    truck_cab(kit, m, base, y_front=-3.6, z_floor=0.98, width=2.35)
    truck_cab_extra = None
    # flatbed
    kit.box((0, 1.35, 1.05), (2.45, 4.55, 0.16), base, bevel=0.03)
    for sx in (-1.22, 1.22):
        kit.box((sx, 1.35, 1.30), (0.07, 4.55, 0.36), base, bevel=0.02)
    kit.box((0, 3.64, 1.30), (2.45, 0.08, 0.36), base, bevel=0.02)
    kit.box((0, 3.64, 1.08), (2.2, 0.04, 0.14), m['hazard'])
    # wheels: 4 axles (8x8)
    for ax_y in (-2.55, -1.35, 1.25, 2.45):
        for sx in (-1, 1):
            wheel(kit, m, sx * 1.10, ax_y, 0.53, 0.53, 0.36, hub_mat=base)
            kit.box((sx * 1.14, ax_y, 1.10), (0.44, 1.08, 0.06), base, bevel=0.02)
    # generator + cooling + capacitor bank on the bed
    for sx in (-0.62, 0.62):
        kit.box((sx, -0.25, 1.55), (1.02, 0.85, 0.78), m['olive'], bevel=0.05, seg=2)
        for k in range(4):
            kit.box((sx - 0.34 + k * 0.22, -0.69, 1.55), (0.12, 0.03, 0.5), m['gunmetal'])
        kit.cyl((sx + 0.3, -0.25, 1.98), 0.2, 0.06, m['gunmetal'], verts=12)
    kit.box((0, 0.55, 1.55), (2.1, 0.25, 0.9), m['steel'], bevel=0.04)  # radiator
    for k in range(5):
        kit.box((-0.85 + k * 0.425, 0.55, 1.55), (0.06, 0.29, 0.78), m['gunmetal'])
    for sx in (-0.75, 0.75):
        kit.cyl((sx, 1.05, 1.72), 0.17, 0.95, m['olive'], verts=12, bevel=0.02)
        kit.cyl((sx, 1.05, 2.22), 0.10, 0.08, m['gunmetal'], verts=10)
    # laser turret on pedestal
    tx, ty = 0.0, 2.05
    kit.cyl((tx, ty, 1.28), 0.95, 0.36, m['gunmetal'], verts=20, bevel=0.03)
    kit.box((tx, ty, 1.75), (1.75, 1.85, 0.68), base, bevel=0.07, seg=2)
    kit.box((tx, ty, 2.12), (1.1, 1.2, 0.14), m['hazard'], bevel=0.02)
    # emitter barrel pointing -Y, slightly elevated
    elev = 0.16
    kit.box((tx, ty - 0.85, 1.86), (0.85, 0.5, 0.7), m['gunmetal'], bevel=0.05)
    kit.cyl((tx, ty - 1.65, 1.95 + elev), 0.34, 2.05, base, verts=20, rot=(math.pi / 2 - elev, 0, 0), bevel=0.03)
    for i in range(4):
        yy = ty - 1.0 - i * 0.42
        kit.cyl((tx, yy, 1.88 + elev * (i + 0.6)), 0.40, 0.10, m['gunmetal'], verts=20,
                rot=(math.pi / 2 - elev, 0, 0), bevel=0.015)
    # lens assembly
    lens_y = ty - 2.72
    lens_z = 1.95 + elev * 2.35
    kit.cyl((tx, lens_y, lens_z), 0.31, 0.06, m['laser'], verts=20, rot=(math.pi / 2 - elev, 0, 0))
    kit.cyl((tx, lens_y - 0.025, lens_z), 0.17, 0.04, m['laser_core'], verts=16, rot=(math.pi / 2 - elev, 0, 0))
    kit.torus((tx, lens_y + 0.04, lens_z), 0.32, 0.035, m['gunmetal'], rot=(math.pi / 2 - elev, 0, 0), maj_seg=20, min_seg=6)
    # side targeting optics + radar panel + cooling fan + cables
    kit.box((tx + 0.75, ty - 0.55, 2.02), (0.34, 0.6, 0.34), m['gunmetal'], bevel=0.04)
    kit.box((tx + 0.75, ty - 0.86, 2.02), (0.22, 0.03, 0.2), m['laser'])
    kit.cyl((tx - 0.6, ty + 0.25, 2.35), 0.09, 0.5, m['gunmetal'], verts=8)
    kit.box((tx - 0.6, ty + 0.25, 2.68), (0.85, 0.12, 0.55), m['white'], bevel=0.03, rot=(-0.2, 0, 0.3))
    for i, sx in enumerate((-0.55, 0.55)):
        pts = [(sx, 1.05, 2.25), (sx, 1.4, 2.12), (sx * 0.8, 1.75, 1.95)]
        kit.tube_path(pts, 0.04, m['black'], sides=6)
    # antenna + accent
    kit.tube((1.0, 3.4, 1.2), (1.0, 3.4, 3.6), 0.018, m['gunmetal'], verts=5)
    for sx in (-1, 1):
        kit.box((sx * 1.20, 1.35, 1.36), (0.03, 0.9, 0.14), m['accent'])


# ---------------------------------------------------------------- helicopters
def rotor_blades(kit, m, hub, n, length, chord=0.42, mat=None, phase=0.0, droop=0.03, thickness=0.05):
    mt = mat or m['gunmetal']
    for i in range(n):
        a = phase + i * 2 * math.pi / n
        dx, dy = math.cos(a), math.sin(a)
        tip = (hub[0] + dx * length * 0.5, hub[1] + dy * length * 0.5, hub[2] - droop)
        kit.beam(hub, tip, chord, thickness, mt, bevel=0.012, rot_z=a)
        kit.box((hub[0] + dx * length * 0.16, hub[1] + dy * length * 0.16, hub[2] - droop * 0.18),
                (chord * 0.9, chord * 0.7, thickness * 1.6), mt, bevel=0.02, rot=(0, 0, a))


def build_attack_heli(kit):
    m = mats()
    body = m['dark_camo']
    # main fuselage (narrow) + canopy
    kit.box((0, -2.2, 2.62), (1.32, 5.2, 1.45), body, bevel=0.28, seg=3)
    kit.prism([(-6.15, 2.25), (-5.55, 2.55), (-4.4, 3.02), (-1.6, 3.18), (-1.6, 2.15), (-4.4, 2.02)], 1.05,
              body, plane='YZ', bevel=0.14, seg=2)
    # tandem canopy (glass) + frame
    kit.sphere((0, -4.25, 2.72), 0.62, m['glass'], seg=16, rings=10, scale=(0.82, 1.9, 0.86))
    for i, yy in enumerate((-4.85, -4.2, -3.55)):
        kit.torus((0, yy, 2.72), 0.5, 0.035, m['gunmetal'], rot=(math.pi / 2, 0, 0), maj_seg=14, min_seg=5,
                  scale=(0.82, 1.0, 0.86))
    # nose sensor turret + chin gun
    kit.sphere((0, -5.95, 2.25), 0.3, m['gunmetal'], seg=12, rings=8)
    kit.cyl((0, -6.2, 2.25), 0.16, 0.08, m['glass'], verts=12, rot=(math.pi / 2, 0, 0))
    kit.cyl((0, -5.05, 1.86), 0.14, 0.3, m['gunmetal'], verts=10)
    kit.tube((0, -5.2, 1.82), (0, -6.55, 1.78), 0.045, m['gunmetal'], verts=8)
    kit.cyl((0, -6.55, 1.78), 0.06, 0.16, m['gunmetal'], verts=8, rot=(math.pi / 2, 0, 0))
    # engine nacelles + exhausts
    for sx in (-0.82, 0.82):
        kit.box((sx, -0.55, 2.92), (0.62, 2.0, 0.64), body, bevel=0.12, seg=2)
        kit.cyl((sx * 1.05, 0.62, 3.02), 0.17, 0.55, m['gunmetal'], verts=12, rot=(math.radians(70), 0, sx * 0.35), bevel=0.02)
        kit.cyl((sx * 1.12, 0.84, 3.1), 0.14, 0.06, m['dark'], verts=12, rot=(math.radians(70), 0, sx * 0.35))
    # stub wings + rocket pods (2) + Hellfire racks (2)
    for sx in (-1, 1):
        kit.box((sx * 1.55, -1.95, 2.38), (2.2, 0.86, 0.14), body, bevel=0.04)
        # inner pylon + rocket pod
        kit.box((sx * 1.25, -2.0, 2.18), (0.12, 0.62, 0.34), m['gunmetal'], bevel=0.02)
        kit.cyl((sx * 1.25, -2.75, 2.02), 0.235, 1.35, m['olive'], verts=16, rot=(math.pi / 2, 0, 0), bevel=0.05)
        for k in range(7):
            ax = (k % 3 - 1) * 0.11
            az = (k // 3 - 1) * 0.11
            if k == 6:
                ax = az = 0.0
            kit.cyl((sx * 1.25 + ax, -3.42, 2.02 + az), 0.045, 0.04, m['dark'], verts=8, rot=(math.pi / 2, 0, 0))
        # outer pylon + Hellfire quad rack
        kit.box((sx * 1.92, -2.0, 2.18), (0.12, 0.52, 0.30), m['gunmetal'], bevel=0.02)
        kit.box((sx * 1.92, -2.25, 2.03), (0.48, 0.7, 0.08), m['gunmetal'], bevel=0.02)
        for k in range(4):
            px = sx * 1.92 + ((k % 2) - 0.5) * 0.26
            pz = 1.93 if k < 2 else 1.74
            kit.cyl((px, -2.6, pz), 0.07, 1.05, m['olive'], verts=10, rot=(math.pi / 2, 0, 0), bevel=0.015)
            kit.sphere((px, -3.14, pz), 0.07, m['gunmetal'], seg=8, rings=6)
    # main rotor mast, hub, Longbow radar dome, 4 blades
    kit.cyl((0, -1.9, 3.5), 0.16, 0.6, m['gunmetal'], verts=12)
    kit.cyl((0, -1.9, 3.86), 0.36, 0.22, m['gunmetal'], verts=14, bevel=0.03)
    kit.sphere((0, -1.9, 4.14), 0.30, m['gunmetal'], seg=12, rings=8, scale=(1, 1, 0.75))
    rotor_blades(kit, m, (0, -1.9, 3.94), 4, 14.2, chord=0.52, mat=m['dark'], phase=math.radians(18), droop=0.18)
    # tail boom + fin + stabilator + tail rotor
    kit.box((0, 4.1, 2.92), (0.52, 5.0, 0.56), body, bevel=0.13, seg=2)
    kit.prism([(6.2, 2.64), (6.95, 2.9), (7.05, 4.45), (6.55, 4.45)], 0.14, body, plane='YZ', bevel=0.04)
    kit.box((0, 6.5, 3.05), (2.7, 0.55, 0.08), body, bevel=0.02)
    # tail rotor on +X side (vertical plane YZ)
    kit.cyl((0.24, 6.78, 3.72), 0.10, 0.28, m['gunmetal'], verts=10, rot=(0, math.pi / 2, 0))
    for k in range(4):
        a = math.radians(45 + k * 90)
        kit.beam((0.34, 6.78, 3.72), (0.34, 6.78 + math.cos(a) * 1.55, 3.72 + math.sin(a) * 1.55), 0.04, 0.24, m['dark'], bevel=0.01)
    # landing gear (2 main + tail wheel) & struts
    for sx in (-1, 1):
        wheel(kit, m, sx * 1.05, -3.35, 0.30, 0.30, 0.16, hub_mat=m['gunmetal'], axis='X')
        kit.tube((sx * 1.0, -3.35, 1.95), (sx * 1.05, -3.35, 0.5), 0.05, m['gunmetal'], verts=6)
        kit.tube((sx * 0.55, -3.2, 2.0), (sx * 1.05, -3.35, 0.45), 0.035, m['gunmetal'], verts=6)
    wheel(kit, m, 0, 6.1, 0.20, 0.2, 0.12, hub_mat=m['gunmetal'], axis='X')
    kit.tube((0, 6.1, 2.7), (0, 6.1, 0.35), 0.04, m['gunmetal'], verts=6)
    # antennas + accent + pitot
    kit.tube((0, 1.5, 3.2), (0, 1.6, 4.3), 0.015, m['gunmetal'], verts=5)
    kit.box((0, 6.9, 3.5), (0.16, 0.04, 0.5), m['accent'])
    kit.tube((0.4, -5.9, 2.6), (0.4, -6.5, 2.6), 0.012, m['gunmetal'], verts=4)


def build_utility_heli(kit):
    m = mats()
    body = m['olive']
    # wide cabin fuselage + sloped nose
    kit.box((0, -1.7, 2.55), (1.95, 4.3, 2.05), body, bevel=0.34, seg=3)
    kit.prism([(-5.0, 1.95), (-4.75, 2.75), (-3.7, 3.32), (-1.4, 3.5), (-1.4, 1.55), (-3.9, 1.55)], 1.55,
              body, plane='YZ', bevel=0.28, seg=3)
    # cockpit windshield (2 panes) + side cockpit windows
    for sx in (-0.42, 0.42):
        kit.box((sx, -4.32, 2.9), (0.72, 0.06, 0.72), m['glass'], rot=(-0.62, 0, sx * -0.12))
    kit.box((0, -4.34, 2.9), (0.08, 0.08, 0.76), m['gunmetal'], rot=(-0.62, 0, 0))
    # cabin windows + sliding door + black opening
    for sx in (-1, 1):
        for i, yy in enumerate((-2.8, -1.9, -0.9, 0.05)):
            kit.box((sx * 0.985, yy, 2.75), (0.04, 0.56, 0.5), m['glass'], bevel=0.01)
        kit.box((sx * 0.99, -1.15, 2.35), (0.03, 1.0, 1.5), m['gunmetal'])
        kit.box((sx * 1.0, -1.15, 2.45), (0.04, 0.82, 1.15), m['dark'])
        kit.box((sx * 1.0, -1.15, 2.4), (0.05, 0.08, 1.25), m['body'] if False else body)
    # engine housing on roof + exhausts
    kit.box((0, -0.55, 3.72), (1.25, 2.7, 0.72), body, bevel=0.16, seg=2)
    for sx in (-0.5, 0.5):
        kit.cyl((sx, 0.65, 3.85), 0.14, 0.42, m['gunmetal'], verts=10, rot=(math.radians(65), 0, sx * 0.4))
    kit.box((0, 0.9, 3.99), (1.0, 0.18, 0.08), m['gunmetal'])
    # main rotor
    kit.cyl((0, -0.75, 4.15), 0.15, 0.5, m['gunmetal'], verts=12)
    kit.cyl((0, -0.75, 4.45), 0.34, 0.2, m['gunmetal'], verts=14, bevel=0.03)
    rotor_blades(kit, m, (0, -0.75, 4.52), 4, 15.8, chord=0.52, mat=m['gunmetal'], phase=math.radians(30), droop=0.2)
    # tail boom (tapered via boxes) + fin + stabilator + tail rotor
    kit.box((0, 2.4, 2.95), (0.72, 3.6, 0.78), body, bevel=0.16, seg=2)
    kit.box((0, 5.0, 3.12), (0.42, 1.9, 0.52), body, bevel=0.10, seg=2)
    kit.prism([(5.7, 2.9), (6.7, 3.1), (6.85, 4.45), (6.3, 4.45)], 0.14, body, plane='YZ', bevel=0.04)
    kit.box((0, 5.95, 2.88), (2.3, 0.5, 0.07), body, bevel=0.02)
    kit.cyl((0.24, 6.55, 3.78), 0.09, 0.26, m['gunmetal'], verts=10, rot=(0, math.pi / 2, 0))
    for k in range(4):
        a = math.radians(45 + k * 90)
        kit.beam((0.33, 6.55, 3.78), (0.33, 6.55 + math.cos(a) * 1.5, 3.78 + math.sin(a) * 1.5), 0.04, 0.25, m['gunmetal'], bevel=0.01)
    # landing gear: 2 main wheels + tail wheel
    for sx in (-1, 1):
        wheel(kit, m, sx * 1.15, -2.6, 0.36, 0.36, 0.20, hub_mat=m['gunmetal'], axis='X')
        kit.tube((sx * 1.0, -2.6, 1.75), (sx * 1.15, -2.6, 0.6), 0.055, m['gunmetal'], verts=6)
        kit.tube((sx * 0.55, -2.5, 1.8), (sx * 1.1, -2.6, 0.5), 0.035, m['gunmetal'], verts=6)
    wheel(kit, m, 0, 6.0, 0.24, 0.24, 0.14, hub_mat=m['gunmetal'], axis='X')
    kit.tube((0, 6.0, 2.95), (0, 6.0, 0.42), 0.045, m['gunmetal'], verts=6)
    # rescue hoist above right door + antennas + accent + pitot
    kit.cyl((1.15, -1.2, 3.48), 0.10, 0.55, m['gunmetal'], verts=10, rot=(math.pi / 2, 0, 0))
    kit.box((1.08, -1.2, 3.48), (0.24, 0.2, 0.2), m['gunmetal'], bevel=0.02)
    kit.tube((0, 1.9, 3.4), (0, 2.05, 4.55), 0.015, m['gunmetal'], verts=5)
    for sx in (-1, 1):
        kit.box((sx * 1.0, 1.2, 2.5), (0.03, 0.9, 0.16), m['accent'])
    kit.tube((0.5, -4.8, 2.6), (0.5, -5.4, 2.6), 0.012, m['gunmetal'], verts=4)


# ---------------------------------------------------------------- 10. excavator
def build_excavator(kit):
    m = mats()
    body = m['yellow']
    # tracks (2 sides shorter) + undercarriage
    for sx in (-1, 1):
        track_unit(kit, m, sx * 1.02, -2.05, 2.05, 0.26, 5, width=0.56, top_z=0.70, wheel_mat=m['gunmetal'])
    kit.box((0, 0.0, 0.68), (1.75, 2.9, 0.42), m['gunmetal'], bevel=0.05)
    kit.cyl((0, 0.15, 0.98), 0.78, 0.26, m['gunmetal'], verts=20, bevel=0.03)
    # upper structure
    kit.box((0, 0.35, 1.72), (2.0, 2.7, 1.25), body, bevel=0.10, seg=2)
    kit.box((0, 1.95, 1.62), (2.0, 0.85, 1.12), body, bevel=0.10, seg=2)  # counterweight
    kit.box((0, 2.36, 1.55), (1.8, 0.04, 0.3), m['hazard'])
    kit.box((0, 2.36, 1.2), (1.9, 0.08, 0.16), m['gunmetal'])
    # engine hood + exhaust + grilles + tank
    kit.box((0.42, 0.55, 2.42), (1.12, 1.7, 0.22), body, bevel=0.05)
    for i in range(4):
        kit.box((0.42, 0.0 + i * 0.3, 2.54), (0.85, 0.16, 0.03), m['gunmetal'])
    kit.tube((0.7, 1.25, 2.4), (0.7, 1.25, 3.3), 0.06, m['gunmetal'], verts=8)
    kit.cyl((0.7, 1.25, 3.32), 0.085, 0.1, m['gunmetal'], verts=10)
    # cab (left side) with glass
    cab_x, cab_y = -0.62, -0.55
    kit.box((cab_x, cab_y, 2.55), (0.86, 1.35, 1.55), body, bevel=0.06, seg=2)
    kit.box((cab_x, cab_y - 0.66, 2.72), (0.72, 0.05, 1.02), m['glass'])
    kit.box((cab_x - 0.44, cab_y, 2.72), (0.05, 1.12, 0.95), m['glass'])
    kit.box((cab_x + 0.44, cab_y, 2.72), (0.05, 1.12, 0.95), m['glass'])
    for dx in (-0.36, 0.36):
        kit.box((cab_x + dx, cab_y - 0.68, 2.72), (0.05, 0.05, 1.05), m['gunmetal'])
    kit.box((cab_x, cab_y - 0.68, 2.2), (0.78, 0.05, 0.08), m['gunmetal'])
    kit.box((cab_x, cab_y, 3.36), (0.94, 1.44, 0.08), body, bevel=0.03)
    kit.box((cab_x - 0.1, cab_y - 0.9, 2.0), (0.62, 0.06, 0.22), m['gunmetal'], bevel=0.02)  # access step
    # handrails on roof
    for dx in (-0.4, 0.4):
        kit.tube((cab_x + dx, cab_y - 0.55, 3.4), (cab_x + dx, cab_y - 0.55, 3.75), 0.02, m['gunmetal'], verts=5)
    kit.tube((cab_x - 0.4, cab_y - 0.55, 3.75), (cab_x + 0.4, cab_y - 0.55, 3.75), 0.02, m['gunmetal'], verts=5)
    # boom + stick + bucket (articulated on the right of the cab)
    bx = 0.38
    p0 = (bx, -0.95, 1.65)   # boom foot
    p1 = (bx, -2.75, 3.85)   # boom top / stick pivot
    p2 = (bx, -4.55, 1.55)   # stick tip / bucket pivot
    kit.box((bx, -0.85, 1.6), (0.42, 0.5, 0.5), m['gunmetal'], bevel=0.04)
    kit.beam(p0, p1, 0.36, 0.46, body, bevel=0.04)
    kit.tube((bx, p0[1], p0[2]), (bx, p1[1], p1[2]), 0.0, m['gunmetal'], verts=4) if False else None
    kit.cyl((bx, -1.85, 2.78), 0.2, 0.34, m['gunmetal'], verts=12, rot=(0, math.pi / 2, 0))  # boom pivot boss
    kit.cyl((bx, p1[1], p1[2]), 0.17, 0.36, m['gunmetal'], verts=12, rot=(0, math.pi / 2, 0))
    kit.beam(p1, p2, 0.28, 0.36, body, bevel=0.04)
    kit.cyl((bx, p2[1], p2[2]), 0.13, 0.32, m['gunmetal'], verts=12, rot=(0, math.pi / 2, 0))
    # hydraulic cylinders: boom lift + stick
    kit.tube((bx, -1.2, 1.55), (bx, -1.95, 2.65), 0.11, m['gunmetal'], verts=10)
    kit.tube((bx, -1.95, 2.65), (bx, -2.5, 3.35), 0.05, m['steel'], verts=8)
    kit.tube((bx, -2.85, 3.9), (bx, -3.45, 3.2), 0.09, m['gunmetal'], verts=10)
    kit.tube((bx, -3.45, 3.2), (bx, -4.2, 2.2), 0.045, m['steel'], verts=8)
    # bucket (scoop) + teeth + linkage
    buc = [(-0.85, 1.1), (-0.35, 1.55), (0.45, 1.55), (0.8, 0.75), (0.55, 0.2), (-0.7, 0.0), (-1.0, 0.55)]
    kit.prism(buc, 0.92, m['gunmetal'], plane='YZ', loc=(bx, -4.75, 0.0), bevel=0.04)
    kit.box((bx, -4.75 - 0.55, 0.16), (0.88, 0.3, 0.07), m['steel'], rot=(0.5, 0, 0))
    for k in range(4):
        kit.box((bx - 0.33 + k * 0.22, -5.35, 0.08), (0.11, 0.34, 0.09), m['steel'], bevel=0.015, rot=(0.45, 0, 0))
    kit.beam((bx, -4.55, 1.55), (bx, -4.95, 1.85), 0.14, 0.16, m['gunmetal'], bevel=0.02)
    # work lights + antenna + accent
    kit.box((cab_x, cab_y - 0.72, 3.42), (0.26, 0.16, 0.12), m['gunmetal'], bevel=0.02)
    kit.box((cab_x, cab_y - 0.81, 3.42), (0.2, 0.03, 0.08), m['lamp'])
    kit.tube((0.96, 1.3, 2.3), (0.96, 1.3, 3.9), 0.018, m['gunmetal'], verts=5)
    kit.box((-1.02, 0.5, 1.72), (0.04, 1.0, 0.14), m['accent'])


SPECS = [
    ('supply_truck', build_supply_truck),
    ('ammo_truck', build_ammo_truck),
    ('mbt_leopard', build_mbt_leopard),
    ('ifv_bradley', build_ifv_bradley),
    ('apc_stryker', build_apc_stryker),
    ('spaag_gepard', build_spaag_gepard),
    ('laser_aa', build_laser_aa),
    ('attack_heli', build_attack_heli),
    ('utility_heli', build_utility_heli),
    ('excavator', build_excavator),
]


def main():
    rows = []
    only = os.environ.get('ONLY')
    for name, fn in SPECS:
        if only and name not in only.split(','):
            continue
        rows.append(K.build_asset(name, GROUP, fn, ratio1=0.45, ratio2=0.16, uv_angle=66.0))
    if not only:
        K.write_metrics(GROUP, rows)
    print('DONE vehicles:', [r['name'] for r in rows])


if __name__ == '__main__':
    main()
