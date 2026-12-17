// 写实士兵渲染：GLB 骨骼模型 + AnimationMixer 播放动作，按实体状态切换 clip，
// 并把武器模型（rifle/sniper/pistol/mg/rpg）动态对齐到右手骨骼（右侧副手挂手雷）。
// 仅在「英雄模式/近景单位」使用（InstancedMesh 仍负责远景大批量单位，保证性能）。
import * as THREE from 'three';
import type { World } from '../core/World';
import type { EntityId } from '../core/Types';
import { EntityKind, UnitState } from '../core/Types';
import { cloneModel, classIdForKind, ensureModel, modelForKind, type LoadedModel, type ModelLibrary } from './ModelLoader';
import { isNearCoverPoint } from '../systems/CoverSystem';
import { UNIT_STATE_WOUNDED } from '../systems/RescueSystem';

/** 兵种 → 手持武器模型 ID（与 ModelLoader 的 weapons 映射对应）。 */
const WEAPON_BY_KIND: Partial<Record<number, string>> = {
  [EntityKind.Worker]: 'pistol',
  [EntityKind.Soldier]: 'rifle',
  [EntityKind.Medic]: 'rifle',
  [EntityKind.Recon]: 'rifle',
  [EntityKind.Hero]: 'rifle',
  [EntityKind.Gunner]: 'mg',
  [EntityKind.Sniper]: 'sniper',
  [EntityKind.RpgSoldier]: 'rpg',
};

/** 武器模型的枪口方向（模型自身坐标系）：并行应用的 rifle/sniper/pistol 沿 +X，补充集 mg 沿 -Z、rpg 沿 +Z。 */
const WEAPON_MUZZLE: Record<string, readonly [number, number, number]> = {
  rifle: [1, 0, 0], sniper: [1, 0, 0], pistol: [1, 0, 0], mg: [0, 0, -1], rpg: [0, 0, 1],
};

interface Agent {
  group: THREE.Group;
  /** 创建时解析到的模型对象（后台/按需加载到更合适的模型后据此重建）。 */
  model: LoadedModel;
  mixer: THREE.AnimationMixer;
  actions: Map<string, THREE.AnimationAction>;
  current: string;
  /** 创建时使用的实体类型（kind 变化或实体 id 复用时重建）。 */
  kind: number;
  /** 冷却计时器快照：上升沿表示刚开火/刚换弹，用于触发一次性动作。 */
  lastTimer: number;
  lastReload: number;
  handBone: THREE.Object3D | null;
  fingerBone: THREE.Object3D | null;
  spineBone: THREE.Object3D | null;
  weaponHolder: THREE.Group | null;
  weaponKey: string | null;
  grenadeHolder: THREE.Group | null;
}

/** 一次性动作（开火/换弹/受击/阵亡）播放完停在最后一帧，不循环。 */
const ONE_SHOT = new Set(['shoot', 'reload', 'hit', 'die']);

/** 动画状态映射：ECS 状态 + 掩体 + 射击/换弹边沿 -> 写实动作片段。 */
function clipForState(
  state: number, speed: number, nearCover: boolean, firing: boolean, reloading: boolean,
): string {
  if (state === UnitState.Dead) return 'die';
  if (state === UNIT_STATE_WOUNDED) return 'hit'; // 倒地伤员（见 RescueSystem）
  if (reloading) return 'reload';
  if (firing) return 'shoot';
  if (state === UnitState.Attacking || state === UnitState.AttackMove) return 'aim';
  if (state === UnitState.Moving) return nearCover ? 'crouch_walk' : speed > 5 ? 'run' : 'walk';
  return nearCover ? 'crouch_idle' : 'idle';
}

// —— 武器对齐用模块级临时对象（零分配） ——
const _hp = new THREE.Vector3();
const _fp = new THREE.Vector3();
const _zT = new THREE.Vector3();
const _yT = new THREE.Vector3();
const _xT = new THREE.Vector3();
const _up = new THREE.Vector3();
const _xN = new THREE.Vector3();
const _yN = new THREE.Vector3();
const _zN = new THREE.Vector3();
const _mN = new THREE.Matrix4();
const _mT = new THREE.Matrix4();
const _mR = new THREE.Matrix4();
const _box = new THREE.Box3();
const _center = new THREE.Vector3();

/** 克隆武器模型并把包围盒中心移到原点（我们生成的武器原点在脚下，并行应用的武器已在中心）。 */
function buildHeldWeapon(mount: LoadedModel): THREE.Group {
  const holder = new THREE.Group();
  const weapon = cloneModel(mount);
  weapon.updateMatrixWorld(true);
  _box.setFromObject(weapon);
  _box.getCenter(_center);
  // 外层 group 承担位置/朝向；内层 weapon 做居中偏移并抵消包围盒中心。
  const inner = new THREE.Group();
  inner.add(weapon);
  inner.position.copy(_center).negate();
  holder.add(inner);
  weapon.traverse((o) => {
    const m = o as THREE.Mesh;
    if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false; }
  });
  return holder;
}

/** 每帧把武器对齐到右手：位置=hand_r，枪口方向=hand_r→middle_01_r（手指方向）。 */
function alignWeapon(agent: Agent): void {
  const holder = agent.weaponHolder;
  const hand = agent.handBone;
  if (!holder || !hand) return;
  const group = agent.group;
  group.updateMatrixWorld(true);
  hand.getWorldPosition(_hp);
  group.worldToLocal(_hp);
  let hasDir = false;
  if (agent.fingerBone) {
    agent.fingerBone.getWorldPosition(_fp);
    group.worldToLocal(_fp);
    _zT.subVectors(_fp, _hp);
    if (_zT.lengthSq() > 1e-6) { _zT.normalize(); hasDir = true; }
  }
  if (!hasDir) _zT.set(0, 0, 1);
  _up.set(0, 1, 0);
  if (Math.abs(_zT.dot(_up)) > 0.95) _up.set(0, 0, 1);
  _yT.copy(_up).addScaledVector(_zT, -_up.dot(_zT)).normalize();
  _xT.crossVectors(_yT, _zT).normalize();
  // 目标基（列 = xT, yT, zT）；原基（列 = xN, yN, zN）：zN=枪口方向、yN=上。
  const key = agent.weaponKey ?? 'rifle';
  const mz = WEAPON_MUZZLE[key] ?? [0, 0, 1];
  _zN.set(mz[0], mz[1], mz[2]).normalize();
  _yN.set(0, 1, 0);
  if (Math.abs(_zN.dot(_yN)) > 0.95) _yN.set(0, 0, 1);
  _xN.crossVectors(_yN, _zN).normalize();
  _mN.makeBasis(_xN, _yN, _zN);
  _mT.makeBasis(_xT, _yT, _zT);
  _mN.transpose();
  _mR.multiplyMatrices(_mT, _mN);
  holder.quaternion.setFromRotationMatrix(_mR);
  holder.position.copy(_hp).addScaledVector(_zT, 0.05).addScaledVector(_yT, 0.02);
}

export class AnimatedSoldierRenderer {
  readonly group = new THREE.Group();
  private readonly agents = new Map<EntityId, Agent>();
  /** 复用的存活集合（避免每帧 new Set）。 */
  private readonly live = new Set<EntityId>();
  private enabled = false;

  constructor(private readonly models: ModelLibrary) {}

  /** 近景实体列表（由外部按距离传入），为其创建/更新带动画模型。 */
  update(
    world: World,
    _camera: THREE.Camera,
    dt: number,
    alpha: number,
    nearIds: readonly EntityId[],
  ): void {
    this.live.clear();
    const { transform, unit, velocity } = world;
    for (let k = 0; k < nearIds.length; k++) {
      const id = nearIds[k]!;
      if (!world.entities.isAlive(id)) continue;
      this.live.add(id);
      // 按单位类型选择模型：英雄/工程兵/步兵/职业变体；职业变体未加载时先回退士兵并按需加载。
      const kindNum = unit.kind[id]!;
      const kind = kindNum as EntityKind;
      const cid = classIdForKind(kind);
      if (cid && !this.models.classes.has(cid)) ensureModel(this.models, `class:${cid}`);
      const model: LoadedModel | null = modelForKind(this.models, kind) ?? this.models.soldier;
      if (!model) continue;
      let agent = this.agents.get(id);
      if (agent && (agent.kind !== kindNum || agent.model !== model)) {
        // 实体 id 被复用为另一类型，或更合适的模型（英雄/职业变体）刚加载完成：销毁旧模型后重建。
        this.destroyAgent(agent);
        this.agents.delete(id);
        agent = undefined;
      }
      if (!agent) {
        const group = cloneModel(model);
        group.traverse((o) => {
          const m = o as THREE.Mesh;
          if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; }
        });
        const mixer = new THREE.AnimationMixer(group);
        const actions = new Map<string, THREE.AnimationAction>();
        for (const clip of model.animations) {
          const action = mixer.clipAction(clip);
          if (ONE_SHOT.has(clip.name)) {
            action.setLoop(THREE.LoopOnce, 1);
            action.clampWhenFinished = true;
          }
          actions.set(clip.name, action);
        }
        agent = {
          group, model, mixer, actions, current: '', kind: kindNum, lastTimer: 0, lastReload: 0,
          handBone: group.getObjectByName('hand_r') ?? null,
          fingerBone: group.getObjectByName('middle_01_r') ?? null,
          spineBone: group.getObjectByName('spine_03') ?? null,
          weaponHolder: null, weaponKey: null, grenadeHolder: null,
        };
        this.agents.set(id, agent);
        this.group.add(group);
      }
      // 位置插值
      const x = transform.prevX[id]! + (transform.px[id]! - transform.prevX[id]!) * alpha;
      const y = transform.prevY[id]! + (transform.py[id]! - transform.prevY[id]!) * alpha;
      const z = transform.prevZ[id]! + (transform.pz[id]! - transform.prevZ[id]!) * alpha;
      agent.group.position.set(x, y, z);
      agent.group.rotation.y = transform.yaw[id]!;
      // 动画切换：攻击状态用 aim 循环，检测到开火/换弹计时器上升沿时插入一次性动作。
      const speed = Math.hypot(velocity.vx[id]!, velocity.vz[id]!);
      const timer = world.combat.timer[id] ?? 0;
      const reloadTimer = world.hero.reloadTimer[id] ?? 0;
      const firing = timer > agent.lastTimer + 0.02;
      const reloading = reloadTimer > agent.lastReload + 0.02;
      agent.lastTimer = timer;
      agent.lastReload = reloadTimer;
      const nearCover = isNearCoverPoint(x, z);
      const clip = clipForState(unit.state[id]!, speed, nearCover, firing, reloading);
      const oneShot = ONE_SHOT.has(clip);
      // 只在片段变化或开火/换弹上升沿重启；阵亡/受击的一次性动作不会被每帧重置。
      if (clip !== agent.current || firing || reloading) {
        const next = agent.actions.get(clip);
        const prev = agent.actions.get(agent.current);
        // 一次性动作结束后仍需能切回循环动作：清除上一动作的 clamp 标记。
        if (prev) {
          prev.clampWhenFinished = false;
          prev.fadeOut(oneShot ? 0.08 : 0.2);
        }
        if (next) {
          next.setLoop(oneShot ? THREE.LoopOnce : THREE.LoopRepeat, oneShot ? 1 : Infinity);
          next.clampWhenFinished = oneShot;
          next.reset().fadeIn(oneShot ? 0.08 : 0.2).play();
        }
        agent.current = clip;
      }
      agent.mixer.update(dt);
      // 武器挂载（模型可能晚于角色到达：每帧检查一次直到挂上）与骨骼跟随。
      this.attachGear(agent, kindNum);
      alignWeapon(agent);
      if (agent.grenadeHolder && agent.spineBone) {
        agent.group.updateMatrixWorld(true);
        agent.spineBone.getWorldPosition(_hp);
        agent.group.worldToLocal(_hp);
        agent.grenadeHolder.position.set(_hp.x - 0.16, _hp.y - 0.12, _hp.z + 0.1);
      }
    }
    // 移除不再近景的实体
    for (const [id, agent] of this.agents) {
      if (this.live.has(id)) continue;
      this.destroyAgent(agent);
      this.agents.delete(id);
    }
    this.enabled = true;
  }

  /** 首次可用时把武器/手雷模型挂到角色上。 */
  private attachGear(agent: Agent, kindNum: number): void {
    if (!agent.weaponHolder && agent.handBone) {
      const key = WEAPON_BY_KIND[kindNum];
      if (key) {
        const mount = this.models.weapons.get(key);
        if (mount) {
          const holder = buildHeldWeapon(mount);
          agent.group.add(holder);
          agent.weaponHolder = holder;
          agent.weaponKey = key;
        } else {
          ensureModel(this.models, `weapon:${key}`);
        }
      }
    }
    if (!agent.grenadeHolder && agent.spineBone) {
      const mount = this.models.weapons.get('grenade');
      if (mount) {
        const holder = buildHeldWeapon(mount);
        holder.scale.setScalar(1.3);
        agent.group.add(holder);
        agent.grenadeHolder = holder;
      } else {
        ensureModel(this.models, 'weapon:grenade');
      }
    }
  }

  private destroyAgent(agent: Agent): void {
    this.group.remove(agent.group);
    agent.mixer.stopAllAction();
  }

  get isEnabled(): boolean { return this.enabled; }
  get count(): number { return this.agents.size; }

  dispose(): void {
    for (const agent of this.agents.values()) this.destroyAgent(agent);
    this.agents.clear();
  }
}
