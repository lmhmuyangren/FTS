// 单元测试：ECS 实体增删与槽位复用。
import { describe, it, expect } from 'vitest';
import { EntityStore } from '../../src/renderer/game/core/ECS';
import { Config } from '../../src/renderer/game/core/Config';

describe('ECS EntityStore', () => {
  it('创建实体并标记存活', () => {
    const store = new EntityStore();
    const id = store.create();
    expect(id).toBeGreaterThanOrEqual(0);
    expect(store.isAlive(id)).toBe(true);
    expect(store.countAlive).toBe(1);
  });

  it('销毁实体后可复用同一 id 且 generation 递增', () => {
    const store = new EntityStore();
    const id = store.create();
    const gen = store.getGeneration(id);
    store.destroy(id);
    expect(store.isAlive(id)).toBe(false);
    expect(store.getGeneration(id)).toBe(gen + 1);
    const reused = store.create();
    expect(reused).toBe(id);
    expect(store.countAlive).toBe(1);
  });

  it('容量上限保护', () => {
    const store = new EntityStore();
    for (let i = 0; i < Config.MAX_ENTITIES; i++) expect(store.create()).toBeGreaterThanOrEqual(0);
    expect(store.create()).toBe(-1);
  });

  it('指定 id 创建（存档还原）', () => {
    const store = new EntityStore();
    expect(store.createWithId(5)).toBe(5);
    expect(store.isAlive(5)).toBe(true);
    expect(store.createWithId(5)).toBe(-1);
  });
});
