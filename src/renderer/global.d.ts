// preload 暴露的 window.api 类型（白名单 API，渲染进程只依赖此契约）。
import type { SaveApi } from './game/save/SaveManager';

export interface AppApi extends SaveApi {
  getSettings(): Promise<Record<string, unknown>>;
  setSettings(settings: Record<string, unknown>): Promise<boolean>;
  quit(): void;
  getVersion(): Promise<string>;
  openLogs(): void;
  log(message: string): void;
}

declare global {
  interface Window { api?: AppApi }
}

export {};
