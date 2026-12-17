// 输入管理器：集中维护键鼠状态（按下/持续/抬起）、鼠标坐标与滚轮，供各控制器读取。
export class InputManager {
  readonly keys = new Set<string>();
  readonly justPressed = new Set<string>();
  readonly justReleased = new Set<string>();
  mouseX = 0; mouseY = 0;
  mouseDX = 0; mouseDY = 0;
  wheel = 0;
  leftDown = false; rightDown = false; middleDown = false;
  leftJust = false; rightJust = false; leftUp = false; rightUp = false;
  middleJust = false;
  pointerLocked = false;
  /** 由 Game 在切换模式时设置：英雄行动模式下禁用 RTS 框选。 */
  heroModeActive = false;

  attach(canvas: HTMLCanvasElement): void {
    window.addEventListener('keydown', (e) => {
      if (!this.keys.has(e.code)) this.justPressed.add(e.code);
      this.keys.add(e.code);
      if (['Space', 'Tab', 'F1', 'F3', 'F11', 'Escape', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code)) e.preventDefault();
    });
    window.addEventListener('keyup', (e) => {
      this.keys.delete(e.code); this.justReleased.add(e.code);
    });
    canvas.addEventListener('mousemove', (e) => {
      // Pointer Lock 下 clientX/Y 固定，必须用 movementX/Y 才能得到相对位移。
      if (document.pointerLockElement === canvas) {
        this.mouseDX = e.movementX;
        this.mouseDY = e.movementY;
      } else {
        this.mouseDX = e.clientX - this.mouseX;
        this.mouseDY = e.clientY - this.mouseY;
      }
      this.mouseX = e.clientX; this.mouseY = e.clientY;
    });
    canvas.addEventListener('mousedown', (e) => {
      if (e.button === 0) { this.leftDown = true; this.leftJust = true; }
      if (e.button === 2) { this.rightDown = true; this.rightJust = true; }
      if (e.button === 1) { this.middleDown = true; this.middleJust = true; }
    });
    window.addEventListener('mouseup', (e) => {
      if (e.button === 0) { this.leftDown = false; this.leftUp = true; }
      if (e.button === 2) { this.rightDown = false; this.rightUp = true; }
      if (e.button === 1) this.middleDown = false;
    });
    canvas.addEventListener('wheel', (e) => { this.wheel += e.deltaY; e.preventDefault(); }, { passive: false });
    canvas.addEventListener('contextmenu', (e) => e.preventDefault());
    document.addEventListener('pointerlockchange', () => {
      this.pointerLocked = document.pointerLockElement === canvas;
    });
  }

  /** 每帧末调用：清理 just* 状态。 */
  endFrame(): void {
    this.justPressed.clear(); this.justReleased.clear();
    this.leftJust = false; this.rightJust = false; this.leftUp = false; this.rightUp = false;
    this.middleJust = false; this.wheel = 0;
    this.mouseDX = 0; this.mouseDY = 0;
  }

  down(code: string): boolean { return this.keys.has(code); }
  pressed(code: string): boolean { return this.justPressed.has(code); }
  released(code: string): boolean { return this.justReleased.has(code); }
}
