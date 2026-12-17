// 迷雾诊断：对比同一机位下迷雾开/关的亮度，并采样基地附近的视野三态。
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';

const env = { ...process.env, NODE_ENV: 'fog-debug' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'fog-debug-user-data');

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
await page.waitForTimeout(2500);

const diag = await page.evaluate(() => {
  const g = window.__game;
  const w = g.world;
  const vision = g.vision;
  const units = [];
  for (let id = 0; id < 4096; id++) {
    if (!w.entities.isAlive(id)) continue;
    if (w.unit.team[id] !== 1) continue;
    units.push({
      id,
      kind: w.unit.kind[id],
      x: Math.round(w.transform.px[id]),
      z: Math.round(w.transform.pz[id]),
      r: w.vision.radius[id],
    });
  }
  const counts = [0, 0, 0];
  for (let i = 0; i < vision.visible.length; i++) {
    const s = vision.visible[i] === 2 ? 2 : vision.explored[i] === 1 ? 1 : 0;
    counts[s]++;
  }
  const first = units[0];
  const [bx, bz] = vision.worldToCell(first?.x ?? 0, first?.z ?? 0);
  const radius = 5;
  let visibleNear = 0, exploredNear = 0, totalNear = 0;
  for (let dz = -radius; dz <= radius; dz++) {
    for (let dx = -radius; dx <= radius; dx++) {
      const cx = bx + dx, cz = bz + dz;
      if (cx < 0 || cz < 0 || cx >= 64 || cz >= 64) continue;
      totalNear++;
      const i = cz * 64 + cx;
      if (vision.visible[i] === 2) visibleNear++;
      if (vision.explored[i] === 1) exploredNear++;
    }
  }
  return {
    counts,
    visibleNear,
    exploredNear,
    totalNear,
    units: units.slice(0, 8),
    cam: { target: g.renderer.camera.target ?? null, distance: g.renderer.camera.distance },
    exposure: g.renderer.renderer.toneMappingExposure,
    fogEnabled: g.renderer.fog.mesh.visible,
  };
});
console.log('vision', JSON.stringify(diag, null, 2));

await page.screenshot({ path: resolve('build-temp', 'renders', 'fog-on.png') });
await page.evaluate(() => {
  const g = window.__game;
  g.renderer.fog.setEnabled(false);
});
await page.waitForTimeout(500);
await page.screenshot({ path: resolve('build-temp', 'renders', 'fog-off.png') });

await app.close();
