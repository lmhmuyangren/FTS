// 命令控制器：右键智能决策（移动/攻击/采集/建造），相机平移/缩放/旋转，命令卡快捷键。
import type { World } from '../core/World';
import { EntityId, Team } from '../core/Types';
import { EntityKind } from '../core/Types';
import { Config } from '../core/Config';
import type { InputManager } from './InputManager';
import type { SelectionController } from './SelectionController';
import type { CameraRig } from '../render/CameraRig';
import type { CommandBuffer } from '../systems/SimContext';
import { CommandType } from '../systems/SimContext';
import * as THREE from 'three';

const _ray = new THREE.Raycaster();
const _ndc = new THREE.Vector2();
const _plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
const _hit = new THREE.Vector3();

export class CommandController {
  /** 建造模式：待放置的建筑 kind（0=无）。 */
  buildKind = 0;

  update(
    world: World, input: InputManager, sel: SelectionController, rig: CameraRig,
    commands: CommandBuffer, camera: THREE.Camera, canvas: HTMLCanvasElement, dt: number,
  ): void {
    if (input.heroModeActive) return;
    // 相机平移：方向键（A/S 留给攻击移动/停止，避免与相机按键冲突）
    const panSpeed = 40 * dt;
    let dx = 0, dz = 0;
    if (input.down('ArrowUp')) dz -= panSpeed;
    if (input.down('ArrowDown')) dz += panSpeed;
    if (input.down('ArrowLeft')) dx -= panSpeed;
    if (input.down('ArrowRight')) dx += panSpeed;
    rig.pan(dx, dz);
    if (input.wheel !== 0) rig.zoom(input.wheel * 0.05);
    if (input.middleDown) rig.rotate(-input.mouseDX * 0.005);
    if (input.pressed('BracketLeft')) rig.setPitch(rig.pitch - 0.05);
    if (input.pressed('BracketRight')) rig.setPitch(rig.pitch + 0.05);

    // 建造模式取消
    if (input.pressed('Escape')) this.buildKind = 0;

    // 右键命令
    if (input.rightJust && sel.state.ids.length > 0) {
      const rect = canvas.getBoundingClientRect();
      _ndc.set((input.mouseX - rect.left) / rect.width * 2 - 1, -((input.mouseY - rect.top) / rect.height) * 2 + 1);
      _ray.setFromCamera(_ndc, camera);
      _ray.ray.intersectPlane(_plane, _hit);
      const wx = _hit.x, wz = _hit.z;
      // 找光标下的实体（最近）
      let under: EntityId = -1, bestD = 5;
      for (let id = 0; id < Config.MAX_ENTITIES; id++) {
        if (!world.entities.isAlive(id)) continue;
        const d = Math.hypot(world.transform.px[id]! - wx, world.transform.pz[id]! - wz);
        if (d < bestD) { bestD = d; under = id; }
      }
      const ids = sel.state.ids.slice(); // 命令缓冲持有引用到下一 tick，需要拷贝
      const workers = ids.filter((id) => world.unit.kind[id] === EntityKind.Worker);
      if (this.buildKind !== 0) {
        if (workers.length > 0) {
          commands.push(CommandType.Build, workers, wx, wz, -1, this.buildKind);
        } else {
          world.events.emit('toast', { text: '需要选中工人才能建造', duration: 1.5 });
        }
        this.buildKind = 0;
      } else if (under >= 0 && world.unit.team[under] !== Team.Player && world.unit.team[under] !== Team.Neutral) {
        commands.push(CommandType.Attack, ids, wx, wz, under);
      } else if (under >= 0 && (world.unit.kind[under] === EntityKind.Crystal || world.unit.kind[under] === EntityKind.EnergyNode) && workers.length > 0) {
        commands.push(CommandType.Harvest, workers, 0, 0, under);
      } else {
        commands.push(CommandType.Move, ids, wx, wz);
      }
    }

    // 命令卡快捷键
    if (sel.state.ids.length > 0) {
      if (input.pressed('KeyS')) commands.push(CommandType.Stop, sel.state.ids.slice());
      if (input.pressed('KeyA')) {
        const rect = canvas.getBoundingClientRect();
        _ndc.set((input.mouseX - rect.left) / rect.width * 2 - 1, -((input.mouseY - rect.top) / rect.height) * 2 + 1);
        _ray.setFromCamera(_ndc, camera);
        _ray.ray.intersectPlane(_plane, _hit);
        commands.push(CommandType.AttackMove, sel.state.ids.slice(), _hit.x, _hit.z);
      }
    }
  }
}
