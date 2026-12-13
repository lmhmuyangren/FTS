// 底部选中单位列表：头像 + 血量。数据从 game 的实时状态读取（每 0.1s 刷新由父组件触发）。
import React from 'react';
import type { Game } from '../core/Game';
import { Config } from '../core/Config';
import { UnitPortrait } from './UnitPortrait';

interface Props { game: Game; refresh: number }

export const SelectionPanel: React.FC<Props> = ({ game, refresh }) => {
  void refresh; // 触发重渲染
  const ids = game.selection.state.ids.slice(0, 12);
  return (
    <div className="selection-panel">
      {ids.map((id) => (
        <UnitPortrait
          key={id}
          kind={game.world.unit.kind[id]! as never}
          team={game.world.unit.team[id]!}
          hp={game.world.health.hp[id] ?? 0}
          maxHp={game.world.health.maxHp[id] || 1}
        />
      ))}
      {game.selection.state.ids.length > 12 && <span className="more">+{game.selection.state.ids.length - 12}</span>}
      {ids.length === 0 && <span className="empty-hint">未选中单位</span>}
      {Config.MAX_UNITS > 0 && null}
    </div>
  );
};
