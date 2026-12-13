// 英雄控制器：行动模式（WASD 相对相机移动、Shift 冲刺、鼠标瞄准、左键射击、Q/E 技能、R 换弹、F 交互）。
import type { World } from '../core/World';
import { EntityId } from '../core/Types';
import { Config } from '../core/Config';
import type { InputManager } from './InputManager';
import type { CameraRig } from '../render/CameraRig';
import { Vec3 } from '../math/Vec3';

export interface HeroState {
  id: EntityId;
  pos: Vec3;
  respawnTimer: number;
}

export class HeroController {
  readonly state: HeroState = { id: -1, pos: new Vec3(), respawnTimer: 0 };
  /** 当前射速计时（独立与 combat.timer，用于武器）。 */
  private fireTimer = 0;

  /** 寻找玩家英雄实体（若不存在且计时结束则请求复活）。 */
  syncHero(world: World): void {
    if (this.state.id >= 0 && world.entities.isAlive(this.state.id)) {
      this.state.pos.set(
        world.transform.px[this.state.id]!, world.transform.py[this.state.id]!, world.transform.pz[this.state.id]!,
      );
      return;
    }
    this.state.id = -1;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (world.entities.isAlive(id) && world.unit.kind[id] === 4 && world.unit.team[id] === 1) {
        this.state.id = id;
        return;
      }
    }
  }

  update(world: World, input: InputManager, rig: CameraRig, dt: number): void {
    if (this.state.id < 0 || !world.entities.isAlive(this.state.id)) return;
    const id = this.state.id;
    const t = world.transform;
    // 相机相对移动：以相机 yaw 为前方向
    const yaw = rig.heroYaw;
    const fwdX = Math.sin(yaw), fwdZ = Math.cos(yaw);
    const rightX = Math.cos(yaw), rightZ = -Math.sin(yaw);
    let mx = 0, mz = 0;
    if (input.down('KeyW')) { mx += fwdX; mz += fwdZ; }
    if (input.down('KeyS')) { mx -= fwdX; mz -= fwdZ; }
    if (input.down('KeyD')) { mx += rightX; mz += rightZ; }
    if (input.down('KeyA')) { mx -= rightX; mz -= rightZ; }
    const len = Math.hypot(mx, mz);
    let speed = 7;
    if (input.down('ShiftLeft')) speed *= 1.7;
    if (len > 0) {
      t.px[id] = t.px[id]! + (mx / len) * speed * dt;
      t.pz[id] = t.pz[id]! + (mz / len) * speed * dt;
      t.yaw[id] = Math.atan2(mx, mz);
      // 高度由 MovementSystem 根据地形网格贴合，这里不重复计算
    }
    this.state.pos.set(t.px[id]!, t.py[id]!, t.pz[id]!);

    // 鼠标瞄准：鼠标水平位移 -> 英雄朝向
    rig.heroYaw += input.mouseDX * 0.003;

    // 射击：左键按住，射速由武器冷却控制
    if (this.fireTimer > 0) this.fireTimer -= dt;
    if (input.leftDown && this.fireTimer <= 0 && world.hero.ammo[id]! > 0 && world.hero.reloadTimer[id]! <= 0) {
      this.fireTimer = world.combat.cooldown[id]!;
      world.hero.ammo[id] = world.hero.ammo[id]! - 1;
      this.fire(world, id, t.px[id]!, t.py[id]!, t.pz[id]!);
    }
    // 换弹
    if (input.pressed('KeyR')) world.hero.reloadTimer[id] = 1.8;
    // 技能 Q/E：简单实现为范围伤害/加速（冷却）
    if (input.pressed('KeyQ') && world.hero.skillQ[id]! <= 0) {
      world.hero.skillQ[id] = 8;
      this.skill(world, id, 25, 0x44aaff);
    }
    if (input.pressed('KeyE') && world.hero.skillE[id]! <= 0) {
      world.hero.skillE[id] = 12;
      this.skill(world, id, 15, 0xffaa00);
    }
    if (world.hero.skillQ[id]! > 0) world.hero.skillQ[id] = world.hero.skillQ[id]! - dt;
    if (world.hero.skillE[id]! > 0) world.hero.skillE[id] = world.hero.skillE[id]! - dt;
  }

  /** 射击：射线检测前方最近敌人（简化为前方锥形命中）。 */
  private fire(world: World, id: EntityId, x: number, y: number, z: number): void {
    const yaw = world.transform.yaw[id]!;
    const fx = Math.sin(yaw), fz = Math.cos(yaw);
    const range = world.combat.range[id]!;
    let hit: EntityId = -1, bestT = range;
    for (let e = 0; e < Config.MAX_ENTITIES; e++) {
      if (!world.entities.isAlive(e) || world.unit.team[e] === 1 || world.unit.team[e] === 0) continue;
      const dx = world.transform.px[e]! - x, dz = world.transform.pz[e]! - z;
      const proj = dx * fx + dz * fz;
      if (proj <= 0 || proj >= bestT) continue;
      const perp = Math.abs(dx * fz - dz * fx);
      if (perp < 1.5) { bestT = proj; hit = e; }
    }
    if (hit >= 0) {
      const dmg = world.combat.damage[id]!;
      world.health.hp[hit] = world.health.hp[hit]! - dmg;
      world.events.emit('unit:damaged', { id: hit, amount: dmg, hp: world.health.hp[hit]! });
    }
    void y;
  }

  /** 技能：范围伤害。 */
  private skill(world: World, id: EntityId, radius: number, color: number): void {
    void color;
    const x = world.transform.px[id]!, z = world.transform.pz[id]!;
    for (let e = 0; e < Config.MAX_ENTITIES; e++) {
      if (!world.entities.isAlive(e) || world.unit.team[e] === 1 || world.unit.team[e] === 0) continue;
      const dx = world.transform.px[e]! - x, dz = world.transform.pz[e]! - z;
      if (dx * dx + dz * dz <= radius * radius) {
        world.health.hp[e] = world.health.hp[e]! - 30;
        world.events.emit('unit:damaged', { id: e, amount: 30, hp: world.health.hp[e]! });
      }
    }
  }
}
