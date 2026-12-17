"""Export four extra character classes from the equipped MPFB soldier source.

The base character is the full MPFB human body + worksuit + 9 merged tactical gear
meshes + 53-bone rig + 12 baked mocap clips (soldier_equipped.blend).  Individually
retextured class kits (camouflage, helmet, vest, armband patch + worksuit) produce:

    medic.glb   医疗兵    white helmet + white/red-cross armband, light olive camo
    recon.glb   侦察兵    desert-tan camo / kit
    gunner.glb  机枪手    dark olive kit + yellow support patch
    sniper.glb  狙击手    deep green camo / kit

Each class also gets LOD1 / LOD2, FBX (12 clips, embedded textures) and a capsule
collision proxy under asset-pipeline/models/characters/<class>/.
Metrics: asset-pipeline/defilade_classes_metrics.json.

Run: blender -b -t 6 --python tools/blender/export_class_variants.py
"""
import json
import os
import shutil
import sys
import traceback

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import finalize_human as FH  # noqa: E402
import export_character_lods as ECL  # noqa: E402

TEXDIR = os.path.join(ROOT, 'src', 'renderer', 'assets', 'textures', 'character')
BLEND = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models', 'human', 'soldier_equipped.blend')
MODELS = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models')
CHARDIR = os.path.join(ROOT, 'asset-pipeline', 'models', 'characters')
METRICS = os.path.join(ROOT, 'asset-pipeline', 'defilade_classes_metrics.json')


def _log(*a):
    print('[CLASSES]', *a)


# ------------------------------------------------------------------ pixel helpers
def load_px(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    px = buf.reshape(-1, 4).copy()
    bpy.data.images.remove(img)
    return px, w, h


def save_px(path, px, w, h, alpha=False):
    img = bpy.data.images.new(os.path.splitext(os.path.basename(path))[0], width=w, height=h, alpha=alpha)
    img.pixels.foreach_set(np.asarray(px, dtype=np.float32).reshape(-1))
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def tint(src_name, dst_name, gain, gamma=1.0, desat=0.0):
    src = os.path.join(TEXDIR, src_name)
    dst = os.path.join(TEXDIR, dst_name)
    px, w, h = load_px(src)
    rgb = px[:, :3]
    if desat > 0:
        lum = rgb[:, 0:1] * 0.2126 + rgb[:, 1:2] * 0.7152 + rgb[:, 2:3] * 0.0722
        rgb = rgb + (lum - rgb) * desat
    rgb = np.clip(rgb, 0, None)
    rgb = np.power(rgb, gamma) * np.array(gain, dtype=np.float32)
    out = px.copy()
    out[:, :3] = np.clip(rgb, 0, 1)
    save_px(dst, out, w, h)
    _log('tint', dst_name)
    return dst


def colorize(src_name, dst_name, target, lo=0.62, hi=1.0, cross=None):
    """Recolour by normalized luminance; optional centred red cross (armband / patch)."""
    src = os.path.join(TEXDIR, src_name)
    dst = os.path.join(TEXDIR, dst_name)
    px, w, h = load_px(src)
    rgb = px[:, :3]
    lum = rgb[:, 0] * 0.2126 + rgb[:, 1] * 0.7152 + rgb[:, 2] * 0.0722
    lmin, lmax = float(lum.min()), float(lum.max())
    g = (lum - lmin) / max(1e-5, lmax - lmin)
    shade = lo + (hi - lo) * g
    out = px.copy()
    for c in range(3):
        out[:, c] = np.clip(shade * target[c], 0, 1)
    if cross is not None:
        col, half_w, half_l = cross
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        u = xx / w
        v = yy / h
        mask = ((np.abs(u - 0.5) < half_w) & (np.abs(v - 0.5) < half_l)) | \
               ((np.abs(u - 0.5) < half_l) & (np.abs(v - 0.5) < half_w))
        for c in range(3):
            out[:, c] = np.where(mask.reshape(-1), col[c], out[:, c])
    save_px(dst, out, w, h)
    _log('colorize', dst_name)
    return dst


# ------------------------------------------------------------------ class kits
TEX_PLAN = {
    'medic': {
        'camo': ('uniform_camo_albedo.png', 'class_medic_camo_albedo.png', 'tint', dict(gain=(1.10, 1.14, 0.98), desat=0.10)),
        'worksuit': ('worksuit_camo_albedo.png', 'class_medic_worksuit_albedo.png', 'tint', dict(gain=(1.10, 1.14, 0.98), desat=0.10)),
        'helmet': ('helmet_albedo.png', 'class_medic_helmet_albedo.png', 'colorize', dict(target=(0.90, 0.90, 0.87), lo=0.66, hi=1.0)),
        'vest': ('vest_olive_albedo.png', 'class_medic_vest_albedo.png', 'tint', dict(gain=(1.08, 1.12, 0.96))),
        'patch': ('canvas_khaki_albedo.png', 'class_medic_patch_albedo.png', 'colorize',
                  dict(target=(0.94, 0.94, 0.92), lo=0.74, hi=1.0, cross=((0.66, 0.06, 0.05), 0.075, 0.30))),
    },
    'recon': {
        'camo': ('uniform_camo_albedo.png', 'class_recon_camo_albedo.png', 'tint', dict(gain=(1.52, 1.30, 0.88), gamma=0.96, desat=0.22)),
        'worksuit': ('worksuit_camo_albedo.png', 'class_recon_worksuit_albedo.png', 'tint', dict(gain=(1.52, 1.30, 0.88), gamma=0.96, desat=0.22)),
        'helmet': ('helmet_albedo.png', 'class_recon_helmet_albedo.png', 'colorize', dict(target=(0.66, 0.55, 0.36), lo=0.62, hi=1.0)),
        'vest': ('vest_olive_albedo.png', 'class_recon_vest_albedo.png', 'colorize', dict(target=(0.56, 0.47, 0.31), lo=0.6, hi=1.0)),
        'patch': ('canvas_khaki_albedo.png', 'class_recon_patch_albedo.png', 'colorize', dict(target=(0.30, 0.25, 0.15), lo=0.55, hi=1.0)),
    },
    'gunner': {
        'camo': ('uniform_camo_albedo.png', 'class_gunner_camo_albedo.png', 'tint', dict(gain=(0.80, 0.84, 0.70), gamma=1.06, desat=0.12)),
        'worksuit': ('worksuit_camo_albedo.png', 'class_gunner_worksuit_albedo.png', 'tint', dict(gain=(0.80, 0.84, 0.70), gamma=1.06, desat=0.12)),
        'helmet': ('helmet_albedo.png', 'class_gunner_helmet_albedo.png', 'tint', dict(gain=(0.80, 0.86, 0.72), desat=0.10)),
        'vest': ('vest_olive_albedo.png', 'class_gunner_vest_albedo.png', 'tint', dict(gain=(0.76, 0.82, 0.70))),
        'patch': ('canvas_khaki_albedo.png', 'class_gunner_patch_albedo.png', 'colorize', dict(target=(0.92, 0.72, 0.08), lo=0.68, hi=1.0)),
    },
    'sniper': {
        'camo': ('uniform_camo_albedo.png', 'class_sniper_camo_albedo.png', 'tint', dict(gain=(0.66, 0.80, 0.58), gamma=1.08, desat=0.30)),
        'worksuit': ('worksuit_camo_albedo.png', 'class_sniper_worksuit_albedo.png', 'tint', dict(gain=(0.66, 0.80, 0.58), gamma=1.08, desat=0.30)),
        'helmet': ('helmet_albedo.png', 'class_sniper_helmet_albedo.png', 'colorize', dict(target=(0.20, 0.26, 0.16), lo=0.58, hi=1.0)),
        'vest': ('vest_olive_albedo.png', 'class_sniper_vest_albedo.png', 'colorize', dict(target=(0.19, 0.24, 0.15), lo=0.56, hi=1.0)),
        'patch': ('canvas_khaki_albedo.png', 'class_sniper_patch_albedo.png', 'colorize', dict(target=(0.12, 0.18, 0.10), lo=0.5, hi=1.0)),
    },
}

SRC_MAT = {'camo': 'M_Human_Camo', 'worksuit': 'M_Human_Worksuit', 'helmet': 'M_Human_Helmet',
           'vest': 'M_Human_Vest', 'patch': 'M_Human_Patch'}
CLASS_LABEL = {'medic': 'Medic', 'recon': 'Recon', 'gunner': 'Gunner', 'sniper': 'Sniper'}
CLASS_CN = {'medic': '医疗兵', 'recon': '侦察兵', 'gunner': '机枪手', 'sniper': '狙击手'}


def ensure_textures(cls):
    paths = {}
    for key, (src_name, dst_name, fn, kw) in TEX_PLAN[cls].items():
        dst = os.path.join(TEXDIR, dst_name)
        if not os.path.isfile(dst) or os.path.getmtime(dst) < os.path.getmtime(os.path.join(TEXDIR, src_name)):
            if fn == 'tint':
                tint(src_name, dst_name, **kw)
            else:
                colorize(src_name, dst_name, **kw)
        paths[key] = dst
    return paths


def open_base():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    for act in list(bpy.data.actions):
        if act.name.split('.')[0] not in FH.KEEP_CLIPS:
            bpy.data.actions.remove(act)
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
    FH.rebuild_materials()
    FH.shrink_images(1024)


def make_class_materials(cls):
    paths = ensure_textures(cls)
    created = {}
    for key, src_name in SRC_MAT.items():
        src = bpy.data.materials.get(src_name)
        if src is None:
            _log('missing source material', src_name)
            continue
        imgs = FH.material_images(src)
        alb = bpy.data.images.load(paths[key], check_existing=True)
        bsdf = next((n for n in src.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        metallic = float(bsdf.inputs['Metallic'].default_value) if bsdf else 0.0
        roughness = float(bsdf.inputs['Roughness'].default_value) if bsdf else 0.6
        if key == 'helmet' and cls == 'medic':
            metallic, roughness = 0.02, 0.5
        new_name = 'M_Human_%s_%s' % (key.capitalize(), CLASS_LABEL[cls])
        old = bpy.data.materials.get(new_name)
        if old is not None:
            bpy.data.materials.remove(old)
        mat = FH.pbr_from_maps(new_name, alb, imgs['normal'], imgs['rough'], metallic=metallic, roughness=roughness)
        created[src_name] = mat
    return created


def apply_swap(created):
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        mats = o.data.materials
        for i, m in enumerate(list(mats)):
            if m is None:
                continue
            base = m.name.split('.')[0]
            if base in created:
                mats[i] = created[base]


def export_variant_glb(path):
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=False,
        export_animations=True, export_nla_strips=False, export_skins=True,
        export_yup=True, export_apply=False, export_image_format='AUTO', export_jpeg_quality=80,
    )
    return os.path.getsize(path)


def main():
    rows = []
    for cls in ('medic', 'recon', 'gunner', 'sniper'):
        try:
            open_base()
            created = make_class_materials(cls)
            apply_swap(created)
            out_glb = os.path.join(MODELS, cls + '.glb')
            export_variant_glb(out_glb)
            info = FH.parse_glb(out_glb)
            _log(cls, 'GLB', info['triangles'], 'tris', info['joints'], 'joints', len(info['animations']), 'clips',
                 round(info['bytes'] / 1024 / 1024, 2), 'MB')

            # LOD1 / LOD2 / FBX / capsule via the existing character LOD pipeline
            class_dir = os.path.join(CHARDIR, cls)
            os.makedirs(class_dir, exist_ok=True)
            ECL.SRC = out_glb
            ECL.OUTDIR = class_dir
            lod0 = os.path.join(class_dir, 'SM_Human_%s_LOD0.glb' % CLASS_LABEL[cls])
            shutil.copy2(out_glb, lod0)
            ECL.load_soldier()
            base_tris = ECL.mesh_tris()
            lod1 = ECL.build_lod('LOD1', 0.50)
            lod2 = ECL.build_lod('LOD2', 0.20)
            fbx = ECL.export_fbx()
            cap = ECL.build_capsule()
            # rename fixed-name outputs to class-specific SM_Human_<Class>_* names
            for old, new in ((os.path.join(class_dir, 'SM_Human_Soldier_LOD1.glb'), os.path.join(class_dir, 'SM_Human_%s_LOD1.glb' % CLASS_LABEL[cls])),
                             (os.path.join(class_dir, 'SM_Human_Soldier_LOD2.glb'), os.path.join(class_dir, 'SM_Human_%s_LOD2.glb' % CLASS_LABEL[cls])),
                             (os.path.join(class_dir, 'SM_Human_Soldier.fbx'), os.path.join(class_dir, 'SM_Human_%s.fbx' % CLASS_LABEL[cls])),
                             (os.path.join(class_dir, 'SM_Human_Soldier_Collision.glb'), os.path.join(class_dir, 'SM_Human_%s_Collision.glb' % CLASS_LABEL[cls]))):
                if os.path.isfile(old):
                    shutil.move(old, new)
            row = {
                'class': cls, 'label': CLASS_LABEL[cls], 'cn': CLASS_CN[cls],
                'runtime_glb': os.path.relpath(out_glb, ROOT).replace('\\', '/'),
                'bytes': info['bytes'], 'triangles': info['triangles'], 'meshes': len(info['meshes']),
                'primitives': info['primitives'], 'materials': len(info['materials']), 'images': info['images'],
                'joints': info['joints'], 'skins': info['skins'],
                'animations': [a['name'] for a in info['animations']],
                'lod1': {'file': os.path.relpath(os.path.join(class_dir, 'SM_Human_%s_LOD1.glb' % CLASS_LABEL[cls]), ROOT).replace('\\', '/'),
                         'triangles': lod1['triangles'], 'ratio': lod1['ratio']},
                'lod2': {'file': os.path.relpath(os.path.join(class_dir, 'SM_Human_%s_LOD2.glb' % CLASS_LABEL[cls]), ROOT).replace('\\', '/'),
                         'triangles': lod2['triangles'], 'ratio': lod2['ratio']},
                'fbx': {'file': os.path.relpath(os.path.join(class_dir, 'SM_Human_%s.fbx' % CLASS_LABEL[cls]), ROOT).replace('\\', '/'),
                        'bytes': os.path.getsize(os.path.join(class_dir, 'SM_Human_%s.fbx' % CLASS_LABEL[cls]))},
                'collision': {'file': os.path.relpath(os.path.join(class_dir, 'SM_Human_%s_Collision.glb' % CLASS_LABEL[cls]), ROOT).replace('\\', '/'),
                              'triangles': cap['triangles'], 'radius_m': cap['radius_m'], 'height_m': cap['height_m']},
                'lod0': os.path.relpath(lod0, ROOT).replace('\\', '/'),
                'materials_override': sorted(m for m in info['materials'] if '_Medic' in m or '_Recon' in m or '_Gunner' in m or '_Sniper' in m),
            }
            rows.append(row)
            _log('DONE', cls, 'LOD1', lod1['triangles'], 'LOD2', lod2['triangles'])
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            _log('FAILED', cls, exc)
    with open(METRICS, 'w', encoding='utf-8') as f:
        json.dump({'generator': 'tools/blender/export_class_variants.py',
                   'source_blend': os.path.relpath(BLEND, ROOT).replace('\\', '/'),
                   'count': len(rows), 'classes': rows}, f, ensure_ascii=False, indent=2)
    _log('ALL DONE', [r['class'] for r in rows])


if __name__ == '__main__':
    main()
