"""Build character LODs, FBX and a collision capsule from the shipped soldier GLB.

Input : src/renderer/assets/models/soldier.glb (LOD0, MPFB human + tactical gear)
Output: asset-pipeline/models/characters/
          SM_Human_Soldier_LOD0.glb   (copy of the shipped GLB)
          SM_Human_Soldier_LOD1.glb   (Decimate collapse ~0.50)
          SM_Human_Soldier_LOD2.glb   (Decimate collapse ~0.20)
          SM_Human_Soldier.fbx        (LOD0 + 12 baked clips, embedded textures)
          SM_Human_Soldier_Collision.glb (capsule collision proxy, radius 0.30 m)
        asset-pipeline/human_lod_metrics.json

Face detail meshes (eyes / brows / lashes) keep their topology so the face stays
readable; body, garments, hair, boots and gear are decimated (skin weights and
UVs are preserved by the collapse modifier).

Run: blender -b -t 6 --python tools/blender/export_character_lods.py
"""
import json
import math
import os
import shutil
import sys
import traceback

import bmesh
import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
SRC = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models', 'soldier.glb')
OUTDIR = os.path.join(ROOT, 'asset-pipeline', 'models', 'characters')
METRICS = os.path.join(ROOT, 'asset-pipeline', 'human_lod_metrics.json')
KEEP_FACE = ('eyebrow', 'eyelash', 'high-poly')
CAPSULE_RADIUS = 0.30
CAPSULE_HEIGHT = 1.72


def log(*a):
    print('[LODS]', *a)


def tri_count(ob):
    return sum(max(0, len(p.vertices) - 2) for p in ob.data.polygons) if ob.type == 'MESH' else 0


def mesh_tris():
    return sum(tri_count(o) for o in bpy.data.objects if o.type == 'MESH')


def load_soldier():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    for ob in list(bpy.data.objects):
        if ob.type == 'MESH' and ob.parent is None and ob.name.startswith(('Icosphere', 'BoneShape', 'Sphere')):
            bpy.data.objects.remove(ob, do_unlink=True)


def export_glb(path):
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=False,
        export_animations=True, export_nla_strips=False, export_skins=True,
        export_yup=True, export_apply=False, export_image_format='AUTO', export_jpeg_quality=80,
    )


def decimate_ratio(ratio):
    for ob in list(bpy.data.objects):
        if ob.type != 'MESH':
            continue
        low = ob.name.lower()
        if any(k in low for k in KEEP_FACE):
            continue
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        if len(ob.data.polygons) == 0:
            continue
        mod = ob.modifiers.new('LOD_Decimate', 'DECIMATE')
        mod.decimate_type = 'COLLAPSE'
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        try:
            bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
        except Exception:  # noqa: BLE001
            pass
        bpy.ops.object.modifier_apply(modifier=mod.name)


def build_lod(tag, ratio):
    load_soldier()
    src_tris = mesh_tris()
    if ratio < 1.0:
        decimate_ratio(ratio)
    tris = mesh_tris()
    out = os.path.join(OUTDIR, 'SM_Human_Soldier_%s.glb' % tag)
    export_glb(out)
    entry = {
        'lod': tag, 'file': os.path.relpath(out, ROOT).replace('\\', '/'),
        'bytes': os.path.getsize(out), 'triangles': tris,
        'ratio': round(tris / src_tris, 4) if src_tris else 0.0,
        'meshes': len([o for o in bpy.data.objects if o.type == 'MESH']),
        'actions': len([a for a in bpy.data.actions]),
        'joints': len(next(o for o in bpy.data.objects if o.type == 'ARMATURE').data.bones),
    }
    log('EXPORTED', tag, entry['triangles'], 'tris', entry['ratio'], entry['bytes'], 'bytes')
    return entry


def export_fbx():
    load_soldier()
    out = os.path.join(OUTDIR, 'SM_Human_Soldier.fbx')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(
        filepath=out, use_selection=True, object_types={'ARMATURE', 'MESH'},
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE',
        add_leaf_bones=False, mesh_smooth_type='FACE', use_mesh_modifiers=False,
        path_mode='COPY', embed_textures=True,
        bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=True, bake_anim_simplify_factor=0.0,
        axis_forward='-Z', axis_up='Y',
    )
    log('EXPORTED FBX', round(os.path.getsize(out) / 1024 / 1024, 2), 'MB')
    return out


def build_capsule():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    r = CAPSULE_RADIUS
    half = CAPSULE_HEIGHT * 0.5
    cyl_half = half - r
    n = 16
    rings = []
    # bottom hemisphere (from just above the bottom pole up to the cylinder),
    # then cylinder sides, then top hemisphere.  z is measured from the bottom.
    for k in (3, 2, 1):
        a = -0.5 * math.pi * k / 4.0
        rings.append((r * math.cos(a), r + r * math.sin(a)))
    rings.append((r, r))
    rings.append((r, CAPSULE_HEIGHT - r))
    for k in (1, 2, 3):
        a = 0.5 * math.pi * k / 4.0
        rings.append((r * math.cos(a), (CAPSULE_HEIGHT - r) + r * math.sin(a)))
    bm = bmesh.new()
    vrings = []
    for rad, z in rings:
        ring = []
        for i in range(n):
            ang = 2.0 * math.pi * i / n
            ring.append(bm.verts.new((rad * math.cos(ang), rad * math.sin(ang), z)))
        vrings.append(ring)
    for k in range(len(vrings) - 1):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((vrings[k][i], vrings[k][j], vrings[k + 1][j], vrings[k + 1][i]))
    bot = bm.verts.new((0, 0, 0.0))
    top = bm.verts.new((0, 0, CAPSULE_HEIGHT))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vrings[0][j], vrings[0][i], bot))
        bm.faces.new((vrings[-1][i], vrings[-1][j], top))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new('SM_Human_Soldier_Capsule_mesh')
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new('SM_Human_Soldier_Capsule', me)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new('M_CollisionProxy')
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (0.1, 0.75, 0.35, 1)
    bsdf.inputs['Roughness'].default_value = 0.7
    me.materials.append(mat)
    out = os.path.join(OUTDIR, 'SM_Human_Soldier_Collision.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=False, export_yup=True)
    log('EXPORTED capsule', os.path.getsize(out), 'bytes', sum(len(p.vertices) - 2 for p in me.polygons), 'tris')
    return {
        'file': os.path.relpath(out, ROOT).replace('\\', '/'),
        'type': 'capsule', 'radius_m': r, 'height_m': CAPSULE_HEIGHT,
        'center_z_m': round(half, 3), 'triangles': sum(len(p.vertices) - 2 for p in me.polygons),
        'bytes': os.path.getsize(out),
    }


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    lod0 = os.path.join(OUTDIR, 'SM_Human_Soldier_LOD0.glb')
    shutil.copy2(SRC, lod0)
    load_soldier()
    base_tris = mesh_tris()
    log('LOD0 source tris', base_tris)
    entries = [{
        'lod': 'LOD0', 'file': os.path.relpath(lod0, ROOT).replace('\\', '/'),
        'bytes': os.path.getsize(lod0), 'triangles': base_tris, 'ratio': 1.0,
        'meshes': len([o for o in bpy.data.objects if o.type == 'MESH']),
        'actions': len(list(bpy.data.actions)),
        'joints': len(next(o for o in bpy.data.objects if o.type == 'ARMATURE').data.bones),
        'note': 'shipped character asset (src/renderer/assets/models/soldier.glb)',
    }]
    entries.append(build_lod('LOD1', 0.50))
    entries.append(build_lod('LOD2', 0.20))
    fbx_path = export_fbx()
    capsule = build_capsule()
    report = {
        'source': os.path.relpath(SRC, ROOT).replace('\\', '/'),
        'lods': entries,
        'fbx': {'file': os.path.relpath(fbx_path, ROOT).replace('\\', '/'), 'bytes': os.path.getsize(fbx_path)},
        'collision': capsule,
    }
    with open(METRICS, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    log('DONE', [(e['lod'], e['triangles']) for e in entries])


if __name__ == '__main__':
    try:
        main()
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        sys.exit(1)
