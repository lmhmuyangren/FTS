// 小地图：Canvas 2D 独立层绘制单位点、视野、相机框；点击/拖拽移动相机，右键下达命令。
import React, { useEffect, useRef } from 'react';
import type { Game } from '../core/Game';
import { Config } from '../core/Config';
import { EntityKind, Team } from '../core/Types';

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
    let raf = 0;
    const worldToMap = (x: number, z: number): [number, number] => [
      (x + Config.MAP_EXTENT) / (Config.MAP_EXTENT * 2) * MAP_SIZE,
      (z + Config.MAP_EXTENT) / (Config.MAP_EXTENT * 2) * MAP_SIZE,
    ];
    const draw = (): void => {
      const w = game.world;
      ctx.fillStyle = '#1a2a1a'; ctx.fillRect(0, 0, MAP_SIZE, MAP_SIZE);
      // 视野
      const cell = MAP_SIZE / Config.FOG_GRID;
      for (let cz = 0; cz < Config.FOG_GRID; cz++) {
        for (let cx = 0; cx < Config.FOG_GRID; cx++) {
          const st = game.vision.visible[cz * Config.FOG_GRID + cx]!;
          if (st === 0) { ctx.fillStyle = 'rgba(0,0,0,0.85)'; }
          else if (st === 1) { ctx.fillStyle = 'rgba(0,0,0,0.45)'; }
          else continue;
          ctx.fillRect(cx * cell, cz * cell, cell + 1, cell + 1);
        }
      }
      // 资源点
      for (let id = 0; id < Config.MAX_ENTITIES; id++) {
        if (!w.entities.isAlive(id)) continue;
        const k = w.unit.kind[id]!;
        if (k !== EntityKind.Crystal && k !== EntityKind.EnergyNode) continue;
        const [mx, my] = worldToMap(w.transform.px[id]!, w.transform.pz[id]!);
        ctx.fillStyle = k === EntityKind.Crystal ? '#44ccff' : '#ffcc44';
        ctx.fillRect(mx - 1, my - 1, 3, 3);
      }
      // 单位
      for (let id = 0; id < Config.MAX_ENTITIES; id++) {
        if (!w.entities.isAlive(id)) continue;
        const k = w.unit.kind[id]!;
        if (k >= EntityKind.Crystal) continue;
        const [mx, my] = worldToMap(w.transform.px[id]!, w.transform.pz[id]!);
        ctx.fillStyle = w.unit.team[id] === Team.Player ? '#4cf' : '#f44';
        const size = k >= 5 ? 4 : 2;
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
      const ids = game.selection.state.ids.slice();
      if (ids.length) game.commands.push(1 /* Move */, ids, x, z);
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
