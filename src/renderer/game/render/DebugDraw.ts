// 调试绘制：F3 面板数据（FPS/实体数/tick耗时）+ 路径线、网格线、选择框（Canvas2D 覆盖层另绘）。
import * as THREE from 'three';
import type { PathResult } from '../nav/AStar';

export interface DebugStats {
  fps: number;
  entities: number;
  tickMs: number;
  renderMs: number;
  drawCalls: number;
  visible: boolean;
}

export class DebugDraw {
  readonly stats: DebugStats = { fps: 0, entities: 0, tickMs: 0, renderMs: 0, drawCalls: 0, visible: false };
  private readonly lines: THREE.LineSegments;
  private readonly positions = new Float32Array(2000 * 6);
  private readonly geo: THREE.BufferGeometry;

  constructor() {
    this.geo = new THREE.BufferGeometry();
    this.geo.setAttribute('position', new THREE.BufferAttribute(this.positions, 3).setUsage(THREE.DynamicDrawUsage));
    const mat = new THREE.LineBasicMaterial({ color: 0x00ff00, transparent: true, opacity: 0.6 });
    this.lines = new THREE.LineSegments(this.geo, mat);
    this.lines.frustumCulled = false;
    this.lines.visible = false;
  }

  /** 绘制路径线（调试用，直接读取每单位路径缓冲）。 */
  drawPaths(paths: readonly PathResult[], _xs: Float32Array, _zs: Float32Array, count: number): void {
    let idx = 0;
    for (let p = 0; p < count && idx < 2000 * 6 - 6; p++) {
      const path = paths[p]!;
      if (path.length === 0) continue;
      for (let i = 0; i < path.length - 1 && idx < 2000 * 6 - 6; i++) {
        this.positions[idx++] = path.xs[i]!; this.positions[idx++] = 0.3; this.positions[idx++] = path.zs[i]!;
        this.positions[idx++] = path.xs[i + 1]!; this.positions[idx++] = 0.3; this.positions[idx++] = path.zs[i + 1]!;
      }
    }
    (this.geo.attributes['position'] as THREE.BufferAttribute).needsUpdate = true;
    this.geo.setDrawRange(0, idx / 3);
  }

  setVisible(on: boolean): void { this.lines.visible = on; this.stats.visible = on; }
  get object(): THREE.LineSegments { return this.lines; }
  dispose(): void { this.geo.dispose(); (this.lines.material as THREE.Material).dispose(); }
}
