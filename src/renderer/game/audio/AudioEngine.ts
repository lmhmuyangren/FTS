// 音频引擎：Web Audio API（AudioBuffer + 空间化 PannerNode），无第三方库。
import { SoundBank, type SoundName } from './SoundBank';

export class AudioEngine {
  private ctx: AudioContext | null = null;
  private master: GainNode | null = null;
  private readonly bank = new SoundBank();
  private _volume = 0.5;
  private listenerX = 0; private listenerZ = 0;

  /** 首次用户交互后启动音频上下文。 */
  resume(): void {
    if (!this.ctx) {
      this.ctx = new AudioContext();
      this.master = this.ctx.createGain();
      this.master.gain.value = this._volume;
      this.master.connect(this.ctx.destination);
    }
    if (this.ctx.state === 'suspended') void this.ctx.resume();
  }

  setVolume(v: number): void {
    this._volume = Math.max(0, Math.min(1, v));
    if (this.master) this.master.gain.value = this._volume;
  }
  get volume(): number { return this._volume; }

  /** 更新监听者位置（跟随相机/英雄）用于空间化。 */
  setListener(x: number, z: number): void {
    this.listenerX = x; this.listenerZ = z;
    if (this.ctx && this.ctx.listener.positionX) {
      this.ctx.listener.positionX.value = x;
      this.ctx.listener.positionZ.value = z;
    }
  }

  /** 播放音效（可选世界坐标做空间化）。 */
  play(name: SoundName, x?: number, z?: number): void {
    if (!this.ctx || !this.master) return;
    const ctx = this.ctx;
    const src = ctx.createBufferSource();
    src.buffer = this.bank.get(ctx, name);
    const gain = ctx.createGain();
    gain.gain.value = name === 'explosion' ? 0.6 : 0.35;
    src.connect(gain);
    if (x !== undefined && z !== undefined) {
      const panner = ctx.createPanner();
      panner.panningModel = 'HRTF';
      panner.distanceModel = 'inverse';
      panner.refDistance = 10;
      panner.maxDistance = 100;
      panner.positionX.value = x - this.listenerX;
      panner.positionZ.value = z - this.listenerZ;
      gain.connect(panner); panner.connect(this.master);
    } else {
      gain.connect(this.master);
    }
    src.start();
  }
}
