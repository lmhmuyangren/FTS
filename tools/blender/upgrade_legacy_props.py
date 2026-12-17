"""Upgrade the legacy prototype props into textured, game-ready GLBs.

The six ``prop_Prop_*.glb`` files shipped by the original prototype script
(``generate_models.py``) were untextured primitives: a plain gray box for the
ammo crate, a white box rotated 30 degrees for the "tank trap", a beige box for
the wooden crate and three faceted spheres for sandbags.  This script rebuilds
each one as a properly modelled, UV-unwrapped, Cycles-baked PBR prop while
keeping the original runtime file names and node names.

  prop_Prop_WoodCrate.glb      wooden plank crate, steel straps, rope handles, stencil
  prop_Prop_AmmoBox.glb        olive steel 7.62 mm ammunition can, latch, hinge, handle
  prop_Prop_TankTrap.glb       welded three-beam steel hedgehog on the ground
  prop_Prop_Sandbag_0_0.glb    single tied burlap sandbag
  prop_Prop_Sandbag_0_1.glb    two-bag row (staggered)
  prop_Prop_Sandbag_1_0.glb    three-bag brick-bond stack (two base + one top)

Per prop: procedural node materials -> 1024 (512 for sandbags) atlas bake
(BaseColor / Normal / AO / Roughness / Metallic) -> packed ORM -> single PBR
material -> GLB + metrics in asset-pipeline/legacy_props_metrics.json.
Textures are saved under asset-pipeline/textures/legacy/ and embedded in the GLBs.

Conventions: metres, Blender Z-up, front -Y, origin at ground centre.

Run: blender -b -t 6 --python tools/blender/upgrade_legacy_props.py
"""
import json
import math
import os
import struct
import sys
import traceback

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise as mnoise

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT_DIR = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models')
TEX_DIR = os.path.join(ROOT, 'asset-pipeline', 'textures', 'legacy')
BLEND_OUT = os.path.join(ROOT, 'asset-pipeline', 'blend', 'legacy_props.blend')
METRICS_OUT = os.path.join(ROOT, 'asset-pipeline', 'legacy_props_metrics.json')


def log(*a):
    print('[LEGACY]', *a)


# =========================================================================== scene helpers
def clear_scene():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.curves, bpy.data.armatures, bpy.data.lights, bpy.data.cameras):
        for block in list(coll):
            if block.users == 0:
                coll.remove(block)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)
    for img in list(bpy.data.images):
        if img.users == 0:
            bpy.data.images.remove(img)


def select_only(ob):
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def shade_by_angle(ob, angle_deg=40.0):
    for p in ob.data.polygons:
        p.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    limit = math.radians(angle_deg)
    for edge in bm.edges:
        if len(edge.link_faces) == 2:
            try:
                sharp = edge.calc_face_angle() > limit
            except ValueError:
                sharp = False
            edge.smooth = not sharp
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def link_bm(name, bm, mat=None, smooth_angle=38.0):
    me = bpy.data.meshes.new(name + '_mesh')
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    shade_by_angle(ob, smooth_angle)
    return ob


def apply_mod(ob, mod):
    select_only(ob)
    bpy.ops.object.modifier_apply(modifier=mod.name)


def apply_bevel(ob, width, segments=1, angle_limit=40.0):
    if width <= 0.0:
        return
    mod = ob.modifiers.new('Bevel', 'BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(angle_limit)
    apply_mod(ob, mod)


def box(name, center, size, mat, bevel=0.0, segments=1, rot=None, smooth_angle=38.0, bevel_angle=40.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    me = bpy.data.meshes.new(name + '_mesh')
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if bevel > 0.0:
        apply_bevel(ob, min(bevel, min(size) * 0.45), segments=segments, angle_limit=bevel_angle)
    xf = Matrix.Translation(Vector(center))
    if rot is not None:
        xf = xf @ rot.to_4x4()
    ob.data.transform(xf)
    ob.data.update()
    ob.data.materials.append(mat)
    shade_by_angle(ob, smooth_angle)
    return ob


def cyl(name, p0, p1, r0, r1, mat, sides=12, smooth_angle=50.0, cap=True):
    a = Vector(p0)
    b = Vector(p1)
    axis = (b - a).normalized()
    ref = Vector((1, 0, 0)) if abs(axis.x) < 0.85 else Vector((0, 1, 0))
    u = axis.cross(ref).normalized()
    v = axis.cross(u).normalized()
    bm = bmesh.new()
    rings = []
    for center, r in ((a, r0), (b, r1)):
        ring = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            ring.append(bm.verts.new(center + (u * math.cos(ang) + v * math.sin(ang)) * r))
        rings.append(ring)
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    if cap:
        bm.faces.new(tuple(reversed(rings[0])))
        bm.faces.new(tuple(rings[1]))
    return link_bm(name, bm, mat, smooth_angle)


def angle_beam(name, p0, p1, leg, thick, mat, roll_deg=45.0, bevel=0.004):
    """Extruded steel L-section (angle iron) from p0 to p1."""
    a = Vector(p0)
    b = Vector(p1)
    axis = (b - a).normalized()
    ref = Vector((0, 0, 1)) if abs(axis.z) < 0.8 else Vector((1, 0, 0))
    u = axis.cross(ref).normalized()
    v = axis.cross(u).normalized()
    roll = math.radians(roll_deg)
    ur = u * math.cos(roll) + v * math.sin(roll)
    vr = -u * math.sin(roll) + v * math.cos(roll)
    t = thick
    L = leg
    profile = [(0, 0), (L, 0), (L, t), (t, t), (t, L), (0, L)]
    bm = bmesh.new()
    rings = []
    for end in (a, b):
        ring = []
        for du, dv in profile:
            ring.append(bm.verts.new(end + ur * du + vr * dv))
        rings.append(ring)
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    bm.faces.new(tuple(reversed(rings[0])))
    bm.faces.new(tuple(rings[1]))
    ob = link_bm(name, bm, mat, 40.0)
    apply_bevel(ob, bevel, segments=1, angle_limit=40.0)
    return ob


def text_mesh(name, body, loc, size, mat, extrude=0.0008, rot_z=0.0, flat=False):
    """Stencil text mesh; ``flat=False`` stands it vertically facing -Y (front)."""
    rot = (0.0, 0.0, rot_z) if flat else (math.pi / 2, 0.0, rot_z)
    bpy.ops.object.text_add(location=loc, rotation=rot)
    t = bpy.context.object
    t.name = name
    t.data.body = body
    t.data.align_x = 'CENTER'
    t.data.align_y = 'CENTER'
    t.data.size = size
    t.data.resolution_u = 2
    t.data.extrude = extrude
    t.data.bevel_depth = 0.0
    bpy.ops.object.convert(target='MESH')
    t = bpy.context.object
    t.data.materials.clear()
    t.data.materials.append(mat)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for p in t.data.polygons:
        p.use_smooth = False
    return t


# =========================================================================== materials
def _principled(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat, nt, bsdf, out


def _mix(nt, blend='MIX', fac=0.5):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    n.blend_type = blend
    n.clamp_factor = True
    n.clamp_result = False
    fac_in = next(s for s in n.inputs if s.identifier == 'Factor_Float')
    a_in = next(s for s in n.inputs if s.identifier == 'A_Color')
    b_in = next(s for s in n.inputs if s.identifier == 'B_Color')
    out = next(s for s in n.outputs if s.identifier == 'Result_Color')
    fac_in.default_value = fac
    return n, fac_in, a_in, b_in, out


def _ramp(nt, stops):
    n = nt.nodes.new('ShaderNodeValToRGB')
    cr = n.color_ramp
    while len(cr.elements) < len(stops):
        cr.elements.new(0.5)
    for el, (pos, col) in zip(cr.elements, stops):
        el.position = pos
        el.color = (col[0], col[1], col[2], 1.0)
    return n


def _noise(nt, scale, detail=4.0, rough=0.55, distortion=0.0, coords=None):
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    n.inputs['Distortion'].default_value = distortion
    if coords is not None:
        nt.links.new(coords, n.inputs['Vector'])
    return n


def _obj_coords(nt):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    return tc.outputs['Object']


def _map_range(nt, val_socket, fmin, fmax, tmin, tmax):
    n = nt.nodes.new('ShaderNodeMapRange')
    n.clamp = True
    n.inputs['From Min'].default_value = fmin
    n.inputs['From Max'].default_value = fmax
    n.inputs['To Min'].default_value = tmin
    n.inputs['To Max'].default_value = tmax
    nt.links.new(val_socket, n.inputs['Value'])
    return n


def _math(nt, op, a=None, b=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    if a is not None:
        if hasattr(a, 'is_linked'):
            nt.links.new(a, n.inputs[0])
        else:
            n.inputs[0].default_value = a
    if b is not None:
        if hasattr(b, 'is_linked'):
            nt.links.new(b, n.inputs[1])
        else:
            n.inputs[1].default_value = b
    return n


def mat_wood_x(name='M_Legacy_WoodX', axis='X'):
    """Weathered crate wood; wave grain runs along ``axis``."""
    mat, nt, bsdf, out = _principled(name)
    co = _obj_coords(nt)
    wave = nt.nodes.new('ShaderNodeTexWave')
    wave.wave_type = 'BANDS'
    wave.bands_direction = axis
    wave.wave_profile = 'SIN'
    wave.inputs['Scale'].default_value = 1.6 if axis == 'X' else 2.4
    wave.inputs['Distortion'].default_value = 4.5
    wave.inputs['Detail'].default_value = 2.5
    wave.inputs['Detail Scale'].default_value = 1.4
    wave.inputs['Detail Roughness'].default_value = 0.65
    nt.links.new(co, wave.inputs['Vector'])
    grain = _ramp(nt, [(0.0, (0.050, 0.030, 0.016)), (0.48, (0.165, 0.095, 0.048)),
                       (0.82, (0.300, 0.180, 0.092)), (1.0, (0.215, 0.120, 0.058))])
    nt.links.new(wave.outputs['Fac'], grain.inputs['Fac'])
    # low-frequency plank tone + grey weathering
    low = _noise(nt, 2.3, detail=3.0, rough=0.5, coords=co)
    tone = _ramp(nt, [(0.30, (0.72, 0.68, 0.64)), (0.55, (1.0, 1.0, 1.0)), (0.78, (0.82, 0.76, 0.68))])
    nt.links.new(low.outputs['Fac'], tone.inputs['Fac'])
    mul, _f, _a, _b, mout = _mix(nt, 'MULTIPLY', 1.0)
    nt.links.new(grain.outputs['Color'], _a)
    nt.links.new(tone.outputs['Color'], _b)
    nt.links.new(mout, bsdf.inputs['Base Color'])
    # fine surface grain bump
    fine = _noise(nt, 42.0, detail=3.0, rough=0.6, coords=co)
    bmix = _math(nt, 'MULTIPLY', fine.outputs['Fac'], 0.35)
    badd = _math(nt, 'ADD', grain.outputs['Color'], bmix.outputs[0])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.45
    bump.inputs['Distance'].default_value = 0.004
    nt.links.new(badd.outputs[0], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    rmap = _map_range(nt, grain.outputs['Color'], 0.0, 1.0, 0.62, 0.86)
    nt.links.new(rmap.outputs['Result'], bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.0
    return mat


def mat_wood_dark():
    mat, nt, bsdf, out = _principled('M_Legacy_WoodDark')
    co = _obj_coords(nt)
    n = _noise(nt, 16.0, detail=4.0, coords=co)
    ramp = _ramp(nt, [(0.25, (0.022, 0.014, 0.008)), (0.75, (0.070, 0.042, 0.022))])
    nt.links.new(n.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.9
    return mat


def mat_steel(name='M_Legacy_Steel', base=(0.40, 0.41, 0.42), rough=(0.34, 0.56), metallic=1.0, dark=False):
    mat, nt, bsdf, out = _principled(name)
    co = _obj_coords(nt)
    n = _noise(nt, 11.0, detail=5.0, rough=0.6, coords=co)
    c0 = tuple(c * 0.72 for c in base)
    c1 = tuple(min(1.0, c * 1.38) for c in base)
    ramp = _ramp(nt, [(0.30, c0), (0.70, c1)])
    nt.links.new(n.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    rmap = _map_range(nt, n.outputs['Fac'], 0.25, 0.75, rough[0], rough[1])
    nt.links.new(rmap.outputs['Result'], bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = metallic
    fine = _noise(nt, 60.0, detail=2.0, coords=co)
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.18
    bump.inputs['Distance'].default_value = 0.0015
    nt.links.new(fine.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_stencil(name, color=(0.70, 0.61, 0.36)):
    mat, nt, bsdf, out = _principled(name)
    co = _obj_coords(nt)
    n = _noise(nt, 26.0, detail=4.0, coords=co)
    ramp = _ramp(nt, [(0.28, tuple(c * 0.55 for c in color)), (0.72, color)])
    nt.links.new(n.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    rmap = _map_range(nt, n.outputs['Fac'], 0.3, 0.7, 0.72, 0.9)
    nt.links.new(rmap.outputs['Result'], bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.0
    return mat


def mat_ammo_paint():
    """Chipped olive-drab paint over steel with rust in the crevices."""
    mat, nt, bsdf, out = _principled('M_Legacy_AmmoPaint')
    co = _obj_coords(nt)
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    # olive paint mottling
    n_lo = _noise(nt, 3.2, detail=6.0, rough=0.62, distortion=0.4, coords=co)
    paint = _ramp(nt, [(0.25, (0.036, 0.066, 0.022)), (0.52, (0.086, 0.138, 0.040)),
                       (0.80, (0.140, 0.208, 0.062))])
    nt.links.new(n_lo.outputs['Fac'], paint.inputs['Fac'])
    # wear mask: chipped paint (sparse noise islands; pointiness is flat-ish on box faces,
    # so it only nudges the chips rather than driving wear alone)
    edge = _ramp(nt, [(0.505, (0, 0, 0)), (0.560, (1, 1, 1))])
    nt.links.new(geo.outputs['Pointiness'], edge.inputs['Fac'])
    n_chip = _noise(nt, 34.0, detail=5.0, rough=0.7, coords=co)
    chips = _ramp(nt, [(0.64, (0, 0, 0)), (0.72, (1, 1, 1))])
    nt.links.new(n_chip.outputs['Fac'], chips.inputs['Fac'])
    edge_grey = _math(nt, 'ADD', _math(nt, 'MULTIPLY', edge.outputs['Color'], 0.30).outputs[0], _math(nt, 'MULTIPLY', chips.outputs['Color'], 0.80).outputs[0], clamp=True)
    wear = _ramp(nt, [(0.50, (0, 0, 0)), (0.80, (1, 1, 1))])
    nt.links.new(edge_grey.outputs[0], wear.inputs['Fac'])
    # bare steel colour
    steel = _ramp(nt, [(0.30, (0.210, 0.215, 0.215)), (0.72, (0.480, 0.485, 0.470))])
    nt.links.new(n_chip.outputs['Fac'], steel.inputs['Fac'])
    mix1, f1, a1, b1, out1 = _mix(nt, 'MIX')
    nt.links.new(wear.outputs['Color'], f1)
    nt.links.new(paint.outputs['Color'], a1)
    nt.links.new(steel.outputs['Color'], b1)
    # rust blooms (noise patches + light pointiness weighting, never full coverage)
    conc = _ramp(nt, [(0.42, (1, 1, 1)), (0.50, (0, 0, 0))])
    nt.links.new(geo.outputs['Pointiness'], conc.inputs['Fac'])
    n_rust = _noise(nt, 7.5, detail=5.0, rough=0.65, coords=co)
    rpatch = _ramp(nt, [(0.52, (0, 0, 0)), (0.72, (1, 1, 1))])
    nt.links.new(n_rust.outputs['Fac'], rpatch.inputs['Fac'])
    rust_mask = _math(nt, 'MULTIPLY', rpatch.outputs['Color'], _math(nt, 'ADD', 0.70, _math(nt, 'MULTIPLY', conc.outputs['Color'], 0.30).outputs[0]).outputs[0], clamp=True)
    rust_col = _ramp(nt, [(0.30, (0.070, 0.026, 0.010)), (0.72, (0.180, 0.062, 0.020))])
    nt.links.new(n_rust.outputs['Fac'], rust_col.inputs['Fac'])
    mix2, f2, a2, b2, out2 = _mix(nt, 'MIX')
    nt.links.new(rust_mask.outputs[0], f2)
    nt.links.new(out1, a2)
    nt.links.new(rust_col.outputs['Color'], b2)
    nt.links.new(out2, bsdf.inputs['Base Color'])
    # roughness: paint 0.62..0.8, steel 0.36, rust 0.9
    r_paint = _map_range(nt, n_lo.outputs['Fac'], 0.3, 0.75, 0.58, 0.80).outputs['Result']
    r_a = _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', 1.0, wear.outputs['Color']).outputs[0], r_paint)
    r_b = _math(nt, 'MULTIPLY', wear.outputs['Color'], 0.36)
    r_c = _math(nt, 'ADD', r_a.outputs[0], r_b.outputs[0], clamp=True)
    r_d = _math(nt, 'ADD', _math(nt, 'MULTIPLY', rust_mask.outputs[0], 0.9).outputs[0],
                _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', 1.0, rust_mask.outputs[0]).outputs[0], r_c.outputs[0]).outputs[0], clamp=True)
    nt.links.new(r_d.outputs[0], bsdf.inputs['Roughness'])
    # metallic: 0.05 paint -> 0.92 bare steel, 0.08 rust
    m_a = _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', 1.0, wear.outputs['Color']).outputs[0], 0.05)
    m_b = _math(nt, 'MULTIPLY', wear.outputs['Color'], 0.92)
    m_c = _math(nt, 'ADD', m_a.outputs[0], m_b.outputs[0])
    m_d = _math(nt, 'ADD', _math(nt, 'MULTIPLY', rust_mask.outputs[0], 0.08).outputs[0],
                _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', 1.0, rust_mask.outputs[0]).outputs[0], m_c.outputs[0]).outputs[0], clamp=True)
    nt.links.new(m_d.outputs[0], bsdf.inputs['Metallic'])
    # subtle peeled-paint bump (chips sit slightly proud / steel pitted)
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.28
    bump.inputs['Distance'].default_value = 0.0025
    nt.links.new(wear.outputs['Color'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_rust_steel():
    """Heavily rusted structural steel for the hedgehog."""
    mat, nt, bsdf, out = _principled('M_Legacy_RustSteel')
    co = _obj_coords(nt)
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    n1 = _noise(nt, 2.6, detail=6.0, rough=0.62, distortion=0.5, coords=co)
    n2 = _noise(nt, 9.0, detail=6.0, rough=0.66, coords=co)
    n3 = _noise(nt, 38.0, detail=3.0, rough=0.6, coords=co)
    comb = _math(nt, 'ADD', _math(nt, 'MULTIPLY', n1.outputs['Fac'], 0.55).outputs[0],
                 _math(nt, 'MULTIPLY', n2.outputs['Fac'], 0.45).outputs[0])
    rust = _ramp(nt, [(0.18, (0.070, 0.028, 0.012)), (0.38, (0.230, 0.078, 0.024)),
                      (0.58, (0.400, 0.150, 0.040)), (0.80, (0.560, 0.250, 0.072))])
    nt.links.new(comb.outputs[0], rust.inputs['Fac'])
    # worn edge highlights
    edge = _ramp(nt, [(0.51, (0, 0, 0)), (0.58, (1, 1, 1))])
    nt.links.new(geo.outputs['Pointiness'], edge.inputs['Fac'])
    # dark scale / soot streaks: fine noise + a weak pointiness term (box faces read as
    # convex, so pointiness is capped low and dark_edge never dominates the rust colour)
    smix = _ramp(nt, [(0.30, (0.10, 0.10, 0.10)), (0.74, (0.54, 0.54, 0.54))])
    nt.links.new(n3.outputs['Fac'], smix.inputs['Fac'])
    edge_part = _math(nt, 'MULTIPLY', edge.outputs['Color'], 0.016)
    fadd = _math(nt, 'ADD', smix.outputs['Color'], edge_part.outputs[0], clamp=True)
    mix, f, a, b, mout = _mix(nt, 'MIX')
    f.default_value = 0.0
    nt.links.new(fadd.outputs[0], f)
    nt.links.new(rust.outputs['Color'], a)
    dark_edge = _ramp(nt, [(0.3, (0.050, 0.036, 0.028)), (0.7, (0.150, 0.104, 0.072))])
    nt.links.new(n3.outputs['Fac'], dark_edge.inputs['Fac'])
    nt.links.new(dark_edge.outputs['Color'], b)
    nt.links.new(mout, bsdf.inputs['Base Color'])
    # metallic: bare spots only where the low-freq noise is dark (less rust)
    met = _ramp(nt, [(0.30, (0.42, 0.42, 0.42)), (0.48, (0.05, 0.05, 0.05)), (0.9, (0.0, 0.0, 0.0))])
    nt.links.new(n1.outputs['Fac'], met.inputs['Fac'])
    nt.links.new(met.outputs['Color'], bsdf.inputs['Metallic'])
    rmap = _map_range(nt, n2.outputs['Fac'], 0.25, 0.75, 0.66, 0.95)
    nt.links.new(rmap.outputs['Result'], bsdf.inputs['Roughness'])
    # bumpy pitted rust surface
    h = _math(nt, 'ADD', _math(nt, 'MULTIPLY', n2.outputs['Fac'], 0.6).outputs[0], _math(nt, 'MULTIPLY', n3.outputs['Fac'], 0.4).outputs[0])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.55
    bump.inputs['Distance'].default_value = 0.006
    nt.links.new(h.outputs[0], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_weld():
    mat, nt, bsdf, out = _principled('M_Legacy_Weld')
    co = _obj_coords(nt)
    n = _noise(nt, 46.0, detail=3.0, coords=co)
    ramp = _ramp(nt, [(0.3, (0.045, 0.036, 0.030)), (0.7, (0.130, 0.105, 0.085))])
    nt.links.new(n.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.55
    rmap = _map_range(nt, n.outputs['Fac'], 0.25, 0.75, 0.52, 0.78)
    nt.links.new(rmap.outputs['Result'], bsdf.inputs['Roughness'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.4
    bump.inputs['Distance'].default_value = 0.003
    nt.links.new(n.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_burlap():
    """Woven jute hessian with dirt/weathering; weave scale tuned to ~1.4 mm threads."""
    mat, nt, bsdf, out = _principled('M_Legacy_Burlap')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    co = tc.outputs['Object']
    # warp the weave slightly so threads are not ruler-straight
    warp = _noise(nt, 7.0, detail=2.0, coords=co)
    wvec = nt.nodes.new('ShaderNodeMix')
    wvec.data_type = 'VECTOR'
    next(s for s in wvec.inputs if s.identifier == 'Factor_Float').default_value = 0.035
    nt.links.new(co, next(s for s in wvec.inputs if s.identifier == 'A_Vector'))
    nt.links.new(warp.outputs['Color'], next(s for s in wvec.inputs if s.identifier == 'B_Vector'))
    wout = next(s for s in wvec.outputs if s.identifier == 'Result_Vector')
    chk = nt.nodes.new('ShaderNodeTexChecker')
    chk.inputs['Scale'].default_value = 128.0
    chk.inputs['Color1'].default_value = (0.152, 0.104, 0.050, 1.0)
    chk.inputs['Color2'].default_value = (0.072, 0.048, 0.023, 1.0)
    nt.links.new(wout, chk.inputs['Vector'])
    # fibre streaks along the hessian
    wave = nt.nodes.new('ShaderNodeTexWave')
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'DIAGONAL'
    wave.inputs['Scale'].default_value = 30.0
    wave.inputs['Distortion'].default_value = 6.0
    wave.inputs['Detail'].default_value = 2.0
    nt.links.new(wout, wave.inputs['Vector'])
    wmix = _ramp(nt, [(0.15, (0.50, 0.46, 0.41)), (0.85, (1.04, 1.0, 0.92))])
    nt.links.new(wave.outputs['Fac'], wmix.inputs['Fac'])
    m1, f1, a1, b1, out1 = _mix(nt, 'MULTIPLY', 1.0)
    nt.links.new(chk.outputs['Color'], a1)
    nt.links.new(wmix.outputs['Color'], b1)
    # large-scale jute tone variation + ground-in dirt
    dirt = _noise(nt, 2.3, detail=5.0, rough=0.6, distortion=0.3, coords=co)
    dmix = _ramp(nt, [(0.28, (0.36, 0.30, 0.24)), (0.52, (1.0, 1.0, 1.0)), (0.80, (0.74, 0.63, 0.50))])
    nt.links.new(dirt.outputs['Fac'], dmix.inputs['Fac'])
    m2, f2, a2, b2, out2 = _mix(nt, 'MULTIPLY', 1.0)
    nt.links.new(out1, a2)
    nt.links.new(dmix.outputs['Color'], b2)
    nt.links.new(out2, bsdf.inputs['Base Color'])
    rmap = _map_range(nt, dirt.outputs['Fac'], 0.25, 0.75, 0.86, 0.97)
    nt.links.new(rmap.outputs['Result'], bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.0
    # weave height for normal bake
    h = _math(nt, 'ADD', _math(nt, 'MULTIPLY', chk.outputs['Fac'], 0.7).outputs[0],
              _math(nt, 'MULTIPLY', wave.outputs['Fac'], 0.3).outputs[0])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.62
    bump.inputs['Distance'].default_value = 0.0035
    nt.links.new(h.outputs[0], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_webbing():
    mat, nt, bsdf, out = _principled('M_Legacy_Webbing')
    co = _obj_coords(nt)
    chk = nt.nodes.new('ShaderNodeTexChecker')
    chk.inputs['Scale'].default_value = 170.0
    chk.inputs['Color1'].default_value = (0.070, 0.068, 0.030, 1.0)
    chk.inputs['Color2'].default_value = (0.034, 0.034, 0.016, 1.0)
    nt.links.new(co, chk.inputs['Vector'])
    n = _noise(nt, 7.0, detail=3.0, coords=co)
    ramp = _ramp(nt, [(0.3, (0.62, 0.60, 0.55)), (0.7, (1.02, 1.0, 0.94))])
    nt.links.new(n.outputs['Fac'], ramp.inputs['Fac'])
    m, f, a, b, mout = _mix(nt, 'MULTIPLY', 1.0)
    nt.links.new(chk.outputs['Color'], a)
    nt.links.new(ramp.outputs['Color'], b)
    nt.links.new(mout, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.9
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.5
    bump.inputs['Distance'].default_value = 0.003
    nt.links.new(chk.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_twine():
    mat, nt, bsdf, out = _principled('M_Legacy_Twine')
    co = _obj_coords(nt)
    n = _noise(nt, 40.0, detail=3.0, distortion=1.5, coords=co)
    ramp = _ramp(nt, [(0.25, (0.075, 0.050, 0.026)), (0.72, (0.190, 0.132, 0.066))])
    nt.links.new(n.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.92
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.6
    bump.inputs['Distance'].default_value = 0.004
    nt.links.new(n.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


# =========================================================================== geometry helpers
def join_objects(objs, name):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.object
    ob.name = name
    ob.data.name = name + '_mesh'
    return ob


def triangulate_mod(ob):
    mod = ob.modifiers.new('Triangulate', 'TRIANGULATE')
    mod.quad_method = 'BEAUTY'
    mod.ngon_method = 'BEAUTY'
    apply_mod(ob, mod)


def uv_atlas(ob, margin=0.02):
    select_only(ob)
    if not ob.data.uv_layers:
        ob.data.uv_layers.new(name='UVMap')
    ob.data.uv_layers[0].name = 'UVMap'
    ob.data.uv_layers[0].active_render = True
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin, area_weight=0.0, correct_aspect=True)
    bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
    bpy.ops.object.mode_set(mode='OBJECT')


def rot_z(deg):
    return Matrix.Rotation(math.radians(deg), 3, 'Z')


# --------------------------------------------------------------------------- wood crate
def build_woodcrate(mats):
    woodx = mats['woodx']
    woodz = mats['woodz']
    dark = mats['wooddark']
    steel = mats['steel']
    twine = mats['twine']
    stencil = mats['stencil']
    obs = []
    W, D, H = 0.80, 0.60, 0.58
    # dark inner core so plank gaps read as depth, not see-through
    obs.append(box('core', (0, 0, H * 0.5 + 0.015), (W - 0.05, D - 0.05, H - 0.03), dark))
    # horizontal planks on the four sides (4 rows)
    rows = 4
    ph = H / rows
    pt = 0.028
    for k in range(rows):
        zc = ph * (k + 0.5) + 0.012
        # front (-Y) and back (+Y): grain along X
        for sy in (-1, 1):
            obs.append(box('plank_fb_%d_%d' % (k, sy), (0.0, sy * (D * 0.5 - pt * 0.5 + 0.004), zc),
                           (W - 0.012, pt, ph - 0.008), woodx, bevel=0.006, segments=1))
        # left/right: grain along Y is emulated by the Z-grain material rotated via thin battens
        for sx in (-1, 1):
            obs.append(box('plank_lr_%d_%d' % (k, sx), (sx * (W * 0.5 - pt * 0.5 + 0.004), 0.0, zc),
                           (pt, D - 0.012, ph - 0.008), woodz, bevel=0.006, segments=1))
    # lid: 4 planks running along Y (visible plank seams across the top)
    for k in range(4):
        xc = (k - 1.5) * (W * 0.25)
        obs.append(box('lid_plank_%d' % k, (xc, 0.0, H + 0.024), (W * 0.25 - 0.008, D + 0.02, 0.040),
                       woodx, bevel=0.007, segments=1))
    # lid cross battens
    for sx in (-1, 1):
        obs.append(box('lid_batten_%d' % sx, (sx * 0.245, 0.0, H + 0.056), (0.070, D + 0.04, 0.026),
                       woodz, bevel=0.006, segments=1))
        # steel corner straps on the lid corners
        for sy in (-1, 1):
            obs.append(box('lid_strap_%d_%d' % (sx, sy), (sx * (W * 0.5 - 0.030), sy * (D * 0.5 - 0.006), H + 0.024),
                           (0.060, 0.012, 0.052), steel, bevel=0.003, segments=1))
    # corner posts (Z grain) and top/bottom rails
    for sx in (-1, 1):
        for sy in (-1, 1):
            obs.append(box('post_%d_%d' % (sx, sy), (sx * (W * 0.5 - 0.016), sy * (D * 0.5 - 0.016), H * 0.5 + 0.016),
                           (0.058, 0.058, H + 0.02), woodz, bevel=0.008, segments=1))
    for sy in (-1, 1):
        for zc in (0.045, H - 0.030):
            obs.append(box('rail_fb_%d_%d' % (sy, int(zc * 1000)), (0.0, sy * (D * 0.5 + 0.008), zc),
                           (W - 0.10, 0.026, 0.058), woodx, bevel=0.006, segments=1))
    for sx in (-1, 1):
        for zc in (0.045, H - 0.030):
            obs.append(box('rail_lr_%d_%d' % (sx, int(zc * 1000)), (sx * (W * 0.5 + 0.008), 0.0, zc),
                           (0.026, D - 0.10, 0.058), woodz, bevel=0.006, segments=1))
    # steel corner protectors wrapping the bottom corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            obs.append(box('corner_f_%d_%d' % (sx, sy), (sx * (W * 0.5 + 0.011), sy * (D * 0.5 - 0.045), 0.060),
                           (0.010, 0.110, 0.120), steel, bevel=0.003, segments=1))
            obs.append(box('corner_s_%d_%d' % (sx, sy), (sx * (W * 0.5 - 0.045), sy * (D * 0.5 + 0.011), 0.060),
                           (0.110, 0.010, 0.120), steel, bevel=0.003, segments=1))
    # rope drop-handles on each end: two steel staples + rope bar
    for sx in (-1, 1):
        xh = sx * (W * 0.5 + 0.014)
        for sy in (-1, 1):
            obs.append(box('staple_%d_%d' % (sx, sy), (xh, sy * 0.085, 0.455), (0.022, 0.022, 0.050), steel, bevel=0.004, segments=1))
        obs.append(cyl('rope_%d' % sx, (xh + sx * 0.006, -0.105, 0.398), (xh + sx * 0.006, 0.105, 0.398),
                       0.013, 0.013, twine, sides=8))
    # stencil front (-Y): big calibre + small lot line + crate marking
    yf = -(D * 0.5 + 0.0085)
    obs.append(text_mesh('st_762', '7.62 MM', (0.0, yf - 0.004, 0.390), 0.105, stencil, extrude=0.0012))
    obs.append(text_mesh('st_lot', 'LOT 04-26', (0.0, yf - 0.004, 0.295), 0.050, stencil, extrude=0.0012))
    obs.append(text_mesh('st_mk', 'A.M.C.', (-0.235, yf - 0.004, 0.150), 0.040, stencil, extrude=0.0012))
    obs.append(text_mesh('st_fr', 'THIS SIDE UP', (0.215, yf - 0.004, 0.150), 0.030, stencil, extrude=0.0012))
    obs.append(text_mesh('st_up', '^', (0.215, yf - 0.004, 0.195), 0.050, stencil, extrude=0.0012))
    # stencil on lid (flat text lying on the lid planks between the battens)
    obs.append(text_mesh('st_lid', '7.62 MM', (0.0, 0.03, H + 0.0448), 0.082, stencil, extrude=0.001, flat=True))
    obs.append(text_mesh('st_lid2', 'LOT 04-26', (0.0, -0.135, H + 0.0448), 0.046, stencil, extrude=0.001, flat=True))
    return obs


# --------------------------------------------------------------------------- ammo box
def build_ammobox(mats):
    paint = mats['ammopaint']
    steel = mats['steel']
    dark = mats['steeldark']
    stencil = mats['stencil']
    obs = []
    # body skids
    for sy in (-1, 1):
        obs.append(box('skid_%d' % sy, (0.0, sy * 0.105, 0.008), (0.57, 0.040, 0.016), paint, bevel=0.004, segments=1))
    # lower can body
    obs.append(box('body', (0.0, 0.0, 0.160), (0.575, 0.325, 0.290), paint, bevel=0.014, segments=2))
    # rolled top lip of the can
    obs.append(box('lip', (0.0, 0.0, 0.303), (0.600, 0.350, 0.022), paint, bevel=0.008, segments=2))
    # lid
    obs.append(box('lid', (0.0, 0.0, 0.354), (0.612, 0.360, 0.080), paint, bevel=0.016, segments=2))
    # lid stiffening ribs on top
    for i, x in enumerate((-0.18, 0.0, 0.18)):
        obs.append(box('lid_rib_%d' % i, (x, 0.0, 0.397), (0.040, 0.300, 0.014), paint, bevel=0.005, segments=1))
    # front reinforcing ribs (vertical) on the can body
    for i, x in enumerate((-0.235, 0.235)):
        obs.append(box('front_rib_%d' % i, (x, -0.166, 0.155), (0.032, 0.014, 0.230), paint, bevel=0.005, segments=1))
    # side end ribs
    for sx in (-1, 1):
        for i, y in enumerate((-0.085, 0.085)):
            obs.append(box('side_rib_%d_%d' % (sx, i), (sx * 0.290, y, 0.155), (0.012, 0.030, 0.230), paint, bevel=0.004, segments=1))
    # rear hinge: pin + three knuckles protruding behind the lid
    obs.append(cyl('hinge_pin', (-0.235, 0.191, 0.322), (0.235, 0.191, 0.322), 0.009, 0.009, steel, sides=10))
    for i, x in enumerate((-0.200, 0.0, 0.200)):
        obs.append(box('hinge_%d' % i, (x, 0.187, 0.324), (0.060, 0.020, 0.032), dark, bevel=0.004, segments=1))
    # front latch (offset to the right so the front stencil panel stays clear), pin on the lid front
    lx = 0.150
    obs.append(box('latch_bracket', (lx, -0.178, 0.330), (0.090, 0.020, 0.034), dark, bevel=0.005, segments=1))
    obs.append(cyl('latch_pin', (lx - 0.038, -0.188, 0.322), (lx + 0.038, -0.188, 0.322), 0.007, 0.007, steel, sides=8))
    obs.append(box('latch_lever', (lx, -0.192, 0.268), (0.052, 0.016, 0.096), steel, bevel=0.005, segments=1,
                   rot=Matrix.Rotation(math.radians(-8.0), 3, 'X')))
    obs.append(box('latch_hook', (lx, -0.170, 0.214), (0.050, 0.026, 0.022), dark, bevel=0.004, segments=1))
    obs.append(box('latch_pad', (lx, -0.164, 0.168), (0.036, 0.014, 0.060), dark, bevel=0.004, segments=1))
    # front folding carry handle housing + handle bar
    obs.append(box('handle_plate', (0.0, -0.170, 0.120), (0.220, 0.012, 0.074), paint, bevel=0.006, segments=2))
    for sx in (-1, 1):
        obs.append(box('handle_arm_%d' % sx, (sx * 0.085, -0.190, 0.132), (0.022, 0.034, 0.020), steel, bevel=0.004, segments=1,
                       rot=Matrix.Rotation(math.radians(18.0), 3, 'X')))
    obs.append(cyl('handle_grip', (-0.078, -0.207, 0.148), (0.078, -0.207, 0.148), 0.020, 0.020, dark, sides=12))
    for sx in (-1, 1):
        obs.append(cyl('handle_ring_%d' % sx, (sx * 0.062, -0.207, 0.148), (sx * 0.074, -0.207, 0.148), 0.022, 0.022, steel, sides=12))
    # stencil on the left front panel (clear of the offset latch)
    yf = -0.1635
    sx0 = -0.068
    obs.append(text_mesh('st_cal', '7.62 MM', (sx0, yf - 0.004, 0.246), 0.056, stencil, extrude=0.0012))
    obs.append(text_mesh('st_lot', 'LOT 04-26', (sx0, yf - 0.004, 0.203), 0.027, stencil, extrude=0.001))
    obs.append(text_mesh('st_ctg', '500 CTG', (sx0, yf - 0.004, 0.170), 0.024, stencil, extrude=0.001))
    return obs


# --------------------------------------------------------------------------- tank trap
def build_tanktrap(mats):
    rust = mats['rust']
    weld = mats['weld']
    steel = mats['steel']
    obs = []
    # three mutually perpendicular angle-iron beams meeting at the origin
    L = 2.08
    leg = 0.115
    thick = 0.016
    d = Vector((1.0, 1.0, 1.0)).normalized()  # body diagonal becomes vertical
    # rotation taking (1,1,1)/sqrt3 -> Z
    axis = d.cross(Vector((0, 0, 1)))
    ang = d.angle(Vector((0, 0, 1)))
    R = Matrix.Rotation(ang, 3, axis.normalized())
    half = L * 0.5
    beams = []
    for i, (ax, roll) in enumerate(((Vector((1, 0, 0)), 45.0), (Vector((0, 1, 0)), 45.0), (Vector((0, 0, 1)), 45.0))):
        p0 = -ax * half
        p1 = ax * half
        b = angle_beam('beam_%d' % i, p0, p1, leg, thick, rust, roll_deg=roll, bevel=0.004)
        beams.append(b)
    # centre clamp: two square gusset plates sandwiching the crossing + bolts
    for sz in (-1, 1):
        plate = box('gusset_%d' % sz, (0.0, 0.0, sz * 0.060), (0.185, 0.185, 0.016), rust, bevel=0.004, segments=1)
        beams.append(plate)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                beams.append(cyl('bolt_%d_%d_%d' % (sx, sy, sz), (sx * 0.066, sy * 0.066, sz * 0.066),
                                 (sx * 0.066, sy * 0.066, sz * 0.086), 0.014, 0.012, steel, sides=6))
    # weld beads where the beams pass through the clamp
    for i, (ax, off) in enumerate(((Vector((1, 0, 0)), None), (Vector((0, 1, 0)), None), (Vector((0, 0, 1)), None))):
        for s in (-1, 1):
            c = ax * (s * 0.092)
            beams.append(box('weld_%d_%d' % (i, s), (c.x, c.y, c.z), (0.040, 0.084, 0.084) if i != 2 else (0.084, 0.084, 0.040),
                             weld, bevel=0.012, segments=1))
    # rotate so the body diagonal is vertical, then drop to ground and centre the XY footprint
    for b in beams:
        b.data.transform(R.to_4x4())
        b.data.update()
    xs = [v.co.x for b in beams for v in b.data.vertices]
    ys = [v.co.y for b in beams for v in b.data.vertices]
    zs = [v.co.z for b in beams for v in b.data.vertices]
    shift = (-(min(xs) + max(xs)) * 0.5, -(min(ys) + max(ys)) * 0.5, -min(zs))
    for b in beams:
        b.data.transform(Matrix.Translation(shift))
        b.data.update()
    return beams


# --------------------------------------------------------------------------- sandbags
BAG_E = 0.62


def _sgn_pow(x, e=BAG_E):
    return math.copysign(abs(x) ** e, x)


def _bag_core(nx, ny, nz, a, b, c, e=BAG_E, seed=0.0, lump=0.012, taper_amt=0.82):
    sx = _sgn_pow(nx, e)
    sy = _sgn_pow(ny, e)
    sz = _sgn_pow(nz, e)
    if lump > 0.0:
        nv = mnoise.noise(Vector((nx * 1.7 + seed, ny * 1.7, nz * 1.7)))
        sy *= 1.0 + 0.085 * nv
        sz *= 1.0 + 0.10 * nv
    ax = abs(sx)
    if ax > 0.66:
        k = (ax - 0.66) / 0.34
        taper = 1.0 - taper_amt * (k ** 1.55)
        sy *= taper
        sz *= taper
    z = c * sz
    if z < 0.0:
        z *= 0.70
    return Vector((a * sx, b * sy, z))


def make_bag(name, center, a, b, c, rotz_deg, mat_burlap, mat_twine, mat_web, seed=0.0, band=True):
    """One tied burlap sandbag: pillow body, twine ties at gathered ends, webbing band."""
    obs = []
    seg, rings = 18, 10
    grid = {}
    for r in range(1, rings):
        v = math.pi * r / rings
        nz = math.cos(v)
        rr = math.sin(v)
        for s in range(seg):
            ang = 2.0 * math.pi * s / seg
            grid[(r, s)] = _bag_core(rr * math.cos(ang), rr * math.sin(ang), nz, a, b, c, seed=seed)
    top_p = _bag_core(0.0, 0.0, 1.0, a, b, c, seed=seed)
    bot_p = _bag_core(0.0, 0.0, -1.0, a, b, c, seed=seed)
    z_off = -min(p.z for p in grid.values()) + 0.0015
    rz = Matrix.Rotation(math.radians(rotz_deg), 3, 'Z')
    ctr = Vector(center)
    xf = Matrix.Translation(ctr) @ rz.to_4x4()

    def to_world(p):
        return ctr + rz @ Vector((p.x, p.y, p.z + z_off))

    bm = bmesh.new()
    verts = {k: bm.verts.new(to_world(p)) for k, p in grid.items()}
    vtop = bm.verts.new(to_world(top_p))
    vbot = bm.verts.new(to_world(bot_p))
    for s in range(seg):
        s2 = (s + 1) % seg
        bm.faces.new((vtop, verts[(1, s)], verts[(1, s2)]))
        bm.faces.new((vbot, verts[(rings - 1, s2)], verts[(rings - 1, s)]))
        for r in range(1, rings - 1):
            bm.faces.new((verts[(r, s)], verts[(r + 1, s)], verts[(r + 1, s2)], verts[(r, s2)]))
    obs.append(link_bm(name + '_body', bm, mat_burlap, 80.0))

    def ring_pts(s0, n=16, scale=1.0):
        """Regular ring hugging the bag surface at sphere parameter nx = s0 (local space)."""
        rr = math.sqrt(max(0.0, 1.0 - s0 * s0))
        pts = []
        for i in range(n):
            ang = 2.0 * math.pi * i / n
            p = _bag_core(s0, rr * math.cos(ang), rr * math.sin(ang), a, b, c, lump=0.0)
            pts.append(Vector((p.x * scale, p.y * scale, p.z * scale + z_off)))
        return pts

    def sweep(rname, pts, sec_fn, mat, smooth_angle=65.0):
        """Sweep a small section around a ring (local points); transform once into world."""
        bm2 = bmesh.new()
        n = len(pts)
        rows = []
        for i, p in enumerate(pts):
            t = (pts[(i + 1) % n] - pts[(i - 1) % n]).normalized()
            radial = Vector((0.0, p.y, p.z - z_off))
            if radial.length < 1e-6:
                radial = Vector((0.0, 1.0, 0.0))
            radial.normalize()
            sec = sec_fn(t, radial)
            rows.append([bm2.verts.new(p + o) for o in sec])
        m = len(rows[0])
        for i in range(n):
            a_row = rows[i]
            b_row = rows[(i + 1) % n]
            for k in range(m):
                k2 = (k + 1) % m
                bm2.faces.new((a_row[k], a_row[k2], b_row[k2], b_row[k]))
        ob = link_bm(rname, bm2, mat, smooth_angle)
        ob.data.transform(xf)
        ob.data.update()
        return ob

    # twine ties on both gathered ends (slim cord hugging the cinched neck)
    r_tube = 0.0075

    def twine_sec(_t, radial, r_tube=r_tube):
        out = []
        ax = Vector((1.0, 0.0, 0.0))
        for k in range(5):
            ang = 2.0 * math.pi * k / 5
            out.append(radial * (r_tube * math.cos(ang)) + ax * (r_tube * math.sin(ang)))
        return out

    for sgn, tag in ((-1.0, 'a'), (1.0, 'b')):
        pts_t = ring_pts(sgn * 0.80, n=12, scale=1.010)
        obs.append(sweep(name + '_tie_' + tag, pts_t, twine_sec, mat_twine, 70.0))

    if band:
        pts_b = ring_pts(-0.24, n=16, scale=1.016)
        w_half = 0.024
        t_half = 0.0035

        def band_sec(_t, radial, w=w_half, th=t_half):
            ax = Vector((1.0, 0.0, 0.0))
            return [radial * th + ax * w, radial * th - ax * w, -radial * th - ax * w, -radial * th + ax * w]
        obs.append(sweep(name + '_band', pts_b, band_sec, mat_web, 55.0))
    return obs


def build_sandbag_single(mats):
    return make_bag('bag', (0.0, 0.0, 0.0), 0.305, 0.170, 0.112, 0.0,
                    mats['burlap'], mats['twine'], mats['webbing'], seed=1.3)


def build_sandbag_row(mats):
    obs = []
    obs += make_bag('bag_a', (-0.300, 0.0, 0.0), 0.305, 0.170, 0.112, 4.0,
                    mats['burlap'], mats['twine'], mats['webbing'], seed=2.1)
    obs += make_bag('bag_b', (0.300, 0.006, 0.0), 0.305, 0.170, 0.112, -3.5,
                    mats['burlap'], mats['twine'], mats['webbing'], seed=4.7)
    return obs


def build_sandbag_stack(mats):
    obs = []
    obs += make_bag('bag_a', (-0.300, 0.0, 0.0), 0.305, 0.170, 0.112, 3.0,
                    mats['burlap'], mats['twine'], mats['webbing'], seed=2.1)
    obs += make_bag('bag_b', (0.300, 0.004, 0.0), 0.305, 0.170, 0.112, -2.5,
                    mats['burlap'], mats['twine'], mats['webbing'], seed=4.7)
    obs += make_bag('bag_c', (0.006, -0.012, 0.198), 0.305, 0.166, 0.110, 7.0,
                    mats['burlap'], mats['twine'], mats['webbing'], seed=7.3, band=False)
    return obs


# =========================================================================== bake pipeline
def _new_img(name, non_color, size, fill=(0, 0, 0, 1)):
    old = bpy.data.images.get(name)
    if old is not None:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(name, width=size, height=size, alpha=False, float_buffer=False)
    img.generated_color = fill
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    return img


def _target_nodes(ob, image):
    for slot in ob.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes:
            continue
        nt = mat.node_tree
        node = nt.nodes.get('BAKE_TARGET')
        if node is None:
            node = nt.nodes.new('ShaderNodeTexImage')
            node.name = 'BAKE_TARGET'
            node.location = (-1200, -600)
        node.image = image
        for n in nt.nodes:
            n.select = False
        node.select = True
        nt.nodes.active = node


def _bake_socket_via_emit(ob, socket_name):
    """Bake a Principled input socket (Base Color / Metallic) to the active target via EMIT.

    Baking Base Color with a DIFFUSE pass returns black on metallic materials (no diffuse
    lobe), so the socket source is temporarily routed through an Emission shader instead.
    """
    restore = []
    for slot in ob.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes:
            continue
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        old_from = out.inputs['Surface'].links[0].from_socket
        em = nt.nodes.new('ShaderNodeEmission')
        em.name = 'BAKE_EMI'
        em.inputs['Strength'].default_value = 1.0
        sock = bsdf.inputs[socket_name]
        if sock.is_linked:
            nt.links.new(sock.links[0].from_socket, em.inputs['Color'])
        else:
            v = sock.default_value
            if hasattr(v, '__len__'):
                col = tuple(float(c) for c in v[:4])
                if len(col) == 3:
                    col = col + (1.0,)
            else:
                f = float(v)
                col = (f, f, f, 1.0)
            em.inputs['Color'].default_value = col
        nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
        restore.append((nt, out, old_from, em))
    bpy.ops.object.bake(type='EMIT', use_clear=True)
    for nt, out, old_from, em in restore:
        nt.links.new(old_from, out.inputs['Surface'])
        nt.nodes.remove(em)


def _save_img(img, path):
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()


def img_pixels(img):
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    return buf.reshape(h, w, 4)


def bake_prop(prop_name, ob, size):
    scene = bpy.context.scene
    try:
        scene.render.engine = 'CYCLES'
    except Exception:
        scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.render.bake.margin = 10
    scene.render.bake.use_clear = True
    scene.render.bake.use_selected_to_active = False
    try:
        scene.world.light_settings.distance = 0.25
    except Exception:
        pass
    select_only(ob)
    prefix = 'T_Legacy_' + prop_name
    base = _new_img(prefix + '_BaseColor', False, size, (0.3, 0.3, 0.3, 1))
    rough = _new_img(prefix + '_Rough', True, size, (0.7, 0.7, 0.7, 1))
    metal = _new_img(prefix + '_Metal', True, size, (0.0, 0.0, 0.0, 1))
    ao = _new_img(prefix + '_AO', True, size, (1.0, 1.0, 1.0, 1))
    normal = _new_img(prefix + '_Normal', True, size, (0.5, 0.5, 1.0, 1))

    _target_nodes(ob, base)
    _bake_socket_via_emit(ob, 'Base Color')
    paths = {
        'base': os.path.join(TEX_DIR, prop_name + '_BaseColor.png'),
        'normal': os.path.join(TEX_DIR, prop_name + '_Normal.png'),
        'orm': os.path.join(TEX_DIR, prop_name + '_ORM.png'),
    }
    _save_img(base, paths['base'])

    _target_nodes(ob, rough)
    bpy.ops.object.bake(type='ROUGHNESS', use_clear=True)
    _target_nodes(ob, metal)
    # metallic via emission of the socket/link feeding Metallic
    _bake_socket_via_emit(ob, 'Metallic')

    _target_nodes(ob, ao)
    bpy.ops.object.bake(type='AO', use_clear=True)
    _target_nodes(ob, normal)
    bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', use_clear=True)
    _save_img(normal, paths['normal'])

    # ORM = R(AO) G(Roughness) B(Metallic)
    a = img_pixels(ao)[..., 0]
    r = img_pixels(rough)[..., 0]
    m = img_pixels(metal)[..., 0]
    orm = _new_img(prefix + '_ORM', True, size, (1, 0.7, 0, 1))
    arr = np.ones((size * size, 4), dtype=np.float32)
    arr[:, 0] = np.clip(a.reshape(-1), 0.0, 1.0)
    arr[:, 1] = np.clip(r.reshape(-1), 0.0, 1.0)
    arr[:, 2] = np.clip(m.reshape(-1), 0.0, 1.0)
    orm.pixels.foreach_set(arr.reshape(-1))
    orm.update()
    _save_img(orm, paths['orm'])

    stats = {
        'base_mean': [round(float(v), 3) for v in img_pixels(base)[..., :3].reshape(-1, 3).mean(axis=0)],
        'rough_mean': round(float(r.mean()), 3),
        'metal_mean': round(float(m.mean()), 3),
        'ao_mean': round(float(a.mean()), 3),
    }
    for im in (base, rough, metal, ao, normal, orm):
        try:
            bpy.data.images.remove(im)
        except Exception:
            pass
    return paths, stats


def _image_node(nt, path, non_color):
    img = bpy.data.images.load(path, check_existing=True)
    try:
        img.reload()
    except Exception:
        pass
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    node = nt.nodes.new('ShaderNodeTexImage')
    node.image = img
    return node


def final_pbr(prop_name, paths):
    name = 'M_Legacy_' + prop_name
    old = bpy.data.materials.get(name)
    if old is not None:
        bpy.data.materials.remove(old)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    base = _image_node(nt, paths['base'], False)
    nt.links.new(base.outputs['Color'], bsdf.inputs['Base Color'])
    ntex = _image_node(nt, paths['normal'], True)
    nmap = nt.nodes.new('ShaderNodeNormalMap')
    nmap.inputs['Strength'].default_value = 1.0
    nt.links.new(ntex.outputs['Color'], nmap.inputs['Color'])
    nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    orm = _image_node(nt, paths['orm'], True)
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(orm.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
    nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
    group = bpy.data.node_groups.get('glTF Material Output')
    if group is None:
        group = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
    if not any(getattr(item, 'name', '') == 'Occlusion' for item in group.interface.items_tree):
        group.interface.new_socket(name='Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    gout = nt.nodes.new('ShaderNodeGroup')
    gout.node_tree = group
    nt.links.new(sep.outputs['Red'], gout.inputs['Occlusion'])
    return m


def glb_json(path):
    with open(path, 'rb') as f:
        data = f.read()
    jlen = struct.unpack_from('<I', data, 12)[0]
    return json.loads(data[20:20 + jlen].decode('utf-8'))


def process_prop(prop_name, builder, size, mats):
    parts = [p for p in builder(mats) if p is not None]
    ob = join_objects(parts, prop_name)
    select_only(ob)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # drop the object to the ground and centre it on X/Y bounds? keep authored origin (ground centre)
    zmin = min(v.co.z for v in ob.data.vertices)
    if abs(zmin) > 1e-5:
        ob.data.transform(Matrix.Translation((0.0, 0.0, -zmin)))
        ob.data.update()
    triangulate_mod(ob)
    uv_atlas(ob)
    paths, stats = bake_prop(prop_name, ob, size)
    mat = final_pbr(prop_name, paths)
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    out_path = os.path.join(OUT_DIR, 'prop_' + prop_name + '.glb')
    select_only(ob)
    bpy.ops.export_scene.gltf(
        filepath=out_path, export_format='GLB', use_selection=True,
        export_apply=False, export_yup=True, export_texcoords=True, export_normals=True,
        export_tangents=True, export_materials='EXPORT', export_image_format='AUTO',
        export_animations=False, export_extras=False, export_cameras=False, export_lights=False,
    )
    js = glb_json(out_path)
    tris = 0
    for mesh in js.get('meshes', []):
        for prim in mesh.get('primitives', []):
            if 'indices' in prim:
                tris += js['accessors'][prim['indices']]['count'] // 3
            else:
                tris += js['accessors'][prim['attributes']['POSITION']]['count'] // 3
    xs = [v.co.x for v in ob.data.vertices]
    ys = [v.co.y for v in ob.data.vertices]
    zs = [v.co.z for v in ob.data.vertices]
    info = {
        'name': prop_name,
        'glb': os.path.relpath(out_path, ROOT).replace('\\', '/'),
        'bytes': os.path.getsize(out_path),
        'triangles': tris,
        'verts': len(ob.data.vertices),
        'nodes': [n.get('name') for n in js.get('nodes', [])],
        'meshes': [m.get('name') for m in js.get('meshes', [])],
        'materials': [m.get('name') for m in js.get('materials', [])],
        'images': [i.get('name') for i in js.get('images', [])],
        'texture_size': size,
        'bbox_min': [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
        'bbox_max': [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
        'bake_stats': stats,
    }
    log('PROP', prop_name, 'tris', tris, 'bytes', info['bytes'],
        'bbox', info['bbox_min'], info['bbox_max'], 'imgs', len(info['images']))
    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(BLEND_OUT), 'legacy_' + prop_name + '.blend'))
    except Exception as exc:
        log('blend save skipped', exc)
    return info, ob


def make_materials():
    return {
        'woodx': mat_wood_x('M_Legacy_WoodX', 'X'),
        'woodz': mat_wood_x('M_Legacy_WoodZ', 'Z'),
        'wooddark': mat_wood_dark(),
        'steel': mat_steel('M_Legacy_Steel', base=(0.27, 0.28, 0.29), rough=(0.36, 0.58)),
        'steeldark': mat_steel('M_Legacy_SteelDark', base=(0.155, 0.16, 0.165), rough=(0.38, 0.60)),
        'stencil': mat_stencil('M_Legacy_Stencil'),
        'ammopaint': mat_ammo_paint(),
        'rust': mat_rust_steel(),
        'weld': mat_weld(),
        'burlap': mat_burlap(),
        'webbing': mat_webbing(),
        'twine': mat_twine(),
    }


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(BLEND_OUT), exist_ok=True)
    try:
        bpy.context.preferences.filepaths.save_version = 0
    except Exception:
        pass
    jobs = [
        ('Prop_WoodCrate', build_woodcrate, 1024),
        ('Prop_AmmoBox', build_ammobox, 1024),
        ('Prop_TankTrap', build_tanktrap, 1024),
        ('Prop_Sandbag_0_0', build_sandbag_single, 512),
        ('Prop_Sandbag_0_1', build_sandbag_row, 512),
        ('Prop_Sandbag_1_0', build_sandbag_stack, 512),
    ]
    report = {'generator': 'tools/blender/upgrade_legacy_props.py', 'props': {}}
    for prop_name, builder, size in jobs:
        clear_scene()
        if bpy.context.scene.world is None:
            bpy.context.scene.world = bpy.data.worlds.new('LegacyWorld')
        mats = make_materials()
        info, _ob = process_prop(prop_name, builder, size, mats)
        report['props'][prop_name] = info
    with open(METRICS_OUT, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    log('DONE', len(report['props']), 'props')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
