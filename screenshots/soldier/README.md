# 士兵模型截图集

本文件夹集中存放士兵模型的渲染截图，全部由 Blender 4.5.5 LTS 离线渲染生成。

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

- 模型源文件：`src/renderer/assets/models/soldier.glb`（47 节点 / 1 骨架 / 6 段动画）。
- 渲染脚本：`tools/blender/render_soldier_screenshots.py`。
- 这些截图用于快速检视模型轮廓、比例、装备与动画；运行时由 Three.js 加载同一 GLB 并用 AnimationMixer 播放。
- 当前模型为程序化生成的写实轮廓（非商业高精度人工雕刻），详见项目 README「已知限制」。
