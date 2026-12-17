// 清理系统：回收枯竭资源、过期投射物、清理悬空引用。
import type { SimContext } from './SimContext';
import { EntityKind } from '../core/Types';
import { Config } from '../core/Config';

export function cleanupSystem(ctx: SimContext): void {
  const { world, paths } = ctx;
  const { unit, resource, projectile } = world;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id)) { paths[id]!.length = 0; continue; }
    const kind = unit.kind[id]!;
    if (kind === EntityKind.Projectile && projectile.ttl[id]! <= 0) { world.destroyEntity(id); continue; }
    if ((kind === EntityKind.Crystal || kind === EntityKind.EnergyNode) && resource.amount[id]! <= 0) {
      // 资源枯竭：直接销毁（工人会自动改去最近的同类资源点；不再保留缩小到 0.01 的空壳）。
      world.destroyEntity(id);
      continue;
    }
    // 悬空目标清理
    if (unit.target[id]! >= 0 && !world.entities.isAlive(unit.target[id]!)) unit.target[id] = -1;
    if (ctx.world.harvest.resourceId[id]! >= 0 && !world.entities.isAlive(ctx.world.harvest.resourceId[id]!)) {
      ctx.world.harvest.resourceId[id] = -1;
    }
  }
}
