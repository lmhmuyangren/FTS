// 生命值系统：处理死亡、英雄复活计时、胜负判定。
import type { SimContext } from './SimContext';
import { EntityId, Team } from '../core/Types';
import { EntityKind, UnitState } from '../core/Types';
import { Config } from '../core/Config';

export function healthSystem(ctx: SimContext): void {
  const { world, fx } = ctx;
  const { health, unit, hero, transform } = world;
  const dt = Config.FIXED_DT;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id)) continue;
    // 英雄复活倒计时（阵亡实体已被移除，用 respawn 列表另述；此处处理护盾恢复）
    if (unit.kind[id] === EntityKind.Hero && health.hp[id]! > 0 && hero.shield[id]! < hero.maxShield[id]!) {
      hero.shield[id] = Math.min(hero.maxShield[id]!, hero.shield[id]! + 5 * dt);
    }
    if (health.hp[id]! > 0) continue;
    const kind = unit.kind[id]!;
    const team = unit.team[id]!;
    fx.spawnDeath(transform.px[id]!, transform.py[id]!, transform.pz[id]!, 0x888888);
    world.events.emit('unit:died', { id, team });
    // 胜负判定
    if (kind === EntityKind.HQ) {
      if (team === Team.Player) endGame(world, Team.Enemy, '己方主基地被摧毁');
      else endGame(world, Team.Player, '敌方主基地被摧毁');
    }
    world.destroyEntity(id);
  }
  // 英雄全灭判定
  let playerHero = false, enemyHero = false;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id) || unit.kind[id] !== EntityKind.Hero) continue;
    if (unit.team[id] === Team.Player) playerHero = true;
    else if (unit.team[id] === Team.Enemy) enemyHero = true;
  }
  if (!world.gameOver) {
    if (!playerHero) endGame(world, Team.Enemy, '己方英雄全部阵亡');
    else if (!enemyHero) endGame(world, Team.Player, '敌方英雄全部阵亡');
  }
  void UnitState;
}

function endGame(world: SimContext['world'], winner: Team, reason: string): void {
  if (world.gameOver) return;
  world.gameOver = true; world.winner = winner;
  world.events.emit('game:over', { winner, reason });
}

/** 英雄复活：在基地附近重新生成（供 HeroController/Game 调用）。 */
export function respawnHero(ctx: SimContext, id: EntityId): void {
  const { world } = ctx;
  // 实际复活由 Game 层创建新实体；此处仅重置计时器占位。
  world.hero.respawnTimer[id] = 0;
}
