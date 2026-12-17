// HUD：顶部资源条 + 左下小地图 + 右下命令卡 + 底部选中列表 + 中央 toast + F3 调试面板 + 英雄状态。
import React, { useEffect, useRef, useState } from 'react';
import type { Game, UiSnapshot } from '../core/Game';
import { ResourceBar } from './ResourceBar';
import { Minimap } from './Minimap';
import { CommandCard } from './CommandCard';
import { SelectionPanel } from './SelectionPanel';
import { t, type Lang } from './i18n';

interface Props { game: Game; lang: Lang }

export const Hud: React.FC<Props> = ({ game, lang }) => {
  const [snap, setSnap] = useState<UiSnapshot | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [refresh, setRefresh] = useState(0);
  const toastTimer = useRef<number | null>(null);

  useEffect(() => {
    game.onUi((s) => { setSnap(s); setRefresh((v) => v + 1); });
    const offToast = (p: { text: string; duration: number }): void => {
      // 连续 toast：清掉上一条的计时器，避免旧计时器提前关闭新提示。
      if (toastTimer.current !== null) window.clearTimeout(toastTimer.current);
      setToast(p.text);
      toastTimer.current = window.setTimeout(() => { setToast(null); toastTimer.current = null; }, p.duration * 1000);
    };
    game.world.events.on('toast', offToast);
    return () => {
      game.world.events.off('toast', offToast);
      if (toastTimer.current !== null) window.clearTimeout(toastTimer.current);
    };
  }, [game]);

  if (!snap) return null;
  return (
    <div className="hud">
      <ResourceBar crystal={snap.crystal} energy={snap.energy} supply={snap.supply}
        supplyCap={snap.supplyCap} time={snap.time} lang={lang} />
      <div className="mode-badge">{snap.heroMode ? t(lang, 'hud.hero') : t(lang, 'hud.rts')}</div>
      <div className="hint-bar">{t(lang, snap.heroMode ? 'hint.hero' : 'hint.select')}</div>

      {snap.heroMode && (
        <div className="hero-status">
          <div>{t(lang, 'hud.hp')} {Math.round(snap.heroHp)}</div>
          <div>{t(lang, 'hud.ammo')} {snap.heroAmmo}/{snap.heroMaxAmmo}{snap.heroReload > 0 ? ' …' : ''}</div>
          <div>Q {snap.heroSkillQ > 0 ? Math.ceil(snap.heroSkillQ) : t(lang, 'hud.ready')}</div>
          <div>E {snap.heroSkillE > 0 ? Math.ceil(snap.heroSkillE) : t(lang, 'hud.ready')}</div>
        </div>
      )}

      <div className="hud-bottom-left"><Minimap game={game} /></div>
      <div className="hud-bottom-right"><CommandCard game={game} snap={snap} lang={lang} /></div>
      <SelectionPanel game={game} refresh={refresh} lang={lang} />

      {snap.debugVisible && game.renderer && (
        <div className="debug-panel">
          <div>{t(lang, 'hud.fps')}: {snap.fps}</div>
          <div>{t(lang, 'hud.entities')}: {snap.entities}</div>
          <div>{t(lang, 'hud.tick')}: {snap.tickMs.toFixed(2)}ms</div>
          <div>Render: {game.renderer.debug.stats.renderMs.toFixed(2)}ms</div>
          <div>DrawCalls: {game.renderer.debug.stats.drawCalls}</div>
        </div>
      )}
      {toast && <div className="toast">{toast}</div>}
    </div>
  );
};
