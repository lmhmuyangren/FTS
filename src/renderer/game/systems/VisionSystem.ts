// 视野系统：基于视野网格（64x64）计算可见/已探索三态，供迷雾渲染使用。
import { Config } from '../core/Config';
import type { World } from '../core/World';
import { Team } from '../core/Types';
import { EntityKind } from '../core/Types';

const G = Config.FOG_GRID;

export class VisionState {
  /** 三态：0=未探索, 1=已探索, 2=当前可见。 */
  readonly visible = new Uint8Array(G * G);
  readonly explored = new Uint8Array(G * G);
  /** 上一批可见（用于渐变动画）。 */
  timer = 0;
  version = 0;

  worldToCell(x: number, z: number): [number, number] {
    const cx = Math.floor((x + Config.MAP_EXTENT) / (Config.MAP_EXTENT * 2) * G);
    const cz = Math.floor((z + Config.MAP_EXTENT) / (Config.MAP_EXTENT * 2) * G);
    return [Math.max(0, Math.min(G - 1, cx)), Math.max(0, Math.min(G - 1, cz))];
  }

  isVisible(x: number, z: number): boolean {
    const [cx, cz] = this.worldToCell(x, z);
    return this.visible[cz * G + cx] === 2;
  }
}

/** 每 0.2s 更新一次迷雾视野（不每帧更新）。 */
export function visionSystem(world: World, vision: VisionState, dt: number, team: Team = Team.Player): void {
  vision.timer += dt;
  if (vision.timer < Config.FOG_UPDATE_INTERVAL) return;
  vision.timer = 0;
  vision.visible.fill(0);
  const { transform, unit } = world;
  const cellWorld = Config.MAP_EXTENT * 2 / G;
  for (let id = 0; id < Config.MAX_ENTITIES; id++) {
    if (!world.entities.isAlive(id) || unit.team[id] !== team) continue;
    const r = world.vision.radius[id]!;
    if (r <= 0) continue;
    const [ccx, ccz] = vision.worldToCell(transform.px[id]!, transform.pz[id]!);
    const cr = Math.ceil(r / cellWorld);
    for (let dz = -cr; dz <= cr; dz++) {
      for (let dx = -cr; dx <= cr; dx++) {
        if (dx * dx + dz * dz > cr * cr) continue;
        const cx = ccx + dx, cz = ccz + dz;
        if (cx < 0 || cz < 0 || cx >= G || cz >= G) continue;
        const i = cz * G + cx;
        vision.visible[i] = 2;
        vision.explored[i] = 1;
      }
    }
    void EntityKind;
  }
  vision.version++;
}
