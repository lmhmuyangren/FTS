// 动画系统：基于移动的腿部摆动相位 + 受击闪烁（数据驱动给渲染层）。
import type { World } from '../core/World';
import { Config } from '../core/Config';
import { Frustum } from '../math/Frustum';
import { Vec3 } from '../math/Vec3';
import type { Camera } from 'three';

const _probe = new Vec3();

export class AnimationState {
  readonly phase = new Float32Array(Config.MAX_ENTITIES);
  readonly hitFlash = new Float32Array(Config.MAX_ENTITIES);
}

/** 仅更新可见单位动画（视锥剔除 + 距离 LOD）。 */
export function animationSystem(
  world: World, state: AnimationState, dt: number, frustum: Frustum, camera: Camera,
): void {
  const { transform, velocity, unit } = world;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id)) continue;
    if (state.hitFlash[id]! > 0) state.hitFlash[id] = Math.max(0, state.hitFlash[id]! - dt * 3);
    // 距离 LOD：远处单位跳过动画相位更新
    const dx = transform.px[id]! - camera.position.x;
    const dz = transform.pz[id]! - camera.position.z;
    if (dx * dx + dz * dz > 120 * 120) continue;
    _probe.set(transform.px[id]!, transform.py[id]!, transform.pz[id]!);
    if (!frustum.intersectsSphere(_probe, 2)) continue;
    const speed = Math.hypot(velocity.vx[id]!, velocity.vz[id]!);
    if (speed > 0.1) state.phase[id] = state.phase[id]! + dt * speed * 1.5;
    void unit;
  }
}
