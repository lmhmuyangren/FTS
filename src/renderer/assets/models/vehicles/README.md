# 载具模型来源与署名

本目录的真实坦克 GLB 来自 **Defilade Community Mods**（作者：香草的萌物主 / VannilaCat），
仅用于本项目的**免费非商业 Demo**。完整许可原文见同目录 `LICENSE.txt`；
商业用途必须事先取得作者书面授权。

| 文件 | 游戏内用途 | 原始模型署名 | 许可 |
|---|---|---|---|
| `t64.glb` | 玩家阵营主战坦克（`tank`） | **T-64 MBT** by [Muhamad Mirza Arrafi](https://sketchfab.com/3d-models/58321766e5b64399aa2679ca6f6da297)，社区调整材质/比例/动画节点 | 原模型 CC BY 4.0；随整合包分发受非商业许可约束 |
| `bmpt.glb` | 敌方阵营主战坦克（`tank`） | **BMPT Terminator – Russian Army (WARNO mod)** by **rran81**，经社区整理 | 随整合包分发受非商业许可约束 |

- 仓库：<https://github.com/VannilaCat/Defilade-Community-Mods>
- 原始路径：`mods/russian-armor/game/mods/russian_armor/{t64,bmpt}.glb`
- 本项目所做的改动：仅运行时按包围盒统一缩放、把长轴对齐到游戏 `+Z` 朝向；
  未修改 GLB 内的网格、材质贴图与节点名称。
- T-64：5 网格 / 5 材质 / 5 张贴图 / 41,648 三角形 / 3.37 MB。
- BMPT：32 网格 / 5 材质 / 13 张贴图 / 39,024 三角形 / 17.51 MB。
- 两者均使用 `KHR_materials_specular`；Three.js GLTFLoader 原生支持。

> 若将来转为商业发行，必须替换为本项目自制或明确允许商用的载具模型，
> 或联系 VannilaCat 与相应原作者取得书面授权。

## 补充集载具（2026-12-17）

同目录还包含 Defilade 资产补充集新增的 13 个载具 GLB：

- **社区 MOD 转制（署名/非商业）**：`mlrs_himars.glb`（*M142 HIMARS – US Army (WARNO mod)* by rran81，Sketchfab Standard，经 Defilade Community Mods 非商业分发）、
  `spaag_pantsir.glb`（*Pantsir-S1 SPAAGM – Russian Army (WARNO mod)* by rran81，同上）、`howitzer_d30.glb`（*D-30 howitzer* by 42manako，CC-BY-4.0）。
- **本项目原创程序化生成（本项目所有）**：`ifv_bradley` / `apc_stryker` / `mbt_leopard` / `spaag_gepard` / `laser_aa` /
  `attack_heli` / `utility_heli` / `supply_truck` / `ammo_truck` / `excavator`。
- 运行时加载：`t64`、`bmpt`、`ifv_bradley`、`apc_stryker`、`howitzer_d30`、`mlrs_himars`（见 `render/VehicleRenderer.ts`）；
  逐项尺寸/面数/LOD 见 `docs/DEFILADE_SET.md`，许可汇总见 `docs/ASSET_LICENSES.md`。
