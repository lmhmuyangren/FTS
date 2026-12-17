// 道具渲染：把确定性布局中的 Poly Haven 摄影测量道具放到地形上。
// 道具不是 ECS 实体（不参与模拟），只做静态场景渲染；缺失模型时用低模占位，
// 保证任何情况下地图障碍都能被玩家看见。
import * as THREE from 'three';
import type { Grid } from '../nav/Grid';
import { cloneModel, type ModelLibrary } from './ModelLoader';
import type { PropPlacement } from './PropLayout';

const _box = new THREE.Box3();
const _size = new THREE.Vector3();

export class PropRenderer {
  readonly group = new THREE.Group();
  private layout: readonly PropPlacement[] = [];
  private readonly fallbackMaterials = new Map<string, THREE.MeshStandardMaterial>();

  constructor(
    private readonly grid: Grid,
    private readonly models: ModelLibrary,
  ) {
    this.group.name = 'props';
  }

  setLayout(layout: readonly PropPlacement[]): void {
    this.layout = layout;
    this.rebuild();
  }

  get count(): number { return this.layout.length; }

  private rebuild(): void {
    for (const child of [...this.group.children]) {
      // 占位体几何是每次新建的，重建时释放；GLB 克隆共享模板几何，不销毁。
      if (child.name.startsWith('prop-fallback:')) (child as THREE.Mesh).geometry?.dispose();
      this.group.remove(child);
    }
    for (const p of this.layout) {
      const model = this.models.props.get(p.model);
      if (!model) {
        this.addFallback(p);
        continue;
      }
      const obj = cloneModel(model);
      _box.setFromObject(obj);
      _box.getSize(_size);
      const footprint = Math.max(_size.x, _size.z, 0.001);
      const scale = p.diameter / footprint;
      obj.scale.setScalar(scale);
      obj.rotation.y = p.yaw;
      const ground = this.grid.heightAt(p.x, p.z) + 0.02;
      obj.position.set(p.x, ground - _box.min.y * scale, p.z);
      obj.traverse((o) => {
        const m = o as THREE.Mesh;
        if (m.isMesh) {
          m.castShadow = true;
          m.receiveShadow = true;
        }
      });
      obj.name = `prop:${p.model}`;
      this.group.add(obj);
    }
  }

  /** 模型缺失时的占位体：颜色区分掩体与杂物，保证碰撞边界可视。 */
  private addFallback(p: PropPlacement): void {
    const color = p.cover ? 0x777469 : p.model.includes('crate') ? 0x6d5436 : 0x4a4a44;
    let mat = this.fallbackMaterials.get(p.model);
    if (!mat) {
      mat = new THREE.MeshStandardMaterial({ color, roughness: 0.92, metalness: 0 });
      this.fallbackMaterials.set(p.model, mat);
    }
    const geom = p.cover
      ? new THREE.BoxGeometry(p.diameter, p.diameter * 0.42, p.diameter * 0.7)
      : new THREE.CylinderGeometry(p.diameter * 0.4, p.diameter * 0.45, p.diameter * 0.55, 10);
    const mesh = new THREE.Mesh(geom, mat);
    mesh.position.set(p.x, this.grid.heightAt(p.x, p.z) + p.diameter * 0.2, p.z);
    mesh.rotation.y = p.yaw;
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    mesh.name = `prop-fallback:${p.model}`;
    this.group.add(mesh);
  }

  dispose(): void {
    for (const child of [...this.group.children]) {
      // 克隆体共享 GLB 的 geometry/material，不能在此销毁；只释放占位体资源。
      const m = child as THREE.Mesh;
      if (child.name.startsWith('prop-fallback:')) m.geometry?.dispose();
      this.group.remove(child);
    }
    for (const m of this.fallbackMaterials.values()) m.dispose();
    this.fallbackMaterials.clear();
  }
}
