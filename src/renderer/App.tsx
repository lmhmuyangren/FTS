// React 根组件：管理 canvas、Game 实例、菜单阶段、ESC 暂停与设置持久化。
import React, { useEffect, useRef, useState } from 'react';
import { Game, type GameOptions } from './game/core/Game';
import { Hud } from './game/ui/Hud';
import { GameMenu } from './game/ui/GameMenu';
import { t, type Lang } from './game/ui/i18n';
import { DEFAULT_SETTINGS, normalizeSettings, type Settings } from './game/ui/Settings';
import './game/ui/styles.css';

type Phase = 'menu' | 'settings' | 'playing' | 'paused' | 'over';

export const App: React.FC = () => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const gameRef = useRef<Game | null>(null);
  const [phase, setPhase] = useState<Phase>('menu');
  const [lang, setLang] = useState<Lang>('zh');
  const [settings, setSettings] = useState<Settings>(DEFAULT_SETTINGS);
  const settingsRef = useRef(settings);
  settingsRef.current = settings;
  const phaseRef = useRef(phase);
  phaseRef.current = phase;
  const [winner, setWinner] = useState<number | null>(null);
  const [version, setVersion] = useState('0.1.0');
  const [loading, setLoading] = useState<{ ratio: number; label: string } | null>(null);

  useEffect(() => {
    const game = new Game();
    gameRef.current = game;
    // 只读调试钩子：供 E2E 冒烟测试断言仿真状态（不参与游戏逻辑）。
    (window as unknown as { __game?: Game }).__game = game;
    game.world.events.on('game:over', ({ winner: w }) => {
      setWinner(w); setPhase('over');
    });

    // 启动时读取持久化设置（userData/settings.json）。
    void window.api?.getSettings().then((raw) => {
      const s = normalizeSettings(raw);
      settingsRef.current = s;
      setSettings(s); setLang(s.language);
      game.setVolume(s.volume);
    }).catch(() => { /* 无 Electron/读取失败时使用默认设置 */ });
    void window.api?.getVersion().then(setVersion).catch(() => { /* 保留默认版本号 */ });

    // ESC：播放中暂停 / 暂停中恢复（与 Game.time.paused 双向同步）。
    const onKey = (e: KeyboardEvent): void => {
      if (e.code !== 'Escape') return;
      const p = phaseRef.current;
      if (p === 'playing') {
        const game = gameRef.current;
        // 建造放置模式下 ESC 只取消放置，不弹暂停菜单。
        if (game && game.commands_ui.buildKind !== 0) { game.cancelBuild(); return; }
        game?.setPaused(true); setPhase('paused');
      } else if (p === 'paused') {
        gameRef.current?.setPaused(false); setPhase('playing');
      }
    };
    window.addEventListener('keydown', onKey);
    return () => { window.removeEventListener('keydown', onKey); game.dispose(); };
  }, []);

  /** 更新一项或多项设置：立即应用到运行中的游戏并写回主进程。 */
  const updateSettings = (patch: Partial<Settings>): void => {
    const next: Settings = { ...settingsRef.current, ...patch };
    settingsRef.current = next;
    setSettings(next);
    if (patch.language) setLang(patch.language);
    const game = gameRef.current;
    game?.setVolume(next.volume);
    if (patch.quality && game?.renderer) game.setQuality(patch.quality);
    void window.api?.setSettings({ ...next }).catch(() => { /* 持久化失败不阻断游戏 */ });
  };

  const handleStart = (options: GameOptions): void => {
    const game = gameRef.current;
    const canvas = canvasRef.current;
    if (!game || !canvas) return;
    if (game.renderer) game.restart(options);
    else game.start(canvas, options);
    game.setVolume(settingsRef.current.volume);
    setWinner(null);
    setPhase('playing');
    // 首屏加载写实模型（GLB）：加载期间暂停 3D 渲染让出 GPU 给贴图解码；失败时自动回退程序化几何。
    game.setLoading(true);
    void game.renderer!.loadRealisticModels((ratio, label) => setLoading({ ratio, label }))
      .finally(() => { game.setLoading(false); setLoading(null); });
  };

  const handleQuit = (): void => {
    if (window.api?.quit) window.api.quit();
    else setPhase('menu');
  };

  const menuOptions = (): GameOptions => ({
    difficulty: settingsRef.current.difficulty,
    faction: settingsRef.current.faction,
    quality: settingsRef.current.quality,
    mapId: settingsRef.current.mapId,
  });

  return (
    <>
      <canvas ref={canvasRef} className="game-canvas" />
      {loading && (
        <div className="loading-screen">
          <div className="loading-panel">
            <h2>{t(lang, 'loading.title')}</h2>
            <div className="loading-bar"><div style={{ width: `${Math.round(loading.ratio * 100)}%` }} /></div>
            <p>{loading.label}</p>
          </div>
        </div>
      )}
      {(phase === 'playing' || phase === 'paused') && gameRef.current && (
        <Hud game={gameRef.current} lang={lang} />
      )}
      <GameMenu
        game={gameRef.current!}
        lang={lang}
        setLang={(l) => updateSettings({ language: l })}
        settings={settings}
        onSettings={updateSettings}
        getOptions={menuOptions}
        onStart={handleStart}
        onQuit={handleQuit}
        phase={phase}
        setPhase={setPhase}
        winner={winner}
      />
      {phase === 'menu' && <div className="version-tag">{t(lang, 'menu.title')} v{version}</div>}
    </>
  );
};
