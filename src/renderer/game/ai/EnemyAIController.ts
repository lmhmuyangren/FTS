// 敌方 AI 控制器：分阶段（开局建造→扩张→骚扰→总攻），建造序列、部队编组、侦察、撤退、难度系数。
import type { SimContext } from '../systems/SimContext';
import { CommandType } from '../systems/SimContext';
import { EntityId, Team } from '../core/Types';
import { EntityKind, UnitState } from '../core/Types';
import { Config } from '../core/Config';
import { BUILD_ORDER, BuildPhase } from './BuildOrder';
import { Squad } from './Squad';
import { retreatScore } from './UtilityScoring';

export interface AiDifficulty {
  economyMultiplier: number;
  reactionDelay: number;
}

export class EnemyAIController {
  private phase = BuildPhase.Opening;
  private timer = 0;
  private readonly squad = new Squad();
  private buildIndex = 0;

  constructor(private readonly difficulty: AiDifficulty = { economyMultiplier: 1, reactionDelay: 1 }) {}

  update(ctx: SimContext, dt: number): void {
    const { world } = ctx;
    if (world.gameOver) return;
    this.timer += dt;
    if (this.timer < this.difficulty.reactionDelay) return;
    this.timer = 0;

    const enemy: Team = Team.Enemy;
    const res = world.enemy;
    // 经济倍率：定期补贴
    res.crystal += 5 * this.difficulty.economyMultiplier;
    res.energy += 2 * this.difficulty.economyMultiplier;

    // 采集：空闲工人去最近晶体
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (!world.entities.isAlive(id) || world.unit.team[id] !== enemy) continue;
      const kind = world.unit.kind[id]!;
      if (kind === EntityKind.Worker && world.unit.state[id] === UnitState.Idle) {
        ctx.commands.push(CommandType.Harvest, [id], 0, 0, this.nearestResource(ctx, id));
      } else if (kind === EntityKind.Soldier || kind === EntityKind.Tank || kind === EntityKind.Hero) {
        this.squad.add(id);
        // 撤退逻辑
        if (retreatScore(world, id) > 0.5 && world.playerHQ >= 0) {
          ctx.commands.push(CommandType.Move, [id], world.transform.px[world.playerHQ]! + 30,
            world.transform.pz[world.playerHQ]! + 30);
        }
      }
    }

    // 阶段推进
    this.advancePhase(ctx);
    // 建造 / 生产
    this.executeBuildOrder(ctx);

    // 总攻： squad 前往玩家基地
    if (this.phase === BuildPhase.Assault && this.squad.members.length > 0 && world.playerHQ >= 0) {
      const hq = world.playerHQ;
      this.squad.assignFormation(world, world.transform.px[hq]!, world.transform.pz[hq]!, 0);
      this.squad.mode = 1;
      // 下达攻击基地命令
      const members = this.squad.members.filter((id) => world.entities.isAlive(id));
      if (members.length) ctx.commands.push(CommandType.Attack, members, 0, 0, hq);
      this.squad.members.length = 0;
    }
  }

  private advancePhase(ctx: SimContext): void {
    const world = ctx.world;
    const army = this.squad.members.length;
    if (this.phase === BuildPhase.Opening && world.buildingDefs && this.hasBarracks(ctx)) {
      this.phase = BuildPhase.Expansion;
    }
    if (this.phase === BuildPhase.Expansion && army >= 4) this.phase = BuildPhase.Harass;
    if (this.phase === BuildPhase.Harass && army >= 6) this.phase = BuildPhase.Assault;
  }

  private hasBarracks(ctx: SimContext): boolean {
    const { world } = ctx;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (world.entities.isAlive(id) && world.unit.team[id] === Team.Enemy &&
          world.unit.kind[id] === EntityKind.Barracks) return true;
    }
    return false;
  }

  private executeBuildOrder(ctx: SimContext): void {
    const { world } = ctx;
    if (this.buildIndex >= BUILD_ORDER.length) return;
    const step = BUILD_ORDER[this.buildIndex]!;
    if (step.phase > this.phase) return;
    // 找己方基地/兵营下单
    let producer = -1;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (!world.entities.isAlive(id) || world.unit.team[id] !== Team.Enemy) continue;
      const kind = world.unit.kind[id]!;
      if (step.kind === 1 && kind === EntityKind.HQ) producer = id;
      else if ((step.kind === 2 || step.kind === 3) && kind === EntityKind.Barracks) producer = id;
      else if (step.kind === 3 && kind === EntityKind.Factory) producer = id;
    }
    if (producer < 0) {
      // 需要兵营但还没有：让工人建造
      if (step.kind === 6 && world.enemyHQ >= 0) {
        const bx = world.transform.px[world.enemyHQ]! + 10;
        const bz = world.transform.pz[world.enemyHQ]! + 10;
        const workers: EntityId[] = [];
        for (let id = 0; id < Config.MAX_ENTITIES && workers.length < 1; id++) {
          if (world.entities.isAlive(id) && world.unit.team[id] === Team.Enemy &&
              world.unit.kind[id] === EntityKind.Worker) workers.push(id);
        }
        if (workers.length) ctx.commands.push(CommandType.Build, workers, bx, bz, -1, EntityKind.Barracks);
      }
      return;
    }
    // 计数当前该类型已生产数量（简化：用 step.count 递减）
    const res = world.enemy;
    const def = step.kind === 1
      ? world.unitDefs.find((d) => d.kind === EntityKind.Worker)
      : step.kind === 2
        ? world.unitDefs.find((d) => d.kind === EntityKind.Soldier)
        : world.unitDefs.find((d) => d.kind === EntityKind.Tank);
    if (!def || res.crystal < def.costCrystal) return;
    // 排队生产（避免重复无限排队：检查队列长度）
    if (world.production.queueLen[producer]! < 2) {
      ctx.commands.push(CommandType.Produce, [producer], 0, 0, -1, step.kind);
      step.count--;
      if (step.count <= 0) this.buildIndex++;
    }
  }

  private nearestResource(ctx: SimContext, id: EntityId): EntityId {
    const { world } = ctx;
    let best = -1, bestD = Infinity;
    for (let r = 0; r < Config.MAX_ENTITIES; r++) {
      if (!world.entities.isAlive(r) || world.unit.kind[r] !== EntityKind.Crystal) continue;
      const dx = world.transform.px[r]! - world.transform.px[id]!;
      const dz = world.transform.pz[r]! - world.transform.pz[id]!;
      const d2 = dx * dx + dz * dz;
      if (d2 < bestD) { bestD = d2; best = r; }
    }
    return best;
  }
}
