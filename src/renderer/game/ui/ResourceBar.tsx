// 顶部资源条：晶体/能源/人口/时间。
import React from 'react';
import { t, type Lang } from './i18n';

interface Props {
  crystal: number; energy: number; supply: number; supplyCap: number; time: number; lang: Lang;
}

function formatTime(sec: number): string {
  const m = Math.floor(sec / 60), s = Math.floor(sec % 60);
  return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
}

export const ResourceBar: React.FC<Props> = ({ crystal, energy, supply, supplyCap, time, lang }) => (
  <div className="resource-bar">
    <span className="res crystal">◆ {t(lang, 'hud.crystal')}: {crystal}</span>
    <span className="res energy">✦ {t(lang, 'hud.energy')}: {energy}</span>
    <span className="res supply">▲ {t(lang, 'hud.supply')}: {supply}/{supplyCap}</span>
    <span className="res time">⏱ {t(lang, 'hud.time')}: {formatTime(time)}</span>
  </div>
);
