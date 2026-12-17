// 单元测试：设置规范化与战争迷雾三态。
import { describe, it, expect } from 'vitest';
import { DEFAULT_SETTINGS, normalizeSettings } from '../../src/renderer/game/ui/Settings';
import { World, spawnEntity } from '../../src/renderer/game/core/World';
import { VisionState, visionSystem } from '../../src/renderer/game/systems/VisionSystem';
import { Config } from '../../src/renderer/game/core/Config';
import { EntityKind, Team } from '../../src/renderer/game/core/Types';
import type { UnitDef } from '../../src/renderer/game/data/DataTypes';

const def: UnitDef = {
  id: 's', name: 's', kind: EntityKind.Soldier, hp: 100, armorType: 1,
  damage: 0, range: 0, cooldown: 1, attackType: 1, splash: 0, slow: 0,
  projectile: false, projectileSpeed: 0, vision: 30, speed: 5,
  size: { x: 1, y: 1, z: 1 }, costCrystal: 10, costEnergy: 0, supply: 1, buildTime: 5, color: 0,
};

describe('设置规范化', () => {
  it('空值/脏数据回退默认设置', () => {
    expect(normalizeSettings(null)).toEqual(DEFAULT_SETTINGS);
    const s = normalizeSettings({
      quality: 'ultra', volume: Number.NaN, language: 'fr', difficulty: 'nightmare', faction: 42,
    });
    expect(s.quality).toBe('medium');
    expect(s.volume).toBe(DEFAULT_SETTINGS.volume);
    expect(s.language).toBe('zh');
    expect(s.difficulty).toBe('normal');
    expect(s.faction).toBe('alliance');
  });

  it('合法值与音量裁剪', () => {
    const s = normalizeSettings({
      quality: 'high', volume: 9, language: 'en', difficulty: 'hard', faction: 'legion',
    });
    expect(s).toEqual({ quality: 'high', volume: 1, language: 'en', difficulty: 'hard', faction: 'legion', mapId: 'arena01' });
    expect(normalizeSettings({ mapId: 'arena02' }).mapId).toBe('arena02');
    expect(normalizeSettings({ mapId: '../../etc' }).mapId).toBe('arena01');
    expect(normalizeSettings({ volume: -3 }).volume).toBe(0);
    expect(normalizeSettings({ volume: 0.25 }).volume).toBe(0.25);
  });
});

describe('战争迷雾三态', () => {
  it('视野内=2，离开后变为已探索=1，远处=0', () => {
    const w = new World(1);
    const vision = new VisionState();
    const id = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x: 0, z: 0, def });
    w.vision.radius[id] = 30;
    // 累积 >0.2s 触发一次视野刷新。
    visionSystem(w, vision, Config.FIXED_DT);
    visionSystem(w, vision, 0.25);
    const [cx, cz] = vision.worldToCell(0, 0);
    expect(vision.visible[cz * Config.FOG_GRID + cx]).toBe(2);
    expect(vision.explored[cz * Config.FOG_GRID + cx]).toBe(1);
    expect(vision.isVisible(0, 0)).toBe(true);

    // 走出视野：原位置应保留“已探索”，不再“当前可见”。
    w.transform.px[id] = 200; w.transform.pz[id] = 200;
    visionSystem(w, vision, 0.25);
    expect(vision.visible[cz * Config.FOG_GRID + cx]).toBe(0);
    expect(vision.explored[cz * Config.FOG_GRID + cx]).toBe(1);
    expect(vision.isVisible(0, 0)).toBe(false);

    // 地图角落从未探索。
    const [farX, farZ] = vision.worldToCell(-Config.MAP_EXTENT + 1, -Config.MAP_EXTENT + 1);
    expect(vision.visible[farZ * Config.FOG_GRID + farX]).toBe(0);
    expect(vision.explored[farZ * Config.FOG_GRID + farX]).toBe(0);
  });
});
