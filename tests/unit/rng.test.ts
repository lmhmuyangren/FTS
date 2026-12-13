// 单元测试：确定性 RNG（xorshift128）。
import { describe, it, expect } from 'vitest';
import { Rng } from '../../src/renderer/game/core/Rng';

describe('Rng 确定性', () => {
  it('相同种子产生相同序列', () => {
    const a = new Rng(12345), b = new Rng(12345);
    for (let i = 0; i < 100; i++) expect(a.nextUint()).toBe(b.nextUint());
  });
  it('不同种子产生不同序列', () => {
    const a = new Rng(1), b = new Rng(2);
    expect(a.nextUint()).not.toBe(b.nextUint());
  });
  it('状态可导出并恢复', () => {
    const a = new Rng(999);
    for (let i = 0; i < 10; i++) a.next();
    const state = a.getState();
    const b = new Rng();
    b.setState(state);
    expect(a.nextUint()).toBe(b.nextUint());
  });
  it('范围在 [0,1)', () => {
    const r = new Rng(7);
    for (let i = 0; i < 1000; i++) { const v = r.next(); expect(v).toBeGreaterThanOrEqual(0); expect(v).toBeLessThan(1); }
  });
});
