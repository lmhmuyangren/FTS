// 主循环：固定步长 dt=1/30s，累积器 + 最多 5 次追帧，渲染用 alpha 插值，rAF 驱动，失焦暂停。
export class GameLoop {
  private lastTime = 0;
  private raf = 0;
  private running = false;
  /** 失焦暂停。 */
  focusPaused = false;

  constructor(
    private readonly onTick: () => void,
    private readonly onRender: (dt: number, alpha: number) => void,
    private readonly onSyncTime: (realDt: number) => number,
    /** 读取 Time 计算出的插值系数（0..1）。 */
    private readonly getAlpha: () => number = () => 0,
  ) {}

  start(): void {
    if (this.running) return;
    this.running = true;
    this.lastTime = performance.now();
    const frame = (now: number): void => {
      if (!this.running) return;
      const realDt = Math.min(0.1, (now - this.lastTime) / 1000);
      this.lastTime = now;
      if (!this.focusPaused) {
        const steps = this.onSyncTime(realDt);
        for (let i = 0; i < steps; i++) this.onTick();
      }
      // 始终把最新的插值系数传给渲染（暂停时为 0，避免画面抖动）。
      this.onRender(realDt, this.getAlpha());
      this.raf = requestAnimationFrame(frame);
    };
    this.raf = requestAnimationFrame(frame);
  }

  stop(): void { this.running = false; cancelAnimationFrame(this.raf); }
}
