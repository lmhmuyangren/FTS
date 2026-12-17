// 生产系统：队列出兵、资源扣除、集结点、人口维护。
import type { SimContext } from './SimContext';
import { EntityId, Team } from '../core/Types';
import { EntityKind, UnitState } from '../core/Types';
import { Config } from '../core/Config';
import { spawnEntity } from '../core/World';
import { defForKind } from '../data/DataLoader';
import { CommandType } from './SimContext';

export function productionSystem(ctx: SimContext): void {
  const { world } = ctx;
  const { production, unit, transform, construction } = world;
  const dt = Config.FIXED_DT;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id)) continue;
    const len = production.queueLen[id]!;
    if (len === 0) continue;
    // 未完工建筑不能生产（已建成的初始基地 buildTime=0）。
    if (construction.buildTime[id]! > 0 && construction.completed[id] === 0) continue;
    const base = id * 8;
    const kind = production.queue[base]! as EntityKind;
    const def = defForKind(world, kind);
    if (!def) { shiftQueue(production.queue, production.queueLen, id); continue; }
    const res = world.resourcesOf(unit.team[id]! as Team);
    // 费用已在入队时扣除；完工时只检查人口上限（人口满则暂停队列）。
    if (res.supply + def.supply > res.supplyCap) continue;
    const buildTime = def.buildTime > 0 ? def.buildTime : 6;
    production.timer[id] = production.timer[id]! + dt;
    if (production.timer[id]! < buildTime) continue;
    production.timer[id] = 0;
    res.supply += def.supply;
    world.emitResources(unit.team[id]! as Team);
    // 生成单位于建筑旁
    const rx = production.rallyX[id]! !== 0 || production.rallyZ[id]! !== 0
      ? production.rallyX[id]! : transform.px[id]! + 5;
    const rz = production.rallyZ[id]! !== 0 || production.rallyX[id]! !== 0
      ? production.rallyZ[id]! : transform.pz[id]! + 5;
    const nid = spawnEntity(world, { kind, team: unit.team[id]! as Team, x: rx, z: rz, def });
    if (nid >= 0 && unit.team[id] === Team.Player) {
      unit.state[nid] = UnitState.Moving;
      ctx.commands.push(CommandType.Move, [nid], rx, rz); // 下一 tick 走向集结点
    }
    shiftQueue(production.queue, production.queueLen, id);
  }
}

function shiftQueue(queue: Int32Array, lens: Uint8Array, id: EntityId): void {
  const base = id * 8, len = lens[id]!;
  for (let i = 0; i < len - 1; i++) queue[base + i] = queue[base + i + 1]!;
  queue[base + len - 1] = -1;
  lens[id] = len - 1;
}
