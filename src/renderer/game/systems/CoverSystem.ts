// 掩体系统（Defilade 核心行为）：扫描静态物体/树/车辆/建筑生成掩体点，
// 士兵在受火时自动寻找并对齐掩体；结合地形高度实现「低姿隐蔽」。
import type { SimContext } from './SimContext';
import { Config } from '../core/Config';
import { UnitState, EntityKind, Team } from '../core/Types';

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

/** 重建掩体点（由一个物体生成其四周 4 个贴附点）。 */
export function rebuildCoverPoints(ctx: SimContext): void {
  coverCount = 0;
  const { world } = ctx;
  const t = world.transform;
  for (let id = 0; id < Config.MAX_ENTITIES && coverCount < MAX_COVER - 4; id++) {
    if (!world.entities.isAlive(id)) continue;
    const kind = world.unit.kind[id]!;
    // 树/障碍/建筑/车辆提供掩体；资源晶体不提供
    const providesCover = kind >= EntityKind.HQ && kind <= EntityKind.Factory;
    if (!providesCover) continue;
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
    if (kind >= EntityKind.HQ) continue;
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
