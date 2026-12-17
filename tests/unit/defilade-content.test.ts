// 单元测试：Defilade 资产补充集接入 —— 数据定义与生产规则、取消生产/退款、工事行为（墙/雷/铁丝网/医疗）、
// 新的兵种职业生产、英雄 3D 俯仰瞄准、第二张地图。
import { describe, it, expect } from 'vitest';
import { World, spawnEntity, spawnResource } from '../../src/renderer/game/core/World';
import { CommandBuffer, CommandType, NOOP_FX, type SimContext } from '../../src/renderer/game/systems/SimContext';
import { Grid } from '../../src/renderer/game/nav/Grid';
import { AStar, createPathResult } from '../../src/renderer/game/nav/AStar';
import { FlowField } from '../../src/renderer/game/nav/FlowField';
import { SpatialHash } from '../../src/renderer/game/nav/SpatialHash';
import { Config } from '../../src/renderer/game/core/Config';
import { EntityKind, Team, ResourceKind } from '../../src/renderer/game/core/Types';
import {
  canProduce, producerKindFor, isStructureKind, isFortificationKind, isCombatantKind, isResourceKind,
} from '../../src/renderer/game/core/Kinds';
import { commandSystem } from '../../src/renderer/game/systems/CommandSystem';
import { combatSystem } from '../../src/renderer/game/systems/CombatSystem';
import { FortificationState, fortificationSystem } from '../../src/renderer/game/systems/FortificationSystem';
import { HeroController } from '../../src/renderer/game/input/HeroController';
import { InputManager } from '../../src/renderer/game/input/InputManager';
import { CameraRig } from '../../src/renderer/game/render/CameraRig';
import { loadData, MAP_IDS } from '../../src/renderer/game/data/DataLoader';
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

describe('Defilade 补充集数据与生产规则', () => {
  it('全部新增实体类型都有定义，分类与生产建筑正确', () => {
    const w = loadedWorld();
    const newKinds = [
      EntityKind.Medic, EntityKind.Recon, EntityKind.Gunner, EntityKind.Sniper,
      EntityKind.Ifv, EntityKind.Apc, EntityKind.Howitzer, EntityKind.Mlrs,
      EntityKind.Outpost, EntityKind.MedicalTent,
      EntityKind.BarbedWire, EntityKind.Landmine, EntityKind.MgNest, EntityKind.Bunker, EntityKind.ConcreteWall,
    ];
    for (const k of newKinds) expect(w.defByKind[k], `kind ${k}`).not.toBeNull();
    expect(w.speedByKind[EntityKind.ConcreteWall]).toBe(0);
    expect(w.speedByKind[EntityKind.Medic]).toBeGreaterThan(0);
    expect(isStructureKind(EntityKind.Outpost)).toBe(true);
    expect(isFortificationKind(EntityKind.MgNest)).toBe(true);
    expect(isFortificationKind(EntityKind.Outpost)).toBe(false);
    expect(isResourceKind(EntityKind.Crystal)).toBe(true);
    expect(isCombatantKind(EntityKind.Medic)).toBe(true);
    expect(isCombatantKind(EntityKind.Worker)).toBe(false);
    expect(isCombatantKind(EntityKind.HQ)).toBe(false);
    expect(producerKindFor(EntityKind.Medic)).toBe(EntityKind.Barracks);
    expect(producerKindFor(EntityKind.Mlrs)).toBe(EntityKind.Factory);
    expect(canProduce(EntityKind.Barracks, EntityKind.Soldier)).toBe(true);
    expect(canProduce(EntityKind.Barracks, EntityKind.Tank)).toBe(false);
    expect(canProduce(EntityKind.Factory, EntityKind.Howitzer)).toBe(true);
    expect(canProduce(EntityKind.HQ, EntityKind.Worker)).toBe(true);
  });

  it('地图注册表包含两张地图，第二张地图可按 ID 加载', () => {
    expect(MAP_IDS).toContain('arena01');
    expect(MAP_IDS).toContain('arena02');
    const w = new World();
    const map = loadData(w, 'arena02');
    expect(map.id).toBe('arena02');
    expect(map.seed).not.toBe(loadData(new World()).seed);
    expect(w.mapId).toBe('arena02');
  });

  it('兵营可训练新职业兵种，工厂不能生产步兵', () => {
    const w = loadedWorld();
    const c = makeCtx(w);
    const barracksDef = w.defByKind[EntityKind.Barracks]!;
    const barracks = spawnEntity(w, { kind: EntityKind.Barracks, team: Team.Player, x: 0, z: 0, def: barracksDef });
    w.player.crystal = 1000; w.player.energy = 500;
    c.commands.push(CommandType.Produce, [barracks], 0, 0, -1, EntityKind.Sniper);
    commandSystem(c);
    expect(w.production.queueLen[barracks]).toBe(1);
    expect(w.production.queue[barracks * 8]).toBe(EntityKind.Sniper);
    const crystalAfterSniper = w.player.crystal;
    expect(crystalAfterSniper).toBe(1000 - w.defByKind[EntityKind.Sniper]!.costCrystal);
    // 兵营不能生产坦克
    c.commands.push(CommandType.Produce, [barracks], 0, 0, -1, EntityKind.Tank);
    commandSystem(c);
    expect(w.production.queueLen[barracks]).toBe(1);
    expect(w.player.crystal).toBe(crystalAfterSniper);
  });
});

describe('生产队列取消与退款', () => {
  function setup(): { w: World; c: SimContext; barracks: number } {
    const w = loadedWorld();
    const c = makeCtx(w);
    const barracks = spawnEntity(w, { kind: EntityKind.Barracks, team: Team.Player, x: 0, z: 0, def: w.defByKind[EntityKind.Barracks]! });
    w.player.crystal = 1000; w.player.energy = 500;
    return { w, c, barracks };
  }
  const soldierCost = () => loadedWorld().defByKind[EntityKind.Soldier]!.costCrystal;

  it('取消队尾一项并全额退款；队列清空时重置进度计时', () => {
    const { w, c, barracks } = setup();
    c.commands.push(CommandType.Produce, [barracks], 0, 0, -1, EntityKind.Soldier);
    commandSystem(c);
    w.production.timer[barracks] = 3.5;
    const afterOne = w.player.crystal;
    expect(afterOne).toBe(1000 - soldierCost());
    c.commands.push(CommandType.CancelProduction, [barracks]);
    commandSystem(c);
    expect(w.production.queueLen[barracks]).toBe(0);
    expect(w.production.queue[barracks * 8]).toBe(-1);
    expect(w.production.timer[barracks]).toBe(0);
    expect(w.player.crystal).toBe(1000);
  });

  it('队列有多项时只取消最后一项，队首计时保留', () => {
    const { w, c, barracks } = setup();
    c.commands.push(CommandType.Produce, [barracks], 0, 0, -1, EntityKind.Soldier);
    c.commands.push(CommandType.Produce, [barracks], 0, 0, -1, EntityKind.Medic);
    commandSystem(c);
    w.production.timer[barracks] = 2;
    const medicCost = w.defByKind[EntityKind.Medic]!.costCrystal;
    expect(w.production.queueLen[barracks]).toBe(2);
    c.commands.push(CommandType.CancelProduction, [barracks]);
    commandSystem(c);
    expect(w.production.queueLen[barracks]).toBe(1);
    expect(w.production.queue[barracks * 8]).toBe(EntityKind.Soldier);
    expect(w.production.timer[barracks]).toBe(2);
    expect(w.player.crystal).toBe(1000 - soldierCost() + medicCost - medicCost);
  });

  it('带队列的生产建筑被摧毁时返还队列内已付费用', () => {
    const { w, c, barracks } = setup();
    c.commands.push(CommandType.Produce, [barracks], 0, 0, -1, EntityKind.Soldier);
    c.commands.push(CommandType.Produce, [barracks], 0, 0, -1, EntityKind.Soldier);
    commandSystem(c);
    expect(w.player.crystal).toBe(1000 - soldierCost() * 2);
    w.destroyEntity(barracks);
    expect(w.player.crystal).toBe(1000);
  });
});

describe('工事与战地医疗系统', () => {
  it('混凝土墙完工后阻挡导航网格，摧毁后解除', () => {
    const w = loadedWorld();
    const c = makeCtx(w);
    const state = new FortificationState();
    const wall = spawnEntity(w, { kind: EntityKind.ConcreteWall, team: Team.Player, x: 20, z: 20, def: w.defByKind[EntityKind.ConcreteWall]! });
    const cx = c.grid.worldToCellX(20), cz = c.grid.worldToCellZ(20);
    expect(c.grid.isBlocked(cx, cz)).toBe(false);
    fortificationSystem(c, state, Config.FIXED_DT);
    expect(state.walls.has(wall)).toBe(true);
    expect(c.grid.isBlocked(cx, cz)).toBe(true);
    w.destroyEntity(wall);
    fortificationSystem(c, state, Config.FIXED_DT);
    expect(state.walls.has(wall)).toBe(false);
    expect(c.grid.isBlocked(cx, cz)).toBe(false);
  });

  it('在建的混凝土墙不阻挡，完工后才写入', () => {
    const w = loadedWorld();
    const c = makeCtx(w);
    const state = new FortificationState();
    const wall = spawnEntity(w, { kind: EntityKind.ConcreteWall, team: Team.Player, x: 30, z: 30, def: w.defByKind[EntityKind.ConcreteWall]! });
    w.construction.buildTime[wall] = 5;
    w.construction.completed[wall] = 0;
    fortificationSystem(c, state, Config.FIXED_DT);
    expect(c.grid.isBlocked(c.grid.worldToCellX(30), c.grid.worldToCellZ(30))).toBe(false);
    w.construction.completed[wall] = 1;
    fortificationSystem(c, state, Config.FIXED_DT);
    expect(c.grid.isBlocked(c.grid.worldToCellX(30), c.grid.worldToCellZ(30))).toBe(true);
  });

  it('地雷在敌人靠近时引爆：直击重伤、溅射减半、不伤友军、自身销毁', () => {
    const w = loadedWorld();
    const c = makeCtx(w);
    const state = new FortificationState();
    const soldier = w.defByKind[EntityKind.Soldier]!;
    spawnEntity(w, { kind: EntityKind.Landmine, team: Team.Player, x: 0, z: 0, def: w.defByKind[EntityKind.Landmine]! });
    const direct = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 1.5, z: 0, def: soldier });
    const splash = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 0, z: 3.8, def: soldier });
    const ally = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x: -1, z: 0, def: soldier });
    const far = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 20, z: 0, def: soldier });
    rebuildHash(c);
    fortificationSystem(c, state, Config.FIXED_DT);
    // 爆炸 120 对轻甲 0.8 倍 = 96 直击；溅射 0.5 倍 = 48。
    expect(w.health.hp[direct]!).toBeCloseTo(soldier.hp - 96, 3);
    expect(w.health.hp[splash]!).toBeCloseTo(soldier.hp - 48, 3);
    expect(w.health.hp[ally]!).toBe(soldier.hp);
    expect(w.health.hp[far]!).toBe(soldier.hp);
    // 地雷已销毁（唯一被销毁的实体）。
    expect(w.entities.countAlive).toBe(4);
  });

  it('铁丝网只减速范围内的敌方步兵', () => {
    const w = loadedWorld();
    const c = makeCtx(w);
    const state = new FortificationState();
    const soldier = w.defByKind[EntityKind.Soldier]!;
    spawnEntity(w, { kind: EntityKind.BarbedWire, team: Team.Player, x: 0, z: 0, def: w.defByKind[EntityKind.BarbedWire]! });
    const near = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 2, z: 0, def: soldier });
    const ally = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x: 1, z: 0, def: soldier });
    const far = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 6, z: 0, def: soldier });
    rebuildHash(c);
    fortificationSystem(c, state, Config.FIXED_DT);
    expect(w.combat.slow[near]!).toBeGreaterThan(0);
    expect(w.combat.slow[ally]!).toBe(0);
    expect(w.combat.slow[far]!).toBe(0);
  });

  it('医疗帐篷治疗范围内友军步兵，医疗兵随身治疗附近友军', () => {
    const w = loadedWorld();
    const c = makeCtx(w);
    const state = new FortificationState();
    const soldier = w.defByKind[EntityKind.Soldier]!;
    spawnEntity(w, { kind: EntityKind.MedicalTent, team: Team.Player, x: 0, z: 0, def: w.defByKind[EntityKind.MedicalTent]! });
    const hurt = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x: 3, z: 0, def: soldier });
    const enemyHurt = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 0, z: 3, def: soldier });
    const medic = spawnEntity(w, { kind: EntityKind.Medic, team: Team.Player, x: 30, z: 0, def: w.defByKind[EntityKind.Medic]! });
    const patient = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x: 32, z: 0, def: soldier });
    w.health.hp[hurt] = 40; w.health.hp[enemyHurt] = 40; w.health.hp[patient] = 40;
    rebuildHash(c);
    fortificationSystem(c, state, 0.5);
    // 帐篷 6 hp/s * 0.5s = 3；医疗兵 2 hp/s * 0.5s = 1。
    expect(w.health.hp[hurt]!).toBeCloseTo(43, 4);
    expect(w.health.hp[enemyHurt]!).toBe(40);
    expect(w.health.hp[patient]!).toBeCloseTo(41, 4);
    expect(w.health.hp[medic]!).toBe(w.defByKind[EntityKind.Medic]!.hp);
    // 满血不溢出
    w.health.hp[hurt] = soldier.hp - 1;
    fortificationSystem(c, state, 1);
    expect(w.health.hp[hurt]!).toBe(soldier.hp);
  });

  it('前哨基地完工后自动向射程内敌人开火', () => {
    const w = loadedWorld();
    const c = makeCtx(w);
    const outpost = spawnEntity(w, { kind: EntityKind.Outpost, team: Team.Player, x: 0, z: 0, def: w.defByKind[EntityKind.Outpost]! });
    const enemy = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 0, z: 10, def: w.defByKind[EntityKind.Soldier]! });
    expect(w.combat.range[outpost]!).toBeGreaterThan(10);
    for (let t = 0; t < 60; t++) {
      rebuildHash(c);
      combatSystem(c);
    }
    expect(w.health.hp[enemy]!).toBeLessThan(w.health.maxHp[enemy]!);
  });

  it('资源点不会被工事/战斗系统误伤', () => {
    const w = loadedWorld();
    const c = makeCtx(w);
    const res = spawnResource(w, ResourceKind.Crystal, 1, 0, 500);
    w.health.set(res, 1, 0);
    spawnEntity(w, { kind: EntityKind.Landmine, team: Team.Player, x: 0, z: 0, def: w.defByKind[EntityKind.Landmine]! });
    rebuildHash(c);
    fortificationSystem(c, new FortificationState(), Config.FIXED_DT);
    expect(w.resource.amount[res]).toBe(500);
  });
});

describe('英雄 3D 俯仰瞄准', () => {
  function setup(): { w: World; heroId: number; enemyId: number; hero: HeroController; input: InputManager; rig: CameraRig } {
    const w = loadedWorld();
    const heroId = spawnEntity(w, { kind: EntityKind.Hero, team: Team.Player, x: 0, z: 0, def: w.defByKind[EntityKind.Hero]! });
    const enemyId = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 0, z: 8, def: w.defByKind[EntityKind.Soldier]! });
    const hero = new HeroController();
    hero.syncHero(w);
    return { w, heroId, enemyId, hero, input: new InputManager(), rig: new CameraRig(16 / 9) };
  }

  it('水平瞄准命中正前方敌人', () => {
    const { w, enemyId, hero, input, rig } = setup();
    input.leftDown = true;
    rig.heroPitch = 0;
    hero.update(w, input, rig, Config.FIXED_DT, NOOP_FX);
    expect(w.health.hp[enemyId]!).toBeLessThan(w.health.maxHp[enemyId]!);
  });

  it('俯角过大时射线越过 8 米外地面敌人（只耗弹药不造成伤害）', () => {
    const { w, heroId, enemyId, hero, input, rig } = setup();
    input.leftDown = true;
    rig.heroPitch = -0.45; // 向下看约 26°：在 8 m 处落点低于地面敌人
    hero.update(w, input, rig, Config.FIXED_DT, NOOP_FX);
    expect(w.hero.ammo[heroId]).toBe(w.defByKind[EntityKind.Hero]!.ammo! - 1);
    expect(w.health.hp[enemyId]!).toBe(w.health.maxHp[enemyId]!);
  });
});
