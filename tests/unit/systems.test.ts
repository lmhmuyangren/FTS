// 单元测试：Defilade 风格行为系统（掩体点、伤员救援）。
import { describe, it, expect } from 'vitest';
import { World, spawnEntity } from '../../src/renderer/game/core/World';
import { CommandBuffer, NOOP_FX, type SimContext } from '../../src/renderer/game/systems/SimContext';
import { Grid } from '../../src/renderer/game/nav/Grid';
import { AStar } from '../../src/renderer/game/nav/AStar';
import { FlowField } from '../../src/renderer/game/nav/FlowField';
import { SpatialHash } from '../../src/renderer/game/nav/SpatialHash';
import { Config } from '../../src/renderer/game/core/Config';
import { EntityKind, Team, UnitState } from '../../src/renderer/game/core/Types';
import { coverSystem, rebuildCoverPoints, coverPointCount } from '../../src/renderer/game/systems/CoverSystem';
import { RescueState, onUnitDamaged, rescueSystem, UNIT_STATE_WOUNDED } from '../../src/renderer/game/systems/RescueSystem';
import type { UnitDef, MapDef } from '../../src/renderer/game/data/DataTypes';

const def: UnitDef = {
  id: 's', name: 's', kind: EntityKind.Soldier, hp: 100, armorType: 1,
  damage: 10, range: 10, cooldown: 1, attackType: 1, splash: 0, slow: 0,
  projectile: false, projectileSpeed: 0, vision: 10, speed: 5,
  size: { x: 1, y: 1, z: 1 }, costCrystal: 10, costEnergy: 0, supply: 1, buildTime: 5, color: 0,
};
const map: MapDef = {
  id: 't', name: 't', size: 256, seed: 1, heightScale: 0,
  playerStart: { x: -80, z: 80 }, enemyStart: { x: 80, z: -80 },
  crystalNodes: [], energyNodes: [], obstacles: [], lighting: { ambient: 1, sunIntensity: 1 },
};

function ctx(world: World): SimContext {
  const grid = new Grid(); grid.build(map);
  return {
    world, grid, astar: new AStar(grid), flow: new FlowField(grid), hash: new SpatialHash(),
    paths: new Array(Config.MAX_ENTITIES).fill(null), commands: new CommandBuffer(), fx: NOOP_FX,
  };
}

describe('掩体系统', () => {
  it('建筑生成 4 个掩体点', () => {
    const w = new World(1);
    const c = ctx(w);
    const id = spawnEntity(w, { kind: EntityKind.HQ, team: Team.Player, x: 0, z: 0, def });
    w.transform.sx[id] = 4; w.transform.sz[id] = 4;
    rebuildCoverPoints(c);
    expect(coverPointCount()).toBe(4);
  });

  it('低血量单位被分配掩体移动目标', () => {
    const w = new World(1);
    const c = ctx(w);
    const building = spawnEntity(w, { kind: EntityKind.HQ, team: Team.Player, x: 10, z: 0, def });
    w.transform.sx[building] = 4; w.transform.sz[building] = 4;
    rebuildCoverPoints(c);
    const soldier = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x: 20, z: 0, def });
    w.health.hp[soldier] = 30; // 30%
    coverSystem(c, 1 / 30);
    expect(w.unit.hasMove[soldier]).toBe(1);
    expect(w.unit.moveX[soldier]!).not.toBe(0);
  });
});

describe('伤员救援系统', () => {
  it('低血量进入 wounded 且不会立即死亡', () => {
    const w = new World(1);
    const rescue = new RescueState();
    const id = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x: 0, z: 0, def });
    w.health.hp[id] = 20;
    onUnitDamaged(rescue, w, id);
    expect(w.unit.state[id]).toBe(UNIT_STATE_WOUNDED);
    expect(w.health.hp[id]).toBeGreaterThan(0);
    expect(rescue.bleedTimer[id]).toBeGreaterThan(0);
  });

  it('队友被派去救援并在靠近后完成救治', () => {
    const w = new World(1);
    const c = ctx(w);
    const rescue = new RescueState();
    const wounded = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x: 0, z: 0, def });
    w.health.hp[wounded] = 20;
    onUnitDamaged(rescue, w, wounded);
    spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x: 2, z: 0, def });
    rescueSystem(c, rescue, 1 / 30);
    // 医疗兵在 2.5 范围内，直接完成救治
    expect(w.unit.state[wounded]).toBe(UnitState.Idle);
    expect(w.health.hp[wounded]!).toBeGreaterThan(30);
  });
});
