// 视锥剔除：从 Three.js 相机提取 6 个平面，测试包围球是否可见。
import * as THREE from 'three';
import { Vec3Like } from '../core/Types';

export class Frustum {
  private readonly planes: THREE.Plane[] = [
    new THREE.Plane(), new THREE.Plane(), new THREE.Plane(),
    new THREE.Plane(), new THREE.Plane(), new THREE.Plane(),
  ];
  private readonly m = new THREE.Matrix4();
  private readonly sphere = new THREE.Sphere();

  /** 从投影*视图矩阵提取平面（Three.js 标准算法）。 */
  setFromProjectionView(matrix: THREE.Matrix4): void {
    this.m.copy(matrix);
    const me = this.m.elements, p = this.planes;
    // 列主序：行 i 的元素为 me[i], me[i+4], me[i+8], me[i+12]
    const set = (plane: THREE.Plane, a: number, b: number, c: number, d: number): void => {
      const inv = 1 / Math.hypot(a, b, c);
      plane.normal.set(a * inv, b * inv, c * inv);
      plane.constant = d * inv;
    };
    set(p[0]!, me[3]! + me[0]!, me[7]! + me[4]!, me[11]! + me[8]!, me[15]! + me[12]!);
    set(p[1]!, me[3]! - me[0]!, me[7]! - me[4]!, me[11]! - me[8]!, me[15]! - me[12]!);
    set(p[2]!, me[3]! + me[1]!, me[7]! + me[5]!, me[11]! + me[9]!, me[15]! + me[13]!);
    set(p[3]!, me[3]! - me[1]!, me[7]! - me[5]!, me[11]! - me[9]!, me[15]! - me[13]!);
    set(p[4]!, me[3]! + me[2]!, me[7]! + me[6]!, me[11]! + me[10]!, me[15]! + me[14]!);
    set(p[5]!, me[3]! - me[2]!, me[7]! - me[6]!, me[11]! - me[10]!, me[15]! - me[14]!);
  }

  /** 包围球可见性测试（复用内部 Sphere，零分配）。 */
  intersectsSphere(pos: Vec3Like, radius: number): boolean {
    this.sphere.center.set(pos.x, pos.y, pos.z);
    this.sphere.radius = radius;
    for (let i = 0; i < 6; i++) {
      if (this.planes[i]!.distanceToPoint(this.sphere.center) < -radius) return false;
    }
    return true;
  }
}
