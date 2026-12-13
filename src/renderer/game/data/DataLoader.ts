// 数据加载与校验：从 JSON 加载到 World，并用 zod 做 schema 校验。
import { z } from 'zod';
import type { World } from '../core/World';
import { EntityKind, Team, ResourceKind } from '../core/Types';
import { spawnEntity, spawnResource } from '../core/World';
import { UnitDef, BuildingDef, MapDef } from './DataTypes';

import unitsJson from './units.json';
import buildingsJson from './buildings.json';
import weaponsJson from './weapons.json';
import mapsJson from './maps/arena01.json';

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
  shield: z.number().optional(), ammo: z.number().optional(), color: z.number(),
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

export function loadData(world: World): MapDef {
  const units = z.array(defSchema).parse(unitsJson) as UnitDef[];
  const buildings = z.array(defSchema).parse(buildingsJson) as BuildingDef[];
  const map = mapSchema.parse(mapsJson) as MapDef;
  world.unitDefs = units;
  world.buildingDefs = buildings;
  for (const w of weaponsJson) world.weaponDefs.set(w.id, w);
  world.mapId = map.id;
  world.mapName = map.name;
  world.rng.seed(map.seed);
  return map;
}

/** 按 EntityKind 找到对应定义。 */
export function defForKind(world: World, kind: EntityKind): UnitDef | undefined {
  return world.unitDefs.find((d) => d.kind === kind) ?? world.buildingDefs.find((d) => d.kind === kind);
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
