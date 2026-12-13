// 单元测试：伤害矩阵（攻击类型 vs 护甲类型）。
import { describe, it, expect } from 'vitest';
import { computeDamage } from '../../src/renderer/game/systems/Damage';
import { AttackType, ArmorType } from '../../src/renderer/game/core/Types';

describe('伤害矩阵', () => {
  it('动能克轻甲、乏力于建筑', () => {
    expect(computeDamage(100, AttackType.Kinetic, ArmorType.Light)).toBeGreaterThan(100);
    expect(computeDamage(100, AttackType.Kinetic, ArmorType.Structure)).toBeLessThan(100);
  });
  it('爆炸克重甲与建筑', () => {
    expect(computeDamage(100, AttackType.Explosive, ArmorType.Heavy)).toBeGreaterThan(100);
    expect(computeDamage(100, AttackType.Explosive, ArmorType.Structure)).toBeGreaterThan(100);
  });
  it('能量克护盾', () => {
    expect(computeDamage(100, AttackType.Energy, ArmorType.EnergyShield)).toBeGreaterThan(
      computeDamage(100, AttackType.Energy, ArmorType.Structure));
  });
  it('无攻击类型时基础伤害不变', () => {
    expect(computeDamage(50, AttackType.None, ArmorType.None)).toBe(50);
  });
});
