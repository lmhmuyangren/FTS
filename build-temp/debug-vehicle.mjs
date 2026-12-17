import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';
const env = { ...process.env, NODE_ENV: 'debug' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'debug-user-data');
const app = await electron.launch({ args: ['--no-sandbox', '--enable-unsafe-swiftshader', resolve('out/main/index.js')], env });
const page = await app.firstWindow();
page.on('console', (m) => { if (m.type() === 'error') console.log('[page error]', m.text()); });
await page.waitForLoadState('domcontentloaded');
await page.getByText('开始游戏', { exact: true }).click();
await page.locator('.loading-screen').waitFor({ state: 'detached', timeout: 120_000 });
await page.waitForTimeout(1000);
const out = await page.evaluate(() => {
  const g = window.__game;
  const w = g.world;
  const id = w.createEntity();
  w.transform.set(id, -37, 0, 23, 0.86, 1, 1.8, 1);
  w.unit.kind[id] = 3; w.unit.team[id] = 1; w.unit.state[id] = 0; w.unit.target[id] = -1;
  w.health.set(id, 350, 2); w.vision.radius[id] = 18;
  const vr = g.renderer.vehicles;
  const before = vr?.count ?? null;
  vr?.update(w, 0);
  const after = vr?.count ?? null;
  return {
    id, kind: w.unit.kind[id], team: w.unit.team[id], alive: w.entities.isAlive(id),
    libKeys: [...g.renderer.models.vehicles.keys()],
    before, after, timePaused: g.time.paused,
    loopPaused: g.loop?.focusPaused ?? null,
    // 列出所有存活 tank
    tanks: Array.from({ length: 4096 }, (_, i) => i).filter((i) => w.entities.isAlive(i) && w.unit.kind[i] === 3),
  };
});
console.log(JSON.stringify(out, null, 1));
await page.waitForTimeout(2000);
const out2 = await page.evaluate(() => {
  const g = window.__game;
  return { vehicles: g.renderer.vehicles?.count ?? null, paused: g.time.paused };
});
console.log(JSON.stringify(out2));
await app.close();
