// 基地/建筑验收截图：默认开局视角、建造中缩放、选中环；仅开发验证。
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';

const env = { ...process.env, NODE_ENV: 'base-debug' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'base-debug-user-data');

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
await page.waitForTimeout(2200);

const baseInfo = await page.evaluate(() => {
  const g = window.__game;
  const w = g.world;
  const id = w.playerHQ;
  w.unit.selected[id] = 1;
  const b = g.renderer.buildings;
  const cam = g.renderer.camera;
  cam.focusOn(w.transform.px[id], w.transform.pz[id]);
  cam.distance = 34;
  cam.pitch = (46 * Math.PI) / 180;
  cam.yaw = (18 * Math.PI) / 180;
  return {
    hq: id,
    visible: g.renderer.fog.visible?.length ?? null,
    buildings: b?.count ?? 0,
    models: b?.isReady ?? false,
    drawCalls: g.renderer.debug.stats.drawCalls,
    triangles: g.renderer.debug.stats.triangles,
  };
});
console.log('base', JSON.stringify(baseInfo));
await page.waitForTimeout(1200);
await page.screenshot({ path: resolve('build-temp', 'renders', 'base-default.png') });

// 在 HQ 旁生成一座“建造中”的兵营（进度 50%），检查缩放与隐藏选中环。
const construction = await page.evaluate(() => {
  const g = window.__game;
  const w = g.world;
  const hq = w.playerHQ;
  const hx = w.transform.px[hq];
  const hz = w.transform.pz[hq];
  const id = w.createEntity();
  const def = w.buildingDefs.find((d) => d.kind === 6);
  if (!def) return { error: 'no barracks def' };
  const bx = hx + 15;
  const bz = hz + 8;
  w.transform.set(id, bx, g.grid.heightAt(bx, bz), bz, 0.3, def.size.x, def.size.y, def.size.z);
  w.unit.kind[id] = 6;
  w.unit.team[id] = 1;
  w.unit.state[id] = 0;
  w.unit.target[id] = -1;
  w.unit.selected[id] = 1;
  w.health.set(id, def.hp, def.armorType);
  w.vision.radius[id] = def.vision;
  w.construction.buildKind[id] = 6;
  w.construction.progress[id] = (def.buildTime ?? 20) * 0.5;
  w.construction.buildTime[id] = def.buildTime ?? 20;
  w.construction.builder[id] = -1;
  w.construction.completed[id] = 0;
  g.renderer.fog.setEnabled(false);
  const cam = g.renderer.camera;
  cam.focusOn(bx, bz);
  cam.distance = 21;
  cam.pitch = (40 * Math.PI) / 180;
  cam.yaw = (28 * Math.PI) / 180;
  return { id, def: def.name, buildTime: def.buildTime };
});
console.log('construction', JSON.stringify(construction));
await page.waitForTimeout(700);
await page.screenshot({ path: resolve('build-temp', 'renders', 'building-construction.png') });

// 完成建造并保留选中，检查地面选中环与满尺寸。
await page.evaluate(() => {
  const g = window.__game;
  const w = g.world;
  const id = w.playerHQ;
  for (let e = 0; e < w.unit.kind.length; e++) {
    if (w.unit.kind[e] === 6 && w.unit.selected[e] === 1) {
      w.construction.completed[e] = 1;
      w.construction.progress[e] = w.construction.buildTime[e];
      const cam = g.renderer.camera;
      cam.focusOn(w.transform.px[e], w.transform.pz[e]);
      cam.distance = 18;
      cam.pitch = (38 * Math.PI) / 180;
      cam.yaw = (32 * Math.PI) / 180;
      break;
    }
    void id;
  }
});
await page.waitForTimeout(800);
await page.screenshot({ path: resolve('build-temp', 'renders', 'building-selected.png') });

const stats = await page.evaluate(() => {
  const g = window.__game;
  return {
    buildings: g.renderer.buildings?.count ?? 0,
    drawCalls: g.renderer.debug.stats.drawCalls,
    triangles: g.renderer.debug.stats.triangles,
  };
});
console.log('render', JSON.stringify(stats));
await app.close();
