# 资产管线交付说明（Blender 5.3.1）

本目录是 `tools/blender/` 脚本产出的全部新资产、源文件、PBR 贴图、指标与渲染证据。
工具链统一使用本机安装的 **Blender 5.3.1**：

```text
D:\Program Files\Blender Foundation\Blender 5.3\blender.exe
```

> 旧的便携版 Blender 4.5.5 已停用；`tools/blender/boot_mcp.py` / `start_mcp_server.py`、文档与下载脚本均已切到 5.3.1。

## 目录结构

```text
asset-pipeline/
  blend/
    AssetShowcase.blend          实时 Blender 中的总览场景（8 行 36 件：角色/CC0 道具/补给箱/旧版道具/武器/FX/载具/建筑）
    legacy_Prop_*.blend          6 个旧版占位道具 v4 源文件（木箱/弹药箱/拒马/3 种沙袋）
    SM_SupplyCrate.blend         补给箱源文件（高模/低模/LOD/碰撞）
  models/
    SM_SupplyCrate.glb / .fbx    静态 PBR 资产（LOD0/1/2 + 碰撞）
    characters/
      SM_Human_Soldier_LOD0.glb  LOD0（= 游戏内 soldier.glb）
      SM_Human_Soldier_LOD1.glb  减面 LOD1
      SM_Human_Soldier_LOD2.glb  减面 LOD2
      SM_Human_Soldier.fbx       角色 FBX（LOD0 + 12 clip + 内嵌贴图）
      SM_Human_Soldier_Collision.glb  胶囊碰撞代理
  textures/                      SM_SupplyCrate 全套烘焙贴图（PNG）
  renders/                       补给箱 Cycles 成品渲染（front / back / lods）
  asset_audit.json               42 个 GLB 的自动审计（tools/audit_assets.py）
  crate_build.json / crate_bake.json / crate_metrics.json
  legacy_props_metrics.json      旧版占位道具 v4（三角面/字节/包围盒/烘焙统计/贴图名）
  human_gear_metrics.json        穿戴源 → 蒙皮合并网格（含遮罩与迷彩烘焙统计）
  human_export_metrics.json      角色 GLB 导出指标（三变体）
  human_lod_metrics.json         LOD / FBX / 碰撞指标
```

> 逐资产审阅结论与并行运行应用（武器/FX/图库）的问题清单见 `docs/ASSET_REVIEW.md`；全量数字见 `docs/ASSET_AUDIT.md` 与 `asset_audit.json`。

## 约定

| 项 | 约定 |
|---|---|
| 单位 | 米（1 BU = 1 m），原点位于地面中心 |
| 轴向 | Blender Z-up、正面 `-Y`；glTF Y-up、正面 `+Z` |
| 命名 | `SM_<PascalName>` 静态网格；`SM_Human_Soldier_LOD{0,1,2}` / `_Collision`；材质 `M_<Name>` |
| UV | 全部展开、无重叠，落在 [0,1]；角色穿戴按材质合并后用网格单元拼图打包（每件独立单元） |
| 贴图 | BaseColor / Normal / Roughness / Metallic / AO / ORM / Curvature；导出 GLB 内嵌压缩贴图 |
| 角色 | 先构建完整肉体（MPFB2 真人网格），再穿工装、加 83 件战术穿戴（合并为 9 个 `Gear_*` 蒙皮网格），权重蒙皮，最后导出 |
| 优化 | 每个新资产含 LOD0/1/2 与碰撞体；面数见下表 |
| 导出 | GLB（glTF 2.0 二进制）+ FBX；Godot 4.5.1 导入验证 |

## 交付物 1：`SM_SupplyCrate`（原创，程序化 PBR 补给箱）

生成脚本：`tools/blender/generate_supply_crate.py`（建模 + UV + 烘焙 + 导出）。
渲染脚本：`tools/blender/render_supply_crate.py` + `tools/blender/viewer_studio.py`（Cycles CPU）。

| 项 | 数值 |
|---|---|
| 尺寸（长×宽×高） | 1.25 × 0.7875 × 0.7725 m |
| 高模 | 133,948 tris（仅用于烘焙） |
| LOD0 | 5,232 tris / 3,450 verts（100%） |
| LOD1 | 2,354 tris（45.0%） |
| LOD2 | 836 tris（16.0%） |
| 碰撞体 | `SM_SupplyCrate-col`，12 tris 盒体 |
| GLB 内三角面合计 | 8,434（LOD0+LOD1+LOD2+碰撞） |
| 材质 | `M_SupplyCrate_PBR`（1 材质；内嵌 BaseColor / Normal / ORM 三张图） |
| 烘焙贴图（1024² PNG） | `SM_SupplyCrate_BaseColor / Normal / Roughness / Metallic / AO / ORM / Curvature` |
| UV | 1024² 展开，占用 64.4%（0.6438），重叠像素 0，范围 [0.004, 0.996]，无越界 |
| 烘焙 | Normal：高模→低模切线空间，cage 0.04 m；AO：Cycles 0.2 m；Metallic：自发光标量通道；Curvature：由法线/曲率导出 |
| 导出 | `models/SM_SupplyCrate.glb`（3,069,216 B）、`models/SM_SupplyCrate.fbx`（202,268 B） |
| 渲染证据 | `renders/crate_final.png`、`crate_front.png`、`crate_back.png`、`crate_lods.png` |

贴图一致性自检：ORM 的 R/G/B 分别与 AO/Roughness/Metallic 逐像素一致；Curvature 与法线导出曲率一致。

## 交付物 2：角色（MPFB2 真人肉体 + 工装 + 战术穿戴）

### 管线顺序

1. `tools/blender/generate_human_mpfb.py` — MPFB2 生成完整真人人体（皮肤/眼/眉/睫毛/头发/工装/鞋）并绑定 `game_engine` 53 骨骼、蒙皮权重 → `src/renderer/assets/models/human/soldier_rigged.blend`（肉体完整版保留在 `soldier_human.blend`）。
2. `tools/blender/human_retarget.py` — 把 UAL1 动捕重定向到 53 骨骼，烘焙 12 段游戏 clip。
3. `tools/blender/add_clothing.py` — 在 `soldier_rigged.blend` 上加入 83 件穿戴部件，构建蒙皮权重、遮罩被衣物覆盖的肉体面、按材质合并为 9 个 `Gear_*` 蒙皮网格并做 UV 单元打包，派生主色贴图 → `soldier_equipped.blend`。
4. `tools/blender/finalize_human.py` — 把穿戴/身体材质重建为标准 Principled PBR，压缩 >1024 贴图，按变体替换迷彩主色，导出 `soldier.glb / hero.glb / worker.glb`。
5. `tools/blender/export_character_lods.py` — 从 `soldier.glb` 生成 LOD1/LOD2（Decimate Collapse，保留面部细节网格）、FBX 与胶囊碰撞体。
6. `tools/blender/render_human_preview.py` — 从 `.blend` 或 `.glb`（带 `--pose`）做 Cycles 多角度/姿态预览。

### 穿戴构成（`human_gear_metrics.json`）

- 83 件源部件 → 按材质合并为 **9 个 `Gear_*` 蒙皮网格**，合计 **18,904 tris**（`human_gear_metrics.json`；角色 GLB 共 16 个网格 / 18 个图元 / 43,534 tris）：

| 合并网格 | 材质 | Tris | 未加权顶点 |
|---|---|---:|---:|
| `Gear_ClothGear_mesh` | `M_Human_Cloth` | 1,392 | 0 |
| `Gear_Helmet_mesh` | `M_Human_Helmet`（变体 `_Hero` / `_Worker`） | 1,728 | 0 |
| `Gear_LeatherGear_mesh` | `M_Human_Leather` | 7,392 | 0 |
| `Gear_MetalGear_mesh` | `M_Human_Metal` | 772 | 0 |
| `Gear_NylonGear_mesh` | `M_Human_Nylon` | 2,696 | 0 |
| `Gear_PatchGear_mesh` | `M_Human_Patch`（变体 `_Hero` / `_Worker`） | 260 | 0 |
| `Gear_Pouches_mesh` | `M_Human_Canvas` | 1,220 | 0 |
| `Gear_Sleeves_mesh` | `M_Human_Camo`（变体 `_Hero` / `_Worker`） | 1,480 | 0 |
| `Gear_Vest_mesh` | `M_Human_Vest`（变体 `_Hero` / `_Worker`） | 1,964 | 0 |

- 其余 7 个网格：`base`（遮罩后肉体，3 图元，8,636 tris）、`high-poly`（2,040）、`eyebrow001`（192）、`eyelashes01`（368）、`short02`（3,344）、`male_worksuit01`（6,986）、`shoes06`（3,064）。
- 肉体遮罩：权重法删除被穿戴覆盖的身体面 9,060 面（BVH 安全检查：距衣物 >0.12 m 的顶点保持不遮罩，`safety_unmasked = 0`），剩余 8,636 tris；完整肉体仍保留在 `soldier_human.blend`。
- UV：每个源件独立落在自己的网格单元内，合并后全部在 [0.003, 0.998]，无越界。
- 派生贴图：`src/renderer/assets/textures/character/camo_hero_albedo.png`、`camo_worker_albedo.png`、`boots_dark_albedo.png`（在 Blender 5.3 内用 numpy 从原程序化贴图着色，不依赖 PIL）。

### 导出规格（`human_export_metrics.json` / `asset_audit.json`）

| 变体 | 文件大小 | 三角面 | 网格 / 图元 | 材质 | 内嵌贴图 | 骨骼 | 动画 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `soldier.glb` | 12.87 MiB（13,498,852 B） | 43,534 | 16 / 18 | 18 | 32 | 53 | 12 |
| `hero.glb` | 13.45 MiB（14,105,596 B） | 43,534 | 16 / 18 | 18 | 32 | 53 | 12 |
| `worker.glb` | 12.94 MiB（13,564,876 B） | 43,534 | 16 / 18 | 18 | 30 | 53 | 12 |

- 配色：Soldier 橄榄绿头盔/背心 + 林地迷彩；Worker 黄色安全帽 + 橙色反光背心 + 蓝灰迷彩；Hero 黑色头盔/背心 + 红色章 + 深色迷彩。
- 材质（18）：`M_Human_Skin / Lips / Ears / Brow / Lashes / Eye / Hair / Cloth / Leather / Nylon / Canvas / Metal / Boots / Worksuit` + 3 变体覆盖的 `Helmet` / `Vest` / `Patch` / `Camo` / `Worksuit`（`_Hero` / `_Worker` 等，详见 `human_export_metrics.json`），全部 Principled PBR 并由 GLB 内嵌贴图驱动。
- GLB AABB（审计/Godot 读取）：1.002 × 1.714 × 0.60 m（角色高 1.70 m，含穿戴外廓与绑定姿态）。
- 12 段动画（159 通道/段）：`aim` 0.167s、`crouch_idle` 2.933s、`crouch_walk` 2.0s、`die` 2.4s、`hit` 0.333s、`idle` 2.5s、`interact` 2.0s、`reload` 1.667s、`run` 0.933s、`shoot` 0.633s、`sprint` 0.667s、`walk` 1.333s。
- 导入注意：glTF 导入会附带骨骼自定义形状辅助网格 `Icosphere`（42 顶点，集合 `glTF_not_exported`），消费方需按集合/名称过滤（运行时加载器已过滤）。

### LOD / FBX / 碰撞（`human_lod_metrics.json`）

| 交付物 | 三角面 | 比例 | 说明 |
|---|---:|---:|---|
| `characters/SM_Human_Soldier_LOD0.glb` | 43,534 | 100% | 与游戏内 `soldier.glb` 一致 |
| `characters/SM_Human_Soldier_LOD1.glb` | 23,064 | 53.0% | Decimate Collapse，保留 16 网格 / 18 图元 / 53 关节 / 12 clip |
| `characters/SM_Human_Soldier_LOD2.glb` | 10,781 | 24.8% | 同上，面数降至约 1/4 |
| `characters/SM_Human_Soldier.fbx` | 43,534 | — | 16.49 MB，LOD0 + 12 动画 + 内嵌贴图 |
| `characters/SM_Human_Soldier_Collision.glb` | 256 | — | 胶囊代理，半径 0.30 m、高 1.72 m（中心 z = 0.86 m，15,708 B） |

> LOD1/LOD2 保留完整 18 材质与内嵌贴图，因此文件体积仍在 12 MB 左右（12,692,172 B / 12,129,140 B）；面数预算的缩减体现在三角形（23,064 / 10,781），供运行时按距离切换。

## 渲染与验证证据

- 角色预览（由导出的 GLB 渲染）：`screenshots/final_human/` 32 张（三角色 front/back/threeq/head 与 soldier/worker/hero 多姿态）；装备细节：`screenshots/human_gear/`；LOD/FBX/碰撞：`screenshots/asset_review/char_*.png`。
- 逐资产审阅渲染：`screenshots/asset_review/` 85 张（角色 LOD/FBX/碰撞、补给箱 9 张、Poly Haven 24 张、旧道具 v4 24 张、载具 10 张、建筑 12 张）。
- 总览场景渲染与实时窗口截图：`screenshots/showcase/asset_showcase.png`（1920×1080 EEVEE，AgX，8 行 36 件）、`build-temp/desktop.png`（实时 Blender 5.3.1 窗口截图）。
- Godot 4.5.1 验证：`tools/godot_verify/` —— `sync_assets.py` 同步 `src/renderer/assets/models/**.glb`（含 6 个 v4 旧道具、武器 3、FX 6、角色/道具/建筑/载具）+ `SM_SupplyCrate` 与角色 LOD1/LOD2/碰撞，`Godot --headless --import` 导入后用 `verify_glb_report.py` 输出 `verify_report.json`：**41/41 ok，0 失败**。
- 全量 GLB 审计：`python tools/audit_assets.py` → **42** 个 GLB，输出 `asset-pipeline/asset_audit.json` 与 `docs/ASSET_AUDIT.md`（合计 618,481 三角形；唯一警告是碰撞胶囊无 UV，属预期）。

## 实时 Blender 展示（不关闭）

- 实时 Blender 5.3.1 窗口打开 `asset-pipeline/blend/AssetShowcase.blend`，运行 `tools/blender/live_showcase_view.py` 切到 Material Preview + 相机视图、隐藏叠加层并缩放取景（不改动/保存文件）。
- `tools/blender/build_showcase.py` 可用无界面 5.3.1 执行（`blender.exe -b -t 8 --python tools/blender/build_showcase.py`），也可通过 `blender_mcp`（127.0.0.1:9876）在已打开的窗口执行；清空后原生导入全部 **36 件 / 8 行**：角色（Soldier/Worker/Hero，idle 第 12 帧）、Poly Haven CC0 道具 12、`SM_SupplyCrate`（仅显示 LOD0）、旧版占位道具 v4 共 6、武器 3、FX 6、载具 T-64/BMPT、建筑 HQ/Barracks/War Factory；每行有行标题（贴地放在标签前方）与逐件 3D 标签。
- 保存 `AssetShowcase.blend`（`save_version = 0` 不生成 `.blend1`）并渲染 `screenshots/showcase/asset_showcase.png`（1920×1080；按全部真实内容点集 + 标签包围盒迭代取景的对角 36° 俯视相机）。
- 另一并行应用的 `tools/blender/extend_showcase_gear.py` 保持只读未改（其 `import_glb` bug 会污染集合并使重跑清空场景，详见 `docs/ASSET_REVIEW.md`）；当前 `build_showcase.py` 已直接导入武器/FX，无需再运行该脚本。
- 所有建模/烘焙/导出/渲染重跑一律用无界面实例（`blender.exe -b -t 6 --python <script>`），不会干扰或关闭正在展示的窗口。

## 复现命令（PowerShell，在 `rts-game/` 下）

```powershell
$bl = 'D:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$env:BLENDER_USER_RESOURCES = (Join-Path (Get-Location) 'build-temp\mpfb-resources')  # 仅 MPFB 步骤需要
$env:TEMP = (Join-Path (Get-Location) 'build-temp\blender-temp'); $env:TMP = $env:TEMP
New-Item -ItemType Directory -Force $env:TEMP | Out-Null

# 补给箱：建模 + UV + 烘焙 + 导出
& $bl -b -t 6 --python tools/blender/generate_supply_crate.py
& $bl -b -t 6 --python tools/blender/render_supply_crate.py

# 角色（从真人肉体开始 -> 穿戴 -> 导出 -> LOD/FBX/碰撞）
& $bl -b -t 6 --python tools/blender/generate_human_mpfb.py
& $bl -b -t 6 --python tools/blender/human_retarget.py
& $bl -b -t 6 --python tools/blender/add_clothing.py
& $bl -b -t 6 --python tools/blender/finalize_human.py
& $bl -b -t 6 --python tools/blender/export_character_lods.py

# 角色预览（导出的 GLB，含姿态）
& $bl -b -t 6 --python tools/blender/render_human_preview.py -- --src src/renderer/assets/models/soldier.glb --out screenshots/final_human --prefix soldier --views front,threeq,back,head --res 800x1060 --samples 24
& $bl -b -t 6 --python tools/blender/render_human_preview.py -- --src src/renderer/assets/models/soldier.glb --out screenshots/final_human --prefix soldier_aim --views threeq --res 800x1060 --samples 24 --pose aim

# 旧版占位道具 v4（重烘焙 PBR + 自发光通道烘焙金属 BaseColor + 24 张审阅渲染）
& $bl -b -t 8 --python tools/blender/upgrade_legacy_props.py

# 总览 showcase（36 件 / 8 行：角色 + CC0 道具 + 补给箱 + 旧道具 + 武器 + FX + 载具 + 建筑）
& $bl -b -t 8 --python tools/blender/build_showcase.py

# 审计 + Godot 验证
python tools/audit_assets.py
python tools/godot_verify/sync_assets.py
& 'C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\tools\godot\Godot_v4.5.1-stable_win64_console.exe' --headless --path tools/godot_verify --import
python tools/godot_verify/verify_glb_report.py
```

实时窗口查看：

```powershell
Start-Process 'D:\Program Files\Blender Foundation\Blender 5.3\blender.exe' `
  -ArgumentList '"<repo>\asset-pipeline\blend\AssetShowcase.blend" --python "<repo>\tools\blender\live_showcase_view.py"'
```

或先运行 `python tools/blender/start_mcp_server.py`（或让 Blender 启动时执行 `tools/blender/boot_mcp.py`）启动 9876 端口服务，再通过 MCP 在已打开的 Blender 中执行 `tools/blender/build_showcase.py`。注意：不要对当前 `AssetShowcase.blend` 运行另一应用的 `extend_showcase_gear.py`（会破坏集合，见 `docs/ASSET_REVIEW.md`）。

## 来源与许可

| 资产 | 来源 | 许可 |
|---|---|---|
| `SM_SupplyCrate` 几何 / UV / 烘焙贴图 / 渲染 | 本项目 `tools/blender/generate_supply_crate.py`、`render_supply_crate.py`、`viewer_studio.py` 原创 | 本项目原创 |
| 角色人体、系统贴图、基础工装与鞋 | MPFB2 / MakeHuman 系统资产经 `generate_human_mpfb.py` 生成 | GPL-3.0（MakeHuman），离线工具链 |
| 战术穿戴（头盔/背心/背包/腰包/护膝/手套/袖子/扣件）与合并流程 | 本项目 `tools/blender/add_clothing.py` 原创（袖子/手套取自本人体网格壳面） | 本项目原创 |
| 角色迷彩/工装/靴子等贴图派生 | 本项目 `lib_textures.py` 原贴图 + `add_clothing.py` 内着色派生 | 本项目原创 |
| UAL1 动捕动画（12 段） | Quaternius, Universal Animation Library | MIT |
| 旧版占位道具 v4（6 个）几何 / 烘焙贴图 | 本项目 `tools/blender/upgrade_legacy_props.py` 原创 | 本项目原创 |
| 武器 3 个 / FX 6 个（并行应用产出） | `tools/blender/generate_weapons.py`、`generate_fx.py`（贴图复用 `lib_textures.py` 的程序化贴图） | 见 `docs/ASSET_REVIEW.md` §2（质量问题已记录） |
| Poly Haven 道具 / 载具 / 建筑 | 既有来源，见 `docs/ASSET_LICENSES.md` | CC0 / 非商业 / 原创 |

完整许可记录见 `docs/ASSET_LICENSES.md`，逐资产指标与审阅见 `docs/ASSET_AUDIT.md`、`docs/ASSET_REVIEW.md` 与 `src/renderer/assets/models/MANIFEST.md`。

## 已知限制

- LOD1/LOD2 仅做几何减面，未重新烘焙法线；远距离使用。
- FBX 含 12 段动画与内嵌贴图，未单独做引擎回读验证（运行时使用 GLB）；Godot 验证覆盖全部 GLB。
- 碰撞交付为独立胶囊 GLB；游戏运行时单位碰撞仍由代码内移动/选择形状计算。
- 载具 GLB 仍为非商业社区资产，商业发行前须替换或取得授权；T-64/BMPT 无 LOD 与碰撞、UV 采用平铺回绕（t64 仅 BaseColor 贴图，为源资产限制）。
- 42 个 GLB 中仅 8 个内嵌 `TANGENT`（6 个 v4 旧道具 + `SM_SupplyCrate` + `bmpt`），其余由 Three.js 运行时推导切线。
- 建筑 `hq/barracks/factory` 与载具的 UV 故意超出 [0,1]（2 m 三平面平铺 / 平铺回绕）；其余资产 UV 均在 [0,1]。
- 武器/FX 9 个 GLB 由并行应用直接写入 `src/renderer/assets/models/{weapons,fx}/`，已进入审计/Godot/打包流程，但质量未达标（无 FX 贴图、极低模等，详见 `docs/ASSET_REVIEW.md` §2）。


---

## 交付物 3：Defilade 资产补充集（2026-12-17）

对照 Defilade 图鉴截图中缺少的模型种类，补充 **39 个运行时 GLB**（32 个全新原创程序化资产 +
3 个 Defilade 社区 MOD 载具转制 + 4 个角色职业变体），全套走同一 Blender 5.3.1 管线：
单一网格多材质 → `Smart UV Project` + `Pack Islands`（全部落在 [0,1]、无重叠）→ LOD1（45%）/
LOD2（16%）+ `-col` 包围盒碰撞 → GLB（LOD0 运行期 + LOD0/1/2+col 管线）+ FBX（LOD0+col）+
源 `.blend` + 指标 JSON；PBR 为程序化 BaseColor + Normal + Roughness/Metallic 贴图（17 套新贴图 +
既有 `lib_textures.py` 贴图，输出 `textures/defilade_set/`，6.7 MB）。

| 分组 | 资产数 | LOD0 三角形 | 文件 | 指标 |
|---|---:|---:|---|---|
| 工事 `fortifications/` | 8 | 23,628 | 铁丝网 / 地雷 / 伪装网 / 坦克壕沟 / 混凝土墙 / 机枪阵地 / 掩体 / 混凝土掩体 | `defilade_fortifications_metrics.json` |
| 建筑 `buildings/` | 5 | 36,096 | 前哨基地 / 野战哨所 / 研究所 / 直升机坪 / 医疗帐篷 | `defilade_buildings_metrics.json` |
| 程序化载具 `vehicles/` | 10 | 124,320 | 补给卡车 / 弹药卡车 / 主战坦克 / 步兵战车 / 8×8 装甲车 / 自行高炮 / 激光防空车 / 武装直升机 / 通用直升机 / 挖掘机 | `defilade_vehicles_metrics.json` |
| MOD 载具 `vehicles/` | 3 | 63,609 | `mlrs_himars` / `howitzer_d30` / `spaag_pantsir`（转制 + LOD1/2 + 碰撞 + FBX，保留原作者署名 extras） | `defilade_mod_vehicles_metrics.json` |
| 支援武器 `weapons/` | 5 | 14,106 | `mg` / `atgm_launcher` / `mortar` / `rpg` / `grenade`（未触碰并行应用的 rifle/sniper/pistol） | `defilade_weapons_metrics.json` |
| FX 补充 `fx_support/` | 4 | 2,494 | `airstrike_beacon` / `smoke_screen` / `shockwave_ring` / `explosion_hd`（RGBA alphaMode=BLEND） | `defilade_fx_support_metrics.json` |
| 角色职业 | 4 | 174,136 | `medic.glb` / `recon.glb` / `gunner.glb` / `sniper.glb`（同 53 骨 / 12 clip，各含 LOD1/2、FBX、胶囊碰撞） | `defilade_classes_metrics.json` |

- 源 `.blend`：`blend/fortifications/SM_*.blend`、`blend/buildings/SM_*.blend`、`blend/vehicles/SM_*.blend`、
  `blend/weapons/SM_*.blend`、`blend/fx_support/SM_*.blend`；角色职业位于 `models/characters/<class>/`。
- 脚本：`tools/blender/lib_kit.py`、`lib_textures_mil.py`、`generate_defilade_{fortifications,buildings,vehicles,weapons,fx_support}.py`、
  `convert_defilade_mod_vehicles.py`、`export_class_variants.py`；展示由 `build_showcase.py` 扩展（15 行 / 3 列 / 75 件）。
- 最新计数：运行期模型 76 个 GLB、管线模型 56 个 GLB + 41 个 FBX；`tools/audit_assets.py` 审计 **132 assets**
  （新资产全部含 UV/NORMAL/TANGENT/PBR/LOD/碰撞）；Godot 4.5.1 导入验证 **132/132 ok**。
  （上文 `已知限制` 中「42 个 GLB 中仅 8 个内嵌 TANGENT」为补充集之前的历史数字；新资产全部内嵌 TANGENT，角色 GLB 与既有角色一致由引擎推导。）
- 逐项指标、覆盖对照与限制详见 [`docs/DEFILADE_SET.md`](../docs/DEFILADE_SET.md)，逐资产渲染见 `screenshots/defilade_review/`（42 张）。
- 许可：原创部分本项目所有；`mlrs_himars` / `spaag_pantsir` 为 Sketchfab Standard（经 Defilade Community Mods，非商业），
  `howitzer_d30` 为 CC-BY-4.0（署名 42manako）；详见 `docs/ASSET_LICENSES.md`。
