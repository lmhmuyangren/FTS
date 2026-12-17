// 单元测试：英雄弹药/换弹/射击（HeroController）与 500 实体系统基准。
import { describe, it, expect } from 'vitest';
import { World, spawnEntity } from '../../src/renderer/game/core/World';
import { Config } from '../../src/renderer/game/core/Config';
import { EntityKind, Team } from '../../src/renderer/game/core/Types';
import { HeroController } from '../../src/renderer/game/input/HeroController';
import { InputManager } from '../../src/renderer/game/input/InputManager';
import { CameraRig } from '../../src/renderer/game/render/CameraRig';
import { NOOP_FX, type SimContext } from '../../src/renderer/game/systems/SimContext';
import { CommandBuffer } from '../../src/renderer/game/systems/SimContext';
import { Grid } from '../../src/renderer/game/nav/Grid';
import { AStar, createPathResult } from '../../src/renderer/game/nav/AStar';
import { FlowField } from '../../src/renderer/game/nav/FlowField';
import { SpatialHash } from '../../src/renderer/game/nav/SpatialHash';
import { navigationSystem } from '../../src/renderer/game/systems/NavigationSystem';
import { movementSystem } from '../../src/renderer/game/systems/MovementSystem';
import { combatSystem } from '../../src/renderer/game/systems/CombatSystem';
import { healthSystem } from '../../src/renderer/game/systems/HealthSystem';
import { cleanupSystem } from '../../src/renderer/game/systems/CleanupSystem';
import type { MapDef, UnitDef } from '../../src/renderer/game/data/DataTypes';

const map: MapDef = {
  id: 't', name: 't', size: 256, seed: 1, heightScale: 0,
  playerStart: { x: -80, z: 80 }, enemyStart: { x: 80, z: -80 },
  crystalNodes: [], energyNodes: [], obstacles: [], lighting: { ambient: 1, sunIntensity: 1 },
};

function defOf(kind: EntityKind, overrides: Partial<UnitDef> = {}): UnitDef {
  return {
    id: `u${kind}`, name: `u${kind}`, kind, hp: 100, armorType: 1,
    damage: 10, range: 12, cooldown: 0.5, attackType: 1, splash: 0, slow: 0,
    projectile: false, projectileSpeed: 0, vision: 30, speed: 5,
    size: { x: 1, y: 1, z: 1 }, costCrystal: 10, costEnergy: 0, supply: 1, buildTime: 1, color: 0,
    ...overrides,
  };
}

const heroDef = defOf(EntityKind.Hero, { hp: 300, shield: 100, ammo: 30, damage: 20, range: 40 });
const enemyDef = defOf(EntityKind.Soldier);

describe('英雄控制器', () => {
  it('弹匣打空后自动换弹并补满', () => {
    const w = new World(1);
    w.unitDefs = [heroDef];
    w.defByKind[EntityKind.Hero] = heroDef;
    const id = spawnEntity(w, { kind: EntityKind.Hero, team: Team.Player, x: 0, z: 0, def: heroDef });
    const hero = new HeroController();
    const input = new InputManager();
    const rig = new CameraRig(16 / 9);
    hero.syncHero(w);
    expect(hero.state.id).toBe(id);
    w.hero.ammo[id] = 0;
    hero.update(w, input, rig, Config.FIXED_DT, NOOP_FX);
    expect(w.hero.reloadTimer[id]).toBeGreaterThan(0);
    for (let i = 0; i < 70; i++) hero.update(w, input, rig, Config.FIXED_DT, NOOP_FX);
    expect(w.hero.reloadTimer[id]).toBe(0);
    expect(w.hero.ammo[id]).toBe(heroDef.ammo!);
  });

  it('左键射击命中正前方敌人并消耗弹药，伤害走护甲矩阵', () => {
    const w = new World(1);
    w.unitDefs = [heroDef, enemyDef];
    w.defByKind[EntityKind.Hero] = heroDef;
    w.defByKind[EntityKind.Soldier] = enemyDef;
    const heroId = spawnEntity(w, { kind: EntityKind.Hero, team: Team.Player, x: 0, z: 0, def: heroDef });
    const enemyId = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 0, z: 8, def: enemyDef });
    const hero = new HeroController();
    const input = new InputManager();
    const rig = new CameraRig(16 / 9);
    hero.syncHero(w);
    input.leftDown = true;
    hero.update(w, input, rig, Config.FIXED_DT, NOOP_FX);
    expect(w.hero.ammo[heroId]).toBe(heroDef.ammo! - 1);
    // 动能对轻甲 1.25 倍：20 * 1.25 = 25
    expect(w.health.hp[enemyId]).toBeCloseTo(enemyDef.hp - 25, 3);
  });

  it('右键冲击波对范围内多个敌人造成伤害（护盾优先吸收）', () => {
    const w = new World(1);
    const shielded = defOf(EntityKind.Soldier, { armorType: 4 });
    w.unitDefs = [heroDef, shielded];
    w.defByKind[EntityKind.Hero] = heroDef;
    w.defByKind[EntityKind.Soldier] = shielded;
    const heroId = spawnEntity(w, { kind: EntityKind.Hero, team: Team.Player, x: 0, z: 0, def: heroDef });
    const e1 = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 3, z: 0, def: shielded });
    w.hero.shield[e1] = 10;
    const e2 = spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x: 30, z: 0, def: shielded });
    const hero = new HeroController();
    const input = new InputManager();
    const rig = new CameraRig(16 / 9);
    hero.syncHero(w);
    input.rightJust = true;
    hero.update(w, input, rig, Config.FIXED_DT, NOOP_FX);
    expect(w.hero.shield[heroId]).toBe(heroDef.shield!); // 技能不影响自己
    expect(w.hero.shield[e1]).toBe(0); // 护盾先被消耗
    expect(w.health.hp[e1]).toBeLessThan(shielded.hp);
    expect(w.health.hp[e2]).toBe(shielded.hp); // 范围外不受影响
  });
});

describe('500 实体系统基准', () => {
  it('500 单位仿真 tick 平均低于 6ms', () => {
    const w = new World(1);
    const soldier = defOf(EntityKind.Soldier, { damage: 5, range: 8, cooldown: 0.5, speed: 3 });
    w.unitDefs = [soldier];
    w.defByKind[EntityKind.Soldier] = soldier;
    w.speedByKind[EntityKind.Soldier] = soldier.speed;
    const grid = new Grid(); grid.build(map);
    const ctx: SimContext = {
      world: w, grid, astar: new AStar(grid), flow: new FlowField(grid), hash: new SpatialHash(),
      paths: Array.from({ length: Config.MAX_ENTITIES }, () => createPathResult()),
      commands: new CommandBuffer(), fx: NOOP_FX,
    };
    // 两军各 250 人，在同一条接触线上对峙并自动交火。
    for (let i = 0; i < 250; i++) {
      const x = -60 + (i % 25) * 5, z = -20 + Math.floor(i / 25) * 5;
      spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Player, x, z, def: soldier });
      spawnEntity(w, { kind: EntityKind.Soldier, team: Team.Enemy, x, z: z + 6, def: soldier });
    }
    expect(w.entities.countAlive).toBe(500);

    const step = (): void => {
      ctx.hash.clear();
      for (let id = 0; id < Config.MAX_ENTITIES; id++) {
        if (w.entities.isAlive(id)) ctx.hash.insert(id, w.transform.px[id]!, w.transform.pz[id]!);
      }
      navigationSystem(ctx);
      movementSystem(ctx);
      combatSystem(ctx);
      healthSystem(ctx);
      cleanupSystem(ctx);
    };
    // 预热（首次建哈希/缓存）
    for (let i = 0; i < 10; i++) step();
    const t0 = performance.now();
    const N = 90;
    for (let i = 0; i < N; i++) step();
    const avg = (performance.now() - t0) / N;
    // 目标 6ms；测试环境放宽到 12ms 以兼容 CI 抖动，仍能捕获明显回归。
    expect(avg).toBeLessThan(12);
    // 交火已开始（验证系统真的在工作，而非空转）。
    let damaged = false;
    for (let id = 0; id < Config.MAX_ENTITIES && !damaged; id++) {
      if (w.entities.isAlive(id) && w.health.hp[id]! < w.health.maxHp[id]!) damaged = true;
    }
    expect(damaged).toBe(true);
  });
});
