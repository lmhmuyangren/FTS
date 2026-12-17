// 真实载具渲染：使用 Defilade 社区 MOD 的 PBR 坦克与 Defilade 资产补充集的载具 GLB 替换程序化方块。
// 按实体类型 + 队伍选择模型（坦克：玩家 T-64 / 敌方 BMPT；步兵战车、装甲车、榴弹炮、火箭炮按各自 GLB），
// 模型按包围盒自动缩放（1:1 真实米制），长轴自动对齐 +Z（游戏 yaw 约定 atan2(dx, dz)）。
import * as THREE from 'three';
import type { World } from '../core/World';
import type { EntityId } from '../core/Types';
import { EntityKind, Team } from '../core/Types';
import { Config } from '../core/Config';
import { cloneModel, ensureModel, type ModelLibrary } from './ModelLoader';

interface VehicleAgent {
  group: THREE.Group;
  model: string;
}

const _box = new THREE.Box3();
const _size = new THREE.Vector3();

/** 实体类型 → 队伍对应的载具模型 ID（GLB 文件位于 assets/models/vehicles/）。 */
export const VEHICLE_MODEL_BY_KIND: Partial<Record<EntityKind, { player: string; enemy: string }>> = {
  [EntityKind.Tank]: { player: 't64', enemy: 'bmpt' },
  [EntityKind.HeavyTank]: { player: 'mbt_leopard', enemy: 'mbt_leopard' },
  [EntityKind.Ifv]: { player: 'ifv_bradley', enemy: 'ifv_bradley' },
  [EntityKind.Apc]: { player: 'apc_stryker', enemy: 'apc_stryker' },
  [EntityKind.Howitzer]: { player: 'howitzer_d30', enemy: 'howitzer_d30' },
  [EntityKind.Mlrs]: { player: 'mlrs_himars', enemy: 'mlrs_himars' },
  [EntityKind.Spaag]: { player: 'spaag_gepard', enemy: 'spaag_gepard' },
  [EntityKind.LaserAa]: { player: 'laser_aa', enemy: 'laser_aa' },
  [EntityKind.Pantsir]: { player: 'spaag_pantsir', enemy: 'spaag_pantsir' },
  [EntityKind.SupplyTruck]: { player: 'supply_truck', enemy: 'supply_truck' },
  [EntityKind.AmmoTruck]: { player: 'ammo_truck', enemy: 'ammo_truck' },
  [EntityKind.Excavator]: { player: 'excavator', enemy: 'excavator' },
  [EntityKind.AttackHeli]: { player: 'attack_heli', enemy: 'attack_heli' },
  [EntityKind.UtilityHeli]: { player: 'utility_heli', enemy: 'utility_heli' },
};

/** 各载具模型对应的真实车宽/旋翼展（米）= 目标渲染宽度；模型本身按米制建模，缩放≈1。 */
const MODEL_WIDTH: Record<string, number> = {
  t64: 3.4, bmpt: 3.4, mbt_leopard: 3.81,
  ifv_bradley: 3.47, apc_stryker: 3.06, howitzer_d30: 4.88, mlrs_himars: 2.57,
  spaag_gepard: 3.68, laser_aa: 3.0, spaag_pantsir: 2.43,
  supply_truck: 2.95, ammo_truck: 2.95, excavator: 2.6,
  attack_heli: 13.65, utility_heli: 13.9,
};
const FALLBACK_WIDTH = 3.4;

/** 该实体类型/队伍是否有载具模型（没有时保留实例化回退几何）。 */
export function vehicleModelFor(kind: EntityKind, team: number): string | null {
  const map = VEHICLE_MODEL_BY_KIND[kind];
  if (!map) return null;
  return team === Team.Enemy ? map.enemy : map.player;
}

/** 所有由 VehicleRenderer 渲染的实体类型。 */
export function vehicleKinds(): EntityKind[] {
  return Object.keys(VEHICLE_MODEL_BY_KIND).map(Number) as EntityKind[];
}

export class VehicleRenderer {
  readonly group = new THREE.Group();
  private readonly agents = new Map<EntityId, VehicleAgent>();
  private readonly live = new Set<EntityId>();
  private ready = false;

  constructor(private readonly models: ModelLibrary) {
    this.group.name = 'vehicles';
  }

  get isReady(): boolean { return this.ready; }
  get count(): number { return this.agents.size; }

  update(world: World, alpha: number): void {
    this.ready = true;
    this.live.clear();
    const { transform, unit } = world;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (!world.entities.isAlive(id)) continue;
      const kind = unit.kind[id]! as EntityKind;
      const modelId = vehicleModelFor(kind, unit.team[id]!);
      if (!modelId) continue;
      const loaded = this.models.vehicles.get(modelId);
      if (!loaded) { ensureModel(this.models, `vehicle:${modelId}`); continue; } // 模型按需加载中：先用实例化回退几何
      this.live.add(id);
      let agent = this.agents.get(id);
      if (agent && agent.model !== modelId) {
        this.group.remove(agent.group);
        this.agents.delete(id);
        agent = undefined;
      }
      if (!agent) {
        const group = cloneModel(loaded);
        _box.setFromObject(group);
        _box.getSize(_size);
        // 长轴若在 X：先转 90°，再按统一规则缩放。
        const turn = _size.x > _size.z ? Math.PI / 2 : 0;
        const width = turn ? _size.z : _size.x;
        // 按真实车宽归一（模型为米制，缩放≈1）；长度/高度由模型自身比例决定，避免把载具压成玩具。
        const scale = (MODEL_WIDTH[modelId] ?? FALLBACK_WIDTH) / Math.max(width, 0.01);
        group.scale.setScalar(scale);
        group.rotation.y = turn;
        // 模型原点常在半高/包围盒中心：按最低点补偿，保证履带/车轮贴地而不是埋进地形。
        const groundOffset = -_box.min.y * scale;
        group.traverse((o) => {
          const m = o as THREE.Mesh;
          if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; }
        });
        // 记录变换，便于每帧只改位置/朝向，不重复计算包围盒。
        group.userData.turn = turn;
        group.userData.groundOffset = groundOffset;
        agent = { group, model: modelId };
        this.agents.set(id, agent);
        this.group.add(group);
      }
      const x = transform.prevX[id]! + (transform.px[id]! - transform.prevX[id]!) * alpha;
      const y = transform.prevY[id]! + (transform.py[id]! - transform.prevY[id]!) * alpha;
      const z = transform.prevZ[id]! + (transform.pz[id]! - transform.prevZ[id]!) * alpha;
      agent.group.position.set(x, y + (agent.group.userData.groundOffset as number) + 0.03, z);
      agent.group.rotation.y = transform.yaw[id]! + (agent.group.userData.turn as number);
    }
    for (const [id, agent] of this.agents) {
      if (this.live.has(id)) continue;
      this.group.remove(agent.group);
      this.agents.delete(id);
    }
  }

  dispose(): void {
    for (const agent of this.agents.values()) this.group.remove(agent.group);
    this.agents.clear();
  }
}
