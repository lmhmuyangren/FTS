// preload：通过 contextBridge 暴露白名单 API（存档读写、设置、退出、版本、日志）。
// 全部参数校验 + 路径白名单，禁止任意文件路径。
import { contextBridge, ipcRenderer } from 'electron';

const SAVE_NAME_RE = /^[A-Za-z0-9_-]{1,64}$/;

function validName(name: unknown): name is string {
  return typeof name === 'string' && SAVE_NAME_RE.test(name);
}

const api = {
  async saveGame(name: string, data: string): Promise<boolean> {
    if (!validName(name) || typeof data !== 'string' || data.length > 20_000_000) return false;
    return ipcRenderer.invoke('save:write', name, data) as Promise<boolean>;
  },
  async loadGame(name: string): Promise<string | null> {
    if (!validName(name)) return null;
    return ipcRenderer.invoke('save:read', name) as Promise<string | null>;
  },
  async listSaves(): Promise<string[]> {
    return ipcRenderer.invoke('save:list') as Promise<string[]>;
  },
  async deleteSave(name: string): Promise<boolean> {
    if (!validName(name)) return false;
    return ipcRenderer.invoke('save:delete', name) as Promise<boolean>;
  },
  async getSettings(): Promise<Record<string, unknown>> {
    return ipcRenderer.invoke('settings:get') as Promise<Record<string, unknown>>;
  },
  async setSettings(settings: Record<string, unknown>): Promise<boolean> {
    if (!settings || typeof settings !== 'object' || Array.isArray(settings)) return false;
    try { if (JSON.stringify(settings).length > 65_536) return false; } catch { return false; }
    return ipcRenderer.invoke('settings:set', settings) as Promise<boolean>;
  },
  quit(): void { ipcRenderer.send('app:quit'); },
  async getVersion(): Promise<string> { return ipcRenderer.invoke('app:version') as Promise<string>; },
  openLogs(): void { ipcRenderer.send('app:open-logs'); },
  log(message: string): void {
    if (typeof message !== 'string' || message.length === 0 || message.length > 8192) return;
    void ipcRenderer.invoke('log:write', message);
  },
};

contextBridge.exposeInMainWorld('api', api);
