# 3D 模型来源清单

本目录模型由本项目用 **Blender 4.5.5 LTS**（免费开源）程序化生成，生成脚本：
- `tools/blender/generate_models.py` — 士兵骨架、蒙皮分件、步枪、道具、6 段骨骼动画
- `tools/blender/make_variants.py` — 从 soldier.glb 派生 worker/hero 配色变体

导出格式：glTF 2.0 二进制（GLB），Y-up，含骨骼（skin）与动画片段。

| 文件 | 内容 |
|---|---|
| `soldier.glb` | 士兵：47 节点 / 1 skin / 6 动画（idle, walk, run, shoot, hit, die） |
| `worker.glb` | 工程兵配色变体（含相同动画） |
| `hero.glb` | 英雄配色变体（含相同动画） |
| `prop_Prop_WoodCrate.glb` | 木箱 |
| `prop_Prop_AmmoBox.glb` | 弹药箱（金属） |
| `prop_Prop_TankTrap.glb` | 反坦克障碍 |
| `prop_Prop_Sandbag_*.glb` | 沙袋 |

模型走「写实人体比例（约 1.82m）+ 写实战术装备轮廓 + PBR 材质」路线；
运行时由 `ModelLoader.ts` 异步加载，`AnimatedSoldierRenderer.ts` 用 AnimationMixer 按单位状态播放动画。
缺失时 `InstancedUnitRenderer` 的程序化几何体作为回退，保证工程离线可运行。

> 真实动作捕捉数据需要商业授权或自行录制；本项目使用程序化关键帧动画模拟相同动作节奏，
> 这是 README「已知限制」中明确记录的限制之一。
