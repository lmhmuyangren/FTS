// 用户设置：主菜单/暂停/设置界面共享，持久化到 Electron userData/settings.json。
import type { Quality } from '../render/Renderer';
import type { Lang } from './i18n';

export type Difficulty = 'easy' | 'normal' | 'hard';

export interface Settings {
  quality: Quality;
  volume: number;
  language: Lang;
  difficulty: Difficulty;
  faction: string;
  /** 所选地图 ID（arena01 / arena02，见 data/DataLoader.ts MAP_IDS）。 */
  mapId: string;
}

export const DEFAULT_SETTINGS: Settings = {
  quality: 'medium',
  volume: 0.5,
  language: 'zh',
  difficulty: 'normal',
  faction: 'alliance',
  mapId: 'arena01',
};

/** 把主进程返回的任意 JSON 规范化为合法设置（防脏数据/旧版本字段）。 */
export function normalizeSettings(raw: Record<string, unknown> | null | undefined): Settings {
  if (!raw) return { ...DEFAULT_SETTINGS };
  const quality = raw['quality'] === 'low' || raw['quality'] === 'high' ? raw['quality'] : 'medium';
  const language = raw['language'] === 'en' ? 'en' : 'zh';
  const difficulty = raw['difficulty'] === 'easy' || raw['difficulty'] === 'hard' ? raw['difficulty'] : 'normal';
  const v = typeof raw['volume'] === 'number' ? raw['volume'] : DEFAULT_SETTINGS.volume;
  const volume = Number.isFinite(v) ? Math.max(0, Math.min(1, v)) : DEFAULT_SETTINGS.volume;
  const faction = typeof raw['faction'] === 'string' && raw['faction'].length <= 32 ? raw['faction'] : 'alliance';
  const mapId = typeof raw['mapId'] === 'string' && /^[A-Za-z0-9_-]{1,32}$/.test(raw['mapId']) ? raw['mapId'] : DEFAULT_SETTINGS.mapId;
  return { quality, volume, language, difficulty, faction, mapId };
}
