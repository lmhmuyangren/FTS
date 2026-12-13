// 采集系统：工人往返资源点与基地，携带量、速率、储量枯竭与结算。
import type { SimContext } from './SimContext';
import { EntityId, Team, ResourceKind } from '../core/Types';
import { EntityKind, UnitState } from '../core/Types';
import { Config } from '../core/Config';

export function harvestSystem(ctx: SimContext): void {
  const { world } = ctx;
  const { unit, transform, harvest, resource } = world;
  const dt = Config.FIXED_DT;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id) || unit.kind[id] !== EntityKind.Worker) continue;
    const state = unit.state[id]!;
    if (state !== UnitState.Harvesting && state !== UnitState.Returning) continue;
    const cap = harvest.capacity[id]! || 10;
    const rate = harvest.rate[id]! || 5;

    if (state === UnitState.Harvesting) {
      const rid = harvest.resourceId[id]!;
      if (!world.entities.isAlive(rid) || resource.amount[rid]! <= 0) {
        // 资源枯竭：寻找同类型最近资源
        const next = findNearestResource(world, id, harvest.carryKind[id] as ResourceKind);
        if (next < 0) { unit.state[id] = UnitState.Idle; continue; }
        harvest.resourceId[id] = next;
        continue;
      }
      const dx = transform.px[rid]! - transform.px[id]!, dz = transform.pz[rid]! - transform.pz[id]!;
      const dist = Math.hypot(dx, dz);
      if (dist > 2.5) {
        unit.hasMove[id] = 1; unit.moveX[id] = transform.px[rid]!; unit.moveZ[id] = transform.pz[rid]!;
        continue;
      }
      unit.hasMove[id] = 0;
      harvest.timer[id] = harvest.timer[id]! + dt;
      if (harvest.timer[id]! >= 1) {
        harvest.timer[id] = 0;
        const amount = Math.min(rate, resource.amount[rid]!, cap - harvest.carrying[id]!);
        harvest.carrying[id] = harvest.carrying[id]! + amount;
        harvest.carryKind[id] = resource.kind[rid]!;
        resource.amount[rid] = resource.amount[rid]! - amount;
        if (resource.amount[rid]! <= 0 || harvest.carrying[id]! >= cap) {
          unit.state[id] = UnitState.Returning;
        }
      }
    } else if (state === UnitState.Returning) {
      const hq = unit.team[id] === Team.Player ? world.playerHQ : world.enemyHQ;
      if (!world.entities.isAlive(hq)) { unit.state[id] = UnitState.Idle; continue; }
      const dx = transform.px[hq]! - transform.px[id]!, dz = transform.pz[hq]! - transform.pz[id]!;
      const dist = Math.hypot(dx, dz);
      if (dist > 4) {
        unit.hasMove[id] = 1; unit.moveX[id] = transform.px[hq]!; unit.moveZ[id] = transform.pz[hq]!;
        continue;
      }
      unit.hasMove[id] = 0;
      // 结算资源
      const res = world.resourcesOf(unit.team[id]! as Team);
      const amount = harvest.carrying[id]!;
      if (harvest.carryKind[id] === 0) res.crystal += amount;
      else res.energy += amount;
      harvest.carrying[id] = 0;
      world.emitResources(unit.team[id]! as Team);
      // 返回继续采集
      const rid = harvest.resourceId[id]!;
      if (world.entities.isAlive(rid) && resource.amount[rid]! > 0) unit.state[id] = UnitState.Harvesting;
      else unit.state[id] = UnitState.Idle;
    }
  }
}

function findNearestResource(world: SimContext['world'], id: EntityId, kind: ResourceKind): EntityId {
  const { transform, unit, resource } = world;
  let best = -1, bestD = Infinity;
  for (let r = 0; r < Config.MAX_ENTITIES; r++) {
    if (!world.entities.isAlive(r) || unit.team[r] !== 0) continue;
    if (resource.kind[r] !== kind || resource.amount[r]! <= 0) continue;
    const dx = transform.px[r]! - transform.px[id]!, dz = transform.pz[r]! - transform.pz[id]!;
    const d2 = dx * dx + dz * dz;
    if (d2 < bestD) { bestD = d2; best = r; }
  }
  return best;
}
