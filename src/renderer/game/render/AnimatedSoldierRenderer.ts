// 写实士兵渲染：GLB 骨骼模型 + AnimationMixer 播放动作，按实体状态切换 clip。
// 仅在「英雄模式/近景单位」使用（InstancedMesh 仍负责远景大批量单位，保证性能）。
import * as THREE from 'three';
import type { World } from '../core/World';
import type { EntityId } from '../core/Types';
import { UnitState } from '../core/Types';
import { cloneModel, type LoadedModel, type ModelLibrary } from './ModelLoader';

interface Agent {
  group: THREE.Group;
  mixer: THREE.AnimationMixer;
  actions: Map<string, THREE.AnimationAction>;
  current: string;
}

/** 动画状态映射：根据 ECS 状态选择 clips。 */
function clipForState(state: number, speed: number): string {
  if (state === UnitState.Moving && speed > 5) return 'run';
  if (state === UnitState.Moving) return 'walk';
  if (state === UnitState.Attacking || state === UnitState.AttackMove) return 'shoot';
  if (state === 9) return 'hit';   // UNIT_STATE_WOUNDED
  if (state === UnitState.Dead) return 'die';
  return 'idle';
}

export class AnimatedSoldierRenderer {
  readonly group = new THREE.Group();
  private readonly agents = new Map<EntityId, Agent>();
  private enabled = false;

  constructor(private readonly models: ModelLibrary) {}

  /** 近景实体列表（由外部按距离传入），为其创建/更新带动画模型。 */
  update(
    world: World,
    camera: THREE.Camera,
    dt: number,
    alpha: number,
    nearIds: readonly EntityId[],
    model: LoadedModel | null,
  ): void {
    if (!model) return;
    this.enabled = true;
    const live = new Set<EntityId>(nearIds);
    const { transform, unit, velocity } = world;
    for (const id of nearIds) {
      if (!world.entities.isAlive(id)) { live.delete(id); continue; }
      let agent = this.agents.get(id);
      if (!agent) {
        const group = cloneModel(model);
        group.traverse((o) => {
          const m = o as THREE.Mesh;
          if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; }
        });
        const mixer = new THREE.AnimationMixer(group);
        const actions = new Map<string, THREE.AnimationAction>();
        for (const clip of model.animations) actions.set(clip.name, mixer.clipAction(clip));
        agent = { group, mixer, actions, current: '' };
        this.agents.set(id, agent);
        this.group.add(group);
      }
      // 位置插值
      const x = transform.prevX[id]! + (transform.px[id]! - transform.prevX[id]!) * alpha;
      const y = transform.prevY[id]! + (transform.py[id]! - transform.prevY[id]!) * alpha;
      const z = transform.prevZ[id]! + (transform.pz[id]! - transform.prevZ[id]!) * alpha;
      agent.group.position.set(x, y, z);
      agent.group.rotation.y = transform.yaw[id]!;
      // 动画切换
      const speed = Math.hypot(velocity.vx[id]!, velocity.vz[id]!);
      const clip = clipForState(unit.state[id]!, speed);
      if (clip !== agent.current) {
        const next = agent.actions.get(clip);
        const prev = agent.actions.get(agent.current);
        if (prev) prev.fadeOut(0.2);
        if (next) { next.reset().fadeIn(0.2).play(); }
        agent.current = clip;
      }
      agent.mixer.update(dt);
    }
    // 移除不再近景的实体
    for (const [id, agent] of this.agents) {
      if (live.has(id)) continue;
      this.group.remove(agent.group);
      this.agents.delete(id);
    }
  }

  get isEnabled(): boolean { return this.enabled; }
  get count(): number { return this.agents.size; }

  dispose(): void {
    for (const agent of this.agents.values()) {
      this.group.remove(agent.group);
      agent.mixer.stopAllAction();
    }
    this.agents.clear();
  }
}
