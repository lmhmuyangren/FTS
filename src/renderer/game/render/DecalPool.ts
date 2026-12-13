// 贴花池：命令指示（移动点/攻击标记）与建造幽灵预览，用少量 Mesh 复用。
import * as THREE from 'three';

const MAX_DECALS = 64;

export class DecalPool {
  readonly group = new THREE.Group();
  private readonly rings: THREE.Mesh[] = [];
  private cursor = 0;
  private readonly geo = new THREE.RingGeometry(0.8, 1.2, 16);
  private readonly mat: THREE.MeshBasicMaterial;

  constructor() {
    this.mat = new THREE.MeshBasicMaterial({ color: 0x00ff88, side: THREE.DoubleSide, transparent: true, opacity: 0.8, depthWrite: false });
    for (let i = 0; i < MAX_DECALS; i++) {
      const m = new THREE.Mesh(this.geo, this.mat.clone());
      m.rotation.x = -Math.PI / 2;
      m.visible = false;
      this.rings.push(m);
      this.group.add(m);
    }
  }

  /** 显示一个命令指示环。 */
  mark(x: number, y: number, z: number, color: number, size = 1): void {
    const m = this.rings[this.cursor]!;
    this.cursor = (this.cursor + 1) % MAX_DECALS;
    m.position.set(x, y + 0.1, z);
    m.scale.set(size, size, size);
    (m.material as THREE.MeshBasicMaterial).color.setHex(color);
    m.visible = true;
    m.userData['life'] = 0.8;
  }

  update(dt: number): void {
    for (const m of this.rings) {
      if (!m.visible) continue;
      const life = (m.userData['life'] as number) - dt;
      m.userData['life'] = life;
      (m.material as THREE.MeshBasicMaterial).opacity = Math.max(0, life) / 0.8;
      if (life <= 0) m.visible = false;
    }
  }

  dispose(): void {
    this.geo.dispose(); this.mat.dispose();
    for (const m of this.rings) (m.material as THREE.Material).dispose();
  }
}
