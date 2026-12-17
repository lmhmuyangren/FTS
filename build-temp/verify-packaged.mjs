// 验证打包产物：直接启动 dist/win-unpacked 中的 exe，确认 asar 内的 GLB/贴图可加载。
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';

const env = { ...process.env, NODE_ENV: 'packaged' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'packaged-user-data');

const app = await electron.launch({
  executablePath: resolve('dist', 'win-unpacked', 'RTS Shooter.exe'),
  args: ['--no-sandbox', '--enable-unsafe-swiftshader'],
  env,
});
const page = await app.firstWindow();
page.on('console', (m) => { if (m.type() === 'error') console.log('[page error]', m.text()); });
await page.waitForLoadState('domcontentloaded');
await page.setViewportSize({ width: 1600, height: 900 });
await page.getByText('开始游戏', { exact: true }).click();
await page.waitForFunction(() => {
  const lib = window.__game?.renderer?.models;
  return !!lib && !!lib.soldier && lib.buildings.size > 0;
}, null, { timeout: 120_000 }).catch(() => console.log('waitFor models timed out'));
await page.locator('.loading-screen').waitFor({ state: 'detached', timeout: 120_000 }).catch(() => {});
await page.waitForTimeout(1200);
const stats = await page.evaluate(() => {
  const g = window.__game;
  const lib = g.renderer.models;
  return {
    soldier: !!lib?.soldier,
    hero: !!lib?.hero,
    worker: !!lib?.worker,
    props: lib?.props?.size ?? 0,
    vehicles: [...(lib?.vehicles?.keys() ?? [])],
    buildings: [...(lib?.buildings?.keys() ?? [])],
    vehiclesRendered: g.renderer.vehicles?.count ?? 0,
    buildingsRendered: g.renderer.buildings?.count ?? 0,
    animated: g.renderer.animated?.count ?? 0,
    propInstances: g.renderer.props?.count ?? 0,
    drawCalls: g.renderer.debug.stats.drawCalls,
    quality: g.renderer.getQuality(),
  };
});
console.log('packaged', JSON.stringify(stats));
await page.screenshot({ path: resolve('build-temp', 'renders', 'packaged-game.png') });
await app.close();
