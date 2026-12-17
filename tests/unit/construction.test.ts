// 单元测试：建造流程与生产门控（未完工建筑不得生产、资源在完工时结算）。
import { describe, it, expect } from 'vitest';
import { World, spawnEntity } from '../../src/renderer/game/core/World';
import { CommandBuffer, CommandType, NOOP_FX, type SimContext } from '../../src/renderer/game/systems/SimContext';
import { Grid } from '../../src/renderer/game/nav/Grid';
import { AStar, createPathResult } from '../../src/renderer/game/nav/AStar';
import { FlowField } from '../../src/renderer/game/nav/FlowField';
import { SpatialHash } from '../../src/renderer/game/nav/SpatialHash';
import { Config } from '../../src/renderer/game/core/Config';
import { EntityKind, Team, UnitState } from '../../src/renderer/game/core/Types';
import { commandSystem } from '../../src/renderer/game/systems/CommandSystem';
import { constructionSystem } from '../../src/renderer/game/systems/ConstructionSystem';
import { productionSystem } from '../../src/renderer/game/systems/ProductionSystem';
import type { MapDef, UnitDef } from '../../src/renderer/game/data/DataTypes';

const map: MapDef = {
  id: 't', name: 't', size: 256, seed: 1, heightScale: 0,
  playerStart: { x: -80, z: 80 }, enemyStart: { x: 80, z: -80 },
  crystalNodes: [], energyNodes: [], obstacles: [], lighting: { ambient: 1, sunIntensity: 1 },
};

function unitDef(kind: EntityKind, overrides: Partial<UnitDef> = {}): UnitDef {
  return {
    id: `u${kind}`, name: `u${kind}`, kind, hp: 100, armorType: 1,
    damage: 10, range: 10, cooldown: 1, attackType: 1, splash: 0, slow: 0,
    projectile: false, projectileSpeed: 0, vision: 10, speed: 5,
    size: { x: 1, y: 1, z: 1 }, costCrystal: 10, costEnergy: 0, supply: 1,
    buildTime: 5, color: 0, ...overrides,
  };
}

const workerDef = unitDef(EntityKind.Worker);
const soldierDef = unitDef(EntityKind.Soldier, { buildTime: 1, costCrystal: 50 });
const barracksDef = unitDef(EntityKind.Barracks, { size: { x: 4, y: 3, z: 4 }, buildTime: 2, costCrystal: 100 });

function makeCtx(world: World): SimContext {
  const grid = new Grid(); grid.build(map);
  return {
    world, grid, astar: new AStar(grid), flow: new FlowField(grid), hash: new SpatialHash(),
    paths: Array.from({ length: Config.MAX_ENTITIES }, () => createPathResult()),
    commands: new CommandBuffer(), fx: NOOP_FX,
  };
}

function registerDefs(world: World): void {
  world.unitDefs = [workerDef, soldierDef, barracksDef];
  world.buildingDefs = [barracksDef];
  world.defByKind.fill(null);
  world.defByKind[workerDef.kind] = workerDef;
  world.defByKind[soldierDef.kind] = soldierDef;
  world.defByKind[barracksDef.kind] = barracksDef;
  world.speedByKind[workerDef.kind] = workerDef.speed;
  world.speedByKind[soldierDef.kind] = soldierDef.speed;
}

describe('建造系统', () => {
  it('工人放置工地并推进到完工，完成后恢复 Idle', () => {
    const w = new World(1);
    registerDefs(w);
    const c = makeCtx(w);
    const worker = spawnEntity(w, { kind: EntityKind.Worker, team: Team.Player, x: 0, z: 0, def: workerDef });
    w.player.crystal = 500;
    c.commands.push(CommandType.Build, [worker], 3, 0, -1, EntityKind.Barracks);
    commandSystem(c);

    let site = -1;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (w.entities.isAlive(id) && w.unit.kind[id] === EntityKind.Barracks) site = id;
    }
    expect(site).toBeGreaterThanOrEqual(0);
    expect(w.construction.completed[site]).toBe(0);
    expect(w.player.crystal).toBe(400);
    // 工人在 5 格施工半径内，直接开始推进。
    expect(w.unit.state[worker]).toBe(UnitState.Constructing);

    const ticks = Math.ceil(barracksDef.buildTime / Config.FIXED_DT) + 2;
    for (let i = 0; i < ticks; i++) constructionSystem(c);
    expect(w.construction.completed[site]).toBe(1);
    expect(w.unit.state[worker]).toBe(UnitState.Idle);
    expect(w.unit.hasMove[worker]).toBe(0);
    expect(w.health.hp[site]).toBe(barracksDef.hp);
  });

  it('工人距离工地较远时先进入 Moving，抵达后恢复 Constructing', () => {
    const w = new World(1);
    registerDefs(w);
    const c = makeCtx(w);
    const worker = spawnEntity(w, { kind: EntityKind.Worker, team: Team.Player, x: -20, z: 0, def: workerDef });
    const site = spawnEntity(w, { kind: EntityKind.Barracks, team: Team.Player, x: 50, z: 0, def: barracksDef });
    w.construction.buildKind[site] = EntityKind.Barracks;
    w.construction.buildTime[site] = 1;
    w.construction.builder[site] = worker;
    w.construction.completed[site] = 0;

    constructionSystem(c);
    expect(w.unit.state[worker]).toBe(UnitState.Moving);
    expect(w.unit.hasMove[worker]).toBe(1);

    // 把工人直接放到工地旁，模拟 MovementSystem 抵达。
    w.transform.px[worker] = 48; w.transform.pz[worker] = 0;
    constructionSystem(c);
    expect(w.unit.state[worker]).toBe(UnitState.Constructing);
    expect(w.unit.hasMove[worker]).toBe(0);
  });
});

describe('生产系统门控', () => {
  function setup(): { w: World; c: SimContext; barracks: number } {
    const w = new World(1);
    registerDefs(w);
    const c = makeCtx(w);
    const barracks = spawnEntity(w, { kind: EntityKind.Barracks, team: Team.Player, x: 0, z: 0, def: barracksDef });
    // 模拟在建：buildTime>0 且 completed=0。
    w.construction.buildTime[barracks] = 2;
    w.construction.completed[barracks] = 0;
    w.construction.builder[barracks] = -1;
    w.player.crystal = 500;
    return { w, c, barracks };
  }

  function finishBarracks(w: World, barracks: number): void {
    w.construction.completed[barracks] = 1;
    w.construction.buildTime[barracks] = 0;
  }

  it('未完工建筑拒绝入队', () => {
    const { w, c, barracks } = setup();
    c.commands.push(CommandType.Produce, [barracks], 0, 0, -1, EntityKind.Soldier);
    commandSystem(c);
    expect(w.production.queueLen[barracks]).toBe(0);
    expect(w.player.crystal).toBe(500);
    for (let i = 0; i < 120; i++) productionSystem(c);
    expect(w.entities.countAlive).toBe(1);
  });

  it('完工后入队即扣费，出兵时不再重复扣费', () => {
    const { w, c, barracks } = setup();
    finishBarracks(w, barracks);
    c.commands.push(CommandType.Produce, [barracks], 0, 0, -1, EntityKind.Soldier);
    commandSystem(c);
    // 入队时扣除 50 晶体。
    expect(w.production.queueLen[barracks]).toBe(1);
    expect(w.player.crystal).toBe(450);
    const before = w.entities.countAlive;
    // buildTime=1s -> 30 tick + 余量
    for (let i = 0; i < 40; i++) productionSystem(c);
    expect(w.production.queueLen[barracks]).toBe(0);
    expect(w.entities.countAlive).toBe(before + 1);
    expect(w.player.crystal).toBe(450);
    expect(w.player.supply).toBe(1);
  });

  it('资源不足时拒绝入队且不生成单位', () => {
    const { w, c, barracks } = setup();
    finishBarracks(w, barracks);
    w.player.crystal = 10;
    c.commands.push(CommandType.Produce, [barracks], 0, 0, -1, EntityKind.Soldier);
    commandSystem(c);
    expect(w.production.queueLen[barracks]).toBe(0);
    expect(w.player.crystal).toBe(10);
    for (let i = 0; i < 60; i++) productionSystem(c);
    expect(w.entities.countAlive).toBe(1);
  });
});
