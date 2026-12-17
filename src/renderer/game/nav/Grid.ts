// 导航网格：高度图 + 占用标记，寻路与地形共用同一套数据。
import { Config } from '../core/Config';
import { MapDef } from '../data/DataTypes';
import { Rng } from '../core/Rng';

const S = Config.GRID_SIZE;

export class Grid {
  readonly width = S;
  readonly height = S;
  /** 高度值（float）。 */
  readonly heights = new Float32Array(S * S);
  /** 静态障碍占用（1=不可通行）。 */
  readonly blocked = new Uint8Array(S * S);
  /** 运行时动态阻挡（混凝土墙等可建造工事）：与静态 blocked 分离，重开/读档可整表清空。 */
  readonly dynamic = new Uint8Array(S * S);
  /** 坡度缓存（用于建造合法性）。 */
  readonly slope = new Float32Array(S * S);

  worldToCellX(x: number): number { return Math.floor(x / Config.CELL_SIZE + S / 2); }
  worldToCellZ(z: number): number { return Math.floor(z / Config.CELL_SIZE + S / 2); }
  cellToWorldX(cx: number): number { return (cx - S / 2 + 0.5) * Config.CELL_SIZE; }
  cellToWorldZ(cz: number): number { return (cz - S / 2 + 0.5) * Config.CELL_SIZE; }

  inBounds(cx: number, cz: number): boolean { return cx >= 0 && cz >= 0 && cx < S && cz < S; }
  index(cx: number, cz: number): number { return cz * S + cx; }
  heightAt(x: number, z: number): number {
    const cx = this.worldToCellX(x), cz = this.worldToCellZ(z);
    if (!this.inBounds(cx, cz)) return 0;
    return this.heights[this.index(cx, cz)]!;
  }
  isBlocked(cx: number, cz: number): boolean {
    if (!this.inBounds(cx, cz)) return true;
    const i = this.index(cx, cz);
    return this.blocked[i] === 1 || this.dynamic[i] === 1;
  }

  /** 动态阻挡圆（世界坐标，半径单位=格）：用于建造完成的混凝土墙。 */
  setDynamicCircle(x: number, z: number, radius: number, value: 0 | 1): void {
    const ccx = this.worldToCellX(x), ccz = this.worldToCellZ(z);
    const r = Math.ceil(radius);
    const r2 = radius * radius;
    for (let dz = -r; dz <= r; dz++) {
      for (let dx = -r; dx <= r; dx++) {
        if (dx * dx + dz * dz > r2) continue;
        const nx = ccx + dx, nz = ccz + dz;
        if (this.inBounds(nx, nz)) this.dynamic[this.index(nx, nz)] = value;
      }
    }
  }
  clearDynamic(): void { this.dynamic.fill(0); }

  /** 用地图定义生成程序化高度图与静态障碍。 */
  build(map: MapDef): void {
    const rng = new Rng(map.seed);
    this.heights.fill(0);
    this.blocked.fill(0);
    this.dynamic.fill(0);
    // 低频起伏：叠加多个正弦波，保证确定性、平滑。
    for (let cz = 0; cz < S; cz++) {
      for (let cx = 0; cx < S; cx++) {
        const wx = this.cellToWorldX(cx), wz = this.cellToWorldZ(cz);
        const h = Math.sin(wx * 0.03) * Math.cos(wz * 0.025) * map.heightScale
                + Math.sin((wx + wz) * 0.012) * map.heightScale * 0.5;
        this.heights[this.index(cx, cz)] = h;
      }
    }
    // 噪声细节（可播种）
    for (let i = 0; i < this.heights.length; i++) {
      this.heights[i] = this.heights[i]! + (rng.next() - 0.5) * 0.2;
    }
    // 计算坡度
    for (let cz = 0; cz < S; cz++) {
      for (let cx = 0; cx < S; cx++) {
        const i = this.index(cx, cz);
        const hx = this.heights[this.index(Math.min(cx + 1, S - 1), cz)]! - this.heights[this.index(Math.max(cx - 1, 0), cz)]!;
        const hz = this.heights[this.index(cx, Math.min(cz + 1, S - 1))]! - this.heights[this.index(cx, Math.max(cz - 1, 0))]!;
        this.slope[i] = Math.hypot(hx, hz);
      }
    }
    // 圆形障碍：标记不可通行
    for (const o of map.obstacles) {
      const ccx = this.worldToCellX(o.x), ccz = this.worldToCellZ(o.z);
      const r = Math.ceil(o.radius / Config.CELL_SIZE);
      for (let dz = -r; dz <= r; dz++) {
        for (let dx = -r; dx <= r; dx++) {
          if (dx * dx + dz * dz <= r * r && this.inBounds(ccx + dx, ccz + dz)) {
            this.blocked[this.index(ccx + dx, ccz + dz)] = 1;
          }
        }
      }
    }
  }

  /** 建造合法性：坡度小且未被占用。 */
  canBuild(x: number, z: number, radius = 2): boolean {
    const cx = this.worldToCellX(x), cz = this.worldToCellZ(z);
    const r = Math.ceil(radius);
    for (let dz = -r; dz <= r; dz++) {
      for (let dx = -r; dx <= r; dx++) {
        if (dx * dx + dz * dz > r * r) continue;
        const nx = cx + dx, nz = cz + dz;
        if (!this.inBounds(nx, nz)) return false;
        const i = this.index(nx, nz);
        if (this.blocked[i] === 1 || this.dynamic[i] === 1 || this.slope[i]! > 1.2) return false;
      }
    }
    return true;
  }
}
