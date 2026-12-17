// 命令系统：消费命令缓冲，把玩家/AI 意图写入组件（Int32Array 引用需避免，这里用 ids 单次展开）。
import type { SimContext } from './SimContext';
import { CommandType } from './SimContext';
import { UnitState, EntityKind, Team } from '../core/Types';
import { Config } from '../core/Config';
import { canProduce, isStructureKind } from '../core/Kinds';
import { applyDefToEntity } from '../core/World';
import { defForKind } from '../data/DataLoader';

export function commandSystem(ctx: SimContext): void {
  const { world, commands, grid, flow } = ctx;
  const { unit, transform, harvest, construction, production } = world;
  for (let i = 0; i < commands.length; i++) {
    const type = commands.type[i]!;
    const idCount = commands.idCount[i]!;
    const idBase = i * commands.maxIds;
    const x = commands.x[i]!, z = commands.z[i]!;
    const target = commands.target[i]!;
    const extra = commands.extra[i]!;
    // 大部队同目标移动时构建一次流场，避免 N 次 A*。
    const groupFlow = type === CommandType.Move && idCount >= 8 ? flow.build(x, z) : false;
    for (let k = 0; k < idCount; k++) {
      const id = commands.ids[idBase + k]!;
      if (!world.entities.isAlive(id)) continue;
      const path = ctx.paths[id]!;
      switch (type) {
        case CommandType.Move: {
          unit.hasMove[id] = 1; unit.moveX[id] = x; unit.moveZ[id] = z;
          unit.state[id] = UnitState.Moving; unit.waypoint[id] = 0;
          unit.stuckTimer[id] = 0; unit.repathTimer[id] = 0;
          unit.flowMode[id] = groupFlow ? 1 : 0;
          path.length = 0;
          break;
        }
        case CommandType.Stop: {
          unit.hasMove[id] = 0; unit.state[id] = UnitState.Idle;
          unit.target[id] = -1; unit.flowMode[id] = 0;
          path.length = 0;
          break;
        }
        case CommandType.Attack:
        case CommandType.AttackMove: {
          unit.flowMode[id] = 0;
          path.length = 0;
          if (world.entities.isAlive(target)) {
            unit.target[id] = target; unit.hasMove[id] = 0; unit.state[id] = UnitState.Attacking;
          } else {
            unit.hasMove[id] = 1; unit.moveX[id] = x; unit.moveZ[id] = z;
            unit.state[id] = UnitState.AttackMove; unit.waypoint[id] = 0;
          }
          break;
        }
        case CommandType.Harvest: {
          if (world.entities.isAlive(target)) {
            harvest.resourceId[id] = target; unit.state[id] = UnitState.Harvesting;
            unit.target[id] = -1; unit.hasMove[id] = 0; unit.flowMode[id] = 0;
            path.length = 0;
          }
          break;
        }
        case CommandType.Return: {
          unit.state[id] = UnitState.Returning;
          path.length = 0;
          break;
        }
        case CommandType.Build: {
          // 只允许第一个 id 作为建造者，避免整队工人在同一点重复放下多个建筑。
          if (k > 0) break;
          if (unit.kind[id] !== EntityKind.Worker) {
            world.events.emit('toast', { text: '只有工程兵可以建造', duration: 1.5 });
            break;
          }
          const def = defForKind(world, extra as EntityKind);
          if (!def || !isStructureKind(extra) || !grid.canBuild(x, z, def.size.x / 2)) {
            world.events.emit('toast', { text: '此处无法建造', duration: 1.5 });
            break;
          }
          // 与已有建筑/工事保持间距（按两者占地半径之和计算，小工事可以贴近摆放，避免模型重叠）。
          let overlap = false;
          for (let e = 0; e < Config.MAX_ENTITIES; e++) {
            if (!world.entities.isAlive(e)) continue;
            if (!isStructureKind(unit.kind[e]!)) continue;
            const minDist = (def.size.x + transform.sx[e]!) * 0.5 + 0.4;
            const dx = transform.px[e]! - x, dz = transform.pz[e]! - z;
            if (dx * dx + dz * dz < minDist * minDist) { overlap = true; break; }
          }
          if (overlap) {
            world.events.emit('toast', { text: '离已有建筑太近', duration: 1.5 });
            break;
          }
          const team = unit.team[id]! as Team;
          const res = world.resourcesOf(team);
          if (res.crystal < def.costCrystal || res.energy < def.costEnergy) {
            world.events.emit('toast', { text: '资源不足', duration: 1.5 });
            break;
          }
          const bid = world.createEntity();
          if (bid < 0) break;
          res.crystal -= def.costCrystal; res.energy -= def.costEnergy;
          if (team === Team.Player) world.emitResources(team);
          transform.set(bid, x, grid.heightAt(x, z), z, 0, def.size.x, def.size.y, def.size.z);
          unit.kind[bid] = extra; unit.team[bid] = team; unit.state[bid] = UnitState.Constructing;
          world.health.set(bid, def.hp, def.armorType);
          applyDefToEntity(world, bid, def);
          construction.buildKind[bid] = extra; construction.buildTime[bid] = def.buildTime;
          construction.progress[bid] = 0; construction.builder[bid] = id; construction.completed[bid] = 0;
          unit.state[id] = UnitState.Constructing; unit.hasMove[id] = 0;
          unit.flowMode[id] = 0; path.length = 0;
          world.events.emit('build:placed', { id: bid, kind: extra as EntityKind });
          break;
        }
        case CommandType.Produce: {
          const base = id * 8;
          const len = production.queueLen[id]!;
          if (len >= 8) {
            if (unit.team[id] === Team.Player) {
              world.events.emit('toast', { text: '生产队列已满', duration: 1.5 });
            }
            break;
          }
          const def = defForKind(world, extra as EntityKind);
          if (!def) break;
          if (!canProduce(unit.kind[id]!, extra)) {
            if (unit.team[id] === Team.Player) {
              world.events.emit('toast', { text: '该建筑无法生产此单位', duration: 1.5 });
            }
            break;
          }
          // 未完工建筑不能排队；完工后才有生产能力。
          if (construction.buildTime[id]! > 0 && construction.completed[id] === 0) {
            if (unit.team[id] === Team.Player) {
              world.events.emit('toast', { text: '建筑尚未完工', duration: 1.5 });
            }
            break;
          }
          const team = unit.team[id]! as Team;
          const res = world.resourcesOf(team);
          // 入队即结算：避免队列推进到队首时资源被其他开销占用而无限卡住。
          if (res.crystal < def.costCrystal || res.energy < def.costEnergy) {
            if (team === Team.Player) {
              world.events.emit('toast', { text: '资源不足', duration: 1.5 });
            }
            break;
          }
          res.crystal -= def.costCrystal; res.energy -= def.costEnergy;
          if (team === Team.Player) world.emitResources(team);
          production.queue[base + len] = extra;
          production.queueLen[id] = len + 1;
          break;
        }
        case CommandType.CancelProduction: {
          // 取消队尾一项并全额退款；队列清空时重置当前建造计时（队首被取消）。
          const len = production.queueLen[id]!;
          if (len <= 0) break;
          const base = id * 8;
          const queuedKind = production.queue[base + len - 1]! as EntityKind;
          const qdef = defForKind(world, queuedKind);
          const team = unit.team[id]! as Team;
          if (qdef) {
            const res = world.resourcesOf(team);
            res.crystal += qdef.costCrystal;
            res.energy += qdef.costEnergy;
            if (team === Team.Player) world.emitResources(team);
          }
          production.queue[base + len - 1] = -1;
          production.queueLen[id] = len - 1;
          if (len === 1) production.timer[id] = 0;
          break;
        }
      }
    }
  }
  commands.clear();
}
