// 掩体系统（Defilade 核心行为）：扫描静态物体/树/车辆/建筑生成掩体点，
// 士兵在受火时自动寻找并对齐掩体；结合地形高度实现「低姿隐蔽」。
import type { SimContext } from './SimContext';
import { Config } from '../core/Config';
import { UnitState, Team } from '../core/Types';
import { isAirKind, isInfantryKind, isVehicleKind, providesCover } from '../core/Kinds';

export interface CoverPoint {
  x: number; z: number;
  /** 掩体半径（物体半径）。 */
  radius: number;
  /** 是否已占用。 */
  occupied: number;
}

const MAX_COVER = 512;
const coverPoints: CoverPoint[] = [];
for (let i = 0; i < MAX_COVER; i++) coverPoints.push({ x: 0, z: 0, radius: 0, occupied: 0 });
let coverCount = 0;
/** 静态道具掩体：来自可见的地图掩体模型，重开对局时随地图重新注册。 */
let staticCover: readonly { x: number; z: number; radius: number }[] = [];

export function registerStaticCover(points: readonly { x: number; z: number; radius: number }[]): void {
  staticCover = points;
}

/** 渲染层查询：单位是否贴着掩体（用于切换蹲姿动画）。 */
export function isNearCoverPoint(x: number, z: number, range = 2.6): boolean {
  const r2 = range * range;
  for (let i = 0; i < coverCount; i++) {
    const p = coverPoints[i]!;
    if ((p.x - x) ** 2 + (p.z - z) ** 2 < r2) return true;
  }
  return false;
}

/** 重建掩体点（由一个物体生成其四周 4 个贴附点）。 */
export function rebuildCoverPoints(ctx: SimContext): void {
  coverCount = 0;
  const { world } = ctx;
  const t = world.transform;
  for (let id = 0; id < Config.MAX_ENTITIES && coverCount < MAX_COVER - 4; id++) {
    if (!world.entities.isAlive(id)) continue;
    const kind = world.unit.kind[id]!;
    // 建筑/工事提供掩体（低矮/危险的工事与资源晶体不提供，见 Kinds.NON_COVER_STRUCTURES）。
    if (!providesCover(kind)) continue;
    if (world.construction.buildTime[id]! > 0 && world.construction.completed[id] === 0) continue;
    const x = t.px[id]!, z = t.pz[id]!;
    const r = Math.max(t.sx[id]!, t.sz[id]!) * 0.5 + 0.8;
    const spots: [number, number][] = [[0, r], [0, -r], [r, 0], [-r, 0]];
    for (const [dx, dz] of spots) {
      const cx = x + dx, cz = z + dz;
      const cellX = ctx.grid.worldToCellX(cx), cellZ = ctx.grid.worldToCellZ(cz);
      if (ctx.grid.isBlocked(cellX, cellZ)) continue;
      const p = coverPoints[coverCount++]!;
      p.x = cx; p.z = cz; p.radius = r; p.occupied = 0;
    }
  }
  // 可见掩体物件：与地图 obstacle 一一对应。贴附点放在碰撞圆外沿，
  // 否则会落在 grid.isBlocked 区域里，士兵永远走不到。
  for (const s of staticCover) {
    if (coverCount >= MAX_COVER - 4) break;
    const r = s.radius + 1.5;
    const spots: [number, number][] = [[0, r], [0, -r], [r, 0], [-r, 0]];
    for (const [dx, dz] of spots) {
      const cx = s.x + dx, cz = s.z + dz;
      const cellX = ctx.grid.worldToCellX(cx), cellZ = ctx.grid.worldToCellZ(cz);
      if (ctx.grid.isBlocked(cellX, cellZ)) continue;
      const p = coverPoints[coverCount++]!;
      p.x = cx; p.z = cz; p.radius = s.radius; p.occupied = 0;
    }
  }
}

/** 标记占用（单位抵达后锁定掩体）。 */
function markOccupied(id: number): void { const p = coverPoints[id]!; if (p) p.occupied = 1; }

export function coverSystem(ctx: SimContext, dt: number): void {
  const { world } = ctx;
  const { unit, transform, health, combat } = world;
  // 敌人存在且血量低于 70% 时寻找最近可用掩体
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id)) continue;
    if (unit.team[id] !== Team.Player && unit.team[id] !== Team.Enemy) continue;
    const kind = unit.kind[id]!;
    if ((!isInfantryKind(kind) && !isVehicleKind(kind)) || isAirKind(kind)) continue;
    const hpRatio = health.hp[id]! / Math.max(1, health.maxHp[id]!);
    if (hpRatio > 0.7 || unit.state[id] === UnitState.Attacking) continue;
    // 已在掩体附近
    const x = transform.px[id]!, z = transform.pz[id]!;
    let inCover = false;
    for (let c = 0; c < coverCount; c++) {
      const p = coverPoints[c]!;
      if ((p.x - x) ** 2 + (p.z - z) ** 2 < 1.5 ** 2) { inCover = true; break; }
    }
    if (inCover) continue;
    // 搜索 30 单位内最近空掩体
    let best = -1, bestD = 30 * 30;
    for (let c = 0; c < coverCount; c++) {
      const p = coverPoints[c]!;
      if (p.occupied === 1) continue;
      const d = (p.x - x) ** 2 + (p.z - z) ** 2;
      if (d < bestD) { bestD = d; best = c; }
    }
    if (best >= 0) {
      const p = coverPoints[best]!;
      unit.hasMove[id] = 1; unit.moveX[id] = p.x; unit.moveZ[id] = p.z;
      if (unit.state[id] !== UnitState.Moving) unit.state[id] = UnitState.Moving;
      markOccupied(best);
    }
  }
  void dt; void combat;
}

export function coverPointCount(): number { return coverCount; }
