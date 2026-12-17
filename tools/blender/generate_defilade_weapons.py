"""Defilade-set support weapons (5 assets, additive — does not touch rifle/sniper/pistol).

    mg             通用机枪   general-purpose machine gun on bipod with ammo box & belt
    atgm_launcher  反坦克导弹发射器  shoulder-fired ATGM launcher with CLU sight
    mortar         迫击炮     81 mm mortar: base plate, bipod, tube, shells + crate
    rpg            火箭筒     rocket-propelled grenade launcher with loaded rocket
    grenade        手雷       fragmentation hand grenade

Run: blender -b -t 6 --python tools/blender/generate_defilade_weapons.py
Outputs: src/renderer/assets/models/weapons/{mg,atgm_launcher,mortar,rpg,grenade}.glb
         asset-pipeline/models/weapons/SM_Weapon_*.{glb,fbx}
"""
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib_kit as K  # noqa: E402
from lib_kit import pbr_mat, plain_mat  # noqa: E402

GROUP = 'weapons'


def mats():
    return {
        'gunmetal': pbr_mat('M_WpnGunmetal', 'metal', metallic=0.85, roughness=0.40, normal_strength=1.0),
        'steel': pbr_mat('M_WpnSteel', 'painted_metal', metallic=0.45, roughness=0.50, normal_strength=1.0),
        'olive': pbr_mat('M_WpnOlive', 'olive_paint', metallic=0.25, roughness=0.58),
        'yellow': pbr_mat('M_WpnYellow', 'yellow_paint', metallic=0.15, roughness=0.58),
        'wood': pbr_mat('M_WpnWood', 'wood_dark', roughness=0.62, normal_strength=1.1),
        'wood_light': pbr_mat('M_WpnWoodLight', 'wood', roughness=0.62, normal_strength=1.1),
        'black': plain_mat('M_WpnRubber', (0.025, 0.025, 0.028), roughness=0.86),
        'glass': plain_mat('M_WpnGlass', (0.02, 0.04, 0.06), metallic=0.5, roughness=0.12),
        'brass': plain_mat('M_WpnBrass', (0.72, 0.52, 0.18), metallic=0.9, roughness=0.32),
        'red': pbr_mat('M_WpnRed', 'red_paint', roughness=0.55),
        'white': pbr_mat('M_WpnWhite', 'white_paint', roughness=0.55),
        'dark': plain_mat('M_WpnDark', (0.01, 0.01, 0.01), roughness=0.9),
    }


# ---------------------------------------------------------------- 1. MG
def build_mg(kit):
    m = mats()
    # receiver + top cover
    kit.box((0, -0.08, 0.22), (0.105, 0.56, 0.15), m['gunmetal'], bevel=0.016, seg=2)
    kit.box((0, -0.10, 0.305), (0.095, 0.34, 0.05), m['olive'], bevel=0.012, seg=2)
    for i in range(3):
        kit.box((0, -0.22 + i * 0.11, 0.335), (0.06, 0.05, 0.02), m['gunmetal'], bevel=0.005)
    # barrel, shroud, gas tube, flash hider
    kit.cyl((0, -0.66, 0.235), 0.019, 0.66, m['gunmetal'], verts=12, rot=(math.pi / 2, 0, 0))
    kit.cyl((0, -0.48, 0.235), 0.036, 0.30, m['gunmetal'], verts=12, rot=(math.pi / 2, 0, 0), bevel=0.006)
    for i in range(4):
        kit.torus((0, -0.37 - i * 0.075, 0.235), 0.038, 0.008, m['dark'], rot=(math.pi / 2, 0, 0),
                  maj_seg=12, min_seg=5)
    kit.cyl((0, -0.62, 0.275), 0.012, 0.36, m['gunmetal'], verts=8, rot=(math.pi / 2, 0, 0))
    kit.cyl((0, -1.0, 0.235), 0.03, 0.11, m['gunmetal'], verts=12, rot=(math.pi / 2, 0, 0), bevel=0.008)
    kit.cyl((0, -1.06, 0.235), 0.015, 0.03, m['dark'], verts=10, rot=(math.pi / 2, 0, 0))
    # front + rear sights
    kit.box((0, -0.92, 0.30), (0.02, 0.03, 0.07), m['gunmetal'], bevel=0.004)
    kit.box((0, -0.92, 0.275), (0.05, 0.05, 0.025), m['gunmetal'], bevel=0.006)
    kit.box((0, 0.08, 0.32), (0.045, 0.07, 0.035), m['gunmetal'], bevel=0.006)
    # stock + butt plate + cheek rest
    kit.beam((0, 0.20, 0.24), (0, 0.66, 0.17), 0.075, 0.14, m['olive'], bevel=0.018, seg=2)
    kit.box((0, 0.685, 0.165), (0.085, 0.03, 0.17), m['black'], bevel=0.012)
    kit.box((0, 0.42, 0.265), (0.08, 0.22, 0.035), m['olive'], bevel=0.012)
    # pistol grip + trigger guard + trigger
    kit.box((0, 0.155, 0.11), (0.052, 0.075, 0.15), m['black'], bevel=0.016, seg=2, rot=(0.28, 0, 0))
    kit.torus((0, 0.085, 0.13), 0.045, 0.008, m['gunmetal'], rot=(0, math.pi / 2, 0), maj_seg=12, min_seg=5, arc=math.pi, start=math.pi)
    kit.box((0, 0.09, 0.135), (0.012, 0.02, 0.05), m['gunmetal'], rot=(0.2, 0, 0))
    # carry handle
    pts = [(-0.02, -0.24, 0.34), (-0.02, -0.24, 0.42), (0.02, -0.24, 0.42), (0.02, -0.24, 0.34)]
    kit.tube_path([(0, -0.28, 0.345), (0, -0.28, 0.41), (0, -0.16, 0.41), (0, -0.16, 0.345)], 0.014, m['gunmetal'], sides=6)
    kit.cyl((0, -0.22, 0.41), 0.02, 0.14, m['black'], verts=10, rot=(math.pi / 2, 0, 0))
    # bipod (deployed, touching ground z=0)
    kit.box((0, -0.62, 0.205), (0.07, 0.07, 0.06), m['gunmetal'], bevel=0.012)
    for sx in (-1, 1):
        kit.beam((0, -0.62, 0.20), (sx * 0.27, -0.74, 0.015), 0.028, 0.028, m['gunmetal'], bevel=0.006)
        kit.box((sx * 0.27, -0.74, 0.012), (0.07, 0.09, 0.025), m['gunmetal'], bevel=0.006)
    # ammo box + belt
    kit.box((0.17, -0.06, 0.14), (0.12, 0.26, 0.19), m['olive'], bevel=0.018, seg=2)
    kit.box((0.17, -0.06, 0.24), (0.125, 0.16, 0.022), m['gunmetal'], bevel=0.006)
    kit.torus((0.17, -0.06, 0.27), 0.05, 0.01, m['gunmetal'], rot=(math.pi / 2, 0, 0), maj_seg=10, min_seg=5, arc=math.pi)
    for i in range(6):
        t = i / 5.0
        bx = 0.17 * (1 - t) + 0.035 * t
        bz = 0.25 + 0.05 * math.sin(math.pi * t) - 0.015 * t
        by = -0.06 * (1 - t) + (-0.2) * t
        kit.box((bx, by, bz), (0.022, 0.03, 0.045), m['brass'], bevel=0.005, rot=(0, 0.5 * (1 - t), 0))


# ---------------------------------------------------------------- 2. ATGM launcher
def build_atgm_launcher(kit):
    m = mats()
    # launch tube (along Y)
    kit.cyl((0, -0.05, 0.36), 0.068, 1.05, m['olive'], verts=16, rot=(math.pi / 2, 0, 0), bevel=0.012)
    # flared ends
    kit.cyl((0, -0.59, 0.36), 0.086, 0.13, m['olive'], verts=16, rot=(math.pi / 2, 0, 0), bevel=0.01)
    kit.cyl((0, 0.52, 0.36), 0.08, 0.14, m['olive'], verts=16, rot=(math.pi / 2, 0, 0), bevel=0.01)
    kit.cyl((0, 0.60, 0.36), 0.062, 0.03, m['black'], verts=16, rot=(math.pi / 2, 0, 0))
    kit.cyl((0, -0.66, 0.36), 0.07, 0.035, m['yellow'], verts=16, rot=(math.pi / 2, 0, 0))
    # loaded missile nose peeking out
    kit.cyl((0, -0.74, 0.36), 0.052, 0.16, m['steel'], verts=14, rot=(math.pi / 2, 0, 0))
    kit.cyl((0, -0.86, 0.36), 0.052, 0.12, m['olive'], verts=14, radius2=0.012, rot=(math.pi / 2, 0, 0))
    # CLU sight unit above-left
    kit.box((0.02, -0.04, 0.585), (0.17, 0.30, 0.20), m['olive'], bevel=0.024, seg=2)
    kit.box((0.02, -0.20, 0.585), (0.13, 0.035, 0.13), m['glass'], bevel=0.006)
    kit.box((0.02, -0.215, 0.585), (0.15, 0.02, 0.15), m['gunmetal'], bevel=0.01)
    kit.cyl((0.02, 0.13, 0.60), 0.042, 0.09, m['black'], verts=12, rot=(math.pi / 2, 0, 0))
    kit.cyl((0.02, 0.11, 0.60), 0.05, 0.05, m['gunmetal'], verts=12, rot=(math.pi / 2, 0, 0))
    kit.box((0.11, -0.04, 0.585), (0.03, 0.20, 0.14), m['gunmetal'], bevel=0.008)
    for i in range(3):
        kit.box((0.02, -0.06 + i * 0.08, 0.70), (0.10, 0.03, 0.02), m['gunmetal'], bevel=0.004)
    # mount/bridge + carry handle
    kit.box((0, -0.04, 0.47), (0.09, 0.22, 0.10), m['gunmetal'], bevel=0.015)
    kit.tube_path([(0, -0.18, 0.52), (0, -0.18, 0.57), (0, -0.02, 0.57), (0, -0.02, 0.52)], 0.012, m['gunmetal'], sides=6)
    # grip + trigger guard + trigger
    kit.box((0, 0.06, 0.215), (0.055, 0.08, 0.15), m['black'], bevel=0.018, seg=2, rot=(-0.25, 0, 0))
    kit.torus((0, 0.01, 0.235), 0.05, 0.008, m['gunmetal'], rot=(0, math.pi / 2, 0), maj_seg=12, min_seg=5, arc=math.pi, start=0)
    kit.box((0, 0.015, 0.245), (0.012, 0.02, 0.05), m['gunmetal'], rot=(-0.2, 0, 0))
    # shoulder rest + fore grip
    kit.box((0, 0.34, 0.25), (0.07, 0.20, 0.17), m['black'], bevel=0.022, seg=2)
    kit.box((0, -0.30, 0.25), (0.06, 0.14, 0.11), m['black'], bevel=0.02, seg=2)
    # sling swivels + accent bands
    for y in (-0.45, 0.36):
        kit.torus((0, y, 0.295), 0.025, 0.007, m['gunmetal'], rot=(0, math.pi / 2, 0), maj_seg=10, min_seg=5)
    kit.torus((0, 0.25, 0.36), 0.070, 0.012, m['white'], rot=(math.pi / 2, 0, 0), maj_seg=16, min_seg=5)
    kit.box((0.0, -0.02, 0.76), (0.12, 0.12, 0.025), m['yellow'], bevel=0.006)


# ---------------------------------------------------------------- 3. mortar
def build_mortar(kit):
    m = mats()
    # base plate
    kit.cyl((0, 0.0, 0.035), 0.42, 0.07, m['gunmetal'], verts=20, bevel=0.015)
    kit.cyl((0, 0.0, 0.085), 0.16, 0.06, m['gunmetal'], verts=14, bevel=0.012)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        kit.beam((0, 0, 0.08), (math.cos(a) * 0.36, math.sin(a) * 0.36, 0.07), 0.06, 0.035, m['gunmetal'], bevel=0.008)
    # barrel tube elevated ~72 deg, pointing forward-right (-Y)
    p0 = (0.0, 0.02, 0.11)
    p1 = (0.0, -0.42, 1.42)
    kit.tube(p0, p1, 0.062, m['gunmetal'], verts=16)
    kit.cyl((0, 0.02, 0.13), 0.078, 0.09, m['gunmetal'], verts=16, bevel=0.01)
    kit.cyl((0.0, -0.415, 1.40), 0.072, 0.08, m['gunmetal'], verts=16, bevel=0.008)
    # bipod: collar + legs + traverse screw + handwheel
    c = (0.0, -0.20, 0.84)
    kit.cyl(c, 0.088, 0.09, m['gunmetal'], verts=14, rot=(-0.34, 0, 0), bevel=0.01)
    for sx in (-1, 1):
        kit.beam((sx * 0.07, -0.20, 0.82), (sx * 0.44, -0.32, 0.02), 0.038, 0.038, m['olive'], bevel=0.008)
        kit.box((sx * 0.44, -0.32, 0.02), (0.09, 0.12, 0.04), m['gunmetal'], bevel=0.01)
        kit.beam((sx * 0.07, -0.20, 0.62), (sx * 0.30, -0.27, 0.20), 0.022, 0.022, m['gunmetal'], bevel=0.004)
    kit.tube((0.0, -0.20, 0.84), (0.0, -0.10, 0.84), 0.022, m['gunmetal'], verts=8)
    kit.torus((0.0, -0.05, 0.84), 0.085, 0.016, m['gunmetal'], rot=(0, math.pi / 2, 0), maj_seg=14, min_seg=5)
    for k in range(4):
        a = k * math.pi / 4
        kit.beam((0.0, -0.05, 0.84), (0.0, -0.05 + math.cos(a) * 0.08, 0.84 + math.sin(a) * 0.08), 0.018, 0.018, m['gunmetal'])
    # sight unit
    kit.box((-0.10, -0.15, 0.92), (0.10, 0.14, 0.16), m['gunmetal'], bevel=0.015)
    kit.cyl((-0.10, -0.23, 0.94), 0.035, 0.05, m['glass'], verts=12, rot=(math.pi / 2, 0, 0))
    kit.tube((-0.10, -0.10, 1.02), (-0.10, -0.03, 1.06), 0.02, m['black'], verts=8)
    # two 81 mm shells standing + one lying + ammo crate
    for i, (sx, sy) in enumerate(((0.36, 0.15), (0.48, 0.05))):
        kit.cyl((sx, sy, 0.19), 0.043, 0.34, m['olive'], verts=12)
        kit.cyl((sx, sy, 0.43), 0.043, 0.14, m['olive'], verts=12, radius2=0.012)
        kit.cyl((sx, sy, 0.28), 0.045, 0.025, m['yellow'], verts=12)
        kit.box((sx, sy, 0.015), (0.085, 0.085, 0.02), m['gunmetal'], bevel=0.004)
    kit.cyl((-0.36, -0.15, 0.045), 0.043, 0.36, m['olive'], verts=12, rot=(math.pi / 2, 0, 0.5))
    kit.cyl((-0.45, -0.30, 0.045), 0.043, 0.12, m['olive'], verts=12, radius2=0.012, rot=(math.pi / 2, 0, 0.5))
    kit.box((-0.42, 0.25, 0.13), (0.52, 0.30, 0.26), m['wood'], bevel=0.02, seg=2)
    kit.box((-0.42, 0.25, 0.265), (0.54, 0.32, 0.04), m['wood'], bevel=0.012)
    kit.box((-0.42, 0.10, 0.13), (0.30, 0.02, 0.10), m['yellow'])
    # cleaning rod leaning on bipod
    kit.tube((0.30, 0.30, 0.0), (0.16, -0.10, 0.95), 0.01, m['gunmetal'], verts=5)


# ---------------------------------------------------------------- 4. RPG
def build_rpg(kit):
    m = mats()
    # main tube
    kit.cyl((0, -0.05, 0.24), 0.036, 1.12, m['olive'], verts=14, rot=(math.pi / 2, 0, 0), bevel=0.008)
    # flared front and rear
    kit.cyl((0, -0.68, 0.24), 0.076, 0.18, m['olive'], verts=14, radius2=0.038, rot=(math.pi / 2, 0, 0), bevel=0.008)
    kit.cyl((0, 0.58, 0.24), 0.062, 0.20, m['olive'], verts=14, radius2=0.038, rot=(math.pi / 2, 0, 0), bevel=0.008)
    # heat shield (wooden) + bands
    kit.box((0, -0.12, 0.285), (0.085, 0.34, 0.065), m['wood_light'], bevel=0.02, seg=2)
    for y in (-0.28, 0.04):
        kit.torus((0, y, 0.24), 0.040, 0.008, m['gunmetal'], rot=(math.pi / 2, 0, 0), maj_seg=14, min_seg=5)
    kit.torus((0, 0.14, 0.24), 0.040, 0.008, m['gunmetal'], rot=(math.pi / 2, 0, 0), maj_seg=14, min_seg=5)
    # wooden grip + trigger
    kit.box((0, 0.12, 0.145), (0.048, 0.07, 0.15), m['wood_light'], bevel=0.018, seg=2, rot=(0.25, 0, 0))
    kit.torus((0, 0.15, 0.16), 0.042, 0.008, m['gunmetal'], rot=(0, math.pi / 2, 0), maj_seg=12, min_seg=5, arc=math.pi, start=math.pi)
    kit.box((0, 0.16, 0.165), (0.012, 0.02, 0.05), m['gunmetal'], rot=(0.2, 0, 0))
    # iron sights (folded + front post)
    kit.box((0, -0.55, 0.295), (0.02, 0.03, 0.07), m['gunmetal'], bevel=0.004)
    kit.box((0, -0.55, 0.265), (0.05, 0.05, 0.025), m['gunmetal'], bevel=0.006)
    kit.box((0, 0.06, 0.30), (0.045, 0.05, 0.035), m['gunmetal'], bevel=0.006)
    # loaded rocket: bulbous warhead + body poking out front
    kit.cyl((0, -0.82, 0.24), 0.045, 0.22, m['steel'], verts=14, rot=(math.pi / 2, 0, 0))
    kit.cyl((0, -0.96, 0.24), 0.072, 0.16, m['olive'], verts=16, radius2=0.045, rot=(math.pi / 2, 0, 0), bevel=0.01)
    kit.cyl((0, -1.06, 0.24), 0.072, 0.08, m['olive'], verts=16, radius2=0.02, rot=(math.pi / 2, 0, 0))
    kit.torus((0, -0.88, 0.24), 0.050, 0.012, m['yellow'], rot=(math.pi / 2, 0, 0), maj_seg=16, min_seg=5)
    # sling + shoulder pad
    kit.box((0, 0.38, 0.185), (0.06, 0.14, 0.05), m['black'], bevel=0.018, seg=2)
    kit.tube_path([(0.04, -0.5, 0.2), (0.05, -0.1, 0.09), (0.05, 0.3, 0.07), (0.04, 0.6, 0.2)], 0.01, m['black'], sides=5)


# ---------------------------------------------------------------- 5. grenade
def build_grenade(kit):
    m = mats()
    # body (ovoid with groove rings)
    kit.sphere((0, 0, 0.075), 0.042, m['olive'], seg=18, rings=12, scale=(1, 1, 1.28))
    for z in (0.055, 0.075, 0.095):
        kit.torus((0, 0, z), 0.0415 + 0.001 * (z == 0.075), 0.0045, m['dark'], maj_seg=18, min_seg=5)
    # fuze neck + cap
    kit.cyl((0, 0, 0.135), 0.018, 0.03, m['gunmetal'], verts=12)
    kit.cyl((0, 0, 0.155), 0.024, 0.022, m['gunmetal'], verts=12)
    # safety lever (spoon) curving down the side
    pts = [(0.0, 0.028, 0.16), (0.0, 0.045, 0.15), (0.0, 0.052, 0.12), (0.0, 0.050, 0.07), (0.0, 0.044, 0.035)]
    kit.tube_path(pts, 0.008, m['steel'], sides=5)
    kit.box((0, 0.03, 0.168), (0.02, 0.035, 0.012), m['steel'], bevel=0.003)
    # pull ring + pin
    kit.torus((0.028, 0.0, 0.16), 0.022, 0.004, m['steel'], rot=(0, math.pi / 2, 0), maj_seg=14, min_seg=5)
    kit.tube((0.0, 0.0, 0.158), (0.03, 0.012, 0.162), 0.003, m['steel'], verts=5)
    # yellow band
    kit.torus((0, 0, 0.112), 0.037, 0.005, m['yellow'], maj_seg=18, min_seg=5)


SPECS = [
    ('mg', 'Weapon_MG', build_mg),
    ('atgm_launcher', 'Weapon_ATGM', build_atgm_launcher),
    ('mortar', 'Weapon_Mortar', build_mortar),
    ('rpg', 'Weapon_RPG', build_rpg),
    ('grenade', 'Weapon_Grenade', build_grenade),
]


def main():
    rows = []
    only = os.environ.get('ONLY')
    for fname, sname, fn in SPECS:
        if only and fname not in only.split(','):
            continue
        rows.append(K.build_asset(sname, GROUP, fn, runtime_dir='weapons', ratio1=0.45, ratio2=0.16))
        # rename runtime file to the short id (mg.glb, mortar.glb, ...)
        import shutil
        src = os.path.join(K.MODELS, 'weapons', sname + '.glb')
        dst = os.path.join(K.MODELS, 'weapons', fname + '.glb')
        if os.path.isfile(src) and src != dst:
            shutil.move(src, dst)
            rows[-1]['runtime_glb'] = os.path.relpath(dst, K.ROOT).replace('\\', '/')
    if not only:
        K.write_metrics(GROUP, rows)
    print('DONE weapons:', [r['name'] for r in rows])


if __name__ == '__main__':
    main()
