// 解析项目 GLB 的三角形/骨骼/动画/贴图统计，用于 MANIFEST 与文档。
import fs from 'node:fs';
import path from 'node:path';

function parseGlb(buf) {
  let off = 12, js = null;
  while (off + 8 <= buf.length) {
    const len = buf.readUInt32LE(off);
    const type = buf.readUInt32LE(off + 4);
    if (type === 0x4e4f534a) js = JSON.parse(buf.subarray(off + 8, off + 8 + len).toString('utf8'));
    off += 8 + len;
  }
  return js;
}

const files = [
  'src/renderer/assets/models/soldier.glb',
  'src/renderer/assets/models/worker.glb',
  'src/renderer/assets/models/hero.glb',
  'src/renderer/assets/models/vehicles/t64.glb',
  'src/renderer/assets/models/vehicles/bmpt.glb',
];

for (const file of files) {
  const buf = fs.readFileSync(file);
  const js = parseGlb(buf);
  let tris = 0, verts = 0;
  for (const m of js.meshes || []) for (const p of m.primitives || []) {
    if (p.indices !== undefined) tris += js.accessors[p.indices].count / 3;
    if (p.attributes?.POSITION !== undefined) verts += js.accessors[p.attributes.POSITION].count;
  }
  const skin = (js.skins || [])[0];
  const texKB = (js.images || []).map((im) => {
    const bv = js.bufferViews?.[im.bufferView];
    return bv ? Math.round(bv.byteLength / 1024) : 0;
  });
  console.log(JSON.stringify({
    file: path.basename(file),
    mb: +(buf.length / 1048576).toFixed(2),
    tris: Math.round(tris),
    verts,
    nodes: (js.nodes || []).length,
    meshes: (js.meshes || []).length,
    materials: (js.materials || []).length,
    images: (js.images || []).length,
    texKB: texKB,
    joints: skin ? skin.joints.length : 0,
    animations: (js.animations || []).map((a) => a.name),
    extensions: js.extensionsUsed || [],
  }));
}
