// 世界：聚合所有 ECS 存储、事件总线、RNG、资源状态与数据定义。
import { Config } from './Config';
import { EntityId, Team, EntityKind, ResourceKind, UnitState } from './Types';
import {
  EntityStore, TransformStore, VelocityStore, UnitStore, HealthStore, CombatStore,
  HarvestStore, ProductionStore, ConstructionStore, VisionStore, HeroStore,
  ProjectileStore, ResourceStore,
} from './ECS';
import { Rng } from './Rng';
import { EventBus } from './EventBus';
import { UnitDef, BuildingDef, WeaponDef, FactionDef } from '../data/DataTypes';

export interface Resources {
  crystal: number;
  energy: number;
  supply: number;
  supplyCap: number;
}

export class World {
  readonly entities = new EntityStore();
  readonly transform = new TransformStore();
  readonly velocity = new VelocityStore();
  readonly unit = new UnitStore();
  readonly health = new HealthStore();
  readonly combat = new CombatStore();
  readonly harvest = new HarvestStore();
  readonly production = new ProductionStore();
  readonly construction = new ConstructionStore();
  readonly vision = new VisionStore();
  readonly hero = new HeroStore();
  readonly projectile = new ProjectileStore();
  readonly resource = new ResourceStore();

  readonly events = new EventBus();
  readonly rng: Rng;

  // 数据定义（按 kind 数值索引）
  unitDefs: UnitDef[] = [];
  buildingDefs: BuildingDef[] = [];
  weaponDefs = new Map<string, WeaponDef>();
  /** 阵营定义（data/factions.json）：玩家所选阵营决定建筑识别色（联盟蓝 / 部落红）。 */
  factionDefs: FactionDef[] = [];
  /** 玩家阵营 ID（alliance / horde）。 */
  playerFaction = 'alliance';
  /** 按 EntityKind 缓存定义（数值索引），避免生产/建造等系统每 tick 线性查找。 */
  readonly defByKind: (UnitDef | null)[] = new Array(256).fill(null);
  /** 按 EntityKind 预计算的移动速度（避免每个单位每 tick 线性查找定义）。 */
  readonly speedByKind = new Float32Array(256);
  /** 按 EntityKind 预计算的显示颜色（避免渲染时 find()）。 */
  readonly colorByKind = new Uint32Array(256);
  mapId = 'arena01';
  mapName = '竞技场 01';
  /** 玩家处于英雄射击模式时禁止 CombatSystem 对英雄自动开火（避免双重射击）。 */
  heroControlled = false;

  readonly player: Resources = {
    crystal: Config.START_CRYSTAL, energy: Config.START_ENERGY,
    supply: 0, supplyCap: Config.SUPPLY_CAP,
  };
  readonly enemy: Resources = {
    crystal: Config.START_CRYSTAL, energy: Config.START_ENERGY,
    supply: 0, supplyCap: Config.SUPPLY_CAP,
  };

  // 玩家主基地 / 敌方主基地
  playerHQ: EntityId = -1;
  enemyHQ: EntityId = -1;
  gameOver = false;
  winner: Team | null = null;

  constructor(seed = 12345) { this.rng = new Rng(seed); }

  /** 创建一个实体（返回 id，失败 -1）。 */
  createEntity(): EntityId { return this.entities.create(); }

  /** 用指定 id 创建实体（存档还原用）。 */
  createEntityWithId(id: EntityId): EntityId { return this.entities.createWithId(id); }

  /** 销毁实体并清理所有组件槽位。 */
  destroyEntity(id: EntityId): void {
    if (!this.entities.isAlive(id)) return;
    // 未完工工地被摧毁：释放建造者，避免工人永久停在 Constructing。
    if (this.construction.completed[id] === 0) {
      const builder = this.construction.builder[id]!;
      if (builder >= 0 && this.entities.isAlive(builder)) this.unit.state[builder] = UnitState.Idle;
    }
    // 生产建筑被摧毁：返还未完成队列的已付费用（入队即扣费，避免资源凭空消失）。
    const queued = this.production.queueLen[id]!;
    if (queued > 0) {
      const team = this.unit.team[id]! as Team;
      const res = this.resourcesOf(team);
      for (let i = 0; i < queued; i++) {
        const qdef = this.defByKind[this.production.queue[id * 8 + i]!] ?? null;
        if (!qdef) continue;
        res.crystal += qdef.costCrystal;
        res.energy += qdef.costEnergy;
      }
      this.emitResources(team);
    }
    this.unit.target[id] = -1;
    this.transform.clear(id); this.velocity.clear(id); this.unit.clear(id);
    this.health.clear(id); this.combat.clear(id); this.harvest.clear(id);
    this.production.clear(id); this.construction.clear(id); this.vision.clear(id);
    this.hero.clear(id); this.projectile.clear(id); this.resource.clear(id);
    this.entities.destroy(id);
  }

  resourcesOf(team: Team): Resources { return team === Team.Player ? this.player : this.enemy; }

  emitResources(team: Team): void {
    if (team !== Team.Player) return;
    this.events.emit('resource:changed', {
      crystal: this.player.crystal, energy: this.player.energy, supply: this.player.supply,
    });
  }

  /**
   * 清空世界。clearDefinitions=false 用于读档：保留静态 JSON 定义与派生缓存，
   * 只重置实体与运行时状态。
   */
  clear(clearDefinitions = true): void {
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      this.transform.clear(id); this.velocity.clear(id); this.unit.clear(id);
      this.health.clear(id); this.combat.clear(id); this.harvest.clear(id);
      this.production.clear(id); this.construction.clear(id); this.vision.clear(id);
      this.hero.clear(id); this.projectile.clear(id); this.resource.clear(id);
    }
    this.entities.clear();
    if (clearDefinitions) {
      this.unitDefs = []; this.buildingDefs = []; this.weaponDefs.clear();
      this.defByKind.fill(null);
      this.speedByKind.fill(0);
      this.colorByKind.fill(0);
    }
    this.playerHQ = -1; this.enemyHQ = -1; this.gameOver = false; this.winner = null;
    this.heroControlled = false;
    this.player.crystal = Config.START_CRYSTAL; this.player.energy = Config.START_ENERGY;
    this.player.supply = 0; this.player.supplyCap = Config.SUPPLY_CAP;
    this.enemy.crystal = Config.START_CRYSTAL; this.enemy.energy = Config.START_ENERGY;
    this.enemy.supply = 0; this.enemy.supplyCap = Config.SUPPLY_CAP;
  }
}

// 便捷工厂：按定义初始化一个单位/建筑实体的全部组件。
export interface SpawnOptions {
  kind: EntityKind;
  team: Team;
  x: number;
  z: number;
  yaw?: number;
  def: UnitDef | BuildingDef;
}

/** 按定义写入战斗/视野组件（初始生成与玩家建造共用，保证新建造的防御工事也有火力）。 */
export function applyDefToEntity(world: World, id: EntityId, def: UnitDef | BuildingDef): void {
  const { combat, vision } = world;
  combat.damage[id] = def.damage;
  combat.range[id] = def.range;
  combat.cooldown[id] = def.cooldown;
  combat.attackType[id] = def.attackType;
  combat.splash[id] = def.splash;
  combat.slow[id] = def.slow;
  combat.projectile[id] = def.projectile ? 1 : 0;
  combat.speed[id] = def.projectileSpeed ?? 0;
  vision.radius[id] = def.vision;
}

export function spawnEntity(world: World, opt: SpawnOptions): EntityId {
  const id = world.createEntity();
  if (id < 0) return -1;
  const { transform, unit, health, hero } = world;
  transform.set(id, opt.x, 0, opt.z, opt.yaw ?? 0, opt.def.size.x, opt.def.size.y, opt.def.size.z);
  unit.kind[id] = opt.kind; unit.team[id] = opt.team; unit.state[id] = 0;
  unit.target[id] = -1;
  health.set(id, opt.def.hp, opt.def.armorType);
  applyDefToEntity(world, id, opt.def);
  if (opt.kind === EntityKind.Hero) {
    unit.heroFlag[id] = 1;
    hero.maxShield[id] = opt.def.shield ?? 0; hero.shield[id] = opt.def.shield ?? 0;
    hero.maxAmmo[id] = opt.def.ammo ?? 0; hero.ammo[id] = opt.def.ammo ?? 0;
  }
  return id;
}

export function spawnResource(world: World, kind: ResourceKind, x: number, z: number, amount: number): EntityId {
  const id = world.createEntity();
  if (id < 0) return -1;
  world.transform.set(id, x, 0, z, 0, 1.5, 1.5, 1.5);
  world.unit.kind[id] = kind === ResourceKind.Crystal ? EntityKind.Crystal : EntityKind.EnergyNode;
  world.unit.team[id] = Team.Neutral;
  world.resource.kind[id] = kind;
  world.resource.amount[id] = amount;
  world.health.set(id, 1, 0);
  return id;
}
