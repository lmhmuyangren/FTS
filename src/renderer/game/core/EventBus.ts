// 强类型事件总线：emit/on/off 不产生临时对象（监听器数组预分配、原地移除）。
import { GameEventKey, GameEventMap } from './Types';

type Handler<K extends GameEventKey> = (payload: GameEventMap[K]) => void;

export class EventBus {
  private readonly handlers = new Map<GameEventKey, Handler<GameEventKey>[]>();

  on<K extends GameEventKey>(key: K, fn: Handler<K>): void {
    let list = this.handlers.get(key);
    if (!list) { list = []; this.handlers.set(key, list); }
    list.push(fn as Handler<GameEventKey>);
  }

  off<K extends GameEventKey>(key: K, fn: Handler<K>): void {
    const list = this.handlers.get(key);
    if (!list) return;
    const i = list.indexOf(fn as Handler<GameEventKey>);
    if (i >= 0) { list[i] = list[list.length - 1]!; list.pop(); }
  }

  emit<K extends GameEventKey>(key: K, payload: GameEventMap[K]): void {
    const list = this.handlers.get(key);
    if (!list) return;
    for (let i = 0; i < list.length; i++) (list[i] as Handler<K>)(payload);
  }

  clear(): void { this.handlers.clear(); }
}
