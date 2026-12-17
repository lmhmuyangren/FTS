# 士兵模型截图集（历史）

本文件夹集中存放初代程序化士兵（`tools/blender/render_soldier_screenshots.py`）的离线渲染截图，
属于早期迭代的历史证据。当前角色已升级为 MPFB2 真人人体 + 战术穿戴（见
`screenshots/final_human/` 与 `screenshots/human_gear/`）。

## 静态多角度

| 文件 | 说明 |
|---|---|
| `01_front.png` | 正面（面朝 +Y，持枪方向） |
| `02_left.png` | 左侧 |
| `03_right.png` | 右侧 |
| `04_back.png` | 背面 |
| `05_isometric.png` | 等距 3/4 视角（与 RTS 视角相近） |
| `06_head_closeup.png` | 头部/头盔特写 |
| `07_weapon_closeup.png` | 武器特写 |

## 骨骼动画姿势

| 文件 | 动作 |
|---|---|
| `08_anim_idle.png` | 待机 |
| `09_anim_walk.png` | 行走 |
| `10_anim_run.png` | 奔跑 |
| `11_anim_shoot.png` | 射击（举枪后坐） |
| `12_anim_hit.png` | 受击 |
| `13_anim_die.png` | 倒地死亡 |

## 说明

- 历史模型源文件：初代程序化士兵（47 节点 / 1 骨架 / 6 段程序动画），已被 `soldier.glb`（MPFB2 + UAL1，53 骨骼 / 12 段动捕）取代。
- 渲染脚本：`tools/blender/render_soldier_screenshots.py`（旧版 Blender 渲染，仅存档）。
- 当前角色的多角度、姿态与动画预览请查看 `screenshots/final_human/`；总览请查看 `screenshots/showcase/asset_showcase.png`。
