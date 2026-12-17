// 仿真上下文：所有系统共享的依赖集合（每个 tick 传入，零分配）。
import type { World } from '../core/World';
import type { Grid } from '../nav/Grid';
import type { AStar } from '../nav/AStar';
import type { FlowField } from '../nav/FlowField';
import type { SpatialHash } from '../nav/SpatialHash';
import type { PathResult } from '../nav/AStar';
import type { FortificationState } from './FortificationSystem';
import { EntityId } from '../core/Types';

export interface SimContext {
  world: World;
  grid: Grid;
  astar: AStar;
  flow: FlowField;
  hash: SpatialHash;
  /** 每单位缓存的路径（按实体 id 预分配，避免共享 A* 结果）。 */
  paths: PathResult[];
  /** 命令缓冲：本 tick 由输入/AI 写入，命令系统消费。 */
  commands: CommandBuffer;
  /** 特效事件收集（渲染层读取，不持有引用）。 */
  fx: FxSink;
  /** 工事运行时状态（由 Game 注入，用于伪装网隐蔽判定；测试可省略）。 */
  fort?: FortificationState;
}

/** 命令类型。 */
export enum CommandType {
  None = 0,
  Move = 1,
  Attack = 2,
  Harvest = 3,
  Build = 4,
  Stop = 5,
  Produce = 6,
  AttackMove = 7,
  Patrol = 8,
  Return = 9,
  CancelProduction = 10,
}

/** 命令缓冲（固定容量环形，零分配）。ids 存在预分配的二维数组中，单条命令最多 64 个单位。 */
export class CommandBuffer {
  readonly cap = 256;
  readonly maxIds = 64;
  readonly type = new Uint8Array(256);
  readonly ids = new Int32Array(256 * 64);
  readonly idCount = new Uint8Array(256);
  readonly x = new Float32Array(256);
  readonly z = new Float32Array(256);
  readonly target = new Int32Array(256);
  readonly extra = new Int32Array(256);
  private count = 0;

  push(type: CommandType, ids: readonly EntityId[], x = 0, z = 0, target: EntityId = -1, extra = 0): void {
    if (this.count >= this.cap) return;
    const i = this.count++;
    this.type[i] = type;
    const n = Math.min(ids.length, this.maxIds);
    this.idCount[i] = n;
    const base = i * this.maxIds;
    for (let k = 0; k < n; k++) this.ids[base + k] = ids[k]!;
    this.x[i] = x; this.z[i] = z;
    this.target[i] = target; this.extra[i] = extra;
  }
  get length(): number { return this.count; }
  clear(): void { this.count = 0; }
}

/** 特效接收接口：渲染层实现，系统只调用。 */
export interface FxSink {
  spawnImpact(x: number, y: number, z: number, color: number): void;
  spawnExplosion(x: number, y: number, z: number, radius: number): void;
  spawnTracer(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, color: number): void;
  spawnDeath(x: number, y: number, z: number, color: number): void;
}

export const NOOP_FX: FxSink = {
  spawnImpact(): void {}, spawnExplosion(): void {}, spawnTracer(): void {}, spawnDeath(): void {},
};
