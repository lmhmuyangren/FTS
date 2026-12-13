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
