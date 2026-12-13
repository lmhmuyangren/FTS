// 建造序列：AI 按经济/阶段顺序排队建筑与单位。
export const enum BuildPhase { Opening = 0, Expansion = 1, Harass = 2, Assault = 3 }

export interface BuildStep { kind: number; count: number; phase: BuildPhase }

export const BUILD_ORDER: readonly BuildStep[] = [
  { kind: 1, count: 5, phase: BuildPhase.Opening },  // 工人
  { kind: 6, count: 1, phase: BuildPhase.Opening },  // 兵营
  { kind: 2, count: 4, phase: BuildPhase.Opening },  // 步兵
  { kind: 7, count: 1, phase: BuildPhase.Expansion }, // 战车工厂
  { kind: 3, count: 2, phase: BuildPhase.Expansion }, // 坦克
  { kind: 2, count: 6, phase: BuildPhase.Harass },
  { kind: 3, count: 4, phase: BuildPhase.Assault },
];
