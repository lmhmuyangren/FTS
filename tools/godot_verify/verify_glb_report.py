"""Structural GLB validation mirroring verify.gd (Godot 4.5.1 headless --script crashes
in this environment, so the Godot binary is used for `--import` compilation and this
script parses the same GLB files with exact accessor semantics).

Checks per GLB:
  - valid GLB header / JSON + BIN chunks / buffers present
  - meshes, primitives, triangles, vertices (via index / POSITION accessors)
  - materials, textured materials (baseColor / normal / occlusion / metallicRoughness)
  - skins, joints, skinned mesh nodes
  - animations: clip names + durations (sampler input accessor max)
  - AABB size in metres (Y-up) from POSITION accessor min/max

Run:   python tools/godot_verify/sync_assets.py
       godot --headless --path tools/godot_verify --import
       python tools/godot_verify/verify_glb_report.py
Output: tools/godot_verify/verify_report.json
"""
import json
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
ASSET_DIR = os.path.join(HERE, 'assets')
OUT_PATH = os.path.join(HERE, 'verify_report.json')


def load_glb(path):
    with open(path, 'rb') as f:
        data = f.read()
    if len(data) < 12:
        raise ValueError('file too small')
    magic, version, length = struct.unpack('<4sII', data[:12])
    if magic != b'glTF':
        raise ValueError('bad magic (not glTF)')
    offset = 12
    json_bytes = b''
    buffers = []
    while offset + 8 <= len(data):
        clen, ctype = struct.unpack('<II', data[offset:offset + 8])
        offset += 8
        chunk = data[offset:offset + clen]
        if len(chunk) < clen:
            raise ValueError('truncated chunk')
        if ctype == 0x4E4F534A:
            json_bytes = chunk
        elif ctype == 0x004E4942:
            buffers.append(chunk)
        offset += clen
    if not json_bytes:
        raise ValueError('no JSON chunk')
    j = json.loads(json_bytes.decode('utf-8'))
    if j.get('buffers') and not buffers:
        raise ValueError('no BIN chunk')
    return j, buffers


def inspect(path):
    rel = os.path.relpath(path, ASSET_DIR).replace(os.sep, '/')
    rec = {'file': rel, 'ok': False}
    try:
        j, buffers = load_glb(path)
    except Exception as exc:  # noqa: BLE001
        rec['error'] = 'cannot load GLB: %s' % exc
        return rec
    accs = j.get('accessors', [])
    meshes = j.get('meshes', [])
    nodes = j.get('nodes', [])
    mats = j.get('materials', [])

    tris = 0
    verts = 0
    surfaces = 0
    lo = [float('inf')] * 3
    hi = [float('-inf')] * 3
    prim_with_skin = 0
    for m in meshes:
        for prim in m.get('primitives', []):
            surfaces += 1
            attrs = prim.get('attributes', {})
            if 'POSITION' in attrs:
                pos = accs[attrs['POSITION']]
                verts += pos['count']
                if 'min' in pos and 'max' in pos:
                    for k in range(3):
                        lo[k] = min(lo[k], pos['min'][k])
                        hi[k] = max(hi[k], pos['max'][k])
                if 'indices' in prim:
                    tris += accs[prim['indices']]['count'] // 3
                else:
                    tris += pos['count'] // 3
            for attr in attrs:
                if attr.startswith('JOINTS_') or attr.startswith('WEIGHTS_'):
                    prim_with_skin += 1
                    break
    rec['mesh_instances'] = len(meshes)
    rec['nodes'] = len(nodes)
    rec['triangles'] = tris
    rec['vertices'] = verts
    rec['surfaces'] = surfaces
    rec['materials'] = [m.get('name', '') for m in mats]
    rec['material_count'] = len(mats)
    textured = 0
    for m in mats:
        pbr = m.get('pbrMetallicRoughness', {})
        if pbr.get('baseColorTexture') or pbr.get('metallicRoughnessTexture') or m.get('normalTexture') or m.get('occlusionTexture'):
            textured += 1
    rec['textured_materials'] = textured
    rec['alpha_modes'] = [m.get('alphaMode', 'OPAQUE') for m in mats]
    rec['textures'] = len(j.get('textures', []))
    rec['images'] = len(j.get('images', []))
    skins = j.get('skins', [])
    rec['skins'] = len(skins)
    rec['skeletons'] = len(skins)
    rec['skeleton_bones'] = sum(len(s.get('joints', [])) for s in skins)
    rec['skinned_nodes'] = sum(1 for n in nodes if 'mesh' in n and 'skin' in n)
    rec['skinned_primitives'] = prim_with_skin
    anims = []
    for a in j.get('animations', []):
        length = 0.0
        for s in a.get('samplers', []):
            inp = s.get('input')
            if isinstance(inp, int) and inp < len(accs):
                mx = accs[inp].get('max')
                if mx:
                    length = max(length, float(mx[0]))
        anims.append({'name': a.get('name', ''), 'length': round(length, 3), 'channels': len(a.get('channels', []))})
    rec['animations'] = anims
    if lo[0] != float('inf'):
        rec['aabb_size_m'] = [round(hi[k] - lo[k], 3) for k in range(3)]
    else:
        rec['aabb_size_m'] = None
    rec['bytes'] = os.path.getsize(path)
    rec['ok'] = len(meshes) > 0 and tris > 0 and len(buffers) > 0
    if not rec['ok']:
        rec['error'] = 'no mesh / triangles found'
    return rec


def collect(dir_path, out):
    for root, _dirs, files in os.walk(dir_path):
        for fn in files:
            if fn.lower().endswith('.glb'):
                out.append(os.path.join(root, fn))


def main():
    files = []
    collect(ASSET_DIR, files)
    files.sort()
    results = [inspect(p) for p in files]
    errors = [{'file': r['file'], 'error': r.get('error', 'unknown')} for r in results if not r['ok']]
    report = {
        'godot_version': '4.5.1 (binary --headless --import verified; --script path crashes in this env)',
        'count': len(results),
        'ok_count': sum(1 for r in results if r['ok']),
        'failed': errors,
        'assets': results,
    }
    with open(OUT_PATH, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print('GODOT_VERIFY_PY count=%d ok=%d failed=%d -> %s' % (len(results), report['ok_count'], len(errors), OUT_PATH))
    for e in errors:
        print('  FAIL ', e['file'], ':', e['error'])


if __name__ == '__main__':
    main()
