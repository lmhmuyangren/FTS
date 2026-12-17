// 建造系统：工人走到工地 → 切回 Constructing → 推进进度；完成后建筑可生产。
import type { SimContext } from './SimContext';
import { UnitState, EntityKind } from '../core/Types';
import { Config } from '../core/Config';
import { defForKind } from '../data/DataLoader';

/** 工人距工地中心小于该值即可施工。 */
const BUILD_RADIUS_SQ = 5 * 5;

export function constructionSystem(ctx: SimContext): void {
  const { world, paths } = ctx;
  const { construction, unit, transform, health } = world;
  const dt = Config.FIXED_DT;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id) || construction.completed[id] === 1 || construction.buildTime[id]! <= 0) continue;
    const builder = construction.builder[id]!;
    let working = false;
    if (world.entities.isAlive(builder)) {
      const dx = transform.px[builder]! - transform.px[id]!, dz = transform.pz[builder]! - transform.pz[id]!;
      if (dx * dx + dz * dz < BUILD_RADIUS_SQ) {
        working = true;
        // 到达工地：从 Moving 恢复为 Constructing，并停掉移动意图。
        unit.hasMove[builder] = 0; unit.flowMode[builder] = 0;
        unit.state[builder] = UnitState.Constructing;
        paths[builder]!.length = 0;
        // 建造者面向工地
        transform.yaw[builder] = Math.atan2(transform.px[id]! - transform.px[builder]!,
          transform.pz[id]! - transform.pz[builder]!);
      } else {
        // 未到达：持续导航到工地（路径由下一 tick NavigationSystem 生成，勿在此清空）。
        if (unit.hasMove[builder] !== 1 || unit.state[builder] !== UnitState.Moving) {
          unit.hasMove[builder] = 1;
          unit.moveX[builder] = transform.px[id]!; unit.moveZ[builder] = transform.pz[id]!;
          unit.state[builder] = UnitState.Moving;
          unit.repathTimer[builder] = 0;
        }
      }
    }
    if (!working) continue;
    construction.progress[id] = construction.progress[id]! + dt;
    if (construction.progress[id]! >= construction.buildTime[id]!) {
      construction.completed[id] = 1;
      const def = defForKind(world, construction.buildKind[id]! as EntityKind);
      if (def) health.set(id, def.hp, def.armorType);
      unit.state[id] = UnitState.Idle;
      // 完工后释放建造者，否则工人会一直卡在 Constructing。
      if (world.entities.isAlive(builder)) {
        unit.state[builder] = UnitState.Idle;
        unit.hasMove[builder] = 0;
        unit.flowMode[builder] = 0;
        paths[builder]!.length = 0;
      }
      world.events.emit('toast', { text: '建筑完工', duration: 1.5 });
    }
  }
}
