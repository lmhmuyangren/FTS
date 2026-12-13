// 仿真时钟：固定步长累积器 + alpha 插值系数。
import { Config } from './Config';

export class Time {
  /** 仿真累计时间（秒）。 */
  simTime = 0;
  /** 当前 tick 的帧号。 */
  tick = 0;
  /** 渲染插值系数 [0,1]。 */
  alpha = 0;
  /** 真实时间（秒），用于 UI 动画。 */
  realTime = 0;
  paused = false;

  private accumulator = 0;

  /** 投喂真实经过时间（秒），返回本帧应执行的 tick 数。 */
  advance(realDt: number): number {
    this.realTime += realDt;
    if (this.paused) { this.alpha = 0; return 0; }
    this.accumulator += realDt;
    let steps = 0;
    while (this.accumulator >= Config.FIXED_DT && steps < Config.MAX_CATCHUP_TICKS) {
      this.accumulator -= Config.FIXED_DT;
      steps++;
    }
    // 防止积压：超过最大追帧数则丢弃余量，避免死亡螺旋。
    if (this.accumulator > Config.FIXED_DT * Config.MAX_CATCHUP_TICKS) this.accumulator = 0;
    this.alpha = this.accumulator / Config.FIXED_DT;
    return steps;
  }

  onTick(): void { this.simTime += Config.FIXED_DT; this.tick++; }
}
