#!/usr/bin/env node
// 免费写实资产下载器（零第三方依赖）：
//  - Poly Haven CC0 摄影测量道具（glTF 1k + 贴图）
//  - PlayCanvas 引擎（本地离线查看器）
//  - MPFB2 Blender 扩展 + MakeHuman CC0 系统资产（可选写实人体）
//  - 内置 ZIP 解压（支持 Zip64），避免依赖系统 unzip。
// 用法：
//   node --use-system-ca tools/assets/fetch_assets.mjs polyhaven
//   node --use-system-ca tools/assets/fetch_assets.mjs playcanvas
//   node --use-system-ca tools/assets/fetch_assets.mjs mpfb
//   node --use-system-ca tools/assets/fetch_assets.mjs all
import fs from 'node:fs';
import fsp from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..');
const TMP = path.join(ROOT, 'build-temp', 'downloads');
const PH_DIR = path.join(ROOT, 'build-temp', 'polyhaven');
// MPFB2 资源根目录：Blender 5.3 用 BLENDER_USER_RESOURCES=<此目录> 加载扩展（extensions/user_default/mpfb）
const MPFB_RESOURCES = path.join(ROOT, 'build-temp', 'mpfb-resources');
const BLENDER_EXT = path.join(MPFB_RESOURCES, 'extensions', 'user_default');

/** 项目中实际使用的 Poly Haven CC0 道具。tier=1k/2k 表示下载贴图分辨率。 */
const POLYHAVEN = [
  { id: 'concrete_road_barrier', tier: '1k', role: 'cover-barrier' },
  { id: 'concrete_road_barrier_02', tier: '1k', role: 'cover-barrier' },
  { id: 'old_military_crate', tier: '1k', role: 'supply-crate' },
  { id: 'wooden_military_crate', tier: '1k', role: 'supply-crate' },
  { id: 'ammo_box', tier: '1k', role: 'ammo' },
  { id: 'medical_box', tier: '1k', role: 'medical' },
  { id: 'Barrel_01', tier: '1k', role: 'barrel' },
  { id: 'metal_jerrycan_green', tier: '1k', role: 'fuel' },
  { id: 'portable_generator', tier: '1k', role: 'generator' },
  { id: 'boulder_01', tier: '1k', role: 'rock' },
  { id: 'rock_07', tier: '1k', role: 'rock' },
  { id: 'rock_09', tier: '1k', role: 'rock' },
  { id: 'fir_tree_01', tier: '1k', role: 'tree' },
];

function log(...args) { console.log('[assets]', ...args); }

async function exists(file) {
  try { await fsp.access(file); return true; } catch { return false; }
}

function md5(buf) { return crypto.createHash('md5').update(buf).digest('hex'); }

async function fetchBuffer(url, { retries = 6, expectMd5 = null } = {}) {
  let lastErr;
  for (let attempt = 1; attempt <= retries; attempt++) {
    try {
      const res = await fetch(url, {
        redirect: 'follow',
        headers: { 'user-agent': 'rts-asset-pipeline/1.0 (+local game project)' },
      });
      if (!res.ok) throw new Error(`HTTP ${res.status} ${url}`);
      const buf = Buffer.from(await res.arrayBuffer());
      if (expectMd5 && md5(buf) !== expectMd5) throw new Error(`md5 mismatch ${url}`);
      return buf;
    } catch (e) {
      lastErr = e;
      log(`retry ${attempt}/${retries} ${url}: ${e.message}`);
      await new Promise((r) => setTimeout(r, 1200 * attempt));
    }
  }
  throw lastErr;
}

async function download(url, dest, opts = {}) {
  if (await exists(dest)) {
    const st = await fsp.stat(dest);
    if (st.size > 0) { log('skip existing', path.relative(ROOT, dest), st.size); return dest; }
  }
  await fsp.mkdir(path.dirname(dest), { recursive: true });
  const buf = await fetchBuffer(url, opts);
  await fsp.writeFile(dest, buf);
  log('downloaded', path.relative(ROOT, dest), buf.length, 'bytes');
  return dest;
}

// ---------------- Poly Haven ----------------
async function fetchPolyHaven() {
  const index = [];
  for (const item of POLYHAVEN) {
    const api = `https://api.polyhaven.com/files/${encodeURIComponent(item.id)}`;
    const meta = JSON.parse((await fetchBuffer(api)).toString('utf8'));
    // Poly Haven 的文件接口在 tier 下再包一层 gltf 对象（含 url/include/md5）。
    const variant = meta.gltf?.[item.tier]?.gltf;
    if (!variant) { log('no gltf variant', item.id, item.tier); continue; }
    const dir = path.join(PH_DIR, item.id);
    await fsp.mkdir(dir, { recursive: true });
    // 主 .gltf
    const gltfName = path.basename(new URL(variant.url).pathname);
    await download(variant.url, path.join(dir, gltfName), { expectMd5: variant.md5 });
    // include: 相对路径 + bin + 贴图
    for (const [rel, info] of Object.entries(variant.include ?? {})) {
      const safeRel = rel.replaceAll('\\', '/').replace(/^\/+/, '');
      if (safeRel.includes('..')) throw new Error('unsafe include path ' + rel);
      await download(info.url, path.join(dir, safeRel), { expectMd5: info.md5 });
    }
    index.push({
      id: item.id,
      role: item.role,
      tier: item.tier,
      gltf: gltfName,
      files: Object.keys(variant.include ?? {}),
      license: 'CC0 (Poly Haven)',
      source: `https://polyhaven.com/a/${item.id}`,
    });
    log('polyhaven ok', item.id);
  }
  await fsp.writeFile(path.join(PH_DIR, 'index.json'), JSON.stringify(index, null, 2), 'utf8');
  log(`polyhaven complete: ${index.length} assets -> ${path.relative(ROOT, PH_DIR)}`);
}

// ---------------- PlayCanvas ----------------
async function fetchPlayCanvas() {
  const dir = path.join(ROOT, 'tools', 'playcanvas-viewer', 'vendor');
  const version = '2.24.4';
  const urls = [
    `https://unpkg.com/playcanvas@${version}/build/playcanvas.min.js`,
    `https://cdn.jsdelivr.net/npm/playcanvas@${version}/build/playcanvas.min.js`,
  ];
  let lastErr;
  for (const url of urls) {
    try {
      await download(url, path.join(dir, 'playcanvas.min.js'));
      await fsp.writeFile(path.join(dir, 'VERSION.txt'), `${version}\n${url}\n`, 'utf8');
      log('playcanvas engine ready');
      return;
    } catch (e) { lastErr = e; }
  }
  throw lastErr;
}

// ---------------- ZIP ----------------
function findEocd(buf) {
  const min = Math.max(0, buf.length - 0xffff - 22);
  for (let i = buf.length - 22; i >= min; i--) {
    if (buf.readUInt32LE(i) === 0x06054b50) return i;
  }
  return -1;
}

function zip64Field(extra, needSize, needOffset) {
  let p = 0;
  let size = null, offset = null;
  while (p + 4 <= extra.length) {
    const id = extra.readUInt16LE(p);
    const len = extra.readUInt16LE(p + 2);
    if (id === 0x0001) {
      let q = p + 4;
      if (needSize) { size = Number(extra.readBigUInt64LE(q)); q += 8; }
      if (needOffset) { offset = Number(extra.readBigUInt64LE(q)); q += 8; }
    }
    p += 4 + len;
  }
  return { size, offset };
}

async function unzip(zipPath, outDir) {
  const buf = await fsp.readFile(zipPath);
  const eocd = findEocd(buf);
  if (eocd < 0) throw new Error('not a zip: ' + zipPath);
  let count = buf.readUInt16LE(eocd + 10);
  let cdSize = buf.readUInt32LE(eocd + 12);
  let cdOff = buf.readUInt32LE(eocd + 16);
  if (count === 0xffff || cdSize === 0xffffffff || cdOff === 0xffffffff) {
    const z64 = eocd - 20;
    if (z64 < 0 || buf.readUInt32LE(z64) !== 0x07064b50) throw new Error('zip64 locator missing');
    const off = Number(buf.readBigUInt64LE(z64 + 8));
    if (buf.readUInt32LE(off) !== 0x06064b50) throw new Error('zip64 EOCD missing');
    count = Number(buf.readBigUInt64LE(off + 32));
    cdSize = Number(buf.readBigUInt64LE(off + 40));
    cdOff = Number(buf.readBigUInt64LE(off + 48));
  }
  await fsp.mkdir(outDir, { recursive: true });
  let p = cdOff;
  let written = 0;
  for (let n = 0; n < count; n++) {
    if (buf.readUInt32LE(p) !== 0x02014b50) throw new Error('bad central directory at ' + p);
    const flags = buf.readUInt16LE(p + 8);
    const method = buf.readUInt16LE(p + 10);
    let compSize = buf.readUInt32LE(p + 20);
    let uncompSize = buf.readUInt32LE(p + 24);
    const nameLen = buf.readUInt16LE(p + 28);
    const extraLen = buf.readUInt16LE(p + 30);
    const commentLen = buf.readUInt16LE(p + 32);
    const localOff = buf.readUInt32LE(p + 42);
    const name = buf.toString('utf8', p + 46, p + 46 + nameLen).replaceAll('\\', '/');
    const extra = buf.subarray(p + 46 + nameLen, p + 46 + nameLen + extraLen);
    if (compSize === 0xffffffff || uncompSize === 0xffffffff || localOff === 0xffffffff) {
      const f = zip64Field(extra, compSize === 0xffffffff, localOff === 0xffffffff);
      if (f.size !== null) { compSize = f.size; uncompSize = f.size; }
      if (f.offset !== null) { /* offset from field */ }
    }
    let lh = localOff;
    if (buf.readUInt32LE(lh) !== 0x04034b50) {
      // 极少数 zip 的 local offset 受 Zip64 影响，回退扫描
      lh = buf.indexOf(Buffer.from([0x50, 0x4b, 0x03, 0x04]), cdOff - 1);
      if (lh < 0) throw new Error('local header not found for ' + name);
    }
    const lNameLen = buf.readUInt16LE(lh + 26);
    const lExtraLen = buf.readUInt16LE(lh + 28);
    const dataStart = lh + 30 + lNameLen + lExtraLen;
    const data = buf.subarray(dataStart, dataStart + compSize);
    if ((flags & 1) === 1) throw new Error('encrypted zip entry: ' + name);
    const out = path.join(outDir, name);
    if (!out.startsWith(path.resolve(outDir) + path.sep) && out !== path.resolve(outDir)) {
      throw new Error('zip path traversal: ' + name);
    }
    if (name.endsWith('/')) { await fsp.mkdir(out, { recursive: true }); }
    else {
      await fsp.mkdir(path.dirname(out), { recursive: true });
      const raw = method === 0 ? data : method === 8 ? zlib.inflateRawSync(data) : null;
      if (!raw) throw new Error(`unsupported zip method ${method} for ${name}`);
      await fsp.writeFile(out, raw);
      written++;
    }
    p += 46 + nameLen + extraLen + commentLen;
    if ((n & 255) === 0) log(`unzip ${n + 1}/${count}`);
  }
  log(`unzip done: ${written} files -> ${outDir}`);
}

// ---------------- MPFB ----------------
async function fetchMpfb() {
  await fsp.mkdir(TMP, { recursive: true });
  const metaRes = await fetchBuffer('https://extensions.blender.org/api/v1/extensions/?search=mpfb&limit=50');
  const meta = JSON.parse(metaRes.toString('utf8'));
  const mpfb = (meta.data || []).find((d) => d.id === 'mpfb');
  if (!mpfb) throw new Error('MPFB extension not found');
  const zip = path.join(TMP, `mpfb-${mpfb.version}.zip`);
  await download(mpfb.archive_url, zip);
  const target = path.join(BLENDER_EXT, 'mpfb');
  if (await exists(path.join(target, 'blender_manifest.toml'))) {
    log('MPFB already installed ->', target);
  } else {
    await unzip(zip, target);
    // Blender 4.2+ 扩展目录需要一个最小的 index 记录，扫描也会识别，但显式写入更稳。
    const repos = path.join(BLENDER_EXT, 'blender_extensions.json');
    await fsp.writeFile(repos, JSON.stringify({ version: '1.0.0', extensions: [{ id: 'mpfb', version: mpfb.version }] }, null, 2), 'utf8');
    log('MPFB installed ->', target);
  }
  // 系统资产（MakeHuman CC0）：包含皮肤、眼睛、默认服装、骨骼等
  const assetsZip = path.join(TMP, 'makehuman_system_assets_cc0.zip');
  const candidates = [
    'https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip',
    'https://files2.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip',
  ];
  for (const url of candidates) {
    try { await download(url, assetsZip); break; } catch (e) { log('system assets mirror failed', e.message); }
  }
  if (await exists(assetsZip)) {
    const assetOut = path.join(ROOT, 'build-temp', 'makehuman_assets');
    if (!(await exists(path.join(assetOut, '.complete')))) {
      await unzip(assetsZip, assetOut);
      await fsp.writeFile(path.join(assetOut, '.complete'), 'ok\n');
    }
    log('MakeHuman assets ->', assetOut);
  }
}

// ---------------- main ----------------
const what = (process.argv[2] || 'all').toLowerCase();
try {
  if (what === 'polyhaven' || what === 'all') await fetchPolyHaven();
  if (what === 'playcanvas' || what === 'all') await fetchPlayCanvas();
  if (what === 'mpfb' || what === 'all') await fetchMpfb();
  log('OK', what);
} catch (e) {
  console.error('[assets] FAILED:', e);
  process.exitCode = 1;
}
