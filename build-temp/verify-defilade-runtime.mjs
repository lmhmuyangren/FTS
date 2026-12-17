// 运行时验证：确认 Defilade 补充集资产已被 ModelLoader / VehicleRenderer / BuildingRenderer / AnimatedSoldierRenderer 加载与渲染。
// 用法：node build-temp/verify-defilade-runtime.mjs
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';

const env = { ...process.env, NODE_ENV: 'verify-defilade' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'verify-defilade-user-data');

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
await page.getByText('开始游戏', { exact: true }).click();
await page.locator('.loading-screen').waitFor({ state: 'detached', timeout: 180_000 });
await page.waitForTimeout(1500);

const libInfo = await page.evaluate(() => {
  const g = window.__game;
  const r = g.renderer;
  const m = r.models;
  return {
    classes: m ? [...m.classes.keys()] : null,
    vehicles: m ? [...m.vehicles.keys()] : null,
    buildings: m ? [...m.buildings.keys()] : null,
    weapons: m ? [...m.weapons.keys()] : null,
    fx: m ? [...m.fx.keys()] : null,
    props: m ? m.props.size : null,
    loaded: m ? m.loaded.size : null,
    failed: m ? [...m.failed] : null,
    factions: g.world.factionDefs.map((f) => f.id),
    defs: g.world.unitDefs.length + g.world.buildingDefs.length,
  };
});
console.log('LIB', JSON.stringify(libInfo));

const spawned = await page.evaluate(() => {
  const g = window.__game;
  const w = g.world;
  const hq = w.playerHQ;
  const bx = w.transform.px[hq], bz = w.transform.pz[hq];
  const put = (kind, team, x, z, yaw = 0) => {
    const def = w.defByKind[kind];
    if (!def) return -1;
    const id = w.createEntity();
    if (id < 0) return -1;
    w.transform.set(id, x, g.grid.heightAt(x, z), z, yaw, def.size.x, def.size.y, def.size.z);
    w.unit.kind[id] = kind; w.unit.team[id] = team; w.unit.state[id] = 0; w.unit.target[id] = -1;
    w.health.set(id, def.hp, def.armorType);
    w.combat.range[id] = def.range; w.combat.damage[id] = def.damage; w.combat.cooldown[id] = def.cooldown;
    w.vision.radius[id] = def.vision;
    return id;
  };
  // 建筑 + 工事（后排两行）
  const kinds1 = [20, 21, 24, 25, 26, 22, 23, 27, 28, 29, 39, 40, 42, 43, 44, 45];
  kinds1.forEach((k, i) => put(k, 1, bx + 18 + (i % 8) * 9, bz + 20 + Math.floor(i / 8) * 11));
  // 载具（前排两行）
  const kinds2 = [16, 17, 18, 19, 3, 32, 33, 34, 35, 36, 37, 38, 30, 31];
  kinds2.forEach((k, i) => put(k, 1, bx + 16 + (i % 7) * 8.5, bz - 6 - Math.floor(i / 7) * 9, Math.PI / 2));
  // 兵种职业（近景）
  const kinds3 = [12, 13, 14, 15, 2, 1, 41, 4];
  kinds3.forEach((k, i) => put(k, 1, bx + 12 + i * 2.2, bz + 5, Math.PI));
  // 敌方工事用于对照颜色
  put(25, 2, bx + 88, bz + 20);
  const cam = g.renderer.camera;
  g.renderer.fog.setEnabled(false);
  cam.focusOn(bx + 36, bz + 12);
  cam.distance = 74;
  cam.pitch = (44 * Math.PI) / 180;
  cam.yaw = 0.3;
  return { hq: [bx, bz], alive: w.entities.countAlive };
});
console.log('SPAWN', JSON.stringify(spawned));
await page.waitForTimeout(3500);

const renderInfo = await page.evaluate(() => {
  const g = window.__game;
  const r = g.renderer;
  return {
    buildings: r.buildings?.count ?? -1,
    vehicles: r.vehicles?.count ?? -1,
    animated: r.animated?.count ?? -1,
    drawCalls: r.debug.stats.drawCalls,
    cmdButtons: document.querySelectorAll('.command-card .cmd-btn').length,
    cmdLabels: [...document.querySelectorAll('.command-card .cmd-btn')].slice(0, 40).map((b) => b.textContent),
  };
});
console.log('RENDER', JSON.stringify(renderInfo));
await page.screenshot({ path: resolve('build-temp', 'renders', 'defilade_runtime.png') });

// 选中主基地检查命令卡（取消生产按钮出现条件：选中生产建筑 + 队列非空）
const queueInfo = await page.evaluate(async () => {
  const g = window.__game;
  const w = g.world;
  const hq = w.playerHQ;
  w.player.crystal = 1000; w.player.energy = 500;
  g.produce(1);
  g.produce(1);
  for (let i = 0; i < 20; i++) {
    // 手动推进两次命令系统（下一 tick 也会自然执行）
    await new Promise((res) => setTimeout(res, 50));
    if (w.production.queueLen[hq] === 2) break;
  }
  g.selection.clearSelection(w);
  w.unit.selected[hq] = 1;
  g.selection.refresh(w);
  await new Promise((res) => setTimeout(res, 250));
  const before = { len: w.production.queueLen[hq], crystal: w.player.crystal };
  g.cancelProduction();
  await new Promise((res) => setTimeout(res, 250));
  const after = { len: w.production.queueLen[hq], crystal: w.player.crystal };
  return { before, after, buttons: [...document.querySelectorAll('.command-card .cmd-btn')].map((b) => b.textContent) };
});
console.log('QUEUE', JSON.stringify(queueInfo));
console.log('ERRORS', JSON.stringify(errors));
await app.close();
