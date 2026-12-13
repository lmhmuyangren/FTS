// 4x4 矩阵：列主序（与 Three.js 一致），原地运算。
export class Mat4 {
  readonly e: Float32Array = new Float32Array(16);
  constructor() { this.identity(); }
  identity(): this {
    const e = this.e;
    e.fill(0); e[0] = 1; e[5] = 1; e[10] = 1; e[15] = 1;
    return this;
  }
  copy(m: Mat4): this { this.e.set(m.e); return this; }
  /** 平移 * 旋转 * 缩放（简化：仅 Y 轴旋转 + 非均匀缩放），用于实例矩阵。 */
  compose(x: number, y: number, z: number, yaw: number, sx: number, sy: number, sz: number): this {
    const c = Math.cos(yaw), s = Math.sin(yaw), e = this.e;
    e[0] = c * sx; e[1] = 0;   e[2] = -s * sx; e[3] = 0;
    e[4] = 0;    e[5] = sy;  e[6] = 0;         e[7] = 0;
    e[8] = s * sz; e[9] = 0;  e[10] = c * sz;  e[11] = 0;
    e[12] = x;   e[13] = y;  e[14] = z;        e[15] = 1;
    return this;
  }
}
