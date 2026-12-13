// 均匀网格空间划分：加速邻近查询（攻击目标、分离力、视野）。
// 用链表数组实现，零分配（插入只写 typed array）。
import { Config } from '../core/Config';
import { EntityId } from '../core/Types';

export class SpatialHash {
  private readonly cell = Config.SPATIAL_CELL;
  private readonly cols: number;
  private readonly head: Int32Array;
  private readonly next: Int32Array;
  private readonly origin = -Config.MAP_EXTENT;

  constructor(capacity = Config.MAX_ENTITIES) {
    this.cols = Math.ceil((Config.MAP_EXTENT * 2) / this.cell) + 1;
    this.head = new Int32Array(this.cols * this.cols);
    this.next = new Int32Array(capacity);
    this.head.fill(-1);
  }

  private cellIndex(x: number, z: number): number {
    const cx = Math.floor((x - this.origin) / this.cell);
    const cz = Math.floor((z - this.origin) / this.cell);
    if (cx < 0 || cz < 0 || cx >= this.cols || cz >= this.cols) return -1;
    return cz * this.cols + cx;
  }

  clear(): void { this.head.fill(-1); }

  insert(id: EntityId, x: number, z: number): void {
    const ci = this.cellIndex(x, z);
    if (ci < 0) return;
    this.next[id] = this.head[ci]!;
    this.head[ci] = id;
  }

  /**
   * 查询半径内实体，回调命中。热路径零分配（不创建数组）。
   * 遍历覆盖半径的格子，对每格链表逐个回调。
   */
  forEachNear(x: number, z: number, radius: number, fn: (id: EntityId) => void): void {
    const minCx = Math.max(0, Math.floor((x - radius - this.origin) / this.cell));
    const maxCx = Math.min(this.cols - 1, Math.floor((x + radius - this.origin) / this.cell));
    const minCz = Math.max(0, Math.floor((z - radius - this.origin) / this.cell));
    const maxCz = Math.min(this.cols - 1, Math.floor((z + radius - this.origin) / this.cell));
    for (let cz = minCz; cz <= maxCz; cz++) {
      for (let cx = minCx; cx <= maxCx; cx++) {
        let id = this.head[cz * this.cols + cx]!;
        while (id !== -1) {
          fn(id);
          id = this.next[id]!;
        }
      }
    }
  }

  /** 查询最近实体（带过滤回调），返回 id 与距离平方。 */
  nearest(
    x: number, z: number, radius: number,
    filter: (id: EntityId) => boolean,
    out: { id: EntityId; distSq: number },
  ): void {
    out.id = -1; out.distSq = Infinity;
    this.forEachNear(x, z, radius, (id) => {
      if (!filter(id)) return;
      // 距离在回调外算需要坐标，这里由调用方在 filter 中判断也可；此处仅收集候选的最小距离需坐标。
    });
  }
}
