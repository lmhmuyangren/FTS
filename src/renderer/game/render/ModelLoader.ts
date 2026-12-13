// 写实模型加载器：异步加载 Blender 导出的 GLB（士兵/道具），缺失时回退程序化几何。
// 每个模型带骨骼动画片段（idle/walk/run/shoot/hit/die），供 AnimationMixer 播放。
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import type { EntityKind } from '../core/Types';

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
  props: Map<string, LoadedModel>;
}

const MODEL_PATHS: Record<string, string> = {
  soldier: 'assets/models/soldier.glb',
  worker: 'assets/models/worker.glb',
  hero: 'assets/models/hero.glb',
};

/** 异步加载全部 GLB，返回加载进度（0..1）。失败的模型为 null，调用方回退程序化几何。 */
export async function loadModels(
  onProgress?: (ratio: number, label: string) => void,
): Promise<ModelLibrary> {
  const loader = new GLTFLoader();
  const lib: ModelLibrary = { soldier: null, worker: null, hero: null, props: new Map() };
  const entries = Object.entries(MODEL_PATHS);
  let done = 0;
  for (const [key, path] of entries) {
    try {
      const gltf = await loader.loadAsync(path);
      const model = toLoadedModel(gltf);
      if (key === 'soldier') lib.soldier = model;
      else if (key === 'worker') lib.worker = model;
      else if (key === 'hero') lib.hero = model;
    } catch (e) {
      console.warn(`模型 ${path} 加载失败，使用程序化几何回退:`, e);
    }
    done++;
    onProgress?.(done / entries.length, `加载模型 ${key}`);
  }
  return lib;
}

function toLoadedModel(gltf: { scene: THREE.Group; animations: THREE.AnimationClip[] }): LoadedModel {
  let skeleton: THREE.Skeleton | null = null;
  gltf.scene.traverse((obj) => {
    if ((obj as THREE.SkinnedMesh).isSkinnedMesh) skeleton = (obj as THREE.SkinnedMesh).skeleton;
  });
  return { scene: gltf.scene, animations: gltf.animations, skeleton };
}

/** 按单位类型选模型。 */
export function modelForKind(lib: ModelLibrary, kind: EntityKind): LoadedModel | null {
  if (kind === 4) return lib.hero ?? lib.soldier;   // Hero
  if (kind === 1) return lib.worker ?? lib.soldier; // Worker
  if (kind === 2 || kind === 3) return lib.soldier; // Soldier / Tank(临时)
  return null;
}

/** 克隆模型（SkinnedMesh 需 SkeletonUtils.clone 才能正确共享骨架）。 */
export function cloneModel(model: LoadedModel): THREE.Group {
  const clone = model.scene.clone(true);
  // 重新绑定骨骼：clone(true) 会复制骨骼对象，需重映射。
  const sourceBones: THREE.Bone[] = [];
  const cloneBones: THREE.Bone[] = [];
  model.scene.traverse((o) => { if ((o as THREE.Bone).isBone) sourceBones.push(o as THREE.Bone); });
  clone.traverse((o) => { if ((o as THREE.Bone).isBone) cloneBones.push(o as THREE.Bone); });
  const map = new Map<THREE.Bone, THREE.Bone>();
  for (let i = 0; i < sourceBones.length; i++) map.set(sourceBones[i]!, cloneBones[i]!);
  clone.traverse((o) => {
    const sm = o as THREE.SkinnedMesh;
    if (sm.isSkinnedMesh && sm.skeleton) {
      sm.bind(sm.skeleton, sm.bindMatrix);
      sm.skeleton.bones = sm.skeleton.bones.map((b) => map.get(b) ?? b);
    }
  });
  return clone;
}
