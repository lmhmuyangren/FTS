// 测量进入对局后的资产加载耗时：首屏（loading 遮罩消失）与后台流式加载全部完成的时刻。
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';

const env = { ...process.env, NODE_ENV: 'measure-load' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'measure-load-user-data');

const app = await electron.launch({
  args: ['--no-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-sandbox',
    resolve('out/main/index.js')],
  env,
});
const page = await app.firstWindow();
const errors = [];
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', (e) => errors.push(String(e)));
await page.waitForLoadState('domcontentloaded');
await page.setViewportSize({ width: 1600, height: 900 });
const t0 = Date.now();
await page.getByText('开始游戏', { exact: true }).click();
// 首屏：loading 遮罩消失（核心建筑 + 地面 PBR 就绪）
await page.locator('.loading-screen').waitFor({ state: 'detached', timeout: 240_000, polling: 50 });
const tCore = Date.now() - t0;
const atCore = await page.evaluate(() => {
  const m = window.__game.renderer.models;
  return m ? { loaded: [...m.loaded], pending: [...m.pending], buildings: m.buildings.size } : null;
});
// 后台：角色 + 武器 + 特效 + 全部道具加载完成
await page.waitForFunction(() => {
  const m = window.__game?.renderer?.models;
  return !!m && !!m.hero && !!m.worker && !!m.soldier && m.props.size >= 19 && m.loaded.has('fx:explosion_hd') && m.loaded.has('weapon:rifle');
}, null, { timeout: 240_000, polling: 100 });
const tBg = Date.now() - t0;
const after = await page.evaluate(() => {
  const g = window.__game;
  const r = g.renderer;
  const m = r.models;
  return {
    fps: r.debug.stats.fps,
    loaded: m.loaded.size, pending: m.pending.size, failed: [...m.failed],
    maps: { classes: m.classes.size, props: m.props.size, vehicles: m.vehicles.size, buildings: m.buildings.size, weapons: m.weapons.size, fx: m.fx.size },
    textures: r.renderer.info.memory.textures, geometries: r.renderer.info.memory.geometries,
    animated: r.animated?.count ?? -1, propsCount: r.props?.count ?? -1, buildingsCount: r.buildings?.count ?? -1,
    loadStats: r.loadStats, timings: Object.fromEntries(m.timings),
  };
});
console.log('MEASURE', JSON.stringify({ tCoreMs: tCore, tBackgroundAllMs: tBg, atCore, after, errors }));
await app.close();
