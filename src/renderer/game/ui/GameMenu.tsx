// 主菜单 / 设置 / 暂停 / 胜负结算界面。
import React, { useState } from 'react';
import type { Game, GameOptions } from '../core/Game';
import type { Quality } from '../render/Renderer';
import { t, type Lang } from './i18n';

interface Props {
  game: Game;
  lang: Lang;
  setLang: (l: Lang) => void;
  onStart: (o: GameOptions) => void;
  onQuit: () => void;
  phase: 'menu' | 'settings' | 'playing' | 'paused' | 'over';
  setPhase: (p: 'menu' | 'settings' | 'playing' | 'paused' | 'over') => void;
  winner: number | null;
}

export const GameMenu: React.FC<Props> = ({ game, lang, setLang, onStart, onQuit, phase, setPhase, winner }) => {
  const [difficulty, setDifficulty] = useState<GameOptions['difficulty']>('normal');
  const [quality, setQuality] = useState<Quality>('medium');
  const [volume, setVolume] = useState(0.5);

  if (phase === 'playing') return null;

  if (phase === 'over') {
    return (
      <div className="overlay">
        <div className="menu-panel">
          <h1 className={winner === 1 ? 'victory' : 'defeat'}>{t(lang, winner === 1 ? 'game.victory' : 'game.defeat')}</h1>
          <button onClick={() => { onStart({ difficulty, faction: 'alliance', quality }); setPhase('playing'); }}>
            {t(lang, 'game.continue')}
          </button>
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
          <button onClick={() => { game.togglePause(); setPhase('playing'); }}>{t(lang, 'pause.resume')}</button>
          <button onClick={() => { void game.save('autosave'); }}>{t(lang, 'pause.save')}</button>
          <button onClick={() => { void game.load('autosave'); }}>{t(lang, 'pause.load')}</button>
          <button onClick={() => { game.restart({ difficulty, faction: 'alliance', quality }); setPhase('playing'); }}>
            {t(lang, 'pause.restart')}
          </button>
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
            <select value={quality} onChange={(e) => { const q = e.target.value as Quality; setQuality(q); game.setQuality(q); }}>
              <option value="low">{t(lang, 'settings.low')}</option>
              <option value="medium">{t(lang, 'settings.medium')}</option>
              <option value="high">{t(lang, 'settings.high')}</option>
            </select>
          </label>
          <label>{t(lang, 'settings.volume')}
            <input type="range" min={0} max={1} step={0.05} value={volume}
              onChange={(e) => { const v = Number(e.target.value); setVolume(v); game.setVolume(v); }} />
          </label>
          <label>{t(lang, 'settings.language')}
            <select value={lang} onChange={(e) => setLang(e.target.value as Lang)}>
              <option value="zh">中文</option><option value="en">English</option>
            </select>
          </label>
          <button onClick={() => setPhase('menu')}>{t(lang, 'settings.back')}</button>
        </div>
      </div>
    );
  }

  return (
    <div className="overlay">
      <div className="menu-panel">
        <h1>{t(lang, 'menu.title')}</h1>
        <p className="subtitle">{t(lang, 'menu.subtitle')}</p>
        <label>{t(lang, 'menu.map')}<select defaultValue="arena01"><option value="arena01">竞技场 01</option></select></label>
        <label>{t(lang, 'menu.difficulty')}
          <select value={difficulty} onChange={(e) => setDifficulty(e.target.value as GameOptions['difficulty'])}>
            <option value="easy">{t(lang, 'menu.easy')}</option>
            <option value="normal">{t(lang, 'menu.normal')}</option>
            <option value="hard">{t(lang, 'menu.hard')}</option>
          </select>
        </label>
        <label>{t(lang, 'menu.faction')}<select defaultValue="alliance"><option value="alliance">联盟</option><option value="horde">部落</option></select></label>
        <button className="primary" onClick={() => { onStart({ difficulty, faction: 'alliance', quality }); setPhase('playing'); }}>
          {t(lang, 'menu.start')}
        </button>
        <button onClick={() => setPhase('settings')}>{t(lang, 'menu.settings')}</button>
        <button onClick={onQuit}>{t(lang, 'menu.quit')}</button>
      </div>
    </div>
  );
};
