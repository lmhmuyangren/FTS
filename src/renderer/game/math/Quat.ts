// 四元数：用于相机朝向插值与单位朝向平滑。
import { Vec3Like } from '../core/Types';

export class Quat {
  constructor(public x = 0, public y = 0, public z = 0, public w = 1) {}
  set(x: number, y: number, z: number, w: number): this { this.x = x; this.y = y; this.z = z; this.w = w; return this; }
  setFromAxisAngle(axis: Vec3Like, angle: number): this {
    const h = angle * 0.5, s = Math.sin(h);
    this.x = axis.x * s; this.y = axis.y * s; this.z = axis.z * s; this.w = Math.cos(h);
    return this;
  }
  copy(q: Quat): this { this.x = q.x; this.y = q.y; this.z = q.z; this.w = q.w; return this; }
  /** 球面线性插值（原地）。 */
  slerp(a: Quat, b: Quat, t: number): this {
    let cos = a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w;
    let bx = b.x, by = b.y, bz = b.z, bw = b.w;
    if (cos < 0) { cos = -cos; bx = -bx; by = -by; bz = -bz; bw = -bw; }
    let s0: number, s1: number;
    if (cos > 0.9995) { s0 = 1 - t; s1 = t; }
    else {
      const theta = Math.acos(cos), sin = Math.sin(theta);
      s0 = Math.sin((1 - t) * theta) / sin; s1 = Math.sin(t * theta) / sin;
    }
    this.x = s0 * a.x + s1 * bx; this.y = s0 * a.y + s1 * by;
    this.z = s0 * a.z + s1 * bz; this.w = s0 * a.w + s1 * bw;
    return this;
  }
}
