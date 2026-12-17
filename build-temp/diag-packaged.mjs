// 诊断打包产物模型加载：输出全部控制台消息与加载状态。
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';

const env = { ...process.env, NODE_ENV: 'packaged' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'packaged-diag-user-data');

const app = await electron.launch({
  executablePath: resolve('dist', 'win-unpacked', 'RTS Shooter.exe'),
  args: ['--no-sandbox', '--enable-unsafe-swiftshader'],
  env,
});
const page = await app.firstWindow();
page.on('console', (m) => console.log('[console]', m.type(), m.text().slice(0, 500)));
page.on('pageerror', (e) => console.log('[pageerror]', e.message));
await page.waitForLoadState('domcontentloaded');
await page.setViewportSize({ width: 1280, height: 720 });
await page.getByText('开始游戏', { exact: true }).click();
for (let i = 0; i < 12; i++) {
  await page.waitForTimeout(2000);
  const state = await page.evaluate(() => {
    const g = window.__game;
    const lib = g?.renderer?.models;
    const loading = document.querySelector('.loading-screen');
    return {
      loading: !!loading,
      loadingText: loading?.textContent?.slice(0, 120) ?? null,
      models: lib ? { soldier: !!lib.soldier, props: lib.props?.size, vehicles: lib.vehicles?.size, buildings: lib.buildings?.size } : null,
    };
  });
  console.log('tick', i, JSON.stringify(state));
  if (state.models?.soldier) break;
}
await app.close();
