// 数据驱动定义：单位/建筑/武器/地图的运行时类型（从 JSON 加载并校验）。
import { AttackType, ArmorType, EntityKind } from '../core/Types';

export interface SizeDef { x: number; y: number; z: number }

/** 单位或建筑共用的 combat/经济定义。 */
export interface UnitDef {
  id: string;
  name: string;
  kind: EntityKind;
  hp: number;
  armorType: ArmorType;
  damage: number;
  range: number;
  cooldown: number;
  attackType: AttackType;
  splash: number;
  slow: number;
  projectile: boolean;
  projectileSpeed: number;
  vision: number;
  speed: number;
  size: SizeDef;
  costCrystal: number;
  costEnergy: number;
  supply: number;
  buildTime: number;
  shield?: number;
  ammo?: number;
  /** 医疗帐篷/医疗兵/支援单位：每秒为半径内友军步兵（或全部友军）恢复的生命值。 */
  heal?: number;
  /** 设施/支援载具被动产出：每秒晶体 / 能源（研究所、补给车、掘进机等）。 */
  incomeCrystal?: number;
  incomeEnergy?: number;
  color: number;
}

export type BuildingDef = UnitDef;

export interface WeaponDef {
  id: string;
  damage: number;
  range: number;
  fireRate: number;
  ammo: number;
  reloadTime: number;
  attackType: AttackType;
  spread: number;
  projectile: boolean;
  projectileSpeed: number;
}

export interface FactionDef {
  id: string;
  name: string;
  color: number;
  description: string;
}

export interface MapDef {
  id: string;
  name: string;
  size: number;
  seed: number;
  heightScale: number;
  playerStart: { x: number; z: number };
  enemyStart: { x: number; z: number };
  crystalNodes: { x: number; z: number; amount: number }[];
  energyNodes: { x: number; z: number; amount: number }[];
  obstacles: { x: number; z: number; radius: number }[];
  lighting: { ambient: number; sunIntensity: number };
}
