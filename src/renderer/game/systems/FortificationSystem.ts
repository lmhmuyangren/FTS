// 工事、设施与战地支援系统（Defilade 补充集剩余资产的行为层）：
//  - 混凝土墙：完工后写入导航网格动态阻挡（摧毁/拆除时解除），让单位绕行；
//  - 地雷：敌人进入触发半径后引爆（爆炸伤害 + 溅射），自身销毁；
//  - 铁丝网：范围内敌方步兵持续减速；坦克壕沟：范围内敌方地面载具（含主战坦克）持续减速；
//  - 伪装网：登记隐蔽区，范围内友军被敌方自动索敌的有效射程减半（见 CombatSystem.isConcealed）；
//  - 医疗帐篷 / 医疗兵 / 通用直升机 / 弹药卡车：为半径内友军单位恢复生命值（速率取定义 heal）；
//  - 研究所 / 补给卡车 / 弹药卡车 / 挖掘机：完工后为所属队伍被动产出晶体 / 能源；
//  - 空袭信标：完工后倒计时 3.2 秒，对周围 5 个爆点实施空袭（爆炸伤害 + 溅射），随后销毁自身。
import type { SimContext } from './SimContext';
import { EntityId, EntityKind, Team, AttackType } from '../core/Types';
import { Config } from '../core/Config';
import {
  isAirKind, isBlockingStructureKind, isInfantryKind, isTargetableKind, isVehicleKind,
} from '../core/Kinds';
import { applyDamage } from './Damage';
import { defForKind } from '../data/DataLoader';

/** 医疗帐篷治疗半径（米）。 */
export const HOSPITAL_RADIUS = 7;
/** 铁丝网减速半径。 */
export const WIRE_RADIUS = 3.2;
export const WIRE_RADIUS_SQ = WIRE_RADIUS * WIRE_RADIUS;
/** 坦克壕沟减速半径（地面载具）。 */
export const TRENCH_RADIUS = 4.5;
export const TRENCH_RADIUS_SQ = TRENCH_RADIUS * TRENCH_RADIUS;
/** 伪装网隐蔽半径。 */
export const CAMO_RADIUS = 4.5;
export const CAMO_RADIUS_SQ = CAMO_RADIUS * CAMO_RADIUS;
/** 地雷触发半径。 */
export const MINE_TRIGGER_RADIUS = 2.4;
export const MINE_TRIGGER_SQ = MINE_TRIGGER_RADIUS * MINE_TRIGGER_RADIUS;
/** 空袭信标：完工后到空袭抵达的倒计时（秒）。 */
export const AIRSTRIKE_DELAY = 3.2;
/** 空袭：单个爆点伤害/半径与 5 个爆点相对信标的偏移。 */
export const AIRSTRIKE_DAMAGE = 90;
export const AIRSTRIKE_RADIUS = 4;
export const AIRSTRIKE_POINTS: readonly (readonly [number, number, number])[] = [
  [0, 0, 1], [4.5, 0, 0.7], [-4.5, 0, 0.7], [0, 4.5, 0.7], [0, -4.5, 0.7],
];
/** 空袭信号点（信标位置）占位，用于播放特效高度。 */

/** 治疗光环半径（按实体类型）。 */
export function healRadiusFor(kind: number): number {
  switch (kind) {
    case EntityKind.Medic: return 5;
    case EntityKind.AmmoTruck: return 8;
    case EntityKind.UtilityHeli: return 9;
    case EntityKind.MedicalTent: return HOSPITAL_RADIUS;
    default: return HOSPITAL_RADIUS;
  }
}

interface WallBlock { x: number; z: number; r: number }
export interface CamoNetEntry { x: number; z: number; team: number }

/** 每个对局一份的工事运行时状态（随 Game 重开/读档 reset）。 */
export class FortificationState {
  /** 已写入动态阻挡的混凝土墙：entityId → 阻挡圆（用于拆除/摧毁时精确解除）。 */
  readonly walls = new Map<EntityId, WallBlock>();
  /** 当前完工的伪装网（每 tick 重建，供 CombatSystem 查询隐蔽区；对象复用避免分配）。 */
  readonly camoNets: CamoNetEntry[] = [];
  camoNetCount = 0;
  /** 空袭信标倒计时：entityId → 剩余秒数。 */
  readonly airstrikes = new Map<EntityId, number>();
  reset(): void { this.walls.clear(); this.airstrikes.clear(); this.camoNetCount = 0; }
}

/** 建筑/工事是否已完工（初始建筑 buildTime=0，视为完工）。 */
function isComplete(ctx: SimContext, id: EntityId): boolean {
  const con = ctx.world.construction;
  return con.buildTime[id]! <= 0 || con.completed[id] === 1;
}

/** 实体是否处于友方伪装网的隐蔽范围内（敌方自动索敌有效射程减半）。 */
export function isConcealed(fort: FortificationState | undefined, team: number, x: number, z: number): boolean {
  if (!fort) return false;
  for (let i = 0; i < fort.camoNetCount; i++) {
    const n = fort.camoNets[i]!;
    if (n.team !== team) continue;
    const dx = n.x - x, dz = n.z - z;
    if (dx * dx + dz * dz <= CAMO_RADIUS_SQ) return true;
  }
  return false;
}

/** 空袭命中集合（单次空袭内每个敌方实体只结算一次，模块级复用）。 */
const _struck = new Set<EntityId>();

function executeAirstrike(ctx: SimContext, id: EntityId): void {
  const { world, hash, fx } = ctx;
  const { unit, transform } = world;
  const x = transform.px[id]!, z = transform.pz[id]!, y = transform.py[id]!;
  const team = unit.team[id]!;
  _struck.clear();
  for (const [ox, oz, factor] of AIRSTRIKE_POINTS) {
    const cx = x + ox, cz = z + oz;
    hash.forEachNear(cx, cz, AIRSTRIKE_RADIUS, (other) => {
      if (other === id || !world.entities.isAlive(other)) return;
      if (unit.team[other] === team || unit.team[other] === 0) return;
      if (!isTargetableKind(unit.kind[other]!)) return;
      if (_struck.has(other)) return;
      const dx = transform.px[other]! - cx, dz = transform.pz[other]! - cz;
      if (dx * dx + dz * dz > AIRSTRIKE_RADIUS * AIRSTRIKE_RADIUS) return;
      _struck.add(other);
      applyDamage(world, other, AIRSTRIKE_DAMAGE, AttackType.Explosive, factor);
    });
    fx.spawnExplosion(cx, y + 0.5, cz, AIRSTRIKE_RADIUS + 1);
  }
  if (team === Team.Player) world.events.emit('toast', { text: '空袭已抵达', duration: 1.5 });
  world.destroyEntity(id);
}

export function fortificationSystem(ctx: SimContext, state: FortificationState, dt: number): void {
  const { world, grid, hash, fx } = ctx;
  const { unit, transform, health, combat } = world;

  // 1) 混凝土墙：同步动态阻挡（任意变更后整体重建，正确处理重叠墙体）。
  let wallsChanged = false;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id) || !isBlockingStructureKind(unit.kind[id]!)) continue;
    if (state.walls.has(id) || !isComplete(ctx, id)) continue;
    const r = Math.max(1.2, transform.sx[id]! * 0.4);
    state.walls.set(id, { x: transform.px[id]!, z: transform.pz[id]!, r });
    wallsChanged = true;
  }
  for (const id of [...state.walls.keys()]) {
    const alive = world.entities.isAlive(id) && isBlockingStructureKind(unit.kind[id]!) && isComplete(ctx, id);
    if (alive) continue;
    state.walls.delete(id);
    wallsChanged = true;
  }
  if (wallsChanged) {
    grid.clearDynamic();
    for (const w of state.walls.values()) grid.setDynamicCircle(w.x, w.z, w.r, 1);
    ctx.flow.invalidate();
  }

  // 2) 主循环：伪装网（隐蔽区重建）、地雷、减速区、设施产出、治疗光环、空袭信标。
  state.camoNetCount = 0;
  let incomeDirty = false;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id)) continue;
    const kind = unit.kind[id]!;
    const team = unit.team[id]!;
    const complete = isComplete(ctx, id);
    const x = transform.px[id]!, z = transform.pz[id]!;
    const def = defForKind(world, kind);

    if (kind === EntityKind.CamoNet) {
      if (!complete) continue;
      let entry = state.camoNets[state.camoNetCount];
      if (!entry) { entry = { x: 0, z: 0, team: 0 }; state.camoNets[state.camoNetCount] = entry; }
      entry.x = x; entry.z = z; entry.team = team;
      state.camoNetCount++;
      continue;
    }

    if (!complete) continue;

    // 被动产出（研究所 / 补给卡车 / 弹药卡车 / 挖掘机）
    const incC = def?.incomeCrystal ?? 0;
    const incE = def?.incomeEnergy ?? 0;
    if (incC > 0 || incE > 0) {
      const res = world.resourcesOf(team as Team);
      res.crystal += incC * dt;
      res.energy += incE * dt;
      if (team === Team.Player) incomeDirty = true;
    }

    // 治疗光环（医疗帐篷 / 医疗兵 / 通用直升机 / 弹药卡车）—— 以定义里的 heal 字段为准
    const heal = def?.heal ?? 0;
    if (heal > 0) {
      const r = healRadiusFor(kind);
      const r2 = r * r;
      hash.forEachNear(x, z, r, (other) => {
        if (other === id || !world.entities.isAlive(other)) return;
        if (unit.team[other] !== team) return;
        const ok = unit.kind[other]!;
        if (!isInfantryKind(ok) && !isVehicleKind(ok)) return; // 只治疗单位，不修建筑
        const dx = transform.px[other]! - x, dz = transform.pz[other]! - z;
        if (dx * dx + dz * dz > r2) return;
        const hp = health.hp[other]!;
        if (hp <= 0 || hp >= health.maxHp[other]!) return;
        health.hp[other] = Math.min(health.maxHp[other]!, hp + heal * dt);
      });
    }

    if (kind === EntityKind.Landmine) {
      const trigger = Math.sqrt(MINE_TRIGGER_SQ);
      let victim: EntityId = -1;
      hash.forEachNear(x, z, trigger, (other) => {
        if (victim !== -1 || other === id || !world.entities.isAlive(other)) return;
        if (unit.team[other] === team || unit.team[other] === 0) return;
        if (!isTargetableKind(unit.kind[other]!)) return;
        const dx = transform.px[other]! - x, dz = transform.pz[other]! - z;
        if (dx * dx + dz * dz <= MINE_TRIGGER_SQ) victim = other;
      });
      if (victim === -1) continue;
      const damage = def?.damage ?? 100;
      const splash = def?.splash ?? 4;
      const attack = (def?.attackType ?? AttackType.Explosive) as AttackType;
      hash.forEachNear(x, z, splash, (other) => {
        if (other === id || !world.entities.isAlive(other)) return;
        if (unit.team[other] === team || unit.team[other] === 0) return;
        if (!isTargetableKind(unit.kind[other]!)) return;
        const dx = transform.px[other]! - x, dz = transform.pz[other]! - z;
        if (dx * dx + dz * dz > splash * splash) return;
        applyDamage(world, other, damage, attack, other === victim ? 1 : 0.5);
      });
      fx.spawnExplosion(x, transform.py[id]! + 0.3, z, splash);
      world.destroyEntity(id);
      continue;
    }

    if (kind === EntityKind.BarbedWire || kind === EntityKind.TankTrench) {
      const slow = def?.slow ?? 0;
      if (slow <= 0) continue;
      const trench = kind === EntityKind.TankTrench;
      const r = trench ? TRENCH_RADIUS : WIRE_RADIUS;
      const r2 = trench ? TRENCH_RADIUS_SQ : WIRE_RADIUS_SQ;
      hash.forEachNear(x, z, r, (other) => {
        if (other === id || !world.entities.isAlive(other)) return;
        if (unit.team[other] === team || unit.team[other] === 0) return;
        const ok = unit.kind[other]!;
        // 铁丝网只缠步兵；坦克壕沟只陷地面载具（含主战坦克等，空军不受影响）。
        if (trench ? (!isVehicleKind(ok) || isAirKind(ok)) : !isInfantryKind(ok)) return;
        const dx = transform.px[other]! - x, dz = transform.pz[other]! - z;
        if (dx * dx + dz * dz > r2) return;
        combat.slow[other] = Math.max(combat.slow[other]!, slow);
      });
      continue;
    }

    if (kind === EntityKind.AirstrikeBeacon) {
      let timer = state.airstrikes.get(id);
      if (timer === undefined) { state.airstrikes.set(id, AIRSTRIKE_DELAY); continue; }
      timer -= dt;
      if (timer > 0) { state.airstrikes.set(id, timer); continue; }
      state.airstrikes.delete(id);
      executeAirstrike(ctx, id);
    }
  }

  // 清理已被摧毁、尚未触发的空袭信标计时。
  if (state.airstrikes.size > 0) {
    for (const id of [...state.airstrikes.keys()]) {
      if (!world.entities.isAlive(id)) state.airstrikes.delete(id);
    }
  }
  if (incomeDirty) world.emitResources(Team.Player);
}
