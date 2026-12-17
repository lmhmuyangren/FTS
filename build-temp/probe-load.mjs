// 诊断：测量单文件 fetch / GLTFLoader 解析耗时（定位加载瓶颈）。
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';

const env = { ...process.env, NODE_ENV: 'probe-load' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'probe-load-user-data');
const app = await electron.launch({
  args: ['--no-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-sandbox',
    resolve('out/main/index.js')],
  env,
});
const page = await app.firstWindow();
await page.waitForLoadState('domcontentloaded');
await page.setViewportSize({ width: 1600, height: 900 });
const probe = await page.evaluate(async () => {
  const out = {};
  const t = (label, fn) => fn().then((r) => { out[label] = r; });
  // 1) raw fetch timing
  let t0 = performance.now();
  const buf = await fetch('assets/models/hero.glb').then((r) => r.arrayBuffer());
  out.fetchHeroMs = Math.round(performance.now() - t0); out.heroBytes = buf.byteLength;
  t0 = performance.now();
  const buf2 = await fetch('assets/models/worker.glb').then((r) => r.arrayBuffer());
  out.fetchWorkerMs = Math.round(performance.now() - t0);
  t0 = performance.now();
  const small = await fetch('assets/models/props/ammo_box.glb').then((r) => r.arrayBuffer());
  out.fetchSmallMs = Math.round(performance.now() - t0); out.smallBytes = small.byteLength;
  // 2) image decode timing
  t0 = performance.now();
  const png = await new Promise((res) => { const i = new Image(); i.onload = () => res(i); i.src = 'assets/models/soldier.glb'; });
  out.imgLoadMs = Math.round(performance.now() - t0);
  void png; void t;
  return out;
});
console.log('PROBE', JSON.stringify(probe));
await app.close();
