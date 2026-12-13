// React 根组件：管理 canvas、Game 实例、菜单阶段与 ESC 暂停。
import React, { useEffect, useRef, useState } from 'react';
import { Game, type GameOptions } from './game/core/Game';
import { Hud } from './game/ui/Hud';
import { GameMenu } from './game/ui/GameMenu';
import { t, type Lang } from './game/ui/i18n';
import './game/ui/styles.css';

type Phase = 'menu' | 'settings' | 'playing' | 'paused' | 'over';

export const App: React.FC = () => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const gameRef = useRef<Game | null>(null);
  const [phase, setPhase] = useState<Phase>('menu');
  const [lang, setLang] = useState<Lang>('zh');
  const [winner, setWinner] = useState<number | null>(null);
  const [loading, setLoading] = useState<{ ratio: number; label: string } | null>(null);

  useEffect(() => {
    const game = new Game();
    gameRef.current = game;
    // 只读调试钩子：供 E2E 冒烟测试断言仿真状态（不参与游戏逻辑）。
    (window as unknown as { __game?: Game }).__game = game;
    game.world.events.on('game:over', ({ winner: w }) => {
      setWinner(w); setPhase('over');
    });
    // ESC 暂停
    const onKey = (e: KeyboardEvent): void => {
      if (e.code === 'Escape' && phase === 'playing') { setPhase('paused'); }
    };
    window.addEventListener('keydown', onKey);
    return () => { window.removeEventListener('keydown', onKey); game.dispose(); };
  }, []);

  const handleStart = (options: GameOptions): void => {
    const game = gameRef.current;
    const canvas = canvasRef.current;
    if (!game || !canvas) return;
    if (game.renderer) game.restart(options);
    else game.start(canvas, options);
    setPhase('playing');
    // 异步加载写实模型（GLB）；失败时自动使用程序化几何，不阻塞进入游戏。
    void game.renderer!.loadRealisticModels((ratio, label) => setLoading({ ratio, label }))
      .finally(() => setLoading(null));
  };

  const handleQuit = (): void => {
    const api = (window as unknown as { api?: { quit?: () => void } }).api;
    if (api?.quit) api.quit();
    else setPhase('menu');
  };

  return (
    <>
      <canvas ref={canvasRef} className="game-canvas" />
      {loading && (
        <div className="loading-screen">
          <div className="loading-panel">
            <h2>加载写实资产</h2>
            <div className="loading-bar"><div style={{ width: `${Math.round(loading.ratio * 100)}%` }} /></div>
            <p>{loading.label}</p>
          </div>
        </div>
      )}
      {phase === 'playing' && gameRef.current && <Hud game={gameRef.current} lang={lang} />}
      <GameMenu
        game={gameRef.current!}
        lang={lang}
        setLang={setLang}
        onStart={handleStart}
        onQuit={handleQuit}
        phase={phase}
        setPhase={(p) => {
          if (p === 'playing' && gameRef.current?.time.paused) gameRef.current.togglePause();
          setPhase(p);
        }}
        winner={winner}
      />
      {phase === 'menu' && <div className="version-tag">{t(lang, 'menu.title')} v1.0.0</div>}
    </>
  );
};
