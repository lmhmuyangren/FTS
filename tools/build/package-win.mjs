// Windows 打包包装器：electron-builder 在生成 NSIS 卸载器时会启动临时安装程序，
// 系统 TEMP 不可写时会在「building target=nsis」阶段以 Exit code: null 失败。
// 这里把 TEMP/TMP 固定到项目内 build-temp/tmp 后调用 electron-builder，保证可复现。
import { spawnSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import { resolve } from 'node:path';

const tmp = resolve('build-temp', 'tmp');
mkdirSync(tmp, { recursive: true });
const env = { ...process.env, TEMP: tmp, TMP: tmp };
// Windows 下 pnpm 是 .cmd，需要 shell 解析；参数全部为固定字面量，无注入面。
const result = spawnSync('pnpm', ['exec', 'electron-builder', '--win', '--x64'], {
  stdio: 'inherit',
  env,
  shell: process.platform === 'win32',
});
if (result.error) {
  console.error('[package-win] 启动 electron-builder 失败：', result.error.message);
  process.exit(1);
}
process.exit(result.status ?? 1);
