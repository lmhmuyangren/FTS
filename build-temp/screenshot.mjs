// 生成一张「写实资产」验收截图：真实坦克 + 骨骼士兵 + 摄影测量掩体 + 写实光照。
// 仅用于开发验证，不修改游戏逻辑；通过 Playwright 启动已构建的 Electron 应用。
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';

const env = { ...process.env, NODE_ENV: 'screenshot' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'screenshot-user-data');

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
await page.waitForTimeout(1500);

const info = await page.evaluate(() => {
  const g = window.__game;
  const w = g.world;
  const kind = { soldier: 2, tank: 3 };

  const spawn = (k, team, x, z, yaw) => {
    const id = w.createEntity();
    if (id < 0) return -1;
    w.transform.set(id, x, 0, z, yaw, 1, 1.8, 1);
    w.unit.kind[id] = k; w.unit.team[id] = team;
    w.unit.state[id] = k === kind.tank ? 0 : 2; // 步兵据枪瞄准
    w.unit.target[id] = -1;
    w.health.set(id, 350, k === kind.tank ? 2 : 1);
    w.combat.damage[id] = 30; w.combat.range[id] = 20; w.combat.cooldown[id] = 1.5;
    return id;
  };

  // 掩体组在地图障碍 (-30,30) 附近；T-64 与 BMPT 对峙，步兵在掩体后据枪。
  const tanks = [spawn(kind.tank, 1, -37, 23, 0.86), spawn(kind.tank, 2, -23, 36, 4.0)];
  const soldiers = [
    spawn(kind.soldier, 1, -30.5, 34.3, 0.7),
    spawn(kind.soldier, 1, -27.8, 33.2, 0.9),
    spawn(kind.soldier, 1, -33.0, 33.6, 0.5),
    spawn(kind.soldier, 2, -25.6, 30.9, 3.7),
  ];
  // 验收截图关闭迷雾，保证掩体/车辆/角色都清晰可见。
  g.renderer.fog.setEnabled(false);
  const cam = g.renderer.camera;
  cam.focusOn(-29, 30.5);
  cam.distance = 19;
  cam.pitch = (43 * Math.PI) / 180;
  cam.yaw = (35 * Math.PI) / 180;
  return { tanks, soldiers };
});
console.log('spawn', JSON.stringify(info));
await page.waitForTimeout(2500);

const stats = await page.evaluate(() => {
  const g = window.__game;
  return {
    vehicles: g.renderer.vehicles?.count ?? 0,
    animated: g.renderer.animated?.count ?? 0,
    props: g.renderer.props?.count ?? 0,
    drawCalls: g.renderer.renderer.info.render.calls,
    triangles: g.renderer.renderer.info.render.triangles,
  };
});
console.log('render', JSON.stringify(stats));

await page.screenshot({ path: resolve('build-temp', 'renders', 'game-realistic.png') });
console.log('screenshot -> build-temp/renders/game-realistic.png');
await app.close();
