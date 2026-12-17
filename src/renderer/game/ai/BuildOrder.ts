// 建造序列：AI 按经济/阶段顺序排队建筑与单位。
import { EntityKind } from '../core/Types';

export const enum BuildPhase { Opening = 0, Expansion = 1, Harass = 2, Assault = 3 }

export interface BuildStep { kind: number; count: number; phase: BuildPhase }

export const BUILD_ORDER: readonly BuildStep[] = [
  { kind: EntityKind.Worker, count: 5, phase: BuildPhase.Opening },   // 工人
  { kind: EntityKind.Barracks, count: 1, phase: BuildPhase.Opening }, // 兵营
  { kind: EntityKind.Soldier, count: 4, phase: BuildPhase.Opening },  // 步兵
  { kind: EntityKind.Medic, count: 1, phase: BuildPhase.Opening },    // 医疗兵（战场救治 + 随身治疗）
  { kind: EntityKind.Factory, count: 1, phase: BuildPhase.Expansion }, // 战车工厂
  { kind: EntityKind.Tank, count: 2, phase: BuildPhase.Expansion },   // 坦克
  { kind: EntityKind.Soldier, count: 6, phase: BuildPhase.Harass },
  { kind: EntityKind.Gunner, count: 2, phase: BuildPhase.Harass },    // 机枪手
  { kind: EntityKind.RpgSoldier, count: 1, phase: BuildPhase.Harass }, // 火箭筒兵
  { kind: EntityKind.Ifv, count: 1, phase: BuildPhase.Assault },      // 步兵战车
  { kind: EntityKind.HeavyTank, count: 1, phase: BuildPhase.Assault }, // 重型主战坦克
  { kind: EntityKind.Tank, count: 4, phase: BuildPhase.Assault },
];
