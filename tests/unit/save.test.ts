// 单元测试：存档往返（序列化 -> 反序列化 -> 状态一致）。
import { describe, it, expect } from 'vitest';
import { World, spawnEntity, spawnResource } from '../../src/renderer/game/core/World';
import { serialize, deserialize, parseSnapshot } from '../../src/renderer/game/save/SnapshotSerializer';
import { EntityKind, Team, ResourceKind } from '../../src/renderer/game/core/Types';
import type { UnitDef } from '../../src/renderer/game/data/DataTypes';

const fakeDef: UnitDef = {
  id: 's', name: 's', kind: EntityKind.Soldier, hp: 100, armorType: 1,
  damage: 10, range: 10, cooldown: 1, attackType: 1, splash: 0, slow: 0,
  projectile: false, projectileSpeed: 0, vision: 10, speed: 5,
  size: { x: 1, y: 1, z: 1 }, costCrystal: 10, costEnergy: 0, supply: 1, buildTime: 5, color: 0,
};

describe('存档往返', () => {
  it('实体与资源状态完整还原', () => {
    const w = new World(42);
    w.unitDefs = [fakeDef];
    const id = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x: 12.5, z: -7.25, def: fakeDef });
    const r = spawnResource(w, ResourceKind.Crystal, 3, 4, 500);
    w.transform.px[id] = 30; w.health.hp[id] = 55;
    w.resource.amount[r] = 123;
    w.player.crystal = 777;
    // 生产队列与英雄弹药/换弹计时也要往返一致。
    w.production.queueLen[id] = 2;
    w.production.queue[id * 8] = EntityKind.Soldier;
    w.production.queue[id * 8 + 1] = EntityKind.Worker;
    w.production.timer[id] = 1.25;
    w.hero.ammo[id] = 7; w.hero.reloadTimer[id] = 0.5; w.hero.skillQ[id] = 3;
    const snap = serialize(w, 12.34, 56);
    const json = JSON.parse(JSON.stringify(snap));
    // 读档校验管道应接受自产快照。
    expect(parseSnapshot(JSON.stringify(snap))).not.toBeNull();

    const w2 = new World();
    w2.unitDefs = [fakeDef];
    deserialize(w2, json);
    expect(w2.entities.isAlive(id)).toBe(true);
    expect(w2.transform.px[id]).toBeCloseTo(30, 3);
    expect(w2.health.hp[id]).toBeCloseTo(55, 3);
    expect(w2.resource.amount[r]).toBeCloseTo(123, 3);
    expect(w2.player.crystal).toBe(777);
    expect(w2.production.queueLen[id]).toBe(2);
    expect(w2.production.queue[id * 8]).toBe(EntityKind.Soldier);
    expect(w2.production.queue[id * 8 + 1]).toBe(EntityKind.Worker);
    expect(w2.production.timer[id]).toBeCloseTo(1.25, 5);
    expect(w2.hero.ammo[id]).toBe(7);
    expect(w2.hero.reloadTimer[id]).toBeCloseTo(0.5, 5);
    expect(w2.hero.skillQ[id]).toBeCloseTo(3, 5);
    expect(w2.rng.getState()).toEqual(snap.seed);
  });

  it('RNG 状态在存档后继续一致', () => {
    const w = new World(88);
    const snap = serialize(w, 0, 0);
    const w2 = new World();
    deserialize(w2, snap);
    expect(w2.rng.nextUint()).toBe(w.rng.nextUint());
  });
});
