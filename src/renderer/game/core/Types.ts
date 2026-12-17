// 全局共享类型契约：所有模块依赖此文件，避免循环依赖。

export type EntityId = number;

export enum Team {
  Neutral = 0,
  Player = 1,
  Enemy = 2,
}

export enum EntityKind {
  None = 0,
  Worker = 1,
  Soldier = 2,
  Tank = 3,
  Hero = 4,
  HQ = 5,
  Barracks = 6,
  Factory = 7,
  Crystal = 8,
  EnergyNode = 9,
  Projectile = 10,
  Decal = 11,
  // —— Defilade 资产补充集接入（追加在末尾，保持既有枚举值与旧存档兼容）——
  /** 兵种职业变体（兵营生产）。 */
  Medic = 12,
  Recon = 13,
  Gunner = 14,
  Sniper = 15,
  /** 载具（战车工厂生产）。 */
  Ifv = 16,
  Apc = 17,
  Howitzer = 18,
  Mlrs = 19,
  /** 可建造建筑（工程兵建造）。 */
  Outpost = 20,
  MedicalTent = 21,
  /** 可建造工事（工程兵建造）。 */
  BarbedWire = 22,
  Landmine = 23,
  MgNest = 24,
  Bunker = 25,
  ConcreteWall = 26,
  // —— 第三轮：剩余 Defilade 补充集资产接入（同样追加在末尾）——
  /** 建筑。 */
  FieldOutpost = 27,
  Research = 28,
  Helipad = 29,
  /** 空中载具（直升机坪生产）。 */
  AttackHeli = 30,
  UtilityHeli = 31,
  /** 地面载具（战车工厂生产）。 */
  HeavyTank = 32,
  Spaag = 33,
  LaserAa = 34,
  Pantsir = 35,
  SupplyTruck = 36,
  AmmoTruck = 37,
  Excavator = 38,
  /** 工事 / 武器阵地（工程兵建造）。 */
  MortarPit = 39,
  AtgmPost = 40,
  /** 步兵职业：火箭筒兵（兵营生产）。 */
  RpgSoldier = 41,
  CamoNet = 42,
  TankTrench = 43,
  ConcreteBunker = 44,
  AirstrikeBeacon = 45,
}

export enum UnitState {
  Idle = 0,
  Moving = 1,
  Attacking = 2,
  Harvesting = 3,
  Returning = 4,
  Constructing = 5,
  Dead = 6,
  AttackMove = 7,
  Patrol = 8,
}

export enum AttackType {
  None = 0,
  Kinetic = 1,
  Explosive = 2,
  Energy = 3,
}

export enum ArmorType {
  None = 0,
  Light = 1,
  Heavy = 2,
  Structure = 3,
  EnergyShield = 4,
}

export enum ResourceKind {
  Crystal = 0,
  Energy = 1,
}

/** 世界坐标（XZ 为地面，Y 为高度）。 */
export interface Vec3Like {
  x: number;
  y: number;
  z: number;
}

/** 强类型事件映射：UI 与模拟解耦。 */
export interface GameEventMap {
  'selection:changed': { ids: readonly EntityId[] };
  'unit:damaged': { id: EntityId; amount: number; hp: number };
  'unit:died': { id: EntityId; team: Team };
  'resource:changed': { crystal: number; energy: number; supply: number };
  'game:over': { winner: Team; reason: string };
  'mode:changed': { hero: boolean };
  'toast': { text: string; duration: number };
  'control:changed': { view: boolean };
  'build:placed': { id: EntityId; kind: EntityKind };
  'hero:respawn': { id: EntityId };
}

export type GameEventKey = keyof GameEventMap;
