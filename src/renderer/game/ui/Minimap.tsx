// 小地图：Canvas 2D 独立层绘制单位点、视野、相机框；点击/拖拽移动相机，右键下达命令。
import React, { useEffect, useRef } from 'react';
import type { Game } from '../core/Game';
import { Config } from '../core/Config';
import { EntityKind, Team } from '../core/Types';
import { isResourceKind, isStructureKind, isVehicleKind } from '../core/Kinds';

interface Props { game: Game }

const MAP_SIZE = 180;

export const Minimap: React.FC<Props> = ({ game }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const dragging = useRef(false);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    // 迷雾层缓存：128² 像素只在视野版本变化时重绘，再整层缩放贴到小地图。
    // 若逐格 fillRect，128²=16384 次/帧会明显拖慢主线程。
    const fogCanvas = document.createElement('canvas');
    fogCanvas.width = Config.FOG_GRID; fogCanvas.height = Config.FOG_GRID;
    const fogCtx = fogCanvas.getContext('2d');
    const fogImage = fogCtx?.createImageData(Config.FOG_GRID, Config.FOG_GRID);
    let fogVersion = -1;
    let raf = 0;
    const worldToMap = (x: number, z: number): [number, number] => [
      (x + Config.MAP_EXTENT) / (Config.MAP_EXTENT * 2) * MAP_SIZE,
      (z + Config.MAP_EXTENT) / (Config.MAP_EXTENT * 2) * MAP_SIZE,
    ];
    const draw = (): void => {
      const w = game.world;
      ctx.fillStyle = '#1a2a1a'; ctx.fillRect(0, 0, MAP_SIZE, MAP_SIZE);
      // 视野：整层缓存，只在视野版本变化时重算三态 alpha。
      if (fogCtx && fogImage && game.vision.version !== fogVersion) {
        fogVersion = game.vision.version;
        const data = fogImage.data;
        for (let i = 0; i < Config.FOG_GRID * Config.FOG_GRID; i++) {
          const visible = game.vision.visible[i] === 2;
          const explored = game.vision.explored[i] === 1;
          const alpha = visible ? 0 : explored ? 115 : 217;
          data[i * 4] = 0; data[i * 4 + 1] = 0; data[i * 4 + 2] = 0; data[i * 4 + 3] = alpha;
        }
        fogCtx.putImageData(fogImage, 0, 0);
      }
      ctx.drawImage(fogCanvas, 0, 0, MAP_SIZE, MAP_SIZE);
      // 资源点（已探索即可显示位置）
      for (let id = 0; id < Config.MAX_ENTITIES; id++) {
        if (!w.entities.isAlive(id)) continue;
        const k = w.unit.kind[id]!;
        if (k !== EntityKind.Crystal && k !== EntityKind.EnergyNode) continue;
        const [mx, my] = worldToMap(w.transform.px[id]!, w.transform.pz[id]!);
        ctx.fillStyle = k === EntityKind.Crystal ? '#44ccff' : '#ffcc44';
        ctx.fillRect(mx - 1, my - 1, 3, 3);
      }
      // 单位：玩家始终可见，敌人只在当前视野内显示（不在小地图上开图作弊）
      for (let id = 0; id < Config.MAX_ENTITIES; id++) {
        if (!w.entities.isAlive(id)) continue;
        const k = w.unit.kind[id]!;
        if (isResourceKind(k) || k === EntityKind.Projectile || k === EntityKind.Decal) continue;
        const team = w.unit.team[id]!;
        if (team !== Team.Player && !game.vision.isVisible(w.transform.px[id]!, w.transform.pz[id]!)) continue;
        const [mx, my] = worldToMap(w.transform.px[id]!, w.transform.pz[id]!);
        ctx.fillStyle = team === Team.Player ? '#4cf' : '#f44';
        const size = isStructureKind(k) || isVehicleKind(k) ? 4 : 2;
        ctx.fillRect(mx - size / 2, my - size / 2, size, size);
      }
      // 相机框
      if (game.renderer && !game.input.heroModeActive) {
        const rig = game.renderer.camera;
        const [cx, cy] = worldToMap(rig.focusX, rig.focusZ);
        ctx.strokeStyle = '#fff'; ctx.lineWidth = 1;
        ctx.strokeRect(cx - 20, cy - 14, 40, 28);
      }
      raf = requestAnimationFrame(draw);
    };
    draw();
    return () => cancelAnimationFrame(raf);
  }, [game]);

  const handleClick = (e: React.MouseEvent<HTMLCanvasElement>, right: boolean): void => {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width * Config.MAP_EXTENT * 2 - Config.MAP_EXTENT;
    const z = (e.clientY - rect.top) / rect.height * Config.MAP_EXTENT * 2 - Config.MAP_EXTENT;
    if (right) {
      // 智能右键：敌人→攻击，资源→采集，空地→移动；建造模式→派工人放置。
      game.issueSmartCommand(x, z);
    } else {
      game.renderer?.camera.focusOn(x, z);
    }
  };

  return (
    <canvas
      ref={canvasRef}
      className="minimap"
      width={MAP_SIZE}
      height={MAP_SIZE}
      onMouseDown={(e) => { dragging.current = true; handleClick(e, e.button === 2); }}
      onMouseMove={(e) => { if (dragging.current && e.buttons === 1) handleClick(e, false); }}
      onMouseUp={() => { dragging.current = false; }}
      onMouseLeave={() => { dragging.current = false; }}
      onContextMenu={(e) => e.preventDefault()}
    />
  );
};
