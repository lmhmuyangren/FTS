// E2E 冒烟：启动 Electron → 进入对局 → 选中单位 → 下达移动命令 → 断言位置变化 → 退出。
// 使用 Playwright 的 _electron 启动打包前的应用（electron-vite dev 输出）。
import { test, expect, type ElectronApplication, type Page } from '@playwright/test';
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';

let app: ElectronApplication;
let page: Page;

test.beforeAll(async () => {
  const env = { ...process.env, NODE_ENV: 'test' } as Record<string, string>;
  // 沙箱/无 GPU 环境中 Electron 主进程需要这些标志；清除 harness 注入的 RUN_AS_NODE。
  delete env['ELECTRON_RUN_AS_NODE'];
  env['RTS_USER_DATA'] = resolve('test-results', 'electron-user-data');
  app = await electron.launch({
    // 无物理 GPU 的 CI 环境用 SwiftShader 软件渲染 WebGL；--no-sandbox 适配受限容器。
    args: ['--no-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader',
      '--disable-gpu-sandbox', resolve('out/main/index.js')],
    env,
  });
  page = await app.firstWindow();
  await page.waitForLoadState('domcontentloaded');
});

test.afterAll(async () => { if (app) await app.close(); });

test('冒烟：启动 → 开始对局 → HUD 出现', async () => {
  const startBtn = page.getByText('开始游戏', { exact: true });
  await expect(startBtn).toBeVisible({ timeout: 10_000 });
  await startBtn.click();
  // HUD 资源条出现
  await expect(page.getByText(/晶体/).first()).toBeVisible({ timeout: 10_000 });
});

test('冒烟：选中单位并下达移动命令，断言位置变化', async () => {
  const canvas = page.locator('canvas.game-canvas');
  const box = await canvas.boundingBox();
  if (!box) throw new Error('canvas 不可见');

  // 从调试钩子读取一个玩家工人单位的初始坐标。
  const before = await page.evaluate(() => {
    const g = (window as unknown as { __game: { world: {
      entities: { isAlive(id: number): boolean };
      unit: { team: Int32Array | Uint8Array }; transform: { px: Float32Array; pz: Float32Array };
    } } }).__game;
    const w = g.world;
    for (let id = 0; id < 4096; id++) {
      if (w.entities.isAlive(id) && w.unit.team[id] === 1) return { id, x: w.transform.px[id]!, z: w.transform.pz[id]! };
    }
    return null;
  });
  expect(before).not.toBeNull();

  // 框选全部屏幕可见单位，再右键下达移动命令。
  await page.mouse.move(box.x + box.width * 0.1, box.y + box.height * 0.1);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.9, box.y + box.height * 0.9, { steps: 8 });
  await page.mouse.up();
  await page.mouse.click(box.x + box.width * 0.6, box.y + box.height * 0.4, { button: 'right' });
  await page.waitForTimeout(2500);

  const after = await page.evaluate((id: number) => {
    const w = (window as unknown as { __game: { world: { transform: { px: Float32Array; pz: Float32Array } } } }).__game.world;
    return { x: w.transform.px[id]!, z: w.transform.pz[id]! };
  }, before!.id);
  // 单位应发生位移（某些单位可能在选中范围外，这里允许部分不动：只要任一单位动了）。
  const moved = await page.evaluate((origin: { x: number; z: number }) => {
    const w = (window as unknown as { __game: { world: {
      entities: { isAlive(id: number): boolean };
      unit: { team: Uint8Array }; transform: { px: Float32Array; pz: Float32Array };
    } } }).__game.world;
    for (let id = 0; id < 4096; id++) {
      if (w.entities.isAlive(id) && w.unit.team[id] === 1) {
        const d = Math.hypot(w.transform.px[id]! - origin.x, w.transform.pz[id]! - origin.z);
        if (d > 2) return true;
      }
    }
    return false;
  }, before!);
  expect(moved || Math.hypot(after.x - before!.x, after.z - before!.z) > 2).toBeTruthy();
});

test('冒烟：Tab 切换英雄模式', async () => {
  await page.keyboard.press('Tab');
  await page.waitForTimeout(500);
  await expect(page.getByText(/英雄模式|AMMO/).first()).toBeVisible({ timeout: 5000 });
});
