// 单元测试：流场一致性（距离场单调、方向指向目标）。
import { describe, it, expect } from 'vitest';
import { Grid } from '../../src/renderer/game/nav/Grid';
import { FlowField } from '../../src/renderer/game/nav/FlowField';
import type { MapDef } from '../../src/renderer/game/data/DataTypes';

const emptyMap: MapDef = {
  id: 't', name: 't', size: 256, seed: 1, heightScale: 0,
  playerStart: { x: 0, z: 0 }, enemyStart: { x: 0, z: 0 },
  crystalNodes: [], energyNodes: [], obstacles: [], lighting: { ambient: 1, sunIntensity: 1 },
};

describe('流场寻路', () => {
  it('目标格距离为 0，距离场向外递增', () => {
    const grid = new Grid(); grid.build(emptyMap);
    const flow = new FlowField(grid);
    expect(flow.build(0, 0)).toBe(true);
    const goal = grid.index(grid.worldToCellX(0), grid.worldToCellZ(0));
    expect(flow.distance[goal]).toBe(0);
    // 目标的邻格距离应 > 0
    const gx = grid.worldToCellX(0), gz = grid.worldToCellZ(0);
    expect(flow.distance[grid.index(gx + 1, gz)]!).toBeGreaterThan(0);
    expect(flow.distance[grid.index(gx + 2, gz)]!).toBeGreaterThan(flow.distance[grid.index(gx + 1, gz)]!);
  });

  it('相同目标构建结果一致（缓存）', () => {
    const grid = new Grid(); grid.build(emptyMap);
    const flow = new FlowField(grid);
    flow.build(10, 10);
    const d = flow.distance.slice();
    expect(flow.build(10, 10)).toBe(true);
    expect(flow.distance).toEqual(d);
  });

  it('方向场指向距离减小方向', () => {
    const grid = new Grid(); grid.build(emptyMap);
    const flow = new FlowField(grid);
    flow.build(0, 0);
    const x = 10, z = 0;
    const dir = flow.directionAt(x, z);
    expect(Number.isFinite(dir)).toBe(true);
    // 从 (10,0) 指向 (0,0) 应为 -X 方向（PI）
    expect(Math.abs(dir)).toBeGreaterThan(Math.PI / 2);
  });
});
