// 游戏总控：编排 World、所有系统（固定顺序）、渲染、输入、AI、音频、存档与模式切换。
import { World, spawnEntity } from './World';
import { Time } from './Time';
import { GameLoop } from './GameLoop';
import { Config } from './Config';
import { EntityId, Team } from './Types';
import { EntityKind } from './Types';
import { Grid } from '../nav/Grid';
import { AStar } from '../nav/AStar';
import { createPathResult, type PathResult } from '../nav/AStar';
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
import { coverSystem, rebuildCoverPoints, registerStaticCover } from '../systems/CoverSystem';
import { buildPropLayout, type PropLayout } from '../render/PropLayout';
import { RescueState, rescueSystem, onUnitDamaged } from '../systems/RescueSystem';
import { FortificationState, fortificationSystem } from '../systems/FortificationSystem';
import { NOOP_FX } from '../systems/SimContext';
import { defForKind, loadData, setupInitialEntities } from '../data/DataLoader';
import { producerKindFor } from './Kinds';
import type { MapDef } from '../data/DataTypes';
import { EnemyAIController, type AiDifficulty } from '../ai/EnemyAIController';
import { Renderer, type Quality } from '../render/Renderer';
import { Overlay2D } from '../render/Overlay2D';
import { InputManager } from '../input/InputManager';
import { SelectionController } from '../input/SelectionController';
import { CommandController } from '../input/CommandController';
import { HeroController } from '../input/HeroController';
import { AudioEngine } from '../audio/AudioEngine';
import { SaveManager } from '../save/SaveManager';
import { Vec3 } from '../math/Vec3';
import type { GameSnapshot } from '../save/SnapshotSerializer';
import { serialize as serializeSnapshot } from '../save/SnapshotSerializer';

/** 渲染热路径复用的英雄位置（避免每帧 new Vec3）。 */
const _heroPos = new Vec3();

export interface GameOptions {
  difficulty: 'easy' | 'normal' | 'hard';
  faction: string;
  quality: Quality;
  /** 地图 ID（arena01 / arena02）；缺省使用默认地图。 */
  mapId?: string;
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
  /** 当前选中的工程兵数量（建造按钮可用性）。 */
  selectedWorkers: number;
  /** 当前选中且有待生产队列的生产建筑（-1 表示无）。 */
  producerId: number;
  /** 该建筑的生产队列（EntityKind 列表）与队首进度 0..1。 */
  queue: number[];
  queueProgress: number;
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
  heroReload: number;
  heroMaxAmmo: number;
  paused: boolean;
  debugVisible: boolean;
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
  /** 工事运行时状态（混凝土墙动态阻挡登记等）。 */
  readonly fort = new FortificationState();
  /** 当前对局地图定义（读档/重开时重建导航网格用）。 */
  private currentMap: MapDef | null = null;
  readonly paths: PathResult[] = Array.from({ length: Config.MAX_ENTITIES }, () => createPathResult());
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
  overlay: Overlay2D | null = null;
  loop: GameLoop | null = null;
  private fx: FxSink = NOOP_FX;
  private options: GameOptions = { difficulty: 'normal', faction: 'alliance', quality: 'medium' };
  private canvas: HTMLCanvasElement | null = null;
  /** 当前地图的确定性道具布局（渲染与掩体共用同一份数据）。 */
  private propLayout: PropLayout = { props: [], covers: [] };
  /** 资产首屏加载期间暂停 3D 渲染：把 GPU/图片解码资源让给 GLB 贴图解析，加载完成后恢复。 */
  private suspendRender = false;
  private fpsAcc = 0; private fpsFrames = 0; private fpsValue = 0;
  private lastTickMs = 0;
  /** UI 状态监听（React 订阅）。 */
  private uiListener: ((s: UiSnapshot) => void) | null = null;
  private uiAcc = 0;
  /** 英雄复活队列：记录死亡时刻与队伍。 */
  private respawnQueue: { team: Team; timer: number }[] = [];
  /** 世界事件监听只绑定一次（World.clear 不会清空事件总线，避免重开叠加监听器）。 */
  private listenersBound = false;
  private readonly onResize = (): void => {
    if (this.renderer) this.renderer.resize(window.innerWidth, window.innerHeight);
    this.overlay?.resize(window.innerWidth, window.innerHeight);
  };
  private readonly onBlur = (): void => { if (this.loop) this.loop.focusPaused = true; };
  private readonly onFocus = (): void => { if (this.loop) this.loop.focusPaused = false; };
  /** 首次用户交互（点击/按键）后启动 Web Audio 上下文：RTS 模式下也有音效。 */
  private readonly onUserGesture = (): void => { this.audio.resume(); };
  private windowListenersBound = false;

  constructor() {
    this.astar = new AStar(this.grid);
    this.flow = new FlowField(this.grid);
    this.ai = new EnemyAIController(DIFFICULTY['normal']);
    this.ctx = {
      world: this.world, grid: this.grid, astar: this.astar, flow: this.flow,
      hash: this.hash, paths: this.paths, commands: this.commands, fx: NOOP_FX, fort: this.fort,
    };
  }

  /** 挂载到 canvas 并启动。 */
  start(canvas: HTMLCanvasElement, options: GameOptions): void {
    this.options = options;
    this.canvas = canvas;
    this.world.playerFaction = options.faction;
    const map = loadData(this.world, options.mapId);
    this.currentMap = map;
    this.grid.build(map);
    this.fort.reset();
    this.flow.invalidate();
    setupInitialEntities(this.world, map);
    this.propLayout = buildPropLayout(map);
    registerStaticCover(this.propLayout.covers);
    rebuildCoverPoints(this.ctx);
    this.bindWorldEvents();
    this.aiUpdate = new EnemyAIController(DIFFICULTY[options.difficulty] ?? DIFFICULTY['normal']!);

    this.renderer = new Renderer(canvas, this.world, this.grid);
    this.renderer.applyQuality(options.quality);
    this.renderer.setPropLayout(this.propLayout.props);
    this.renderer.setFaction(options.faction);
    // 开局镜头对准玩家主基地：否则会停在默认 (0,0) 的未探索黑雾里，看不到自己的部队。
    if (this.world.playerHQ >= 0) {
      this.renderer.camera.focusOn(
        this.world.transform.px[this.world.playerHQ]!,
        this.world.transform.pz[this.world.playerHQ]!,
      );
    }
    // WebGL 上下文恢复后重建材质/阴影/后处理，并恢复当前画质档位。
    this.renderer.onContextRestored = () => {
      this.renderer?.restoreAfterContextLoss();
      if (this.loop) this.loop.focusPaused = false;
    };
    this.renderer.onContextLost = () => { if (this.loop) this.loop.focusPaused = true; };
    this.fx = this.renderer.particles;
    this.ctx.fx = this.renderer.particles;
    this.overlay = new Overlay2D(canvas.parentElement ?? document.body);
    this.input.attach(canvas);

    // 失焦暂停（只绑定一次，dispose 时移除，避免重复 start 叠加监听器）。
    if (!this.windowListenersBound) {
      this.windowListenersBound = true;
      window.addEventListener('blur', this.onBlur);
      window.addEventListener('focus', this.onFocus);
      window.addEventListener('resize', this.onResize);
      window.addEventListener('pointerdown', this.onUserGesture);
      window.addEventListener('keydown', this.onUserGesture);
    }
    this.onResize();

    this.loop = new GameLoop(
      () => this.tick(),
      (dt, alpha) => this.render(dt, alpha),
      (realDt) => this.time.advance(realDt),
      () => this.time.alpha,
    );
    this.loop.start();
  }

  /** 绑定世界事件（只绑定一次）。 */
  private bindWorldEvents(): void {
    if (this.listenersBound) return;
    this.listenersBound = true;
    this.world.events.on('unit:damaged', ({ id }) => onUnitDamaged(this.rescue, this.world, id));
    // 英雄阵亡：15 秒后自动在基地复活（双方都适用，胜负只看主基地）。
    this.world.events.on('unit:died', ({ id, team }) => {
      if (this.world.unit.kind[id] !== EntityKind.Hero) return;
      if (this.hero.state.id === id) this.hero.state.id = -1;
      // 英雄阵亡时退出越肩模式，避免相机停在尸体位置。
      if (team === Team.Player && this.input.heroModeActive) this.setHeroMode(false);
      this.queueHeroRespawn(team);
    });
    // 音效事件只绑定一次（与上面的事件监听共用守卫，避免重复 start 后音效叠加播放）。
    bindAudioEvents(this.world, this.audio);
  }

  /** 入队英雄复活，避免同一队伍重复排队。 */
  private queueHeroRespawn(team: Team): void {
    for (const q of this.respawnQueue) if (q.team === team) return;
    this.respawnQueue.push({ team, timer: Config.HERO_RESPAWN });
  }

  private aiUpdate!: EnemyAIController;

  /** 固定步长 tick：严格按规范系统顺序执行。 */
  private tick(): void {
    // WebGL 上下文丢失期间暂停仿真，恢复后从原状态继续。
    if (this.renderer?.contextLost) return;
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
    // 9b) 工事与战地医疗：混凝土墙动态阻挡、地雷触发、铁丝网减速、医疗帐篷/医疗兵治疗
    fortificationSystem(this.ctx, this.fort, dt);
    // 10) Vision（内部节流 0.2s）
    visionSystem(this.world, this.vision, dt);
    // 11) Animation 在渲染阶段按视锥更新
    // 12) Audio
    audioSystem(this.world, this.audio);
    // 13) Cleanup
    cleanupSystem(this.ctx);
    // 英雄复活
    this.updateRespawn(dt);
    // 胜负检测后停止仿真
    if (this.world.gameOver) this.time.paused = true;

    this.lastTickMs = performance.now() - t0;
    // 一个 tick 内消费一次输入：避免追帧时同一次按键被处理多次。
    this.input.endFrame();
  }

  private handleInputTick(dt: number): void {
    const input = this.input;
    // Tab 切换模式
    if (input.pressed('Tab')) this.setHeroMode(!input.heroModeActive);
    // F3 调试面板
    if (input.pressed('F3') && this.renderer) this.renderer.debug.setVisible(!this.renderer.debug.stats.visible);
    // ESC 暂停由 React UI 层统一处理（App.tsx），仿真层不再重复切换，避免双重取反。

    this.world.heroControlled = input.heroModeActive;
    // 始终同步玩家英雄实体引用（UI 状态/复活后自动接管都依赖它）。
    this.hero.syncHero(this.world);
    if (input.heroModeActive) {
      this.hero.update(this.world, input, this.renderer!.camera, dt, this.fx);
    }
    // 非英雄模式：每 tick 处理选择/命令（保证确定性）
    if (!input.heroModeActive && this.canvas && this.renderer) {
      this.selection.update(this.world, input, this.renderer.camera.rtsCamera, this.canvas, this.renderer.camera);
      this.commands_ui.update(this.world, input, this.selection, this.renderer.camera,
        this.commands, this.renderer.camera.rtsCamera, this.canvas, dt);
    }
  }

  /** 切换 RTS/英雄模式（Tab 与命令卡共用）。 */
  setHeroMode(on: boolean): void {
    if (this.input.heroModeActive === on) return;
    this.input.heroModeActive = on;
    this.world.heroControlled = on;
    if (on) {
      // 进入英雄模式时让相机朝向与英雄当前朝向一致，避免瞬间甩头。
      const hid = this.hero.state.id;
      if (hid >= 0 && this.world.entities.isAlive(hid) && this.renderer) {
        this.renderer.camera.heroYaw = this.world.transform.yaw[hid]!;
        this.renderer.camera.heroPitch = 0;
        // 停止 RTS 的自动移动/攻击，英雄完全由 HeroController 接管。
        const u = this.world.unit;
        u.hasMove[hid] = 0; u.state[hid] = 0; u.target[hid] = -1; u.flowMode[hid] = 0;
        this.paths[hid]!.length = 0;
      }
    }
    this.renderer?.camera.setHeroMode(on);
    this.selection.clearSelection(this.world);
    this.world.events.emit('mode:changed', { hero: on });
    this.audio.resume();
    if (on && document.pointerLockElement !== this.canvas) {
      const lock: unknown = this.canvas?.requestPointerLock();
      if (lock instanceof Promise) void lock.catch(() => { /* 浏览器可能拒绝，不影响键盘操作 */ });
    }
    if (!on && document.pointerLockElement) document.exitPointerLock();
    this.pushUi();
  }

  toggleHeroMode(): void { this.setHeroMode(!this.input.heroModeActive); }

  private rebuildHash(): void {
    this.hash.clear();
    const t = this.world.transform;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (this.world.entities.isAlive(id)) this.hash.insert(id, t.px[id]!, t.pz[id]!);
    }
  }

  /** 进入对局加载写实资产时暂停 3D 渲染（加载遮罩期间），避免与贴图解码争抢 GPU。 */
  setLoading(loading: boolean): void { this.suspendRender = loading; }

  private render(dt: number, alpha: number): void {
    if (!this.renderer || this.suspendRender) return;
    // 英雄位置（alpha 插值）：复用模块级向量，渲染热路径零分配。
    let heroPos: Vec3 | null = null;
    const hid = this.hero.state.id;
    if (hid >= 0 && this.world.entities.isAlive(hid)) {
      const t = this.world.transform;
      _heroPos.set(
        t.prevX[hid]! + (t.px[hid]! - t.prevX[hid]!) * alpha,
        t.prevY[hid]! + (t.py[hid]! - t.prevY[hid]!) * alpha,
        t.prevZ[hid]! + (t.pz[hid]! - t.prevZ[hid]!) * alpha,
      );
      heroPos = _heroPos;
    }
    const t0 = performance.now();
    this.renderer.render(this.world, this.vision, dt, alpha, heroPos);
    // Canvas2D 覆盖层：框选矩形 + 血条 + 英雄准星（与 WebGL 场景分离）。
    this.overlay?.draw(this.world, this.selection.state, this.renderer.camera.active, this.input.heroModeActive);
    const debug = this.renderer.debug;
    debug.stats.renderMs = performance.now() - t0;
    debug.stats.drawCalls = this.renderer.renderer.info.render.calls;
    this.fpsAcc += dt; this.fpsFrames++;
    if (this.fpsAcc >= 0.5) { this.fpsValue = this.fpsFrames / this.fpsAcc; this.fpsAcc = 0; this.fpsFrames = 0; }
    debug.stats.fps = Math.round(this.fpsValue);
    debug.stats.entities = this.world.entities.countAlive;
    debug.stats.tickMs = this.lastTickMs;
    if (debug.stats.visible) debug.drawPaths(this.paths, this.world.transform.px, this.world.transform.pz, Config.MAX_ENTITIES);
    this.audio.setListener(this.renderer.camera.focusX, this.renderer.camera.focusZ);
    // UI 状态推送（每 0.1s）
    this.uiAcc += dt;
    if (this.uiAcc >= 0.1) { this.uiAcc = 0; this.pushUi(); }
    // 暂停时没有 tick，仍需清理单帧输入，避免恢复后误触发积压的按键/点击。
    if (this.time.paused) this.input.endFrame();
  }

  private updateRespawn(dt: number): void {
    // 英雄死亡在 unit:died 事件里入队；这里只推进计时并复活。
    for (let i = this.respawnQueue.length - 1; i >= 0; i--) {
      const q = this.respawnQueue[i]!;
      q.timer -= dt;
      if (q.timer > 0) continue;
      this.respawnQueue.splice(i, 1);
      const hq = q.team === Team.Player ? this.world.playerHQ : this.world.enemyHQ;
      if (hq < 0 || !this.world.entities.isAlive(hq)) continue;
      const def = defForKind(this.world, EntityKind.Hero);
      if (!def) continue;
      const id = spawnEntity(this.world, {
        kind: EntityKind.Hero, team: q.team,
        x: this.world.transform.px[hq]! + 6, z: this.world.transform.pz[hq]! + 6, def,
      });
      if (id >= 0) {
        this.world.events.emit('hero:respawn', { id });
        if (q.team === Team.Player) this.hero.state.id = id;
      }
    }
  }

  /** 玩家命令：生产单位（供 UI 调用）。 */
  produce(kind: EntityKind): void {
    const producer = this.findProducer(kind);
    if (producer < 0) {
      this.world.events.emit('toast', { text: '缺少可用的生产建筑', duration: 1.5 });
      return;
    }
    this.commands.push(CommandType.Produce, [producer], 0, 0, -1, kind);
  }

  /** 玩家命令：取消队尾一项生产并全额退款（优先作用于选中的生产建筑）。 */
  cancelProduction(): void {
    const ids = this.selection.state.ids;
    let producer = -1;
    for (const id of ids) {
      if (this.world.entities.isAlive(id) && this.world.unit.team[id] === Team.Player && this.world.production.queueLen[id]! > 0) {
        producer = id; break;
      }
    }
    if (producer < 0) {
      for (let id = 0; id < Config.MAX_ENTITIES; id++) {
        if (this.world.entities.isAlive(id) && this.world.unit.team[id] === Team.Player && this.world.production.queueLen[id]! > 0) {
          producer = id; break;
        }
      }
    }
    if (producer < 0) return;
    this.commands.push(CommandType.CancelProduction, [producer]);
  }

  /** 玩家命令：开始建造（供 UI 调用）。 */
  beginBuild(kind: EntityKind): void { this.commands_ui.buildKind = kind; }
  cancelBuild(): void { this.commands_ui.buildKind = 0; }

  /** 命令卡：停止选中单位。 */
  stopSelected(): void {
    const ids = this.selection.state.ids;
    if (ids.length === 0) return;
    this.commands.push(CommandType.Stop, ids);
  }

  /** 命令卡：攻击移动到当前相机焦点。 */
  attackMoveSelected(): void {
    const ids = this.selection.state.ids;
    if (ids.length === 0 || !this.renderer) return;
    this.commands.push(CommandType.AttackMove, ids, this.renderer.camera.focusX, this.renderer.camera.focusZ);
  }

  /** 命令卡：移动到当前相机焦点（无需再点地面）。 */
  moveSelectedToFocus(): void {
    const ids = this.selection.state.ids;
    if (ids.length === 0 || !this.renderer) return;
    this.commands.push(CommandType.Move, ids, this.renderer.camera.focusX, this.renderer.camera.focusZ);
  }

  /**
   * 智能命令（小地图右键/快捷指令）：优先攻击光标下敌人，其次采集资源，
   * 否则移动；建造模式下只派工人放置建筑。
   */
  issueSmartCommand(x: number, z: number): void {
    const ids = this.selection.state.ids;
    if (ids.length === 0 || this.input.heroModeActive) return;
    if (this.commands_ui.buildKind !== 0) {
      const workers = ids.filter((id) => this.world.unit.kind[id] === EntityKind.Worker);
      if (workers.length > 0) {
        this.commands.push(CommandType.Build, workers, x, z, -1, this.commands_ui.buildKind);
        this.commands_ui.buildKind = 0;
      } else {
        this.world.events.emit('toast', { text: '需要选中工人才能建造', duration: 1.5 });
      }
      return;
    }
    // 光标附近实体：敌人优先，其次资源点。
    let enemy = -1, resource = -1, bestD = 6 * 6;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (!this.world.entities.isAlive(id)) continue;
      const dx = this.world.transform.px[id]! - x, dz = this.world.transform.pz[id]! - z;
      const d2 = dx * dx + dz * dz;
      if (d2 >= bestD) continue;
      const team = this.world.unit.team[id]!;
      const kind = this.world.unit.kind[id]!;
      if (team === Team.Enemy) { enemy = id; bestD = d2; }
      else if (team === Team.Neutral && (kind === EntityKind.Crystal || kind === EntityKind.EnergyNode)) resource = id;
    }
    if (enemy >= 0) {
      this.commands.push(CommandType.Attack, ids, x, z, enemy);
      return;
    }
    if (resource >= 0) {
      const workers = ids.filter((id) => this.world.unit.kind[id] === EntityKind.Worker);
      if (workers.length > 0) { this.commands.push(CommandType.Harvest, workers, 0, 0, resource); return; }
    }
    this.commands.push(CommandType.Move, ids, x, z);
  }

  /** 存档（供 UI 调用）。 */
  async save(name: string): Promise<boolean> {
    return this.saves.save(name, this.world, this.time.simTime, this.time.tick);
  }
  async load(name: string): Promise<boolean> {
    const r = await this.saves.load(name, this.world);
    if (!r) return false;
    this.time = new Time();
    this.time.simTime = r.simTime; this.time.tick = r.tick;
    this.time.paused = false;
    // 读档后清空瞬时输入/路径/复活队列，避免旧对局残留。
    for (const path of this.paths) path.length = 0;
    this.respawnQueue.length = 0;
    this.commands.clear();
    this.commands_ui.buildKind = 0;
    this.hero.state.id = -1;
    this.hero.syncHero(this.world);
    this.selection.reset(this.world);
    this.rescue.bleedTimer.fill(0);
    this.rescue.rescuedBy.fill(-1);
    if (this.input.heroModeActive) this.setHeroMode(false);
    // 读档后重建导航网格（清除旧的动态阻挡），工事状态、流场与掩体点按存档实体重新生成。
    if (this.currentMap) this.grid.build(this.currentMap);
    this.fort.reset();
    this.flow.invalidate();
    rebuildCoverPoints(this.ctx);
    this.aiUpdate = new EnemyAIController(DIFFICULTY[this.options.difficulty] ?? DIFFICULTY['normal']!);
    // 存档不记录复活倒计时：读档时缺失英雄的队伍重新排队，避免永久少一个英雄。
    for (const team of [Team.Player, Team.Enemy]) {
      let found = false;
      for (let id = 0; id < Config.MAX_ENTITIES; id++) {
        if (!this.world.entities.isAlive(id)) continue;
        if (this.world.unit.kind[id] === EntityKind.Hero && this.world.unit.team[id] === team) { found = true; break; }
      }
      if (!found) this.queueHeroRespawn(team);
    }
    this.renderer?.camera.focusOn(
      this.world.transform.px[this.world.playerHQ] ?? 0,
      this.world.transform.pz[this.world.playerHQ] ?? 0,
    );
    this.vision.visible.fill(0);
    this.vision.explored.fill(0);
    this.vision.timer = 0;
    this.vision.version++;
    this.pushUi();
    return true;
  }

  setQuality(q: Quality): void { this.renderer?.applyQuality(q); }
  setVolume(v: number): void { this.audio.setVolume(v); }
  togglePause(): void { this.setPaused(!this.time.paused); }
  /** 显式设置暂停状态（UI 与仿真唯一入口）。 */
  setPaused(paused: boolean): void { this.time.paused = paused; this.pushUi(); }

  /** 重启对局：清空世界并重新初始化。 */
  restart(options: GameOptions): void {
    this.world.clear();
    this.time = new Time();
    for (const path of this.paths) path.length = 0;
    this.respawnQueue.length = 0;
    this.commands.clear();
    this.commands_ui.buildKind = 0;
    this.selection.reset(this.world);
    this.rescue.bleedTimer.fill(0);
    this.rescue.rescuedBy.fill(-1);
    this.hero.state.id = -1;
    this.setHeroMode(false);
    this.options = options;
    this.world.playerFaction = options.faction;
    const map = loadData(this.world, options.mapId);
    this.currentMap = map;
    this.grid.build(map);
    this.fort.reset();
    this.flow.invalidate();
    setupInitialEntities(this.world, map);
    this.propLayout = buildPropLayout(map);
    registerStaticCover(this.propLayout.covers);
    rebuildCoverPoints(this.ctx);
    this.bindWorldEvents();
    this.aiUpdate = new EnemyAIController(DIFFICULTY[options.difficulty] ?? DIFFICULTY['normal']!);
    // 迷雾重置为未探索
    this.vision.visible.fill(0);
    this.vision.explored.fill(0);
    this.vision.timer = 0;
    this.vision.version++;
    this.renderer?.applyQuality(options.quality);
    this.renderer?.setPropLayout(this.propLayout.props);
    this.renderer?.setFaction(options.faction);
    this.renderer?.camera.setHeroMode(false);
    if (this.world.playerHQ >= 0) {
      this.renderer?.camera.focusOn(
        this.world.transform.px[this.world.playerHQ]!,
        this.world.transform.pz[this.world.playerHQ]!,
      );
    }
    this.time.paused = false;
    this.pushUi();
  }

  dispose(): void {
    this.loop?.stop();
    if (this.windowListenersBound) {
      window.removeEventListener('blur', this.onBlur);
      window.removeEventListener('focus', this.onFocus);
      window.removeEventListener('resize', this.onResize);
      window.removeEventListener('pointerdown', this.onUserGesture);
      window.removeEventListener('keydown', this.onUserGesture);
      this.windowListenersBound = false;
    }
    this.overlay?.dispose();
    this.renderer?.dispose();
  }

  onUi(listener: (s: UiSnapshot) => void): void { this.uiListener = listener; this.pushUi(); }

  private pushUi(): void {
    if (!this.uiListener) return;
    const w = this.world;
    let heroHp = 0, heroAmmo = 0, q = 0, e = 0, reload = 0, maxAmmo = 0;
    const hid = this.hero.state.id;
    if (hid >= 0 && w.entities.isAlive(hid)) {
      heroHp = w.health.hp[hid]! + w.hero.shield[hid]!;
      heroAmmo = w.hero.ammo[hid]!;
      q = w.hero.skillQ[hid]!; e = w.hero.skillE[hid]!;
      reload = w.hero.reloadTimer[hid]!;
      maxAmmo = w.hero.maxAmmo[hid]!;
    }
    // 选中信息：工程兵数量、生产建筑队列与队首进度（命令卡按钮状态 / 取消生产）。
    let selectedWorkers = 0;
    let producerId = -1;
    const selIds = this.selection.state.ids;
    for (const id of selIds) {
      if (!w.entities.isAlive(id)) continue;
      if (w.unit.kind[id] === EntityKind.Worker && w.unit.team[id] === Team.Player) selectedWorkers++;
      if (producerId < 0 && w.unit.team[id] === Team.Player && w.production.queueLen[id]! > 0) producerId = id;
    }
    const queue: number[] = [];
    let queueProgress = 0;
    if (producerId >= 0) {
      const len = w.production.queueLen[producerId]!;
      const base = producerId * 8;
      for (let i = 0; i < len; i++) queue.push(w.production.queue[base + i]!);
      const first = queue[0] !== undefined ? defForKind(w, queue[0] as EntityKind) : undefined;
      const buildTime = first && first.buildTime > 0 ? first.buildTime : 6;
      queueProgress = Math.max(0, Math.min(1, w.production.timer[producerId]! / buildTime));
    }
    this.uiListener({
      crystal: Math.floor(w.player.crystal), energy: Math.floor(w.player.energy),
      supply: w.player.supply, supplyCap: w.player.supplyCap,
      time: this.time.simTime, selected: this.selection.state.ids.length,
      selectedWorkers, producerId, queue, queueProgress,
      heroMode: this.input.heroModeActive,
      fps: Math.round(this.fpsValue), entities: w.entities.countAlive,
      tickMs: this.lastTickMs, gameOver: w.gameOver, winner: w.winner,
      heroHp, heroAmmo, heroSkillQ: q, heroSkillE: e,
      heroReload: reload, heroMaxAmmo: maxAmmo,
      paused: this.time.paused,
      debugVisible: this.renderer?.debug.stats.visible ?? false,
    });
  }

  /** 找能生产某单位的生产建筑。 */
  private findProducer(kind: EntityKind): EntityId {
    const want = producerKindFor(kind);
    if (want === null) return -1;
    const c = this.world.construction;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (!this.world.entities.isAlive(id) || this.world.unit.team[id] !== Team.Player) continue;
      if (this.world.unit.kind[id] !== want) continue;
      // 未完工建筑不能生产
      if (c.buildTime[id]! > 0 && c.completed[id] === 0) continue;
      return id;
    }
    return -1;
  }

  /** 暴露快照（供测试/调试）。 */
  makeSnapshot(): GameSnapshot {
    return serializeSnapshot(this.world, this.time.simTime, this.time.tick);
  }
}
