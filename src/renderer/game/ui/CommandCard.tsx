// 命令卡：分页签（指令 / 建筑 / 工事 / 步兵 / 载具 / 空军），按选中对象与当前模式动态生成按钮。
import React, { useState } from 'react';
import {
  BUILDING_KINDS, FORTIFICATION_KINDS, TRAIN_AIR_KINDS, TRAIN_INFANTRY_KINDS, TRAIN_VEHICLE_KINDS,
} from '../core/Kinds';
import type { Game, UiSnapshot } from '../core/Game';
import { t, type Lang } from './i18n';
import { Tooltip } from './Tooltip';

interface Props { game: Game; snap: UiSnapshot; lang: Lang }

interface CmdBtn { key: string; label: string; hotkey?: string; action: () => void; disabled?: boolean; active?: boolean }
type TabId = 'order' | 'build' | 'fort' | 'inf' | 'veh' | 'air';

const TABS: readonly { id: TabId; labelKey: string }[] = [
  { id: 'order', labelKey: 'cmd.tab.order' },
  { id: 'build', labelKey: 'cmd.tab.build' },
  { id: 'fort', labelKey: 'cmd.tab.fort' },
  { id: 'inf', labelKey: 'cmd.tab.inf' },
  { id: 'veh', labelKey: 'cmd.tab.veh' },
  { id: 'air', labelKey: 'cmd.tab.air' },
];

export const CommandCard: React.FC<Props> = ({ game, snap, lang }) => {
  const [hover, setHover] = useState<string | null>(null);
  const [tab, setTab] = useState<TabId>('order');
  const { selected, selectedWorkers, heroMode } = snap;
  const canBuild = selectedWorkers > 0;

  const orderButtons: CmdBtn[] = [];
  if (!heroMode) {
    orderButtons.push({
      key: 'move', label: t(lang, 'cmd.move'),
      action: () => { game.cancelBuild(); game.moveSelectedToFocus(); }, disabled: selected === 0,
    });
    if (selected > 0) {
      orderButtons.push({ key: 'stop', label: t(lang, 'cmd.stop'), hotkey: 'S', action: () => game.stopSelected() });
      orderButtons.push({ key: 'attack', label: t(lang, 'cmd.attack'), hotkey: 'A', action: () => game.attackMoveSelected() });
    }
    if (snap.queue.length > 0) {
      orderButtons.push({
        key: 'cancel', label: `${t(lang, 'cmd.cancel')} (${snap.queue.length})`,
        action: () => game.cancelProduction(),
      });
    }
  }
  // 取消正在放置的建造模式：切页或再次点击后仍可点「取消放置」（指令页的移动也会清除）。
  const buildButtons = (kinds: readonly number[]): CmdBtn[] => kinds.map((kind) => {
    const active = game.commands_ui.buildKind === kind;
    return {
      key: `build:${kind}`,
      label: t(lang, `cmd.build.${kind}`),
      active,
      disabled: !canBuild && !active,
      action: () => { if (active) game.cancelBuild(); else game.beginBuild(kind); },
    };
  });
  const trainButtons = (kinds: readonly number[]): CmdBtn[] => kinds.map((kind) => ({
    key: `produce:${kind}`, label: t(lang, `cmd.produce.${kind}`), action: () => game.produce(kind),
  }));

  const renderButton = (b: CmdBtn): React.ReactNode => (
    <button
      key={b.key}
      className={`cmd-btn${b.active ? ' active' : ''}`}
      disabled={b.disabled}
      onMouseEnter={() => setHover(b.key)}
      onMouseLeave={() => setHover(null)}
      onClick={b.action}
    >
      {b.label}
      {b.hotkey && <span className="hotkey">{b.hotkey}</span>}
      {hover === b.key && <Tooltip text={b.label} hotkey={b.hotkey ?? ''} visible />}
    </button>
  );

  let content: CmdBtn[] = orderButtons;
  if (tab === 'build') content = buildButtons(BUILDING_KINDS);
  else if (tab === 'fort') content = buildButtons(FORTIFICATION_KINDS);
  else if (tab === 'inf') content = trainButtons(TRAIN_INFANTRY_KINDS);
  else if (tab === 'veh') content = trainButtons(TRAIN_VEHICLE_KINDS);
  else if (tab === 'air') content = trainButtons(TRAIN_AIR_KINDS);

  return (
    <div className="command-card">
      {!heroMode && (
        <>
          <div className="cmd-tabs">
            {TABS.map((tb) => (
              <button
                key={tb.id}
                className={`cmd-tab${tab === tb.id ? ' active' : ''}`}
                onClick={() => setTab(tb.id)}
              >
                {t(lang, tb.labelKey)}
              </button>
            ))}
          </div>
          <div className="cmd-section">{content.map(renderButton)}</div>
        </>
      )}
      <div className="cmd-footer">
        {renderButton({ key: 'hero', label: t(lang, 'cmd.hero'), hotkey: 'Tab', action: () => game.toggleHeroMode() })}
      </div>
    </div>
  );
};
