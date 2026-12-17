// 实例化单位渲染：按 EntityKind 用 InstancedMesh 合批，支持每实例矩阵 + 颜色。
// 500 单位时 draw call = 单位类型数（<12），远低于 200 预算。
import * as THREE from 'three';
import type { World } from '../core/World';
import { EntityId } from '../core/Types';
import { EntityKind } from '../core/Types';
import { Config } from '../core/Config';
import { Mat4 } from '../math/Mat4';
import { Frustum } from '../math/Frustum';
import { Vec3 } from '../math/Vec3';

interface Batch {
  mesh: THREE.InstancedMesh;
  count: number;
}

const _mat = new Mat4();
const _m4 = new THREE.Matrix4();
const _color = new THREE.Color();
const _probe = new Vec3();

const KIND_LIST: EntityKind[] = [
  EntityKind.Worker, EntityKind.Soldier, EntityKind.Tank, EntityKind.Hero,
  EntityKind.HQ, EntityKind.Barracks, EntityKind.Factory,
  EntityKind.Crystal, EntityKind.EnergyNode, EntityKind.Projectile,
  // Defilade 资产补充集：职业兵种 / 载具 / 建筑 / 工事（GLB 未加载时的实例化回退几何）
  EntityKind.Medic, EntityKind.Recon, EntityKind.Gunner, EntityKind.Sniper,
  EntityKind.Ifv, EntityKind.Apc, EntityKind.Howitzer, EntityKind.Mlrs,
  EntityKind.Outpost, EntityKind.MedicalTent,
  EntityKind.BarbedWire, EntityKind.Landmine, EntityKind.MgNest, EntityKind.Bunker, EntityKind.ConcreteWall,
  // 第三轮：剩余补充集资产
  EntityKind.FieldOutpost, EntityKind.Research, EntityKind.Helipad,
  EntityKind.AttackHeli, EntityKind.UtilityHeli, EntityKind.HeavyTank, EntityKind.Spaag, EntityKind.LaserAa,
  EntityKind.Pantsir, EntityKind.SupplyTruck, EntityKind.AmmoTruck, EntityKind.Excavator,
  EntityKind.MortarPit, EntityKind.AtgmPost, EntityKind.RpgSoldier,
  EntityKind.CamoNet, EntityKind.TankTrench, EntityKind.ConcreteBunker, EntityKind.AirstrikeBeacon,
];

/** 按类型创建程序化几何体（无美术资源时回退）。 */
function geometryFor(kind: EntityKind): THREE.BufferGeometry {
  switch (kind) {
    case EntityKind.Crystal: return new THREE.OctahedronGeometry(1, 0);
    case EntityKind.EnergyNode: return new THREE.IcosahedronGeometry(1, 0);
    case EntityKind.Projectile: return new THREE.SphereGeometry(0.3, 6, 4);
    case EntityKind.Tank:
    case EntityKind.Ifv:
    case EntityKind.Apc:
    case EntityKind.Howitzer:
    case EntityKind.Mlrs:
    case EntityKind.HeavyTank:
    case EntityKind.Spaag:
    case EntityKind.LaserAa:
    case EntityKind.Pantsir:
    case EntityKind.SupplyTruck:
    case EntityKind.AmmoTruck:
    case EntityKind.Excavator:
    case EntityKind.AttackHeli:
    case EntityKind.UtilityHeli:
    case EntityKind.Outpost:
    case EntityKind.MedicalTent:
    case EntityKind.FieldOutpost:
    case EntityKind.Research:
    case EntityKind.Helipad:
    case EntityKind.BarbedWire:
    case EntityKind.MgNest:
    case EntityKind.Bunker:
    case EntityKind.ConcreteWall:
    case EntityKind.MortarPit:
    case EntityKind.AtgmPost:
    case EntityKind.CamoNet:
    case EntityKind.TankTrench:
    case EntityKind.ConcreteBunker:
    case EntityKind.AirstrikeBeacon:
      return new THREE.BoxGeometry(1, 1, 1);
    case EntityKind.Landmine: return new THREE.CylinderGeometry(0.5, 0.5, 1, 8);
    case EntityKind.HQ: return new THREE.CylinderGeometry(0.7, 0.9, 1, 6);
    case EntityKind.Barracks: return new THREE.BoxGeometry(1, 1, 1);
    case EntityKind.Factory: return new THREE.CylinderGeometry(0.8, 0.8, 1, 8);
    case EntityKind.Hero: return new THREE.CapsuleGeometry(0.4, 0.8, 4, 8);
    default: return new THREE.CapsuleGeometry(0.35, 0.7, 4, 6);
  }
}

export class InstancedUnitRenderer {
  readonly group = new THREE.Group();
  private readonly batches = new Map<EntityKind, Batch>();
  private readonly frustum = new Frustum();
  private readonly pv = new THREE.Matrix4();
  /** 已由骨骼模型渲染的实体：实例化回退模型必须跳过，避免胶囊罩住写实士兵。 */
  private readonly hidden = new Set<EntityId>();

  constructor() {
    for (const kind of KIND_LIST) {
      const geo = geometryFor(kind);
      const mat = new THREE.MeshStandardMaterial({ roughness: 0.7, metalness: 0.1, vertexColors: false });
      const mesh = new THREE.InstancedMesh(geo, mat, Config.MAX_UNITS);
      mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      mesh.count = 0;
      mesh.frustumCulled = false; // 自己做视锥剔除
      this.batches.set(kind, { mesh, count: 0 });
      this.group.add(mesh);
    }
  }

  /** 真实 GLB 载具就绪后隐藏方块坦克实例，避免两套模型重叠。 */
  setKindVisible(kind: EntityKind, visible: boolean): void {
    const batch = this.batches.get(kind);
    if (batch) batch.mesh.visible = visible;
  }

  /** 骨骼动画单位列表：这些 id 不再绘制胶囊占位体（每帧覆盖，空数组即恢复）。 */
  setHidden(ids: readonly EntityId[]): void {
    this.hidden.clear();
    for (let i = 0; i < ids.length; i++) this.hidden.add(ids[i]!);
  }

  /** 每帧重建实例数据（容量 4096 遍历，写入 instanceMatrix / instanceColor）。 */
  update(world: World, camera: THREE.Camera, alpha: number, animationPhase: Float32Array): void {
    this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    this.frustum.setFromProjectionView(this.pv);
    for (const batch of this.batches.values()) batch.count = 0;

    const { transform, unit, health, construction } = world;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (!world.entities.isAlive(id)) continue;
      if (this.hidden.has(id)) continue; // 由 AnimatedSoldierRenderer 绘制写实模型
      const kind = unit.kind[id]!;
      const batch = this.batches.get(kind as EntityKind);
      if (!batch || batch.count >= Config.MAX_UNITS) continue;
      // 视锥剔除 + 距离 LOD
      _probe.set(transform.px[id]!, transform.py[id]!, transform.pz[id]!);
      if (!this.frustum.intersectsSphere(_probe, 4)) continue;
      // alpha 插值：prev -> curr
      const x = transform.prevX[id]! + (transform.px[id]! - transform.prevX[id]!) * alpha;
      const y = transform.prevY[id]! + (transform.py[id]! - transform.prevY[id]!) * alpha;
      const z = transform.prevZ[id]! + (transform.pz[id]! - transform.prevZ[id]!) * alpha;
      // 动画相位：轻微上下浮动（仅移动单位）
      const bob = animationPhase[id] ? Math.sin(animationPhase[id]!) * 0.05 : 0;
      const sx = transform.sx[id]!, sy = transform.sy[id]!, sz = transform.sz[id]!;
      // 建造中建筑按进度缩放
      let progressScale = 1;
      if (construction.buildTime[id]! > 0 && construction.completed[id] === 0) {
        progressScale = 0.2 + 0.8 * (construction.progress[id]! / construction.buildTime[id]!);
      }
      _mat.compose(x, y + sy * 0.5 + bob, z, transform.yaw[id]!, sx * progressScale, sy * progressScale, sz * progressScale);
      _m4.fromArray(_mat.e, 0);
      const i = batch.count++;
      batch.mesh.setMatrixAt(i, _m4);
      // 每实例颜色：队伍色 + 选中高亮 + 受击闪红
      const defColor = this.colorFor(world, id, kind);
      _color.setHex(defColor);
      if (unit.team[id] === 2) _color.lerp(_enemyTint, 0.3);
      if (unit.selected[id] === 1) _color.lerp(_selectColor, 0.4);
      const hpRatio = health.maxHp[id]! > 0 ? health.hp[id]! / health.maxHp[id]! : 1;
      if (hpRatio < 0.5) _color.lerp(_lowHpTint, 0.3);
      batch.mesh.setColorAt(i, _color);
    }
    // 提交实例数据
    for (const batch of this.batches.values()) {
      batch.mesh.count = batch.count;
      batch.mesh.instanceMatrix.needsUpdate = true;
      if (batch.mesh.instanceColor) batch.mesh.instanceColor.needsUpdate = true;
    }
  }

  private colorFor(world: World, _id: EntityId, kind: EntityKind): number {
    // 资源点不在 units.json 中（colorByKind 为 0），单独给它们晶体蓝 / 能量琥珀色，避免渲染成白色占位多面体。
    if (kind === EntityKind.Crystal) return 0x6fd3ff;
    if (kind === EntityKind.EnergyNode) return 0xffc44d;
    // 颜色在数据加载时按 kind 预计算，热路径无 find/分配。
    return world.colorByKind[kind]! || 0xffffff;
  }

  dispose(): void {
    for (const batch of this.batches.values()) {
      batch.mesh.geometry.dispose();
      (batch.mesh.material as THREE.Material).dispose();
    }
  }
}

// 避免每次 new Color：用模块级常量
const _selectColor = new THREE.Color(0x00ff88);
const _enemyTint = new THREE.Color(0xff4444);
const _lowHpTint = new THREE.Color(0x884444);
