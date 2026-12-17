"""Fitted tactical outfit for the MPFB human (complete body first, then clothing/gear).

Opens ``soldier_rigged.blend`` (full MPFB body + worksuit + shoes + 53-bone rig +
12 clips) and adds a game-ready outfit on top of the body:

  Human.sleeve_l/r    long combat sleeves derived from the arm skin, skinned
  Human.glove_l/r     leather gloves (lower forearm -> fingertips), skinned
  Human.helmet        combat helmet: lowered dome + face cut + trim tube + NVG
                      mount + side rails + chin strap with chin cup
  Human.gaiter        neck gaiter (hides the collar seam, skinned neck/spine)
  Human.vest          lofted plate-carrier shell (closed, solid) + shoulder straps
  Human.magpouch_*    three magazine pouches + flaps on the vest front
  Human.adminpouch    upper chest admin pouch + velcro name tape
  Human.radio/antenna radio pouch + whip antenna on the left side of the vest
  Human.patch_l/r     velcro shoulder patches on the sleeves
  Human.backpack      rucksack + flap + side pockets + straps + buckles +
                      grab handle + horizontal compression webbing
  Human.belt          elliptical waist belt + buckle + two hip pouches + dump pouch
  Human.kneepad_l/r   rounded knee pads rigidly bound to the THIGH bones (they
                      stay over the kneecap when the calf rotates in run/crouch)
  Human.packstrap_l/r webbing straps from the rucksack over the shoulder pads

Then the body skin hidden under the worksuit / shoes / sleeves / gloves is
removed (``MASK`` step, like MakeHuman's delete groups) so no skin can poke
through the clothes in rest pose or in animation.  The complete unmasked body
is preserved in ``soldier_human.blend``.

The worksuit gets a triplanar-baked camo albedo (same pattern scale as the
sleeves, no more mismatched solid-brown patches), the shoes get dark leather,
and gear textures get softened normal maps.  Derived variant textures for the
hero (black helmet / ranger vest) and worker (yellow hard hat / orange hi-vis
vest / blue-grey camo) are written to textures/character as well.

Run (Blender 5.3):
  blender -b -t 4 --python tools/blender/add_clothing.py

Outputs: src/renderer/assets/models/human/soldier_equipped.blend and
asset-pipeline/human_gear_metrics.json.
"""
import json
import math
import os
import traceback

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
HUMAN_DIR = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models', 'human')
BLEND_IN = os.path.join(HUMAN_DIR, 'soldier_rigged.blend')
BLEND_OUT = os.path.join(HUMAN_DIR, 'soldier_equipped.blend')
TEXDIR = os.path.join(ROOT, 'src', 'renderer', 'assets', 'textures', 'character')
MH_ASSETS = os.path.join(ROOT, 'build-temp', 'makehuman_assets')
PIPE = os.path.join(ROOT, 'asset-pipeline')
METRICS = os.path.join(PIPE, 'human_gear_metrics.json')

FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
GEAR_PREFIXES = ('Human.helmet', 'Human.vest', 'Human.veststrap', 'Human.magpouch', 'Human.magflap',
                 'Human.magtab', 'Human.adminpouch', 'Human.adminflap', 'Human.backpack', 'Human.belt',
                 'Human.hip_', 'Human.hipflap', 'Human.buckle', 'Human.kneepad', 'Human.kneecap',
                 'Human.kneestrap', 'Human.glove', 'Human.packstrap', 'Human.packbuckle', 'Human.packhandle',
                 'Human.sleeve', 'Human.gaiter', 'Human.chinstrap', 'Human.chincup',
                 'Human.radio', 'Human.antenna', 'Human.patch', 'Human.nametape', 'Human.dumppouch',
                 'Human.sternum', 'Human.molle')


def log(*a):
    print('[CLOTHING]', *a)


def find_texture(fn):
    for base in (TEXDIR, MH_ASSETS):
        direct = os.path.join(base, fn)
        if os.path.isfile(direct):
            return direct
        for root, _dirs, files in os.walk(base):
            if fn in files:
                return os.path.join(root, fn)
    return None


# --------------------------------------------------------------------------- materials
def pbr_material(name, albedo, normal=None, rough=None, metallic=0.0, roughness=0.6):
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    for fn, non_color, target in ((albedo, False, 'base'), (normal, True, 'normal'), (rough, True, 'rough')):
        if not fn:
            continue
        path = fn if os.path.isabs(fn) else find_texture(fn)
        if not path or not os.path.isfile(path):
            log('missing texture', fn)
            continue
        img = bpy.data.images.load(path, check_existing=True)
        if non_color:
            img.colorspace_settings.name = 'Non-Color'
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = img
        tex.location = (-520, 220 if target == 'base' else (-80 if target == 'rough' else -340))
        if target == 'base':
            # Keep the socket default white so glTF exports baseColorTexture cleanly.
            bsdf.inputs['Base Color'].default_value = (1, 1, 1, 1)
            nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        elif target == 'rough':
            nt.links.new(tex.outputs['Color'], bsdf.inputs['Roughness'])
        else:
            nmap = nt.nodes.new('ShaderNodeNormalMap')
            nmap.location = (-240, -300)
            nt.links.new(tex.outputs['Color'], nmap.inputs['Color'])
            nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def _load_pixels(src, non_color=False):
    img = bpy.data.images.load(src, check_existing=False)
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    px = buf.reshape(-1, 4).copy()
    bpy.data.images.remove(img)
    return px, w, h


def _save_pixels(dst_path, px, w, h, alpha=False):
    out = bpy.data.images.new(os.path.splitext(os.path.basename(dst_path))[0], width=w, height=h, alpha=alpha)
    out.pixels.foreach_set(np.asarray(px, dtype=np.float32).reshape(-1))
    out.filepath_raw = dst_path
    out.file_format = 'PNG'
    out.save()
    bpy.data.images.remove(out)


def _derive_cached(dst_name, src):
    dst_path = os.path.join(TEXDIR, dst_name)
    if os.path.isfile(dst_path) and os.path.getmtime(dst_path) >= os.path.getmtime(src):
        return dst_path, False
    return dst_path, True


def soft_normal(src_name, dst_name, strength):
    """Scale an existing tangent normal map towards flat (keeps direction, lowers relief)."""
    src = find_texture(src_name)
    if not src:
        log('source normal missing', src_name)
        return None
    dst_path, need = _derive_cached(dst_name, src)
    if not need:
        return dst_path
    px, w, h = _load_pixels(src, True)
    nx = (px[:, 0] * 2.0 - 1.0) * strength
    ny = (px[:, 1] * 2.0 - 1.0) * strength
    nz = np.sqrt(np.clip(1.0 - nx * nx - ny * ny, 0.0, 1.0))
    out = np.ones_like(px)
    out[:, 0] = nx * 0.5 + 0.5
    out[:, 1] = ny * 0.5 + 0.5
    out[:, 2] = nz * 0.5 + 0.5
    _save_pixels(dst_path, out, w, h)
    log('derived normal', dst_name, (w, h), 'strength', strength)
    return dst_path


def colorize(src_name, dst_name, target, lo=0.7, hi=1.0):
    """Recolour a source albedo by its normalized luminance (hard hat / hi-vis vest)."""
    src = find_texture(src_name)
    if not src:
        log('source texture missing', src_name)
        return None
    dst_path, need = _derive_cached(dst_name, src)
    if not need:
        return dst_path
    px, w, h = _load_pixels(src)
    rgb = px[:, :3]
    lum = rgb[:, 0] * 0.2126 + rgb[:, 1] * 0.7152 + rgb[:, 2] * 0.0722
    lmin, lmax = float(lum.min()), float(lum.max())
    g = (lum - lmin) / max(1e-5, lmax - lmin)
    shade = lo + (hi - lo) * g
    out = np.ones_like(px)
    for c in range(3):
        out[:, c] = np.clip(shade * target[c], 0.0, 1.0)
    _save_pixels(dst_path, out, w, h)
    log('derived colorize', dst_name, (w, h))
    return dst_path


def normal_from_albedo(src_name, dst_name, strength=2.2, radius=2):
    """Pore-scale tangent normal map from the high-frequency luminance of a diffuse scan."""
    src = find_texture(src_name)
    if not src:
        log('source texture missing', src_name)
        return None
    dst_path, need = _derive_cached(dst_name, src)
    if not need:
        return dst_path
    px, w, h = _load_pixels(src)
    lum = (px[:, 0] * 0.2126 + px[:, 1] * 0.7152 + px[:, 2] * 0.0722).reshape(h, w).astype(np.float32)
    r = max(1, int(radius))
    pad = np.pad(lum, ((r + 1, r), (r + 1, r)), mode='edge')
    cs = np.cumsum(np.cumsum(pad, axis=0), axis=1)
    k = 2 * r + 1
    blur = (cs[k:k + h, k:k + w] - cs[0:h, k:k + w] - cs[k:k + h, 0:w] + cs[0:h, 0:w]) / float(k * k)
    height = (lum - blur) * strength
    gy, gx = np.gradient(height)
    nx = -gx
    ny = -gy
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + 1.0)
    out = np.ones((h, w, 4), dtype=np.float32)
    out[:, :, 0] = nx * inv * 0.5 + 0.5
    out[:, :, 1] = ny * inv * 0.5 + 0.5
    out[:, :, 2] = inv * 0.5 + 0.5
    _save_pixels(dst_path, out.reshape(-1, 4), w, h)
    log('derived normal from albedo', dst_name, (w, h))
    return dst_path


def boost_face_card(src_name, dst_name, alpha_gain=1.7, rgb_gain=0.78):
    """Denser, darker eyebrow hair card so brows read at gameplay distance."""
    src = find_texture(src_name)
    if not src:
        log('source texture missing', src_name)
        return None
    dst_path, need = _derive_cached(dst_name, src)
    if not need:
        return dst_path
    px, w, h = _load_pixels(src)
    out = px.copy()
    out[:, :3] = np.clip(out[:, :3] * rgb_gain, 0.0, 1.0)
    out[:, 3] = np.clip(out[:, 3] * alpha_gain, 0.0, 1.0)
    _save_pixels(dst_path, out, w, h, alpha=True)
    log('derived face card', dst_name, (w, h))
    return dst_path


def _tint_file(src_path, dst_path, gain, gamma=1.0, desat=0.0):
    px, w, h = _load_pixels(src_path)
    rgb = px[:, :3]
    if desat > 0.0:
        lum = rgb[:, 0:1] * 0.2126 + rgb[:, 1:2] * 0.7152 + rgb[:, 2:3] * 0.0722
        rgb = rgb + (lum - rgb) * desat
    rgb = np.clip(rgb, 0.0, None)
    rgb = np.power(rgb, gamma) * np.array(gain, dtype=np.float32)
    out = px.copy()
    out[:, :3] = np.clip(rgb, 0.0, 1.0)
    _save_pixels(dst_path, out, w, h)
    log('derived tinted', os.path.basename(dst_path), (w, h))
    return dst_path


CAMO_VARIANTS = {
    'hero': {'gain': (1.32, 1.22, 1.0), 'gamma': 0.95, 'desat': 0.0},
    'worker': {'gain': (0.72, 0.86, 1.12), 'gamma': 1.04, 'desat': 0.30},
}


def prep_derived_textures():
    """Derive camo tints, softened normals, skin maps, variant gear colours and boots."""
    def tinted(src_name, dst_name, gain, gamma=1.0, desat=0.0):
        dst_path = os.path.join(TEXDIR, dst_name)
        src = find_texture(src_name)
        if not src:
            log('source texture missing', src_name)
            return None
        if os.path.isfile(dst_path):
            try:
                if os.path.getmtime(dst_path) >= os.path.getmtime(src):
                    return dst_path
            except OSError:
                pass
        _tint_file(src, dst_path, gain, gamma, desat)
        return dst_path

    out = {}
    if find_texture('uniform_camo_albedo.png'):
        out['camo_albedo'] = find_texture('uniform_camo_albedo.png')
        out['camo_hero_albedo'] = tinted('uniform_camo_albedo.png', 'camo_hero_albedo.png', (1.32, 1.22, 1.0), gamma=0.95)
        out['camo_worker_albedo'] = tinted('uniform_camo_albedo.png', 'camo_worker_albedo.png', (0.72, 0.86, 1.12), gamma=1.04, desat=0.30)
    out['camo_normal'] = soft_normal('uniform_camo_normal.png', 'uniform_camo_normal_soft.png', 0.55)
    out['helmet_normal'] = soft_normal('helmet_normal.png', 'helmet_normal_soft.png', 0.36)
    out['vest_normal'] = soft_normal('vest_olive_normal.png', 'vest_olive_normal_soft.png', 0.80)
    # boots: dark brown leather that still shows laces / sole detail
    out['boots_albedo'] = tinted('shoes06_diffuse.png', 'boots_dark_albedo.png', (0.18, 0.15, 0.12), gamma=1.08, desat=0.35)
    # soldier skin: warm tanned tone, pore-scale normal, denser eyebrows / fuller hair
    out['skin_albedo'] = tinted('young_lightskinned_male_diffuse.png', 'skin_soldier_albedo.png', (0.82, 0.71, 0.62), gamma=1.12, desat=0.08)
    out['skin_normal'] = normal_from_albedo('young_lightskinned_male_diffuse.png', 'skin_soldier_normal.png', strength=2.2, radius=2)
    out['brow'] = boost_face_card('eyebrow001.png', 'brow_soldier.png', 1.7, 0.78)
    out['hair'] = boost_face_card('short02_diffuse.png', 'hair_dark_albedo.png', 1.65, 0.55)
    # neck gaiter / shemagh cloth (olive-brown knit) + shoulder/chest patches per class
    out['cloth_albedo'] = tinted('canvas_khaki_albedo.png', 'cloth_olive_albedo.png', (0.46, 0.47, 0.33), gamma=1.15, desat=0.25)
    out['cloth_normal'] = 'canvas_khaki_normal.png'
    out['cloth_rough'] = 'canvas_khaki_rough.png'
    out['patch_soldier'] = tinted('canvas_khaki_albedo.png', 'patch_soldier_albedo.png', (0.55, 0.62, 0.40), gamma=1.10, desat=0.35)
    out['patch_hero'] = tinted('canvas_khaki_albedo.png', 'patch_hero_albedo.png', (0.66, 0.13, 0.09), gamma=1.05, desat=0.10)
    out['patch_worker'] = tinted('canvas_khaki_albedo.png', 'patch_worker_albedo.png', (0.94, 0.75, 0.07), gamma=1.0, desat=0.05)
    # class-specific gear colours (retextured at export: hero = black kit, worker = hard hat + hi-vis)
    out['hardhat_albedo'] = colorize('helmet_albedo.png', 'hardhat_yellow_albedo.png', (0.95, 0.70, 0.07), lo=0.72, hi=1.0)
    out['hivis_albedo'] = colorize('vest_olive_albedo.png', 'vest_hivis_albedo.png', (0.96, 0.43, 0.05), lo=0.60, hi=1.0)
    out['helmet_black'] = tinted('helmet_albedo.png', 'helmet_black_albedo.png', (0.36, 0.35, 0.37), gamma=1.08, desat=0.45)
    out['vest_black'] = tinted('vest_olive_albedo.png', 'vest_black_albedo.png', (0.42, 0.48, 0.40), gamma=1.05, desat=0.20)
    return out


def build_materials(tex):
    camo = pbr_material('M_Human_Camo', tex.get('camo_albedo') or 'uniform_camo_albedo.png',
                        tex.get('camo_normal') or 'uniform_camo_normal.png', 'uniform_camo_rough.png', metallic=0.0, roughness=0.8)
    boots = pbr_material('M_Human_Boots', tex.get('boots_albedo') or 'boots_dark_albedo.png',
                         None, None, metallic=0.0, roughness=0.55)
    return {
        'camo': camo,
        'boots': boots,
        'helmet': pbr_material('M_Human_Helmet', 'helmet_albedo.png', tex.get('helmet_normal') or 'helmet_normal.png', 'helmet_rough.png', metallic=0.08, roughness=0.58),
        'vest': pbr_material('M_Human_Vest', 'vest_olive_albedo.png', tex.get('vest_normal') or 'vest_olive_normal.png', 'vest_olive_rough.png', metallic=0.03, roughness=0.74),
        'canvas': pbr_material('M_Human_Canvas', 'canvas_khaki_albedo.png', 'canvas_khaki_normal.png', 'canvas_khaki_rough.png', metallic=0.0, roughness=0.82),
        'nylon': pbr_material('M_Human_Nylon', 'nylon_black_albedo.png', 'nylon_black_normal.png', 'nylon_black_rough.png', metallic=0.0, roughness=0.66),
        'leather': pbr_material('M_Human_Leather', 'leather_albedo.png', 'leather_normal.png', 'leather_rough.png', metallic=0.0, roughness=0.6),
        'metal': pbr_material('M_Human_Metal', 'gunmetal_albedo.png', 'gunmetal_normal.png', 'gunmetal_rough.png', metallic=0.85, roughness=0.42),
        'cloth': pbr_material('M_Human_Cloth', tex.get('cloth_albedo') or 'cloth_olive_albedo.png',
                              tex.get('cloth_normal') or 'canvas_khaki_normal.png', tex.get('cloth_rough') or 'canvas_khaki_rough.png',
                              metallic=0.0, roughness=0.88),
        'patch': pbr_material('M_Human_Patch', tex.get('patch_soldier') or 'patch_soldier_albedo.png',
                              'canvas_khaki_normal.png', 'canvas_khaki_rough.png', metallic=0.0, roughness=0.86),
    }


# --------------------------------------------------------------------------- helpers
def set_active(ob):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def shade_by_angle(ob, angle_deg=42.0):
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


def uv_unwrap(ob, margin=0.02):
    set_active(ob)
    if not ob.data.uv_layers:
        ob.data.uv_layers.new(name='UVMap')
    ob.data.uv_layers[0].name = 'UVMap'
    ob.data.uv_layers[0].active_render = True
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin, area_weight=0.0, correct_aspect=True)
    bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
    bpy.ops.object.mode_set(mode='OBJECT')


def finish_rig(ob, rig):
    ob.parent = rig
    ob.matrix_parent_inverse = rig.matrix_world.inverted()
    mod = ob.modifiers.new('Armature', 'ARMATURE')
    mod.object = rig
    mod.use_vertex_groups = True
    mod.use_bone_envelopes = False


def link_object(name, mesh):
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def mesh_from_bmesh(name, bm, recalc=True):
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(name + '_mesh')
    bm.to_mesh(me)
    bm.free()
    return link_object(name, me)


def bone_weights(obj, bone_names):
    idx2name = {g.index: g.name for g in obj.vertex_groups if g.name in bone_names}
    out = []
    for v in obj.data.vertices:
        d = {}
        for ge in v.groups:
            n = idx2name.get(ge.group)
            if n and ge.weight > 1e-5:
                d[n] = d.get(n, 0.0) + ge.weight
        s = sum(d.values())
        if s > 1e-6:
            d = {k: w / s for k, w in d.items()}
        out.append(d)
    return out


def face_region_weight(face, weights, names):
    tot = 0.0
    for v in face.verts:
        d = weights[v.index]
        tot += sum(d.get(n, 0.0) for n in names)
    return tot / max(1, len(face.verts))


def extract_shell(src_obj, name, pred, offset, thickness, mat, rig, weights,
                  smooth_angle=42.0, uv_margin=0.02, decimate=1.0):
    """Duplicate faces selected by ``pred(center, face)`` pushed along vertex normals."""
    bm = bmesh.new()
    bm.from_mesh(src_obj.data)
    bm.normal_update()
    sel = [f for f in bm.faces if pred(f.calc_center_median(), f)]
    if not sel:
        raise RuntimeError('empty region for ' + name)
    nb = bmesh.new()
    vmap = {}
    order = []
    for f in sel:
        nvs = []
        for v in f.verts:
            nv = vmap.get(v.index)
            if nv is None:
                nv = nb.verts.new(v.co + v.normal * offset)
                vmap[v.index] = nv
                order.append(v.index)
            nvs.append(nv)
        try:
            nb.faces.new(nvs)
        except ValueError:
            pass
    nb.normal_update()
    me = bpy.data.meshes.new(name + '_mesh')
    nb.to_mesh(me)
    nb.free()
    bm.free()
    ob = link_object(name, me)

    groups = {}
    for new_i, src_i in enumerate(order):
        for gname, w in weights[src_i].items():
            if w <= 1e-5:
                continue
            vg = groups.get(gname)
            if vg is None:
                vg = ob.vertex_groups.new(name=gname)
                groups[gname] = vg
            vg.add([new_i], w, 'REPLACE')

    set_active(ob)
    if thickness > 0.0:
        mod = ob.modifiers.new('ShellSolidify', 'SOLIDIFY')
        mod.thickness = thickness
        mod.offset = -1.0
        mod.use_rim = True
        mod.use_even_offset = False
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if decimate < 0.999:
        mod = ob.modifiers.new('ShellDecimate', 'DECIMATE')
        mod.decimate_type = 'COLLAPSE'
        mod.ratio = decimate
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)

    shade_by_angle(ob, smooth_angle)
    uv_unwrap(ob, uv_margin)
    ob.data.materials.append(mat)
    finish_rig(ob, rig)
    log(name, 'src_faces', len(sel), 'verts', len(ob.data.vertices), 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))
    return ob


def rounded_box(name, center, size, bevel, mat, bone, rig, segments=2, smooth_angle=40.0, rot=None):
    """Bevelled box skinned rigidly to one bone; optional rotation Matrix."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    ob = bpy.context.object
    ob.name = name
    ob.data.name = name + '_mesh'
    ob.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel and bevel > 0.0:
        mod = ob.modifiers.new('Bevel', 'BEVEL')
        mod.width = min(bevel, min(size) * 0.48)
        mod.segments = segments
        mod.limit_method = 'ANGLE'
        bpy.ops.object.modifier_apply(modifier=mod.name)
    xform = Matrix.Translation(Vector(center))
    if rot is not None:
        xform = xform @ rot.to_4x4()
    ob.data.transform(xform)
    ob.data.update()
    vg = ob.vertex_groups.new(name=bone)
    vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    shade_by_angle(ob, smooth_angle)
    uv_unwrap(ob, 0.02)
    ob.data.materials.append(mat)
    finish_rig(ob, rig)
    log(name, 'verts', len(ob.data.vertices), 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))
    return ob


def bone_world(rig, name):
    b = rig.data.bones.get(name)
    if b is None:
        raise RuntimeError('bone missing: ' + name)
    return (rig.matrix_world @ b.matrix_local).translation.copy()


def smooth_path(points, subdiv=4, closed=False):
    """Catmull-Rom resampling of a 3D polyline."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    if n < 3 or subdiv <= 1:
        return pts
    out = []
    segs = n if closed else n - 1
    for i in range(segs):
        if closed or i > 0:
            p0 = pts[(i - 1) % n]
        else:
            p0 = pts[0] + (pts[0] - pts[1])
        p1 = pts[i % n]
        p2 = pts[(i + 1) % n]
        if closed or i + 2 < n:
            p3 = pts[(i + 2) % n]
        else:
            p3 = pts[-1] + (pts[-1] - pts[-2])
        for s in range(subdiv):
            t = s / float(subdiv)
            t2 = t * t
            t3 = t2 * t
            out.append(0.5 * ((2.0 * p1) + (-p0 + p2) * t
                              + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                              + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3))
    if not closed:
        out.append(pts[-1])
    return out


def project_to_surface(bvh, guide_points, offset=0.005, keep_first=False):
    """Snap guide points to the nearest surface and lift along the surface normal."""
    pts = []
    nrms = []
    for i, p in enumerate(guide_points):
        p = Vector(p)
        if keep_first and i == 0:
            pts.append(p)
            nrms.append(None)
            continue
        loc, nrm, _idx, _dist = bvh.find_nearest(p, 0.08)
        if loc is None:
            pts.append(p)
            nrms.append(None)
            continue
        pts.append(loc + nrm * offset)
        nrms.append(nrm.copy())
    for i, nrm in enumerate(nrms):
        if nrm is None:
            ref = nrms[i + 1] if i + 1 < len(nrms) and nrms[i + 1] is not None else (nrms[i - 1] if i > 0 and nrms[i - 1] is not None else Vector((0, -1, 0)))
            nrms[i] = ref.copy()
    return pts, nrms


def arm_bone_names(side, include_hand=False):
    names = set()
    if include_hand:
        names.update({'hand_' + side})
        for finger in FINGERS:
            for i in (1, 2, 3):
                names.add('%s_0%d_%s' % (finger, i, side))
    return names


# --------------------------------------------------------------------------- shells
def build_sleeves(body, rig, weights, mats, bones):
    obs = []
    for side, sign in (('l', 1.0), ('r', -1.0)):
        shoulder = bone_world(rig, 'upperarm_' + side)
        elbow = bone_world(rig, 'lowerarm_' + side)
        wrist = bone_world(rig, 'hand_' + side)
        axis = (wrist - shoulder).normalized()
        length = (wrist - shoulder).length
        arm = {'upperarm_' + side, 'lowerarm_' + side}
        hand_names = arm_bone_names(side, include_hand=True)

        def pred(c, f, sign=sign, shoulder=shoulder, axis=axis, length=length, arm=arm, hand_names=hand_names):
            if c.x * sign < 0.11:
                return False
            if face_region_weight(f, weights, arm) < 0.55:
                return False
            if face_region_weight(f, weights, hand_names) > 0.25:
                return False
            t = (c - shoulder).dot(axis) / length
            return 0.40 <= t <= 0.93

        obs.append(extract_shell(body, 'Human.sleeve_' + side, pred, offset=0.0065, thickness=0.0040,
                                 mat=mats['camo'], rig=rig, weights=weights, smooth_angle=60.0, decimate=0.72))
    return obs


def build_gloves(body, rig, weights, mats, bones):
    obs = []
    for side, sign in (('l', 1.0), ('r', -1.0)):
        elbow = bone_world(rig, 'lowerarm_' + side)
        wrist = bone_world(rig, 'hand_' + side)
        axis = (wrist - elbow).normalized()
        length = (wrist - elbow).length
        arm = arm_bone_names(side, include_hand=True)
        arm.add('lowerarm_' + side)

        def pred(c, f, sign=sign, elbow=elbow, axis=axis, length=length, arm=arm):
            if c.x * sign < 0.12:
                return False
            if face_region_weight(f, weights, arm) < 0.60:
                return False
            return (c - elbow).dot(axis) > 0.46 * length

        obs.append(extract_shell(body, 'Human.glove_' + side, pred, offset=0.0045, thickness=0.0036,
                                 mat=mats['leather'], rig=rig, weights=weights, smooth_angle=60.0, decimate=0.42))
    return obs


# --------------------------------------------------------------------------- vest / straps
VEST_RINGS = [
    # z, rx, ry, cy
    (1.010, 0.166, 0.126, -0.044),
    (1.060, 0.168, 0.128, -0.045),
    (1.130, 0.172, 0.130, -0.046),
    (1.205, 0.190, 0.146, -0.038),
    (1.265, 0.190, 0.141, -0.031),
    (1.300, 0.182, 0.128, -0.029),
]
VEST_THICK = 0.016


def vest_front_y(z):
    rings = VEST_RINGS
    for i in range(len(rings) - 1):
        z0, rx0, ry0, cy0 = rings[i]
        z1, rx1, ry1, cy1 = rings[i + 1]
        if z0 <= z <= z1:
            t = (z - z0) / (z1 - z0)
            return (cy0 + (cy1 - cy0) * t) - (ry0 + (ry1 - ry0) * t)
    return rings[-1][3] - rings[-1][2]


def build_closed_tube(name, rings, thickness, mat, bone, rig, n=48, smooth_angle=50.0, uv_margin=0.02):
    """Closed solid shell: outer loft + inner loft + top/bottom rim quads."""
    bm = bmesh.new()
    outer = []
    inner = []
    for z, rx, ry, cy in rings:
        ro = []
        ri = []
        for i in range(n):
            a = 2.0 * math.pi * i / n
            ca, sa = math.cos(a), math.sin(a)
            ro.append(bm.verts.new((rx * ca, cy + ry * sa, z)))
            ri.append(bm.verts.new(((rx - thickness) * ca, cy + (ry - thickness) * sa, z)))
        outer.append(ro)
        inner.append(ri)
    for r in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((outer[r][i], outer[r][j], outer[r + 1][j], outer[r + 1][i]))
            bm.faces.new((inner[r][j], inner[r][i], inner[r + 1][i], inner[r + 1][j]))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((outer[-1][i], outer[-1][j], inner[-1][j], inner[-1][i]))
        bm.faces.new((outer[0][j], outer[0][i], inner[0][i], inner[0][j]))
    bm.normal_update()
    ob = mesh_from_bmesh(name, bm)
    vg = ob.vertex_groups.new(name=bone)
    vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    shade_by_angle(ob, smooth_angle)
    uv_unwrap(ob, uv_margin)
    ob.data.materials.append(mat)
    finish_rig(ob, rig)
    log(name, 'verts', len(ob.data.vertices), 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))
    return ob


def build_ribbon(name, points, width, thickness, mat, bone, rig, smooth_angle=44.0, uv_margin=0.02):
    """Sweep a rectangular section along a path; width along world X, thickness along X x T."""
    bm = bmesh.new()
    rings = []
    xaxis = Vector((1, 0, 0))
    n = len(points)
    for i, p in enumerate(points):
        if i == 0:
            t = (points[1] - points[0]).normalized()
        elif i == n - 1:
            t = (points[-1] - points[-2]).normalized()
        else:
            t = (points[i + 1] - points[i - 1]).normalized()
        nrm = xaxis.cross(t)
        if nrm.length < 1e-6:
            nrm = Vector((0, 0, 1))
        nrm.normalize()
        hw = width * 0.5
        ht = thickness * 0.5
        corners = [p - xaxis * hw - nrm * ht, p + xaxis * hw - nrm * ht,
                   p + xaxis * hw + nrm * ht, p - xaxis * hw + nrm * ht]
        rings.append([bm.verts.new(c) for c in corners])
    for i in range(n - 1):
        a = rings[i]
        b = rings[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    bm.normal_update()
    ob = mesh_from_bmesh(name, bm)
    vg = ob.vertex_groups.new(name=bone)
    vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    shade_by_angle(ob, smooth_angle)
    uv_unwrap(ob, uv_margin)
    ob.data.materials.append(mat)
    finish_rig(ob, rig)
    log(name, 'verts', len(ob.data.vertices), 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))
    return ob


def build_strap(name, points, width, thickness, mat, bone, rig, normals=None, closed=False,
                smooth_angle=44.0, uv_margin=0.02):
    """Sweep a rectangular strap along a 3D polyline.

    ``normals`` (optional, one per point) gives the outward surface normal at every
    point so the strap's width lies tangent to the surface (chin strap, sternum
    strap, helmet rim trim, grab handles).  Without normals the strap width stays
    along world X (over-the-shoulder arcs).
    """
    pts = [Vector(p) for p in points]
    n = len(pts)
    bm = bmesh.new()
    rings = []
    nrm_list = [Vector(v).normalized() for v in normals] if normals is not None else None
    for i, p in enumerate(pts):
        if closed:
            t = (pts[(i + 1) % n] - pts[(i - 1) % n]).normalized()
        elif i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        if nrm_list is not None:
            nn = nrm_list[i]
            side = nn.cross(t)
            if side.length < 1e-6:
                side = Vector((1, 0, 0))
            side.normalize()
            nrm = t.cross(side).normalized()
        else:
            side = Vector((1, 0, 0)) - t * t.x
            if side.length < 1e-6:
                side = Vector((1, 0, 0))
            side.normalize()
            nrm = t.cross(side).normalized()
        hw = width * 0.5
        ht = thickness * 0.5
        corners = [p - side * hw - nrm * ht, p + side * hw - nrm * ht,
                   p + side * hw + nrm * ht, p - side * hw + nrm * ht]
        rings.append([bm.verts.new(c) for c in corners])
    segs = n if closed else n - 1
    for i in range(segs):
        a = rings[i]
        b = rings[(i + 1) % n]
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    if not closed:
        bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
        bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    ob = mesh_from_bmesh(name, bm, recalc=False)
    vg = ob.vertex_groups.new(name=bone)
    vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    shade_by_angle(ob, smooth_angle)
    uv_unwrap(ob, uv_margin)
    ob.data.materials.append(mat)
    finish_rig(ob, rig)
    log(name, 'verts', len(ob.data.vertices), 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))
    return ob


def build_rod(name, p0, p1, r0, r1, mat, bone, rig, sides=8, smooth_angle=60.0, uv_margin=0.02):
    """Capped tapered cylinder between two points (antenna, radio knob, pins)."""
    a = Vector(p0)
    b = Vector(p1)
    axis = (b - a).normalized()
    ref = Vector((1, 0, 0)) if abs(axis.x) < 0.8 else Vector((0, 1, 0))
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
    bm.faces.new(tuple(reversed(rings[0])))
    bm.faces.new(tuple(rings[1]))
    bm.normal_update()
    ob = mesh_from_bmesh(name, bm)
    vg = ob.vertex_groups.new(name=bone)
    vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    shade_by_angle(ob, smooth_angle)
    uv_unwrap(ob, uv_margin)
    ob.data.materials.append(mat)
    finish_rig(ob, rig)
    log(name, 'verts', len(ob.data.vertices), 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))
    return ob


def arch_points(x, y_front, y_back, z_end_front, z_end_back, z_top, samples=18, power=0.72):
    pts = []
    y_mid = 0.5 * (y_front + y_back)
    half = 0.5 * (y_back - y_front)
    for i in range(samples + 1):
        s = i / samples
        y = y_mid - half * math.cos(math.pi * s)
        z_end = z_end_front + (z_end_back - z_end_front) * s
        lift = math.sin(math.pi * s) ** power
        z = z_end + (z_top - z_end) * lift
        pts.append(Vector((x, y, z)))
    return pts


def make_bvh(objs):
    verts = []
    polys = []
    offset = 0
    for ob in objs:
        me = ob.data
        mw = ob.matrix_world
        verts.extend([mw @ v.co for v in me.vertices])
        for p in me.polygons:
            polys.append([offset + i for i in p.vertices])
        offset += len(me.vertices)
    return BVHTree.FromPolygons(verts, polys)


def vest_ring_at(z):
    rings = VEST_RINGS
    if z <= rings[0][0]:
        return rings[0][1:]
    for i in range(len(rings) - 1):
        z0, rx0, ry0, cy0 = rings[i]
        z1, rx1, ry1, cy1 = rings[i + 1]
        if z0 <= z <= z1:
            t = (z - z0) / (z1 - z0)
            return rx0 + (rx1 - rx0) * t, ry0 + (ry1 - ry0) * t, cy0 + (cy1 - cy0) * t
    return rings[-1][1:]


def vest_surface_y(x, z, front=True, out=0.0):
    """Outer front/back Y of the vest shell at lateral offset x (plus outward offset)."""
    rx, ry, cy = vest_ring_at(z)
    s = math.sqrt(max(0.0, 1.0 - (x / rx) ** 2))
    if front:
        return cy - ry * s - out
    return cy + ry * s + out


def smooth_values(vals, passes=2):
    v = list(vals)
    for _ in range(passes):
        nv = []
        for i in range(len(v)):
            lo = v[max(0, i - 1)]
            hi = v[min(len(v) - 1, i + 1)]
            nv.append(0.25 * lo + 0.5 * v[i] + 0.25 * hi)
        v = nv
    return v


def strap_arch_path(x, z_front_levels, z_back_levels, surface_bvh, offset=0.008, n_top=17):
    """Conforming over-the-shoulder strap path: chest front -> shoulder arc -> back.

    Top arc heights are raycast against the actual vest + worksuit surfaces so the
    strap hugs the shoulder instead of standing up like a rigid arch.
    """
    half = offset
    # 1) front vertical run on the vest chest
    front = [Vector((x, vest_surface_y(x, z, True, half), z)) for z in z_front_levels]
    # 2) shoulder top arc against the real geometry
    rx, ry, cy = vest_ring_at(1.30)
    span = ry * math.sqrt(max(0.0, 1.0 - (x / rx) ** 2))
    ys = [cy - span + 0.014 + (2.0 * span - 0.028) * i / (n_top - 1) for i in range(n_top)]
    zs = []
    for y in ys:
        loc, _n, _i, _d = surface_bvh.ray_cast(Vector((x, y, 1.66)), Vector((0, 0, -1)), 0.7)
        zs.append(loc.z if loc is not None else 1.30)
    zs = smooth_values(zs, passes=2)
    top = [Vector((x, y, z + half + 0.002)) for y, z in zip(ys, zs)]
    # 3) back run down the vest back (top of the list is nearest the shoulder)
    back = [Vector((x, vest_surface_y(x, z, False, half), z)) for z in z_back_levels]
    return front + top + back


def build_shoulder_rigging(rig, mats, vest, worksuit):
    """Vest shoulder straps + backpack straps + sternum strap, all conforming."""
    obs = []
    surface = make_bvh([vest, worksuit])
    for side, sx in (('l', 1), ('r', -1)):
        x = sx * 0.080
        pts = strap_arch_path(x, [1.185, 1.225, 1.260, 1.285, 1.300],
                              [1.278, 1.250, 1.215, 1.185], surface, offset=0.010, n_top=17)
        obs.append(build_strap('Human.veststrap_' + side, pts, 0.060, 0.018, mats['vest'],
                               'spine_02', rig, smooth_angle=50.0))
        # padded shoulder underside reads as a thicker strap near the top
        xp = sx * 0.112
        pts2 = strap_arch_path(xp, [1.150, 1.190, 1.230, 1.268, 1.296, 1.300],
                               [1.292, 1.268], surface, offset=0.007, n_top=17)
        obs.append(build_strap('Human.packstrap_' + side, pts2, 0.036, 0.009, mats['nylon'],
                               'spine_02', rig, smooth_angle=50.0))
        # side-release buckle on the front pack strap
        z_b = 1.222
        yb = vest_surface_y(xp, z_b, True, 0.012)
        obs.append(rounded_box('Human.packbuckle_' + side, (xp, yb - 0.006, z_b),
                               (0.042, 0.018, 0.050), 0.005, mats['nylon'], 'spine_02', rig, segments=2))
        obs.append(rounded_box('Human.packbuckle_metal_' + side, (xp, yb - 0.016, z_b),
                               (0.026, 0.006, 0.014), 0.002, mats['metal'], 'spine_02', rig, segments=1))
    # sternum strap across the chest linking the two pack straps
    z_s = 1.292
    spts = []
    snrm = []
    for i in range(13):
        x = -0.112 + 0.224 * i / 12.0
        y = vest_surface_y(x, z_s, True, 0.016)
        spts.append(Vector((x, y, z_s)))
        rx, ry, cy = vest_ring_at(z_s)
        n = Vector((x / (rx * rx), (y - cy) / (ry * ry), 0.0))
        snrm.append(n.normalized())
    obs.append(build_strap('Human.sternumstrap', spts, 0.020, 0.006, mats['nylon'], 'spine_02', rig,
                           normals=snrm, smooth_angle=50.0))
    yb = vest_surface_y(0.0, z_s, True, 0.016)
    obs.append(rounded_box('Human.sternumbuckle', (0.0, yb - 0.007, z_s), (0.034, 0.014, 0.030),
                           0.004, mats['metal'], 'spine_02', rig, segments=2))
    return obs


def build_vest(rig, mats, worksuit):
    vest = build_closed_tube('Human.vest', VEST_RINGS, VEST_THICK, mats['vest'], 'spine_02', rig)
    obs = [vest]
    # mastoid / collar shape: a slightly raised neck guard ring at the back of the vest
    obs.extend(build_shoulder_rigging(rig, mats, vest, worksuit))
    # magazine pouches on the lower front
    fy = vest_front_y(1.095) - VEST_THICK
    for i, x in enumerate((-0.066, 0.0, 0.066)):
        obs.append(rounded_box('Human.magpouch_%d' % (i + 1), (x, fy - 0.020, 1.092),
                               (0.058, 0.050, 0.112), 0.010, mats['canvas'], 'spine_02', rig, segments=2))
        obs.append(rounded_box('Human.magflap_%d' % (i + 1), (x, fy - 0.049, 1.132),
                               (0.062, 0.018, 0.044), 0.006, mats['leather'], 'spine_02', rig, segments=1))
        # pull tabs
        obs.append(rounded_box('Human.magtab_%d' % (i + 1), (x, fy - 0.057, 1.112),
                               (0.014, 0.006, 0.026), 0.002, mats['nylon'], 'spine_02', rig, segments=1))
    # upper chest admin pouch + name tape
    ay = vest_front_y(1.238) - VEST_THICK
    obs.append(rounded_box('Human.adminpouch', (0.0, ay - 0.014, 1.238), (0.150, 0.040, 0.082),
                           0.012, mats['vest'], 'spine_03', rig, segments=2))
    obs.append(rounded_box('Human.adminflap', (0.0, ay - 0.036, 1.268), (0.140, 0.012, 0.016),
                           0.004, mats['nylon'], 'spine_03', rig, segments=1))
    obs.append(rounded_box('Human.nametape', (0.0, ay - 0.0355, 1.239), (0.088, 0.006, 0.024),
                           0.002, mats['canvas'], 'spine_03', rig, segments=1))
    # class-coloured chest patch on the admin pouch (left of the name tape)
    obs.append(rounded_box('Human.patchchest', (0.060, ay - 0.0360, 1.268), (0.026, 0.006, 0.018),
                           0.002, mats['patch'], 'spine_03', rig, segments=1))
    # side MOLLE webbing rows on both flanks (subtle raised strips)
    for sx in (1, -1):
        for zz in (1.085, 1.130, 1.175):
            rx, ry, cy = vest_ring_at(zz)
            pts = []
            for k in range(7):
                a = (0.0 if sx > 0 else math.pi) + sx * (-0.62 + 1.24 * k / 6.0)
                ca, sa = math.cos(a), math.sin(a)
                p = Vector((rx * ca, cy + ry * sa, zz))
                nrm = Vector((ca / rx, sa / ry, 0.0)).normalized()
                pts.append(p + nrm * 0.004)
            obs.append(build_strap('Human.molle_%s_%d' % ('l' if sx > 0 else 'r', int(zz * 1000)),
                                   pts, 0.018, 0.006, mats['canvas'], 'spine_02', rig,
                                   normals=[(p - Vector((0, cy, zz))).normalized() for p in pts], smooth_angle=50.0))
    return obs


def build_backpack(rig, mats):
    obs = []
    obs.append(rounded_box('Human.backpack', (0.0, 0.182, 1.158), (0.250, 0.150, 0.300),
                           0.030, mats['vest'], 'spine_03', rig, segments=3))
    obs.append(rounded_box('Human.backpack_flap', (0.0, 0.184, 1.300), (0.262, 0.160, 0.070),
                           0.022, mats['vest'], 'spine_03', rig, segments=2))
    for side, sx in (('l', -1), ('r', 1)):
        obs.append(rounded_box('Human.backpack_pocket_' + side, (sx * 0.146, 0.182, 1.060),
                               (0.060, 0.110, 0.150), 0.018, mats['canvas'], 'spine_03', rig, segments=2))
        obs.append(rounded_box('Human.backpack_strap_' + side, (sx * 0.072, 0.2605, 1.215),
                               (0.024, 0.012, 0.225), 0.004, mats['leather'], 'spine_03', rig, segments=1))
        obs.append(rounded_box('Human.backpack_buckle_' + side, (sx * 0.072, 0.2665, 1.128),
                               (0.036, 0.014, 0.028), 0.004, mats['metal'], 'spine_03', rig, segments=1))
        # side compression strap with buckle on each side pocket
        obs.append(rounded_box('Human.backpack_pocketstrap_' + side, (sx * 0.178, 0.182, 1.085),
                               (0.006, 0.052, 0.018), 0.002, mats['leather'], 'spine_03', rig, segments=1))
        obs.append(rounded_box('Human.backpack_pocketbuckle_' + side, (sx * 0.181, 0.182, 1.085),
                               (0.006, 0.014, 0.026), 0.002, mats['metal'], 'spine_03', rig, segments=1))
    # horizontal compression webbing rows on the back face
    for z in (1.245, 1.095):
        obs.append(rounded_box('Human.backpack_comp_%d' % int(z * 1000), (0.0, 0.2595, z),
                               (0.242, 0.007, 0.020), 0.003, mats['nylon'], 'spine_03', rig, segments=1))
    # top grab handle: arched webbing loop sitting on the flap
    n = 15
    hpts = []
    hn = []
    for i in range(n):
        s = i / float(n - 1)
        ang = math.pi * s
        x = -0.062 * math.cos(ang)
        z = 1.331 + 0.050 * math.sin(ang)
        hpts.append(Vector((x, 0.183, z)))
        hn.append(Vector((math.cos(ang) * 0.45, 0.0, math.sin(ang) + 0.30)).normalized())
    obs.append(build_strap('Human.packhandle', hpts, 0.024, 0.012, mats['leather'], 'spine_03', rig,
                           normals=hn, smooth_angle=50.0))
    return obs


# --------------------------------------------------------------------------- belt
def build_belt(rig, mats):
    obs = []
    cy, rx, ry, z = -0.034, 0.160, 0.114, 0.975
    thick, height, n = 0.014, 0.056, 64
    bm = bmesh.new()
    outer_b, outer_t, inner_b, inner_t = [], [], [], []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        ox, oy = (rx + thick) * ca, cy + (ry + thick) * sa
        ix, iy = rx * ca, cy + ry * sa
        outer_b.append(bm.verts.new((ox, oy, z - height / 2)))
        outer_t.append(bm.verts.new((ox, oy, z + height / 2)))
        inner_b.append(bm.verts.new((ix, iy, z - height / 2)))
        inner_t.append(bm.verts.new((ix, iy, z + height / 2)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((outer_b[i], outer_b[j], outer_t[j], outer_t[i]))
        bm.faces.new((inner_b[j], inner_b[i], inner_t[i], inner_t[j]))
        bm.faces.new((outer_t[i], outer_t[j], inner_t[j], inner_t[i]))
        bm.faces.new((outer_b[j], outer_b[i], inner_b[i], inner_b[j]))
    bm.normal_update()
    belt = mesh_from_bmesh('Human.belt', bm)
    vg = belt.vertex_groups.new(name='pelvis')
    vg.add(list(range(len(belt.data.vertices))), 1.0, 'REPLACE')
    shade_by_angle(belt, 42.0)
    uv_unwrap(belt, 0.02)
    belt.data.materials.append(mats['leather'])
    finish_rig(belt, rig)
    log('Human.belt', 'verts', len(belt.data.vertices), 'tris', sum(len(p.vertices) - 2 for p in belt.data.polygons))
    obs.append(belt)
    front_y = cy - ry - thick
    obs.append(rounded_box('Human.buckle', (0.0, front_y - 0.010, z), (0.066, 0.022, 0.056),
                           0.007, mats['metal'], 'pelvis', rig, segments=2))
    for side, sx in (('l', -1), ('r', 1)):
        obs.append(rounded_box('Human.hip_' + side, (sx * 0.200, -0.020, 0.962),
                               (0.050, 0.090, 0.108), 0.014, mats['canvas'], 'pelvis', rig, segments=2))
        obs.append(rounded_box('Human.hipflap_' + side, (sx * 0.200, -0.020, 1.004),
                               (0.054, 0.094, 0.020), 0.006, mats['leather'], 'pelvis', rig, segments=1))
    return obs


# --------------------------------------------------------------------------- helmet
HELMET_PROFILE = [
    # z, rx, ry, cy  (fitted close to the MPFB skull: top of head is z=1.667)
    (1.450, 0.084, 0.098, -0.046),
    (1.480, 0.095, 0.113, -0.048),
    (1.520, 0.102, 0.122, -0.050),
    (1.560, 0.105, 0.126, -0.051),
    (1.600, 0.101, 0.121, -0.050),
    (1.640, 0.087, 0.103, -0.048),
    (1.670, 0.060, 0.071, -0.045),
    (1.692, 0.030, 0.036, -0.043),
]


def helmet_profile_at(z):
    prof = HELMET_PROFILE
    if z <= prof[0][0]:
        return prof[0][1:]
    if z >= prof[-1][0]:
        return prof[-1][1:]
    for i in range(len(prof) - 1):
        z0, rx0, ry0, cy0 = prof[i]
        z1, rx1, ry1, cy1 = prof[i + 1]
        if z0 <= z <= z1:
            t = (z - z0) / (z1 - z0)
            return rx0 + (rx1 - rx0) * t, ry0 + (ry1 - ry0) * t, cy0 + (cy1 - cy0) * t
    return prof[-1][1:]


def helmet_rim_z(a):
    """Rim height by angle: brow high at the front (-Y), low over the nape (+Y)."""
    s = math.sin(a)
    c = math.cos(a)
    return 1.533 - 0.078 * s - 0.006 * c * c * (1.0 - 0.4 * abs(s))


def build_helmet(rig, mats):
    n = 48
    fracs = [0.0, 0.12, 0.26, 0.41, 0.56, 0.70, 0.82, 0.92, 0.985]
    top_z = 1.700
    bm = bmesh.new()
    cols = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        z0 = helmet_rim_z(a)
        col = []
        for f in fracs:
            z = z0 + (1.690 - z0) * f
            rx, ry, cy = helmet_profile_at(z)
            col.append(bm.verts.new((rx * math.cos(a), cy + ry * math.sin(a), z)))
        cols.append(col)
    for i in range(n):
        j = (i + 1) % n
        for k in range(len(fracs) - 1):
            bm.faces.new((cols[i][k], cols[j][k], cols[j][k + 1], cols[i][k + 1]))
    top_c = bm.verts.new((0.0, -0.043, top_z))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((cols[i][-1], cols[j][-1], top_c))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    ob = mesh_from_bmesh('Human.helmet', bm, recalc=False)
    set_active(ob)
    mod = ob.modifiers.new('HelmetSolidify', 'SOLIDIFY')
    mod.thickness = 0.012
    mod.offset = -1.0
    mod.use_rim = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    vg = ob.vertex_groups.new(name='head')
    vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    shade_by_angle(ob, 46.0)
    uv_unwrap(ob, 0.02)
    ob.data.materials.append(mats['helmet'])
    finish_rig(ob, rig)
    log('Human.helmet', 'verts', len(ob.data.vertices), 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))
    obs = [ob]

    # rubber edge trim wrapping the lower rim
    n_loop = 48
    tpts = []
    tn = []
    for i in range(n_loop):
        a = 2.0 * math.pi * i / n_loop
        z = helmet_rim_z(a) + 0.008
        rx, ry, cy = helmet_profile_at(z)
        ca, sa = math.cos(a), math.sin(a)
        tpts.append(Vector(((rx + 0.003) * ca, cy + (ry + 0.003) * sa, z)))
        tn.append(Vector((ca / rx, sa / ry, 0.0)).normalized())
    obs.append(build_strap('Human.helmettrim', tpts, 0.018, 0.008, mats['nylon'], 'head', rig,
                           normals=tn, closed=True, smooth_angle=55.0))

    # goggle / helmet-cover band running parallel to the rim
    bpts = []
    bn = []
    for i in range(n_loop):
        a = 2.0 * math.pi * i / n_loop
        z = helmet_rim_z(a) + 0.052
        rx, ry, cy = helmet_profile_at(z)
        ca, sa = math.cos(a), math.sin(a)
        bpts.append(Vector(((rx + 0.004) * ca, cy + (ry + 0.004) * sa, z)))
        bn.append(Vector((ca / rx, sa / ry, 0.0)).normalized())
    obs.append(build_strap('Human.helmetband', bpts, 0.024, 0.007, mats['cloth'], 'head', rig,
                           normals=bn, closed=True, smooth_angle=55.0))

    # front NVG mount shroud, seated on the dome at z=1.632
    _, ry_m, cy_m = helmet_profile_at(1.632)
    y_m = cy_m - ry_m
    obs.append(rounded_box('Human.helmetmount', (0.0, y_m - 0.004, 1.632), (0.042, 0.022, 0.050),
                           0.006, mats['nylon'], 'head', rig, segments=2))
    obs.append(rounded_box('Human.helmetmountplate', (0.0, y_m - 0.017, 1.632), (0.024, 0.008, 0.028),
                           0.003, mats['metal'], 'head', rig, segments=1))
    # side accessory rails with two bolts each
    rx_r, _, _ = helmet_profile_at(1.562)
    for side, sx in (('l', 1), ('r', -1)):
        obs.append(rounded_box('Human.helmetrail_' + side, (sx * (rx_r - 0.001), -0.052, 1.562),
                               (0.012, 0.100, 0.022), 0.004, mats['nylon'], 'head', rig, segments=2))
        for k, yb in enumerate((-0.084, -0.020)):
            obs.append(rounded_box('Human.helmetbolt_%s%d' % (side, k), (sx * (rx_r + 0.008), yb, 1.562),
                                   (0.008, 0.012, 0.012), 0.002, mats['metal'], 'head', rig, segments=1))
    return obs


def build_chinstrap(rig, mats, body):
    """Chin strap hugging the cheeks and jaw + leather chin cup under the chin."""
    obs = []
    surface = make_bvh([body])
    guide_side = [
        (0.098, -0.104, 1.520),
        (0.091, -0.112, 1.492),
        (0.081, -0.120, 1.464),
        (0.066, -0.132, 1.440),
        (0.046, -0.144, 1.424),
        (0.026, -0.150, 1.416),
    ]
    for side, sx in (('l', 1.0), ('r', -1.0)):
        a0 = -0.38 if sx > 0 else math.pi + 0.38
        z0 = helmet_rim_z(a0) + 0.004
        rx, ry, cy = helmet_profile_at(z0)
        anchor = Vector(((rx + 0.006) * math.cos(a0), cy + (ry + 0.006) * math.sin(a0), z0))
        guide = [Vector((sx * x, y, z)) for x, y, z in guide_side]
        dense = smooth_path([anchor] + guide, subdiv=3)
        pts, nrms = project_to_surface(surface, dense, offset=0.0055, keep_first=True)
        pts[0] = anchor
        obs.append(build_strap('Human.chinstrap_' + side, pts, 0.017, 0.006, mats['nylon'], 'head', rig,
                               normals=nrms, smooth_angle=55.0))
    obs.append(rounded_box('Human.chincup', (0.0, -0.137, 1.421), (0.056, 0.030, 0.026),
                           0.009, mats['leather'], 'head', rig, segments=3))
    return obs


# --------------------------------------------------------------------------- neck gaiter
GAITER_RINGS = [
    # z, rx, ry, cy  (olive knit gaiter covering the worksuit collar / neck seam)
    (1.392, 0.094, 0.074, -0.016),
    (1.408, 0.085, 0.066, -0.019),
    (1.424, 0.077, 0.060, -0.022),
    (1.440, 0.070, 0.056, -0.024),
    (1.456, 0.066, 0.053, -0.025),
    (1.472, 0.063, 0.051, -0.025),
    (1.484, 0.061, 0.049, -0.025),
]


def build_gaiter(rig, mats):
    return [build_closed_tube('Human.gaiter', GAITER_RINGS, 0.006, mats['cloth'], 'neck_01', rig,
                              n=36, smooth_angle=70.0)]


# --------------------------------------------------------------------------- radio / shoulder patches
def build_radio(rig, mats):
    obs = []
    obs.append(rounded_box('Human.radio', (0.198, -0.026, 1.168), (0.046, 0.066, 0.118),
                           0.010, mats['nylon'], 'spine_02', rig, segments=2))
    obs.append(rounded_box('Human.radiopouch', (0.196, -0.026, 1.140), (0.052, 0.074, 0.070),
                           0.008, mats['canvas'], 'spine_02', rig, segments=2))
    obs.append(rounded_box('Human.radiodisplay', (0.2225, -0.044, 1.198), (0.005, 0.028, 0.020),
                           0.001, mats['metal'], 'spine_02', rig, segments=1))
    obs.append(build_rod('Human.antenna_base', (0.198, -0.006, 1.225), (0.198, -0.006, 1.246),
                         0.014, 0.012, mats['metal'], 'spine_02', rig, sides=8))
    obs.append(build_rod('Human.antenna', (0.198, -0.006, 1.246), (0.206, 0.004, 1.505),
                         0.0065, 0.0030, mats['nylon'], 'spine_02', rig, sides=6))
    return obs


def build_patches(rig, mats, sleeves):
    """Velcro backing + class-coloured patch conformed to the outer sleeve surface.

    A fixed bone-relative offset left the flat patch hovering off the deltoid like
    a fin; here the patch is placed at the nearest sleeve-surface point and its
    thickness sinks the edges slightly into the cloth so it reads as a sewn patch.
    """
    obs = []
    surface = make_bvh([s for s in sleeves if s is not None])
    for side in ('l', 'r'):
        shoulder = bone_world(rig, 'upperarm_' + side)
        elbow = bone_world(rig, 'lowerarm_' + side)
        d = (elbow - shoulder).normalized()
        axis_pt = shoulder + (elbow - shoulder) * 0.46
        sx = 1.0 if side == 'l' else -1.0
        probe = axis_pt + Vector((sx * 0.22, 0.0, 0.02))
        loc, nrm, _idx, _dist = surface.find_nearest(probe, 0.6)
        if loc is None:
            continue
        if nrm.x * sx < 0.0:
            nrm = -nrm
        zaxis = nrm.normalized()
        xaxis = d - zaxis * d.dot(zaxis)
        if xaxis.length < 1e-4:
            xaxis = Vector((0, 1, 0))
        xaxis.normalize()
        yaxis = zaxis.cross(xaxis).normalized()
        rot = Matrix((xaxis, yaxis, zaxis)).transposed()
        obs.append(rounded_box('Human.patchbase_' + side, loc + zaxis * 0.0060, (0.086, 0.060, 0.007),
                               0.0028, mats['nylon'], 'upperarm_' + side, rig, segments=2, rot=rot, smooth_angle=50.0))
        obs.append(rounded_box('Human.patch_' + side, loc + zaxis * 0.0112, (0.074, 0.048, 0.006),
                               0.0024, mats['patch'], 'upperarm_' + side, rig, segments=2, rot=rot, smooth_angle=50.0))
    return obs


# --------------------------------------------------------------------------- kneepads
def build_kneepads(rig, mats):
    """Knee pads bound to the THIGH bones so they stay over the knee when it bends."""
    obs = []
    for side in ('l', 'r'):
        knee = bone_world(rig, 'calf_' + side)
        cx = knee.x
        obs.append(rounded_box('Human.kneepad_' + side, (cx, knee.y - 0.084, knee.z + 0.020),
                               (0.106, 0.054, 0.146), 0.024, mats['nylon'], 'thigh_' + side, rig, segments=3))
        obs.append(rounded_box('Human.kneecap_' + side, (cx, knee.y - 0.113, knee.z + 0.020),
                               (0.070, 0.022, 0.098), 0.014, mats['leather'], 'thigh_' + side, rig, segments=3))
    return obs


# --------------------------------------------------------------------------- body mask
def mask_body_under_garments(body, weights, garments, keep_bones=('Root', 'head', 'neck_01')):
    """Remove body skin covered by the outfit (head + neck stay; cloth/shoe bones go).

    The MPFB body is fitted to the clothes but at tight spots (shoulders, thighs,
    ankles) the skin surface sits slightly outside the garment.  Deleting every
    body face whose vertices are predominantly weighted to clothed bones gives a
    clean game-ready body mask (same idea as MakeHuman delete groups) and keeps
    the full unmasked body in ``soldier_human.blend``.
    """
    me = body.data
    covered = set()
    for v in me.vertices:
        d = weights[v.index]
        cloth = sum(w for b, w in d.items() if b not in keep_bones)
        if cloth >= 0.5:
            covered.add(v.index)

    # Safety check: body vertices that sit far from any garment must never be masked.
    deps = bpy.context.evaluated_depsgraph_get()
    verts = []
    polys = []
    offset = 0
    for g in garments:
        gm = g.data
        mw = g.matrix_world
        verts.extend([mw @ v.co for v in gm.vertices])
        for p in gm.polygons:
            polys.append([offset + i for i in p.vertices])
        offset += len(gm.vertices)
    bvh = BVHTree.FromPolygons(verts, polys)
    leaked = 0
    for idx in list(covered):
        co = me.vertices[idx].co
        _hit, _n, _i, dist = bvh.find_nearest(co, 0.12)
        if dist is None or dist > 0.12:
            covered.discard(idx)
            leaked += 1
    log('MASK garment verts', offset, 'covered body verts', len(covered), 'of', len(me.vertices), 'safety-unmasked', leaked)

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    del_faces = [f for f in bm.faces if all(v.index in covered for v in f.verts)]
    bmesh.ops.delete(bm, geom=del_faces, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(me)
    bm.free()
    me.update()
    remain = sum(len(p.vertices) - 2 for p in me.polygons)
    log('MASK body faces removed', len(del_faces), 'remaining tris', remain)
    return {'removed_faces': len(del_faces), 'remaining_tris': remain, 'covered_verts': len(covered), 'safety_unmasked': leaked}


# --------------------------------------------------------------------------- worksuit camo bake
def bake_worksuit_camo(worksuit, scale=2.4, size=1024):
    """Bake an object-space triplanar camo pattern onto the worksuit UV atlas.

    The MPFB worksuit uses a packed body atlas, so tiling the camo image directly
    with its 0-1 UVs smears huge mismatched blobs across the body.  A one-sample
    Cycles EMIT bake of a BOX-projected camo texture (pattern period ~0.42 m)
    writes a consistent ground-scale pattern that matches the smart-projected
    sleeves.  Returns (albedo_path, rough_path); paths are None on failure.
    """
    out_albedo = os.path.join(TEXDIR, 'worksuit_camo_albedo.png')
    out_rough = os.path.join(TEXDIR, 'worksuit_camo_rough.png')
    camo_src = find_texture('uniform_camo_albedo.png')
    rough_src = find_texture('uniform_camo_rough.png')
    if not camo_src:
        log('bake: camo source missing')
        return None, None
    scene = bpy.context.scene
    prev_engine = scene.render.engine
    prev_samples = getattr(scene.cycles, 'samples', None) if hasattr(scene, 'cycles') else None
    try:
        scene.render.engine = 'CYCLES'
    except Exception as exc:
        log('bake: cannot switch to Cycles', exc)
        return None, None
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 1
    try:
        scene.cycles.use_denoising = False
    except Exception:
        pass

    mat = bpy.data.materials.new('__BakeWorksuit')
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    emi = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(emi.outputs['Emission'], out.inputs['Surface'])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mapn = nt.nodes.new('ShaderNodeMapping')
    mapn.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object'], mapn.inputs['Vector'])

    def make_tex(path, non_color):
        img = bpy.data.images.load(path, check_existing=True)
        img.colorspace_settings.name = 'Non-Color' if non_color else 'sRGB'
        node = nt.nodes.new('ShaderNodeTexImage')
        node.image = img
        node.projection = 'BOX'
        node.projection_blend = 0.25
        nt.links.new(mapn.outputs['Vector'], node.inputs['Vector'])
        return node

    alb_node = make_tex(camo_src, False)
    rough_node = make_tex(rough_src, True) if rough_src else None
    target = nt.nodes.new('ShaderNodeTexImage')
    target.image = None
    for n in nt.nodes:
        n.select = False
    target.select = True
    nt.nodes.active = target

    worksuit.data.materials.clear()
    worksuit.data.materials.append(mat)
    set_active(worksuit)

    def do_bake(path, color_space, tex_node, label):
        nt.links.new(tex_node.outputs['Color'], emi.inputs['Color'])
        img = bpy.data.images.new(label, width=size, height=size, alpha=False)
        img.colorspace_settings.name = color_space
        target.image = img
        for n in nt.nodes:
            n.select = (n == target)
        nt.nodes.active = target
        bpy.ops.object.bake(type='EMIT', margin=16, use_clear=True)
        img.filepath_raw = path
        img.file_format = 'PNG'
        img.save()
        import numpy as _np
        buf = _np.empty(size * size * 4, dtype=_np.float32)
        img.pixels.foreach_get(buf)
        px = buf.reshape(-1, 4)
        log('baked', os.path.basename(path), 'mean rgb', [round(float(v), 3) for v in px[:, :3].mean(axis=0)],
            'min', round(float(px[:, :3].min()), 3), 'max', round(float(px[:, :3].max()), 3))
        bpy.data.images.remove(img)
        return os.path.isfile(path)

    ok_a = False
    ok_r = False
    try:
        ok_a = do_bake(out_albedo, 'sRGB', alb_node, 'ws_camo_albedo')
        if rough_node is not None:
            ok_r = do_bake(out_rough, 'Non-Color', rough_node, 'ws_camo_rough')
    except Exception as exc:
        log('bake failed', exc)
        traceback.print_exc()
    finally:
        worksuit.data.materials.clear()
        bpy.data.materials.remove(mat)
        scene.render.engine = prev_engine
        if prev_samples is not None:
            scene.cycles.samples = prev_samples
    if not ok_a:
        return None, None
    return out_albedo, (out_rough if ok_r else None)


def derive_worksuit_variants():
    """Tint the baked worksuit albedo for hero / worker so it matches their sleeves."""
    src = os.path.join(TEXDIR, 'worksuit_camo_albedo.png')
    if not os.path.isfile(src):
        return []
    outs = []
    for name, spec in CAMO_VARIANTS.items():
        dst = os.path.join(TEXDIR, 'worksuit_camo_%s_albedo.png' % name)
        _tint_file(src, dst, spec['gain'], spec['gamma'], spec['desat'])
        outs.append(dst)
    return outs


# --------------------------------------------------------------------------- merge gear
GEAR_MERGE_NAMES = {
    'M_Human_Camo': 'Sleeves',
    'M_Human_Helmet': 'Helmet',
    'M_Human_Vest': 'Vest',
    'M_Human_Canvas': 'Pouches',
    'M_Human_Nylon': 'NylonGear',
    'M_Human_Leather': 'LeatherGear',
    'M_Human_Metal': 'MetalGear',
    'M_Human_Cloth': 'ClothGear',
    'M_Human_Patch': 'PatchGear',
}


def merge_gear_by_material(gear):
    """Join gear pieces sharing a material into one skinned mesh and tile-pack their UVs.

    Each piece keeps its own non-overlapping UV islands inside a grid cell of the
    shared tiling PBR texture, so the merged mesh has a single draw call and still
    non-overlapping UVs across the whole object.
    """
    groups = {}
    for ob in gear:
        mat_name = ob.data.materials[0].name
        groups.setdefault(mat_name, []).append(ob)
    result = []
    for mat_name, obs in groups.items():
        n = len(obs)
        if n > 1:
            cols = int(math.ceil(math.sqrt(n)))
            rows = int(math.ceil(n / cols))
            margin = 0.012
            for i, ob in enumerate(obs):
                c = i % cols
                r = i // cols
                uv = ob.data.uv_layers.active.data
                for loop in ob.data.loops:
                    u, v = uv[loop.index].uv
                    uv[loop.index].uv = ((c + margin + u * (1 - 2 * margin)) / cols,
                                         (r + margin + v * (1 - 2 * margin)) / rows)
                ob.data.update()
            bpy.ops.object.select_all(action='DESELECT')
            for ob in obs:
                ob.select_set(True)
            active = obs[0]
            bpy.context.view_layer.objects.active = active
            bpy.ops.object.join()
            merged = active
        else:
            merged = obs[0]
        merged.name = 'Gear_' + GEAR_MERGE_NAMES.get(mat_name, mat_name.split('_')[-1])
        merged.data.name = merged.name + '_mesh'
        merged.data.update()
        log('MERGED', merged.name, 'pieces', n, 'tris', sum(len(p.vertices) - 2 for p in merged.data.polygons))
        result.append(merged)
    return result


# --------------------------------------------------------------------------- checks / main
def uv_stats(ob):
    me = ob.data
    uv = me.uv_layers.active.data
    us = [uv[l.index].uv.x for l in me.loops]
    vs = [uv[l.index].uv.y for l in me.loops]
    inside = min(us) >= -1e-4 and max(us) <= 1 + 1e-4 and min(vs) >= -1e-4 and max(vs) <= 1 + 1e-4
    return {'u': [round(min(us), 4), round(max(us), 4)], 'v': [round(min(vs), 4), round(max(vs), 4)], 'inside_0_1': bool(inside)}


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_IN)
    rig = bpy.data.objects.get('Human.rig')
    body = bpy.data.objects.get('Human')
    worksuit = bpy.data.objects.get('Human.male_worksuit01')
    shoes = bpy.data.objects.get('Human.shoes06')
    if rig is None or body is None or worksuit is None:
        raise RuntimeError('expected Human.rig / Human / Human.male_worksuit01 in ' + BLEND_IN)

    for ob in list(bpy.data.objects):
        if ob.name.startswith(GEAR_PREFIXES):
            bpy.data.objects.remove(ob, do_unlink=True)
    # drop leftover gear materials from a previous save
    for mat in list(bpy.data.materials):
        if mat.name.startswith('M_Human_') and mat.users == 0:
            bpy.data.materials.remove(mat)

    # closed mouth: teeth would poke through the lips
    for ob in list(bpy.data.objects):
        if ob.type == 'MESH' and 'teeth' in ob.name.lower():
            bpy.data.objects.remove(ob, do_unlink=True)

    tex = prep_derived_textures()
    mats = build_materials(tex)

    worksuit.data.materials.clear()
    worksuit.data.materials.append(mats['camo'])
    if shoes is not None:
        shoes.data.materials.clear()
        shoes.data.materials.append(mats['boots'])

    for ob in bpy.data.objects:
        if ob.type == 'MESH':
            for col in list(ob.data.color_attributes):
                try:
                    ob.data.color_attributes.remove(col)
                except Exception:
                    pass

    bone_names = {b.name for b in rig.data.bones}
    w_body = bone_weights(body, bone_names)
    sleeves = build_sleeves(body, rig, w_body, mats, bone_names)
    gloves = build_gloves(body, rig, w_body, mats, bone_names)
    helmet = build_helmet(rig, mats)
    chinstrap = build_chinstrap(rig, mats, body)
    gaiter = build_gaiter(rig, mats)
    vest = build_vest(rig, mats, worksuit)
    radio = build_radio(rig, mats)
    backpack = build_backpack(rig, mats)
    belt = build_belt(rig, mats)
    kneepads = build_kneepads(rig, mats)
    patches = build_patches(rig, mats, sleeves)
    gear = (sleeves + gloves + helmet + chinstrap + gaiter + vest + radio + backpack + belt
            + kneepads + patches)

    # uniform camo: bake a ground-scale triplanar pattern onto the worksuit atlas
    ws_albedo, ws_rough = bake_worksuit_camo(worksuit)
    worksuit_mat = None
    if ws_albedo:
        worksuit_mat = pbr_material('M_Human_Worksuit', ws_albedo,
                                    tex.get('camo_normal') or 'uniform_camo_normal.png',
                                    ws_rough or 'uniform_camo_rough.png', metallic=0.0, roughness=0.8)
        worksuit.data.materials.clear()
        worksuit.data.materials.append(worksuit_mat)
        derive_worksuit_variants()
    else:
        worksuit.data.materials.clear()
        worksuit.data.materials.append(mats['camo'])

    garments = [worksuit]
    if shoes is not None:
        garments.append(shoes)
    garments.extend(sleeves)
    garments.extend(gloves)
    bpy.context.view_layer.update()
    mask_info = mask_body_under_garments(body, w_body, garments, keep_bones=('Root', 'head', 'neck_01'))

    pre_merge = [{'name': ob.name, 'tris': sum(len(p.vertices) - 2 for p in ob.data.polygons)} for ob in gear]
    merged_gear = merge_gear_by_material(gear)

    report = {
        'blend': os.path.relpath(BLEND_OUT, ROOT).replace('\\', '/'),
        'source': os.path.relpath(BLEND_IN, ROOT).replace('\\', '/'),
        'pieces_count': len(pre_merge),
        'total_gear_tris': sum(p['tris'] for p in pre_merge),
        'mask': mask_info,
        'worksuit_camo_bake': bool(ws_albedo),
        'worksuit_material': worksuit_mat.name if worksuit_mat else mats['camo'].name,
        'source_pieces': pre_merge,
        'merged_meshes': [],
    }
    for ob in merged_gear:
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        report['merged_meshes'].append({
            'name': ob.name,
            'tris': tris,
            'verts': len(ob.data.vertices),
            'materials': [s.material.name for s in ob.material_slots if s.material],
            'vertex_groups': sorted(g.name for g in ob.vertex_groups),
            'unweighted_verts': sum(1 for v in ob.data.vertices if not v.groups),
            'uv': uv_stats(ob),
        })
    os.makedirs(PIPE, exist_ok=True)
    with open(METRICS, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    log('TOTAL gear tris', report['total_gear_tris'], 'pieces', report['pieces_count'])
    orig = bpy.context.preferences.filepaths.save_version
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.context.preferences.filepaths.save_version = orig
    log('saved', BLEND_OUT)
    log('DONE')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
