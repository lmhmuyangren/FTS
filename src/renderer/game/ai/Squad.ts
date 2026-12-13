// 部队编组：按编队槽位分配目标点，进行集结与总攻。
import type { World } from '../core/World';
import { EntityId } from '../core/Types';
import { formationSlot, FormationType } from '../nav/Formation';
import { Vec3 } from '../math/Vec3';

const slot = new Vec3();

export class Squad {
  readonly members: EntityId[] = [];
  /** 编队目标点。 */
  targetX = 0;
  targetZ = 0;
  /** 0=集结,1=进攻。 */
  mode = 0;

  add(id: EntityId): void { if (this.members.length < 60) this.members.push(id); }

  /** 给成员分配队形目标（写入 world.unit.moveX/moveZ）。 */
  assignFormation(world: World, cx: number, cz: number, yaw: number): void {
    const n = this.members.length;
    for (let i = 0; i < n; i++) {
      const id = this.members[i]!;
      if (!world.entities.isAlive(id)) continue;
      formationSlot(slot, FormationType.Grid, i, n, cx, cz, yaw, 2.5);
      world.unit.moveX[id] = slot.x;
      world.unit.moveZ[id] = slot.z;
      world.unit.hasMove[id] = 1;
    }
  }
}
