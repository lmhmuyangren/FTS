// 伤害矩阵：攻击类型 vs 护甲类型。数值数据驱动在代码中集中为常量表（可后续移到 JSON）。
import { AttackType, ArmorType, EntityId } from '../core/Types';
import type { World } from '../core/World';

// 行=攻击类型(Kinetic/Explosive/Energy)，列=护甲类型(None/Light/Heavy/Structure/EnergyShield)
const MATRIX: readonly (readonly number[])[] = [
  // None  Light  Heavy  Struct  Shield
  [1.0,   1.0,   1.0,   1.0,    1.0],   // None
  [1.0,   1.25,  0.75,  0.5,    0.6],   // Kinetic 动能：克轻甲，乏力于建筑
  [1.0,   0.8,   1.3,   1.5,    0.5],   // Explosive 爆炸：克重甲与建筑
  [1.0,   1.1,   1.0,   0.8,    1.5],   // Energy 能量：克护盾
];

/** 计算最终伤害。 */
export function computeDamage(base: number, attack: AttackType, armor: ArmorType): number {
  const row = MATRIX[attack] ?? MATRIX[0]!;
  const mult = row[armor] ?? 1;
  return base * mult;
}

/**
 * 对实体结算一次伤害：护甲矩阵 -> 英雄护盾吸收 -> 扣血 -> 广播事件。
 * 所有伤害来源（系统武器/英雄射击/技能）共用，保证护盾与护甲逻辑一致。
 */
export function applyDamage(world: World, id: EntityId, base: number, attack: AttackType, factor = 1): number {
  if (!world.entities.isAlive(id)) return 0;
  const armor = world.health.armor[id]! as ArmorType;
  let amount = computeDamage(base * factor, attack, armor);
  // 英雄护盾先于生命值被消耗（能量攻击对护盾有加成）。
  const shield = world.hero.shield[id]!;
  if (shield > 0) {
    const absorbed = Math.min(shield, amount);
    world.hero.shield[id] = shield - absorbed;
    amount -= absorbed;
  }
  world.health.hp[id] = world.health.hp[id]! - amount;
  world.events.emit('unit:damaged', { id, amount, hp: world.health.hp[id]! });
  return amount;
}
