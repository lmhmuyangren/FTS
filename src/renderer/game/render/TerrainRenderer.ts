// 地形渲染：256x256 高度图网格 + 程序化顶点色；可选切换到真实 PBR 摄影测量贴图。
import * as THREE from 'three';
import type { Grid } from '../nav/Grid';
import { Config } from '../core/Config';
import { buildPbrMaterial, type PbrSet } from './PbrMaterials';

export class TerrainRenderer {
  readonly mesh: THREE.Mesh;
  private readonly geometry: THREE.PlaneGeometry;
  private readonly fallbackMaterial: THREE.MeshStandardMaterial;

  constructor(private readonly grid: Grid) {
    const size = Config.GRID_SIZE * Config.CELL_SIZE;
    this.geometry = new THREE.PlaneGeometry(size, size, Config.GRID_SIZE - 1, Config.GRID_SIZE - 1);
    this.geometry.rotateX(-Math.PI / 2);
    const pos = this.geometry.attributes['position'] as THREE.BufferAttribute;
    const colors = new Float32Array(pos.count * 3);
    const c = new THREE.Color();
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), z = pos.getZ(i);
      const h = grid.heightAt(x, z);
      pos.setY(i, h);
      // 高度分层着色：低=草绿, 中=土黄, 高=灰岩
      if (h < 0) c.setHex(0x2e5a2e);
      else if (h < 1.5) c.setHex(0x3a6b35);
      else if (h < 3) c.setHex(0x6b6a3a);
      else c.setHex(0x777777);
      const shade = 0.85 + grid.slope[grid.index(grid.worldToCellX(x), grid.worldToCellZ(z))]! * 0.1;
      colors[i * 3] = c.r * shade; colors[i * 3 + 1] = c.g * shade; colors[i * 3 + 2] = c.b * shade;
    }
    this.geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    this.geometry.computeVertexNormals();
    this.fallbackMaterial = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, metalness: 0 });
    this.mesh = new THREE.Mesh(this.geometry, this.fallbackMaterial);
    this.mesh.receiveShadow = true;
    this.mesh.name = 'terrain';
  }

  /** 接入真实 PBR 贴图（至少 diffuse 成功才替换）。 */
  applyPbr(set: PbrSet | null): boolean {
    if (!set || !set.map) return false;
    const next = buildPbrMaterial(set);
    (this.mesh.material as THREE.Material).dispose();
    this.mesh.material = next;
    return true;
  }

  /** 回退到程序化顶点色（贴图不可用时使用）。 */
  useFallback(): void {
    if (this.mesh.material !== this.fallbackMaterial) this.mesh.material = this.fallbackMaterial;
  }

  dispose(): void {
    this.geometry.dispose();
    (this.mesh.material as THREE.Material).dispose();
    this.fallbackMaterial.dispose();
  }
}
