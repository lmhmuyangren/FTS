// 音频系统：消费事件，驱动音频引擎播放空间化音效（事件解耦，不在热路径创建音频节点）。
import type { World } from '../core/World';
import type { AudioEngine } from '../audio/AudioEngine';

export function audioSystem(world: World, audio: AudioEngine): void {
  // 事件驱动：一次性订阅，系统本体的 tick 仅做状态同步（音量渐变等）。
  // 事件订阅在 Game 初始化时通过 bindAudioEvents 完成。
  void world; void audio;
}

export function bindAudioEvents(world: World, audio: AudioEngine): void {
  world.events.on('unit:damaged', () => audio.play('hit'));
  world.events.on('unit:died', () => audio.play('explosion'));
  world.events.on('build:placed', () => audio.play('build'));
  world.events.on('toast', () => audio.play('notify'));
}
