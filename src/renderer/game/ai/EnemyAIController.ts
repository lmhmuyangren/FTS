// 敌方 AI：分阶段建造/生产/采集/骚扰/总攻。每 reactionDelay 秒决策一次，写命令缓冲。
import type { SimContext } from '../systems/SimContext';
import { CommandType } from '../systems/SimContext';
import { EntityId, Team } from '../core/Types';
import { EntityKind, UnitState } from '../core/Types';
import { Config } from '../core/Config';
import { isCombatantKind, isStructureKind, producerKindFor } from '../core/Kinds';
import { defForKind } from '../data/DataLoader';
import { BUILD_ORDER, BuildPhase } from './BuildOrder';
import { retreatScore } from './UtilityScoring';

export interface AiDifficulty {
  economyMultiplier: number;
  reactionDelay: number;
}

/** 建筑放置候选偏移（相对主基地），避免总在同一个点叠建筑。 */
const BUILD_OFFSETS: readonly [number, number][] = [
  [12, 10], [-12, 10], [12, -10], [-12, -10], [18, 0], [-18, 0], [0, 16], [0, -16],
];

export class EnemyAIController {
  private phase = BuildPhase.Opening;
  private timer = 0;
  private buildIndex = 0;
  /** 每个建造步骤剩余数量（独立副本，绝不能修改 BUILD_ORDER 常量）。 */
  private readonly remaining = BUILD_ORDER.map((s) => s.count);
  private readonly squad: EntityId[] = [];

  constructor(private readonly difficulty: AiDifficulty = { economyMultiplier: 1, reactionDelay: 1 }) {}

  update(ctx: SimContext, dt: number): void {
    const { world } = ctx;
    this.worldRef = world;
    if (world.gameOver) return;
    this.timer += dt;
    if (this.timer < this.difficulty.reactionDelay) return;
    this.timer = 0;

    // 经济补贴：按难度放大/缩小，保持 AI 能持续运转。
    world.enemy.crystal += 6 * this.difficulty.economyMultiplier;
    world.enemy.energy += 3 * this.difficulty.economyMultiplier;

    this.refreshSquad(ctx);
    this.advancePhase();
    this.assignIdleWorkers(ctx);
    this.executeBuildOrder(ctx);
    this.issueAssault(ctx);
  }

  /** 每轮重建部队列表（避免把死亡单位/工人/建筑混入）。 */
  private refreshSquad(ctx: SimContext): void {
    const { world } = ctx;
    this.squad.length = 0;
    for (let id = 0; id < Config.MAX_ENTITIES && this.squad.length < 48; id++) {
      if (!world.entities.isAlive(id) || world.unit.team[id] !== Team.Enemy) continue;
      const kind = world.unit.kind[id]!;
      if (!isCombatantKind(kind)) continue;
      const state = world.unit.state[id]!;
      if (state === UnitState.Dead) continue;
      // 低血量单位撤回己方基地，不加入进攻队列。
      if (retreatScore(world, id) > 0.55 && world.enemyHQ >= 0 && this.phase !== BuildPhase.Assault) {
        if (state !== UnitState.Moving) {
          ctx.commands.push(CommandType.Move, [id],
            world.transform.px[world.enemyHQ]! + 14, world.transform.pz[world.enemyHQ]! + 14);
        }
        continue;
      }
      this.squad.push(id);
    }
  }

  private advancePhase(): void {
    const army = this.squad.length;
    if (this.phase === BuildPhase.Opening && this.countStructure(EntityKind.Barracks) > 0) {
      this.phase = BuildPhase.Expansion;
    }
    if (this.phase === BuildPhase.Expansion && army >= 4) this.phase = BuildPhase.Harass;
    if (this.phase === BuildPhase.Harass && army >= 6) this.phase = BuildPhase.Assault;
  }

  /** 空闲工人去最近晶体；采集状态由 HarvestSystem 维护，不打断。 */
  private assignIdleWorkers(ctx: SimContext): void {
    const { world } = ctx;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (!world.entities.isAlive(id) || world.unit.team[id] !== Team.Enemy) continue;
      if (world.unit.kind[id] !== EntityKind.Worker || world.unit.state[id] !== UnitState.Idle) continue;
      const resource = this.nearestResource(ctx, id);
      if (resource >= 0) ctx.commands.push(CommandType.Harvest, [id], 0, 0, resource);
    }
  }

  private executeBuildOrder(ctx: SimContext): void {
    const { world } = ctx;
    if (this.buildIndex >= BUILD_ORDER.length) return;
    const step = BUILD_ORDER[this.buildIndex]!;
    if (step.phase > this.phase) return;

    // 建筑步骤：已有完成/在建建筑则推进，否则派工人放置。
    if (step.kind === EntityKind.Barracks || step.kind === EntityKind.Factory) {
      const kind = step.kind as EntityKind;
      if (this.countStructure(kind) > 0) { this.buildIndex++; return; }
      if (this.hasPendingStructure(kind)) return;
      this.placeBuilding(ctx, kind);
      return;
    }

    const producer = this.findProducer(step.kind);
    if (producer < 0) return; // 前置建筑尚未就绪，等待建筑步骤完成
    const def = defForKind(world, step.kind as EntityKind);
    if (!def) { this.buildIndex++; return; }
    const res = world.enemy;
    if (res.crystal < def.costCrystal || res.energy < def.costEnergy) return;
    if (world.production.queueLen[producer]! > 0) return;
    ctx.commands.push(CommandType.Produce, [producer], 0, 0, -1, step.kind);
    this.remaining[this.buildIndex] = this.remaining[this.buildIndex]! - 1;
    if (this.remaining[this.buildIndex]! <= 0) this.buildIndex++;
  }

  private placeBuilding(ctx: SimContext, kind: EntityKind): void {
    const { world, grid } = ctx;
    if (world.enemyHQ < 0 || !world.entities.isAlive(world.enemyHQ)) return;
    const def = defForKind(world, kind);
    if (!def) return;
    let worker: EntityId = -1;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (world.entities.isAlive(id) && world.unit.team[id] === Team.Enemy &&
          world.unit.kind[id] === EntityKind.Worker) { worker = id; break; }
    }
    if (worker < 0) return;
    const hx = world.transform.px[world.enemyHQ]!, hz = world.transform.pz[world.enemyHQ]!;
    for (const [ox, oz] of BUILD_OFFSETS) {
      const x = hx + ox, z = hz + oz;
      if (!grid.canBuild(x, z, def.size.x / 2 + 0.5)) continue;
      // 避免与已有建筑重叠（简单圆形距离检查）。
      let occupied = false;
      for (let id = 0; id < Config.MAX_ENTITIES; id++) {
        if (!world.entities.isAlive(id)) continue;
        const k = world.unit.kind[id]!;
        if (!isStructureKind(k)) continue;
        const dx = world.transform.px[id]! - x, dz = world.transform.pz[id]! - z;
        const minDist = (def.size.x + world.transform.sx[id]!) * 0.5 + 0.5;
        if (dx * dx + dz * dz < minDist * minDist) { occupied = true; break; }
      }
      if (occupied) continue;
      ctx.commands.push(CommandType.Build, [worker], x, z, -1, kind);
      return;
    }
  }

  private issueAssault(ctx: SimContext): void {
    const { world } = ctx;
    if (this.phase !== BuildPhase.Assault || world.playerHQ < 0) return;
    if (this.squad.length === 0) return;
    ctx.commands.push(CommandType.Attack, this.squad, 0, 0, world.playerHQ);
  }

  private findProducer(kind: number): EntityId {
    // 由 ctx 世界访问；保持签名简单，避免额外依赖注入。
    const world = this.worldRef;
    if (!world) return -1;
    const want = producerKindFor(kind) ?? EntityKind.None;
    if (want === EntityKind.None) return -1;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (!world.entities.isAlive(id) || world.unit.team[id] !== Team.Enemy) continue;
      if (world.unit.kind[id] !== want) continue;
      const c = world.construction;
      if (c.buildTime[id]! > 0 && c.completed[id] === 0) continue;
      return id;
    }
    return -1;
  }

  // 每轮 update 设置，供只读查询复用（避免每个辅助函数重复传 world）。
  private worldRef: SimContext['world'] | null = null;

  private countStructure(kind: EntityKind): number {
    const world = this.worldRef;
    if (!world) return 0;
    let n = 0;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (!world.entities.isAlive(id) || world.unit.team[id] !== Team.Enemy) continue;
      if (world.unit.kind[id] !== kind) continue;
      const c = world.construction;
      if (c.buildTime[id]! > 0 && c.completed[id] === 0) continue;
      n++;
    }
    return n;
  }

  private hasPendingStructure(kind: EntityKind): boolean {
    const world = this.worldRef;
    if (!world) return false;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (!world.entities.isAlive(id) || world.unit.team[id] !== Team.Enemy) continue;
      if (world.unit.kind[id] !== kind) continue;
      const c = world.construction;
      if (c.buildTime[id]! > 0 && c.completed[id] === 0) return true;
    }
    return false;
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
