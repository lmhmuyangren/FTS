// 编队队形：按目标点生成槽位（网格/环形），供大部队移动使用。
import { Vec3Like } from '../core/Types';

export const enum FormationType { Line = 0, Grid = 1, Wedge = 2 }

/** 把第 index 个单位分配到以 (cx,cz) 为中心、面向 yaw 的队形槽位（写入 out）。 */
export function formationSlot(
  out: Vec3Like, type: FormationType, index: number, count: number,
  cx: number, cz: number, yaw: number, spacing = 2.2,
): void {
  const c = Math.cos(yaw), s = Math.sin(yaw);
  let lx = 0, lz = 0;
  if (type === FormationType.Line) {
    lx = (index - (count - 1) / 2) * spacing;
  } else if (type === FormationType.Grid) {
    const cols = Math.ceil(Math.sqrt(count));
    const row = Math.floor(index / cols), col = index % cols;
    lx = (col - (cols - 1) / 2) * spacing;
    lz = (row - (Math.ceil(count / cols) - 1) / 2) * spacing;
  } else { // Wedge 楔形
    const row = Math.floor((1 + Math.sqrt(1 + 8 * index)) / 2);
    const col = index - (row * (row - 1)) / 2;
    lx = (col - row / 2) * spacing;
    lz = -row * spacing;
  }
  // 旋转到世界方向
  out.x = cx + lx * c - lz * s;
  out.z = cz + lx * s + lz * c;
  out.y = 0;
}
