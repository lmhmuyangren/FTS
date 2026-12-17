// 移动系统：路径跟随 + 分离力 + 地形贴合 + 卡住检测。
import type { SimContext } from './SimContext';
import { EntityKind, UnitState, Team } from '../core/Types';
import { Config } from '../core/Config';
import { isAirKind } from '../core/Kinds';
import { NavAgent } from '../nav/NavAgent';

const sep = { x: 0, z: 0 };

export function movementSystem(ctx: SimContext): void {
  const { world, paths, hash, grid, flow } = ctx;
  const { unit, transform, velocity, combat } = world;
  const dt = Config.FIXED_DT;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id)) continue;
    const kind = unit.kind[id]!;
    // 玩家英雄在越肩模式下由 HeroController 直接控制位置/朝向：
    // 只做地形贴合，跳过路径/分离力，避免把玩家输入推回去。
    const controlledHero = kind === EntityKind.Hero && world.heroControlled && unit.team[id] === Team.Player;
    if (!controlledHero) transform.savePrev(id);
    // 固定建筑与资源不移动
    // 固定建筑/资源/工事（定义速度=0）不移动；不用枚举区间判断，新建筑与工事追加在枚举末尾。
    const baseSpeed = world.speedByKind[kind]!;
    if (baseSpeed <= 0) { velocity.vx[id] = 0; velocity.vz[id] = 0; continue; }
    if (controlledHero) {
      transform.py[id] = grid.heightAt(transform.px[id]!, transform.pz[id]!);
      continue;
    }

    let speed = baseSpeed;
    // 空军单位（直升机）：直线飞行、悬停在地形上方 AIR_ALTITUDE 米，不参与地面寻路/分离力/掩体。
    if (isAirKind(kind)) {
      let ax = 0, az = 0;
      const path = paths[id]!;
      if (unit.hasMove[id] === 1) {
        const dx = unit.moveX[id]! - transform.px[id]!, dz = unit.moveZ[id]! - transform.pz[id]!;
        const d2 = dx * dx + dz * dz;
        if (d2 < 2.25) {
          unit.hasMove[id] = 0; unit.flowMode[id] = 0; path.length = 0;
          if (unit.state[id] === UnitState.Moving || unit.state[id] === UnitState.AttackMove) unit.state[id] = UnitState.Idle;
        } else {
          const inv = 1 / Math.sqrt(d2); ax = dx * inv; az = dz * inv;
        }
      } else if (unit.state[id] === UnitState.Attacking && unit.target[id]! >= 0 && world.entities.isAlive(unit.target[id]!)) {
        const tid = unit.target[id]!;
        const dx = transform.px[tid]! - transform.px[id]!, dz = transform.pz[tid]! - transform.pz[id]!;
        const dist = Math.hypot(dx, dz);
        if (dist > world.combat.range[id]! * 0.85 && dist > 1e-4) { ax = dx / dist; az = dz / dist; }
      }
      velocity.vx[id] = ax * speed; velocity.vz[id] = az * speed;
      const lim = Config.MAP_EXTENT - 2;
      transform.px[id] = Math.max(-lim, Math.min(lim, transform.px[id]! + velocity.vx[id]! * dt));
      transform.pz[id] = Math.max(-lim, Math.min(lim, transform.pz[id]! + velocity.vz[id]! * dt));
      transform.py[id] = grid.heightAt(transform.px[id]!, transform.pz[id]!) + Config.AIR_ALTITUDE;
      if (ax !== 0 || az !== 0) transform.yaw[id] = Math.atan2(ax, az);
      continue;
    }
    // 减速状态效果
    if (combat.slow[id]! > 0) { speed *= 0.5; combat.slow[id] = Math.max(0, combat.slow[id]! - dt); }
    // 重寻路计时
    if (unit.repathTimer[id]! > 0) unit.repathTimer[id] = unit.repathTimer[id]! - dt;

    let dirX = 0, dirZ = 0;
    const path = paths[id]!;
    if (unit.hasMove[id] === 1 && unit.flowMode[id] === 1) {
      // 大部队共享流场：只读取一次方向，不进行单位级 A*。
      const tx = unit.moveX[id]!, tz = unit.moveZ[id]!;
      const dx = tx - transform.px[id]!, dz = tz - transform.pz[id]!;
      if (dx * dx + dz * dz < 2.25) {
        unit.hasMove[id] = 0; unit.flowMode[id] = 0; path.length = 0;
        if (unit.state[id] === UnitState.Moving || unit.state[id] === UnitState.AttackMove) unit.state[id] = UnitState.Idle;
      } else {
        const angle = flow.directionAt(transform.px[id]!, transform.pz[id]!);
        if (Number.isFinite(angle)) { dirX = Math.sin(angle); dirZ = Math.cos(angle); }
        else if (dx * dx + dz * dz > 1e-4) {
          const inv = 1 / Math.hypot(dx, dz); dirX = dx * inv; dirZ = dz * inv;
        }
      }
    } else if (unit.hasMove[id] === 1 && path.length > 0 && unit.waypoint[id]! < path.length) {
      let wp = unit.waypoint[id]!;
      let tx = path.xs[wp]!, tz = path.zs[wp]!;
      let dx = tx - transform.px[id]!, dz = tz - transform.pz[id]!;
      while (dx * dx + dz * dz < 1.2 * 1.2 && wp < path.length - 1) {
        wp++; unit.waypoint[id] = wp;
        tx = path.xs[wp]!; tz = path.zs[wp]!;
        dx = tx - transform.px[id]!;
        dz = tz - transform.pz[id]!;
      }
      // 已抵达最后一个路径点：停止并清空路径，避免朝旧目标持续滑步。
      const lastDx = path.xs[path.length - 1]! - transform.px[id]!;
      const lastDz = path.zs[path.length - 1]! - transform.pz[id]!;
      if (lastDx * lastDx + lastDz * lastDz < 1.5 * 1.5) {
        unit.hasMove[id] = 0; unit.flowMode[id] = 0; path.length = 0;
        dirX = 0; dirZ = 0;
        if (unit.state[id] === UnitState.Moving || unit.state[id] === UnitState.AttackMove) unit.state[id] = UnitState.Idle;
      } else {
        const len = Math.hypot(dx, dz);
        if (len > 1e-4) { dirX = dx / len; dirZ = dz / len; }
      }
      // 卡住检测：几乎没动则计时，超时清空路径强制重寻路
      const moved = Math.hypot(velocity.vx[id]!, velocity.vz[id]!) * dt;
      if (moved < 0.02) unit.stuckTimer[id] = unit.stuckTimer[id]! + dt;
      else unit.stuckTimer[id] = 0;
      if (unit.stuckTimer[id]! > 2) { unit.stuckTimer[id] = 0; path.length = 0; unit.repathTimer[id] = 0; }
    } else if (unit.state[id] === UnitState.Attacking && unit.target[id]! >= 0 && world.entities.isAlive(unit.target[id]!)) {
      // 追击目标：进入射程内则停下
      const tid = unit.target[id]!;
      const dx = transform.px[tid]! - transform.px[id]!, dz = transform.pz[tid]! - transform.pz[id]!;
      const dist = Math.hypot(dx, dz);
      if (dist > world.combat.range[id]! * 0.9 && dist > 1e-4) { dirX = dx / dist; dirZ = dz / dist; }
    } else if (unit.state[id] === UnitState.Harvesting || unit.state[id] === UnitState.Returning) {
      // 采集往返由 HarvestSystem 设置 hasMove/moveX，这里同样处理
      if (unit.hasMove[id] === 1 && path.length === 0) {
        const dx = unit.moveX[id]! - transform.px[id]!, dz = unit.moveZ[id]! - transform.pz[id]!;
        const dist = Math.hypot(dx, dz);
        if (dist > 1.5 && dist > 1e-4) { dirX = dx / dist; dirZ = dz / dist; }
        else { unit.hasMove[id] = 0; path.length = 0; }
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
  }
}
