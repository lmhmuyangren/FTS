// 临时分析脚本：下载并解析 VannilaCat/Defilade-Community-Mods 的 GLB。
import fs from 'node:fs';
import fsp from 'node:fs/promises';
import path from 'node:path';

const OUT = path.resolve('build-temp', 'defilade-mods');
await fsp.mkdir(OUT, { recursive: true });
const ids = ['bmpt', 'd30', 'himars', 'pantsir', 't64'];

function parseGlb(buf) {
  let off = 12, js = null, binLen = 0;
  while (off + 8 <= buf.length) {
    const len = buf.readUInt32LE(off);
    const type = buf.readUInt32LE(off + 4);
    const chunk = buf.subarray(off + 8, off + 8 + len);
    if (type === 0x4e4f534a) js = JSON.parse(chunk.toString('utf8'));
    if (type === 0x004e4942) binLen = len;
    off += 8 + len;
  }
  return { js, binLen };
}

for (const id of ids) {
  const file = path.join(OUT, `${id}.glb`);
  if (!fs.existsSync(file) || fs.statSync(file).size === 0) {
    const url = `https://raw.githubusercontent.com/VannilaCat/Defilade-Community-Mods/main/mods/russian-armor/game/mods/russian_armor/${id}.glb`;
    const res = await fetch(url, { headers: { 'user-agent': 'rts-asset-review/1.0' } });
    if (!res.ok) throw new Error(`${id}: HTTP ${res.status}`);
    await fsp.writeFile(file, Buffer.from(await res.arrayBuffer()));
  }
  const buf = await fsp.readFile(file);
  const { js, binLen } = parseGlb(buf);
  let tris = 0, verts = 0;
  for (const m of js.meshes || []) for (const p of m.primitives || []) {
    if (p.indices !== undefined) tris += js.accessors[p.indices].count / 3;
    if (p.attributes?.POSITION !== undefined) verts += js.accessors[p.attributes.POSITION].count;
  }
  const texSizes = (js.images || []).map((im) => {
    const bv = js.bufferViews?.[im.bufferView];
    return bv ? bv.byteLength : 0;
  });
  console.log(JSON.stringify({
    id,
    mb: +(buf.length / 1048576).toFixed(2),
    tris: Math.round(tris),
    verts,
    meshes: (js.meshes || []).length,
    nodes: (js.nodes || []).length,
    materials: (js.materials || []).length,
    images: (js.images || []).length,
    imageKB: texSizes.map((s) => Math.round(s / 1024)),
    animations: (js.animations || []).map((a) => a.name),
    extensions: js.extensionsUsed || [],
    binLen,
  }));
}
