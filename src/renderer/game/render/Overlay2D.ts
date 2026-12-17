// Canvas2D 覆盖层：框选矩形、单位血条/护盾条、英雄准星。
// 与 WebGL canvas 分离，尺寸随窗口/DPR 调整；热路径只使用模块级临时向量。
import * as THREE from 'three';
import type { World } from '../core/World';
import type { SelectionState } from '../input/SelectionController';
import { Config } from '../core/Config';
import { EntityKind } from '../core/Types';
import { isInfantryKind, isStructureKind, isVehicleKind } from '../core/Kinds';

const _v = new THREE.Vector3();

export class Overlay2D {
  readonly canvas: HTMLCanvasElement;
  private readonly ctx: CanvasRenderingContext2D;
  private dpr = 1;
  private w = 1;
  private h = 1;

  constructor(parent: HTMLElement) {
    this.canvas = document.createElement('canvas');
    this.canvas.className = 'overlay-canvas';
    parent.appendChild(this.canvas);
    const ctx = this.canvas.getContext('2d');
    if (!ctx) throw new Error('Canvas2D 不可用');
    this.ctx = ctx;
    this.resize();
  }

  resize(width = window.innerWidth, height = window.innerHeight): void {
    this.dpr = Math.min(window.devicePixelRatio || 1, Config.MAX_PIXEL_RATIO);
    this.w = Math.max(1, Math.floor(width));
    this.h = Math.max(1, Math.floor(height));
    this.canvas.width = Math.floor(this.w * this.dpr);
    this.canvas.height = Math.floor(this.h * this.dpr);
    this.canvas.style.width = `${this.w}px`;
    this.canvas.style.height = `${this.h}px`;
  }

  /** 每帧绘制（在 WebGL 渲染之后调用，复用相机矩阵）。 */
  draw(world: World, selection: SelectionState, camera: THREE.Camera, heroMode: boolean): void {
    const ctx = this.ctx;
    ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    ctx.clearRect(0, 0, this.w, this.h);

    // 拖拽框选矩形
    if (selection.dragging && selection.dragW !== 0 && selection.dragH !== 0) {
      const x = Math.min(selection.dragX, selection.dragX + selection.dragW);
      const y = Math.min(selection.dragY, selection.dragY + selection.dragH);
      const w = Math.abs(selection.dragW), h = Math.abs(selection.dragH);
      ctx.fillStyle = 'rgba(60, 180, 255, 0.12)';
      ctx.fillRect(x, y, w, h);
      ctx.strokeStyle = 'rgba(90, 220, 255, 0.95)';
      ctx.lineWidth = 1;
      ctx.strokeRect(x + 0.5, y + 0.5, w, h);
    }

    // 血条：选中单位或已受伤单位（距离相机 120 内，避免远景噪点）
    const { transform, unit, health, hero } = world;
    const cx = camera.position.x, cz = camera.position.z;
    ctx.font = '10px Segoe UI, sans-serif';
    ctx.textAlign = 'center';
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (!world.entities.isAlive(id)) continue;
      const kind = unit.kind[id]!;
      if (!isInfantryKind(kind) && !isStructureKind(kind) && !isVehicleKind(kind)) continue; // 资源/投射物不画血条
      const hp = health.hp[id]!, maxHp = health.maxHp[id]!;
      const selected = unit.selected[id] === 1;
      if (!selected && hp >= maxHp) continue;
      const dx = transform.px[id]! - cx, dz = transform.pz[id]! - cz;
      if (dx * dx + dz * dz > 120 * 120) continue;
      _v.set(transform.px[id]!, transform.py[id]! + transform.sy[id]! + 0.9, transform.pz[id]!);
      _v.project(camera);
      if (_v.z < -1 || _v.z > 1) continue;
      const sx = (_v.x * 0.5 + 0.5) * this.w;
      const sy = (-_v.y * 0.5 + 0.5) * this.h;
      if (sx < -50 || sx > this.w + 50 || sy < -20 || sy > this.h + 20) continue;
      const barW = selected ? 42 : 28;
      const barH = selected ? 5 : 4;
      const pct = maxHp > 0 ? Math.max(0, Math.min(1, hp / maxHp)) : 0;
      ctx.fillStyle = 'rgba(0, 0, 0, 0.65)';
      ctx.fillRect(sx - barW / 2 - 1, sy - barH / 2 - 1, barW + 2, barH + 2);
      ctx.fillStyle = unit.team[id] === 1 ? (pct > 0.35 ? '#55e06a' : '#e0c040') : (pct > 0.35 ? '#e05555' : '#e09040');
      ctx.fillRect(sx - barW / 2, sy - barH / 2, barW * pct, barH);
      // 英雄护盾条（蓝色细条叠在血条上方）
      if (kind === EntityKind.Hero && hero.maxShield[id]! > 0) {
        const sp = Math.max(0, Math.min(1, hero.shield[id]! / hero.maxShield[id]!));
        ctx.fillStyle = 'rgba(0, 0, 0, 0.55)';
        ctx.fillRect(sx - barW / 2 - 1, sy - barH / 2 - 5, barW + 2, 3);
        ctx.fillStyle = '#4cc8ff';
        ctx.fillRect(sx - barW / 2, sy - barH / 2 - 4, barW * sp, 1.5);
      }
    }

    // 英雄模式中心准星
    if (heroMode) {
      const mx = this.w / 2, my = this.h / 2;
      ctx.strokeStyle = 'rgba(140, 240, 255, 0.9)';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(mx, my, 7, 0, Math.PI * 2);
      ctx.moveTo(mx - 14, my); ctx.lineTo(mx - 4, my);
      ctx.moveTo(mx + 4, my); ctx.lineTo(mx + 14, my);
      ctx.moveTo(mx, my - 14); ctx.lineTo(mx, my - 4);
      ctx.moveTo(mx, my + 4); ctx.lineTo(mx, my + 14);
      ctx.stroke();
    }
  }

  dispose(): void { this.canvas.remove(); }
}
