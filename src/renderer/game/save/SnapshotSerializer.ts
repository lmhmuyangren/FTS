// 快照序列化：把 World 的 SoA 组件表转成 JSON 快照，并支持往返还原。
import { z } from 'zod';
import type { World } from '../core/World';
import { EntityId } from '../core/Types';
import { Config } from '../core/Config';

export interface EntitySnapshot {
  id: EntityId;
  t: number[]; // transform: px,py,pz,yaw,sx,sy,sz
  u: number[]; // unit: kind,team,state,selected,target,hasMove,moveX,moveZ,heroFlag
  h: number[]; // health: hp,maxHp,armor
  c: number[]; // combat: damage,range,cooldown,timer,attackType,splash,slow,projectile,speed
  r: number[]; // resource: amount,kind
  hrv: number[]; // harvest: carrying,carryKind,resourceId,capacity
  con: number[]; // construction: buildKind,progress,buildTime,builder,completed
  p: number[]; // production: queueLen,timer,rallyX,rallyZ,q0..q7 (12)
  v: number; // vision radius
  hero: number[]; // shield,maxShield,ammo,maxAmmo,reloadTimer,skillQ,skillE (7)
}

export interface GameSnapshot {
  version: 1;
  seed: [number, number, number, number];
  simTime: number;
  tick: number;
  mapId: string;
  playerHQ: EntityId;
  enemyHQ: EntityId;
  resources: { player: number[]; enemy: number[] };
  entities: EntitySnapshot[];
}

/** 读档校验：拒绝损坏/旧版本/字段缺失的 JSON，防止反序列化半途崩溃。 */
const entitySchema = z.object({
  id: z.number().int().nonnegative(),
  t: z.array(z.number()).length(7),
  u: z.array(z.number()).length(9),
  h: z.array(z.number()).length(3),
  c: z.array(z.number()).length(9),
  r: z.array(z.number()).length(2),
  hrv: z.array(z.number()).length(4),
  con: z.array(z.number()).length(5),
  p: z.array(z.number()).length(12),
  v: z.number(),
  hero: z.array(z.number()).length(7),
});
const snapshotSchema = z.object({
  version: z.literal(1),
  seed: z.tuple([z.number(), z.number(), z.number(), z.number()]),
  simTime: z.number().nonnegative(),
  tick: z.number().int().nonnegative(),
  mapId: z.string(),
  playerHQ: z.number().int(),
  enemyHQ: z.number().int(),
  resources: z.object({ player: z.array(z.number()).length(4), enemy: z.array(z.number()).length(4) }),
  entities: z.array(entitySchema),
});

export function parseSnapshot(json: string): GameSnapshot | null {
  try {
    const raw: unknown = JSON.parse(json);
    return snapshotSchema.parse(raw) as GameSnapshot;
  } catch {
    return null;
  }
}

export function serialize(world: World, simTime: number, tick: number): GameSnapshot {
  const entities: EntitySnapshot[] = [];
  const t = world.transform, u = world.unit, h = world.health, c = world.combat;
  const r = world.resource, hv = world.harvest, con = world.construction, v = world.vision, hero = world.hero;
  const prod = world.production;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id)) continue;
    const pbase = id * 8;
    const p: number[] = [
      prod.queueLen[id]!, prod.timer[id]!, prod.rallyX[id]!, prod.rallyZ[id]!,
      prod.queue[pbase]!, prod.queue[pbase + 1]!, prod.queue[pbase + 2]!, prod.queue[pbase + 3]!,
      prod.queue[pbase + 4]!, prod.queue[pbase + 5]!, prod.queue[pbase + 6]!, prod.queue[pbase + 7]!,
    ];
    entities.push({
      id,
      t: [t.px[id]!, t.py[id]!, t.pz[id]!, t.yaw[id]!, t.sx[id]!, t.sy[id]!, t.sz[id]!],
      u: [u.kind[id]!, u.team[id]!, u.state[id]!, u.selected[id]!, u.target[id]!, u.hasMove[id]!, u.moveX[id]!, u.moveZ[id]!, u.heroFlag[id]!],
      h: [h.hp[id]!, h.maxHp[id]!, h.armor[id]!],
      c: [c.damage[id]!, c.range[id]!, c.cooldown[id]!, c.timer[id]!, c.attackType[id]!, c.splash[id]!, c.slow[id]!, c.projectile[id]!, c.speed[id]!],
      r: [r.amount[id]!, r.kind[id]!],
      hrv: [hv.carrying[id]!, hv.carryKind[id]!, hv.resourceId[id]!, hv.capacity[id]!],
      con: [con.buildKind[id]!, con.progress[id]!, con.buildTime[id]!, con.builder[id]!, con.completed[id]!],
      p,
      v: v.radius[id]!,
      hero: [hero.shield[id]!, hero.maxShield[id]!, hero.ammo[id]!, hero.maxAmmo[id]!,
        hero.reloadTimer[id]!, hero.skillQ[id]!, hero.skillE[id]!],
    });
  }
  return {
    version: 1,
    seed: world.rng.getState(),
    simTime, tick,
    mapId: world.mapId,
    playerHQ: world.playerHQ, enemyHQ: world.enemyHQ,
    resources: {
      player: [world.player.crystal, world.player.energy, world.player.supply, world.player.supplyCap],
      enemy: [world.enemy.crystal, world.enemy.energy, world.enemy.supply, world.enemy.supplyCap],
    },
    entities,
  };
}

export function deserialize(world: World, snap: GameSnapshot): void {
  // 保留静态单位/建筑定义与速度缓存（读档后仍要生产/移动）。
  world.clear(false);
  world.rng.setState(snap.seed);
  world.mapId = snap.mapId;
  world.playerHQ = snap.playerHQ; world.enemyHQ = snap.enemyHQ;
  world.player.crystal = snap.resources.player[0]!; world.player.energy = snap.resources.player[1]!;
  world.player.supply = snap.resources.player[2]!; world.player.supplyCap = snap.resources.player[3]!;
  world.enemy.crystal = snap.resources.enemy[0]!; world.enemy.energy = snap.resources.enemy[1]!;
  world.enemy.supply = snap.resources.enemy[2]!; world.enemy.supplyCap = snap.resources.enemy[3]!;
  const t = world.transform, u = world.unit, h = world.health, c = world.combat;
  const r = world.resource, hv = world.harvest, con = world.construction, v = world.vision, hero = world.hero;
  const prod = world.production;
  for (const e of snap.entities) {
    // 还原为原始 id（保证悬空引用、HQ 引用仍然有效）
    const id = world.createEntityWithId(e.id);
    if (id < 0) break;
    t.px[id] = e.t[0]!; t.py[id] = e.t[1]!; t.pz[id] = e.t[2]!; t.yaw[id] = e.t[3]!;
    t.sx[id] = e.t[4]!; t.sy[id] = e.t[5]!; t.sz[id] = e.t[6]!;
    t.prevX[id] = t.px[id]!; t.prevY[id] = t.py[id]!; t.prevZ[id] = t.pz[id]!;
    u.kind[id] = e.u[0]!; u.team[id] = e.u[1]!; u.state[id] = e.u[2]!; u.selected[id] = e.u[3]!;
    u.target[id] = e.u[4]!; u.hasMove[id] = e.u[5]!; u.moveX[id] = e.u[6]!; u.moveZ[id] = e.u[7]!;
    u.heroFlag[id] = e.u[8]!;
    h.hp[id] = e.h[0]!; h.maxHp[id] = e.h[1]!; h.armor[id] = e.h[2]!;
    c.damage[id] = e.c[0]!; c.range[id] = e.c[1]!; c.cooldown[id] = e.c[2]!; c.timer[id] = e.c[3]!;
    c.attackType[id] = e.c[4]!; c.splash[id] = e.c[5]!; c.slow[id] = e.c[6]!; c.projectile[id] = e.c[7]!; c.speed[id] = e.c[8]!;
    r.amount[id] = e.r[0]!; r.kind[id] = e.r[1]!;
    hv.carrying[id] = e.hrv[0]!; hv.carryKind[id] = e.hrv[1]!; hv.resourceId[id] = e.hrv[2]!; hv.capacity[id] = e.hrv[3]!;
    con.buildKind[id] = e.con[0]!; con.progress[id] = e.con[1]!; con.buildTime[id] = e.con[2]!;
    con.builder[id] = e.con[3]!; con.completed[id] = e.con[4]!;
    const pbase = id * 8;
    prod.queueLen[id] = e.p[0]!; prod.timer[id] = e.p[1]!; prod.rallyX[id] = e.p[2]!; prod.rallyZ[id] = e.p[3]!;
    for (let i = 0; i < 8; i++) prod.queue[pbase + i] = e.p[4 + i]!;
    v.radius[id] = e.v;
    hero.shield[id] = e.hero[0]!; hero.maxShield[id] = e.hero[1]!; hero.ammo[id] = e.hero[2]!; hero.maxAmmo[id] = e.hero[3]!;
    hero.reloadTimer[id] = e.hero[4]!; hero.skillQ[id] = e.hero[5]!; hero.skillE[id] = e.hero[6]!;
  }
}
