// 粒子系统：用对象池 + Points 批量渲染冲击/爆炸/死亡效果，热路径零分配。
import * as THREE from 'three';
import type { FxSink } from '../systems/SimContext';
import { Rng } from '../core/Rng';

const MAX_PARTICLES = 2000;

/** 粒子系统旁路的模型化特效接收器（由 FxModelRenderer 实现）。 */
export interface ModelFxSink {
  onImpact(x: number, y: number, z: number): void;
  onExplosion(x: number, y: number, z: number, radius: number): void;
  onDeath(x: number, y: number, z: number): void;
  onTracer(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number): void;
}

export class ParticleSystem implements FxSink {
  readonly points: THREE.Points;
  private readonly positions = new Float32Array(MAX_PARTICLES * 3);
  private readonly colors = new Float32Array(MAX_PARTICLES * 3);
  private readonly vel = new Float32Array(MAX_PARTICLES * 3);
  private readonly life = new Float32Array(MAX_PARTICLES);
  private readonly rng = new Rng(42);
  private cursor = 0;
  private readonly geo: THREE.BufferGeometry;
  private readonly sprite: THREE.DataTexture;
  private modelFx: ModelFxSink | null = null;

  /** 旁路模型特效（爆炸/命中/曳光/死亡时同时驱动 FxModelRenderer）。 */
  setModelFx(sink: ModelFxSink | null): void { this.modelFx = sink; }

  /** 生成一张径向渐变圆形粒子贴图：默认 PointsMaterial 没有贴图会把每个粒子画成硬边方块（英雄越肩视角下尤其明显）。 */
  private static makeSpriteTexture(): THREE.DataTexture {
    const n = 64;
    const data = new Uint8Array(n * n * 4);
    const c = (n - 1) / 2;
    for (let y = 0; y < n; y++) {
      for (let x = 0; x < n; x++) {
        const d = Math.hypot(x - c, y - c) / c;
        const a = Math.max(0, 1 - d);
        const i = (y * n + x) * 4;
        data[i] = 255; data[i + 1] = 255; data[i + 2] = 255;
        data[i + 3] = Math.round(a * a * (3 - 2 * a) * 255);
      }
    }
    const tex = new THREE.DataTexture(data, n, n, THREE.RGBAFormat);
    tex.magFilter = THREE.LinearFilter;
    tex.minFilter = THREE.LinearFilter;
    tex.needsUpdate = true;
    return tex;
  }

  constructor() {
    this.geo = new THREE.BufferGeometry();
    this.geo.setAttribute('position', new THREE.BufferAttribute(this.positions, 3).setUsage(THREE.DynamicDrawUsage));
    this.geo.setAttribute('color', new THREE.BufferAttribute(this.colors, 3).setUsage(THREE.DynamicDrawUsage));
    this.sprite = ParticleSystem.makeSpriteTexture();
    const mat = new THREE.PointsMaterial({
      size: 0.5, map: this.sprite, vertexColors: true, transparent: true, opacity: 0.95,
      depthWrite: false, alphaTest: 0.02,
    });
    this.points = new THREE.Points(this.geo, mat);
    this.points.frustumCulled = false;
  }

  private emit(x: number, y: number, z: number, color: number, count: number, speed: number, spread: number): void {
    const c = new THREE.Color(color);
    for (let k = 0; k < count; k++) {
      const i = this.cursor;
      this.cursor = (this.cursor + 1) % MAX_PARTICLES;
      const i3 = i * 3;
      this.positions[i3] = x; this.positions[i3 + 1] = y; this.positions[i3 + 2] = z;
      this.vel[i3] = (this.rng.next() - 0.5) * speed;
      this.vel[i3 + 1] = this.rng.range(0.2, 1) * speed;
      this.vel[i3 + 2] = (this.rng.next() - 0.5) * speed;
      this.colors[i3] = c.r; this.colors[i3 + 1] = c.g; this.colors[i3 + 2] = c.b;
      this.life[i] = this.rng.range(0.3, 0.8) + spread;
    }
  }

  spawnImpact(x: number, y: number, z: number, color: number): void {
    this.emit(x, y, z, color, 6, 4, 0);
    this.modelFx?.onImpact(x, y, z);
  }
  spawnExplosion(x: number, y: number, z: number, radius: number): void {
    this.emit(x, y, z, 0xff6600, 20, 6 + radius, 0.5);
    this.modelFx?.onExplosion(x, y, z, radius);
  }
  spawnDeath(x: number, y: number, z: number, color: number): void {
    this.emit(x, y, z, color, 12, 3, 0.2);
    this.modelFx?.onDeath(x, y, z);
  }
  spawnTracer(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, color: number): void {
    // 曳光：沿线段采样几个粒子
    const steps = 5;
    for (let i = 0; i <= steps; i++) {
      const t = i / steps;
      this.emit(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t, color, 1, 0.2, 0);
    }
    this.modelFx?.onTracer(x0, y0, z0, x1, y1, z1);
  }

  update(dt: number): void {
    for (let i = 0; i < MAX_PARTICLES; i++) {
      if (this.life[i]! <= 0) continue;
      const i3 = i * 3;
      this.life[i] = this.life[i]! - dt;
      this.positions[i3] = this.positions[i3]! + this.vel[i3]! * dt;
      this.positions[i3 + 1] = this.positions[i3 + 1]! + this.vel[i3 + 1]! * dt;
      this.positions[i3 + 2] = this.positions[i3 + 2]! + this.vel[i3 + 2]! * dt;
      this.vel[i3 + 1] = this.vel[i3 + 1]! - 9.8 * dt;
      if (this.life[i]! <= 0) { this.positions[i3 + 1] = -1000; }
    }
    (this.geo.attributes['position'] as THREE.BufferAttribute).needsUpdate = true;
    (this.geo.attributes['color'] as THREE.BufferAttribute).needsUpdate = true;
  }

  /** 上下文恢复后强制重传粒子缓冲。 */
  invalidate(): void {
    this.geo.attributes['position']!.needsUpdate = true;
    this.geo.attributes['color']!.needsUpdate = true;
  }

  dispose(): void {
    this.geo.dispose();
    (this.points.material as THREE.Material).dispose();
    this.sprite.dispose();
  }
}
