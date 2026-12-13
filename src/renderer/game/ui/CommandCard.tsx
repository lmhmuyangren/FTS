// 命令卡：按选中对象动态生成（移动/停止/攻击移动/建造/生产/英雄切换）。
import React, { useState } from 'react';
import { EntityKind } from '../core/Types';
import type { Game } from '../core/Game';
import { t, type Lang } from './i18n';
import { Tooltip } from './Tooltip';

interface Props { game: Game; selected: number; lang: Lang; heroMode: boolean }

interface CmdBtn { key: string; label: string; hotkey?: string; action: () => void; disabled?: boolean }

export const CommandCard: React.FC<Props> = ({ game, selected, lang, heroMode }) => {
  const [hover, setHover] = useState<string | null>(null);
  const buttons: CmdBtn[] = [];
  if (!heroMode) {
    buttons.push({ key: 'move', label: t(lang, 'cmd.move'), action: () => { game.commands_ui.buildKind = 0; } });
    if (selected > 0) {
      buttons.push({ key: 'stop', label: t(lang, 'cmd.stop'), hotkey: 'S', action: () => {} });
      buttons.push({ key: 'attack', label: t(lang, 'cmd.attack'), hotkey: 'A', action: () => {} });
    }
    buttons.push({ key: 'barracks', label: t(lang, 'cmd.buildBarracks'), action: () => game.beginBuild(EntityKind.Barracks) });
    buttons.push({ key: 'factory', label: t(lang, 'cmd.buildFactory'), action: () => game.beginBuild(EntityKind.Factory) });
    buttons.push({ key: 'worker', label: t(lang, 'cmd.produceWorker'), action: () => game.produce(EntityKind.Worker) });
    buttons.push({ key: 'soldier', label: t(lang, 'cmd.produceSoldier'), action: () => game.produce(EntityKind.Soldier) });
    buttons.push({ key: 'tank', label: t(lang, 'cmd.produceTank'), action: () => game.produce(EntityKind.Tank) });
  }
  buttons.push({ key: 'hero', label: t(lang, 'cmd.hero'), hotkey: 'Tab', action: () => {} });

  return (
    <div className="command-card">
      {buttons.map((b) => (
        <button
          key={b.key}
          className="cmd-btn"
          disabled={b.disabled}
          onMouseEnter={() => setHover(b.key)}
          onMouseLeave={() => setHover(null)}
          onClick={b.action}
        >
          {b.label}
          {b.hotkey && <span className="hotkey">{b.hotkey}</span>}
          {hover === b.key && <Tooltip text={b.label} hotkey={b.hotkey ?? ''} visible />}
        </button>
      ))}
    </div>
  );
};
