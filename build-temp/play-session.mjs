// 模拟真人游玩：用真实鼠标/键盘事件走完 RTS 采集 → 英雄越肩射击/技能/手雷 → 命令卡训练与建造 → 工事 → 暂停存读档，
// 最后批量生成全部兵种/载具/建筑检查模型加载与渲染；全程收集页面错误并对关键状态断言。
// 用法：node build-temp/play-session.mjs           （默认使用硬件 GPU 渲染）
//       PLAY_SOFT=1 node build-temp/play-session.mjs （强制 SwiftShader 软件渲染）
import { _electron as electron } from 'playwright';
import { resolve } from 'node:path';

const env = { ...process.env, NODE_ENV: 'play-session' };
delete env['ELECTRON_RUN_AS_NODE'];
env['RTS_USER_DATA'] = resolve('test-results', 'play-session-user-data');

const results = [];
function check(name, ok, detail = '') {
  results.push({ name, ok: !!ok, detail });
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? '  :: ' + detail : ''}`);
}
async function runPhase(name, fn) {
  console.log(`--- phase ${name}`);
  try { await fn(); } catch (e) {
    const msg = String((e && e.message) || e).replace(/\s+/g, ' ').slice(0, 300);
    check(`阶段异常: ${name}`, false, msg);
    try { await page.screenshot({ path: resolve('build-temp', 'renders', `play-fail-${name.split(' ')[0]}.png`) }); } catch { /* ignore */ }
    try {
      const ui = await page.evaluate(() => ({
        tabs: [...document.querySelectorAll('.cmd-tab')].map((b) => `${b.textContent}${b.className.includes('active') ? '*' : ''}`),
        btns: [...document.querySelectorAll('.cmd-btn')].map((b) => `${b.textContent}${b.disabled ? '(x)' : ''}`),
        sel: [...window.__game.selection.state.ids], hero: window.__game.input.heroModeActive, build: window.__game.commands_ui.buildKind,
      }));
      console.log('UI-DBG', name, JSON.stringify(ui));
    } catch { /* ignore */ }
  }
}

const gpuArgs = process.env.PLAY_SOFT === '1'
  ? ['--no-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-sandbox']
  : ['--no-sandbox'];
const app = await electron.launch({ args: [...gpuArgs, resolve('out/main/index.js')], env });
const page = await app.firstWindow();
page.setDefaultTimeout(10_000);
const errors = [];
page.on('console', (m) => { if (m.type() === 'error') errors.push('[console] ' + m.text()); });
page.on('pageerror', (e) => errors.push('[pageerror] ' + String(e)));
await page.waitForLoadState('domcontentloaded');
await page.setViewportSize({ width: 1600, height: 900 });

const watchdog = setTimeout(() => { console.log('WATCHDOG TIMEOUT'); process.exit(2); }, 9 * 60_000);
watchdog.unref?.();

const ev = (fn, arg) => page.evaluate(fn, arg);
const sleep = (ms) => page.waitForTimeout(ms);
async function waitFor(fn, arg, timeout = 15000, label = '') {
  try {
    await page.waitForFunction(fn, arg, { timeout, polling: 100 });
    return true;
  } catch {
    check('waitFor ' + label, false, 'timeout ' + timeout + 'ms');
    return false;
  }
}
async function entityScreen(id, dy = 0) {
  return ev(({ id, dy }) => {
    const g = window.__game; const w = g.world; const cam = g.renderer.camera.active;
    const v = cam.position.clone();
    v.set(w.transform.px[id], w.transform.py[id] + dy, w.transform.pz[id]);
    v.project(cam);
    return { x: (v.x * 0.5 + 0.5) * window.innerWidth, y: (-v.y * 0.5 + 0.5) * window.innerHeight };
  }, { id, dy });
}
async function worldScreen(x, z, y = 0) {
  return ev(({ x, z, y }) => {
    const g = window.__game; const cam = g.renderer.camera.active;
    const v = cam.position.clone();
    v.set(x, g.grid.heightAt(x, z) + y, z);
    v.project(cam);
    return { x: (v.x * 0.5 + 0.5) * window.innerWidth, y: (-v.y * 0.5 + 0.5) * window.innerHeight };
  }, { x, z, y });
}
async function clickTab(text) {
  await page.locator('.cmd-tab', { hasText: new RegExp('^' + text + '$') }).click();
  await sleep(80);
}
async function clickBtn(text) {
  const loc = page.locator('.cmd-btn', { hasText: new RegExp('^' + text.replace(/[()]/g, '\\$&')) });
  await loc.first().click();
  await sleep(150);
}
async function idsOfKind(kind, team = 1) {
  return ev(({ kind, team }) => {
    const w = window.__game.world; const out = [];
    for (let id = 0; id < 4096; id++) if (w.entities.isAlive(id) && w.unit.kind[id] === kind && w.unit.team[id] === team) out.push(id);
    return out;
  }, { kind, team });
}
/** 找一名在屏幕可见区域（避开 HUD）内的玩家工程兵并点击选中。 */
async function selectWorker() {
  for (let attempt = 0; attempt < 12; attempt++) {
    const workers = await idsOfKind(1, 1);
    for (const id of workers) {
      const st = await ev((id) => window.__game.world.unit.state[id], id);
      if (st === 5) continue; // 正在施工的跳过
      const p = await entityScreen(id, 0.9);
      if (p.x > 120 && p.x < 1040 && p.y > 130 && p.y < 620) {
        await page.mouse.click(p.x, p.y);
        await sleep(240);
        const ok = await ev((id) => window.__game.selection.state.ids.includes(id), id);
        if (ok) return id;
      }
    }
    await sleep(350);
  }
  return -1;
}
/** 在主基地周围找一块合法空地（屏幕可见、不与已有建筑重叠），返回世界坐标与屏幕坐标。 */
async function pickFreeSpot(defKind, side = 1) {
  return ev(({ defKind, side }) => {
    const g = window.__game; const w = g.world; const hq = w.playerHQ;
    const hx = w.transform.px[hq], hz = w.transform.pz[hq];
    const def = w.defByKind[defKind];
    const cands = [];
    for (let r = 10; r <= 46; r += 3) {
      for (let a = 0; a < 20; a++) {
        const ang = (a / 20) * Math.PI * 2 + (r % 6) * 0.17;
        cands.push([Math.cos(ang) * r, Math.sin(ang) * r]);
      }
    }
    const cam = g.renderer.camera.rtsCamera;
    for (const [ox, oz] of cands) {
      const x = hx + ox * side, z = hz + oz * side;
      if (!g.grid.canBuild(x, z, def.size.x / 2)) continue;
      let clash = false;
      for (let e = 0; e < 4096; e++) {
        if (!w.entities.isAlive(e)) continue;
        const k = w.unit.kind[e];
        if (!(k === 5 || k === 6 || k === 7 || (k >= 20 && k <= 45))) continue;
        const md = (def.size.x + w.transform.sx[e]) * 0.5 + 1.2;
        if ((w.transform.px[e] - x) ** 2 + (w.transform.pz[e] - z) ** 2 < md * md) { clash = true; break; }
      }
      if (clash) continue;
      const v = cam.position.clone(); v.set(x, g.grid.heightAt(x, z), z); v.project(cam);
      const sx = (v.x * 0.5 + 0.5) * window.innerWidth, sy = (-v.y * 0.5 + 0.5) * window.innerHeight;
      if (sx < 70 || sx > 1300 || sy < 110 || sy > 690) continue;
      return { x, z, sx, sy };
    }
    return null;
  }, { defKind, side });
}
/** 工程兵经命令卡建造某建筑/工事并等待完工。 */
async function buildThroughUI(tabLabel, btnLabel, kind, timeout) {
  const ws = await selectWorker();
  if (ws < 0) { check('选中工程兵(建造 ' + btnLabel + ')', false); return false; }
  try {
    await clickTab(tabLabel);
    await clickBtn(btnLabel);
  } catch (e) {
    const ui = await page.evaluate(() => ({
      tabs: [...document.querySelectorAll('.cmd-tab')].map((b) => `${b.textContent}${b.className.includes('active') ? '*' : ''}`),
      btns: [...document.querySelectorAll('.cmd-btn')].map((b) => `${b.textContent}${b.disabled ? '(x)' : ''}`),
      sel: [...window.__game.selection.state.ids], snapWorkers: null,
    }));
    check('点击「' + btnLabel + '」按钮', false, String((e && e.message) || e).slice(0, 120) + ' UI=' + JSON.stringify(ui));
    return false;
  }
  const buildKind = await ev(() => window.__game.commands_ui.buildKind);
  if (buildKind !== kind) { check('点击「' + btnLabel + '」进入放置模式', false, 'buildKind=' + buildKind); return false; }
  const spot = await pickFreeSpot(kind);
  if (!spot) { await page.keyboard.press('Escape'); await sleep(150); check('找到空地 ' + btnLabel, false); return false; }
  await page.mouse.click(spot.sx, spot.sy, { button: 'right' });
  await sleep(400);
  const ok = await waitFor((k) => {
    const w = window.__game.world;
    for (let id = 0; id < 4096; id++) if (w.entities.isAlive(id) && w.unit.kind[id] === k && w.unit.team[id] === 1 && w.construction.completed[id] === 1) return true;
    return false;
  }, kind, timeout, btnLabel + ' 完工');
  check('建造 ' + btnLabel + ' 完成', ok);
  return ok;
}
/** 左键点选生产建筑（中心点被工人等挡到时，依次尝试建筑占位范围内的几个点）。 */
async function selectBuilding(buildingKind) {
  const bId = (await idsOfKind(buildingKind, 1))[0] ?? -1;
  if (bId < 0) return -1;
  const p = await ev((id) => { const w = window.__game.world; return { x: w.transform.px[id], z: w.transform.pz[id], sx: w.transform.sx[id], sz: w.transform.sz[id] }; }, bId);
  const offs = [[0, 0], [0.32, 0], [-0.32, 0], [0, 0.32], [0, -0.32], [0.25, 0.25], [-0.25, -0.25]];
  for (const [ox, oz] of offs) {
    const scr = await worldScreen(p.x + ox * p.sx, p.z + oz * p.sz);
    await page.mouse.click(Math.min(1300, Math.max(70, scr.x)), Math.min(690, Math.max(110, scr.y)));
    await sleep(250);
    const sel = await ev((id) => window.__game.selection.state.ids.includes(id), bId);
    if (sel) return bId;
  }
  return -1;
}
/** 选中生产建筑并通过命令卡训练单位。 */
async function selectAndTrain(buildingKind, tabLabel, btnLabel, unitKind, timeout) {
  const bId = await selectBuilding(buildingKind);
  if (bId < 0) { check('选中生产建筑(' + btnLabel + ')', false); return false; }
  await clickTab(tabLabel);
  await clickBtn(btnLabel);
  const dbg = await ev((id) => {
    const w = window.__game.world; const p = w.production;
    return { q: Array.from(p.queue.slice(id * 8, id * 8 + 4)), len: p.queueLen[id], timer: p.timer[id], kind: w.unit.kind[id], done: w.construction.completed[id], supply: w.player.supply, crystal: Math.round(w.player.crystal), energy: Math.round(w.player.energy) };
  }, bId);
  console.log('TRAIN-DBG', btnLabel, JSON.stringify(dbg));
  const spawned = await waitFor((k) => {
    const w = window.__game.world;
    for (let id = 0; id < 4096; id++) if (w.entities.isAlive(id) && w.unit.kind[id] === k && w.unit.team[id] === 1) return true;
    return false;
  }, unitKind, timeout, btnLabel + ' 出队');
  check(btnLabel + ' 生产完成', spawned);
  return spawned;
}

// ============ 0. 开始游戏 ============
await runPhase('0 开始游戏', async () => {
  const t0 = Date.now();
  await page.getByText('开始游戏', { exact: true }).click();
  await page.locator('.loading-screen').waitFor({ state: 'detached', timeout: 60_000, polling: 50 });
  const tLoad = Date.now() - t0;
  const loadInfo = await ev(() => {
    const g = window.__game; const r = g.renderer; const m = r.models;
    return {
      loadStats: { ...r.loadStats },
      loaded: m.loaded.size, failed: [...m.failed],
      maps: { classes: m.classes.size, props: m.props.size, vehicles: m.vehicles.size, buildings: m.buildings.size, weapons: m.weapons.size, fx: m.fx.size },
      gl: (() => { try { const gl = r.renderer.getContext(); const ext = gl.getExtension('WEBGL_debug_renderer_info'); return ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : 'n/a'; } catch { return 'err'; } })(),
    };
  });
  console.log('LOADINFO', JSON.stringify(loadInfo));
  check('进入对局加载时间 < 15s', tLoad < 15000, `tLoad=${tLoad}ms core=${loadInfo.loadStats.coreMs}ms pbr=${loadInfo.loadStats.pbrMs}ms`);
  check('全部模型就绪且无失败', loadInfo.loaded === 75 && loadInfo.failed.length === 0, JSON.stringify(loadInfo.maps) + ' loaded=' + loadInfo.loaded);
  await sleep(1200);
  await page.screenshot({ path: resolve('build-temp', 'renders', 'play-01-start.png') });
  const startVisual = await ev(() => {
    const r = window.__game.renderer;
    return { animated: r.animated?.count ?? -1, props: r.props?.count ?? -1, buildings: r.buildings?.count ?? -1, fps: r.debug.stats.fps };
  });
  check('开局英雄/工程兵使用骨骼模型（无占位胶囊）', startVisual.animated >= 4, JSON.stringify(startVisual));
});

// ============ 1. RTS：点选 / 框选 / 右键采集 ============
await runPhase('1 选择与采集', async () => {
  const workerIds = await idsOfKind(1, 1);
  check('开局 5 个工程兵', workerIds.length === 5, 'n=' + workerIds.length);
  const w0 = await entityScreen(workerIds[0], 0.9);
  await page.mouse.click(w0.x, w0.y);
  await sleep(240);
  const sel1 = await ev(() => ({ ids: [...window.__game.selection.state.ids], kinds: window.__game.selection.state.ids.map((i) => window.__game.world.unit.kind[i]) }));
  check('左键点选工程兵', sel1.ids.length === 1 && sel1.kinds[0] === 1, JSON.stringify(sel1));

  const pts = [];
  for (const id of workerIds) pts.push(await entityScreen(id, 0.9));
  const minX = Math.min(...pts.map((p) => p.x)) - 45, maxX = Math.max(...pts.map((p) => p.x)) + 45;
  const minY = Math.min(...pts.map((p) => p.y)) - 45, maxY = Math.max(...pts.map((p) => p.y)) + 45;
  await page.mouse.move(Math.max(5, minX), Math.max(50, minY));
  await page.mouse.down();
  await page.mouse.move(Math.min(1050, maxX), Math.min(600, maxY), { steps: 10 });
  await page.mouse.up();
  await sleep(240);
  const selBox = await ev(() => window.__game.selection.state.ids.length);
  check('拖拽框选多个工程兵', selBox >= 3, 'selected=' + selBox);

  const crystalId = await ev(() => {
    const g = window.__game; const w = g.world; const hq = w.playerHQ;
    const hx = w.transform.px[hq], hz = w.transform.pz[hq];
    let best = -1, bd = Infinity;
    for (let id = 0; id < 4096; id++) {
      if (!w.entities.isAlive(id) || w.unit.kind[id] !== 8) continue;
      const d = (w.transform.px[id] - hx) ** 2 + (w.transform.pz[id] - hz) ** 2;
      if (d < bd) { bd = d; best = id; }
    }
    return best;
  });
  const cp = await ev((id) => { const w = window.__game.world; return { x: w.transform.px[id], z: w.transform.pz[id] }; }, crystalId);
  const cs = await worldScreen(cp.x, cp.z, 1.0);
  await page.mouse.click(Math.min(1040, Math.max(20, cs.x)), Math.min(600, Math.max(70, cs.y)), { button: 'right' });
  await sleep(500);
  const harvestState = await ev(() => {
    const w = window.__game.world; let harv = 0;
    for (let id = 0; id < 4096; id++) if (w.entities.isAlive(id) && w.unit.kind[id] === 1 && (w.unit.state[id] === 3 || w.unit.state[id] === 1)) harv++;
    return harv;
  });
  check('右键晶体矿 → 工人开始前往采集', harvestState >= 1, 'moving/harvesting=' + harvestState);
});

// ============ 2. 英雄越肩模式（Tab） ============
await runPhase('2 英雄模式', async () => {
  await page.keyboard.press('Tab');
  await sleep(1200);
  const heroState0 = await ev(() => {
    const g = window.__game; const w = g.world;
    const hid = g.hero.state.id;
    const c = g.renderer.camera;
    return {
      heroMode: g.input.heroModeActive, camHero: c.heroMode, activeIsHero: c.active === c.heroCamera,
      camPos: c.active.position.toArray().map((v) => Math.round(v)), hid,
      x: w.transform.px[hid], z: w.transform.pz[hid], ammo: w.hero.ammo[hid], maxAmmo: w.hero.maxAmmo[hid],
    };
  });
  check('Tab 进入英雄模式（相机切到越肩）', heroState0.heroMode && heroState0.camHero && heroState0.activeIsHero && heroState0.hid >= 0, JSON.stringify(heroState0));
  const nearHero = Math.hypot(heroState0.camPos[0] - heroState0.x, heroState0.camPos[2] - heroState0.z) < 12 && heroState0.camPos[1] < 12;
  check('英雄相机位于英雄身后低空', nearHero, JSON.stringify(heroState0.camPos));
  await page.screenshot({ path: resolve('build-temp', 'renders', 'play-02-hero.png') });

  await page.mouse.move(800, 450);
  await page.mouse.move(880, 460, { steps: 6 });
  await page.keyboard.down('KeyW');
  await sleep(900);
  await page.keyboard.up('KeyW');
  await sleep(200);
  const heroState1 = await ev(() => {
    const g = window.__game; const w = g.world; const hid = g.hero.state.id;
    return { x: w.transform.px[hid], z: w.transform.pz[hid], yaw: w.transform.yaw[hid] };
  });
  const moved = Math.hypot(heroState1.x - heroState0.x, heroState1.z - heroState0.z);
  check('英雄 WASD 移动', moved > 2, `moved=${moved.toFixed(2)}m`);

  await page.mouse.down();
  await sleep(600);
  await page.mouse.up();
  await sleep(160);
  const ammoAfterFire = await ev(() => { const g = window.__game; const hid = g.hero.state.id; return g.world.hero.ammo[hid]; });
  check('英雄左键射击消耗弹药', ammoAfterFire < heroState0.ammo, `ammo ${heroState0.ammo} -> ${ammoAfterFire}`);
  await page.keyboard.press('KeyR');
  await sleep(160);
  const reloading = await ev(() => { const g = window.__game; return g.world.hero.reloadTimer[g.hero.state.id]; });
  check('英雄 R 换弹开始', reloading > 0, 'reloadTimer=' + reloading.toFixed(2));
  await sleep(2200);
  const ammoReloaded = await ev(() => { const g = window.__game; return g.world.hero.ammo[g.hero.state.id]; });
  check('换弹完成弹匣补满', ammoReloaded === heroState0.maxAmmo, 'ammo=' + ammoReloaded);

  await page.keyboard.press('KeyG');
  await sleep(180);
  const projAfterG = await ev(() => {
    const w = window.__game.world; let n = 0;
    for (let id = 0; id < 4096; id++) if (w.entities.isAlive(id) && w.unit.kind[id] === 10) n++;
    return n;
  });
  check('G 投掷手雷生成投射物', projAfterG >= 1, 'projectiles=' + projAfterG);
  await sleep(900);
  const beforeSkills = await ev(() => {
    const g = window.__game; const hid = g.hero.state.id; const w = g.world;
    return { x: w.transform.px[hid], z: w.transform.pz[hid], q: w.hero.skillQ[hid], e: w.hero.skillE[hid] };
  });
  await page.keyboard.press('KeyQ');
  await sleep(140);
  await page.keyboard.press('KeyE');
  await sleep(140);
  await page.keyboard.press('KeyF');
  await sleep(260);
  const afterSkills = await ev(() => {
    const g = window.__game; const hid = g.hero.state.id; const w = g.world;
    return { x: w.transform.px[hid], z: w.transform.pz[hid], q: w.hero.skillQ[hid], e: w.hero.skillE[hid], fx: g.renderer.modelFx?.activeCount ?? -1 };
  });
  check('Q/E 技能进入冷却', afterSkills.q > 0 && afterSkills.e > 0, `q=${afterSkills.q.toFixed(1)} e=${afterSkills.e.toFixed(1)}`);
  check('F 冲刺位移', Math.hypot(afterSkills.x - beforeSkills.x, afterSkills.z - beforeSkills.z) > 2, 'd=' + Math.hypot(afterSkills.x - beforeSkills.x, afterSkills.z - beforeSkills.z).toFixed(1));
  check('模型特效实例激活（爆炸/冲击波/烟幕）', afterSkills.fx > 0, 'activeFx=' + afterSkills.fx);
  await page.screenshot({ path: resolve('build-temp', 'renders', 'play-03-hero-skill.png') });
  await page.keyboard.press('Tab');
  await sleep(800);
  const rtsBack = await ev(() => window.__game.input.heroModeActive === false && window.__game.renderer.camera.heroMode === false);
  check('Tab 返回 RTS 视角', rtsBack);
});

// 等工人把第一批晶体运回基地（采集闭环）
await runPhase('2b 晶体入库', async () => {
  const hauled = await waitFor(() => window.__game.world.player.crystal > 500, null, 30000, '晶体入库');
  check('工人采集并把晶体运回基地（晶体 > 500）', hauled);
});

// ============ 3. 主基地通过命令卡训练工程兵 + 取消生产退款 ============
await runPhase('3 生产与取消', async () => {
  const hqId = await ev(() => window.__game.world.playerHQ);
  const hqPos = await ev(() => { const w = window.__game.world; const h = w.playerHQ; return { x: w.transform.px[h], z: w.transform.pz[h] }; });
  const hqScr = await worldScreen(hqPos.x, hqPos.z);
  await page.mouse.click(hqScr.x, hqScr.y);
  await sleep(300);
  const hqSel = await ev((hq) => window.__game.selection.state.ids.includes(hq), hqId);
  check('点击主基地选中', hqSel);
  if (!hqSel) return;

  await clickTab('步兵');
  await clickBtn('工程兵');
  await sleep(250);
  const queue1 = await ev((hq) => window.__game.world.production.queueLen[hq], hqId);
  check('命令卡训练工程兵入队', queue1 === 1, 'queueLen=' + queue1);
  await clickBtn('工程兵');
  await clickBtn('工程兵');
  await sleep(250);
  const queue3 = await ev((hq) => window.__game.world.production.queueLen[hq], hqId);
  await clickTab('指令');
  const crystalBeforeCancel = await ev(() => window.__game.world.player.crystal);
  await clickBtn('取消生产');
  await sleep(250);
  const afterCancel = await ev((hq) => ({ len: window.__game.world.production.queueLen[hq], crystal: window.__game.world.player.crystal }), hqId);
  check('取消生产退款（队列 3→2，晶体 +50）', queue3 === 3 && afterCancel.len === 2 && afterCancel.crystal >= crystalBeforeCancel + 49, JSON.stringify({ queue3, before: crystalBeforeCancel, after: afterCancel }));
  const workerSpawned = await waitFor(() => {
    const w = window.__game.world; let n = 0;
    for (let id = 0; id < 4096; id++) if (w.entities.isAlive(id) && w.unit.kind[id] === 1 && w.unit.team[id] === 1) n++;
    return n >= 6;
  }, null, 12000, '工程兵出队');
  check('工程兵生产完成并出现在基地旁', workerSpawned, 'crystalAfter=' + (await ev(() => Math.floor(window.__game.world.player.crystal))));
});

// ============ 4. 工程兵建造兵营（真实点击放置 → 等完工） ============
await runPhase('4 建造兵营', async () => {
  const workerSel = await selectWorker();
  check('选中工程兵', workerSel >= 0);
  if (workerSel < 0) return;
  await clickTab('建筑');
  await clickBtn('兵营');
  const buildMode = await ev(() => window.__game.commands_ui.buildKind);
  check('点击「兵营」进入放置模式', buildMode === 6, 'buildKind=' + buildMode);
  const spotBarracks = await pickFreeSpot(6);
  if (!spotBarracks) { check('找到兵营空地', false); return; }
  await page.mouse.click(spotBarracks.sx, spotBarracks.sy, { button: 'right' });
  await sleep(500);
  const site = await ev(() => {
    const w = window.__game.world; const out = [];
    for (let id = 0; id < 4096; id++) if (w.entities.isAlive(id) && w.unit.kind[id] === 6 && w.unit.team[id] === 1) out.push({ id, done: w.construction.completed[id] });
    return out;
  });
  check('右键放置兵营工地', site.length === 1 && site[0].done === 0, JSON.stringify(site));
  const built = await waitFor(() => {
    const w = window.__game.world;
    for (let id = 0; id < 4096; id++) if (w.entities.isAlive(id) && w.unit.kind[id] === 6 && w.unit.team[id] === 1 && w.construction.completed[id] === 1) return true;
    return false;
  }, null, 50000, '兵营完工');
  check('兵营施工完成（工人走到工地 → 进度条走完）', built);
  await sleep(600);
  await page.screenshot({ path: resolve('build-temp', 'renders', 'play-04-barracks.png') });
});

// ============ 5. 兵营训练步兵 / 医疗兵 ============
await runPhase('5 兵营训练', async () => {
  await selectAndTrain(6, '步兵', '步兵', 2, 15000);
  const bId = await selectBuilding(6);
  if (bId >= 0) {
    // 保持兵营选中再训练第二个兵种
    await clickTab('步兵');
    await clickBtn('医疗兵');
    const spawned = await waitFor(() => {
      const w = window.__game.world;
      for (let id = 0; id < 4096; id++) if (w.entities.isAlive(id) && w.unit.kind[id] === 12 && w.unit.team[id] === 1) return true;
      return false;
    }, null, 16000, '医疗兵出队');
    check('医疗兵 生产完成', spawned);
  }
});

// ============ 6. 工事：铁丝网 ============
await runPhase('6 铁丝网', async () => {
  const ok = await buildThroughUI('工事', '铁丝网', 22, 25000);
  check('铁丝网建造完成', ok);
});

// ============ 7. 资源充足后建造 战车工厂 / 直升机坪 / 空袭信标 ============
await runPhase('7 建筑与信标', async () => {
  await ev(() => { const w = window.__game.world; w.player.crystal = 50000; w.player.energy = 50000; });
  await buildThroughUI('建筑', '战车工厂', 7, 55000);
  await buildThroughUI('建筑', '直升机坪', 29, 55000);
  // 空袭信标：完工 2s 后 3.2s 倒计时 → 空袭并自毁
  const ws = await selectWorker();
  if (ws < 0) { check('选中工程兵(空袭信标)', false); return; }
  await clickTab('工事');
  await clickBtn('空袭信标');
  const spot = await pickFreeSpot(45);
  if (!spot) { await page.keyboard.press('Escape'); await sleep(150); check('找到空袭信标空地', false); return; }
  await page.mouse.click(spot.sx, spot.sy, { button: 'right' });
  await sleep(400);
  const appeared = await waitFor((k) => {
    const w = window.__game.world;
    for (let id = 0; id < 4096; id++) if (w.entities.isAlive(id) && w.unit.kind[id] === k && w.unit.team[id] === 1) return true;
    return false;
  }, 45, 20000, '空袭信标完工');
  const gone = await waitFor((k) => {
    const w = window.__game.world;
    for (let id = 0; id < 4096; id++) if (w.entities.isAlive(id) && w.unit.kind[id] === k) return false;
    return true;
  }, 45, 20000, '空袭信标空袭后自毁');
  check('空袭信标：放置 → 空袭 → 自毁', appeared && gone);
});

// ============ 8. 战车工厂训练步兵战车、直升机坪训练武装直升机 ============
await runPhase('8 载具与直升机', async () => {
  await selectAndTrain(7, '载具', '步兵战车', 16, 25000);
  const heliOk = await selectAndTrain(29, '空军', '武装直升机', 30, 30000);
  if (heliOk) {
    await sleep(800);
    const heliAlt = await ev(() => {
      const w = window.__game.world;
      for (let id = 0; id < 4096; id++) if (w.entities.isAlive(id) && w.unit.kind[id] === 30 && w.unit.team[id] === 1) return w.transform.py[id];
      return -1;
    });
    check('武装直升机悬停在地形上方（py > 6）', heliAlt > 6, 'py=' + heliAlt);
  }
});

// ============ 9. 暂停菜单：保存 / 继续 / 读取 ============
await runPhase('9 暂停存读档', async () => {
  await page.keyboard.press('Escape');
  await sleep(400);
  const pausedVisible = await page.getByText('已暂停', { exact: true }).isVisible().catch(() => false);
  check('ESC 打开暂停菜单', pausedVisible);
  if (!pausedVisible) return;
  await page.locator('.menu-panel button', { hasText: /^保存$/ }).click();
  await sleep(600);
  const saved = await ev(async () => {
    const list = await window.api?.listSaves?.();
    return { paused: window.__game.time.paused, saves: list ?? null };
  });
  check('暂停菜单保存成功（autosave 写入）', saved.paused === true && (saved.saves === null || saved.saves.includes('autosave')), JSON.stringify(saved));
  await page.locator('.menu-panel button', { hasText: /^继续$/ }).click();
  await sleep(500);
  const resumed = await ev(() => !window.__game.time.paused);
  check('暂停菜单继续游戏', resumed);
  await page.keyboard.press('Escape');
  await sleep(400);
  await page.locator('.menu-panel button', { hasText: /^读取$/ }).click();
  await sleep(1200);
  const loaded = await ev(() => ({ paused: window.__game.time.paused, alive: window.__game.world.entities.countAlive, t: window.__game.time.simTime }));
  check('暂停菜单读取存档并恢复运行', loaded.paused === false && loaded.alive > 0, JSON.stringify(loaded));
});

// ============ 10. 批量生成全部剩余类型检查模型加载与渲染 ============
await runPhase('10 全类型渲染检查', async () => {
  const bulk = await ev(() => {
    const g = window.__game; const w = g.world; const hq = w.playerHQ;
    const hx = w.transform.px[hq], hz = w.transform.pz[hq];
    const all = [2, 3, 4, 12, 13, 14, 15, 16, 17, 18, 19, 30, 31, 32, 33, 34, 35, 36, 37, 38, 41,
      20, 21, 27, 28, 29, 23, 24, 25, 26, 39, 40, 42, 43, 44, 45];
    const spawned = [];
    all.forEach((k, i) => {
      const def = w.defByKind[k];
      if (!def) return;
      const x = hx + 16 + (i % 7) * 8;
      const z = hz - 26 + Math.floor(i / 7) * 9;
      if (Math.abs(x) > 122 || Math.abs(z) > 122) return;
      const id = w.createEntity();
      if (id < 0) return;
      w.transform.set(id, x, g.grid.heightAt(x, z), z, 0, def.size.x, def.size.y, def.size.z);
      w.unit.kind[id] = k; w.unit.team[id] = 1; w.unit.state[id] = 0; w.unit.target[id] = -1;
      w.health.set(id, def.hp, def.armorType);
      w.vision.radius[id] = def.vision;
      if (k === 4) { w.hero.maxShield[id] = 100; w.hero.shield[id] = 100; w.hero.maxAmmo[id] = 30; w.hero.ammo[id] = 30; }
      spawned.push(k);
    });
    g.renderer.fog.setEnabled(false);
    const cam = g.renderer.camera;
    cam.focusOn(hx + 34, hz - 10);
    cam.distance = 62;
    cam.pitch = (48 * Math.PI) / 180;
    cam.yaw = 0.2;
    return { spawned: spawned.length };
  });
  await sleep(3500);
  const finalRender = await ev(() => {
    const r = window.__game.renderer;
    return {
      buildings: r.buildings?.count ?? -1, vehicles: r.vehicles?.count ?? -1, animated: r.animated?.count ?? -1,
      fps: r.debug.stats.fps, fxActive: r.modelFx?.activeCount ?? -1,
      loaded: r.models?.loaded.size, failed: [...(r.models?.failed ?? [])],
    };
  });
  check('批量生成全部剩余类型（渲染器识别）', bulk.spawned >= 30 && finalRender.buildings >= 10 && finalRender.vehicles >= 8, JSON.stringify({ bulk, finalRender }));
  await page.screenshot({ path: resolve('build-temp', 'renders', 'play-05-all-kinds.png') });
});

// ============ 11. 实机战斗：投射物武器对敌方造成伤害（回归：healthSystem 曾同帧销毁投射物） ============
await runPhase('11 实机战斗回归', async () => {
  const setup = await ev(() => {
    const g = window.__game; const w = g.world; const hq = w.playerHQ;
    const hx = w.transform.px[hq], hz = w.transform.pz[hq];
    const tankDef = w.defByKind[32]; const solDef = w.defByKind[2];
    if (!tankDef || !solDef) return null;
    const spawn = (kind, team, x, z, def) => {
      const id = w.createEntity(); if (id < 0) return -1;
      w.transform.set(id, x, g.grid.heightAt(x, z), z, 0, def.size.x, def.size.y, def.size.z);
      w.unit.kind[id] = kind; w.unit.team[id] = team; w.unit.state[id] = 0; w.unit.target[id] = -1;
      w.health.set(id, def.hp, def.armorType);
      w.vision.radius[id] = def.vision;
      const c = w.combat;
      c.damage[id] = def.damage; c.range[id] = def.range; c.cooldown[id] = def.cooldown;
      c.attackType[id] = def.attackType; c.splash[id] = def.splash ?? 0; c.slow[id] = def.slow ?? 0;
      c.projectile[id] = def.projectile ? 1 : 0; c.speed[id] = def.projectileSpeed ?? 0; c.timer[id] = 0;
      return id;
    };
    const enemies = [];
    for (let i = 0; i < 4; i++) enemies.push(spawn(2, 2, hx + 40 + (i % 2) * 1.4, hz + 12 + Math.floor(i / 2) * 1.4, solDef));
    const tanks = [spawn(32, 1, hx + 28, hz + 12, tankDef), spawn(32, 1, hx + 28, hz + 15, tankDef)];
    g.renderer.fog.setEnabled(false);
    const cam = g.renderer.camera;
    cam.focusOn(hx + 34, hz + 11); cam.distance = 40; cam.pitch = (52 * Math.PI) / 180; cam.yaw = 0;
    return { tanks, enemies, hp: enemies.map((e) => w.health.hp[e]) };
  });
  check('布置战斗回归场景', !!setup && setup.tanks.every((t) => t >= 0) && setup.enemies.every((e) => e >= 0));
  if (!setup) return;
  await sleep(1200);
  await page.screenshot({ path: resolve('build-temp', 'renders', 'play-06-combat.png') });
  const afterHp = await ev((ids) => ids.map((e) => (window.__game.world.entities.isAlive(e) ? window.__game.world.health.hp[e] : 0)), setup.enemies);
  const damaged = afterHp.some((hp, i) => hp < setup.hp[i]);
  check('主战坦克（投射物武器）自动索敌并伤害敌方步兵', damaged, JSON.stringify({ before: setup.hp, after: afterHp }));
});

// 最终错误汇总
check('全程无页面错误', errors.length === 0, errors.slice(0, 6).join(' | '));
const failed = results.filter((r) => !r.ok);
console.log(`PLAY SUMMARY total=${results.length} passed=${results.length - failed.length} failed=${failed.length}`);
for (const f of failed) console.log('  FAILED: ' + f.name + (f.detail ? ' :: ' + f.detail : ''));
await app.close();
process.exit(failed.length ? 1 : 0);
