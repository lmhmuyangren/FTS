// 全局仿真与渲染配置常量（数值集中管理，便于调参）。
export const Config = {
  // 仿真
  TICK_RATE: 30,
  FIXED_DT: 1 / 30,
  MAX_CATCHUP_TICKS: 5,
  MAX_ENTITIES: 4096,
  MAX_UNITS: 500,

  // 地图（网格 256x256，世界尺寸 256 单位 => 每格 1 单位）
  GRID_SIZE: 256,
  CELL_SIZE: 1,
  MAP_EXTENT: 128, // 世界坐标范围 [-128, 128]

  // 战争迷雾
  FOG_GRID: 128,
  FOG_UPDATE_INTERVAL: 0.2,

  // 渲染
  MAX_PIXEL_RATIO: 2,
  SHADOW_MAP_SIZE: 2048,
  CAMERA_MIN_PITCH: 45 * Math.PI / 180,
  CAMERA_MAX_PITCH: 80 * Math.PI / 180,
  HERO_FOV: 70,
  CAMERA_TRANSITION: 0.35,
  LOW_QUALITY_PIXEL_RATIO: 1,
  /** 空军单位（直升机）相对地形高度的悬停高度（米）。 */
  AIR_ALTITUDE: 9,

  // 玩法
  HERO_RESPAWN: 15,
  SUPPLY_CAP: 200,
  START_CRYSTAL: 500,
  START_ENERGY: 200,

  // 空间划分
  SPATIAL_CELL: 4,
} as const;
