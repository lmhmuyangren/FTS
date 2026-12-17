import { describe, expect, it } from 'vitest';
import type { MapDef } from '../../src/renderer/game/data/DataTypes';
import { PROP_IDS, buildPropLayout, type PropId } from '../../src/renderer/game/render/PropLayout';
import arena from '../../src/renderer/game/data/maps/arena01.json';

const map = arena as MapDef;

describe('确定性道具布局', () => {
  it('同一地图重复构建得到完全一致的结果', () => {
    expect(buildPropLayout(map)).toEqual(buildPropLayout(map));
  });

  it('每个不可见障碍对应一个逻辑掩体区，并用多个真实比例道具组成掩体组', () => {
    const layout = buildPropLayout(map, 0);
    expect(layout.covers).toHaveLength(map.obstacles.length);
    expect(layout.props.length).toBeGreaterThanOrEqual(map.obstacles.length * 2);
    for (let i = 0; i < layout.covers.length; i++) {
      const zone = layout.covers[i]!;
      const obstacle = map.obstacles[i]!;
      expect(zone.x).toBe(obstacle.x);
      expect(zone.z).toBe(obstacle.z);
      expect(zone.radius).toBeGreaterThan(0);
      expect(zone.radius).toBeLessThan(obstacle.radius);
      // 大障碍至少 4 件、小障碍至少 2 件，且都贴着障碍边缘。
      const cluster = layout.props.filter(
        (p) => p.cover && (p.x - obstacle.x) ** 2 + (p.z - obstacle.z) ** 2 < (obstacle.radius + 4) ** 2,
      );
      expect(cluster.length).toBeGreaterThanOrEqual(obstacle.radius >= 7 ? 4 : 2);
      for (const p of cluster) {
        expect(PROP_IDS).toContain(p.model as PropId);
        // 写实约束：单件道具不能被放大成巨墙（旧实现会到 14 米）。
        expect(p.diameter).toBeGreaterThan(2);
        expect(p.diameter).toBeLessThan(5);
      }
    }
  });

  it('装饰道具避开出生点、资源点、导航障碍与掩体组', () => {
    const layout = buildPropLayout(map, 22);
    const decor = layout.props.filter((p) => !p.cover);
    expect(decor).toHaveLength(22);
    for (const p of decor) {
      for (const s of [map.playerStart, map.enemyStart]) {
        expect((p.x - s.x) ** 2 + (p.z - s.z) ** 2).toBeGreaterThanOrEqual(18 ** 2);
      }
      for (const nodes of [map.crystalNodes, map.energyNodes]) {
        for (const n of nodes) {
          expect((p.x - n.x) ** 2 + (p.z - n.z) ** 2).toBeGreaterThanOrEqual(11 ** 2);
        }
      }
      for (const o of map.obstacles) {
        expect((p.x - o.x) ** 2 + (p.z - o.z) ** 2)
          .toBeGreaterThanOrEqual((o.radius + Math.max(4, p.diameter * 0.6)) ** 2);
      }
    }
  });

  it('布局只含合法模型 id、有限坐标与朝向', () => {
    const layout = buildPropLayout(map, 12);
    for (const p of layout.props) {
      expect(PROP_IDS).toContain(p.model as PropId);
      expect(Number.isFinite(p.x)).toBe(true);
      expect(Number.isFinite(p.z)).toBe(true);
      expect(p.yaw).toBeGreaterThanOrEqual(0);
      expect(p.yaw).toBeLessThan(Math.PI * 2 + 0.01);
      expect(p.diameter).toBeGreaterThan(0);
    }
  });
});
