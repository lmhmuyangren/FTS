// 写实模型加载器：分阶段 + 按需加载 Blender 导出的 GLB（角色/职业变体/道具/载具/建筑/工事/武器/特效）。
//  - CORE_MODEL_KEYS：进入对局遮罩期间只加载初始地图上立即可见的 HQ / 兵营 / 工厂（+ 地面 PBR 贴图）；
//  - BACKGROUND_MODEL_KEYS：遮罩消失后在后台并发流式加载 角色、武器、特效、全部道具；
//  - 其余（职业变体、载具、补充建筑与工事）由渲染器在首次需要时通过 ensureModel() 按需加载。
// 任何模型缺失/失败都回退程序化几何，不影响对局启动。
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { clone as cloneSkeleton } from 'three/addons/utils/SkeletonUtils.js';
import { EntityKind } from '../core/Types';
import { PROP_IDS, propModelPath } from './PropLayout';

export interface LoadedModel {
  scene: THREE.Group;
  animations: THREE.AnimationClip[];
  /** 每个实体可独立克隆的场景（含 SkinnedMesh）。 */
  skeleton: THREE.Skeleton | null;
}

export interface ModelLibrary {
  soldier: LoadedModel | null;
  worker: LoadedModel | null;
  hero: LoadedModel | null;
  /** 兵种职业变体（medic / recon / gunner / sniper，对应 assets/models/<class>.glb）。 */
  classes: Map<string, LoadedModel>;
  props: Map<string, LoadedModel>;
  /** 真实载具（Defilade 社区 MOD 与 Defilade 资产补充集，非商业授权见 MANIFEST）。 */
  vehicles: Map<string, LoadedModel>;
  /** 写实建筑、工事、武器阵地与空袭信标（key 与 BuildingRenderer.BUILDING_MODEL_BY_KIND 对应）。 */
  buildings: Map<string, LoadedModel>;
  /** 手持武器与支援武器模型（rifle/sniper/pistol/mg/rpg/grenade）。 */
  weapons: Map<string, LoadedModel>;
  /** 模型化瞬态特效（fx/ 与 fx_support/）。 */
  fx: Map<string, LoadedModel>;
  /** 加载状态（去重 / 调试 / 测试用）。 */
  loaded: Set<string>;
  pending: Set<string>;
  failed: Set<string>;
  /** 每个模型键的加载耗时（毫秒，性能诊断用）。 */
  timings: Map<string, number>;
}

/** 载具模型 ID（6 + 9 辆；坦克玩家 t64 / 敌方 bmpt）。 */
export const VEHICLE_IDS = [
  't64', 'bmpt', 'ifv_bradley', 'apc_stryker', 'howitzer_d30', 'mlrs_himars',
  'mbt_leopard', 'spaag_gepard', 'laser_aa', 'spaag_pantsir',
  'supply_truck', 'ammo_truck', 'excavator', 'attack_heli', 'utility_heli',
] as const;

/** 建筑模型 ID（与 EntityKind 的映射见 BuildingRenderer）。 */
export const BUILDING_IDS = ['hq', 'barracks', 'factory', 'outpost', 'medical_tent', 'field_outpost', 'research', 'helipad'] as const;

/** 工事模型 ID（位于 assets/models/fortifications/，同样归入 buildings 映射由 BuildingRenderer 渲染）。 */
export const FORTIFICATION_IDS = [
  'barbed_wire', 'landmine', 'mg_nest', 'bunker', 'concrete_wall', 'camo_net', 'tank_trench', 'concrete_bunker',
] as const;

/** 兵种职业变体模型 ID。 */
export const CLASS_IDS = ['medic', 'recon', 'gunner', 'sniper'] as const;

/** 手持武器模型 ID（mortar / atgm_launcher 作为武器阵地建筑模型加载，归入 buildings）。 */
export const WEAPON_IDS = ['rifle', 'sniper', 'pistol', 'mg', 'rpg', 'grenade'] as const;

/** 模型化特效 ID（前 6 个来自 fx/，后 3 个来自 fx_support/）。 */
export const FX_IDS = ['muzzle_flash', 'shell_casing', 'tracer', 'smoke_puff', 'explosion_fireball', 'dust_debris', 'smoke_screen', 'shockwave_ring', 'explosion_hd'] as const;

const FX_SUPPORT_IDS = new Set(['smoke_screen', 'shockwave_ring', 'explosion_hd']);

/** 角色 + 职业变体 + 道具 + 载具 + 建筑/工事/武器阵地 + 武器 + 特效 的全部加载表。 */
const MODEL_PATHS: Record<string, string> = {
  soldier: 'assets/models/soldier.glb',
  worker: 'assets/models/worker.glb',
  hero: 'assets/models/hero.glb',
  ...Object.fromEntries(CLASS_IDS.map((id) => [`class:${id}`, `assets/models/${id}.glb`])),
  ...Object.fromEntries(PROP_IDS.map((id) => [`prop:${id}`, propModelPath(id)])),
  ...Object.fromEntries(VEHICLE_IDS.map((id) => [`vehicle:${id}`, `assets/models/vehicles/${id}.glb`])),
  ...Object.fromEntries(BUILDING_IDS.map((id) => [`building:${id}`, `assets/models/buildings/${id}.glb`])),
  ...Object.fromEntries(FORTIFICATION_IDS.map((id) => [`building:${id}`, `assets/models/fortifications/${id}.glb`])),
  'building:airstrike_beacon': 'assets/models/fx_support/airstrike_beacon.glb',
  'building:weapon_mortar': 'assets/models/weapons/mortar.glb',
  'building:weapon_atgm': 'assets/models/weapons/atgm_launcher.glb',
  ...Object.fromEntries(WEAPON_IDS.map((id) => [`weapon:${id}`, `assets/models/weapons/${id}.glb`])),
  ...Object.fromEntries(FX_IDS.map((id) => [`fx:${id}`, `assets/models/${FX_SUPPORT_IDS.has(id) ? 'fx_support' : 'fx'}/${id}.glb`])),
};

/** 首屏（loading 遮罩期间，渲染暂停）加载全部运行时模型：优化后的 GLB 合计约 70 MB / 约 1.5–3 秒，
 *  进入对局即全部就绪（角色/道具/武器/特效/建筑/工事/载具/职业变体），不会再出现占位胶囊或游玩中加载卡顿。 */
export const CORE_MODEL_KEYS: readonly string[] = [
  'building:hq', 'building:barracks', 'building:factory',
  'hero', 'worker', 'soldier',
  ...WEAPON_IDS.map((id) => `weapon:${id}`),
  ...FX_IDS.map((id) => `fx:${id}`),
  ...PROP_IDS.map((id) => `prop:${id}`),
  ...BUILDING_IDS.filter((id) => id !== 'hq' && id !== 'barracks' && id !== 'factory').map((id) => `building:${id}`),
  ...FORTIFICATION_IDS.map((id) => `building:${id}`),
  'building:airstrike_beacon', 'building:weapon_mortar', 'building:weapon_atgm',
  ...CLASS_IDS.map((id) => `class:${id}`),
  ...VEHICLE_IDS.map((id) => `vehicle:${id}`),
];

/** 后台流式加载列表（保留扩展位；当前全部模型已在首屏加载，按需 ensureModel 仅作为缺失回退）。 */
export const BACKGROUND_MODEL_KEYS: readonly string[] = [];

/** 全部模型键（测试/调试用）。 */
export const ALL_MODEL_KEYS: readonly string[] = Object.keys(MODEL_PATHS);

/** 模型键对应的运行时路径（不存在返回 undefined）。 */
export function modelPathFor(key: string): string | undefined {
  return MODEL_PATHS[key];
}

/** 后台加载的并发数（本机 12 逻辑核；过高会与渲染抢主线程）。 */
const CONCURRENCY = 8;

export function createModelLibrary(): ModelLibrary {
  return {
    soldier: null, worker: null, hero: null,
    classes: new Map(), props: new Map(), vehicles: new Map(),
    buildings: new Map(), weapons: new Map(), fx: new Map(),
    loaded: new Set(), pending: new Set(), failed: new Set(), timings: new Map(),
  };
}

function mergeModel(lib: ModelLibrary, key: string, model: LoadedModel): void {
  if (key === 'soldier') lib.soldier = model;
  else if (key === 'worker') lib.worker = model;
  else if (key === 'hero') lib.hero = model;
  else if (key.startsWith('class:')) lib.classes.set(key.slice(6), model);
  else if (key.startsWith('prop:')) lib.props.set(key.slice(5), model);
  else if (key.startsWith('vehicle:')) lib.vehicles.set(key.slice(8), model);
  else if (key.startsWith('building:')) lib.buildings.set(key.slice(9), model);
  else if (key.startsWith('weapon:')) lib.weapons.set(key.slice(7), model);
  else if (key.startsWith('fx:')) lib.fx.set(key.slice(3), model);
}

/** 已设置过各向异性过滤的贴图（避免共享贴图被重复标记 needsUpdate）。 */
const SHARPENED_TEXTURES = new WeakSet<THREE.Texture>();
const TEXTURE_MAP_KEYS = ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'emissiveMap', 'aoMap'] as const;

/** 提高模型贴图的各向异性过滤：斜视角下地面/墙面/载具贴图不再糊成一片（清晰度优化）。 */
function sharpenTextures(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (!mesh.isMesh) return;
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    for (const m of mats) {
      const rec = m as unknown as Record<string, THREE.Texture | null | undefined>;
      for (const key of TEXTURE_MAP_KEYS) {
        const t = rec[key];
        if (t && !SHARPENED_TEXTURES.has(t)) {
          SHARPENED_TEXTURES.add(t);
          t.anisotropy = 4;
          t.needsUpdate = true;
        }
      }
    }
  });
}

function toLoadedModel(gltf: { scene: THREE.Group; animations: THREE.AnimationClip[] }): LoadedModel {
  let skeleton: THREE.Skeleton | null = null;
  gltf.scene.traverse((obj) => {
    if ((obj as THREE.SkinnedMesh).isSkinnedMesh) skeleton = (obj as THREE.SkinnedMesh).skeleton;
  });
  sharpenTextures(gltf.scene);
  return { scene: gltf.scene, animations: gltf.animations, skeleton };
}

async function loadEntry(lib: ModelLibrary, loader: GLTFLoader, key: string, path: string): Promise<boolean> {
  if (lib.loaded.has(key) || lib.pending.has(key) || lib.failed.has(key)) return false;
  lib.pending.add(key);
  const t0 = performance.now();
  try {
    const gltf = await loader.loadAsync(path);
    mergeModel(lib, key, toLoadedModel(gltf));
    lib.loaded.add(key);
    return true;
  } catch (e) {
    console.warn(`模型 ${path} 加载失败，使用程序化几何回退:`, e);
    lib.failed.add(key);
    return false;
  } finally {
    lib.pending.delete(key);
    lib.timings.set(key, Math.round(performance.now() - t0));
  }
}

/** 并发加载一组模型键；每完成一个回调 onModel(key, ok)，可选上报进度。 */
export async function loadModelKeys(
  lib: ModelLibrary,
  keys: readonly string[],
  onModel?: (key: string, ok: boolean) => void,
  onProgress?: (ratio: number, label: string) => void,
): Promise<void> {
  const loader = new GLTFLoader();
  const queue = keys.filter((k) => MODEL_PATHS[k] !== undefined);
  const total = queue.length;
  let done = 0;
  const workers = Array.from({ length: Math.min(CONCURRENCY, total) }, async () => {
    for (;;) {
      const key = queue.shift();
      if (key === undefined) return;
      const path = MODEL_PATHS[key]!;
      const ok = await loadEntry(lib, loader, key, path);
      done++;
      onModel?.(key, ok);
      onProgress?.(done / total, `加载模型 ${key}`);
    }
  });
  await Promise.all(workers);
}

/** 按需加载单个模型（幂等，不阻塞调用方）：渲染器首次需要某类模型时调用。 */
export function ensureModel(lib: ModelLibrary, key: string): void {
  if (lib.loaded.has(key) || lib.pending.has(key) || lib.failed.has(key)) return;
  const path = MODEL_PATHS[key];
  if (path === undefined) return;
  const loader = new GLTFLoader();
  void loadEntry(lib, loader, key, path);
}

/** 兼容入口：一次加载 core + 全部后台模型并等待完成（用于工具/测试；游戏运行时走分阶段加载）。 */
export async function loadModels(
  onProgress?: (ratio: number, label: string) => void,
): Promise<ModelLibrary> {
  const lib = createModelLibrary();
  await loadModelKeys(lib, [...CORE_MODEL_KEYS, ...BACKGROUND_MODEL_KEYS], undefined, onProgress);
  return lib;
}

/** 兵种 → 职业变体模型 ID；非职业变体返回 null。 */
export function classIdForKind(kind: EntityKind): string | null {
  switch (kind) {
    case EntityKind.Medic: return 'medic';
    case EntityKind.Recon: return 'recon';
    case EntityKind.Gunner: return 'gunner';
    case EntityKind.Sniper: return 'sniper';
    default: return null;
  }
}

/** 按单位类型选骨骼模型（英雄/工程兵/步兵/四个职业变体）；非步兵返回 null。 */
export function modelForKind(lib: ModelLibrary, kind: EntityKind): LoadedModel | null {
  switch (kind) {
    case EntityKind.Hero: return lib.hero ?? lib.soldier;
    case EntityKind.Worker: return lib.worker ?? lib.soldier; // 工程兵
    case EntityKind.Soldier:
    case EntityKind.RpgSoldier: return lib.soldier;
    case EntityKind.Medic: return lib.classes.get('medic') ?? lib.soldier;
    case EntityKind.Recon: return lib.classes.get('recon') ?? lib.soldier;
    case EntityKind.Gunner: return lib.classes.get('gunner') ?? lib.soldier;
    case EntityKind.Sniper: return lib.classes.get('sniper') ?? lib.soldier;
    default: return null;
  }
}

/** 克隆模型：SkinnedMesh 必须用 SkeletonUtils.clone 才会复制并重绑定骨架。 */
export function cloneModel(model: LoadedModel): THREE.Group {
  return cloneSkeleton(model.scene) as THREE.Group;
}
