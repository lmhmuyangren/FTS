// 自研轻量 ECS：组件用 SoA（结构化数组）存储，以 entityId 为索引。
// 预分配 4096 实体槽位，复用对象池，热路径零分配。
import { Config } from './Config';
import { EntityId } from './Types';

const N = Config.MAX_ENTITIES;

/** 实体元数据：每槽位带 generation 防止悬空引用。 */
export class EntityStore {
  private readonly alive = new Uint8Array(N);
  private readonly generation = new Uint16Array(N);
  private readonly free: number[] = [];
  private nextId = 0;
  private count = 0;

  constructor() {
    // 预填充空闲列表（倒序，使小 id 优先复用）。
    for (let i = N - 1; i >= 0; i--) this.free.push(i);
  }

  create(): EntityId {
    const id = this.free.pop() ?? -1;
    if (id < 0) return -1;
    this.alive[id] = 1;
    this.count++;
    return id;
  }

  destroy(id: EntityId): void {
    if (id < 0 || id >= N || this.alive[id] === 0) return;
    this.alive[id] = 0;
    this.generation[id] = (this.generation[id]! + 1) & 0xffff;
    this.free.push(id);
    this.count--;
  }

  /** 用指定 id 创建实体（存档还原用）：从空闲表移除该 id。 */
  createWithId(id: EntityId): EntityId {
    if (id < 0 || id >= N || this.alive[id] === 1) return -1;
    const i = this.free.indexOf(id);
    if (i < 0) return -1;
    this.free.splice(i, 1);
    this.alive[id] = 1;
    this.count++;
    return id;
  }

  isAlive(id: EntityId): boolean { return id >= 0 && id < N && this.alive[id] === 1; }
  getGeneration(id: EntityId): number { return this.generation[id] ?? 0; }
  get countAlive(): number { return this.count; }
  clear(): void {
    this.alive.fill(0); this.generation.fill(0);
    this.free.length = 0;
    for (let i = N - 1; i >= 0; i--) this.free.push(i);
    this.nextId = 0; this.count = 0;
  }
}

/** 位置/变换组件（SoA）：含上一 tick 位置用于渲染插值。 */
export class TransformStore {
  readonly px = new Float32Array(N);
  readonly py = new Float32Array(N);
  readonly pz = new Float32Array(N);
  readonly prevX = new Float32Array(N);
  readonly prevY = new Float32Array(N);
  readonly prevZ = new Float32Array(N);
  readonly yaw = new Float32Array(N);
  readonly sx = new Float32Array(N);
  readonly sy = new Float32Array(N);
  readonly sz = new Float32Array(N);

  set(id: EntityId, x: number, y: number, z: number, yaw = 0, sx = 1, sy = 1, sz = 1): void {
    this.px[id] = x; this.py[id] = y; this.pz[id] = z;
    this.prevX[id] = x; this.prevY[id] = y; this.prevZ[id] = z;
    this.yaw[id] = yaw; this.sx[id] = sx; this.sy[id] = sy; this.sz[id] = sz;
  }
  /** 每个 tick 开始时保存上一帧位置。 */
  savePrev(id: EntityId): void {
    this.prevX[id] = this.px[id]!; this.prevY[id] = this.py[id]!; this.prevZ[id] = this.pz[id]!;
  }
  clear(id: EntityId): void {
    this.px[id] = 0; this.py[id] = 0; this.pz[id] = 0;
    this.prevX[id] = 0; this.prevY[id] = 0; this.prevZ[id] = 0;
    this.yaw[id] = 0; this.sx[id] = 0; this.sy[id] = 0; this.sz[id] = 0;
  }
}

/** 速度组件（SoA）。 */
export class VelocityStore {
  readonly vx = new Float32Array(N);
  readonly vy = new Float32Array(N);
  readonly vz = new Float32Array(N);
  clear(id: EntityId): void { this.vx[id] = 0; this.vy[id] = 0; this.vz[id] = 0; }
}

/** 单位身份与状态组件（SoA）。 */
export class UnitStore {
  readonly kind = new Uint8Array(N);        // EntityKind
  readonly team = new Uint8Array(N);        // Team
  readonly state = new Uint8Array(N);       // UnitState
  readonly selected = new Uint8Array(N);
  readonly target = new Int32Array(N);      // 目标实体 id，-1 表示无
  readonly moveX = new Float32Array(N);     // 当前移动目标点
  readonly moveZ = new Float32Array(N);
  readonly hasMove = new Uint8Array(N);
  readonly stuckTimer = new Float32Array(N);
  readonly repathTimer = new Float32Array(N);
  readonly waypoint = new Int32Array(N);    // 当前路径点索引
  readonly pathLen = new Uint8Array(N);
  readonly heroFlag = new Uint8Array(N);
  /** 1=该单位使用流场方向（大部队同目标），0=使用独立 A* 路径。 */
  readonly flowMode = new Uint8Array(N);
  clear(id: EntityId): void {
    this.kind[id] = 0; this.team[id] = 0; this.state[id] = 0; this.selected[id] = 0;
    this.target[id] = -1; this.hasMove[id] = 0; this.heroFlag[id] = 0;
    this.stuckTimer[id] = 0; this.repathTimer[id] = 0; this.waypoint[id] = 0; this.pathLen[id] = 0;
    this.flowMode[id] = 0;
  }
}

/** 生命值组件（SoA）。 */
export class HealthStore {
  readonly hp = new Float32Array(N);
  readonly maxHp = new Float32Array(N);
  readonly armor = new Uint8Array(N);       // ArmorType
  set(id: EntityId, hp: number, armor: number): void {
    this.hp[id] = hp; this.maxHp[id] = hp; this.armor[id] = armor;
  }
  clear(id: EntityId): void { this.hp[id] = 0; this.maxHp[id] = 0; this.armor[id] = 0; }
}

/** 战斗组件（SoA）。 */
export class CombatStore {
  readonly damage = new Float32Array(N);
  readonly range = new Float32Array(N);
  readonly cooldown = new Float32Array(N);     // 攻击间隔
  readonly timer = new Float32Array(N);        // 剩余冷却
  readonly attackType = new Uint8Array(N);
  readonly splash = new Float32Array(N);       // AOE 半径
  readonly slow = new Float32Array(N);         // 减速比例
  readonly projectile = new Uint8Array(N);     // 1=投射物,0=即时命中
  readonly speed = new Float32Array(N);        // 投射物速度
  clear(id: EntityId): void {
    this.damage[id] = 0; this.range[id] = 0; this.cooldown[id] = 0; this.timer[id] = 0;
    this.attackType[id] = 0; this.splash[id] = 0; this.slow[id] = 0;
    this.projectile[id] = 0; this.speed[id] = 0;
  }
}

/** 采集组件（SoA）。 */
export class HarvestStore {
  readonly carrying = new Float32Array(N);
  readonly carryKind = new Uint8Array(N);     // ResourceKind
  readonly resourceId = new Int32Array(N);    // 目标资源实体
  readonly rate = new Float32Array(N);
  readonly timer = new Float32Array(N);
  readonly capacity = new Float32Array(N);
  clear(id: EntityId): void {
    this.carrying[id] = 0; this.resourceId[id] = -1; this.timer[id] = 0;
    this.rate[id] = 0; this.capacity[id] = 0;
  }
}

/** 生产组件：每实体最多一个生产队列（用固定小数组，热路径零分配）。 */
export class ProductionStore {
  readonly queue = new Int32Array(N * 8);
  readonly queueLen = new Uint8Array(N);
  readonly timer = new Float32Array(N);
  readonly rallyX = new Float32Array(N);
  readonly rallyZ = new Float32Array(N);
  clear(id: EntityId): void {
    const base = id * 8;
    for (let i = 0; i < 8; i++) this.queue[base + i] = -1;
    this.queueLen[id] = 0; this.timer[id] = 0;
    this.rallyX[id] = 0; this.rallyZ[id] = 0;
  }
}

/** 建造组件。 */
export class ConstructionStore {
  readonly buildKind = new Uint8Array(N);
  readonly progress = new Float32Array(N);
  readonly buildTime = new Float32Array(N);
  readonly builder = new Int32Array(N);       // 建造者 id
  readonly completed = new Uint8Array(N);
  clear(id: EntityId): void {
    this.buildKind[id] = 0; this.progress[id] = 0; this.buildTime[id] = 0;
    this.builder[id] = -1; this.completed[id] = 0;
  }
}

/** 视野组件。 */
export class VisionStore {
  readonly radius = new Float32Array(N);
  clear(id: EntityId): void { this.radius[id] = 0; }
}

/** 英雄组件（血量/护盾/弹药/技能冷却）。 */
export class HeroStore {
  readonly shield = new Float32Array(N);
  readonly maxShield = new Float32Array(N);
  readonly ammo = new Int16Array(N);
  readonly maxAmmo = new Int16Array(N);
  readonly reloadTimer = new Float32Array(N);
  readonly skillQ = new Float32Array(N);
  readonly skillE = new Float32Array(N);
  readonly respawnTimer = new Float32Array(N);
  clear(id: EntityId): void {
    this.shield[id] = 0; this.maxShield[id] = 0; this.ammo[id] = 0;
    this.maxAmmo[id] = 0; this.reloadTimer[id] = 0;
    this.skillQ[id] = 0; this.skillE[id] = 0; this.respawnTimer[id] = 0;
  }
}

/** 投射物组件。 */
export class ProjectileStore {
  readonly vx = new Float32Array(N);
  readonly vy = new Float32Array(N);
  readonly vz = new Float32Array(N);
  readonly damage = new Float32Array(N);
  readonly owner = new Int32Array(N);
  readonly team = new Uint8Array(N);
  readonly ttl = new Float32Array(N);
  readonly splash = new Float32Array(N);
  readonly slow = new Float32Array(N);
  readonly attackType = new Uint8Array(N);
  clear(id: EntityId): void {
    this.vx[id] = 0; this.vy[id] = 0; this.vz[id] = 0; this.damage[id] = 0;
    this.owner[id] = -1; this.ttl[id] = 0; this.splash[id] = 0;
  }
}

/** 资源节点组件（储量）。 */
export class ResourceStore {
  readonly amount = new Float32Array(N);
  readonly kind = new Uint8Array(N);          // ResourceKind
  clear(id: EntityId): void { this.amount[id] = 0; this.kind[id] = 0; }
}
