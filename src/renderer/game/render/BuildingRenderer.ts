// 写实军用建筑渲染：HQ / 兵营 / 工厂使用 Blender 生成的 GLB，
// 替换纯色实例化几何；每栋 5–7 个材质图元，按队伍色染色识别带与旗帜。
import * as THREE from 'three';
import type { World } from '../core/World';
import type { EntityId } from '../core/Types';
import { EntityKind, Team } from '../core/Types';
import { Config } from '../core/Config';
import { cloneModel, ensureModel, type ModelLibrary } from './ModelLoader';

/** 实体类型 → GLB 资源 ID（建筑、工事、武器阵地与空袭信标共用 ModelLibrary.buildings 映射）。 */
export const BUILDING_MODEL_BY_KIND: Partial<Record<EntityKind, string>> = {
  [EntityKind.HQ]: 'hq',
  [EntityKind.Barracks]: 'barracks',
  [EntityKind.Factory]: 'factory',
  [EntityKind.Outpost]: 'outpost',
  [EntityKind.MedicalTent]: 'medical_tent',
  [EntityKind.BarbedWire]: 'barbed_wire',
  [EntityKind.Landmine]: 'landmine',
  [EntityKind.MgNest]: 'mg_nest',
  [EntityKind.Bunker]: 'bunker',
  [EntityKind.ConcreteWall]: 'concrete_wall',
  [EntityKind.FieldOutpost]: 'field_outpost',
  [EntityKind.Research]: 'research',
  [EntityKind.Helipad]: 'helipad',
  [EntityKind.MortarPit]: 'weapon_mortar',
  [EntityKind.AtgmPost]: 'weapon_atgm',
  [EntityKind.CamoNet]: 'camo_net',
  [EntityKind.TankTrench]: 'tank_trench',
  [EntityKind.ConcreteBunker]: 'concrete_bunker',
  [EntityKind.AirstrikeBeacon]: 'airstrike_beacon',
};

/** 模型宽度相对实体定义尺寸的放大系数：原有三栋军用建筑按 1.7 倍放大以突出体量；
 *  补充集建筑/工事的 GLB 本身就是真实米制尺寸，按 1:1 渲染。 */
const SCALE_BY_KIND: Partial<Record<EntityKind, number>> = {
  [EntityKind.HQ]: 1.7,
  [EntityKind.Barracks]: 1.7,
  [EntityKind.Factory]: 1.7,
};

/** 所有可能由 BuildingRenderer 渲染的实体类型（Renderer 用来隐藏对应的程序化实例）。 */
export function structureModelKinds(): EntityKind[] {
  return Object.keys(BUILDING_MODEL_BY_KIND).map(Number) as EntityKind[];
}

interface BuildingAgent {
  group: THREE.Group;
  model: string;
  /** GLB 原始包围盒（模型单位）。 */
  minY: number;
  footprintX: number;
  footprintZ: number;
  baseScale: number;
  /** 需要按队伍染色的发光材质（每栋独立克隆）。 */
  accents: THREE.MeshStandardMaterial[];
  ring: THREE.Mesh;
  ringMaterial: THREE.MeshBasicMaterial;
}

const _box = new THREE.Box3();
const _size = new THREE.Vector3();
const _ringGeo = new THREE.RingGeometry(0.88, 1.0, 48);
const RING_COLOR = 0x54ff9a;
const ALLIANCE_COLOR = 0x2f7fd2;
const HORDE_COLOR = 0xd2412f;

export class BuildingRenderer {
  readonly group = new THREE.Group();
  private readonly agents = new Map<EntityId, BuildingAgent>();
  private readonly live = new Set<EntityId>();
  private playerColor = ALLIANCE_COLOR;
  private enemyColor = HORDE_COLOR;

  constructor(private readonly models: ModelLibrary) {
    this.group.name = 'buildings';
  }

  /** 玩家阵营（factions.json）：联盟 = 玩家蓝/敌方红；部落 = 玩家红/敌方蓝。 */
  setFaction(faction: string): void {
    if (faction === 'horde') { this.playerColor = HORDE_COLOR; this.enemyColor = ALLIANCE_COLOR; }
    else { this.playerColor = ALLIANCE_COLOR; this.enemyColor = HORDE_COLOR; }
  }

  get count(): number { return this.agents.size; }
  get isReady(): boolean { return this.models.buildings.size > 0; }

  /** 该类型是否有可用 GLB；没有时保留实例化回退几何。 */
  hasModel(kind: EntityKind): boolean {
    const id = BUILDING_MODEL_BY_KIND[kind];
    return id !== undefined && this.models.buildings.has(id);
  }

  update(world: World, alpha: number): void {
    this.live.clear();
    const { transform, unit, construction, health } = world;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (!world.entities.isAlive(id)) continue;
      const kind = unit.kind[id] as EntityKind;
      const modelId = BUILDING_MODEL_BY_KIND[kind];
      if (!modelId) continue;
      const loaded = this.models.buildings.get(modelId);
      if (!loaded) { ensureModel(this.models, `building:${modelId}`); continue; } // 按需加载中：先用实例化回退几何
      this.live.add(id);
      let agent = this.agents.get(id);
      if (agent && agent.model !== modelId) {
        this.removeAgent(id);
        agent = undefined;
      }
      if (!agent) {
        const group = cloneModel(loaded);
        _box.setFromObject(group);
        _box.getSize(_size);
        const targetWidth = Math.max(0.5, transform.sx[id]! * (SCALE_BY_KIND[kind] ?? 1));
        const footprint = Math.max(_size.x, _size.z, 0.01);
        const baseScale = targetWidth / footprint;
        const accents: THREE.MeshStandardMaterial[] = [];
        group.traverse((o) => {
          const mesh = o as THREE.Mesh;
          if (!mesh.isMesh) return;
          mesh.castShadow = true;
          mesh.receiveShadow = true;
          const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
          for (let i = 0; i < mats.length; i++) {
            const m = mats[i] as THREE.MeshStandardMaterial;
            if (!m || !m.name.includes('TeamAccent')) continue;
            // 模板材质被所有克隆共享；必须逐栋克隆后才能按队伍染色。
            const own = m.clone();
            own.color.setHex(0xffffff);
            accents.push(own);
            if (Array.isArray(mesh.material)) mesh.material[i] = own;
            else mesh.material = own;
          }
        });
        const ringMaterial = new THREE.MeshBasicMaterial({
          color: RING_COLOR,
          transparent: true,
          opacity: 0.8,
          depthWrite: false,
          side: THREE.DoubleSide,
        });
        const ring = new THREE.Mesh(_ringGeo, ringMaterial);
        ring.rotation.x = -Math.PI / 2;
        // 局部坐标：-Y 贴地；缩放由 group 统一承担，环半径覆盖基座。
        ring.position.y = -_box.min.y + 0.12 / baseScale;
        ring.scale.set(_size.x * 0.60, _size.z * 0.60, 1);
        ring.visible = false;
        group.add(ring);
        this.group.add(group);
        agent = {
          group,
          model: modelId,
          minY: _box.min.y,
          footprintX: _size.x,
          footprintZ: _size.z,
          baseScale,
          accents,
          ring,
          ringMaterial,
        };
        this.agents.set(id, agent);
      }
      const x = transform.prevX[id]! + (transform.px[id]! - transform.prevX[id]!) * alpha;
      const y = transform.prevY[id]! + (transform.py[id]! - transform.prevY[id]!) * alpha;
      const z = transform.prevZ[id]! + (transform.pz[id]! - transform.prevZ[id]!) * alpha;
      // 建造中按进度从 20% 长到 100%；完成瞬间保持 1。
      let progress = 1;
      const underConstruction = construction.buildTime[id]! > 0 && construction.completed[id] === 0;
      if (underConstruction) {
        progress = 0.2 + 0.8 * Math.min(1, construction.progress[id]! / construction.buildTime[id]!);
      }
      const s = agent.baseScale * progress;
      agent.group.position.set(x, y + 0.02 - agent.minY * s, z);
      agent.group.rotation.y = transform.yaw[id]!;
      agent.group.scale.setScalar(s);
      // 队伍色识别带：建筑归属一眼可辨；被选中时更亮（颜色随玩家阵营切换）。
      const team = unit.team[id]!;
      const teamColor = team === Team.Player ? this.playerColor : team === Team.Enemy ? this.enemyColor : 0xffffff;
      const selected = unit.selected[id] === 1;
      const hpRatio = health.maxHp[id]! > 0 ? health.hp[id]! / health.maxHp[id]! : 1;
      for (const accent of agent.accents) {
        accent.color.setHex(teamColor);
        accent.emissive.setHex(hpRatio < 0.4 ? 0xff7a2a : teamColor);
        accent.emissiveIntensity = selected ? 1.2 : hpRatio < 0.4 ? 0.7 : 0.32;
      }
      agent.ring.visible = selected && !underConstruction;
      agent.ringMaterial.color.setHex(RING_COLOR);
    }
    for (const id of [...this.agents.keys()]) {
      if (!this.live.has(id)) this.removeAgent(id);
    }
  }

  private removeAgent(id: EntityId): void {
    const agent = this.agents.get(id);
    if (!agent) return;
    this.group.remove(agent.group);
    agent.ringMaterial.dispose();
    for (const m of agent.accents) m.dispose();
    this.agents.delete(id);
  }

  dispose(): void {
    for (const id of [...this.agents.keys()]) this.removeAgent(id);
  }
}
