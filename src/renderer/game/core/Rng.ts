// 可播种确定性随机数生成器：xorshift128（禁止 Math.random）。
export class Rng {
  private x = 0;
  private y = 0;
  private z = 0;
  private w = 0;

  constructor(seed = 0x9e3779b9) { this.seed(seed); }

  seed(seed: number): void {
    // 使用 splitmix32 把单 seed 扩展成 4 个非零状态字。
    let s = seed >>> 0;
    const next = (): number => {
      s = (s + 0x9e3779b9) >>> 0;
      let t = s;
      t = Math.imul(t ^ (t >>> 16), 0x21f0aaad) >>> 0;
      t = Math.imul(t ^ (t >>> 15), 0x735a2d97) >>> 0;
      return (t ^ (t >>> 15)) >>> 0;
    };
    this.x = next() || 1; this.y = next() || 1;
    this.z = next() || 1; this.w = next() || 1;
  }

  /** xorshift128：返回 [0, 2^32) 的无符号整数。 */
  nextUint(): number {
    let t = this.x;
    t ^= t << 11; t >>>= 0;
    t ^= t >>> 8;
    this.x = this.y; this.y = this.z; this.z = this.w;
    this.w = (this.w ^ t ^ (this.w >>> 19) ^ (t << 8)) >>> 0;
    return this.w;
  }

  /** [0,1) 浮点。 */
  next(): number { return this.nextUint() / 4294967296; }
  /** [min,max) 浮点。 */
  range(min: number, max: number): number { return min + this.next() * (max - min); }
  /** [min,max] 整数。 */
  int(min: number, max: number): number { return min + (this.nextUint() % (max - min + 1)); }
  /** 概率判定。 */
  chance(p: number): boolean { return this.next() < p; }

  /** 导出状态用于存档。 */
  getState(): [number, number, number, number] { return [this.x, this.y, this.z, this.w]; }
  /** 从存档恢复状态。 */
  setState(s: readonly [number, number, number, number]): void {
    this.x = s[0]; this.y = s[1]; this.z = s[2]; this.w = s[3];
  }
}
