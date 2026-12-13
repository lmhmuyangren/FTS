// 移动系统：路径跟随 + 分离力 + 地形贴合 + 卡住检测。
import type { SimContext } from './SimContext';
import { UnitState } from '../core/Types';
import { Config } from '../core/Config';
import { NavAgent } from '../nav/NavAgent';

const sep = { x: 0, z: 0 };

export function movementSystem(ctx: SimContext): void {
  const { world, paths, hash, grid } = ctx;
  const { unit, transform, velocity, combat, health, hero } = world;
  const dt = Config.FIXED_DT;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id)) continue;
    transform.savePrev(id);
    const kind = unit.kind[id]!;
    // 固定建筑与资源不移动
    if (kind >= 5 && kind <= 9) { velocity.vx[id] = 0; velocity.vz[id] = 0; continue; }

    let speed = world.unitDefs.find((d) => d.kind === kind)?.speed ?? 5;
    if (speed === 0) continue;
    // 减速状态效果
    if (combat.slow[id]! > 0) { speed *= 0.5; combat.slow[id] = Math.max(0, combat.slow[id]! - dt); }
    // 重寻路计时
    if (unit.repathTimer[id]! > 0) unit.repathTimer[id] = unit.repathTimer[id]! - dt;

    let dirX = 0, dirZ = 0;
    const path = paths[id];
    if (unit.hasMove[id] === 1 && path && unit.waypoint[id]! < path.length) {
      let wp = unit.waypoint[id]!;
      let tx = path.xs[wp]!, tz = path.zs[wp]!;
      let dx = tx - transform.px[id]!, dz = tz - transform.pz[id]!;
      while (dx * dx + dz * dz < 1.2 * 1.2 && wp < path.length - 1) {
        wp++; unit.waypoint[id] = wp;
        tx = path.xs[wp]!; tz = path.zs[wp]!;
        dx = tx - transform.px[id]!;
        dz = tz - transform.pz[id]!;
      }
      const len = Math.hypot(dx, dz);
      if (len > 1e-4) { dirX = dx / len; dirZ = dz / len; }
      // 卡住检测：几乎没动则计时，超时强制重寻路
      const moved = Math.hypot(velocity.vx[id]!, velocity.vz[id]!) * dt;
      if (moved < 0.02) unit.stuckTimer[id] = unit.stuckTimer[id]! + dt;
      else unit.stuckTimer[id] = 0;
      if (unit.stuckTimer[id]! > 2) { unit.stuckTimer[id] = 0; paths[id] = null; unit.repathTimer[id] = 0; }
    } else if (unit.state[id] === UnitState.Attacking && unit.target[id]! >= 0 && world.entities.isAlive(unit.target[id]!)) {
      // 追击目标：进入射程内则停下
      const tid = unit.target[id]!;
      const dx = transform.px[tid]! - transform.px[id]!, dz = transform.pz[tid]! - transform.pz[id]!;
      const dist = Math.hypot(dx, dz);
      if (dist > world.combat.range[id]! * 0.9 && dist > 1e-4) { dirX = dx / dist; dirZ = dz / dist; }
    } else if (unit.state[id] === UnitState.Harvesting || unit.state[id] === UnitState.Returning) {
      // 采集往返由 HarvestSystem 设置 hasMove/moveX，这里同样处理
      if (unit.hasMove[id] === 1 && !path) {
        const dx = unit.moveX[id]! - transform.px[id]!, dz = unit.moveZ[id]! - transform.pz[id]!;
        const dist = Math.hypot(dx, dz);
        if (dist > 1.5 && dist > 1e-4) { dirX = dx / dist; dirZ = dz / dist; }
        else unit.hasMove[id] = 0;
      }
    }

    // 分离力（局部避障）
    NavAgent.separation(world, hash, id, sep, 1.8);
    dirX += sep.x * 0.8; dirZ += sep.z * 0.8;
    const dl = Math.hypot(dirX, dirZ);
    if (dl > 1) { dirX /= dl; dirZ /= dl; }

    velocity.vx[id] = dirX * speed;
    velocity.vz[id] = dirZ * speed;
    const nx = transform.px[id]! + velocity.vx[id]! * dt;
    const nz = transform.pz[id]! + velocity.vz[id]! * dt;
    // 边界裁剪
    const lim = Config.MAP_EXTENT - 2;
    transform.px[id] = Math.max(-lim, Math.min(lim, nx));
    transform.pz[id] = Math.max(-lim, Math.min(lim, nz));
    transform.py[id] = grid.heightAt(transform.px[id]!, transform.pz[id]!);
    if (dirX !== 0 || dirZ !== 0) transform.yaw[id] = Math.atan2(dirX, dirZ);
    void health; void hero;
  }
}
