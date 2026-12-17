"""Finalize the equipped MPFB character into game-ready GLB assets.

Input : src/renderer/assets/models/human/soldier_equipped.blend
        (full body + camo worksuit + boots + tactical gear, 53-bone rig, 12 clips)
Steps :
  1) keep only the 12 baked game clips
  2) rebuild the MPFB face/hair/eye materials as simple glTF-safe PBR materials
     (gear materials M_Human_* and the camo worksuit / boots are kept as-is)
  3) smooth-shade the rebuilt character meshes, drop vertex colours
  4) downscale images > 1024 px
  5) export soldier.glb / hero.glb / worker.glb with camo tint variants
  6) write asset-pipeline/human_export_metrics.json (GLB audit)

Run: blender -b -t 4 --python tools/blender/finalize_human.py
"""
import json
import os
import struct
import sys
import traceback

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
BLEND = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models', 'human', 'soldier_equipped.blend')
TEXDIR = os.path.join(ROOT, 'src', 'renderer', 'assets', 'textures', 'character')
MH_ASSETS = os.path.join(ROOT, 'build-temp', 'makehuman_assets')
OUTDIR = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models')
METRICS = os.path.join(ROOT, 'asset-pipeline', 'human_export_metrics.json')
KEEP_CLIPS = {'idle', 'walk', 'run', 'sprint', 'crouch_idle', 'crouch_walk', 'aim',
              'shoot', 'reload', 'hit', 'die', 'interact'}

# lower-case MPFB / MakeHuman material name
#   -> (new material name, texture file, roughness, metallic, alpha, normal map or None)
REPLACEMENTS = {
    'human.body': ('M_Human_Skin', 'skin_soldier_albedo.png', 0.58, 0.0, False, 'skin_soldier_normal.png'),
    'human.nipple': ('M_Human_Skin2', 'skin_soldier_albedo.png', 0.58, 0.0, False, 'skin_soldier_normal.png'),
    'human.lips': ('M_Human_Lips', 'skin_soldier_albedo.png', 0.52, 0.0, False, None),
    'human.fingernails': ('M_Human_Nails', 'skin_soldier_albedo.png', 0.40, 0.0, False, None),
    'human.toenails': ('M_Human_Nails2', 'skin_soldier_albedo.png', 0.40, 0.0, False, None),
    'human.ears': ('M_Human_Ears', 'skin_soldier_albedo.png', 0.58, 0.0, False, 'skin_soldier_normal.png'),
    'human.genitals': ('M_Human_Gen', 'skin_soldier_albedo.png', 0.58, 0.0, False, None),
    'human.eyebrow001': ('M_Human_Brow', 'brow_soldier.png', 0.72, 0.0, True, None),
    'human.eyelashes01': ('M_Human_Lashes', 'eyelashes01.png', 0.70, 0.0, True, None),
    'human.high-poly': ('M_Human_Eye', 'brown_eye.png', 0.20, 0.0, False, None),
    'human.short02': ('M_Human_Hair', 'hair_dark_albedo.png', 0.72, 0.0, True, None),
}

# Per-class material overrides applied at export time.
#   source material -> (variant material name, albedo, normal, rough)
#   None  = reuse the image already plugged into the source material
#   ABSENT = drop the map (scalar roughness / flat normal)
VARIANT_MATERIALS = {
    'soldier': {},
    'hero': {
        'M_Human_Camo': ('M_Human_Camo_Hero', 'camo_hero_albedo.png', None, None),
        'M_Human_Worksuit': ('M_Human_Worksuit_Hero', 'worksuit_camo_hero_albedo.png', None, None),
        'M_Human_Helmet': ('M_Human_Helmet_Hero', 'helmet_black_albedo.png', None, None),
        'M_Human_Vest': ('M_Human_Vest_Hero', 'vest_black_albedo.png', None, None),
        'M_Human_Patch': ('M_Human_Patch_Hero', 'patch_hero_albedo.png', None, None),
    },
    'worker': {
        'M_Human_Camo': ('M_Human_Camo_Worker', 'camo_worker_albedo.png', None, None),
        'M_Human_Worksuit': ('M_Human_Worksuit_Worker', 'worksuit_camo_worker_albedo.png', None, None),
        'M_Human_Helmet': ('M_Human_Helmet_Worker', 'hardhat_yellow_albedo.png', 'ABSENT', 'ABSENT'),
        'M_Human_Vest': ('M_Human_Vest_Worker', 'vest_hivis_albedo.png', None, None),
        'M_Human_Patch': ('M_Human_Patch_Worker', 'patch_worker_albedo.png', None, None),
    },
}


def log(*a):
    print('[FINALIZE]', *a)


def find_texture(fn):
    for base in (TEXDIR, MH_ASSETS):
        direct = os.path.join(base, fn)
        if os.path.isfile(direct):
            return direct
        for root, _dirs, files in os.walk(base):
            if fn in files:
                return os.path.join(root, fn)
    return None


def shrink_images(max_size=1024):
    for img in bpy.data.images:
        if not img.size or img.size[0] == 0 or img.size[1] == 0:
            continue
        if max(img.size) > max_size:
            ratio = max_size / max(img.size)
            w = max(1, int(img.size[0] * ratio))
            h = max(1, int(img.size[1] * ratio))
            try:
                img.scale(w, h)
                log('scaled', img.name, '->', w, h)
            except Exception as exc:  # noqa: BLE001
                log('scale failed', img.name, exc)


def simple_pbr(mat_name, image, alpha=False, roughness=0.65, metallic=0.0, normal_image=None):
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = image
    tex.interpolation = 'Linear'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    if normal_image is not None:
        normal_image.colorspace_settings.name = 'Non-Color'
        ntex = nt.nodes.new('ShaderNodeTexImage')
        ntex.image = normal_image
        ntex.interpolation = 'Linear'
        nmap = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(ntex.outputs['Color'], nmap.inputs['Color'])
        nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    if alpha:
        nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
        try:
            mat.blend_method = 'HASHED'
        except Exception:  # noqa: BLE001
            pass
        mat.show_transparent_back = False
    return mat


def rebuild_materials():
    """Replace MPFB face/hair materials with glTF-safe simple PBR materials."""
    rebuilt_objects = set()
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        for i, m in enumerate(list(o.data.materials)):
            if m is None:
                continue
            low = m.name.lower()
            key = low if low in REPLACEMENTS else low.split('.')[0]
            spec = REPLACEMENTS.get(key)
            if not spec:
                continue
            name, fn, rough, metal, alpha = spec[:5]
            normal_fn = spec[5] if len(spec) > 5 else None
            path = find_texture(fn)
            if not path:
                log('texture not found for', fn)
                continue
            img = bpy.data.images.load(path, check_existing=True)
            nimg = None
            if normal_fn:
                npath = find_texture(normal_fn)
                if npath:
                    nimg = bpy.data.images.load(npath, check_existing=True)
                else:
                    log('normal texture not found for', normal_fn)
            new_mat = simple_pbr(name, img, alpha=alpha, roughness=rough, metallic=metal, normal_image=nimg)
            o.data.materials[i] = new_mat
            rebuilt_objects.add(o.name)
    log('materials rebuilt on', sorted(rebuilt_objects))
    return rebuilt_objects


def material_images(mat):
    """Pull the baseColor / normal / roughness image datablocks from a PBR material."""
    res = {'albedo': None, 'normal': None, 'rough': None}
    if mat is None or not mat.use_nodes:
        return res
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        return res
    bc = bsdf.inputs['Base Color']
    if bc.is_linked and bc.links[0].from_node.type == 'TEX_IMAGE':
        res['albedo'] = bc.links[0].from_node.image
    rl = bsdf.inputs['Roughness']
    if rl.is_linked and rl.links[0].from_node.type == 'TEX_IMAGE':
        res['rough'] = rl.links[0].from_node.image
    nl = bsdf.inputs['Normal']
    if nl.is_linked and nl.links[0].from_node.type == 'NORMAL_MAP':
        src = nl.links[0].from_node.inputs['Color']
        if src.is_linked and src.links[0].from_node.type == 'TEX_IMAGE':
            res['normal'] = src.links[0].from_node.image
    return res


def pbr_from_maps(name, albedo_img, normal_img=None, rough_img=None, metallic=0.0, roughness=0.6):
    """PBR material from already-loaded image datablocks (glTF friendly node layout)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    albedo_img.colorspace_settings.name = 'sRGB'
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = albedo_img
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    if normal_img is not None:
        normal_img.colorspace_settings.name = 'Non-Color'
        ntex = nt.nodes.new('ShaderNodeTexImage')
        ntex.image = normal_img
        nmap = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(ntex.outputs['Color'], nmap.inputs['Color'])
        nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    if rough_img is not None:
        rough_img.colorspace_settings.name = 'Non-Color'
        rtex = nt.nodes.new('ShaderNodeTexImage')
        rtex.image = rough_img
        nt.links.new(rtex.outputs['Color'], bsdf.inputs['Roughness'])
    return mat


def load_tex(fn):
    path = os.path.join(TEXDIR, fn)
    if not os.path.isfile(path):
        log('variant texture missing', fn)
        return None
    return bpy.data.images.load(path, check_existing=True)


def build_variant_materials():
    """Create per-class PBR material copies (hero = black kit / red patch, worker = hard hat / hi-vis)."""
    created = {}
    for variant, specs in VARIANT_MATERIALS.items():
        if not specs:
            continue
        created[variant] = {}
        for src_name, spec in specs.items():
            new_name, albedo_fn, normal_fn, rough_fn = spec
            src = bpy.data.materials.get(src_name)
            if src is None:
                log('variant source material missing', src_name)
                continue
            imgs = material_images(src)
            alb = load_tex(albedo_fn) if albedo_fn else imgs['albedo']
            if alb is None:
                continue
            if normal_fn == 'ABSENT':
                nrm = None
            elif normal_fn:
                nrm = load_tex(normal_fn)
            else:
                nrm = imgs['normal']
            if rough_fn == 'ABSENT':
                rgh = None
            elif rough_fn:
                rgh = load_tex(rough_fn)
            else:
                rgh = imgs['rough']
            bsdf = next((n for n in src.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            metallic = float(bsdf.inputs['Metallic'].default_value) if bsdf else 0.0
            roughness = float(bsdf.inputs['Roughness'].default_value) if bsdf else 0.6
            if variant == 'worker' and src_name == 'M_Human_Helmet':
                # hard hat: glossy injection-moulded plastic, no fabric normal map
                metallic, roughness = 0.0, 0.34
            old = bpy.data.materials.get(new_name)
            if old is not None:
                bpy.data.materials.remove(old)
            mat = pbr_from_maps(new_name, alb, nrm, rgh, metallic=metallic, roughness=roughness)
            created[variant][src_name] = mat
            log('variant material', variant, new_name, 'normal', bool(nrm), 'rough_tex', bool(rgh))
    return created


def _swap_materials(created, variant):
    """Restore every variant material slot to its base material, then apply ``variant``."""
    back = {}
    fwd = {}
    for var, swaps in created.items():
        for src_name, mat in swaps.items():
            back[mat.name] = src_name
            if var == variant:
                fwd[src_name] = mat
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        mats = o.data.materials
        for i, m in enumerate(list(mats)):
            if m is None or m.name not in back:
                continue
            src = bpy.data.materials.get(back[m.name])
            if src is not None:
                mats[i] = src
    if fwd:
        for o in bpy.data.objects:
            if o.type != 'MESH':
                continue
            mats = o.data.materials
            for i, m in enumerate(list(mats)):
                if m is not None and m.name in fwd:
                    mats[i] = fwd[m.name]


def camo_image_node(mat):
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and 'camo' in n.image.name.lower():
            return n
    return None


def parse_glb(path):
    with open(path, 'rb') as f:
        data = f.read()
    magic, version, length = struct.unpack_from('<4sII', data, 0)
    assert magic == b'glTF', 'not a GLB'
    offset = 12
    js = None
    bin_len = 0
    while offset < length:
        clen, ctype = struct.unpack_from('<II', data, offset)
        chunk = data[offset + 8: offset + 8 + clen]
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode('utf-8'))
        elif ctype == 0x004E4942:
            bin_len = clen
        offset += 8 + clen + ((4 - clen % 4) % 4 if False else 0)
    acc = js.get('accessors', [])
    tris = 0
    prims = 0
    for mesh in js.get('meshes', []):
        for prim in mesh.get('primitives', []):
            prims += 1
            if 'indices' in prim:
                tris += acc[prim['indices']]['count'] // 3
            else:
                tris += acc[prim['attributes']['POSITION']]['count'] // 3
    anims = []
    for a in js.get('animations', []):
        dur = 0.0
        for s in a.get('samplers', []):
            ac = acc[s['input']]
            if 'max' in ac and ac['max']:
                dur = max(dur, float(ac['max'][0]))
        anims.append({'name': a.get('name', '?'), 'channels': len(a.get('channels', [])), 'duration': round(dur, 3)})
    return {
        'bytes': len(data),
        'bin_bytes': bin_len,
        'nodes': len(js.get('nodes', [])),
        'meshes': [m.get('name', '?') for m in js.get('meshes', [])],
        'primitives': prims,
        'skins': len(js.get('skins', [])),
        'joints': len(js['skins'][0]['joints']) if js.get('skins') else 0,
        'materials': [m.get('name', '?') for m in js.get('materials', [])],
        'images': len(js.get('images', [])),
        'textures': len(js.get('textures', [])),
        'triangles': tris,
        'animations': anims,
    }


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)

    # 1) keep only baked game clips
    for act in list(bpy.data.actions):
        base = act.name.split('.')[0]
        if base not in KEEP_CLIPS:
            bpy.data.actions.remove(act)
    log('actions', sorted(a.name for a in bpy.data.actions))

    # 2) remove teeth leftovers and vertex colour attributes
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and 'teeth' in o.name.lower():
            bpy.data.objects.remove(o, do_unlink=True)
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        for col in list(o.data.color_attributes):
            try:
                o.data.color_attributes.remove(col)
            except Exception:  # noqa: BLE001
                pass

    rebuilt = rebuild_materials()
    for name in rebuilt:
        o = bpy.data.objects.get(name)
        if o is None:
            continue
        for poly in o.data.polygons:
            poly.use_smooth = True
        o.data.update()

    # 3) downscale textures
    shrink_images(1024)

    rig = bpy.data.objects.get('Human.rig')
    if rig is None:
        raise RuntimeError('Human.rig missing in ' + BLEND)
    created = build_variant_materials()

    def export(path):
        bpy.ops.export_scene.gltf(
            filepath=path, export_format='GLB', use_selection=False,
            export_animations=True, export_nla_strips=False, export_skins=True,
            export_yup=True, export_apply=False,
            export_image_format='AUTO', export_jpeg_quality=80,
        )
        log('EXPORTED', os.path.basename(path), round(os.path.getsize(path) / 1024 / 1024, 2), 'MB')

    report = {'source_blend': os.path.relpath(BLEND, ROOT).replace('\\', '/'), 'variants': {}}
    for name in ('soldier', 'hero', 'worker'):
        _swap_materials(created, name)
        out_path = os.path.join(OUTDIR, name + '.glb')
        export(out_path)
        info = parse_glb(out_path)
        info['tris'] = info.get('triangles')
        report['variants'][name] = info
    _swap_materials(created, 'soldier')

    os.makedirs(os.path.dirname(METRICS), exist_ok=True)
    with open(METRICS, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    log('DONE')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
