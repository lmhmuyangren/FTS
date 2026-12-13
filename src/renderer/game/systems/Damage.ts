// 伤害矩阵：攻击类型 vs 护甲类型。数值数据驱动在代码中集中为常量表（可后续移到 JSON）。
import { AttackType, ArmorType } from '../core/Types';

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
