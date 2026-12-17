// 主菜单 / 设置 / 暂停 / 胜负结算界面。
import React from 'react';
import type { Game, GameOptions } from '../core/Game';
import type { Quality } from '../render/Renderer';
import { MAP_IDS } from '../data/DataLoader';
import { t, type Lang } from './i18n';
import type { Settings } from './Settings';

interface Props {
  game: Game;
  lang: Lang;
  setLang: (l: Lang) => void;
  settings: Settings;
  onSettings: (patch: Partial<Settings>) => void;
  getOptions: () => GameOptions;
  onStart: (o: GameOptions) => void;
  onQuit: () => void;
  phase: 'menu' | 'settings' | 'playing' | 'paused' | 'over';
  setPhase: (p: 'menu' | 'settings' | 'playing' | 'paused' | 'over') => void;
  winner: number | null;
}

export const GameMenu: React.FC<Props> = ({
  game, lang, setLang, settings, onSettings, getOptions, onStart, onQuit, phase, setPhase, winner,
}) => {
  if (phase === 'playing') return null;

  if (phase === 'over') {
    return (
      <div className="overlay">
        <div className="menu-panel">
          <h1 className={winner === 1 ? 'victory' : 'defeat'}>{t(lang, winner === 1 ? 'game.victory' : 'game.defeat')}</h1>
          <button onClick={() => onStart(getOptions())}>{t(lang, 'game.continue')}</button>
          <button onClick={() => setPhase('menu')}>{t(lang, 'game.menu')}</button>
        </div>
      </div>
    );
  }

  if (phase === 'paused') {
    return (
      <div className="overlay">
        <div className="menu-panel">
          <h1>{t(lang, 'pause.title')}</h1>
          <button onClick={() => { game.setPaused(false); setPhase('playing'); }}>{t(lang, 'pause.resume')}</button>
          <button onClick={() => { void game.save('autosave').then((ok) => {
            game.world.events.emit('toast', { text: t(lang, ok ? 'toast.saved' : 'toast.saveFailed'), duration: 1.5 });
          }); }}>{t(lang, 'pause.save')}</button>
          <button onClick={() => { void game.load('autosave').then((ok) => {
            game.world.events.emit('toast', { text: t(lang, ok ? 'toast.loaded' : 'toast.loadFailed'), duration: 1.5 });
            if (ok) { game.setPaused(false); setPhase('playing'); }
          }); }}>{t(lang, 'pause.load')}</button>
          <button onClick={() => { onStart(getOptions()); }}>{t(lang, 'pause.restart')}</button>
          <button onClick={() => setPhase('menu')}>{t(lang, 'pause.menu')}</button>
        </div>
      </div>
    );
  }

  if (phase === 'settings') {
    return (
      <div className="overlay">
        <div className="menu-panel">
          <h1>{t(lang, 'menu.settings')}</h1>
          <label>{t(lang, 'settings.quality')}
            <select value={settings.quality} onChange={(e) => onSettings({ quality: e.target.value as Quality })}>
              <option value="low">{t(lang, 'settings.low')}</option>
              <option value="medium">{t(lang, 'settings.medium')}</option>
              <option value="high">{t(lang, 'settings.high')}</option>
            </select>
          </label>
          <label>{t(lang, 'settings.volume')}
            <input type="range" min={0} max={1} step={0.05} value={settings.volume}
              onChange={(e) => onSettings({ volume: Number(e.target.value) })} />
          </label>
          <label>{t(lang, 'settings.language')}
            <select value={lang} onChange={(e) => setLang(e.target.value as Lang)}>
              <option value="zh">中文</option><option value="en">English</option>
            </select>
          </label>
          <button onClick={() => setPhase('menu')}>{t(lang, 'settings.back')}</button>
          {window.api?.openLogs && <button onClick={() => window.api?.openLogs()}>{t(lang, 'settings.openLogs')}</button>}
        </div>
      </div>
    );
  }

  return (
    <div className="overlay">
      <div className="menu-panel">
        <h1>{t(lang, 'menu.title')}</h1>
        <p className="subtitle">{t(lang, 'menu.subtitle')}</p>
        <label>{t(lang, 'menu.map')}
          <select value={settings.mapId} onChange={(e) => onSettings({ mapId: e.target.value })}>
            {MAP_IDS.map((id) => <option key={id} value={id}>{t(lang, `map.${id}`)}</option>)}
          </select>
        </label>
        <label>{t(lang, 'menu.difficulty')}
          <select value={settings.difficulty} onChange={(e) => onSettings({ difficulty: e.target.value as GameOptions['difficulty'] })}>
            <option value="easy">{t(lang, 'menu.easy')}</option>
            <option value="normal">{t(lang, 'menu.normal')}</option>
            <option value="hard">{t(lang, 'menu.hard')}</option>
          </select>
        </label>
        <label>{t(lang, 'menu.faction')}
          <select value={settings.faction} onChange={(e) => onSettings({ faction: e.target.value })}>
            <option value="alliance">{t(lang, 'faction.alliance')}</option>
            <option value="horde">{t(lang, 'faction.horde')}</option>
          </select>
        </label>
        <button className="primary" onClick={() => onStart(getOptions())}>{t(lang, 'menu.start')}</button>
        <button onClick={() => setPhase('settings')}>{t(lang, 'menu.settings')}</button>
        <button onClick={onQuit}>{t(lang, 'menu.quit')}</button>
      </div>
    </div>
  );
};
