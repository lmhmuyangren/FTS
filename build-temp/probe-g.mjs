// 诊断：英雄模式下按 G 为什么没有生成手雷投射物。
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';
const env = { ...process.env, NODE_ENV: 'probe-g' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'probe-g-user-data');
const app = await electron.launch({ args: ['--no-sandbox', resolve('out/main/index.js')], env });
const page = await app.firstWindow();
page.setDefaultTimeout(10000);
page.on('console', (m) => console.log('[console]', m.type(), m.text()));
page.on('pageerror', (e) => console.log('[pageerror]', String(e)));
await page.waitForLoadState('domcontentloaded');
await page.setViewportSize({ width: 1600, height: 900 });
await page.getByText('开始游戏', { exact: true }).click();
await page.locator('.loading-screen').waitFor({ state: 'detached', timeout: 60000 });
await page.waitForTimeout(1000);
await page.keyboard.press('Tab');
await page.waitForTimeout(1200);
const snap = () => page.evaluate(() => {
  const g = window.__game; const w = g.world;
  let proj = 0;
  for (let id = 0; id < 4096; id++) if (w.entities.isAlive(id) && w.unit.kind[id] === 10) proj++;
  return {
    proj, heroMode: g.input.heroModeActive, keys: [...g.input.keys], just: [...g.input.justPressed],
    paused: g.time.paused, simT: g.time.simTime, hid: g.hero.state.id, heroControlled: w.heroControlled,
    ttlSample: (() => { for (let id = 0; id < 4096; id++) if (w.entities.isAlive(id) && w.unit.kind[id] === 10) return w.projectile.ttl[id]; return null; })(), grenadeTimer: g.hero.grenadeTimer, alive: w.entities.countAlive, kinds: Array.from({length: 4096}, (_, id) => w.entities.isAlive(id) ? w.unit.kind[id] : 0).filter((k) => k === 10).length,
  };
});
console.log('BEFORE', JSON.stringify(await snap()));
await page.keyboard.press('KeyG');
await page.waitForTimeout(40);
console.log('AFTER 40ms', JSON.stringify(await snap()));
await page.waitForTimeout(200);
console.log('AFTER 240ms', JSON.stringify(await snap()));
await page.waitForTimeout(800);
console.log('AFTER 1040ms', JSON.stringify(await snap()));
await page.keyboard.down('KeyG');
await page.waitForTimeout(120);
console.log('HOLD 120ms', JSON.stringify(await snap()));
await page.keyboard.up('KeyG');
await page.waitForTimeout(300);
console.log('AFTER HOLD', JSON.stringify(await snap()));
await app.close();
