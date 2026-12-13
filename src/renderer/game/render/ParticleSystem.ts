// 粒子系统：用对象池 + Points 批量渲染冲击/爆炸/死亡效果，热路径零分配。
import * as THREE from 'three';
import type { FxSink } from '../systems/SimContext';
import { Rng } from '../core/Rng';

const MAX_PARTICLES = 2000;

export class ParticleSystem implements FxSink {
  readonly points: THREE.Points;
  private readonly positions = new Float32Array(MAX_PARTICLES * 3);
  private readonly colors = new Float32Array(MAX_PARTICLES * 3);
  private readonly vel = new Float32Array(MAX_PARTICLES * 3);
  private readonly life = new Float32Array(MAX_PARTICLES);
  private readonly rng = new Rng(42);
  private cursor = 0;
  private readonly geo: THREE.BufferGeometry;

  constructor() {
    this.geo = new THREE.BufferGeometry();
    this.geo.setAttribute('position', new THREE.BufferAttribute(this.positions, 3).setUsage(THREE.DynamicDrawUsage));
    this.geo.setAttribute('color', new THREE.BufferAttribute(this.colors, 3).setUsage(THREE.DynamicDrawUsage));
    const mat = new THREE.PointsMaterial({ size: 0.5, vertexColors: true, transparent: true, opacity: 0.9, depthWrite: false });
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

  spawnImpact(x: number, y: number, z: number, color: number): void { this.emit(x, y, z, color, 6, 4, 0); }
  spawnExplosion(x: number, y: number, z: number, radius: number): void {
    this.emit(x, y, z, 0xff6600, 20, 6 + radius, 0.5);
  }
  spawnDeath(x: number, y: number, z: number, color: number): void { this.emit(x, y, z, color, 12, 3, 0.2); }
  spawnTracer(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, color: number): void {
    // 曳光：沿线段采样几个粒子
    const steps = 5;
    for (let i = 0; i <= steps; i++) {
      const t = i / steps;
      this.emit(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t, color, 1, 0.2, 0);
    }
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

  dispose(): void { this.geo.dispose(); (this.points.material as THREE.Material).dispose(); }
}
