// 建筑特写验收：HQ 近景 + 兵营/工厂并排；仅用于开发检查，不修改游戏逻辑。
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';

const env = { ...process.env, NODE_ENV: 'building-debug' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'building-debug-user-data');

const app = await electron.launch({
  args: ['--no-sandbox', '--enable-unsafe-swiftshader', resolve('out/main/index.js')],
  env,
});
const page = await app.firstWindow();
page.on('console', (m) => { if (m.type() === 'error') console.log('[page error]', m.text()); });
await page.waitForLoadState('domcontentloaded');
await page.setViewportSize({ width: 1280, height: 720 });
await page.getByText('开始游戏', { exact: true }).click();
await page.locator('.loading-screen').waitFor({ state: 'detached', timeout: 120_000 });
await page.waitForTimeout(2200);

const info = await page.evaluate(() => {
  const g = window.__game;
  const w = g.world;
  const spawn = (kind, x, z, yaw) => {
    const id = w.createEntity();
    if (id < 0) return -1;
    const def = w.buildingDefs.find((d) => d.kind === kind);
    if (!def) return -1;
    w.transform.set(id, x, 0, z, yaw, def.size.x, def.size.y, def.size.z);
    w.unit.kind[id] = kind;
    w.unit.team[id] = 1;
    w.unit.state[id] = 0;
    w.unit.target[id] = -1;
    w.health.set(id, def.hp, def.armorType);
    w.vision.radius[id] = def.vision;
    return id;
  };
  // 兵营/工厂放在 HQ 两侧，便于同屏对比。
  const barracks = spawn(6, -92, 72, 0.35);
  const factory = spawn(7, -68, 70, -0.25);
  g.renderer.fog.setEnabled(false);
  const cam = g.renderer.camera;
  cam.focusOn(-80, 76);
  cam.distance = 34;
  cam.pitch = (42 * Math.PI) / 180;
  cam.yaw = (18 * Math.PI) / 180;
  return { barracks, factory, buildings: g.renderer.buildings?.count ?? 0 };
});
console.log('spawn', JSON.stringify(info));
await page.waitForTimeout(1600);
const stats = await page.evaluate(() => {
  const g = window.__game;
  return {
    buildings: g.renderer.buildings?.count ?? 0,
    drawCalls: g.renderer.debug.stats.drawCalls,
    triangles: g.renderer.debug.stats.triangles,
  };
});
console.log('render', JSON.stringify(stats));
await page.screenshot({ path: resolve('build-temp', 'renders', 'buildings-overview.png') });

// HQ 更近的特写。
await page.evaluate(() => {
  const g = window.__game;
  const cam = g.renderer.camera;
  cam.focusOn(-80, 80);
  cam.distance = 17;
  cam.pitch = (38 * Math.PI) / 180;
  cam.yaw = (32 * Math.PI) / 180;
});
await page.waitForTimeout(900);
await page.screenshot({ path: resolve('build-temp', 'renders', 'building-hq-close.png') });
await app.close();
