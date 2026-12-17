// EntityKind 分类与生产规则：替代散落各处的数字范围判断（kind >= 5 && kind <= 9 等）。
// 新增的 Defilade 资产类型全部追加在枚举末尾，因此必须用这里的语义判断，
// 不能再用枚举区间推断「是不是建筑 / 会不会开火 / 能不能移动」。
import { EntityKind } from './Types';

/** 步兵类单位（使用骨骼模型 / 可被医疗单位治疗 / 可进入掩体）。 */
export const INFANTRY_KINDS: readonly EntityKind[] = [
  EntityKind.Worker, EntityKind.Soldier, EntityKind.Hero,
  EntityKind.Medic, EntityKind.Recon, EntityKind.Gunner, EntityKind.Sniper, EntityKind.RpgSoldier,
];

/** 兵营可生产的兵种职业变体（4 个重贴图职业 + 火箭筒兵）。 */
export const CLASS_KINDS: readonly EntityKind[] = [
  EntityKind.Medic, EntityKind.Recon, EntityKind.Gunner, EntityKind.Sniper,
];

/** 空军单位（悬停高度、直线飞行、不受地面阻挡与掩体影响）。 */
export const AIR_KINDS: readonly EntityKind[] = [EntityKind.AttackHeli, EntityKind.UtilityHeli];

/** 地面载具类单位（使用 VehicleRenderer 的真实 GLB）。 */
export const VEHICLE_KINDS: readonly EntityKind[] = [
  EntityKind.Tank, EntityKind.Ifv, EntityKind.Apc, EntityKind.Howitzer, EntityKind.Mlrs,
  EntityKind.HeavyTank, EntityKind.Spaag, EntityKind.LaserAa, EntityKind.Pantsir,
  EntityKind.SupplyTruck, EntityKind.AmmoTruck, EntityKind.Excavator,
  EntityKind.AttackHeli, EntityKind.UtilityHeli,
];

/** 非战斗支援载具（不主动参战，不被 AI 编入进攻队，不进入伤员状态）。 */
export const SUPPORT_VEHICLE_KINDS: readonly EntityKind[] = [
  EntityKind.SupplyTruck, EntityKind.AmmoTruck, EntityKind.Excavator, EntityKind.UtilityHeli,
];

/** 可建造的常规建筑（工程兵建造，命令卡「建筑」页）。 */
export const BUILDING_KINDS: readonly EntityKind[] = [
  EntityKind.Barracks, EntityKind.Factory, EntityKind.Outpost, EntityKind.MedicalTent,
  EntityKind.FieldOutpost, EntityKind.Research, EntityKind.Helipad,
];

/** 可建造的工事 / 武器阵地（工程兵建造，命令卡「工事」页）。 */
export const FORTIFICATION_KINDS: readonly EntityKind[] = [
  EntityKind.BarbedWire, EntityKind.Landmine, EntityKind.MgNest, EntityKind.Bunker, EntityKind.ConcreteWall,
  EntityKind.CamoNet, EntityKind.TankTrench, EntityKind.ConcreteBunker,
  EntityKind.MortarPit, EntityKind.AtgmPost, EntityKind.AirstrikeBeacon,
];

/** 全部静态建筑与工事（可提供掩体、可被框选为建筑、不移动）。 */
export const STRUCTURE_KINDS: readonly EntityKind[] = [
  EntityKind.HQ, EntityKind.Barracks, EntityKind.Factory, ...BUILDING_KINDS.filter((k) => k !== EntityKind.Barracks && k !== EntityKind.Factory),
  ...FORTIFICATION_KINDS,
];

/** 可由工程兵在命令卡中放置的全部建筑 + 工事。 */
export const BUILDABLE_KINDS: readonly EntityKind[] = [...BUILDING_KINDS, ...FORTIFICATION_KINDS];

/** 不提供掩体的低矮/危险工事。 */
export const NON_COVER_STRUCTURES: readonly EntityKind[] = [
  EntityKind.Landmine, EntityKind.BarbedWire, EntityKind.CamoNet, EntityKind.TankTrench, EntityKind.AirstrikeBeacon,
];

/** 命令卡「训练 / 生产」各页可训练的单位。 */
export const TRAIN_INFANTRY_KINDS: readonly EntityKind[] = [
  EntityKind.Worker, EntityKind.Soldier, EntityKind.Medic, EntityKind.Recon,
  EntityKind.Gunner, EntityKind.Sniper, EntityKind.RpgSoldier,
];
export const TRAIN_VEHICLE_KINDS: readonly EntityKind[] = [
  EntityKind.Tank, EntityKind.HeavyTank, EntityKind.Ifv, EntityKind.Apc, EntityKind.Howitzer, EntityKind.Mlrs,
  EntityKind.Spaag, EntityKind.LaserAa, EntityKind.Pantsir,
  EntityKind.SupplyTruck, EntityKind.AmmoTruck, EntityKind.Excavator,
];
export const TRAIN_AIR_KINDS: readonly EntityKind[] = [EntityKind.AttackHeli, EntityKind.UtilityHeli];

export function isResourceKind(kind: number): boolean {
  return kind === EntityKind.Crystal || kind === EntityKind.EnergyNode;
}

export function isInfantryKind(kind: number): boolean {
  return (INFANTRY_KINDS as readonly number[]).includes(kind);
}

export function isAirKind(kind: number): boolean {
  return (AIR_KINDS as readonly number[]).includes(kind);
}

export function isVehicleKind(kind: number): boolean {
  return (VEHICLE_KINDS as readonly number[]).includes(kind);
}

export function isSupportVehicleKind(kind: number): boolean {
  return (SUPPORT_VEHICLE_KINDS as readonly number[]).includes(kind);
}

export function isStructureKind(kind: number): boolean {
  return (STRUCTURE_KINDS as readonly number[]).includes(kind);
}

export function isFortificationKind(kind: number): boolean {
  return (FORTIFICATION_KINDS as readonly number[]).includes(kind);
}

/** 提供掩体的建筑/工事。 */
export function providesCover(kind: number): boolean {
  return isStructureKind(kind) && !(NON_COVER_STRUCTURES as readonly number[]).includes(kind);
}

/** 作战单位（步兵职业 + 战斗载具；不含工程兵、支援载具、建筑、资源、投射物），可被 AI 编入进攻队。 */
export function isCombatantKind(kind: number): boolean {
  return (isInfantryKind(kind) && kind !== EntityKind.Worker) || (isVehicleKind(kind) && !isSupportVehicleKind(kind));
}

/** 可作为攻击/索敌目标的实体（单位、建筑、工事；投射物/资源/视觉效果不可被索敌或溅射）。 */
export function isTargetableKind(kind: number): boolean {
  return isInfantryKind(kind) || isVehicleKind(kind) || isStructureKind(kind);
}

/** 完工后会占用导航网格让单位无法穿越的实体（混凝土墙）。 */
export function isBlockingStructureKind(kind: number): boolean {
  return kind === EntityKind.ConcreteWall;
}

/** 单位 → 生产它的建筑类型；非生产型单位返回 null。 */
export function producerKindFor(unitKind: number): EntityKind | null {
  switch (unitKind) {
    case EntityKind.Worker:
      return EntityKind.HQ;
    case EntityKind.Soldier:
    case EntityKind.Medic:
    case EntityKind.Recon:
    case EntityKind.Gunner:
    case EntityKind.Sniper:
    case EntityKind.RpgSoldier:
      return EntityKind.Barracks;
    case EntityKind.Tank:
    case EntityKind.HeavyTank:
    case EntityKind.Ifv:
    case EntityKind.Apc:
    case EntityKind.Howitzer:
    case EntityKind.Mlrs:
    case EntityKind.Spaag:
    case EntityKind.LaserAa:
    case EntityKind.Pantsir:
    case EntityKind.SupplyTruck:
    case EntityKind.AmmoTruck:
    case EntityKind.Excavator:
      return EntityKind.Factory;
    case EntityKind.AttackHeli:
    case EntityKind.UtilityHeli:
      return EntityKind.Helipad;
    default:
      return null;
  }
}

/** 建筑类型是否允许生产该单位类型。 */
export function canProduce(producerKind: number, unitKind: number): boolean {
  return producerKindFor(unitKind) === producerKind;
}
