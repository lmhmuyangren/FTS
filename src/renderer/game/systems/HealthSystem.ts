// 生命值系统：处理死亡、英雄复活计时、胜负判定。
import type { SimContext } from './SimContext';
import { EntityId, Team } from '../core/Types';
import { EntityKind, UnitState } from '../core/Types';
// Team/EntityKind 用于基地判负与英雄护盾；UnitState 保留给扩展状态。
import { Config } from '../core/Config';
import { isTargetableKind } from '../core/Kinds';

export function healthSystem(ctx: SimContext): void {
  const { world, fx } = ctx;
  const { health, unit, hero, transform } = world;
  const dt = Config.FIXED_DT;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id)) continue;
    // 投射物 / 装饰 / 资源没有生命值槽（hp 恒为 0），不能按「hp<=0 即死亡」处理：
    // 否则战斗系统刚生成的手雷/炮弹投射物会在同一 tick 被本系统销毁，投射物武器全部失效。
    if (!isTargetableKind(unit.kind[id]!)) continue;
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
  // 英雄阵亡不判负：15 秒后由 Game 复活；胜负只看主基地。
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
