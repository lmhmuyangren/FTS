// 英雄控制器：越肩行动模式（WASD 相对相机移动、鼠标瞄准、左键射击、右键冲击波、
// Q/E 技能、R 换弹、F 冲刺）。所有伤害走 applyDamage，统一护甲与护盾结算。
import type { World } from '../core/World';
import { EntityId, Team, AttackType, UnitState, EntityKind } from '../core/Types';
import { Config } from '../core/Config';
import type { InputManager } from './InputManager';
import type { CameraRig } from '../render/CameraRig';
import type { FxSink } from '../systems/SimContext';
import { applyDamage } from '../systems/Damage';
import { isTargetableKind } from '../core/Kinds';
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
  /** 右键冲击波冷却（秒）。 */
  private shockTimer = 0;
  /** F 冲刺冷却（秒）。 */
  private dashTimer = 0;
  /** G 手雷冷却（秒）。 */
  private grenadeTimer = 0;

  /** 寻找玩家英雄实体（若不存在，保持 -1 等待 Game 的复活队列）。 */
  syncHero(world: World): void {
    if (this.state.id >= 0 && world.entities.isAlive(this.state.id)) {
      this.state.pos.set(
        world.transform.px[this.state.id]!, world.transform.py[this.state.id]!, world.transform.pz[this.state.id]!,
      );
      return;
    }
    this.state.id = -1;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (world.entities.isAlive(id) && world.unit.kind[id] === EntityKind.Hero && world.unit.team[id] === Team.Player) {
        this.state.id = id;
        return;
      }
    }
  }

  update(world: World, input: InputManager, rig: CameraRig, dt: number, fx: FxSink): void {
    if (this.shockTimer > 0) this.shockTimer -= dt;
    if (this.dashTimer > 0) this.dashTimer -= dt;
    if (this.grenadeTimer > 0) this.grenadeTimer -= dt;
    if (this.state.id < 0 || !world.entities.isAlive(this.state.id)) return;
    const id = this.state.id;
    const t = world.transform;
    const hero = world.hero;
    // 换弹时长优先取武器定义（data/weapons.json 的 rifle），缺省 1.8 秒。
    const reloadTime = world.weaponDefs.get('rifle')?.reloadTime ?? 1.8;
    // 换弹计时独立推进：不依赖是否正在瞄准敌人。
    if (hero.reloadTimer[id]! > 0) {
      hero.reloadTimer[id] = hero.reloadTimer[id]! - dt;
      if (hero.reloadTimer[id]! <= 0) {
        hero.reloadTimer[id] = 0;
        hero.ammo[id] = hero.maxAmmo[id]!;
      }
    } else if (hero.ammo[id]! <= 0) {
      // 弹匣打空自动换弹。
      hero.reloadTimer[id] = reloadTime;
    }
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
      // 记录上一 tick 位置用于渲染插值（controlled hero 在 MovementSystem 中跳过 savePrev）。
      t.prevX[id] = t.px[id]!; t.prevY[id] = t.py[id]!; t.prevZ[id] = t.pz[id]!;
      t.px[id] = t.px[id]! + (mx / len) * speed * dt;
      t.pz[id] = t.pz[id]! + (mz / len) * speed * dt;
      world.velocity.vx[id] = (mx / len) * speed;
      world.velocity.vz[id] = (mz / len) * speed;
      // 高度由 MovementSystem 根据地形网格贴合，这里不重复计算
    } else {
      t.prevX[id] = t.px[id]!; t.prevY[id] = t.py[id]!; t.prevZ[id] = t.pz[id]!;
      world.velocity.vx[id] = 0; world.velocity.vz[id] = 0;
    }
    // 动画状态：移动/待机；开火时由下面改为攻击。
    world.unit.state[id] = len > 0 ? UnitState.Moving : UnitState.Idle;

    // 鼠标水平位移 -> 英雄朝向；垂直位移 -> 瞄准俯仰（仅视觉）。
    rig.heroYaw += input.mouseDX * 0.003;
    rig.heroPitch = Math.max(-0.45, Math.min(0.45, rig.heroPitch - input.mouseDY * 0.002));
    // 朝向始终跟随准星（站立不动时也能转身射击）。
    t.yaw[id] = rig.heroYaw;

    // F：向准星方向冲刺（带冷却，瞬间位移 + 落地特效）。
    if (input.pressed('KeyF') && this.dashTimer <= 0) {
      this.dashTimer = 2;
      t.px[id] = t.px[id]! + Math.sin(rig.heroYaw) * 5;
      t.pz[id] = t.pz[id]! + Math.cos(rig.heroYaw) * 5;
      fx.spawnExplosion(t.px[id]!, t.py[id]! + 0.5, t.pz[id]!, 1.4);
    }
    // 世界边界裁剪（与 MovementSystem 一致）
    const lim = Config.MAP_EXTENT - 2;
    t.px[id] = Math.max(-lim, Math.min(lim, t.px[id]!));
    t.pz[id] = Math.max(-lim, Math.min(lim, t.pz[id]!));
    this.state.pos.set(t.px[id]!, t.py[id]!, t.pz[id]!);

    // 射击：左键按住，射速由武器冷却控制
    if (this.fireTimer > 0) this.fireTimer -= dt;
    if (input.leftDown && this.fireTimer <= 0 && hero.ammo[id]! > 0 && hero.reloadTimer[id]! <= 0) {
      this.fireTimer = world.combat.cooldown[id]!;
      hero.ammo[id] = hero.ammo[id]! - 1;
      world.unit.state[id] = UnitState.Attacking;
      this.fire(world, id, t.px[id]!, t.py[id]!, t.pz[id]!, rig.heroPitch, fx);
    }
    // 右键：能量冲击波（半径 8，冷却 5 秒）。
    if (input.rightJust && this.shockTimer <= 0) {
      this.shockTimer = 5;
      this.skill(world, id, 8, 55, 0x44aaff, fx);
    }
    // G：手雷（朝准星方向 16 米落点抛出，0.7 秒后爆炸：55 爆炸伤害 / 5 米溅射，冷却 6 秒）。
    if (input.pressed('KeyG') && this.grenadeTimer <= 0) {
      this.grenadeTimer = 6;
      this.throwGrenade(world, id, t.px[id]!, t.py[id]!, t.pz[id]!, rig.heroYaw);
    }
    // 手动换弹（弹匣未满时）
    if (input.pressed('KeyR') && hero.reloadTimer[id]! <= 0 && hero.ammo[id]! < hero.maxAmmo[id]!) {
      hero.reloadTimer[id] = reloadTime;
    }
    // 技能 Q/E：范围伤害（冷却）
    if (input.pressed('KeyQ') && world.hero.skillQ[id]! <= 0) {
      world.hero.skillQ[id] = 8;
      this.skill(world, id, 25, 30, 0x44aaff, fx);
    }
    if (input.pressed('KeyE') && world.hero.skillE[id]! <= 0) {
      world.hero.skillE[id] = 12;
      this.skill(world, id, 15, 30, 0xffaa00, fx);
    }
    if (world.hero.skillQ[id]! > 0) world.hero.skillQ[id] = world.hero.skillQ[id]! - dt;
    if (world.hero.skillE[id]! > 0) world.hero.skillE[id] = world.hero.skillE[id]! - dt;
  }

  /** 射击：沿越肩准星方向（水平 yaw + 垂直俯仰 pitch）做 3D 射线命中判定，走统一伤害结算并绘制曳光。 */
  private fire(world: World, id: EntityId, x: number, y: number, z: number, pitch: number, fx: FxSink): void {
    const yaw = world.transform.yaw[id]!;
    const cp = Math.cos(pitch);
    const dirX = Math.sin(yaw) * cp, dirY = Math.sin(pitch), dirZ = Math.cos(yaw) * cp;
    const range = world.combat.range[id]!;
    const ey = y + 1.4; // 枪口/视线高度
    let hit: EntityId = -1, bestT = range;
    for (let e = 0; e < Config.MAX_ENTITIES; e++) {
      if (!world.entities.isAlive(e) || world.unit.team[e] !== Team.Enemy) continue;
      if (!isTargetableKind(world.unit.kind[e]!)) continue;
      const ex = world.transform.px[e]!, ez = world.transform.pz[e]!;
      const halfH = Math.max(1, world.transform.sy[e]! * 0.5);
      const dx = ex - x, dy = world.transform.py[e]! + halfH - ey, dz = ez - z;
      const proj = dx * dirX + dy * dirY + dz * dirZ;
      if (proj <= 0 || proj >= bestT) continue;
      const perpSq = Math.max(0, dx * dx + dy * dy + dz * dz - proj * proj);
      const radius = 1.5 + Math.max(0, world.transform.sx[e]!, world.transform.sz[e]!) * 0.35;
      if (perpSq <= radius * radius) { bestT = proj; hit = e; }
    }
    if (hit >= 0) {
      const tx = world.transform.px[hit]!, tz = world.transform.pz[hit]!;
      const ty = world.transform.py[hit]! + Math.max(1, world.transform.sy[hit]! * 0.5);
      fx.spawnTracer(x, ey, z, tx, ty, tz, 0xfff0a0);
      applyDamage(world, hit, world.combat.damage[id]!, world.combat.attackType[id]! as AttackType);
      fx.spawnImpact(tx, ty, tz, 0xffcc44);
    } else {
      fx.spawnTracer(x, ey, z, x + dirX * range, ey + dirY * range, z + dirZ * range, 0xfff0a0);
    }
  }

  /** 手雷：生成一枚朝落点匀速飞行的投射物，ttl 归零时由 CombatSystem 结算 55 爆炸伤害 + 5 米溅射与爆炸特效。 */
  private throwGrenade(world: World, id: EntityId, x: number, y: number, z: number, yaw: number): void {
    const dist = 16, flight = 0.7;
    const lim = Config.MAP_EXTENT - 2;
    const cx = Math.max(-lim, Math.min(lim, x + Math.sin(yaw) * dist));
    const cz = Math.max(-lim, Math.min(lim, z + Math.cos(yaw) * dist));
    const pid = world.createEntity();
    if (pid < 0) return;
    const t = world.transform, p = world.projectile;
    t.set(pid, x, y + 1.4, z, 0, 0.2, 0.2, 0.2);
    world.unit.kind[pid] = EntityKind.Projectile;
    world.unit.team[pid] = Team.Player;
    world.unit.target[pid] = -1;
    p.vx[pid] = (cx - x) / flight; p.vy[pid] = 0; p.vz[pid] = (cz - z) / flight;
    p.damage[pid] = 55; p.team[pid] = Team.Player; p.owner[pid] = id; p.ttl[pid] = flight;
    p.splash[pid] = 5; p.slow[pid] = 0; p.attackType[pid] = AttackType.Explosive;
  }

  /** 技能：以英雄为中心的范围伤害，统一走护甲/护盾结算。 */
  private skill(world: World, id: EntityId, radius: number, damage: number, _color: number, fx: FxSink): void {
    const x = world.transform.px[id]!, z = world.transform.pz[id]!;
    const attack = world.combat.attackType[id]! as AttackType;
    for (let e = 0; e < Config.MAX_ENTITIES; e++) {
      if (!world.entities.isAlive(e) || world.unit.team[e] !== Team.Enemy) continue;
      if (!isTargetableKind(world.unit.kind[e]!)) continue;
      const dx = world.transform.px[e]! - x, dz = world.transform.pz[e]! - z;
      if (dx * dx + dz * dz <= radius * radius) applyDamage(world, e, damage, attack);
    }
    fx.spawnExplosion(x, world.transform.py[id]! + 1, z, radius);
  }
}
