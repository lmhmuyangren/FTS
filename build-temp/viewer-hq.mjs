// 截取 PlayCanvas 检视器中的写实 HQ（验证建筑 GLB 在独立检视器可加载）。
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';

const env = { ...process.env, NODE_ENV: 'viewer-shot' };
delete env['ELECTRON_RUN_AS_NODE'];
const app = await electron.launch({ args: ['build-temp/viewer-main.cjs', '--no-sandbox'], env });
const page = await app.firstWindow();
page.on('console', (m) => { if (m.type() === 'error') console.log('[page error]', m.text()); });
await page.waitForFunction(() => document.querySelector('#status')?.textContent?.includes('渲染节点'), null, { timeout: 60_000 });
await page.selectOption('#catalog', '/src/renderer/assets/models/buildings/hq.glb');
await page.waitForFunction(() => {
  const t = document.querySelector('#status')?.textContent ?? '';
  return t.includes('HQ') && t.includes('渲染节点');
}, null, { timeout: 60_000 });
await page.waitForTimeout(1500);
console.log('status', await page.locator('#status').innerText());
await page.screenshot({ path: resolve('build-temp', 'renders', 'viewer-hq.png') });
await app.close();
