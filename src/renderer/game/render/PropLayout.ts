// 确定性道具布局：把地图里「不可见障碍」变成真实可见的掩体与战场杂物。
// 纯函数 + 固定种子 LCG，保证模拟端（掩体点）与渲染端（模型位置）永远一致，
// 重开对局/存档回放不会产生漂移，也不占用 ECS 实体槽。
//
// 写实约束：一个 8 米半径的障碍不再用单个模型放大到 14 米（那会把 0.6 米高的
// 路障拉成 5 米高的巨墙），而是用 3–4 个 2.4–3.6 米的道具沿障碍边缘成组摆放，
// 既保留可辨识的掩体轮廓，又保持真实比例。
import type { MapDef } from '../data/DataTypes';

/** 已转换为 GLB 的 Poly Haven CC0 道具（见 assets/models/props/manifest.json）。 */
export const PROP_IDS = [
  'concrete_road_barrier',
  'concrete_road_barrier_02',
  'old_military_crate',
  'wooden_military_crate',
  'ammo_box',
  'medical_box',
  'Barrel_01',
  'metal_jerrycan_green',
  'portable_generator',
  'boulder_01',
  'rock_07',
  'rock_09',
  // Defilade 补充集 / 旧版烘焙道具（6 个 prop_Prop_*.glb）+ 管线箱体 SM_SupplyCrate
  'supply_crate',
  'prop_Prop_AmmoBox',
  'prop_Prop_WoodCrate',
  'prop_Prop_TankTrap',
  'prop_Prop_Sandbag_0_0',
  'prop_Prop_Sandbag_0_1',
  'prop_Prop_Sandbag_1_0',
] as const;

export type PropId = (typeof PROP_IDS)[number];

/** 运行时模型路径：Poly Haven 与 supply_crate 在 props/ 子目录，旧版 prop_Prop_* 在 models 根目录。 */
export function propModelPath(id: PropId | string): string {
  return id.startsWith('prop_Prop_') ? `assets/models/${id}.glb` : `assets/models/props/${id}.glb`;
}

export interface PropPlacement {
  model: PropId;
  x: number;
  z: number;
  /** 朝向（弧度），与 Three.js Y 轴旋转一致。 */
  yaw: number;
  /** 目标占地直径（世界单位）；渲染时按模型包围盒等比缩放。 */
  diameter: number;
  /** 是否属于障碍掩体组（仅用于统计/调试，不直接参与寻路）。 */
  cover: boolean;
}

export interface CoverZone {
  x: number;
  z: number;
  /** 掩体碰撞半径，贴附点放在其外沿。 */
  radius: number;
}

export interface PropLayout {
  /** 可见模型（掩体组 + 装饰杂物）。 */
  props: PropPlacement[];
  /** 与地图障碍一一对应的逻辑掩体区。 */
  covers: CoverZone[];
}

interface ClusterSpec {
  models: readonly PropId[];
  /** 每个障碍摆几件。 */
  count: number;
  /** 单件目标直径（米），保持真实比例。 */
  diameter: number;
}

/** 6 类障碍轮换使用不同掩体组合，避免整张图重复同一个模型。 */
const COVER_CLUSTERS: readonly ClusterSpec[] = [
  { models: ['concrete_road_barrier', 'concrete_road_barrier_02', 'concrete_road_barrier'], count: 3, diameter: 3.6 },
  { models: ['rock_07', 'rock_09', 'rock_07'], count: 3, diameter: 3.2 },
  { models: ['concrete_road_barrier_02', 'concrete_road_barrier', 'concrete_road_barrier_02'], count: 3, diameter: 3.4 },
  { models: ['wooden_military_crate', 'old_military_crate', 'wooden_military_crate'], count: 3, diameter: 2.8 },
  { models: ['rock_09', 'rock_07', 'rock_09'], count: 2, diameter: 2.9 },
  { models: ['metal_jerrycan_green', 'Barrel_01', 'metal_jerrycan_green'], count: 2, diameter: 2.5 },
  { models: ['prop_Prop_TankTrap', 'prop_Prop_Sandbag_0_0', 'prop_Prop_TankTrap'], count: 3, diameter: 2.6 },
  { models: ['prop_Prop_Sandbag_0_0', 'prop_Prop_Sandbag_0_1', 'prop_Prop_Sandbag_1_0'], count: 4, diameter: 2.2 },
];

/** 装饰物大类与小类；小件（弹箱/油桶）保持在真实尺度附近。 */
const DECOR_MODELS: readonly PropId[] = [
  'old_military_crate', 'wooden_military_crate', 'ammo_box', 'medical_box',
  'Barrel_01', 'metal_jerrycan_green', 'portable_generator', 'rock_07', 'rock_09',
  'supply_crate', 'prop_Prop_AmmoBox', 'prop_Prop_WoodCrate',
  'prop_Prop_Sandbag_0_0', 'prop_Prop_Sandbag_0_1', 'prop_Prop_Sandbag_1_0',
];

const SMALL_PROPS: ReadonlySet<PropId> = new Set([
  'ammo_box', 'medical_box', 'metal_jerrycan_green', 'rock_07', 'rock_09',
  'supply_crate', 'prop_Prop_AmmoBox', 'prop_Prop_WoodCrate',
  'prop_Prop_Sandbag_0_0', 'prop_Prop_Sandbag_0_1', 'prop_Prop_Sandbag_1_0',
]);

/** 32 位整数混合（确定性哈希），用于障碍物的稳定朝向。 */
function hash32(x: number, z: number, seed: number): number {
  let h = (Math.imul(x | 0, 0x27d4eb2d) ^ Math.imul(z | 0, 0x165667b1) ^ (seed | 0)) >>> 0;
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b) >>> 0;
  h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35) >>> 0;
  return (h ^ (h >>> 16)) >>> 0;
}

/** 线性同余伪随机（确定性，不使用 Math.random）。 */
function lcg(state: number): { next: () => number } {
  let s = state >>> 0;
  return {
    next: () => {
      s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
      return s / 4294967296;
    },
  };
}

/** 与已有实体/障碍物保持距离，避免道具压在基地、矿点或导航障碍上。 */
function tooClose(
  x: number, z: number, map: MapDef, placed: readonly PropPlacement[], margin: number,
): boolean {
  const starts = [map.playerStart, map.enemyStart];
  for (const s of starts) {
    if ((x - s.x) ** 2 + (z - s.z) ** 2 < 18 ** 2) return true;
  }
  for (const list of [map.crystalNodes, map.energyNodes]) {
    for (const n of list) {
      if ((x - n.x) ** 2 + (z - n.z) ** 2 < 11 ** 2) return true;
    }
  }
  for (const o of map.obstacles) {
    if ((x - o.x) ** 2 + (z - o.z) ** 2 < (o.radius + margin) ** 2) return true;
  }
  for (const p of placed) {
    const minDist = margin + p.diameter * 0.5;
    if ((x - p.x) ** 2 + (z - p.z) ** 2 < minDist ** 2) return true;
  }
  return false;
}

/**
 * 构建整张地图的道具布局。covers 与 map.obstacles 一一对应；
 * 掩体组与装饰物都只是渲染数据，不参与阻挡/寻路，因此不会破坏既有确定性仿真。
 */
export function buildPropLayout(map: MapDef, decorCount = 22): PropLayout {
  const props: PropPlacement[] = [];
  const covers: CoverZone[] = [];

  for (let i = 0; i < map.obstacles.length; i++) {
    const o = map.obstacles[i]!;
    const spec = COVER_CLUSTERS[i % COVER_CLUSTERS.length]!;
    const h = hash32(Math.round(o.x * 10), Math.round(o.z * 10), map.seed);
    const baseYaw = (h % 6283) / 1000;
    const count = o.radius >= 7 ? Math.max(spec.count, 4) : spec.count;
    // 环绕半径略小于障碍碰撞半径，模型外沿落在 ~0.75R，单位在碰撞圆外贴掩体。
    const ring = Math.max(1.8, o.radius * 0.52);
    for (let k = 0; k < count; k++) {
      const angle = baseYaw + (k / count) * Math.PI * 2;
      const model = spec.models[k % spec.models.length]!;
      props.push({
        model,
        x: o.x + Math.cos(angle) * ring,
        z: o.z + Math.sin(angle) * ring,
        // 长轴沿切线排布，形成一圈连续的掩体线。
        yaw: (angle + Math.PI / 2) % (Math.PI * 2),
        diameter: spec.diameter * (0.92 + ((h >>> (k * 3)) & 15) / 100),
        cover: true,
      });
    }
    covers.push({ x: o.x, z: o.z, radius: Math.max(1.2, o.radius * 0.92) });
  }

  const rng = lcg((map.seed ^ 0x9e3779b9) >>> 0);
  const half = map.size * 0.46;
  const decorTarget = props.length + decorCount;
  let attempts = 0;
  while (props.length < decorTarget && attempts++ < decorCount * 40) {
    const x = (rng.next() * 2 - 1) * half;
    const z = (rng.next() * 2 - 1) * half;
    const model = DECOR_MODELS[Math.floor(rng.next() * DECOR_MODELS.length)]!;
    const diameter = (SMALL_PROPS.has(model) ? 1.6 : 3.0) + rng.next() * 1.6;
    if (tooClose(x, z, map, props, Math.max(4, diameter * 0.6))) continue;
    props.push({ model, x, z, yaw: rng.next() * Math.PI * 2, diameter, cover: false });
  }
  return { props, covers };
}
