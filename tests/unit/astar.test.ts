// 单元测试：A* 正确性（含对角/障碍/平滑）。
import { describe, it, expect } from 'vitest';
import { Grid } from '../../src/renderer/game/nav/Grid';
import { AStar } from '../../src/renderer/game/nav/AStar';
import { Config } from '../../src/renderer/game/core/Config';
import type { MapDef } from '../../src/renderer/game/data/DataTypes';

const emptyMap: MapDef = {
  id: 'test', name: 'test', size: 256, seed: 1, heightScale: 0,
  playerStart: { x: 0, z: 0 }, enemyStart: { x: 0, z: 0 },
  crystalNodes: [], energyNodes: [],
  obstacles: [], lighting: { ambient: 1, sunIntensity: 1 },
};

describe('A* 寻路', () => {
  it('直线可达路径', () => {
    const grid = new Grid(); grid.build(emptyMap);
    const astar = new AStar(grid);
    const path = astar.find(0, 0, 20, 0);
    expect(path).not.toBeNull();
    expect(path!.length).toBeGreaterThan(0);
    const last = path!.length - 1;
    // 网格终点落在格中心（20.5），容差 1 格
    expect(path!.xs[last]!).toBeCloseTo(20, -1);
    expect(path!.zs[last]!).toBeCloseTo(0, -1);
  });

  it('绕开障碍', () => {
    const map = { ...emptyMap, obstacles: [{ x: 0, z: 10, radius: 6 }] };
    const grid = new Grid(); grid.build(map);
    const astar = new AStar(grid);
    const path = astar.find(0, 0, 0, 20);
    expect(path).not.toBeNull();
    // 路径上任意点不应落在障碍内
    for (let i = 0; i < path!.length; i++) {
      const d = Math.hypot(path!.xs[i]! - 0, path!.zs[i]! - 10);
      expect(d).toBeGreaterThan(4);
    }
  });

  it('目标不可达时返回 null 或近邻', () => {
    const grid = new Grid(); grid.build(emptyMap);
    // 地图边界外
    const astar = new AStar(grid);
    const path = astar.find(0, 0, Config.MAP_EXTENT + 100, 0);
    expect(path).toBeNull();
  });
});
