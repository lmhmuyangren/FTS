// 伤员救援系统（Defilade 标志性玩法）：士兵受伤倒地而非立即死亡；
// 医疗兵/队友会前往救治，或用担架拖走；超时未救则阵亡。
import type { SimContext } from './SimContext';
import { CommandType } from './SimContext';
import { Config } from '../core/Config';
import { EntityKind, UnitState } from '../core/Types';
import { isAirKind, isCombatantKind, isInfantryKind, isSupportVehicleKind, isVehicleKind } from '../core/Kinds';

/** wounded 标记：health.hp>0 但处于倒地状态（用 unit.state=9 表示）。 */
export const UNIT_STATE_WOUNDED = 9;
export const UNIT_STATE_RESCUING = 10;

/** 每个伤员的倒计时（用 Float32，按 entityId 索引；0=未受伤）。 */
export class RescueState {
  readonly bleedTimer = new Float32Array(Config.MAX_ENTITIES);
  readonly rescuedBy = new Int32Array(Config.MAX_ENTITIES);
}

/** 受伤事件处理：血量首次低于阈值时进入 wounded，给 20 秒抢救窗口。 */
export function onUnitDamaged(rescue: RescueState, world: SimContext['world'], id: number): void {
  const w = world;
  if (!w.entities.isAlive(id)) return;
  const hp = w.health.hp[id]!;
  const maxHp = Math.max(1, w.health.maxHp[id]!);
  const kind = w.unit.kind[id]!;
  if (!isInfantryKind(kind) && !isVehicleKind(kind)) return; // 建筑 / 工事 / 资源不进入伤员状态
  if (isAirKind(kind) || isSupportVehicleKind(kind)) return; // 直升机与支援载具被击毁即损失，不进入伤员流程
  if (hp <= 0) return;
  if (hp / maxHp < 0.35 && w.unit.state[id] !== UNIT_STATE_WOUNDED) {
    w.unit.state[id] = UNIT_STATE_WOUNDED;
    rescue.bleedTimer[id] = 20;
    w.health.hp[id] = Math.max(1, hp);
  }
}

/** 救援系统每 tick：流血倒计时 + 队友自动施救 + 救治完成恢复行动。 */
export function rescueSystem(ctx: SimContext, rescue: RescueState, dt: number): void {
  const { world, commands } = ctx;
  const { unit, health, transform } = world;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id) || unit.state[id] !== UNIT_STATE_WOUNDED) continue;
    rescue.bleedTimer[id] = rescue.bleedTimer[id]! - dt;
    if (rescue.bleedTimer[id]! <= 0) {
      // 失血过多阵亡
      health.hp[id] = 0;
      continue;
    }
    const rescuer = rescue.rescuedBy[id]!;
    if (rescuer >= 0 && world.entities.isAlive(rescuer)) {
      const dx = transform.px[rescuer]! - transform.px[id]!, dz = transform.pz[rescuer]! - transform.pz[id]!;
      if (dx * dx + dz * dz < 2.5 * 2.5) {
        // 救治完成：恢复 40% 血量并可行动
        health.hp[id] = Math.max(health.hp[id]!, health.maxHp[id]! * 0.4);
        unit.state[id] = UnitState.Idle;
        rescue.bleedTimer[id] = 0;
        rescue.rescuedBy[id] = -1;
        // 施救者若仍处于「救援中」标记（未被移动命令覆盖）则恢复空闲。
        if (unit.state[rescuer] === UNIT_STATE_RESCUING) unit.state[rescuer] = UnitState.Idle;
        world.events.emit('toast', { text: '伤员已被救起', duration: 1.5 });
        continue;
      }
    } else {
      // 寻找同队最近空闲士兵（医疗兵优先，权重 4 倍；其次英雄）
      let best = -1, bestD = 45 * 45;
      for (let r = 0; r < Config.MAX_ENTITIES; r++) {
        if (!world.entities.isAlive(r) || unit.team[r] !== unit.team[id]) continue;
        if (r === id || unit.state[r] === UNIT_STATE_WOUNDED) continue;
        const rk = unit.kind[r]!;
        // 只派可移动的作战单位 / 工程兵施救（建筑不能移动，不能当施救者），含新兵种职业。
        if (!isCombatantKind(rk) && rk !== EntityKind.Worker) continue;
        if (unit.state[r] !== UnitState.Idle && unit.state[r] !== UnitState.Harvesting) continue;
        let d = (transform.px[r]! - transform.px[id]!) ** 2 + (transform.pz[r]! - transform.pz[id]!) ** 2;
        if (rk === EntityKind.Medic) d *= 0.25;
        else if (rk === EntityKind.Hero) d *= 0.6;
        if (d < bestD) { bestD = d; best = r; }
      }
      if (best >= 0) {
        rescue.rescuedBy[id] = best;
        unit.state[best] = UNIT_STATE_RESCUING;
        commands.push(CommandType.Move, [best], transform.px[id]!, transform.pz[id]!);
      }
    }
  }
}
