// HUD：顶部资源条 + 左下小地图 + 右下命令卡 + 底部选中列表 + 中央 toast + F3 调试面板 + 英雄状态。
import React, { useEffect, useState } from 'react';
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

  useEffect(() => {
    game.onUi((s) => { setSnap(s); setRefresh((v) => v + 1); });
    const offToast = (p: { text: string; duration: number }): void => {
      setToast(p.text);
      window.setTimeout(() => setToast(null), p.duration * 1000);
    };
    game.world.events.on('toast', offToast);
    return () => { game.world.events.off('toast', offToast); };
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
          <div>HP {Math.round(snap.heroHp)}</div>
          <div>AMMO {snap.heroAmmo}</div>
          <div>Q {snap.heroSkillQ > 0 ? Math.ceil(snap.heroSkillQ) : 'READY'}</div>
          <div>E {snap.heroSkillE > 0 ? Math.ceil(snap.heroSkillE) : 'READY'}</div>
        </div>
      )}

      <div className="hud-bottom-left"><Minimap game={game} /></div>
      <div className="hud-bottom-right"><CommandCard game={game} selected={snap.selected} lang={lang} heroMode={snap.heroMode} /></div>
      <SelectionPanel game={game} refresh={refresh} />

      {snap.fps > 0 && (
        <div className="debug-panel">
          <div>{t(lang, 'hud.fps')}: {snap.fps}</div>
          <div>{t(lang, 'hud.entities')}: {snap.entities}</div>
          <div>{t(lang, 'hud.tick')}: {snap.tickMs.toFixed(2)}ms</div>
        </div>
      )}
      {toast && <div className="toast">{toast}</div>}
    </div>
  );
};
