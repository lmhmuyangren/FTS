// 导航代理：结合 A* 路径跟随 + 局部分离力（简易 RVO）避免单位重叠。
import type { World } from '../core/World';
import { EntityId } from '../core/Types';
import type { SpatialHash } from './SpatialHash';

export class NavAgent {
  /** 局部避障分离力（写入 out 向量），半径内单位互相推开。 */
  static separation(
    world: World, hash: SpatialHash, id: EntityId,
    out: { x: number; z: number }, radius = 2,
  ): void {
    const t = world.transform;
    const x = t.px[id]!, z = t.pz[id]!;
    let sx = 0, sz = 0;
    hash.forEachNear(x, z, radius, (other) => {
      if (other === id || !world.entities.isAlive(other)) return;
      const dx = x - t.px[other]!, dz = z - t.pz[other]!;
      const d2 = dx * dx + dz * dz;
      if (d2 < radius * radius && d2 > 1e-6) {
        const inv = 1 / Math.sqrt(d2);
        sx += dx * inv * (radius - Math.sqrt(d2)) / radius;
        sz += dz * inv * (radius - Math.sqrt(d2)) / radius;
      }
    });
    out.x = sx; out.z = sz;
  }

  /** 沿路径点前进：到达当前点则推进 waypoint，返回是否仍有路点。 */
  static followPath(world: World, id: EntityId, xs: Float32Array, zs: Float32Array, len: number): boolean {
    const t = world.transform, u = world.unit;
    let wp = u.waypoint[id]!;
    if (wp >= len) return false;
    let tx = xs[wp]!, tz = zs[wp]!;
    const dx = tx - t.px[id]!, dz = tz - t.pz[id]!;
    if (dx * dx + dz * dz < 1.5 * 1.5) {
      wp++;
      u.waypoint[id] = wp;
      if (wp >= len) return false;
      tx = xs[wp]!; tz = zs[wp]!;
    }
    return true;
  }
}
