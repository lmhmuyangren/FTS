#!/usr/bin/env node
// 把 src/renderer/assets（GLB 模型 / PBR 贴图 / 道具）复制到 Vite 输出目录。
// electron-vite 默认只复制 public/，这些运行时资源必须显式带上，
// 否则打包后的游戏会因找不到模型而退回程序化几何。
import fs from 'node:fs';
import fsp from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..');
const SRC = path.join(ROOT, 'src', 'renderer', 'assets');
const DST = path.join(ROOT, 'out', 'renderer', 'assets');

// Dev-only sources (authoring .blend + intermediate GLBs) live next to the runtime GLBs but are not shipped.
const SKIP_DIRS = new Set(['models/human']);

async function copyDir(src, dst, rel = '') {
  await fsp.mkdir(dst, { recursive: true });
  const entries = await fsp.readdir(src, { withFileTypes: true });
  let files = 0;
  let bytes = 0;
  for (const e of entries) {
    const relPath = rel ? `${rel}/${e.name}` : e.name;
    if (e.isDirectory() && SKIP_DIRS.has(relPath)) {
      console.log(`[copy-assets] skip dev-only ${relPath}`);
      continue;
    }
    const s = path.join(src, e.name);
    const d = path.join(dst, e.name);
    if (e.isDirectory()) {
      const r = await copyDir(s, d, relPath);
      files += r.files;
      bytes += r.bytes;
    } else if (e.isFile()) {
      await fsp.copyFile(s, d);
      files++;
      bytes += (await fsp.stat(s)).size;
    }
  }
  return { files, bytes };
}

try {
  await fsp.access(SRC);
  const { files, bytes } = await copyDir(SRC, DST);
  console.log(`[copy-assets] ${files} files, ${(bytes / 1024 / 1024).toFixed(2)} MB -> ${path.relative(ROOT, DST)}`);
} catch (e) {
  console.error('[copy-assets] FAILED', e);
  process.exitCode = 1;
}
