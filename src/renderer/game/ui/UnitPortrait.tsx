// 单位头像（程序化色块占位，无美术资源时替代）。
import React from 'react';
import { EntityKind } from '../core/Types';
import { isAirKind, isStructureKind, isVehicleKind } from '../core/Kinds';

interface Props { kind: EntityKind; team: number; hp: number; maxHp: number; size?: number }

function iconFor(kind: number): string {
  if (kind === EntityKind.Hero) return '★';
  if (isAirKind(kind)) return '✈';
  if (isStructureKind(kind)) return '▣';
  if (isVehicleKind(kind)) return '▲';
  if (kind === EntityKind.Medic) return '✚';
  if (kind === EntityKind.RpgSoldier) return '◆';
  return '●';
}

export const UnitPortrait: React.FC<Props> = ({ kind, team, hp, maxHp, size = 40 }) => {
  const color = team === 1 ? '#4cf' : '#f44';
  const hpPct = maxHp > 0 ? Math.max(0, hp / maxHp) : 1;
  return (
    <div className="unit-portrait" style={{ width: size, height: size, borderColor: color }}>
      <span className="portrait-icon">{iconFor(kind)}</span>
      <div className="portrait-hp" style={{ width: `${hpPct * 100}%` }} />
    </div>
  );
};
