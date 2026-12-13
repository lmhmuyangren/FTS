// 命令系统：消费命令缓冲，把玩家/AI 意图写入组件（Int32Array 引用需避免，这里用 ids 单次展开）。
import type { SimContext } from './SimContext';
import { CommandType } from './SimContext';
import { UnitState, EntityKind, Team } from '../core/Types';
import { defForKind } from '../data/DataLoader';

export function commandSystem(ctx: SimContext): void {
  const { world, commands, grid } = ctx;
  const { unit, transform, harvest, construction, production } = world;
  for (let i = 0; i < commands.length; i++) {
    const type = commands.type[i]!;
    const idCount = commands.idCount[i]!;
    const idBase = i * commands.maxIds;
    const x = commands.x[i]!, z = commands.z[i]!;
    const target = commands.target[i]!;
    const extra = commands.extra[i]!;
    for (let k = 0; k < idCount; k++) {
      const id = commands.ids[idBase + k]!;
      if (!world.entities.isAlive(id)) continue;
      switch (type) {
        case CommandType.Move: {
          unit.hasMove[id] = 1; unit.moveX[id] = x; unit.moveZ[id] = z;
          unit.state[id] = UnitState.Moving; unit.waypoint[id] = 0;
          unit.stuckTimer[id] = 0; unit.repathTimer[id] = 0;
          ctx.paths[id] = null;
          break;
        }
        case CommandType.Stop: {
          unit.hasMove[id] = 0; unit.state[id] = UnitState.Idle;
          unit.target[id] = -1;
          break;
        }
        case CommandType.Attack:
        case CommandType.AttackMove: {
          if (world.entities.isAlive(target)) {
            unit.target[id] = target; unit.hasMove[id] = 0; unit.state[id] = UnitState.Attacking;
          } else {
            unit.hasMove[id] = 1; unit.moveX[id] = x; unit.moveZ[id] = z;
            unit.state[id] = UnitState.AttackMove; unit.waypoint[id] = 0; ctx.paths[id] = null;
          }
          break;
        }
        case CommandType.Harvest: {
          if (world.entities.isAlive(target)) {
            harvest.resourceId[id] = target; unit.state[id] = UnitState.Harvesting;
            unit.target[id] = -1;
          }
          break;
        }
        case CommandType.Return: {
          unit.state[id] = UnitState.Returning;
          break;
        }
        case CommandType.Build: {
          const def = defForKind(world, extra as EntityKind);
          if (def && grid.canBuild(x, z, def.size.x / 2)) {
            const bid = world.createEntity();
            if (bid >= 0) {
              transform.set(bid, x, grid.heightAt(x, z), z, 0, def.size.x, def.size.y, def.size.z);
              unit.kind[bid] = extra; unit.team[bid] = Team.Player; unit.state[bid] = UnitState.Constructing;
              world.health.set(bid, def.hp, def.armorType);
              world.vision.radius[bid] = def.vision;
              construction.buildKind[bid] = extra; construction.buildTime[bid] = def.buildTime;
              construction.progress[bid] = 0; construction.builder[bid] = id; construction.completed[bid] = 0;
              world.events.emit('build:placed', { id: bid, kind: extra as EntityKind });
            }
          }
          break;
        }
        case CommandType.Produce: {
          const base = id * 8;
          const len = production.queueLen[id]!;
          if (len < 8) { production.queue[base + len] = extra; production.queueLen[id] = len + 1; }
          break;
        }
      }
    }
  }
  commands.clear();
}
