// 存档管理：通过 preload 白名单 API 保存/读取快照（无 Electron 时用 localStorage 兜底）。
import type { GameSnapshot } from './SnapshotSerializer';
import { serialize, deserialize } from './SnapshotSerializer';
import type { World } from '../core/World';

export interface SaveApi {
  saveGame(name: string, data: string): Promise<boolean>;
  loadGame(name: string): Promise<string | null>;
  listSaves(): Promise<string[]>;
  deleteSave(name: string): Promise<boolean>;
}

declare global {
  interface Window { api?: SaveApi; }
}

export class SaveManager {
  constructor(private readonly api: SaveApi | undefined = typeof window !== 'undefined' ? window.api : undefined) {}

  async save(name: string, world: World, simTime: number, tick: number): Promise<boolean> {
    const snap = serialize(world, simTime, tick);
    const json = JSON.stringify(snap);
    if (this.api) return this.api.saveGame(name, json);
    try { localStorage.setItem(`rts-save-${name}`, json); return true; } catch { return false; }
  }

  async load(name: string, world: World): Promise<{ simTime: number; tick: number } | null> {
    let json: string | null = null;
    if (this.api) json = await this.api.loadGame(name);
    else { try { json = localStorage.getItem(`rts-save-${name}`); } catch { /* ignore */ } }
    if (!json) return null;
    try {
      const snap = JSON.parse(json) as GameSnapshot;
      deserialize(world, snap);
      return { simTime: snap.simTime, tick: snap.tick };
    } catch (e) { console.error('读档失败', e); return null; }
  }

  async list(): Promise<string[]> {
    if (this.api) return this.api.listSaves();
    const names: string[] = [];
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key?.startsWith('rts-save-')) names.push(key.slice('rts-save-'.length));
      }
    } catch { /* ignore */ }
    return names;
  }

  async delete(name: string): Promise<boolean> {
    if (this.api) return this.api.deleteSave(name);
    try { localStorage.removeItem(`rts-save-${name}`); return true; } catch { return false; }
  }
}
