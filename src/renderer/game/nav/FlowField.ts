// 流场寻路：对同一目标点做一次 BFS/Dijkstra，所有单位读取梯度方向。
// 适合大部队同目标移动，避免每单位单独 A*。
import { Config } from '../core/Config';
import type { Grid } from './Grid';

const S = Config.GRID_SIZE;
const SIZE = S * S;
const DX = [1, -1, 0, 0, 1, 1, -1, -1];
const DZ = [0, 0, 1, -1, 1, -1, 1, -1];
const COST = [1, 1, 1, 1, Math.SQRT2, Math.SQRT2, Math.SQRT2, Math.SQRT2];

export class FlowField {
  /** 每格到目标的距离场（Float32，Infinity=不可达）。 */
  readonly distance = new Float32Array(SIZE);
  /** 每格最佳方向（角度，弧度），供单位读取。 */
  readonly direction = new Float32Array(SIZE);
  /** 缓存的目标格。 */
  targetCx = -1;
  targetCz = -1;
  private readonly queue = new Int32Array(SIZE * 8);

  constructor(private readonly grid: Grid) { this.distance.fill(Infinity); }

  /** 构建到 (tx,tz) 的流场，复用结果。返回是否成功。 */
  build(tx: number, tz: number): boolean {
    const grid = this.grid;
    const goalX = grid.worldToCellX(tx), goalZ = grid.worldToCellZ(tz);
    if (!grid.inBounds(goalX, goalZ) || grid.isBlocked(goalX, goalZ)) return false;
    if (goalX === this.targetCx && goalZ === this.targetCz) return true;
    this.targetCx = goalX; this.targetCz = goalZ;

    this.distance.fill(Infinity);
    let head = 0, tail = 0;
    const goal = grid.index(goalX, goalZ);
    this.distance[goal] = 0;
    this.queue[tail++] = goal;

    // Dijkstra（BFS 近似：代价 1/SQRT2 入队，网格均匀时可用桶，这里用简单松弛）
    while (head < tail) {
      const cur = this.queue[head++]!;
      const cx = cur % S, cz = (cur / S) | 0;
      const d = this.distance[cur]!;
      for (let k = 0; k < 8; k++) {
        const nx = cx + DX[k]!, nz = cz + DZ[k]!;
        if (!grid.inBounds(nx, nz) || grid.isBlocked(nx, nz)) continue;
        if (k >= 4 && (grid.isBlocked(cx + DX[k]!, cz) || grid.isBlocked(cx, cz + DZ[k]!))) continue;
        const ni = grid.index(nx, nz);
        const nd = d + COST[k]!;
        if (nd < this.distance[ni]!) {
          this.distance[ni] = nd;
          this.queue[tail++] = ni;
        }
      }
    }
    // 方向场：指向距离最小的邻格
    for (let cz = 0; cz < S; cz++) {
      for (let cx = 0; cx < S; cx++) {
        const i = grid.index(cx, cz);
        if (!Number.isFinite(this.distance[i]!)) { this.direction[i] = 0; continue; }
        let bestD = this.distance[i]!, bestK = -1;
        for (let k = 0; k < 8; k++) {
          const nx = cx + DX[k]!, nz = cz + DZ[k]!;
          if (!grid.inBounds(nx, nz) || grid.isBlocked(nx, nz)) continue;
          const nd = this.distance[grid.index(nx, nz)]!;
          if (nd < bestD) { bestD = nd; bestK = k; }
        }
        // 角度约定与单位 yaw 一致：atan2(dirX, dirZ)，MovementSystem 用 sin/cos 还原。
        this.direction[i] = bestK >= 0 ? Math.atan2(DX[bestK]!, DZ[bestK]!) : 0;
      }
    }
    return true;
  }

  /** 查询世界坐标处的移动方向（弧度），不可达返回 NaN。 */
  directionAt(x: number, z: number): number {
    const cx = this.grid.worldToCellX(x), cz = this.grid.worldToCellZ(z);
    if (!this.grid.inBounds(cx, cz)) return NaN;
    const i = this.grid.index(cx, cz);
    if (!Number.isFinite(this.distance[i]!)) return NaN;
    return this.direction[i]!;
  }

  invalidate(): void { this.targetCx = -1; this.targetCz = -1; }
}
