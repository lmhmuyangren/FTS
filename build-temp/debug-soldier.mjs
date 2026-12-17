// 近景验收：合并蒙皮后的士兵在「瞄准 / 奔跑 / 蹲姿」下的外观与动画。
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';

const env = { ...process.env, NODE_ENV: 'debug' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'debug-user-data');
const app = await electron.launch({ args: ['--no-sandbox', '--enable-unsafe-swiftshader', resolve('out/main/index.js')], env });
const page = await app.firstWindow();
page.on('console', (m) => { if (m.type() === 'error') console.log('[page error]', m.text()); });
await page.waitForLoadState('domcontentloaded');
await page.setViewportSize({ width: 1600, height: 900 });
await page.getByText('开始游戏', { exact: true }).click();
await page.locator('.loading-screen').waitFor({ state: 'detached', timeout: 120_000 });
await page.waitForTimeout(1200);

const info = await page.evaluate(() => {
  const g = window.__game;
  const w = g.world;
  const spawn = (x, z, yaw) => {
    const id = w.createEntity();
    w.transform.set(id, x, 0, z, yaw, 1, 1.8, 1);
    w.unit.kind[id] = 2; w.unit.team[id] = 1;
    w.unit.state[id] = 2; w.unit.target[id] = -1;
    w.health.set(id, 350, 1);
    return id;
  };
  spawn(-29.2, 30.2, 0.5);
  spawn(-27.6, 30.6, 0.7);
  spawn(-30.6, 31.4, 2.6);
  g.renderer.fog.setEnabled(false);
  const cam = g.renderer.camera;
  cam.focusOn(-29, 30.6);
  cam.distance = 7.5;
  cam.pitch = (28 * Math.PI) / 180;
  cam.yaw = (25 * Math.PI) / 180;
  const ar = g.renderer.animated;
  return { agents: ar?.count ?? 0 };
});
console.log('spawn', JSON.stringify(info));
await page.waitForTimeout(2000);

const probe = await page.evaluate(() => {
  const g = window.__game;
  const ar = g.renderer.animated;
  const a = ar.group.children[0];
  let skinned = 0, meshes = 0, tris = 0;
  a.traverse((o) => {
    if (o.isSkinnedMesh) skinned++;
    if (o.isMesh) { meshes++; tris += (o.geometry.index?.count ?? 0) / 3; }
  });
  return { meshes, skinned, tris, pos: a.position.toArray().map((v) => +v.toFixed(2)) };
});
console.log('model', JSON.stringify(probe));
await page.screenshot({ path: resolve('build-temp', 'renders', 'soldier-aim.png') });

// 奔跑姿态：暂停仿真冻结位置，直接给速度和移动状态，让混合器播放 run。
await page.evaluate(() => {
  const g = window.__game;
  const w = g.world;
  g.time.paused = true;
  for (const id of [26, 27, 28]) {
    if (!w.entities.isAlive(id)) continue;
    w.unit.state[id] = 1;
    w.velocity.vx[id] = 5.5;
    w.velocity.vz[id] = 0;
  }
});
await page.waitForTimeout(1200);
await page.screenshot({ path: resolve('build-temp', 'renders', 'soldier-run.png') });

// 蹲姿：靠掩体触发 crouch_idle（掩体点在 (-30,30) 附近）。
await page.evaluate(() => {
  const g = window.__game;
  const w = g.world;
  for (const id of [26, 27, 28]) {
    if (w.entities.isAlive(id)) { w.unit.state[id] = 0; w.velocity.vx[id] = 0; w.velocity.vz[id] = 0; }
  }
});
await page.waitForTimeout(1200);
await page.screenshot({ path: resolve('build-temp', 'renders', 'soldier-crouch.png') });
console.log('done');
await app.close();
