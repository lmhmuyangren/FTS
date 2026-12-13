// 轴对齐包围盒：用于框选、碰撞和空间查询。
import { Vec3Like } from '../core/Types';

export class AABB {
  constructor(
    public minX = 0, public minY = 0, public minZ = 0,
    public maxX = 0, public maxY = 0, public maxZ = 0,
  ) {}
  set(minX: number, minY: number, minZ: number, maxX: number, maxY: number, maxZ: number): this {
    this.minX = minX; this.minY = minY; this.minZ = minZ;
    this.maxX = maxX; this.maxY = maxY; this.maxZ = maxZ; return this;
  }
  /** 从屏幕框选的两个世界地面点构造（Y 忽略）。 */
  fromGroundPoints(a: Vec3Like, b: Vec3Like): this {
    this.minX = Math.min(a.x, b.x); this.maxX = Math.max(a.x, b.x);
    this.minZ = Math.min(a.z, b.z); this.maxZ = Math.max(a.z, b.z);
    this.minY = -Infinity; this.maxY = Infinity; return this;
  }
  contains(p: Vec3Like): boolean {
    return p.x >= this.minX && p.x <= this.maxX && p.z >= this.minZ && p.z <= this.maxZ;
  }
  intersects(o: AABB): boolean {
    return this.minX <= o.maxX && this.maxX >= o.minX &&
           this.minZ <= o.maxZ && this.maxZ >= o.minZ &&
           this.minY <= o.maxY && this.maxY >= o.minY;
  }
}
