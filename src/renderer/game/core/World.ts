// 世界：聚合所有 ECS 存储、事件总线、RNG、资源状态与数据定义。
import { Config } from './Config';
import { EntityId, Team, EntityKind, ResourceKind } from './Types';
import {
  EntityStore, TransformStore, VelocityStore, UnitStore, HealthStore, CombatStore,
  HarvestStore, ProductionStore, ConstructionStore, VisionStore, HeroStore,
  ProjectileStore, ResourceStore,
} from './ECS';
import { Rng } from './Rng';
import { EventBus } from './EventBus';
import { UnitDef, BuildingDef, WeaponDef } from '../data/DataTypes';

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
  mapId = 'arena01';
  mapName = '竞技场 01';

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

  clear(): void {
    this.entities.clear();
    this.unitDefs = []; this.buildingDefs = []; this.weaponDefs.clear();
    this.playerHQ = -1; this.enemyHQ = -1; this.gameOver = false; this.winner = null;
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

export function spawnEntity(world: World, opt: SpawnOptions): EntityId {
  const id = world.createEntity();
  if (id < 0) return -1;
  const { transform, unit, health, combat, vision, hero } = world;
  transform.set(id, opt.x, 0, opt.z, opt.yaw ?? 0, opt.def.size.x, opt.def.size.y, opt.def.size.z);
  unit.kind[id] = opt.kind; unit.team[id] = opt.team; unit.state[id] = 0;
  unit.target[id] = -1;
  health.set(id, opt.def.hp, opt.def.armorType);
  combat.damage[id] = opt.def.damage;
  combat.range[id] = opt.def.range;
  combat.cooldown[id] = opt.def.cooldown;
  combat.attackType[id] = opt.def.attackType;
  combat.splash[id] = opt.def.splash;
  combat.slow[id] = opt.def.slow;
  combat.projectile[id] = opt.def.projectile ? 1 : 0;
  combat.speed[id] = opt.def.projectileSpeed ?? 0;
  vision.radius[id] = opt.def.vision;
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
