// 数据加载与校验：从 JSON 加载到 World，并用 zod 做 schema 校验。
import { z } from 'zod';
import type { World } from '../core/World';
import { EntityKind, Team, ResourceKind } from '../core/Types';
import { spawnEntity, spawnResource } from '../core/World';
import { UnitDef, BuildingDef, MapDef, WeaponDef } from './DataTypes';

import unitsJson from './units.json';
import buildingsJson from './buildings.json';
import weaponsJson from './weapons.json';
import factionsJson from './factions.json';
import arena01 from './maps/arena01.json';
import arena02 from './maps/arena02.json';

/** 可选地图注册表（键为 mapId，GameMenu 的选择项与存档的 mapId 对应）。 */
const MAPS: Record<string, unknown> = { arena01, arena02 };
export const MAP_IDS: readonly string[] = Object.keys(MAPS);
export const DEFAULT_MAP_ID = 'arena01';

const sizeSchema = z.object({ x: z.number(), y: z.number(), z: z.number() });
const defSchema = z.object({
  id: z.string(), name: z.string(), kind: z.number().int(),
  hp: z.number().positive(), armorType: z.number().int(),
  damage: z.number().nonnegative(), range: z.number().nonnegative(),
  cooldown: z.number().positive(), attackType: z.number().int(),
  splash: z.number().nonnegative(), slow: z.number().nonnegative(),
  projectile: z.boolean(), projectileSpeed: z.number().nonnegative(),
  vision: z.number().positive(), speed: z.number().nonnegative(),
  size: sizeSchema, costCrystal: z.number().nonnegative(),
  costEnergy: z.number().nonnegative(), supply: z.number().nonnegative(),
  buildTime: z.number().nonnegative(),
  shield: z.number().optional(), ammo: z.number().optional(), heal: z.number().optional(),
  incomeCrystal: z.number().optional(), incomeEnergy: z.number().optional(), color: z.number(),
});
const mapSchema = z.object({
  id: z.string(), name: z.string(), size: z.number().int(), seed: z.number().int(),
  heightScale: z.number(),
  playerStart: z.object({ x: z.number(), z: z.number() }),
  enemyStart: z.object({ x: z.number(), z: z.number() }),
  crystalNodes: z.array(z.object({ x: z.number(), z: z.number(), amount: z.number() })),
  energyNodes: z.array(z.object({ x: z.number(), z: z.number(), amount: z.number() })),
  obstacles: z.array(z.object({ x: z.number(), z: z.number(), radius: z.number() })),
  lighting: z.object({ ambient: z.number(), sunIntensity: z.number() }),
});

const weaponSchema = z.object({
  id: z.string(), damage: z.number().nonnegative(), range: z.number().nonnegative(),
  fireRate: z.number().positive(), ammo: z.number().int().positive(),
  reloadTime: z.number().positive(), attackType: z.number().int(),
  spread: z.number().nonnegative(), projectile: z.boolean(),
  projectileSpeed: z.number().nonnegative(),
});
const factionSchema = z.object({
  id: z.string(), name: z.string(), color: z.number().int().nonnegative(), description: z.string(),
});

export function loadData(world: World, mapId: string = DEFAULT_MAP_ID): MapDef {
  const units = z.array(defSchema).parse(unitsJson) as UnitDef[];
  const buildings = z.array(defSchema).parse(buildingsJson) as BuildingDef[];
  const weapons = z.array(weaponSchema).parse(weaponsJson);
  const factions = z.array(factionSchema).parse(factionsJson);
  const map = mapSchema.parse(MAPS[mapId] ?? MAPS[DEFAULT_MAP_ID]) as MapDef;
  world.unitDefs = units;
  world.buildingDefs = buildings;
  world.factionDefs = factions;
  world.weaponDefs.clear();
  world.defByKind.fill(null);
  for (const d of units) world.defByKind[d.kind] = d;
  for (const d of buildings) world.defByKind[d.kind] = d;
  for (const w of weapons) world.weaponDefs.set(w.id, w as WeaponDef);
  // 预计算速度索引，MovementSystem 不再对每个单位 find()。
  world.speedByKind.fill(0);
  world.colorByKind.fill(0);
  for (const d of units) { world.speedByKind[d.kind] = d.speed; world.colorByKind[d.kind] = d.color; }
  for (const d of buildings) { world.speedByKind[d.kind] = d.speed; world.colorByKind[d.kind] = d.color; }
  world.mapId = map.id;
  world.mapName = map.name;
  world.rng.seed(map.seed);
  return map;
}

/** 按 EntityKind 找到对应定义（优先查预计算缓存，热路径零 find）。 */
export function defForKind(world: World, kind: EntityKind): UnitDef | undefined {
  const cached = world.defByKind[kind];
  if (cached) return cached;
  const found = world.unitDefs.find((d) => d.kind === kind) ?? world.buildingDefs.find((d) => d.kind === kind);
  world.defByKind[kind] = found ?? null;
  return found;
}

/** 在世界里生成初始实体（基地、英雄、资源点、障碍）。返回地图定义。 */
export function setupInitialEntities(world: World, map: MapDef): void {
  const hqDef = world.buildingDefs.find((d) => d.kind === EntityKind.HQ)!;
  const heroDef = world.unitDefs.find((d) => d.kind === EntityKind.Hero)!;

  // 双方主基地
  world.playerHQ = spawnEntity(world, {
    kind: EntityKind.HQ, team: Team.Player, x: map.playerStart.x, z: map.playerStart.z, def: hqDef,
  });
  world.enemyHQ = spawnEntity(world, {
    kind: EntityKind.HQ, team: Team.Enemy, x: map.enemyStart.x, z: map.enemyStart.z, def: hqDef,
  });

  // 双方英雄
  spawnEntity(world, {
    kind: EntityKind.Hero, team: Team.Player, x: map.playerStart.x + 6, z: map.playerStart.z + 6, def: heroDef,
  });
  spawnEntity(world, {
    kind: EntityKind.Hero, team: Team.Enemy, x: map.enemyStart.x + 6, z: map.enemyStart.z + 6, def: heroDef,
  });

  // 初始工人（玩家 5 个）
  const workerDef = world.unitDefs.find((d) => d.kind === EntityKind.Worker)!;
  for (let i = 0; i < 5; i++) {
    spawnEntity(world, {
      kind: EntityKind.Worker, team: Team.Player,
      x: map.playerStart.x + (i - 2) * 2.5, z: map.playerStart.z + 8, def: workerDef,
    });
    world.player.supply += workerDef.supply;
  }
  for (let i = 0; i < 5; i++) {
    spawnEntity(world, {
      kind: EntityKind.Worker, team: Team.Enemy,
      x: map.enemyStart.x + (i - 2) * 2.5, z: map.enemyStart.z + 8, def: workerDef,
    });
    world.enemy.supply += workerDef.supply;
  }

  // 资源节点
  for (const n of map.crystalNodes) spawnResource(world, ResourceKind.Crystal, n.x, n.z, n.amount);
  for (const n of map.energyNodes) spawnResource(world, ResourceKind.Energy, n.x, n.z, n.amount);
}
