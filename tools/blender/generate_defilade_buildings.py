"""Defilade-set buildings (5 assets).

    outpost         前哨基地   fortified FOB: Hesco perimeter, gate, watchtower, command container, mast, tent
    field_outpost   野战哨所   raised timber observation post with sandbag wall & camo net roof
    research        研究所     two-storey reinforced lab: radome, dish, solar array, generator
    helipad         直升机坪   octagonal concrete pad with H marking, lights, control booth, fuel point
    medical_tent    医疗帐篷   white canvas ridge tent with red crosses, stretcher & supplies

Run: blender -b -t 6 --python tools/blender/generate_defilade_buildings.py
"""
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib_kit as K  # noqa: E402
from lib_kit import alpha_mat, pbr_mat, plain_mat  # noqa: E402

GROUP = 'buildings'


def mats():
    return {
        'concrete': pbr_mat('M_BldConcrete', 'concrete', roughness=0.92, normal_strength=1.2),
        'concrete_dark': pbr_mat('M_BldConcreteDark', 'concrete', roughness=0.92, normal_strength=1.2,
                                 tint=(0.68, 0.68, 0.66)),
        'steel': pbr_mat('M_BldSteel', 'painted_metal', metallic=0.35, roughness=0.55, normal_strength=1.0),
        'olive': pbr_mat('M_BldOlive', 'olive_paint', metallic=0.25, roughness=0.6),
        'tan': pbr_mat('M_BldTan', 'tan_paint', metallic=0.25, roughness=0.62),
        'canvas_green': pbr_mat('M_BldCanvasGreen', 'canvas_green', roughness=0.9, normal_strength=1.3),
        'canvas_white': pbr_mat('M_BldCanvasWhite', 'canvas_white', roughness=0.9, normal_strength=1.3),
        'canvas_khaki': pbr_mat('M_BldSandbag', 'canvas', roughness=0.95, normal_strength=1.4, tint=(0.95, 0.90, 0.76)),
        'hesco': pbr_mat('M_BldHesco', 'canvas_green', roughness=0.92, normal_strength=1.4, tint=(0.88, 0.84, 0.66)),
        'wood': pbr_mat('M_BldWood', 'wood', roughness=0.82, normal_strength=1.2),
        'wood_dark': pbr_mat('M_BldWoodDark', 'wood_dark', roughness=0.84, normal_strength=1.2),
        'earth': pbr_mat('M_BldEarth', 'earth', roughness=0.95, normal_strength=1.4),
        'gunmetal': pbr_mat('M_BldGunmetal', 'metal', metallic=0.85, roughness=0.42),
        'rust': pbr_mat('M_BldRust', 'rust', metallic=0.30, roughness=0.74, normal_strength=1.3),
        'yellow': pbr_mat('M_BldYellow', 'yellow_paint', metallic=0.15, roughness=0.6),
        'white': pbr_mat('M_BldWhite', 'white_paint', roughness=0.55),
        'red': pbr_mat('M_BldRed', 'red_paint', roughness=0.55),
        'hazard': pbr_mat('M_BldHazard', 'hazard', roughness=0.6),
        'camonet': alpha_mat('M_BldCamoNet', 'camonet_rgba', roughness=0.9),
        'glass': plain_mat('M_BldGlass', (0.02, 0.035, 0.045), metallic=0.55, roughness=0.12),
        'black': plain_mat('M_BldDark', (0.012, 0.012, 0.012), roughness=0.95),
        'accent': plain_mat('M_TeamAccent', (0.78, 0.80, 0.82), metallic=0.1, roughness=0.35,
                            emission=(0.85, 0.85, 0.85), emission_strength=0.9),
        'lamp': plain_mat('M_BldLamp', (1.0, 0.86, 0.6), emission=(1.0, 0.84, 0.55), emission_strength=4.0),
        'green_light': plain_mat('M_BldGreenLight', (0.15, 0.95, 0.35), emission=(0.15, 0.95, 0.35), emission_strength=3.5),
        'red_light': plain_mat('M_BldRedLight', (1.0, 0.12, 0.08), emission=(1.0, 0.12, 0.08), emission_strength=4.0),
        'orange_flag': pbr_mat('M_BldFlagOrange', 'yellow_paint', roughness=0.7, tint=(1.0, 0.55, 0.25)),
    }


def sandbag(kit, m, loc, rot, size=(0.62, 0.34, 0.20), mat=None):
    kit.box(loc, size, mat or m['canvas_khaki'], bevel=min(size) * 0.42, seg=2, rot=(0, 0, rot))


def sandbag_line(kit, m, p0, p1, rows=2, bag_w=0.62, mat=None):
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    n = max(1, int(length / (bag_w * 0.95)))
    ang = math.atan2(dy, dx)
    for r in range(rows):
        off = 0.5 if r % 2 else 0.0
        cnt = max(1, n - (1 if r % 2 else 0))
        for i in range(cnt):
            t = (i + 0.5 + (0.25 if r % 2 else 0.0)) / n
            if t > 1.0:
                continue
            x = x0 + dx * t
            y = y0 + dy * t
            sandbag(kit, m, (x, y, 0.13 + r * 0.185), ang + (0.06 if (i + r) % 2 else -0.05), mat=mat)


def sandbag_ring(kit, m, cx, cy, radius, n, rows=2, z0=0.13, arc=(0, 2 * math.pi), mat=None):
    a0, a1 = arc
    for r in range(rows):
        rr = radius - r * 0.06
        nrow = n - (1 if r else 0)
        for i in range(nrow):
            a = a0 + (a1 - a0) * ((i + 0.5 + (0.25 if r % 2 else 0.0)) / max(1, n))
            kit.box((cx + math.cos(a) * rr, cy + math.sin(a) * rr, z0 + r * 0.185),
                    (0.60, 0.34, 0.20), mat or m['canvas_khaki'], bevel=0.11, seg=2,
                    rot=(0, 0, a + math.pi / 2 + (0.06 if (i + r) % 2 else -0.05)))


def window(kit, m, loc, size, rot_z=0.0, frame_mat=None):
    """Framed window: glass pane + 4 steel frame bars, facing -Y in local space."""
    fm = frame_mat or m['steel']
    w, h = size
    rz = rot_z

    def T(dx, dz, sw, sh, d=0.08):
        ox = dx * math.cos(rz) - 0.0
        px = loc[0] + dx * math.cos(rz)
        py = loc[1] + dx * math.sin(rz)
        kit.box((px, py, loc[2] + dz), (sw, d, sh), fm, bevel=0.012, rot=(0, 0, rz))

    kit.box((loc[0], loc[1], loc[2]), (w, 0.05, h), m['glass'], rot=(0, 0, rz))
    T(0, h / 2, w + 0.12, 0.06)
    T(0, -h / 2, w + 0.12, 0.06)
    T(-w / 2, 0, 0.06, h + 0.12)
    T(w / 2, 0, 0.06, h + 0.12)
    T(0, 0, 0.045, h)  # mullion


def barrel(kit, m, loc, mat=None, r=0.29, h=0.88):
    kit.cyl(loc, r, h, mat or m['olive'], verts=16, bevel=0.02)
    for dz in (-h * 0.28, 0.0, h * 0.28):
        kit.torus((loc[0], loc[1], loc[2] + dz), r + 0.008, 0.018, m['gunmetal'], maj_seg=16, min_seg=5)
    kit.cyl((loc[0], loc[1], loc[2] + h / 2 + 0.01), r * 0.86, 0.03, m['gunmetal'], verts=16)


def crate(kit, m, loc, size=(0.8, 0.55, 0.5), rot=0.0, mat=None):
    w, d, h = size
    kit.box(loc, size, mat or m['wood'], bevel=0.02, seg=2, rot=(0, 0, rot))
    for sx in (-1, 1):
        for sy in (-1, 1):
            kit.box((loc[0] + sx * (w / 2 - 0.03) * math.cos(rot) - sy * (d / 2 - 0.03) * math.sin(rot),
                     loc[1] + sx * (w / 2 - 0.03) * math.sin(rot) + sy * (d / 2 - 0.03) * math.cos(rot),
                     loc[2]), (0.055, 0.055, h + 0.015), m['gunmetal'], bevel=0.008, rot=(0, 0, rot))


def ladder(kit, m, x, y, z0, z1, mat=None, width=0.42):
    mt = mat or m['steel']
    for sx in (-width / 2, width / 2):
        kit.tube((x + sx, y, z0), (x + sx, y, z1), 0.025, mt, verts=6)
    steps = max(2, int((z1 - z0) / 0.3))
    for i in range(steps):
        z = z0 + (i + 0.5) * (z1 - z0) / steps
        kit.box((x, y, z), (width, 0.035, 0.03), mt, bevel=0.005)


# ---------------------------------------------------------------- 1. outpost
def build_outpost(kit):
    m = mats()
    # foundation slab
    kit.box((0, 0, 0.14), (11.8, 11.8, 0.28), m['concrete'], bevel=0.06, seg=2)

    # Hesco perimeter (3.0 x 0.85 x 1.55), gap at front centre
    def hesco(x, y, rot=0.0, length=3.0):
        kit.box((x, y, 0.28 + 0.775), (length, 0.85, 1.55), m['hesco'], bevel=0.06, seg=2, rot=(0, 0, rot))
        # wire mesh frame: vertical rods + top/bottom rims
        rz = rot
        for sx in (-length / 2 + 0.06, 0.0, length / 2 - 0.06):
            ox, oy = sx * math.cos(rz), sx * math.sin(rz)
            kit.box((x + ox, y + oy, 1.06), (0.05, 0.90, 0.05), m['gunmetal'], rot=(0, 0, rz))
        kit.box((x, y, 1.82), (length + 0.04, 0.12, 0.07), m['gunmetal'], bevel=0.01, rot=(0, 0, rz))
        kit.box((x, y, 0.31), (length + 0.04, 0.12, 0.07), m['gunmetal'], bevel=0.01, rot=(0, 0, rz))

    for i, x in enumerate((-3.9, -0.8, 2.3)):  # front-left / gate-left / gate-right? adjust below
        pass
    # front (-Y = -5.45): [x -5.0..-1.7] two units, gate gap x -1.6..1.6, right two units
    for x in (-4.3, -1.35):
        hesco(x, -5.35)
    for x in (1.35, 4.3):
        hesco(x, -5.35)
    # back (+5.35)
    for x in (-4.3, -1.35, 1.35, 4.3):
        hesco(x, 5.35)
    # left/right sides (rotated 90)
    for sx in (-5.35, 5.35):
        for y in (-3.5, -0.45, 2.6):
            hesco(sx, y, rot=math.pi / 2, length=3.0)
    # gate frame + boom barrier + guard box
    for sx in (-1, 1):
        kit.box((sx * 1.62, -5.38, 1.6), (0.2, 0.2, 2.7), m['steel'], bevel=0.03)
        kit.box((sx * 1.62, -5.38, 0.36), (0.34, 0.34, 0.16), m['concrete'], bevel=0.02)
    kit.box((0, -5.38, 2.98), (3.5, 0.18, 0.18), m['steel'], bevel=0.02)
    kit.box((0, -5.48, 2.72), (2.6, 0.05, 0.24), m['accent'], bevel=0.01)
    # boom barrier raised 28 deg
    kit.beam((1.75, -5.1, 1.0), (-1.45, -5.1, 1.0 + 1.9 * math.cos(0.5) - 0.0), 0.09, 0.09, m['hazard'], bevel=0.01)
    kit.box((1.72, -5.1, 0.86), (0.3, 0.3, 0.42), m['yellow'], bevel=0.03)
    # guard box
    kit.box((2.35, -4.25, 1.38), (1.25, 1.25, 2.2), m['steel'], bevel=0.05, seg=2)
    window(kit, m, (2.35, -4.88, 1.75), (0.85, 0.62))
    kit.box((2.35, -4.9, 2.1), (1.45, 0.95, 0.1), m['steel'], bevel=0.02)
    kit.box((2.35, -4.25, 2.55), (1.35, 1.35, 0.1), m['olive'], bevel=0.03)
    kit.box((2.35, -4.86, 2.42), (1.0, 0.06, 0.18), m['accent'])
    sandbag_line(kit, m, (1.95, -5.0), (2.8, -4.9), rows=2)

    # command container building at rear-left
    bx, by = -2.55, 1.9
    kit.box((bx, by, 0.44), (5.1, 3.0, 0.32), m['concrete'], bevel=0.04)
    kit.box((bx, by, 2.06), (4.7, 2.6, 2.92), m['steel'], bevel=0.05, seg=2)
    # corrugation ribs on long sides
    for i in range(15):
        x = bx - 2.2 + i * 0.315
        kit.box((x, by - 1.31, 2.06), (0.07, 0.03, 2.6), m['steel'])
        kit.box((x, by + 1.31, 2.06), (0.07, 0.03, 2.6), m['steel'])
    kit.box((bx, by, 3.58), (4.9, 2.8, 0.14), m['olive'], bevel=0.04)
    # door + windows + canopy
    kit.box((bx - 1.35, by - 1.33, 1.62), (1.0, 0.08, 2.08), m['gunmetal'], bevel=0.02)
    kit.box((bx - 1.35, by - 1.38, 1.62), (0.06, 0.03, 1.9), m['glass'])
    window(kit, m, (bx + 0.45, by - 1.32, 2.15), (1.45, 0.7))
    window(kit, m, (bx + 1.75, by - 1.32, 2.15), (0.8, 0.7))
    kit.box((bx - 1.35, by - 1.85, 2.85), (1.9, 1.0, 0.1), m['olive'], bevel=0.02)
    for sx in (-0.85, 0.85):
        kit.tube((bx - 1.35 + sx, by - 2.28, 0.35), (bx - 1.35 + sx, by - 2.28, 2.8), 0.035, m['steel'], verts=6)
    kit.box((bx, by - 1.86, 0.44), (1.9, 0.75, 0.16), m['concrete'], bevel=0.02)
    kit.box((bx, by - 1.33, 3.2), (4.2, 0.07, 0.16), m['accent'])
    # roof kit: AC unit, vent, small radome, antenna
    kit.box((bx + 1.2, by + 0.4, 3.95), (1.15, 0.9, 0.6), m['steel'], bevel=0.04)
    kit.cyl((bx + 1.2, by + 0.4, 4.27), 0.32, 0.05, m['gunmetal'], verts=14)
    kit.torus((bx + 1.2, by + 0.4, 4.3), 0.32, 0.022, m['gunmetal'], maj_seg=16, min_seg=5)
    kit.cyl((bx - 1.4, by + 0.5, 3.8), 0.3, 0.3, m['steel'], verts=12)
    kit.sphere((bx - 1.4, by + 0.5, 4.1), 0.55, m['white'], seg=16, rings=8, scale=(1, 1, 0.55))
    kit.tube((bx + 0.1, by + 0.9, 3.65), (bx + 0.1, by + 0.9, 6.6), 0.03, m['gunmetal'], verts=6)
    for i, z in enumerate((5.3, 5.8, 6.3)):
        kit.box((bx + 0.1, by + 0.9, z), (0.9 - i * 0.15, 0.03, 0.03), m['gunmetal'])
    kit.cyl((bx + 0.1, by + 0.9, 6.62), 0.04, 0.06, m['red_light'], verts=8)

    # watchtower at front-right
    tx, ty = 3.55, -3.3
    for sx in (-1, 1):
        for sy in (-1, 1):
            kit.box((tx + sx * 1.05, ty + sy * 1.05, 2.25), (0.16, 0.16, 4.3), m['steel'], bevel=0.02)
            kit.box((tx + sx * 1.05, ty + sy * 1.05, 0.16), (0.5, 0.5, 0.32), m['concrete'], bevel=0.03)
    for i, z in enumerate((0.8, 2.1, 3.3)):
        kit.beam((tx - 1.05, ty - 1.05, z), (tx + 1.05, ty - 1.05, z + 1.1), 0.06, 0.06, m['steel'])
        kit.beam((tx + 1.05, ty - 1.05, z), (tx - 1.05, ty - 1.05, z + 1.1), 0.06, 0.06, m['steel'])
        kit.beam((tx - 1.05, ty + 1.05, z), (tx - 1.05, ty + 1.05, z + 1.1), 0.06, 0.06, m['steel'])
    kit.box((tx, ty, 4.42), (2.55, 2.55, 0.16), m['wood'], bevel=0.03)
    # railing + sandbag half walls (front + sides)
    for sx in (-1.18, 1.18):
        kit.box((tx + sx, ty, 4.98), (0.05, 2.5, 0.05), m['steel'])
        for sy in (-1.18, 1.18):
            kit.box((tx + sx, ty + sy, 4.8), (0.06, 0.06, 0.72), m['steel'])
    kit.box((tx, ty - 1.18, 4.98), (2.45, 0.05, 0.05), m['steel'])
    for i in range(6):
        sandbag(kit, m, (tx - 1.0 + i * 0.4, ty - 1.14, 4.62), math.pi / 2 + (0.05 if i % 2 else -0.05), size=(0.42, 0.3, 0.18))
        if i % 2 == 0:
            sandbag(kit, m, (tx - 0.85 + i * 0.4, ty - 1.14, 4.79), math.pi / 2, size=(0.42, 0.3, 0.18))
    for sx in (-1.14, 1.14):
        for i in range(5):
            sandbag(kit, m, (tx + sx, ty - 0.9 + i * 0.45, 4.62), 0.05 if i % 2 else -0.05, size=(0.42, 0.3, 0.18))
    # roof posts + pyramid roof
    for sx in (-1.05, 1.05):
        for sy in (-1.05, 1.05):
            kit.box((tx + sx, ty + sy, 5.75), (0.08, 0.08, 1.65), m['steel'], bevel=0.01)
    kit.cyl((tx, ty, 6.75), 1.85, 0.16, m['olive'], verts=4, rot=(0, 0, math.pi / 4), radius2=0.12, bevel=0.02)
    kit.box((tx, ty, 6.6), (2.5, 2.5, 0.1), m['wood'], bevel=0.02)
    # searchlight + antenna + ladder
    kit.box((tx - 0.7, ty - 1.08, 4.78), (0.34, 0.3, 0.28), m['gunmetal'], bevel=0.04)
    kit.cyl((tx - 0.7, ty - 1.25, 4.78), 0.13, 0.06, m['lamp'], verts=14, rot=(math.pi / 2, 0, 0))
    kit.tube((tx + 1.0, ty + 1.0, 4.5), (tx + 1.0, ty + 1.0, 8.2), 0.03, m['gunmetal'], verts=6)
    for i, z in enumerate((7.2, 7.6, 8.0)):
        kit.box((tx + 1.0, ty + 1.0, z), (0.8 - i * 0.12, 0.03, 0.03), m['gunmetal'])
    kit.cyl((tx + 1.0, ty + 1.0, 8.22), 0.04, 0.06, m['red_light'], verts=8)
    ladder(kit, m, tx, ty - 1.36, 0.3, 4.4, mat=m['steel'])

    # canvas tent (rear-right)
    tent_prof = [(-1.75, 0.02), (-1.75, 1.35), (0.0, 2.15), (1.75, 1.35), (1.75, 0.02)]
    kit.prism(tent_prof, 3.2, m['canvas_green'], plane='XZ', loc=(2.55, 2.6, 0), bevel=0.04)
    kit.box((2.55, 2.6, 1.08), (0.1, 3.25, 2.05), m['black'], rot=(0, 0, 0))
    kit.cyl((2.55 + 1.86, 1.0, 1.35), 0.035, 3.2, m['wood_dark'], verts=8, rot=(math.pi / 2, 0, 0))
    for sx in (-1.9, 1.9):
        kit.tube((2.55 + sx, 4.25, 1.32), (2.55 + sx * 1.5, 5.15, 0.05), 0.01, m['canvas_khaki'], verts=4)
        kit.tube((2.55 + sx, 0.95, 1.32), (2.55 + sx * 1.4, 0.1, 0.05), 0.01, m['canvas_khaki'], verts=4)
    kit.box((2.55, 0.95, 1.08), (1.05, 0.06, 1.95), m['black'], rot=(0, 0, 0))
    # fold-back flaps
    kit.box((2.0, 0.92, 1.1), (0.38, 0.05, 1.8), m['canvas_green'], rot=(0, 0.25, 0))
    kit.box((3.1, 0.92, 1.1), (0.38, 0.05, 1.8), m['canvas_green'], rot=(0, -0.25, 0))

    # comms mast (rear-left corner)
    mx, my = -4.5, 3.8
    kit.box((mx, my, 0.5), (1.0, 1.0, 0.45), m['concrete'], bevel=0.04)
    kit.tube((mx, my, 0.7), (mx, my, 8.6), 0.055, m['gunmetal'], verts=8)
    for a in (0, 2.094, 4.189):
        ax, ay = mx + math.cos(a) * 1.5, my + math.sin(a) * 1.5
        kit.tube((mx, my, 6.4), (ax, ay, 0.25), 0.012, m['gunmetal'], verts=4)
        kit.cyl((ax, ay, 0.2), 0.04, 0.4, m['rust'], verts=6)
    for z in (6.9, 7.5, 8.1):
        kit.box((mx, my, z), (1.3, 0.04, 0.04), m['gunmetal'])
        kit.box((mx, my, z), (0.04, 1.3, 0.04), m['gunmetal'])
    kit.cyl((mx, my, 8.62), 0.06, 0.08, m['red_light'], verts=8)
    kit.cyl((mx, my - 0.12, 5.2), 0.34, 0.12, m['white'], verts=16, rot=(math.radians(70), 0, 0.4))

    # flag pole + crates + barrels + generator
    fx, fy = -4.9, -4.3
    kit.tube((fx, fy, 0.2), (fx, fy, 5.2), 0.045, m['steel'], verts=8)
    kit.box((fx + 0.58, fy, 4.75), (1.2, 0.035, 0.7), m['accent'], bevel=0.01, rot=(0, 0, -0.05))
    crate(kit, m, (-3.9, -4.2, 0.62), (0.95, 0.65, 0.62), 0.2)
    crate(kit, m, (-3.95, -4.25, 1.22), (0.7, 0.5, 0.42), 0.05)
    barrel(kit, m, (-2.8, -4.45, 0.72), m['olive'])
    barrel(kit, m, (-2.15, -4.5, 0.72), m['yellow'])
    kit.box((0.6, 4.5, 0.72), (1.5, 0.8, 0.72), m['olive'], bevel=0.04)  # generator
    kit.box((0.6, 4.5, 0.45), (1.6, 0.9, 0.14), m['gunmetal'], bevel=0.03)
    for i in range(4):
        kit.box((-0.05 + i * 0.22, 4.09, 0.75), (0.12, 0.03, 0.36), m['gunmetal'])
    kit.tube((1.35, 4.5, 0.85), (2.4, 4.4, 0.4), 0.03, m['gunmetal'], verts=6)
    # front sandbag positions
    sandbag_line(kit, m, (-1.4, -3.9), (0.6, -3.9), rows=2)
    # accent roof strip on watchtower
    kit.box((tx, ty - 1.30, 6.72), (2.2, 0.05, 0.14), m['accent'])


# ---------------------------------------------------------------- 2. field outpost
def build_field_outpost(kit):
    m = mats()
    # posts + X braces for raised platform
    px = 1.25
    for sx in (-1, 1):
        for sy in (-1, 1):
            kit.box((sx * px, sy * px, 0.82), (0.16, 0.16, 1.64), m['wood_dark'], bevel=0.02)
            kit.box((sx * px, sy * px, 0.08), (0.34, 0.34, 0.16), m['concrete'], bevel=0.03)
    for z in (0.35, 1.15):
        pass
    kit.beam((-px, -px, 0.2), (px, -px, 1.3), 0.09, 0.07, m['wood'], bevel=0.01)
    kit.beam((px, -px, 0.2), (-px, -px, 1.3), 0.09, 0.07, m['wood'], bevel=0.01)
    kit.beam((-px, px, 0.2), (-px, -px, 1.3), 0.08, 0.07, m['wood'], bevel=0.01)
    kit.beam((px, px, 0.2), (px, -px, 1.3), 0.08, 0.07, m['wood'], bevel=0.01)
    kit.beam((-px, -px, 1.2), (px, -px, 1.2), 0.09, 0.09, m['wood_dark'], bevel=0.01)
    kit.beam((-px, px, 1.2), (px, px, 1.2), 0.09, 0.09, m['wood_dark'], bevel=0.01)
    # platform deck
    kit.box((0, 0, 1.72), (2.95, 2.95, 0.14), m['wood'], bevel=0.03)
    for i in range(7):
        kit.box((0, -1.2 + i * 0.4, 1.80), (2.96, 0.04, 0.025), m['wood_dark'])
    # sandbag parapet on 3 sides (front + left + right), 2 rows
    sandbag_line(kit, m, (-1.35, -1.35), (1.35, -1.35), rows=2)
    sandbag_line(kit, m, (-1.35, -1.2), (-1.35, 1.25), rows=2)
    sandbag_line(kit, m, (1.35, -1.2), (1.35, 1.25), rows=2)
    sandbag_line(kit, m, (-1.0, 1.35), (0.4, 1.35), rows=1)
    # camo net roof on 4 thin poles
    for sx in (-1, 1):
        for sy in (-1, 1):
            kit.tube((sx * 1.3, sy * 1.3, 1.78), (sx * 1.3, sy * 1.3, 3.25), 0.03, m['wood_dark'], verts=6)

    def net(u, v):
        x = (u - 0.5) * 3.5
        y = (v - 0.5) * 3.5
        z = 3.32 - 0.38 * math.sin(math.pi * u) * math.sin(math.pi * v) + 0.05 * math.sin(u * 15 + v * 7)
        return (x, y, z)

    kit.grid_sheet(14, 14, 3.5, 3.5, net, m['camonet'])
    # front drape of camo net (hangs over the front sandbags)
    def drape(u, v):
        x = (u - 0.5) * 3.0
        z = 2.9 - v * 1.2 - 0.1 * math.sin(math.pi * u) + 0.04 * math.sin(u * 13 + v * 8)
        y = -1.52 - 0.08 * math.sin(v * 5 + u * 4)
        return (x, y, z)

    kit.grid_sheet(12, 7, 3.0, 1.0, drape, m['camonet'])
    # ladder
    for sx in (-0.22, 0.22):
        kit.beam((sx, -1.6, 0.05), (sx, -1.42, 1.8), 0.05, 0.06, m['wood_dark'])
    for i in range(5):
        t = (i + 0.5) / 5
        kit.box((0, -1.6 + 0.18 * t, 0.08 + 1.7 * t), (0.44, 0.05, 0.04), m['wood_dark'])
    # observation gear: spotting scope on tripod + searchlight + radio
    kit.tube((0.55, -1.0, 1.86), (0.55, -1.0, 2.5), 0.03, m['gunmetal'], verts=6)
    kit.cyl((0.55, -1.02, 2.55), 0.06, 0.5, m['gunmetal'], verts=10, rot=(math.radians(78), 0, 0))
    kit.cyl((0.55, -1.28, 2.55), 0.075, 0.08, m['lamp'], verts=10, rot=(math.radians(78), 0, 0))
    kit.box((-0.55, 0.85, 2.02), (0.55, 0.42, 0.42), m['olive'], bevel=0.03)
    kit.tube((-0.55, 1.05, 2.1), (-0.55, 1.05, 3.5), 0.018, m['gunmetal'], verts=5)
    kit.cyl((-0.55, 1.05, 3.52), 0.035, 0.05, m['yellow'], verts=6)
    # antenna mast beside platform
    kit.tube((1.55, 1.55, 0.05), (1.55, 1.55, 5.0), 0.035, m['gunmetal'], verts=6)
    for i, z in enumerate((4.1, 4.45, 4.8)):
        kit.box((1.55, 1.55, z), (0.8 - i * 0.12, 0.03, 0.03), m['gunmetal'])
    kit.cyl((1.55, 1.55, 5.02), 0.04, 0.06, m['red_light'], verts=6)
    # supplies below/around
    crate(kit, m, (1.85, -0.6, 0.29), (0.8, 0.55, 0.5), 0.3)
    crate(kit, m, (1.92, -0.65, 0.66), (0.6, 0.42, 0.26), 0.1)
    crate(kit, m, (-1.9, 0.7, 0.26), (0.7, 0.5, 0.46), -0.25)
    barrel(kit, m, (-1.95, -0.35, 0.46), r=0.26, h=0.82)
    # flag
    kit.tube((-1.9, -1.25, 0.1), (-1.9, -1.25, 3.6), 0.03, m['steel'], verts=6)
    kit.box((-1.45, -1.25, 3.3), (0.8, 0.03, 0.48), m['accent'], bevel=0.01)


# ---------------------------------------------------------------- 3. research
def build_research(kit):
    m = mats()
    # foundation
    kit.box((0, 0, 0.2), (10.4, 8.4, 0.4), m['concrete'], bevel=0.05, seg=2)
    # ground floor + upper floor (set back)
    kit.box((0, 0, 2.2), (8.8, 6.6, 3.2), m['concrete'], bevel=0.08, seg=2)
    kit.box((0, 0.35, 5.2), (6.8, 5.0, 2.4), m['concrete_dark'], bevel=0.07, seg=2)
    kit.box((0, 0.35, 6.46), (7.2, 5.4, 0.16), m['concrete'], bevel=0.04)
    kit.box((0, 0, 3.86), (9.0, 6.8, 0.14), m['concrete_dark'], bevel=0.04)
    # window bands (front -Y)
    window(kit, m, (-1.6, -3.31, 2.15), (2.6, 1.1))
    window(kit, m, (1.8, -3.31, 2.15), (2.6, 1.1))
    for wx in (-2.1, 0.0, 2.1):
        kit.box((wx, -3.33, 5.25), (1.7, 0.06, 0.95), m['glass'])
        kit.box((wx, -3.34, 5.78), (1.82, 0.09, 0.07), m['steel'])
        kit.box((wx, -3.34, 4.72), (1.82, 0.09, 0.07), m['steel'])
    # side windows
    for sy in (-1.4, 1.4):
        kit.box((-4.42, sy, 2.15), (0.06, 1.6, 0.9), m['glass'])
        kit.box((-4.43, sy, 2.66), (0.09, 1.74, 0.07), m['steel'])
        kit.box((-4.43, sy, 1.64), (0.09, 1.74, 0.07), m['steel'])
        kit.box((4.42, sy, 2.15), (0.06, 1.6, 0.9), m['glass'])
        kit.box((4.43, sy, 2.66), (0.09, 1.74, 0.07), m['steel'])
    # entrance: recessed doors, canopy, columns, steps, accent
    kit.box((0, -3.29, 1.55), (2.3, 0.12, 2.3), m['gunmetal'], bevel=0.02)
    for sx in (-0.56, 0.56):
        kit.box((sx, -3.36, 1.55), (0.96, 0.05, 2.12), m['glass'], bevel=0.01)
        kit.box((sx, -3.39, 1.55), (0.05, 0.03, 2.0), m['steel'])
    kit.box((0, -4.05, 3.15), (3.6, 1.7, 0.16), m['steel'], bevel=0.03)
    for sx in (-1.5, 1.5):
        kit.box((sx, -4.65, 1.75), (0.16, 0.16, 3.0), m['steel'], bevel=0.02)
        kit.box((sx, -4.65, 0.7), (0.5, 0.5, 0.12), m['hazard'], bevel=0.01)
    for i in range(3):
        kit.box((0, -3.65 - i * 0.36, 0.48 - i * 0.13), (3.1, 0.42, 0.15), m['concrete'], bevel=0.02)
    kit.box((0, -3.36, 3.02), (5.4, 0.07, 0.16), m['accent'])
    kit.box((-2.6, -3.36, 2.4), (0.5, 0.06, 0.9), m['accent'])
    # roof details: radome on pedestal, satellite dish, solar array, HVAC, exhausts, antenna
    kit.cyl((-1.8, 0.9, 6.78), 0.5, 0.45, m['steel'], verts=14)
    kit.cyl((-1.8, 0.9, 7.2), 0.16, 0.6, m['steel'], verts=10)
    kit.sphere((-1.8, 0.9, 7.85), 0.95, m['white'], seg=20, rings=10, scale=(1, 1, 0.62))
    kit.torus((-1.8, 0.9, 7.45), 0.93, 0.04, m['steel'], maj_seg=22, min_seg=6)
    # satellite dish on tilted mount (rear-right)
    kit.cyl((2.0, 1.2, 6.75), 0.2, 0.5, m['steel'], verts=10)
    kit.cyl((2.0, 1.25, 7.1), 1.05, 0.34, m['white'], verts=20, radius2=0.35, rot=(math.radians(55), 0, 0.3), bevel=0.02)
    kit.tube((2.0, 1.3, 7.18), (2.0, 2.25, 7.95), 0.025, m['gunmetal'], verts=6)
    kit.sphere((2.0, 2.25, 7.95), 0.08, m['gunmetal'], seg=8, rings=6)
    # solar array (tilted panels)
    for i in range(2):
        kit.box((1.2 + i * 1.15, -1.5, 6.95), (1.0, 2.1, 0.05), m['glass'], rot=(0, 0.42, 0))
        kit.box((1.2 + i * 1.15, -1.5, 6.92), (1.06, 2.16, 0.03), m['gunmetal'], rot=(0, 0.42, 0))
        for sy in (-0.8, 0.8):
            kit.box((1.2 + i * 1.15, -1.5 + sy, 6.78), (0.9, 0.07, 0.16), m['steel'])
    # HVAC + exhausts + vent
    kit.box((-2.9, -1.6, 6.9), (1.2, 1.0, 0.62), m['steel'], bevel=0.04)
    kit.cyl((-2.9, -1.6, 7.23), 0.36, 0.05, m['gunmetal'], verts=14)
    kit.torus((-2.9, -1.6, 7.26), 0.36, 0.025, m['gunmetal'], maj_seg=16, min_seg=5)
    for sx in (3.0, 3.5):
        kit.cyl((sx, -2.2, 6.2), 0.13, 3.2, m['steel'], verts=10)
        kit.cyl((sx, -2.2, 7.82), 0.19, 0.07, m['gunmetal'], verts=10)
    # antenna mast (rear-left)
    kit.tube((-3.1, 2.2, 6.5), (-3.1, 2.2, 10.6), 0.05, m['gunmetal'], verts=8)
    for i, z in enumerate((8.6, 9.2, 9.8, 10.3)):
        kit.box((-3.1, 2.2, z), (1.3 - i * 0.15, 0.04, 0.04), m['gunmetal'])
        kit.box((-3.1, 2.2, z), (0.04, 1.3 - i * 0.15, 0.04), m['gunmetal'])
    kit.cyl((-3.1, 2.2, 10.62), 0.055, 0.07, m['red_light'], verts=8)
    # rooftop railing on setback roof edge
    for i in range(5):
        kit.box((-3.2 + i * 1.6, 2.75, 6.75), (0.05, 0.05, 0.6), m['steel'])
    kit.box((0, 2.75, 7.02), (6.6, 0.05, 0.05), m['steel'])
    # ground-level generator + fuel tank + pipes
    kit.box((4.9, -1.6, 0.95), (1.5, 2.4, 1.1), m['olive'], bevel=0.05, seg=2)
    kit.box((4.9, -1.6, 0.28), (1.7, 2.6, 0.28), m['concrete'], bevel=0.03)
    for i in range(5):
        kit.box((4.14, -2.4 + i * 0.4, 0.95), (0.04, 0.22, 0.7), m['gunmetal'])
    kit.cyl((5.9, -0.6, 0.62), 0.42, 1.7, m['tan'], verts=16, rot=(math.pi / 2, 0, 0), bevel=0.02)
    kit.tube((4.9, -0.9, 1.3), (4.5, -0.9, 2.4), 0.06, m['gunmetal'], verts=6)
    kit.tube((4.55, -0.9, 2.4), (4.45, -0.9, 2.4), 0.06, m['gunmetal'], verts=6)
    # landscaping: sandbags + crates + barrel + bollards
    sandbag_line(kit, m, (-4.6, -3.6), (-2.6, -3.6), rows=2)
    sandbag_line(kit, m, (2.6, -3.6), (4.6, -3.6), rows=2)
    crate(kit, m, (-4.3, 2.6, 0.62), (0.9, 0.6, 0.62), 0.15)
    crate(kit, m, (-4.35, 2.62, 1.14), (0.68, 0.46, 0.38), -0.1)
    barrel(kit, m, (4.2, 2.7, 0.72), m['olive'])
    barrel(kit, m, (4.2, 1.95, 0.72), m['tan'])
    for sx in (-1.15, 1.15):
        kit.cyl((sx, -4.9, 0.4), 0.08, 0.8, m['steel'], verts=8)
        kit.box((sx, -4.9, 0.82), (0.18, 0.18, 0.05), m['yellow'])


# ---------------------------------------------------------------- 4. helipad
def build_helipad(kit):
    m = mats()
    # octagonal concrete pad
    kit.cyl((0, 0, 0.14), 4.75, 0.28, m['concrete'], verts=8, rot=(0, 0, math.pi / 8), bevel=0.04)
    kit.cyl((0, 0, 0.285), 4.25, 0.02, m['concrete_dark'], verts=8, rot=(0, 0, math.pi / 8))
    # yellow perimeter ring + dark landing circle + H marking (stacked cleanly, no z-fighting)
    kit.cyl((0, 0, 0.300), 3.50, 0.020, m['yellow'], verts=40)
    kit.cyl((0, 0, 0.312), 3.26, 0.020, m['concrete_dark'], verts=40)
    kit.box((-0.78, 0, 0.345), (0.48, 2.3, 0.030), m['white'])
    kit.box((0.78, 0, 0.345), (0.48, 2.3, 0.030), m['white'])
    kit.box((0, 0, 0.345), (1.12, 0.46, 0.030), m['white'])
    # perimeter edge lights (8 posts around)
    for i in range(8):
        a = math.radians(22.5 + i * 45)
        x, y = math.cos(a) * 4.45, math.sin(a) * 4.45
        kit.cyl((x, y, 0.36), 0.05, 0.16, m['gunmetal'], verts=8)
        kit.sphere((x, y, 0.47), 0.065, m['green_light'] if i % 2 == 0 else m['lamp'], seg=10, rings=6)
    # hazard corner chevrons at 4 pad corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            kit.box((sx * 3.75, sy * 3.75, 0.31), (0.75, 0.18, 0.03), m['hazard'], rot=(0, 0, sx * sy * math.pi / 4))
    # control booth (front-right corner)
    bx, by = 3.9, -3.9
    kit.box((bx, by, 0.45), (2.2, 2.2, 0.34), m['concrete'], bevel=0.04)
    kit.box((bx, by, 1.55), (1.7, 1.7, 2.1), m['steel'], bevel=0.05, seg=2)
    for rz, px, py in ((0, bx, by - 0.86), (math.pi / 2, bx + 0.86, by), (0, bx, by + 0.86)):
        if rz == 0:
            kit.box((px, py, 1.95), (1.25, 0.05, 0.62), m['glass'])
        else:
            kit.box((px, py, 1.95), (0.05, 1.25, 0.62), m['glass'])
    kit.box((bx, by, 2.66), (2.0, 2.0, 0.12), m['olive'], bevel=0.03)
    kit.box((bx, by - 0.88, 2.5), (1.6, 0.06, 0.14), m['accent'])
    kit.tube((bx + 0.6, by + 0.6, 2.7), (bx + 0.6, by + 0.6, 4.8), 0.03, m['gunmetal'], verts=6)
    kit.cyl((bx + 0.6, by + 0.6, 4.82), 0.04, 0.06, m['red_light'], verts=6)
    kit.box((bx, by - 0.87, 1.15), (0.68, 0.06, 1.02), m['gunmetal'], bevel=0.02)
    sandbag_line(kit, m, (bx - 1.6, by - 1.0), (bx - 0.6, by - 1.25), rows=2)
    # windsock
    wx, wy = -3.7, 3.6
    kit.tube((wx, wy, 0.1), (wx, wy, 4.4), 0.045, m['steel'], verts=8)
    kit.cyl((wx, wy, 0.2), 0.16, 0.2, m['concrete'], verts=10)
    # sock: tapered cone hanging toward +X
    kit.cyl((wx + 0.75, wy, 4.25), 0.16, 0.95, m['orange_flag'], verts=12, radius2=0.26,
            rot=(0, math.radians(78), 0), bevel=0.01)
    kit.torus((wx + 0.24, wy, 4.38), 0.25, 0.018, m['steel'], rot=(0, math.radians(78), 0), maj_seg=14, min_seg=5)
    # fuel point: horizontal tank + barrels + pump + hose
    fx, fy = -3.3, -3.5
    for sx in (-1, 1):
        kit.box((fx, fy + sx * 0.7, 0.36), (1.25, 0.22, 0.5), m['steel'], bevel=0.03)
    kit.cyl((fx, fy, 0.95), 0.58, 2.3, m['tan'], verts=18, rot=(math.pi / 2, 0, 0), bevel=0.03)
    kit.torus((fx, fy - 0.6, 0.95), 0.585, 0.03, m['gunmetal'], rot=(math.pi / 2, 0, 0), maj_seg=18, min_seg=5)
    kit.torus((fx, fy + 0.6, 0.95), 0.585, 0.03, m['gunmetal'], rot=(math.pi / 2, 0, 0), maj_seg=18, min_seg=5)
    kit.box((fx + 0.95, fy - 0.5, 0.8), (0.55, 0.45, 1.1), m['yellow'], bevel=0.04)
    kit.box((fx + 0.95, fy - 0.74, 0.98), (0.34, 0.04, 0.26), m['gunmetal'], bevel=0.01)
    kit.tube_path([(fx + 0.9, fy - 0.25, 0.95), (fx + 0.8, fy + 0.2, 0.7), (fx + 0.7, fy + 0.55, 0.55)], 0.035, m['black'], sides=6)
    barrel(kit, m, (fx + 1.0, fy + 1.1, 0.44), m['olive'], r=0.28, h=0.85)
    barrel(kit, m, (fx + 0.3, fy + 1.35, 0.44), m['yellow'], r=0.28, h=0.85)
    # floodlight mast
    lx, ly = 3.2, 3.4
    kit.tube((lx, ly, 0.1), (lx, ly, 4.8), 0.05, m['steel'], verts=8)
    kit.box((lx, ly, 4.85), (1.3, 0.1, 0.1), m['steel'], bevel=0.01)
    for i, sx in enumerate((-0.5, 0.0, 0.5)):
        kit.box((lx + sx, ly, 4.72), (0.3, 0.24, 0.2), m['gunmetal'], bevel=0.02)
        kit.box((lx + sx, ly - 0.13, 4.72), (0.24, 0.03, 0.14), m['lamp'])
    # tool cart + crates
    crate(kit, m, (1.4, 3.7, 0.4), (0.85, 0.55, 0.5), 0.25)
    crate(kit, m, (1.45, 3.75, 0.78), (0.62, 0.4, 0.24), 0.1)
    kit.box((0.35, 3.8, 0.42), (0.9, 0.55, 0.22), m['steel'], bevel=0.03)
    for sx in (-0.32, 0.32):
        kit.cyl((0.35 + sx, 3.8, 0.16), 0.12, 0.07, m['black'], verts=12, rot=(0, math.pi / 2, 0))


# ---------------------------------------------------------------- 5. medical tent
def build_medical_tent(kit):
    m = mats()
    W, D = 3.2, 4.6  # half width, depth
    # tent body: A-frame ridge profile extruded along Y
    prof = [(-W, 0.04), (-W, 1.45), (0.0, 2.85), (W, 1.45), (W, 0.04)]
    kit.prism(prof, D, m['canvas_white'], plane='XZ', bevel=0.04)
    # ground skirt
    kit.box((0, 0, 0.05), (W * 2 + 0.16, D + 0.1, 0.1), m['canvas_khaki'], bevel=0.02)
    # ridge pole + A-frame end poles
    kit.tube((0, -D / 2 - 0.25, 2.93), (0, D / 2 + 0.25, 2.93), 0.04, m['wood_dark'], verts=8)
    for sy in (-D / 2 - 0.12, D / 2 + 0.12):
        kit.tube((0, sy, 0.1), (0, sy, 3.05), 0.035, m['wood_dark'], verts=8)
        for sx in (-W - 0.08, W + 0.08):
            kit.tube((0, sy, 3.0), (sx, sy, 0.06), 0.03, m['wood_dark'], verts=6)
    # guy ropes + pegs
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = sx * (W + 1.15), sy * (D / 2 + 0.35)
            kit.tube((sx * W, sy * D / 2, 1.42), (px, py, 0.04), 0.012, m['canvas_khaki'], verts=4)
            kit.cyl((px, py, 0.1), 0.025, 0.24, m['rust'], verts=6, rot=(0.3 * sy, 0, 0))
    # red crosses on both roof slopes
    slope = math.atan2(2.85 - 1.45, W)
    nx, nz = math.sin(slope), math.cos(slope)
    for sx in (-1, 1):
        midx = sx * W * 0.5
        midz = (1.45 + 2.85) * 0.5
        cx = midx + sx * nx * 0.045
        cz = midz + nz * 0.045
        rot_y = sx * slope
        kit.box((cx, -0.3, cz), (1.45, 1.45, 0.03), m['white'], rot=(0, rot_y, 0))
        # cross bars (slightly above plate)
        cx2 = midx + sx * nx * 0.075
        cz2 = midz + nz * 0.075
        for size, y in (((0.34, 1.15, 0.025), -0.3), ((1.15, 0.34, 0.025), -0.3)):
            kit.box((cx2, y, cz2), (size[0], size[1], 0.025), m['red'], rot=(0, rot_y, 0))
        # smaller cross near front
        cr = 0.34
        cy = -D / 2 - 0.01
        kit.box((sx * 0.95, cy, 1.98), (0.95, 0.03, 0.95), m['white'], rot=(0, rot_y, 0))
        kit.box((sx * 0.95, cy - 0.02, 1.98), (0.22, 0.03, 0.72), m['red'], rot=(0, rot_y, 0))
        kit.box((sx * 0.95, cy - 0.02, 1.98), (0.72, 0.03, 0.22), m['red'], rot=(0, rot_y, 0))
    # entrance opening on front (-Y): dark portal + rolled flap + canopy
    kit.box((0, -D / 2 - 0.02, 1.0), (1.25, 0.05, 1.9), m['black'])
    kit.box((0, -D / 2 - 0.05, 2.0), (1.35, 0.08, 0.12), m['canvas_white'], bevel=0.03)
    for sx in (-0.66, 0.66):
        kit.box((sx, -D / 2 - 0.04, 1.0), (0.1, 0.12, 1.98), m['canvas_khaki'], bevel=0.02)
    # rolled-up flaps at both sides of the doorway
    kit.cyl((-0.65, -D / 2 - 0.12, 1.05), 0.09, 1.85, m['canvas_white'], verts=10)
    kit.cyl((0.65, -D / 2 - 0.12, 1.05), 0.09, 1.85, m['canvas_white'], verts=10)
    # entrance awning
    kit.box((0, -D / 2 - 0.72, 2.48), (2.15, 1.25, 0.05), m['canvas_green'], rot=(0.18, 0, 0))
    for sx in (-0.95, 0.95):
        kit.tube((sx, -D / 2 - 1.25, 0.06), (sx, -D / 2 - 1.25, 2.28), 0.03, m['wood_dark'], verts=6)
    # side red cross panel (right side)
    kit.box((W + 0.02, 0.3, 1.25), (0.04, 1.25, 1.25), m['white'])
    kit.box((W + 0.045, 0.3, 1.25), (0.03, 0.28, 0.9), m['red'])
    kit.box((W + 0.045, 0.3, 1.25), (0.03, 0.9, 0.28), m['red'])
    # medical flag
    kit.tube((-2.3, -D / 2 - 0.9, 0.05), (-2.3, -D / 2 - 0.9, 3.9), 0.035, m['steel'], verts=6)
    kit.box((-1.82, -D / 2 - 0.9, 3.55), (1.0, 0.035, 0.66), m['white'], bevel=0.01)
    kit.box((-1.82, -D / 2 - 0.925, 3.55), (0.2, 0.03, 0.5), m['red'])
    kit.box((-1.82, -D / 2 - 0.925, 3.55), (0.5, 0.03, 0.2), m['red'])
    # stretcher + cots + crates with red cross
    sx0, sy0 = 2.45, 1.3
    kit.box((sx0, sy0, 0.32), (0.62, 1.9, 0.08), m['canvas_khaki'], bevel=0.02)
    for sxx in (-0.31, 0.31):
        kit.box((sx0 + sxx, sy0, 0.33), (0.05, 1.95, 0.07), m['wood_dark'])
    for syy in (-0.92, 0.92):
        kit.tube((sx0 - 0.32, sy0 + syy, 0.12), (sx0 - 0.32, sy0 + syy, 0.32), 0.025, m['steel'], verts=6)
        kit.tube((sx0 + 0.32, sy0 + syy, 0.12), (sx0 + 0.32, sy0 + syy, 0.32), 0.025, m['steel'], verts=6)
    # medical supply crates
    for i, (cx, cy, cz, rot) in enumerate(((2.2, -1.6, 0.3, 0.15), (2.22, -1.65, 0.68, 0.05),
                                           (-2.1, 1.7, 0.28, -0.2))):
        crate(kit, m, (cx, cy, cz), (0.8, 0.55, 0.36 if i != 1 else 0.26), rot, mat=m['white'] if i == 0 else m['wood'])
        if i == 0:
            kit.box((cx, cy - 0.28, cz), (0.28, 0.02, 0.1), m['red'], rot=(0, 0, rot))
            kit.box((cx, cy - 0.28, cz), (0.1, 0.02, 0.28), m['red'], rot=(0, 0, rot))
    # sandbag corners
    for sx in (-1, 1):
        sandbag(kit, m, (sx * (W + 0.3), -D / 2 - 0.15, 0.15), 0.1 * sx, size=(0.6, 0.36, 0.2))
        sandbag(kit, m, (sx * (W + 0.3), D / 2 + 0.15, 0.15), -0.12 * sx, size=(0.6, 0.36, 0.2))
        sandbag(kit, m, (sx * (W + 0.3), D / 2 - 0.35, 0.15), 0.08 * sx, size=(0.6, 0.36, 0.2))
    # IV stand + lantern
    kit.tube((1.9, 0.6, 0.05), (1.9, 0.6, 1.65), 0.02, m['steel'], verts=6)
    kit.torus((1.9, 0.6, 1.68), 0.12, 0.012, m['steel'], rot=(math.pi / 2, 0, 0), maj_seg=12, min_seg=5)
    kit.sphere((-0.95, -D / 2 - 0.22, 2.62), 0.08, m['lamp'], seg=10, rings=6)
    kit.tube((-0.95, -D / 2 - 0.22, 2.66), (-0.95, -D / 2 - 0.1, 2.86), 0.01, m['gunmetal'], verts=4)


SPECS = [
    ('outpost', build_outpost),
    ('field_outpost', build_field_outpost),
    ('research', build_research),
    ('helipad', build_helipad),
    ('medical_tent', build_medical_tent),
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
    print('DONE buildings:', [r['name'] for r in rows])


if __name__ == '__main__':
    main()
