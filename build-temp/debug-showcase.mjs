// 写实基地展示截图：HQ + 兵营 + 工厂 + 士兵 + 坦克同屏，隐藏 HUD，关闭迷雾。
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';

const env = { ...process.env, NODE_ENV: 'showcase' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'showcase-user-data');

const app = await electron.launch({
  args: ['--no-sandbox', '--enable-unsafe-swiftshader', resolve('out/main/index.js')],
  env,
});
const page = await app.firstWindow();
page.on('console', (m) => { if (m.type() === 'error') console.log('[page error]', m.text()); });
await page.waitForLoadState('domcontentloaded');
await page.setViewportSize({ width: 1600, height: 900 });
await page.getByText('开始游戏', { exact: true }).click();
await page.locator('.loading-screen').waitFor({ state: 'detached', timeout: 120_000 });
await page.waitForTimeout(1800);

const info = await page.evaluate(() => {
  const g = window.__game;
  const w = g.world;
  const hq = w.playerHQ;
  const hx = w.transform.px[hq];
  const hz = w.transform.pz[hq];
  const spawnBuilding = (kind, dx, dz, yaw) => {
    const def = w.buildingDefs.find((d) => d.kind === kind);
    const id = w.createEntity();
    if (id < 0 || !def) return -1;
    const x = hx + dx;
    const z = hz + dz;
    w.transform.set(id, x, g.grid.heightAt(x, z), z, yaw, def.size.x, def.size.y, def.size.z);
    w.unit.kind[id] = kind;
    w.unit.team[id] = 1;
    w.unit.state[id] = 0;
    w.unit.target[id] = -1;
    w.health.set(id, def.hp, def.armorType);
    w.vision.radius[id] = def.vision;
    w.construction.progress[id] = def.buildTime ?? 10;
    w.construction.buildTime[id] = def.buildTime ?? 10;
    w.construction.completed[id] = 1;
    return id;
  };
  const spawnUnit = (kind, x, z, yaw) => {
    const id = w.createEntity();
    if (id < 0) return -1;
    w.transform.set(id, x, g.grid.heightAt(x, z), z, yaw, 1, 1.8, 1);
    w.unit.kind[id] = kind;
    w.unit.team[id] = 1;
    w.unit.state[id] = 2;
    w.unit.target[id] = -1;
    w.health.set(id, 350, kind === 3 ? 2 : 1);
    return id;
  };
  const barracks = spawnBuilding(6, -12, -3, 0.25);
  const factory = spawnBuilding(7, 11, -3, -0.3);
  const troops = [
    spawnUnit(2, hx - 6, hz + 9, 0.4),
    spawnUnit(2, hx - 2, hz + 10.5, 0.2),
    spawnUnit(2, hx + 3, hz + 10, -0.3),
    spawnUnit(2, hx + 6.5, hz + 8.5, -0.5),
  ];
  const tanks = [spawnUnit(3, hx + 15, hz + 10, -0.6)];
  g.renderer.fog.setEnabled(false);
  const cam = g.renderer.camera;
  cam.focusOn(hx - 1, hz + 3);
  cam.distance = 33;
  cam.pitch = (50 * Math.PI) / 180;
  cam.yaw = (200 * Math.PI) / 180;
  return { hq, barracks, factory, troops, tanks };
});
console.log('spawn', JSON.stringify(info));
await page.waitForTimeout(2200);
// 隐藏 HUD，只保留 3D 场景；用于文档中的资产展示。
await page.evaluate(() => {
  const hud = document.querySelector('.hud');
  if (hud) hud.style.display = 'none';
});
await page.waitForTimeout(400);
await page.screenshot({ path: resolve('build-temp', 'renders', 'base-showcase.png') });
const stats = await page.evaluate(() => {
  const g = window.__game;
  return {
    buildings: g.renderer.buildings?.count ?? 0,
    vehicles: g.renderer.vehicles?.count ?? 0,
    animated: g.renderer.animated?.count ?? 0,
    drawCalls: g.renderer.debug.stats.drawCalls,
    triangles: g.renderer.debug.stats.triangles,
  };
});
console.log('render', JSON.stringify(stats));
await app.close();
