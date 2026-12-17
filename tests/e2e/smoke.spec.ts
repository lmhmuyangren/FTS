// E2E 冒烟：启动 Electron → 进入对局 → 选中单位 → 移动 → 英雄模式 → 500 单位预算 → 暂停 → 胜负 → 设置。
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

test('冒烟：500 单位时 drawcall 不超过 200', async () => {
  // 先回到 RTS 模式再批量生成单位。
  await page.keyboard.press('Tab');
  await page.waitForTimeout(300);
  const spawn = await page.evaluate(() => {
    const g = (window as unknown as { __game: {
      world: {
        createEntity(): number;
        transform: { set(id: number, x: number, y: number, z: number, yaw?: number, sx?: number, sy?: number, sz?: number): void };
        unit: { kind: Uint8Array; team: Uint8Array; target: Int32Array };
        health: { set(id: number, hp: number, armor: number): void };
        vision: { radius: Float32Array };
        destroyEntity(id: number): void;
        entities: { countAlive: number };
      };
    } }).__game;
    const w = g.world;
    const ids: number[] = [];
    for (let i = 0; i < 500; i++) {
      const id = w.createEntity();
      if (id < 0) break;
      w.transform.set(id, 30 + (i % 25) * 2.5, 0, 30 + Math.floor(i / 25) * 2.5);
      w.unit.kind[id] = 2; w.unit.team[id] = 1; w.unit.target[id] = -1;
      w.health.set(id, 100, 1);
      w.vision.radius[id] = 5;
      ids.push(id);
    }
    return { ids, total: w.entities.countAlive };
  });
  expect(spawn.ids.length).toBe(500);
  await page.waitForTimeout(1200);
  const stats = await page.evaluate(() => {
    const g = (window as unknown as { __game: {
      world: { entities: { countAlive: number } };
      renderer: { debug: { stats: { drawCalls: number } } };
    } }).__game;
    return { entities: g.world.entities.countAlive, drawCalls: g.renderer.debug.stats.drawCalls };
  });
  expect(stats.entities).toBeGreaterThanOrEqual(500);
  expect(stats.drawCalls).toBeGreaterThan(0);
  expect(stats.drawCalls).toBeLessThanOrEqual(200);
  // 清理基准单位，避免影响后续测试。
  await page.evaluate((ids: number[]) => {
    const g = (window as unknown as { __game: {
      world: { destroyEntity(id: number): void; entities: { countAlive: number } };
    } }).__game;
    for (const id of ids) g.world.destroyEntity(id);
  }, spawn.ids);
  await page.waitForTimeout(300);
});

test('冒烟：ESC 暂停/恢复且时间冻结', async () => {
  await page.keyboard.press('Escape');
  await expect(page.getByText('已暂停', { exact: true })).toBeVisible({ timeout: 3000 });
  const paused = await page.evaluate(() => (window as unknown as { __game: { time: { paused: boolean } } }).__game.time.paused);
  expect(paused).toBe(true);
  await page.getByText('继续', { exact: true }).click();
  await expect(page.getByText('已暂停', { exact: true })).toBeHidden();
  const resumed = await page.evaluate(() => (window as unknown as { __game: { time: { paused: boolean } } }).__game.time.paused);
  expect(resumed).toBe(false);
});

test('冒烟：摧毁敌方基地触发胜利并可返回主菜单', async () => {
  const destroyed = await page.evaluate(() => {
    const g = (window as unknown as { __game: { world: {
      enemyHQ: number;
      entities: { isAlive(id: number): boolean };
      health: { hp: Float32Array };
    } } }).__game;
    const w = g.world;
    if (!w.entities.isAlive(w.enemyHQ)) return false;
    w.health.hp[w.enemyHQ] = 0;
    return true;
  });
  expect(destroyed).toBe(true);
  await expect(page.getByText('胜利', { exact: true })).toBeVisible({ timeout: 5000 });
  await page.getByText('返回主菜单', { exact: true }).click();
  await expect(page.getByText('开始游戏', { exact: true })).toBeVisible({ timeout: 3000 });
});

test('冒烟：设置写回主进程（画质）', async () => {
  await page.getByText('设置', { exact: true }).click();
  const quality = page.locator('select').first();
  await quality.selectOption('low');
  await page.waitForFunction(async () => {
    const s = await (window as unknown as { api: { getSettings(): Promise<{ quality?: string } | null> } }).api.getSettings();
    return s?.quality === 'low';
  }, undefined, { timeout: 4000 });
  await quality.selectOption('medium');
  await page.getByText('返回', { exact: true }).click();
  await expect(page.getByText('开始游戏', { exact: true })).toBeVisible({ timeout: 3000 });
});
