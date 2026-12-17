// 单元测试：采集结算（工人往返 + 携带量 + 资源扣减）。
import { describe, it, expect } from 'vitest';
import { World, spawnEntity, spawnResource } from '../../src/renderer/game/core/World';
import { harvestSystem } from '../../src/renderer/game/systems/HarvestSystem';
import type { SimContext } from '../../src/renderer/game/systems/SimContext';
import { CommandBuffer, NOOP_FX } from '../../src/renderer/game/systems/SimContext';
import { EntityKind, Team, ResourceKind, UnitState } from '../../src/renderer/game/core/Types';
import { Grid } from '../../src/renderer/game/nav/Grid';
import { AStar, createPathResult } from '../../src/renderer/game/nav/AStar';
import { FlowField } from '../../src/renderer/game/nav/FlowField';
import { SpatialHash } from '../../src/renderer/game/nav/SpatialHash';
import type { UnitDef, MapDef } from '../../src/renderer/game/data/DataTypes';

const workerDef: UnitDef = {
  id: 'w', name: 'w', kind: EntityKind.Worker, hp: 50, armorType: 1,
  damage: 1, range: 1, cooldown: 1, attackType: 1, splash: 0, slow: 0,
  projectile: false, projectileSpeed: 0, vision: 10, speed: 5,
  size: { x: 1, y: 1, z: 1 }, costCrystal: 50, costEnergy: 0, supply: 1, buildTime: 5, color: 0,
};
const emptyMap: MapDef = {
  id: 't', name: 't', size: 256, seed: 1, heightScale: 0,
  playerStart: { x: -80, z: 80 }, enemyStart: { x: 80, z: -80 },
  crystalNodes: [], energyNodes: [], obstacles: [], lighting: { ambient: 1, sunIntensity: 1 },
};

function makeCtx(world: World): SimContext {
  const grid = new Grid(); grid.build(emptyMap);
  return {
    world, grid, astar: new AStar(grid), flow: new FlowField(grid), hash: new SpatialHash(),
    paths: Array.from({ length: 4096 }, () => createPathResult()), commands: new CommandBuffer(), fx: NOOP_FX,
  };
}

describe('采集系统', () => {
  it('工人在资源点旁采集并扣减储量', () => {
    const w = new World(1);
    w.unitDefs = [workerDef];
    const hq = spawnEntity(w, { kind: EntityKind.HQ, team: Team.Player, x: -80, z: 80,
      def: { ...workerDef, hp: 1000 } as UnitDef });
    w.playerHQ = hq;
    const r = spawnResource(w, ResourceKind.Crystal, 0, 0, 500);
    const worker = spawnEntity(w, { kind: EntityKind.Worker, team: Team.Player, x: 1, z: 0, def: workerDef });
    w.harvest.capacity[worker] = 10; w.harvest.rate[worker] = 5;
    w.harvest.resourceId[worker] = r; w.unit.state[worker] = UnitState.Harvesting;
    const ctx = makeCtx(w);
    // 模拟 3 秒采集
    for (let i = 0; i < 90; i++) harvestSystem(ctx);
    expect(w.resource.amount[r]!).toBeLessThan(500);
    expect(w.harvest.carrying[worker]!).toBeGreaterThan(0);
  });
});
