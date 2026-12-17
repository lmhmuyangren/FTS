// 单元测试：第三轮「剩余补充集资产接入 + 加载优化」——
// 数据/分类与生产规则、空军悬停飞行、直升机坪生产、被动产出、治疗光环、伪装网隐蔽、坦克壕沟、迫击炮远程火力、空袭信标、手雷、模型加载表。
import { describe, it, expect } from 'vitest';
import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { World, spawnEntity } from '../../src/renderer/game/core/World';
import { CommandBuffer, CommandType, NOOP_FX, type SimContext } from '../../src/renderer/game/systems/SimContext';
import { Grid } from '../../src/renderer/game/nav/Grid';
import { AStar, createPathResult } from '../../src/renderer/game/nav/AStar';
import { FlowField } from '../../src/renderer/game/nav/FlowField';
import { SpatialHash } from '../../src/renderer/game/nav/SpatialHash';
import { Config } from '../../src/renderer/game/core/Config';
import { EntityKind, Team, UnitState } from '../../src/renderer/game/core/Types';
import {
  canProduce, isAirKind, isCombatantKind, isFortificationKind, isStructureKind, producerKindFor, providesCover,
} from '../../src/renderer/game/core/Kinds';
import { commandSystem } from '../../src/renderer/game/systems/CommandSystem';
import { productionSystem } from '../../src/renderer/game/systems/ProductionSystem';
import { combatSystem } from '../../src/renderer/game/systems/CombatSystem';
import { healthSystem } from '../../src/renderer/game/systems/HealthSystem';
import { navigationSystem } from '../../src/renderer/game/systems/NavigationSystem';
import { movementSystem } from '../../src/renderer/game/systems/MovementSystem';
import { FortificationState, fortificationSystem } from '../../src/renderer/game/systems/FortificationSystem';
import { HeroController } from '../../src/renderer/game/input/HeroController';
import { InputManager } from '../../src/renderer/game/input/InputManager';
import { CameraRig } from '../../src/renderer/game/render/CameraRig';
import { loadData } from '../../src/renderer/game/data/DataLoader';
import {
  ALL_MODEL_KEYS, BACKGROUND_MODEL_KEYS, CORE_MODEL_KEYS, modelPathFor,
} from '../../src/renderer/game/render/ModelLoader';
import { PROP_IDS } from '../../src/renderer/game/render/PropLayout';
import type { MapDef } from '../../src/renderer/game/data/DataTypes';

function makeGrid(): Grid {
  const map: MapDef = {
    id: 't', name: 't', size: 256, seed: 1, heightScale: 0,
    playerStart: { x: -80, z: 80 }, enemyStart: { x: 80, z: -80 },
    crystalNodes: [], energyNodes: [], obstacles: [], lighting: { ambient: 1, sunIntensity: 1 },
  };
  const grid = new Grid();
  grid.build(map);
  return grid;
}

function makeCtx(world: World, grid = makeGrid()): SimContext {
  return {
    world, grid, astar: new AStar(grid), flow: new FlowField(grid), hash: new SpatialHash(),
    paths: Array.from({ length: Config.MAX_ENTITIES }, () => createPathResult()),
    commands: new CommandBuffer(), fx: NOOP_FX,
  };
}

function rebuildHash(ctx: SimContext): void {
  ctx.hash.clear();
  const t = ctx.world.transform;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (ctx.world.entities.isAlive(id)) ctx.hash.insert(id, t.px[id]!, t.pz[id]!);
  }
}

function loadedWorld(): World {
  const w = new World(7);
  loadData(w);
  return w;
}

function countKind(world: World, kind: EntityKind): number {
  let n = 0;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (world.entities.isAlive(id) && world.unit.kind[id] === kind) n++;
  }
  return n;
}

describe('第三轮补充集资产：数据与规则', () => {
  it('全部新增类型均有定义，分类与生产建筑正确', () => {
    const w = loadedWorld();
    const kinds = [
      EntityKind.FieldOutpost, EntityKind.Research, EntityKind.Helipad,
      EntityKind.AttackHeli, EntityKind.UtilityHeli, EntityKind.HeavyTank, EntityKind.Spaag, EntityKind.LaserAa,
      EntityKind.Pantsir, EntityKind.SupplyTruck, EntityKind.AmmoTruck, EntityKind.Excavator,
      EntityKind.MortarPit, EntityKind.AtgmPost, EntityKind.RpgSoldier,
      EntityKind.CamoNet, EntityKind.TankTrench, EntityKind.ConcreteBunker, EntityKind.AirstrikeBeacon,
    ];
    for (const k of kinds) expect(w.defByKind[k], `kind ${k}`).not.toBeNull();
    expect(w.factionDefs.length).toBeGreaterThan(0);
    expect(isAirKind(EntityKind.AttackHeli)).toBe(true);
    expect(isAirKind(EntityKind.Tank)).toBe(false);
    expect(isStructureKind(EntityKind.Research)).toBe(true);
    expect(isFortificationKind(EntityKind.MortarPit)).toBe(true);
    expect(isFortificationKind(EntityKind.Helipad)).toBe(false);
    expect(providesCover(EntityKind.ConcreteBunker)).toBe(true);
    expect(providesCover(EntityKind.CamoNet)).toBe(false);
    expect(providesCover(EntityKind.TankTrench)).toBe(false);
    expect(isCombatantKind(EntityKind.RpgSoldier)).toBe(true);
    expect(isCombatantKind(EntityKind.AttackHeli)).toBe(true);
    expect(isCombatantKind(EntityKind.SupplyTruck)).toBe(false);
    expect(isCombatantKind(EntityKind.UtilityHeli)).toBe(false);
    expect(producerKindFor(EntityKind.RpgSoldier)).toBe(EntityKind.Barracks);
    expect(producerKindFor(EntityKind.HeavyTank)).toBe(EntityKind.Factory);
    expect(producerKindFor(EntityKind.Pantsir)).toBe(EntityKind.Factory);
    expect(producerKindFor(EntityKind.AttackHeli)).toBe(EntityKind.Helipad);
    expect(canProduce(EntityKind.Helipad, EntityKind.UtilityHeli)).toBe(true);
    expect(canProduce(EntityKind.Factory, EntityKind.AttackHeli)).toBe(false);
  });

  it('模型加载表：core/background 互斥且全部路径指向存在的运行时文件', () => {
    const core = new Set(CORE_MODEL_KEYS);
    for (const k of CORE_MODEL_KEYS) expect(ALL_MODEL_KEYS).toContain(k);
    for (const k of BACKGROUND_MODEL_KEYS) {
      expect(ALL_MODEL_KEYS, k).toContain(k);
      expect(core.has(k), `${k} 不应同时出现在 core 与 background`).toBe(false);
    }
    for (const id of PROP_IDS) expect(ALL_MODEL_KEYS).toContain(`prop:${id}`);
    for (const key of ALL_MODEL_KEYS) {
      const p = modelPathFor(key);
      expect(p, `path for ${key}`).toBeTruthy();
      expect(existsSync(resolve('src/renderer/assets', p!.replace(/^assets\//, ''))), `缺少文件 ${p}`).toBe(true);
    }
    // 首屏（渲染暂停期间）加载全部运行时模型：第一帧起即全部就绪，不出现占位胶囊，也不在游玩中后台解码造成卡顿。
    expect(CORE_MODEL_KEYS).toEqual(expect.arrayContaining(['building:hq', 'building:barracks', 'building:factory', 'hero', 'worker', 'soldier']));
    for (const id of PROP_IDS) expect(core.has(`prop:${id}`)).toBe(true);
    for (const key of ALL_MODEL_KEYS) expect(core.has(key), `首屏应包含 ${key}`).toBe(true);
    expect(BACKGROUND_MODEL_KEYS).toHaveLength(0);
  });
});

describe('空军与直升机坪', () => {
  it('直升机直线飞行、越过地面阻挡并悬停在地形上方 AIR_ALTITUDE', () => {
    const w = loadedWorld();
    const ctx = makeCtx(w);
    const heli = spawnEntity(w, { kind: EntityKind.AttackHeli, team: Team.Player, x: 0, z: 0, def: w.defByKind[EntityKind.AttackHeli]! });
    ctx.grid.setDynamicCircle(10, 0, 3, 1); // 地面阻挡（直升机应无视）
    w.unit.hasMove[heli] = 1; w.unit.moveX[heli] = 20; w.unit.moveZ[heli] = 0; w.unit.state[heli] = UnitState.Moving;
    for (let t = 0; t < 120; t++) { navigationSystem(ctx); movementSystem(ctx); }
    // 停在落点 1.5 米判定圈内（约 18.6 m）。
    expect(Math.abs(w.transform.px[heli]! - 20)).toBeLessThan(1.6);
    expect(w.transform.px[heli]!).toBeGreaterThan(18);
    expect(Math.abs(w.transform.pz[heli]!)).toBeLessThan(0.5);
    expect(w.transform.py[heli]!).toBeGreaterThanOrEqual(Config.AIR_ALTITUDE - 0.2);
    expect(w.unit.state[heli]).toBe(UnitState.Idle);
    expect(ctx.paths[heli]!.length).toBe(0); // 空军不占用地面 A*
  });

  it('直升机坪可生产武装/通用直升机，其他建筑被拒绝', () => {
    const w = loadedWorld();
    const ctx = makeCtx(w);
    const helipad = spawnEntity(w, { kind: EntityKind.Helipad, team: Team.Player, x: 0, z: 0, def: w.defByKind[EntityKind.Helipad]! });
    const barracks = spawnEntity(w, { kind: EntityKind.Barracks, team: Team.Player, x: 20, z: 0, def: w.defByKind[EntityKind.Barracks]! });
    w.player.crystal = 2000; w.player.energy = 2000;
    ctx.commands.push(CommandType.Produce, [barracks], 0, 0, -1, EntityKind.AttackHeli);
    commandSystem(ctx);
    expect(w.production.queueLen[barracks]).toBe(0);
    ctx.commands.push(CommandType.Produce, [helipad], 0, 0, -1, EntityKind.UtilityHeli);
    commandSystem(ctx);
    expect(w.production.queueLen[helipad]).toBe(1);
    const def = w.defByKind[EntityKind.UtilityHeli]!;
    for (let t = 0; t < Math.ceil(def.buildTime / Config.FIXED_DT) + 5; t++) productionSystem(ctx);
    expect(countKind(w, EntityKind.UtilityHeli)).toBe(1);
  });
});

describe('设施被动产出与治疗光环', () => {
  it('研究所/补给卡车/弹药卡车/挖掘机按定义速率产出，未完工不产出', () => {
    const w = loadedWorld();
    const ctx = makeCtx(w);
    const state = new FortificationState();
    spawnEntity(w, { kind: EntityKind.Research, team: Team.Player, x: 0, z: 0, def: w.defByKind[EntityKind.Research]! });
    spawnEntity(w, { kind: EntityKind.SupplyTruck, team: Team.Player, x: 10, z: 0, def: w.defByKind[EntityKind.SupplyTruck]! });
    spawnEntity(w, { kind: EntityKind.AmmoTruck, team: Team.Player, x: 20, z: 0, def: w.defByKind[EntityKind.AmmoTruck]! });
    spawnEntity(w, { kind: EntityKind.Excavator, team: Team.Player, x: 30, z: 0, def: w.defByKind[EntityKind.Excavator]! });
    const c0 = w.player.crystal, e0 = w.player.energy;
    fortificationSystem(ctx, state, 1.0);
    // 晶体：补给卡车 1.5 + 挖掘机 3 = 4.5；能源：研究所 2.5 + 弹药卡车 1.5 = 4。
    expect(w.player.crystal).toBeCloseTo(c0 + 4.5, 4);
    expect(w.player.energy).toBeCloseTo(e0 + 4, 4);
    // 未完工研究所不产出。
    const site = spawnEntity(w, { kind: EntityKind.Research, team: Team.Player, x: 60, z: 0, def: w.defByKind[EntityKind.Research]! });
    w.construction.buildTime[site] = 10; w.construction.completed[site] = 0;
    const e1 = w.player.energy;
    fortificationSystem(ctx, state, 1.0);
    expect(w.player.energy - e1).toBeCloseTo(4, 4);
    // 敌方设施产出进敌方资源。
    spawnEntity(w, { kind: EntityKind.Excavator, team: Team.Enemy, x: 80, z: 0, def: w.defByKind[EntityKind.Excavator]! });
    const ec = w.enemy.crystal;
    fortificationSystem(ctx, state, 1.0);
    expect(w.enemy.crystal).toBeCloseTo(ec + 3, 4);
  });

  it('通用直升机与弹药卡车为范围内友军单位治疗，敌方与建筑不受影响', () => {
    const w = loadedWorld();
    const ctx = makeCtx(w);
    const state = new FortificationState();
    const soldierDef = w.defByKind[EntityKind.Soldier]!;
    // 通用直升机（heal 4, 半径 9）
    spawnEntity(w, { kind: EntityKind.UtilityHeli, team: Team.Player, x: 30, z: 0, def: w.defByKind[EntityKind.UtilityHeli]! });
    const hurt = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x: 33, z: 0, def: soldierDef });
    const enemy = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 30, z: 3, def: soldierDef });
    // 弹药卡车（heal 5, 半径 8）
    spawnEntity(w, { kind: EntityKind.AmmoTruck, team: Team.Player, x: -30, z: 0, def: w.defByKind[EntityKind.AmmoTruck]! });
    const hurt2 = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x: -27, z: 0, def: soldierDef });
    w.health.hp[hurt] = 40; w.health.hp[enemy] = 40; w.health.hp[hurt2] = 40;
    rebuildHash(ctx);
    fortificationSystem(ctx, state, 0.5);
    expect(w.health.hp[hurt]!).toBeCloseTo(42, 4);
    expect(w.health.hp[enemy]!).toBe(40);
    expect(w.health.hp[hurt2]!).toBeCloseTo(42.5, 4);
  });
});

describe('伪装网 / 坦克壕沟 / 远程武器阵地 / 空袭信标', () => {
  it('伪装网内的友军对远处敌人不可被自动索敌；未被隐蔽时会被索敌', () => {
    const ctx = makeCtx(loadedWorld());
    const w = ctx.world;
    const state = new FortificationState();
    ctx.fort = state;
    const sniperDef = { ...w.defByKind[EntityKind.Soldier]!, range: 14, cooldown: 999 };
    const net = spawnEntity(w, { kind: EntityKind.CamoNet, team: Team.Player, x: 0, z: 0, def: w.defByKind[EntityKind.CamoNet]! });
    const target = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x: 2, z: 0, def: w.defByKind[EntityKind.Soldier]! });
    const attacker = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: -11, z: 0, def: sniperDef });
    rebuildHash(ctx);
    fortificationSystem(ctx, state, Config.FIXED_DT);
    expect(state.camoNetCount).toBe(1);
    combatSystem(ctx);
    // 距离 13 > 有效射程 7（14 × 0.5）：找不到目标。
    expect(w.unit.target[attacker]).toBe(-1);
    // 摧毁伪装网后恢复为正常射程 14 → 索敌成功。
    w.destroyEntity(net);
    rebuildHash(ctx);
    fortificationSystem(ctx, state, Config.FIXED_DT);
    expect(state.camoNetCount).toBe(0);
    w.unit.target[attacker] = -1;
    combatSystem(ctx);
    expect(w.unit.target[attacker]).toBe(target);
  });

  it('自动索敌选择射程内最近的敌人（修复「哈希顺序第一个」）', () => {
    const ctx = makeCtx(loadedWorld());
    const w = ctx.world;
    const shooterDef = { ...w.defByKind[EntityKind.Soldier]!, range: 20, cooldown: 999 };
    const shooter = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x: 0, z: 0, def: shooterDef });
    spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 0, z: 12, def: w.defByKind[EntityKind.Soldier]! });
    const near = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 0, z: 6, def: w.defByKind[EntityKind.Soldier]! });
    rebuildHash(ctx);
    combatSystem(ctx);
    expect(w.unit.target[shooter]).toBe(near);
  });

  it('坦克壕沟减速范围内敌方地面载具（不减速步兵/空军/友军），铁丝网不减速载具', () => {
    const ctx = makeCtx(loadedWorld());
    const w = ctx.world;
    const state = new FortificationState();
    const soldierDef = w.defByKind[EntityKind.Soldier]!;
    const tankDef = w.defByKind[EntityKind.Tank]!;
    spawnEntity(w, { kind: EntityKind.TankTrench, team: Team.Player, x: 0, z: 0, def: w.defByKind[EntityKind.TankTrench]! });
    const enemyTank = spawnEntity(w, { kind: EntityKind.Tank, team: Team.Enemy, x: 2, z: 0, def: tankDef });
    const enemyInf = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 1, z: 0, def: soldierDef });
    const allyTank = spawnEntity(w, { kind: EntityKind.Tank, team: Team.Player, x: -2, z: 0, def: tankDef });
    const enemyHeli = spawnEntity(w, { kind: EntityKind.AttackHeli, team: Team.Enemy, x: 0, z: 2, def: w.defByKind[EntityKind.AttackHeli]! });
    spawnEntity(w, { kind: EntityKind.BarbedWire, team: Team.Player, x: 40, z: 0, def: w.defByKind[EntityKind.BarbedWire]! });
    const wireTank = spawnEntity(w, { kind: EntityKind.Tank, team: Team.Enemy, x: 41, z: 0, def: tankDef });
    rebuildHash(ctx);
    fortificationSystem(ctx, state, Config.FIXED_DT);
    expect(w.combat.slow[enemyTank]!).toBeGreaterThan(0);
    expect(w.combat.slow[enemyInf]!).toBe(0);
    expect(w.combat.slow[allyTank]!).toBe(0);
    expect(w.combat.slow[enemyHeli]!).toBe(0);
    expect(w.combat.slow[wireTank]!).toBe(0);
  });

  it('迫击炮阵地对 35 米外敌人自动开火（弹道投射物）', () => {
    const ctx = makeCtx(loadedWorld());
    const w = ctx.world;
    spawnEntity(w, { kind: EntityKind.MortarPit, team: Team.Player, x: 0, z: 0, def: w.defByKind[EntityKind.MortarPit]! });
    const enemy = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 35, z: 0, def: w.defByKind[EntityKind.Soldier]! });
    for (let t = 0; t < 150; t++) { rebuildHash(ctx); combatSystem(ctx); }
    expect(w.health.hp[enemy]!).toBeLessThan(w.health.maxHp[enemy]!);
  });

  it('空袭信标倒计时后对周围敌人实施 5 点空袭并销毁自身', () => {
    const ctx = makeCtx(loadedWorld());
    const w = ctx.world;
    const state = new FortificationState();
    const soldierDef = w.defByKind[EntityKind.Soldier]!;
    const beacon = spawnEntity(w, { kind: EntityKind.AirstrikeBeacon, team: Team.Player, x: 20, z: 20, def: w.defByKind[EntityKind.AirstrikeBeacon]! });
    const near = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 22, z: 20, def: soldierDef });
    const outer = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 28, z: 20, def: soldierDef });
    const far = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 20, z: 40, def: soldierDef });
    const ally = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x: 21, z: 20, def: soldierDef });
    rebuildHash(ctx);
    for (let t = 0; t < 20; t++) fortificationSystem(ctx, state, 0.1); // 2.0 s < 3.2 s 倒计时
    expect(w.entities.isAlive(beacon)).toBe(true);
    expect(w.health.hp[near]!).toBe(soldierDef.hp);
    for (let t = 0; t < 20; t++) { rebuildHash(ctx); fortificationSystem(ctx, state, 0.1); }
    expect(w.entities.isAlive(beacon)).toBe(false);
    // 爆炸 90 × 轻甲 0.8 = 72 直击（中心 1.0 倍）；外圈 0.7 倍 = 50.4。
    expect(w.health.hp[near]!).toBeCloseTo(soldierDef.hp - 72, 3);
    expect(w.health.hp[outer]!).toBeCloseTo(soldierDef.hp - 50.4, 3);
    expect(w.health.hp[far]!).toBe(soldierDef.hp);
    expect(w.health.hp[ally]!).toBe(soldierDef.hp);
  });
});

describe('英雄手雷（G）', () => {
  it('按 G 生成投射物，约 0.7 秒后在落点爆炸并造成爆炸溅射伤害', () => {
    const ctx = makeCtx(loadedWorld());
    const w = ctx.world;
    const heroDef = w.defByKind[EntityKind.Hero]!;
    const soldierDef = w.defByKind[EntityKind.Soldier]!;
    const heroId = spawnEntity(w, { kind: EntityKind.Hero, team: Team.Player, x: 0, z: 0, def: heroDef });
    const enemy = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 0, z: 15, def: soldierDef });
    const near = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 3, z: 15, def: soldierDef });
    w.heroControlled = true; // 越肩模式下由 HeroController 负责射击，CombatSystem 不再让英雄自动开火
    const controller = new HeroController();
    controller.syncHero(w);
    const input = new InputManager();
    const rig = new CameraRig(16 / 9);
    input.justPressed.add('KeyG');
    controller.update(w, input, rig, Config.FIXED_DT, NOOP_FX);
    expect(countKind(w, EntityKind.Projectile)).toBe(1);
    // 完整 tick 顺序里 healthSystem 在 combatSystem 之后运行：投射物没有生命值槽，不能被它当作 hp<=0 销毁。
    for (let t = 0; t < 30; t++) { rebuildHash(ctx); combatSystem(ctx); healthSystem(ctx); }
    // 55 爆炸 × 轻甲 0.8 = 44 直击；溅射 0.5 倍 = 22。
    expect(w.health.hp[enemy]!).toBeCloseTo(soldierDef.hp - 44, 3);
    expect(w.health.hp[near]!).toBeCloseTo(soldierDef.hp - 22, 3);
    expect(w.health.hp[heroId]!).toBe(heroDef.hp);
    expect(countKind(w, EntityKind.Projectile)).toBe(0);
  });

  it('坦克炮弹投射物在 healthSystem 之后仍能飞行并命中敌人', () => {
    const ctx = makeCtx(loadedWorld());
    const w = ctx.world;
    const tankDef = w.defByKind[EntityKind.Tank]!;
    const soldierDef = w.defByKind[EntityKind.Soldier]!;
    const tank = spawnEntity(w, { kind: EntityKind.Tank, team: Team.Player, x: 0, z: 0, def: tankDef });
    const enemy = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 0, z: 9, def: soldierDef });
    w.unit.target[tank] = enemy;
    const hp0 = w.health.hp[enemy]!;
    for (let t = 0; t < 90; t++) {
      rebuildHash(ctx);
      combatSystem(ctx);
      healthSystem(ctx);
    }
    expect(w.health.hp[enemy]!).toBeLessThan(hp0);
  });
});
