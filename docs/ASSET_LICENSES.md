# 资产许可与来源

> 本项目是免费非商业 Demo。所有第三方资产的许可证与署名在此集中登记；
> 具体尺寸、面数与逐项来源见 `src/renderer/assets/models/MANIFEST.md`。

## 1. 角色与程序化贴图

| 资产 | 来源 | 许可 |
|---|---|---|
| `soldier.glb` / `worker.glb` / `hero.glb`（真人级） | Blender 5.3.1 + MPFB2（MakeHuman）生成完整真人肉体与骨架；UAL1 真人动捕重定向；`tools/blender/add_clothing.py` 叠加 83 件战术穿戴（9 个 `Gear_*` 合并蒙皮网格）；`tools/blender/finalize_human.py` 重建 PBR 并导出（43,534 tris / 18 材质 / 53 骨 / 12 clip） | 人体网格/骨架/穿戴/导出产物本项目原创；底层见下方 MakeHuman、MPFB2 资产与 UAL1 |
| 角色 LOD1/LOD2、FBX、胶囊碰撞体 | `tools/blender/export_character_lods.py` 由 MPFB2 角色 GLB 派生（`asset-pipeline/models/characters/`） | 同上（衍生自 MPFB2 角色） |
| `SM_SupplyCrate`（几何 / UV / 烘焙贴图 / 渲染） | 本项目 `tools/blender/generate_supply_crate.py`、`render_supply_crate.py`、`viewer_studio.py` 原创 | 本项目原创 |
| 6 个旧版占位道具 v4（`prop_Prop_{WoodCrate,AmmoBox,TankTrap,Sandbag_0_0,Sandbag_0_1,Sandbag_1_0}.glb`，几何/烘焙 BaseColor/Normal/ORM/渲染） | 本项目 `tools/blender/upgrade_legacy_props.py`（v4）原创；`asset-pipeline/blend/legacy_*.blend` 与 `textures/legacy/` 为源与中间产物 | 本项目原创 |
| 武器 3 个（`weapons/{rifle,sniper,pistol}.glb`）与 FX 6 个（`fx/{explosion_fireball,smoke_puff,dust_debris,muzzle_flash,tracer,shell_casing}.glb`） | 并行应用脚本 `tools/blender/generate_weapons.py`、`generate_fx.py` 生成；贴图复用本项目 `lib_textures.py` 程序化贴图（武器）/纯色材质（FX） | 本项目原创（质量问题见 `docs/ASSET_REVIEW.md` §2） |
| `hq.glb` / `barracks.glb` / `factory.glb` | 本项目 `tools/blender/generate_buildings.py` 程序化生成 | 本项目原创 |
| 角色 PBR 贴图（迷彩/织物/皮肤/金属/头盔/背心/帆布/尼龙/皮革/靴子等，含 `camo_hero_albedo.png`、`camo_worker_albedo.png`、`boots_dark_albedo.png` 派生贴图） | `tools/blender/lib_textures.py`、`add_clothing.py`、`finalize_human.py` 程序化生成/派生 | 本项目原创 |
| 建筑 PBR 贴图（混凝土/涂装钢板/帆布） | 同上 | 本项目原创 |
| 初代低模与动画 | `tools/blender/generate_models.py` | 本项目原创 |

### 1.1 MakeHuman / MPFB2（真人人体与系统资产）

- **MakeHuman**（<https://www.makehuman.org>）：开源 3D 人体生成工具，**GPL-3.0**。
- **MPFB2**：MakeHuman 的 Blender 扩展（Blender 内的人体生成插件），随 MakeHuman 以 GPL 分发。
- 本项目使用 MPFB2 生成的真实人体网格（含 MakeHuman 自带的真实皮肤、眼睛、眉毛、睫毛、
  头发、工装、鞋等 **系统资产**），并在其上添加本项目原创的战术穿戴网格。这些系统资产随 MakeHuman 以 GPL-3.0 提供，
  可商用但需遵守 GPL（衍生作品以 GPL 发布或提供等价许可）。
- 仅作为离线建模工具链使用，不随游戏运行时分发；游戏内只分发导出后的 GLB 产物。

### 1.2 UAL1 动作库（真人动捕）

- **UAL1（Universal Animation Library）** 由 **Quaternius** 提供，**MIT 许可**。
  <https://github.com/Quaternius/UniversalAnimationLibrary>
- 本项目用其 12 段真人动捕动作（idle/walk/run/sprint/crouch/aim/shoot/reload/hit/die/interact）
  重定向到真人骨架，属 MIT 许可下可商用、可修改、需保留版权与许可声明的用法。
- 动作数据为动捕表演，随项目分发时保留 MIT 声明（见 `docs/ASSET_LICENSES.md` 本节）。

> 角色动画为真人动捕重定向，不再是程序化关键帧；MakeHuman 系统资产遵循 GPL-3.0。

## 2. 道具（Poly Haven，CC0）

`src/renderer/assets/models/props/` 下 12 个 GLB 均由
`tools/blender/convert_props.py` 从 [Poly Haven](https://polyhaven.com) 的 1k glTF
转换而来。Poly Haven 资产采用 **CC0 1.0 Universal**（公共领域贡献），
可复制、修改、分发和商业使用，无需署名。本项目仍保留逐项来源链接：
见 `props/manifest.json` 的 `source` 字段。

`fir_tree_01` 未纳入（约 700 万面 / 478 MB）。

## 3. 载具（Defilade Community Mods，非商业）

| 文件 | 作者 | 许可/条件 |
|---|---|---|
| `vehicles/t64.glb` | 原模型 **Muhamad Mirza Arrafi**（[Sketchfab](https://sketchfab.com/3d-models/58321766e5b64399aa2679ca6f6da297)，CC BY 4.0）；社区材质/比例/节点调整 | 随整合包分发适用非商业许可；**必须署名** |
| `vehicles/bmpt.glb` | **rran81**，源自 *BMPT Terminator – Russian Army (WARNO mod)*；社区整理 | 随整合包分发适用非商业许可 |
| `vehicles/mlrs_himars.glb` | **rran81**，源自 *M142 HIMARS – US Army (WARNO mod)*（[Sketchfab](https://sketchfab.com/3d-models/m142-himars-us-army-warno-mod-77813273fa3f4064988284465d452f37)）；`convert_defilade_mod_vehicles.py` 转制（缩放/归中/合并 + LOD1/2 + 碰撞 + FBX） | Sketchfab Standard，经 Defilade Community Mods 非商业分发；**必须署名** |
| `vehicles/spaag_pantsir.glb` | **rran81**，源自 *Pantsir-S1 SPAAGM – Russian Army (WARNO mod)*（[Sketchfab](https://sketchfab.com/3d-models/pantsir-s1-spaagm-russian-army-warno-mod-186abc9a365b49f7b5639ae1b7c4416e)）；同上转制 | Sketchfab Standard，经 Defilade Community Mods 非商业分发；**必须署名** |
| `vehicles/howitzer_d30.glb` | **42manako**，*D-30 howitzer*（[Sketchfab](https://sketchfab.com/3d-models/d-30-howitzer-0f37641766054d9c9ff0666158b26426)）；同上转制 | **CC-BY-4.0**（必须署名 42manako） |

- 整合包作者：**香草的萌物主（VannilaCat）**
- 仓库：<https://github.com/VannilaCat/Defilade-Community-Mods>
- 许可全文：`src/renderer/assets/models/vehicles/LICENSE.txt`
- 署名与改动：`src/renderer/assets/models/vehicles/README.md`

许可要点（原文为准）：

1. 允许免费、非商业地使用、复制、修改、重新打包与分享，需保留许可、版权声明与署名。
2. 修改版需明确标记，并注明主要改动；不得暗示原作者背书。
3. 不得以付费解锁、付费下载、捆绑付费产品等方式分发。
4. **商业用途须事先取得版权方书面授权**；底层第三方材料仍需各自权利人许可。
5. 本项目仅在运行时缩放/旋转模型以匹配游戏单位，未修改 GLB 内部数据。

> **商业发行前必须替换这些载具模型，或取得 VannilaCat 与相应原作者的书面授权。**
>
> 补充集新增资产（`fortifications/` 8、`buildings/` 5 栋 Defilade 建筑、`vehicles/` 10 辆程序化载具、
> `weapons/` 5 件支援武器、`fx_support/` 4 个 FX、4 个角色职业变体及 20 张职业贴图）均为**本项目原创**
> （本项目脚本 + 程序化贴图），随项目分发；其作者/许可元数据写在 `docs/DEFILADE_SET.md` 与各指标 JSON。

## 4. 工具与运行时

| 组件 | 版本 | 许可 |
|---|---|---|
| Three.js | 0.169 | MIT |
| Electron / electron-vite / electron-builder | 31 / 2 / 24 | MIT |
| React | 18 | MIT |
| PlayCanvas Engine（独立资产检视器） | 2.24.4 | MIT |
| Blender | 5.3.1（本机安装 `D:\Program Files\Blender Foundation\Blender 5.3`；旧 4.5.5 便携版已停用） | GPL-2.0-or-later（仅作为离线建模工具，不随游戏分发） |
| MakeHuman / MPFB2 | 最新 | GPL-3.0（离线人体生成工具链，不随游戏分发） |
| UAL1（Universal Animation Library） | Quaternius | MIT（动捕动作库，随游戏产物分发需保留声明） |
| blender-mcp | 最新 | MIT（开发工具，不随游戏分发） |
| Godot（模型导入验证） | 4.5.1 | MIT（开发工具，不随游戏分发） |

补充说明：

- `tools/godot_verify/` 使用 Godot 4.5.1 无界面 `--import` 导入全部 41 个验证 GLB（`SM_SupplyCrate.glb`、
  更新后的三角色 GLB、角色 LOD1/LOD2 与碰撞胶囊、12 个 Poly Haven 道具、6 个 v4 旧道具、3 武器、6 FX、
  3 建筑、2 载具，以及源目录中的 2 个 `models/human/` 中间 GLB）并输出 `verify_report.json`（41/41 ok）；
  结构校验由 `verify_glb_report.py` 以相同的 GLB accessor 语义完成。
- UAL1 的 MIT 许可要求随分发保留版权与许可声明；本项目在 `docs/ASSET_LICENSES.md`（本节）与 `README.md` 中保留。
- `asset-pipeline/` 下的 `.blend`、烘焙贴图、渲染图与 FBX 均为离线交付物，不进入游戏运行时包体。

PlayCanvas 仅用于 `tools/playcanvas-viewer/` 的本地资产检视，不进入游戏运行时；
引擎副本位于 `tools/playcanvas-viewer/vendor/playcanvas.min.js`。

## 5. 音效

游戏内所有音效由 `src/renderer/game/audio/SoundBank.ts` 用 Web Audio 振荡器/
噪声实时合成，无外部音频素材，不涉及第三方音频许可。

## 6. 合规检查清单

- [x] 每个第三方 GLB 都有来源 URL 与许可记录。
- [x] 载具目录内保留完整许可原文与署名。
- [x] README / MANIFEST 明确标注非商业限制。
- [x] 未把 Defilade 原游戏素材（贴图、音频、代码）打包进本项目。
- [x] 打包产物只包含 `src/renderer/assets/` 下的资产。
- [ ] 商业发行前替换非商业载具（待办）。
