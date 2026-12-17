// 网格 A*：八方向 + 对角线代价修正 + 路径平滑。全程预分配数组，热路径零分配。
import { Config } from '../core/Config';
import type { Grid } from './Grid';

const S = Config.GRID_SIZE;
const SIZE = S * S;
const SQRT2 = Math.SQRT2;

// 八方向偏移与代价
const DX = [1, -1, 0, 0, 1, 1, -1, -1];
const DZ = [0, 0, 1, -1, 1, -1, 1, -1];
const COST = [1, 1, 1, 1, SQRT2, SQRT2, SQRT2, SQRT2];

export interface PathResult {
  /** 路径点数量。 */
  length: number;
  /** 世界坐标 X 数组。 */
  xs: Float32Array;
  /** 世界坐标 Z 数组。 */
  zs: Float32Array;
}

/** 预分配一个路径结果（按实体缓存时使用，避免每 tick 分配）。 */
export function createPathResult(): PathResult {
  return { length: 0, xs: new Float32Array(256), zs: new Float32Array(256) };
}

export class AStar {
  private readonly g = new Float32Array(SIZE);
  private readonly f = new Float32Array(SIZE);
  private readonly came = new Int32Array(SIZE);
  /** 用 generation 戳代替每轮清零 closed，避免上一次搜索污染下一次。 */
  private readonly closedStamp = new Uint32Array(SIZE);
  private readonly open: number[] = [];
  private readonly stamp = new Uint32Array(SIZE);
  private generation = 0;

  readonly result: PathResult = createPathResult();
  // 平滑用视线检测缓冲（单次搜索复用，足够容纳最长绕行路径）
  private readonly smoothX = new Float32Array(1024);
  private readonly smoothZ = new Float32Array(1024);

  constructor(private readonly grid: Grid) {}

  /** 执行寻路。out 传入时写入调用方预分配的路径，避免多单位共享同一结果对象。 */
  find(sx: number, sz: number, tx: number, tz: number, out?: PathResult): PathResult | null {
    const grid = this.grid;
    const startX = grid.worldToCellX(sx), startZ = grid.worldToCellZ(sz);
    let goalX = grid.worldToCellX(tx), goalZ = grid.worldToCellZ(tz);
    if (!grid.inBounds(startX, startZ) || !grid.inBounds(goalX, goalZ)) return null;
    if (grid.isBlocked(goalX, goalZ)) {
      // 目标被占：寻找最近可通行邻格
      const found = this.nearestFree(goalX, goalZ);
      if (!found) return null;
      goalX = found[0]; goalZ = found[1];
    }
    const start = grid.index(startX, startZ);
    const goal = grid.index(goalX, goalZ);
    const target = out ?? this.result;
    if (start === goal) { target.length = 0; return target; }

    this.generation++;
    const gen = this.generation;
    this.open.length = 0;
    this.stamp[start] = gen; this.g[start] = 0;
    this.f[start] = this.heuristic(startX, startZ, goalX, goalZ);
    this.came[start] = -1; this.closedStamp[start] = 0;
    this.open.push(start);

    let iterations = 0;
    const MAX_ITER = 20000;
    while (this.open.length > 0 && iterations++ < MAX_ITER) {
      // 线性查找 f 最小（网格不大，且路径通常较短；用二叉堆更优但此处简洁）
      let best = 0;
      for (let i = 1; i < this.open.length; i++) {
        if (this.f[this.open[i]!]! < this.f[this.open[best]!]!) best = i;
      }
      const current = this.open[best]!;
      this.open[best] = this.open[this.open.length - 1]!;
      this.open.pop();
      if (current === goal) return this.reconstruct(current, start, sx, sz, target);
      if (this.closedStamp[current] === gen) continue;
      this.closedStamp[current] = gen;
      const cx = current % S, cz = (current / S) | 0;

      for (let d = 0; d < 8; d++) {
        const nx = cx + DX[d]!, nz = cz + DZ[d]!;
        if (!grid.inBounds(nx, nz) || grid.isBlocked(nx, nz)) continue;
        const ni = grid.index(nx, nz);
        if (this.closedStamp[ni] === gen) continue;
        // 禁止穿角：对角移动时两个相邻正交格必须可通行
        if (d >= 4) {
          if (grid.isBlocked(cx + DX[d]!, cz) || grid.isBlocked(cx, cz + DZ[d]!)) continue;
        }
        const tentative = this.g[current]! + COST[d]! + this.slopePenalty(nx, nz);
        if (this.stamp[ni] !== gen || tentative < this.g[ni]!) {
          this.stamp[ni] = gen;
          this.g[ni] = tentative;
          this.f[ni] = tentative + this.heuristic(nx, nz, goalX, goalZ);
          this.came[ni] = current;
          this.closedStamp[ni] = 0;
          this.open.push(ni);
        }
      }
    }
    return null;
  }

  /** 八方向 octile 启发式（可采纳）。 */
  private heuristic(cx: number, cz: number, gx: number, gz: number): number {
    const dx = Math.abs(cx - gx), dz = Math.abs(cz - gz);
    return dx > dz ? dx + (SQRT2 - 1) * dz : dz + (SQRT2 - 1) * dx;
  }

  private slopePenalty(cx: number, cz: number): number {
    const slope = this.grid.slope[this.grid.index(cx, cz)]!;
    return slope > 0.6 ? slope * 0.5 : 0;
  }

  private nearestFree(cx: number, cz: number): [number, number] | null {
    for (let r = 1; r <= 6; r++) {
      for (let dz = -r; dz <= r; dz++) {
        for (let dx = -r; dx <= r; dx++) {
          if (Math.max(Math.abs(dx), Math.abs(dz)) !== r) continue;
          const nx = cx + dx, nz = cz + dz;
          if (this.grid.inBounds(nx, nz) && !this.grid.isBlocked(nx, nz)) return [nx, nz];
        }
      }
    }
    return null;
  }

  /** 回溯 + 视线平滑（拉直路径，减少锯齿）。 */
  private reconstruct(goal: number, start: number, sx: number, sz: number, r: PathResult): PathResult {
    let len = 0;
    let cur = goal;
    while (cur !== -1 && len < this.smoothX.length) {
      this.smoothX[len] = this.grid.cellToWorldX(cur % S);
      this.smoothZ[len] = this.grid.cellToWorldZ((cur / S) | 0);
      len++;
      if (cur === start) break;
      cur = this.came[cur]!;
    }
    // 反转成从起点到终点
    // 平滑：从起点开始，尽可能跳过中间点（视线无阻挡）
    let out = 0;
    let anchorX = sx, anchorZ = sz;
    let i = len - 1; // 起点（反转后第一个）
    while (i >= 0) {
      let farthest = i;
      for (let j = i; j >= 0; j--) {
        if (this.lineClear(anchorX, anchorZ, this.smoothX[j]!, this.smoothZ[j]!)) { farthest = j; }
        else break;
      }
      r.xs[out] = this.smoothX[farthest]!;
      r.zs[out] = this.smoothZ[farthest]!;
      out++;
      if (out >= r.xs.length) break;
      anchorX = this.smoothX[farthest]!; anchorZ = this.smoothZ[farthest]!;
      if (farthest === 0) break;
      i = farthest - 1;
    }
    r.length = out;
    return r;
  }

  /** 视线检测：沿线段采样，遇到障碍返回 false。 */
  private lineClear(ax: number, az: number, bx: number, bz: number): boolean {
    const dx = bx - ax, dz = bz - az;
    const dist = Math.hypot(dx, dz);
    const steps = Math.ceil(dist / (Config.CELL_SIZE * 0.5));
    for (let i = 1; i <= steps; i++) {
      const t = i / steps;
      const cx = this.grid.worldToCellX(ax + dx * t);
      const cz = this.grid.worldToCellZ(az + dz * t);
      if (this.grid.isBlocked(cx, cz)) return false;
    }
    return true;
  }
}
