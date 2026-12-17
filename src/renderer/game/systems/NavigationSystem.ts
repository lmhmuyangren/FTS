// 导航系统：为需要移动的单位分配路径（A* 单体 / 流场大部队），卡住 2 秒重寻路。
import type { SimContext } from './SimContext';
import { UnitState } from '../core/Types';
import { Config } from '../core/Config';
import { isAirKind } from '../core/Kinds';

export function navigationSystem(ctx: SimContext): void {
  const { world, astar, paths } = ctx;
  const { unit, transform } = world;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id)) continue;
    if (isAirKind(unit.kind[id]!)) continue; // 空军直线飞行，不占用地面 A*
    if (unit.state[id] !== UnitState.Moving && unit.state[id] !== UnitState.AttackMove
        && unit.state[id] !== UnitState.Harvesting && unit.state[id] !== UnitState.Returning) continue;
    if (unit.hasMove[id] !== 1) continue;
    // 流场单位不单独寻路。
    if (unit.flowMode[id] === 1) continue;
    // 每单位独立预分配的路径缓冲：已有路径且未到重寻路时间则跳过。
    const path = paths[id]!;
    if (path.length > 0 && unit.repathTimer[id]! <= 0) continue;
    const tx = unit.moveX[id]!, tz = unit.moveZ[id]!;
    const result = astar.find(transform.px[id]!, transform.pz[id]!, tx, tz, path);
    if (result) {
      if (result.length === 0) {
        // 已在目标格内：停止移动意图（采集等状态由对应系统继续处理）。
        unit.hasMove[id] = 0;
        if (unit.state[id] === UnitState.Moving || unit.state[id] === UnitState.AttackMove) unit.state[id] = UnitState.Idle;
      } else {
        unit.waypoint[id] = 0;
      }
    } else {
      // 无路可走：清空旧路径，避免继续沿过期路线移动。
      path.length = 0;
      unit.repathTimer[id] = 0.5;
      continue;
    }
    unit.repathTimer[id] = 1.5;
  }
}
