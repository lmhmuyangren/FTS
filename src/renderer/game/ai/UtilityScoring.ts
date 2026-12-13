// 效用评分：AI 决策的通用打分函数（0..1）。
import type { World } from '../core/World';
import { EntityId } from '../core/Types';

/** 单位战斗效用：血量越低越倾向撤退。 */
export function retreatScore(world: World, id: EntityId): number {
  const hpRatio = world.health.hp[id]! / Math.max(1, world.health.maxHp[id]!);
  return hpRatio < 0.3 ? (0.3 - hpRatio) / 0.3 : 0;
}

/** 攻击目标效用：距离越近、目标血越少分越高。 */
export function attackScore(world: World, id: EntityId, target: EntityId): number {
  const dx = world.transform.px[target]! - world.transform.px[id]!;
  const dz = world.transform.pz[target]! - world.transform.pz[id]!;
  const dist = Math.hypot(dx, dz);
  const range = Math.max(1, world.combat.range[id]!);
  const proximity = Math.max(0, 1 - dist / (range * 3));
  const weak = 1 - world.health.hp[target]! / Math.max(1, world.health.maxHp[target]!);
  return proximity * 0.6 + weak * 0.4;
}
