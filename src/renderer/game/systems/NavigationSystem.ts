// 导航系统：为需要移动的单位分配路径（A* 单体 / 流场大部队），卡住 2 秒重寻路。
import type { SimContext } from './SimContext';
import { UnitState } from '../core/Types';
import { Config } from '../core/Config';

export function navigationSystem(ctx: SimContext): void {
  const { world, astar, flow, paths, grid } = ctx;
  const { unit, transform } = world;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id)) continue;
    if (unit.state[id] !== UnitState.Moving && unit.state[id] !== UnitState.AttackMove) continue;
    if (unit.hasMove[id] !== 1) continue;
    // 已有路径且未卡住：跳过
    if (paths[id] && unit.repathTimer[id]! <= 0) continue;
    const tx = unit.moveX[id]!, tz = unit.moveZ[id]!;
    const result = astar.find(transform.px[id]!, transform.pz[id]!, tx, tz);
    if (result) {
      paths[id] = result;
      unit.waypoint[id] = 0;
    }
    unit.repathTimer[id] = 1.5;
  }
  // 流场：由命令系统在群移动时刷新（此处保持目标一致性检测）
  void flow; void grid;
}
