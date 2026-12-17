// 选择控制器：左键点选/拖拽框选（Shift 追加、Ctrl 减选、双击选同类）+ 编队 Ctrl+1..9。
import type { World } from '../core/World';
import { EntityId, Team, EntityKind } from '../core/Types';
import { isResourceKind, isStructureKind } from '../core/Kinds';
import { Config } from '../core/Config';
import { AABB } from '../math/AABB';
import type { InputManager } from './InputManager';
import type { CameraRig } from '../render/CameraRig';
import * as THREE from 'three';

const _box = new AABB();
const _raycaster = new THREE.Raycaster();
const _ndc = new THREE.Vector2();
const _plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
const _hit = new THREE.Vector3();
const _a = { x: 0, y: 0, z: 0 };
const _b = { x: 0, y: 0, z: 0 };

export interface SelectionState {
  ids: EntityId[];
  /** 屏幕框选矩形（CSS 像素），供 Canvas2D 绘制。 */
  dragX: number; dragY: number; dragW: number; dragH: number; dragging: boolean;
}

export class SelectionController {
  readonly state: SelectionState = { ids: [], dragX: 0, dragY: 0, dragW: 0, dragH: 0, dragging: false };
  private readonly groups: EntityId[][] = Array.from({ length: 9 }, () => []);
  private lastClickId: EntityId = -1;
  private lastClickTime = 0;

  /** 屏幕坐标转地面世界坐标。 */
  screenToGround(input: InputManager, camera: THREE.Camera, canvas: HTMLCanvasElement, out: { x: number; y: number; z: number }): void {
    const rect = canvas.getBoundingClientRect();
    _ndc.set((input.mouseX - rect.left) / rect.width * 2 - 1, -((input.mouseY - rect.top) / rect.height) * 2 + 1);
    _raycaster.setFromCamera(_ndc, camera);
    if (_raycaster.ray.intersectPlane(_plane, _hit)) {
      out.x = _hit.x; out.y = 0; out.z = _hit.z;
    }
  }

  update(world: World, input: InputManager, camera: THREE.Camera, canvas: HTMLCanvasElement, rig: CameraRig): void {
    // 编队：Ctrl+数字 设置，数字 呼出
    for (let n = 1; n <= 9; n++) {
      const code = `Digit${n}`;
      if (input.down('ControlLeft') && input.pressed(code)) {
        const g = this.groups[n - 1]!;
        g.length = 0;
        for (const id of this.state.ids) g.push(id);
      } else if (input.pressed(code) && !input.down('ControlLeft')) {
        this.selectIds(world, this.groups[n - 1]!);
      }
    }
    // 空格回基地
    if (input.pressed('Space') && world.playerHQ >= 0) {
      rig.focusOn(world.transform.px[world.playerHQ]!, world.transform.pz[world.playerHQ]!);
    }

    if (input.heroModeActive) return; // 英雄模式不用框选

    // 左键拖拽框选
    if (input.leftJust) {
      this.state.dragX = input.mouseX; this.state.dragY = input.mouseY;
      this.state.dragW = 0; this.state.dragH = 0; this.state.dragging = false;
    }
    if (input.leftDown && this.state.dragX !== 0) {
      this.state.dragW = input.mouseX - this.state.dragX;
      this.state.dragH = input.mouseY - this.state.dragY;
      if (Math.abs(this.state.dragW) > 5 || Math.abs(this.state.dragH) > 5) this.state.dragging = true;
    }
    if (input.leftUp) {
      if (this.state.dragging) {
        this.boxSelect(world, input, camera, canvas);
      } else {
        this.clickSelect(world, input, camera, canvas);
      }
      this.state.dragging = false;
      this.state.dragW = 0; this.state.dragH = 0;
    }
  }

  private boxSelect(world: World, input: InputManager, camera: THREE.Camera, canvas: HTMLCanvasElement): void {
    const rect = canvas.getBoundingClientRect();
    const x0 = Math.min(this.state.dragX, input.mouseX), x1 = Math.max(this.state.dragX, input.mouseX);
    const y0 = Math.min(this.state.dragY, input.mouseY), y1 = Math.max(this.state.dragY, input.mouseY);
    // 屏幕四角投到地面
    const corners: [number, number][] = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
    let minX = Infinity, maxX = -Infinity, minZ = Infinity, maxZ = -Infinity;
    for (const [sx, sy] of corners) {
      _ndc.set((sx - rect.left) / rect.width * 2 - 1, -((sy - rect.top) / rect.height) * 2 + 1);
      _raycaster.setFromCamera(_ndc, camera);
      if (_raycaster.ray.intersectPlane(_plane, _hit)) {
        minX = Math.min(minX, _hit.x); maxX = Math.max(maxX, _hit.x);
        minZ = Math.min(minZ, _hit.z); maxZ = Math.max(maxZ, _hit.z);
      }
    }
    if (!Number.isFinite(minX)) return;
    _box.set(minX, -Infinity, minZ, maxX, Infinity, maxZ);
    const append = input.down('ShiftLeft');
    const remove = input.down('ControlLeft');
    if (!append && !remove) this.clearSelection(world);
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (!world.entities.isAlive(id)) continue;
      if (world.unit.team[id] !== Team.Player) continue;
      const kind = world.unit.kind[id]!;
      if (isStructureKind(kind) || isResourceKind(kind) || kind === EntityKind.Projectile) continue; // 框选只选单位
      _a.x = world.transform.px[id]!; _a.y = 0; _a.z = world.transform.pz[id]!;
      if (!_box.contains(_a)) continue;
      if (remove) world.unit.selected[id] = 0;
      else world.unit.selected[id] = 1;
    }
    this.syncIds(world);
  }

  private clickSelect(world: World, input: InputManager, camera: THREE.Camera, canvas: HTMLCanvasElement): void {
    this.screenToGround(input, camera, canvas, _b);
    let best = -1, bestD = 6;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (!world.entities.isAlive(id) || world.unit.team[id] !== Team.Player) continue;
      const dx = world.transform.px[id]! - _b.x, dz = world.transform.pz[id]! - _b.z;
      const d = Math.hypot(dx, dz);
      if (d < bestD) { bestD = d; best = id; }
    }
    const append = input.down('ShiftLeft'), remove = input.down('ControlLeft');
    if (best >= 0 && best === this.lastClickId && performance.now() - this.lastClickTime < 300) {
      // 双击选同类
      const kind = world.unit.kind[best]!;
      this.clearSelection(world);
      for (let id = 0; id < Config.MAX_ENTITIES; id++) {
        if (world.entities.isAlive(id) && world.unit.team[id] === Team.Player && world.unit.kind[id] === kind) {
          world.unit.selected[id] = 1;
        }
      }
    } else {
      if (!append && !remove) this.clearSelection(world);
      if (best >= 0) world.unit.selected[best] = remove ? 0 : 1;
    }
    this.lastClickId = best; this.lastClickTime = performance.now();
    this.syncIds(world);
  }

  private selectIds(world: World, ids: readonly EntityId[]): void {
    this.clearSelection(world);
    for (const id of ids) if (world.entities.isAlive(id)) world.unit.selected[id] = 1;
    this.syncIds(world);
  }

  private syncIds(world: World): void {
    const ids = this.state.ids;
    ids.length = 0;
    for (let id = 0; id < Config.MAX_ENTITIES; id++) {
      if (world.entities.isAlive(id) && world.unit.selected[id] === 1) ids.push(id);
    }
    world.events.emit('selection:changed', { ids });
  }

  refresh(world: World): void { this.syncIds(world); }

  /** 读档/重开：清空编队与点击记录，避免旧实体 id 复用后误选。 */
  reset(world: World): void {
    for (const g of this.groups) g.length = 0;
    this.lastClickId = -1; this.lastClickTime = 0;
    this.clearSelection(world);
  }

  clearSelection(world: World): void {
    for (let id = 0; id < Config.MAX_ENTITIES; id++) world.unit.selected[id] = 0;
    this.state.ids.length = 0;
    world.events.emit('selection:changed', { ids: this.state.ids });
  }
}
