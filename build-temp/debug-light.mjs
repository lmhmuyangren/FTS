// 诊断地形偏暗：检查阴影、灯光强度、贴图本身对画面的影响。
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';

const env = { ...process.env, NODE_ENV: 'debug' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'debug-user-data');
const app = await electron.launch({ args: ['--no-sandbox', '--enable-unsafe-swiftshader', resolve('out/main/index.js')], env });
const page = await app.firstWindow();
await page.waitForLoadState('domcontentloaded');
await page.setViewportSize({ width: 1280, height: 720 });
await page.getByText('开始游戏', { exact: true }).click();
await page.locator('.loading-screen').waitFor({ state: 'detached', timeout: 120_000 });
await page.waitForTimeout(1000);

await page.evaluate(() => {
  const g = window.__game;
  g.renderer.fog.setEnabled(false);
  const cam = g.renderer.camera;
  cam.focusOn(-30, 30);
  cam.distance = 22;
  cam.pitch = (50 * Math.PI) / 180;
  cam.yaw = (35 * Math.PI) / 180;
});
await page.waitForTimeout(800);
await page.screenshot({ path: resolve('build-temp', 'renders', 'light-a-base.png') });

await page.evaluate(() => {
  const r = window.__game.renderer;
  r.terrain.mesh.receiveShadow = false;
  r.terrain.mesh.material.needsUpdate = true;
});
await page.waitForTimeout(500);
await page.screenshot({ path: resolve('build-temp', 'renders', 'light-b-noshadow.png') });

await page.evaluate(() => {
  const r = window.__game.renderer;
  const sun = r.scene.children.find((o) => o.isDirectionalLight);
  if (sun) sun.intensity = 3.0;
  r.renderer.toneMappingExposure = 1.6;
});
await page.waitForTimeout(500);
await page.screenshot({ path: resolve('build-temp', 'renders', 'light-c-bright.png') });

// 把地面加上自发光：如果还是很暗，说明不是灯光问题。
const probe = await page.evaluate(() => {
  const r = window.__game.renderer;
  const mat = r.terrain.mesh.material;
  mat.emissive.setHex(0x555555);
  mat.needsUpdate = true;
  return { map: !!mat.map, emissive: mat.emissive.getHexString() };
});
await page.waitForTimeout(500);
await page.screenshot({ path: resolve('build-temp', 'renders', 'light-d-basic.png') });
console.log('probe', JSON.stringify(probe));
await app.close();
