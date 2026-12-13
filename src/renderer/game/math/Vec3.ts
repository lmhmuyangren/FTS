// 三维向量：全部为原地操作（out 参数），热路径零分配。
import { Vec3Like } from '../core/Types';

export class Vec3 implements Vec3Like {
  constructor(
    public x = 0,
    public y = 0,
    public z = 0,
  ) {}

  set(x: number, y: number, z: number): this {
    this.x = x; this.y = y; this.z = z; return this;
  }
  copy(v: Vec3Like): this { this.x = v.x; this.y = v.y; this.z = v.z; return this; }
  clone(): Vec3 { return new Vec3(this.x, this.y, this.z); }
  add(v: Vec3Like): this { this.x += v.x; this.y += v.y; this.z += v.z; return this; }
  sub(v: Vec3Like): this { this.x -= v.x; this.y -= v.y; this.z -= v.z; return this; }
  addScaled(v: Vec3Like, s: number): this { this.x += v.x * s; this.y += v.y * s; this.z += v.z * s; return this; }
  scale(s: number): this { this.x *= s; this.y *= s; this.z *= s; return this; }
  lengthSq(): number { return this.x * this.x + this.y * this.y + this.z * this.z; }
  length(): number { return Math.sqrt(this.lengthSq()); }
  normalize(): this { const l = this.length(); return l > 1e-9 ? this.scale(1 / l) : this; }
  distanceTo(v: Vec3Like): number { const dx = this.x - v.x, dy = this.y - v.y, dz = this.z - v.z; return Math.sqrt(dx * dx + dy * dy + dz * dz); }
  distanceToSq(v: Vec3Like): number { const dx = this.x - v.x, dy = this.y - v.y, dz = this.z - v.z; return dx * dx + dy * dy + dz * dz; }
  /** XZ 平面距离（地面游戏常用）。 */
  distanceXZ(v: Vec3Like): number { const dx = this.x - v.x, dz = this.z - v.z; return Math.sqrt(dx * dx + dz * dz); }
  dot(v: Vec3Like): number { return this.x * v.x + this.y * v.y + this.z * v.z; }

  static lerp(out: Vec3, a: Vec3Like, b: Vec3Like, t: number): Vec3 {
    out.x = a.x + (b.x - a.x) * t;
    out.y = a.y + (b.y - a.y) * t;
    out.z = a.z + (b.z - a.z) * t;
    return out;
  }
  static subVectors(out: Vec3, a: Vec3Like, b: Vec3Like): Vec3 {
    out.x = a.x - b.x; out.y = a.y - b.y; out.z = a.z - b.z; return out;
  }
  static cross(out: Vec3, a: Vec3Like, b: Vec3Like): Vec3 {
    const x = a.y * b.z - a.z * b.y;
    const y = a.z * b.x - a.x * b.z;
    const z = a.x * b.y - a.y * b.x;
    out.x = x; out.y = y; out.z = z; return out;
  }
}
