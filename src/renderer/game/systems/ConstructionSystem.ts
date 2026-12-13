// 建造系统：工人推进建造进度，完成后转为正常建筑。
import type { SimContext } from './SimContext';
import { UnitState, EntityKind } from '../core/Types';
import { Config } from '../core/Config';
import { defForKind } from '../data/DataLoader';

export function constructionSystem(ctx: SimContext): void {
  const { world } = ctx;
  const { construction, unit, transform, health } = world;
  const dt = Config.FIXED_DT;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id) || construction.completed[id] === 1 || construction.buildTime[id]! <= 0) continue;
    const builder = construction.builder[id]!;
    let working = false;
    if (world.entities.isAlive(builder) && unit.state[builder] === UnitState.Constructing) {
      const dx = transform.px[builder]! - transform.px[id]!, dz = transform.pz[builder]! - transform.pz[id]!;
      if (dx * dx + dz * dz < 25) {
        working = true;
        // 建造者面向工地
        unit.moveX[builder] = transform.px[id]!; unit.moveZ[builder] = transform.pz[id]!;
      } else {
        unit.hasMove[builder] = 1; unit.moveX[builder] = transform.px[id]!; unit.moveZ[builder] = transform.pz[id]!;
        unit.state[builder] = UnitState.Moving;
      }
    }
    if (!working) continue;
    construction.progress[id] = construction.progress[id]! + dt;
    if (construction.progress[id]! >= construction.buildTime[id]!) {
      construction.completed[id] = 1;
      const def = defForKind(world, construction.buildKind[id]! as EntityKind);
      if (def) health.set(id, def.hp, def.armorType);
      unit.state[id] = UnitState.Idle;
      world.events.emit('toast', { text: '建筑完工', duration: 1.5 });
    }
  }
}
