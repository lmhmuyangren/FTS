// 音效库：程序化生成 AudioBuffer（无需外部音频文件），按名取用。
export type SoundName = 'hit' | 'explosion' | 'build' | 'notify' | 'shoot' | 'select';

export class SoundBank {
  private readonly buffers = new Map<SoundName, AudioBuffer>();

  get(ctx: AudioContext, name: SoundName): AudioBuffer {
    const cached = this.buffers.get(name);
    if (cached) return cached;
    const dur = name === 'explosion' ? 0.5 : name === 'build' ? 0.3 : 0.15;
    const rate = ctx.sampleRate;
    const buf = ctx.createBuffer(1, Math.floor(rate * dur), rate);
    const data = buf.getChannelData(0);
    for (let i = 0; i < data.length; i++) {
      const t = i / rate;
      const env = Math.exp(-t * (name === 'explosion' ? 6 : 18));
      let sample = 0;
      if (name === 'explosion') sample = (Math.sin(t * 90) + Math.sin(t * 47) * 0.5) * 0.5;
      else if (name === 'hit') sample = Math.sin(t * 300) * 0.4;
      else if (name === 'shoot') sample = Math.sin(t * 220) * 0.5;
      else if (name === 'build') sample = Math.sin(t * 160 + Math.sin(t * 30)) * 0.3;
      else sample = Math.sin(t * 520) * 0.3; // notify / select
      data[i] = sample * env;
    }
    this.buffers.set(name, buf);
    return buf;
  }
}
