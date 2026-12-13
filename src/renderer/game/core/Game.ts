// 游戏总控：编排 World、所有系统（固定顺序）、渲染、输入、AI、音频、存档与模式切换。
import { World, spawnEntity } from './World';
import { Time } from './Time';
import { GameLoop } from './GameLoop';
import { Config } from './Config';
import { EntityId, Team } from './Types';
import { EntityKind } from './Types';
import { Grid } from '../nav/Grid';
import { AStar } from '../nav/AStar';
import { FlowField } from '../nav/FlowField';
import { SpatialHash } from '../nav/SpatialHash';
import type { SimContext, FxSink } from '../systems/SimContext';
import { CommandBuffer, CommandType } from '../systems/SimContext';
import { commandSystem } from '../systems/CommandSystem';
import { navigationSystem } from '../systems/NavigationSystem';
import { movementSystem } from '../systems/MovementSystem';
import { combatSystem } from '../systems/CombatSystem';
import { healthSystem } from '../systems/HealthSystem';
import { productionSystem } from '../systems/ProductionSystem';
import { harvestSystem } from '../systems/HarvestSystem';
import { constructionSystem } from '../systems/ConstructionSystem';
import { visionSystem, VisionState } from '../systems/VisionSystem';
import { audioSystem, bindAudioEvents } from '../systems/AudioSystem';
import { cleanupSystem } from '../systems/CleanupSystem';
import { coverSystem, rebuildCoverPoints } from '../systems/CoverSystem';
import { RescueState, rescueSystem, onUnitDamaged } from '../systems/RescueSystem';
import { NOOP_FX } from '../systems/SimContext';
import { loadData, setupInitialEntities } from '../data/DataLoader';
import { EnemyAIController, type AiDifficulty } from '../ai/EnemyAIController';
import { Renderer, type Quality } from '../render/Renderer';
import { InputManager } from '../input/InputManager';
import { SelectionController } from '../input/SelectionController';
import { CommandController } from '../input/CommandController';
import { HeroController } from '../input/HeroController';
import { AudioEngine } from '../audio/AudioEngine';
import { SaveManager } from '../save/SaveManager';
import { Vec3 } from '../math/Vec3';
import type { GameSnapshot } from '../save/SnapshotSerializer';
import { serialize as serializeSnapshot } from '../save/SnapshotSerializer';

export interface GameOptions {
  difficulty: 'easy' | 'normal' | 'hard';
  faction: string;
  quality: Quality;
}

const DIFFICULTY: Record<string, AiDifficulty> = {
  easy: { economyMultiplier: 0.6, reactionDelay: 2 },
  normal: { economyMultiplier: 1, reactionDelay: 1 },
  hard: { economyMultiplier: 1.6, reactionDelay: 0.4 },
};

/** 游戏对外暴露给 React UI 的只读状态快照。 */
export interface UiSnapshot {
  crystal: number;
  energy: number;
  supply: number;
  supplyCap: number;
  time: number;
  selected: number;
  heroMode: boolean;
  fps: number;
  entities: number;
  tickMs: number;
  gameOver: boolean;
  winner: Team | null;
  heroHp: number;
  heroAmmo: number;
  heroSkillQ: number;
  heroSkillE: number;
  paused: boolean;
}

export class Game {
  readonly world = new World();
  time = new Time();
  readonly grid = new Grid();
  readonly astar: AStar;
  readonly flow: FlowField;
  readonly hash = new SpatialHash();
  readonly vision = new VisionState();
  readonly rescue = new RescueState();
  readonly paths: (import('../nav/AStar').PathResult | null)[] = new Array(Config.MAX_ENTITIES).fill(null);
  readonly commands = new CommandBuffer();
  readonly ctx: SimContext;
  readonly audio = new AudioEngine();
  readonly saves = new SaveManager();
  readonly input = new InputManager();
  readonly selection = new SelectionController();
  readonly commands_ui = new CommandController();
  readonly hero = new HeroController();
  readonly ai: EnemyAIController;
  renderer: Renderer | null = null;
  loop: GameLoop | null = null;
  private fx: FxSink = NOOP_FX;
  private options: GameOptions = { difficulty: 'normal', faction: 'alliance', quality: 'medium' };
  private canvas: HTMLCanvasElement | null = null;
  private fpsAcc = 0; private fpsFrames = 0; private fpsValue = 0;
  private lastTickMs = 0;
  /** UI 状态监听（React 订阅）。 */
  private uiListener: ((s: UiSnapshot) => void) | null = null;
  private uiAcc = 0;
  /** 英雄复活队列：记录死亡时刻与队伍。 */
  private respawnQueue: { team: Team; timer: number }[] = [];

  constructor() {
    this.astar = new AStar(this.grid);
    this.flow = new FlowField(this.grid);
    this.ai = new EnemyAIController(DIFFICULTY['normal']);
    this.ctx = {
      world: this.world, grid: this.grid, astar: this.astar, flow: this.flow,
      hash: this.hash, paths: this.paths, commands: this.commands, fx: NOOP_FX,
    };
  }

  /** 挂载到 canvas 并启动。 */
  start(canvas: HTMLCanvasElement, options: GameOptions): void {
    this.options = options;
    this.canvas = canvas;
    const map = loadData(this.world);
    this.grid.build(map);
    setupInitialEntities(this.world, map);
    rebuildCoverPoints(this.ctx);
    this.world.events.on('unit:damaged', ({ id }) => onUnitDamaged(this.rescue, this.world, id));
    this.aiUpdate = new EnemyAIController(DIFFICULTY[options.difficulty] ?? DIFFICULTY['normal']!);

    this.renderer = new Renderer(canvas, this.world, this.grid);
    this.renderer.applyQuality(options.quality);
    this.fx = this.renderer.particles;
    this.ctx.fx = this.renderer.particles;
    bindAudioEvents(this.world, this.audio);
    this.input.attach(canvas);

    // 失焦暂停
    window.addEventListener('blur', () => { if (this.loop) this.loop.focusPaused = true; });
    window.addEventListener('focus', () => { if (this.loop) this.loop.focusPaused = false; });

    this.loop = new GameLoop(
      () => this.tick(),
      (dt, _alpha) => this.render(dt),
      (realDt) => this.time.advance(realDt),
    );
    this.loop.start();
  }

  private aiUpdate!: EnemyAIController;

  /** 固定步长 tick：严格按规范系统顺序执行。 */
  private tick(): void {
    const t0 = performance.now();
    this.time.onTick();
    const dt = Config.FIXED_DT;

    // 1) Input：模式切换、英雄输入（写命令/直接控制）
    this.handleInputTick(dt);
    // 2) Command
    commandSystem(this.ctx);
    // AI 决策（写命令缓冲，等价于输入层）
    this.aiUpdate.update(this.ctx, dt);
    // AI 的命令在同一 tick 再执行一次（因其在 command 之后写入）
    commandSystem(this.ctx);
    // 重建空间哈希（供后续系统查询）
    this.rebuildHash();
    // Defilade 行为：掩体利用 + 伤员救援（在导航前写入移动意图）。
    coverSystem(this.ctx, dt);
    rescueSystem(this.ctx, this.rescue, dt);
    // 3) Navigation
    navigationSystem(this.ctx);
    // 4) Movement
    movementSystem(this.ctx);
    // 5) Combat
    combatSystem(this.ctx);
    // 6) Health
    healthSystem(this.ctx);
    // 7) Production
    productionSystem(this.ctx);
    // 8) Harvest
    harvestSystem(this.ctx);
    // 9) Construction
    constructionSystem(this.ctx);
    // 10) Vision（内部节流 0.2s）
    visionSystem(this.world, this.vision, dt);
    // 11) Animation 在渲染阶段按视锥更新
    // 12) Audio
    audioSystem(this.world, this.audio);
    // 13) Cleanup
    cleanupSystem(this.ctx);
    // 英雄复活
    this.updateRespawn(dt);
    // 胜负检测后停止 AI
    if (this.world.gameOver) this.time.paused = true;

    this.lastTickMs = performance.now() - t0;
  }

  private handleInputTick(dt: number): void {
    const input = this.input;
    // Tab 切换模式
    if (input.pressed('Tab')) {
      const on = !input.heroModeActive;
      input.heroModeActive = on;
      this.renderer?.camera.setHeroMode(on);
      this.selection.clearSelection(this.world);
      this.world.events.emit('mode:changed', { hero: on });
      this.audio.resume();
      if (on && document.pointerLockElement !== this.canvas) void this.canvas?.requestPointerLock();
      if (!on && document.pointerLockElement) document.exitPointerLock();
    }
    // F3 调试面板
    if (input.pressed('F3') && this.renderer) this.renderer.debug.setVisible(!this.renderer.debug.stats.visible);
    // ESC 暂停由 UI 层处理（这里仅暂停仿真）
    if (input.pressed('Escape')) this.time.paused = !this.time.paused;

    if (input.heroModeActive) {
      this.hero.syncHero(this.world);
      this.hero.update(this.world, input, this.renderer!.camera, dt);
    }
    // 非英雄模式：每帧处理选择/命令（渲染帧也需要，这里用 tick 保证确定性）
    if (!input.heroModeActive && this.canvas && this.renderer) {
      this.selection.update(this.world, input, this.renderer.camera.rtsCamera, this.canvas, this.renderer.camera);
      this.commands_ui.update(this.world, input, this.selection, this.renderer.camera,
        this.commands, this.renderer.camera.rtsCamera, this.canvas, dt);
    }
  }

  private rebuildHash(): void {
    this.hash.clear();
    const t = this.world.transform;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (this.world.entities.isAlive(id)) this.hash.insert(id, t.px[id]!, t.pz[id]!);
    }
  }

  private render(dt: number): void {
    if (!this.renderer) return;
    const alpha = this.time.alpha;
    // 英雄位置（alpha 插值）
    let heroPos: Vec3 | null = null;
    if (this.hero.state.id >= 0) {
      const id = this.hero.state.id;
      const t = this.world.transform;
      const hp = new Vec3(
        t.prevX[id]! + (t.px[id]! - t.prevX[id]!) * alpha,
        t.prevY[id]! + (t.py[id]! - t.prevY[id]!) * alpha,
        t.prevZ[id]! + (t.pz[id]! - t.prevZ[id]!) * alpha,
      );
      heroPos = hp;
    }
    this.renderer.render(this.world, this.vision, dt, alpha, heroPos);
    this.fpsAcc += dt; this.fpsFrames++;
    if (this.fpsAcc >= 0.5) { this.fpsValue = this.fpsFrames / this.fpsAcc; this.fpsAcc = 0; this.fpsFrames = 0; }
    this.audio.setListener(this.renderer.camera.focusX, this.renderer.camera.focusZ);
    // UI 状态推送（每 0.1s）
    this.uiAcc += dt;
    if (this.uiAcc >= 0.1) { this.uiAcc = 0; this.pushUi(); }
    this.input.endFrame();
  }

  private updateRespawn(dt: number): void {
    // 检测玩家英雄死亡并排队复活
    const heroId = this.hero.state.id;
    if (heroId >= 0 && !this.world.entities.isAlive(heroId)) {
      this.hero.state.id = -1;
      this.respawnQueue.push({ team: Team.Player, timer: Config.HERD_RESPAWN });
    }
    for (let i = this.respawnQueue.length - 1; i >= 0; i--) {
      const q = this.respawnQueue[i]!;
      q.timer -= dt;
      if (q.timer > 0) continue;
      this.respawnQueue.splice(i, 1);
      const hq = q.team === Team.Player ? this.world.playerHQ : this.world.enemyHQ;
      if (hq < 0 || !this.world.entities.isAlive(hq)) continue;
      const def = this.world.unitDefs.find((d) => d.kind === EntityKind.Hero);
      if (!def) continue;
      const id = spawnEntity(this.world, {
        kind: EntityKind.Hero, team: q.team,
        x: this.world.transform.px[hq]! + 6, z: this.world.transform.pz[hq]! + 6, def,
      });
      if (id >= 0) this.world.events.emit('hero:respawn', { id });
    }
  }

  /** 玩家命令：生产单位（供 UI 调用）。 */
  produce(kind: EntityKind): void {
    const producer = this.findProducer(kind);
    if (producer < 0) return;
    this.commands.push(CommandType.Produce, [producer], 0, 0, -1, kind);
  }

  /** 玩家命令：开始建造（供 UI 调用）。 */
  beginBuild(kind: EntityKind): void { this.commands_ui.buildKind = kind; }

  /** 存档（供 UI 调用）。 */
  async save(name: string): Promise<boolean> {
    return this.saves.save(name, this.world, this.time.simTime, this.time.tick);
  }
  async load(name: string): Promise<boolean> {
    const r = await this.saves.load(name, this.world);
    if (!r) return false;
    this.time.simTime = r.simTime; this.time.tick = r.tick;
    this.vision.version++;
    return true;
  }

  setQuality(q: Quality): void { this.renderer?.applyQuality(q); }
  setVolume(v: number): void { this.audio.setVolume(v); }
  togglePause(): void { this.time.paused = !this.time.paused; this.pushUi(); }

  /** 重启对局：清空世界并重新初始化。 */
  restart(options: GameOptions): void {
    this.world.clear();
    this.time = new Time();
    this.paths.fill(null);
    this.respawnQueue.length = 0;
    this.hero.state.id = -1;
    this.options = options;
    const map = loadData(this.world);
    this.grid.build(map);
    setupInitialEntities(this.world, map);
    rebuildCoverPoints(this.ctx);
    this.world.events.on('unit:damaged', ({ id }) => onUnitDamaged(this.rescue, this.world, id));
    this.aiUpdate = new EnemyAIController(DIFFICULTY[options.difficulty] ?? DIFFICULTY['normal']!);
    this.vision.version++;
    this.time.paused = false;
    this.pushUi();
  }

  dispose(): void {
    this.loop?.stop();
    this.renderer?.dispose();
  }

  onUi(listener: (s: UiSnapshot) => void): void { this.uiListener = listener; this.pushUi(); }

  private pushUi(): void {
    if (!this.uiListener) return;
    const w = this.world;
    let heroHp = 0, heroAmmo = 0, q = 0, e = 0;
    const hid = this.hero.state.id;
    if (hid >= 0 && w.entities.isAlive(hid)) {
      heroHp = w.health.hp[hid]! + w.hero.shield[hid]!;
      heroAmmo = w.hero.ammo[hid]!;
      q = w.hero.skillQ[hid]!; e = w.hero.skillE[hid]!;
    }
    this.uiListener({
      crystal: Math.floor(w.player.crystal), energy: Math.floor(w.player.energy),
      supply: w.player.supply, supplyCap: w.player.supplyCap,
      time: this.time.simTime, selected: this.selection.state.ids.length,
      heroMode: this.input.heroModeActive,
      fps: Math.round(this.fpsValue), entities: w.entities.countAlive,
      tickMs: this.lastTickMs, gameOver: w.gameOver, winner: w.winner,
      heroHp, heroAmmo, heroSkillQ: q, heroSkillE: e, paused: this.time.paused,
    });
  }

  /** 找能生产某单位的生产建筑。 */
  private findProducer(kind: EntityKind): EntityId {
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (!this.world.entities.isAlive(id) || this.world.unit.team[id] !== Team.Player) continue;
      const k = this.world.unit.kind[id]!;
      if (kind === EntityKind.Worker && k === EntityKind.HQ) return id;
      if (kind === EntityKind.Soldier && k === EntityKind.Barracks) return id;
      if (kind === EntityKind.Tank && k === EntityKind.Factory) return id;
    }
    return -1;
  }

  /** 暴露快照（供测试/调试）。 */
  makeSnapshot(): GameSnapshot {
    return serializeSnapshot(this.world, this.time.simTime, this.time.tick);
  }
}
