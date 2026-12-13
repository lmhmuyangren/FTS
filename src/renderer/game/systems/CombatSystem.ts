// 战斗系统：射程判定、冷却、即时命中/投射物、AOE 溅射、减速效果。
import type { SimContext } from './SimContext';
import { EntityId, Team } from '../core/Types';
import { UnitState, EntityKind, AttackType } from '../core/Types';
import { Config } from '../core/Config';
import { computeDamage } from './Damage';

export function combatSystem(ctx: SimContext): void {
  const { world, hash, fx } = ctx;
  const { unit, transform, combat, projectile, hero } = world;
  const dt = Config.FIXED_DT;

  // 1) 处理已存在的投射物
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id) || unit.kind[id] !== EntityKind.Projectile) continue;
    const vx = projectile.vx[id]!, vy = projectile.vy[id]!, vz = projectile.vz[id]!;
    const nx = transform.px[id]! + vx * dt, ny = transform.py[id]! + vy * dt, nz = transform.pz[id]! + vz * dt;
    transform.px[id] = nx; transform.py[id] = ny; transform.pz[id] = nz;
    projectile.ttl[id] = projectile.ttl[id]! - dt;
    // 命中检测：半径内敌方单位
    let hit: EntityId = -1;
    hash.forEachNear(nx, nz, 1.5, (other) => {
      if (hit !== -1 || !world.entities.isAlive(other)) return;
      if (unit.team[other] === projectile.team[id] || unit.team[other] === 0) return;
      const dx = transform.px[other]! - nx, dz = transform.pz[other]! - nz;
      if (dx * dx + dz * dz < 2.25) hit = other;
    });
    if (hit !== -1 || projectile.ttl[id]! <= 0) {
      const px = hit !== -1 ? transform.px[hit]! : nx;
      const pz = hit !== -1 ? transform.pz[hit]! : nz;
      applyHit(ctx, projectile.damage[id]!, projectile.attackType[id]!, projectile.team[id]!,
        hit, px, pz, projectile.splash[id]!, projectile.slow[id]!, projectile.owner[id]!);
      world.destroyEntity(id);
    }
  }

  // 2) 单位开火
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id)) continue;
    const kind = unit.kind[id]!;
    if (kind === EntityKind.Projectile || kind >= 5) continue; // 资源/建筑不主动开火（建筑有防御另述）
    if (combat.timer[id]! > 0) { combat.timer[id] = combat.timer[id]! - dt; continue; }
    let target = unit.target[id]!;
    // 英雄行动模式：由 HeroController 直接设置 target
    if (target < 0 || !world.entities.isAlive(target)) {
      // 自动索敌：射程内最近敌人
      let bestSq = combat.range[id]! * combat.range[id]!;
      hash.forEachNear(transform.px[id]!, transform.pz[id]!, combat.range[id]!, (other) => {
        if (target !== -1 || !world.entities.isAlive(other)) return;
        if (unit.team[other] === unit.team[id] || unit.team[other] === 0) return;
        const dx = transform.px[other]! - transform.px[id]!, dz = transform.pz[other]! - transform.pz[id]!;
        const d2 = dx * dx + dz * dz;
        if (d2 < bestSq) { bestSq = d2; target = other; }
      });
      if (target !== -1) unit.target[id] = target;
    }
    if (target < 0 || !world.entities.isAlive(target)) continue;
    const dx = transform.px[target]! - transform.px[id]!, dz = transform.pz[target]! - transform.pz[id]!;
    const dist = Math.hypot(dx, dz);
    if (dist > combat.range[id]!) continue;

    // 英雄弹药检查
    if (kind === EntityKind.Hero) {
      if (hero.reloadTimer[id]! > 0) { hero.reloadTimer[id] = hero.reloadTimer[id]! - dt; continue; }
      if (hero.ammo[id]! <= 0) { hero.reloadTimer[id] = 1.8; continue; }
      hero.ammo[id] = hero.ammo[id]! - 1;
    }

    combat.timer[id] = combat.cooldown[id]!;
    transform.yaw[id] = Math.atan2(dx, dz);
    if (combat.projectile[id] === 1) {
      // 生成投射物
      const pid = world.createEntity();
      if (pid >= 0) {
        unit.kind[pid] = EntityKind.Projectile; unit.team[pid] = unit.team[id]!;
        transform.set(pid, transform.px[id]!, transform.py[id]! + 1, transform.pz[id]!, 0, 0.3, 0.3, 0.3);
        const inv = 1 / Math.max(dist, 1e-4), sp = combat.speed[id]!;
        projectile.vx[pid] = dx * inv * sp; projectile.vz[pid] = dz * inv * sp;
        projectile.vy[pid] = 0;
        projectile.damage[pid] = combat.damage[id]!; projectile.team[pid] = unit.team[id]!;
        projectile.owner[pid] = id; projectile.ttl[pid] = 3;
        projectile.splash[pid] = combat.splash[id]!; projectile.slow[pid] = combat.slow[id]!;
        projectile.attackType[pid] = combat.attackType[id]!;
      }
    } else {
      // 即时命中：射线（此处直接判定目标）+ 曳光
      fx.spawnTracer(transform.px[id]!, transform.py[id]! + 1, transform.pz[id]!,
        transform.px[target]!, transform.py[target]! + 1, transform.pz[target]!, 0xffff00);
      applyHit(ctx, combat.damage[id]!, combat.attackType[id]!, unit.team[id]!,
        target, transform.px[target]!, transform.pz[target]!, combat.splash[id]!, combat.slow[id]!, id);
    }
    if (unit.state[id] === UnitState.AttackMove) unit.state[id] = UnitState.Attacking;
  }
}

/** 应用一次命中：单体伤害 + AOE 溅射 + 减速。 */
function applyHit(
  ctx: SimContext, base: number, attack: number, team: Team,
  direct: EntityId, x: number, z: number, splash: number, slow: number, owner: EntityId,
): void {
  const { world, hash, fx } = ctx;
  const { unit, health } = world;
  const hitOne = (id: EntityId, factor: number): void => {
    if (!world.entities.isAlive(id) || unit.team[id] === team || unit.team[id] === 0) return;
    const armor = health.armor[id]!;
    const final = computeDamage(base * factor, attack as AttackType, armor as never);
    health.hp[id] = health.hp[id]! - final;
    if (slow > 0) world.combat.slow[id] = Math.max(world.combat.slow[id]!, slow);
    world.events.emit('unit:damaged', { id, amount: final, hp: health.hp[id]! });
    fx.spawnImpact(x, 1, z, 0xffaa00);
  };
  if (direct >= 0) hitOne(direct, 1);
  if (splash > 0) {
    hash.forEachNear(x, z, splash, (id) => {
      if (id === direct) return;
      const dx = world.transform.px[id]! - x, dz = world.transform.pz[id]! - z;
      if (dx * dx + dz * dz <= splash * splash) hitOne(id, 0.5);
    });
    fx.spawnExplosion(x, 1, z, splash);
  }
  void owner;
}
