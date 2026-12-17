import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';
const env = { ...process.env, NODE_ENV: 'debug' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'debug-user-data');
const app = await electron.launch({ args: ['--no-sandbox', '--enable-unsafe-swiftshader', resolve('out/main/index.js')], env });
const page = await app.firstWindow();
page.on('console', (m) => { if (m.type() === 'error') console.log('[page error]', m.text()); });
page.on('pageerror', (e) => console.log('[pageerror]', e.message));
await page.waitForLoadState('domcontentloaded');
await page.getByText('开始游戏', { exact: true }).click();
await page.locator('.loading-screen').waitFor({ state: 'detached', timeout: 120_000 });
await page.waitForTimeout(1000);
const out = await page.evaluate(() => {
  const g = window.__game;
  const w = g.world;
  const vr = g.renderer.vehicles;
  const ar = g.renderer.animated;
  const stats = { vCalls: 0, vErr: null, aCalls: 0, aErr: null, simStart: g.time.simTime };
  const vu = vr.update.bind(vr);
  vr.update = (ww, a) => { stats.vCalls++; try { vu(ww, a); } catch (e) { stats.vErr = String(e && e.stack || e); } };
  const au = ar.update.bind(ar);
  ar.update = (ww, c, dt, a, ids) => { stats.aCalls++; try { au(ww, c, dt, a, ids); } catch (e) { stats.aErr = String(e && e.stack || e); } };
  const spawn = (k, team, x, z, yaw) => {
    const id = w.createEntity();
    w.transform.set(id, x, 0, z, yaw, 1, 1.8, 1);
    w.unit.kind[id] = k; w.unit.team[id] = team;
    w.unit.state[id] = k === 3 ? 0 : 2;
    w.unit.target[id] = -1;
    w.health.set(id, 350, k === 3 ? 2 : 1);
    w.combat.damage[id] = 30; w.combat.range[id] = 20; w.combat.cooldown[id] = 1.5;
    w.vision.radius[id] = 18;
    return id;
  };
  spawn(3, 1, -37, 23, 0.86);
  spawn(3, 2, -22, 37, 4.0);
  spawn(2, 1, -30.5, 34.6, 0.7);
  spawn(2, 1, -27.6, 33.4, 0.9);
  window.__stats = stats;
  return { sim: g.time.simTime, stats };
});
await page.waitForTimeout(2000);
const after = await page.evaluate(() => {
  const g = window.__game;
  const s = window.__stats;
  return {
    sim: g.time.simTime, simDelta: g.time.simTime - s.simStart,
    vCalls: s.vCalls, vErr: s.vErr, aCalls: s.aCalls, aErr: s.aErr,
    vehicles: g.renderer.vehicles?.count ?? null,
    animated: g.renderer.animated?.count ?? null,
    tanks: Array.from({ length: 4096 }, (_, i) => i).filter((i) => g.world.entities.isAlive(i) && g.world.unit.kind[i] === 3),
    kinds: Array.from({ length: 4096 }, (_, i) => i).filter((i) => g.world.entities.isAlive(i)).map((i) => g.world.unit.kind[i]),
  };
});
console.log(JSON.stringify(after, null, 1));
await app.close();
