# 资产逐项审阅与问题清单（ASSET_REVIEW）

> 审阅日期：2026-12-17 15:40 – 16:20（UTC+8）
> 审阅工具：Blender 5.3.1（`D:\Program Files\Blender Foundation\Blender 5.3\blender.exe`，仅用于本项目资产/展示重建与审阅渲染）、Godot 4.5.1（GLB 导入校验）、`tools/audit_assets.py`、逐张查看渲染 PNG。
> 数据来源：`asset-pipeline/asset_audit.json`、`asset-pipeline/legacy_props_metrics.json`、`asset-pipeline/human_{export,lod,gear}_metrics.json`、`tools/godot_verify/verify_report.json`、`screenshots/` 下的审阅图。
> 约束：另一款并行运行的应用（武器/FX/图库脚本与截图）**全程只读**，本会话没有修改它的任何脚本、GLB、贴图、blend 或截图；它的审阅结论针对下方记录的抓取快照（该应用在审阅期间仍在继续修改自己的文件，快照保存在 `build-temp/other_app_snapshot/`）。

## 0. 结论摘要

| 范围 | 结果 |
|---|---|
| 本项目角色（Soldier / Worker / Hero）+ LOD/FBX/碰撞 | 通过（逐张审阅 32 张 `screenshots/final_human/` + `screenshots/asset_review/char_*.png`） |
| 本项目旧版占位道具 v4（木箱/弹药箱/拒马/3 种沙袋） | 通过（v3 缺陷已修复，24 张 `asset_review/legacy_*.png` 逐张审阅） |
| 本项目 `SM_SupplyCrate`（LOD0/1/2 + 碰撞） | 通过（`asset_review/crate_*.png`） |
| Poly Haven CC0 道具（12 个） | 通过（`asset_review/prop_*.png`，源资产未改） |
| 载具 T-64 / BMPT（Defilade 社区模组） | 通过（`asset_review/vehicle_*.png`，记录源资产限制） |
| 建筑 HQ / Barracks / War Factory | 通过（`asset_review/building_*.png`） |
| 全量审计 `tools/audit_assets.py` | 42/42 资产 OK；唯一警告为碰撞胶囊 `SM_Human_Soldier_Collision.glb` 无 UV（碰撞体预期，非缺陷） |
| Godot 4.5.1 导入验证 | 41/41 GLB `ok` |
| **另一款运行中应用的武器（3 个）** | **不达标**：极低模方盒拼装、尺寸注释与实测不符、无 LOD/碰撞/TANGENT、材质全 doubleSided |
| **另一款运行中应用的 FX（6 个）** | **不达标**：全部纯色无贴图（0 张贴图）；火球是肉色圆球、烟是白色多面体团块、碎屑是白色小石子、枪口焰为 4 片交叉不透明平面、弹壳几乎不可见；原点居中非落地原点 |
| **另一款运行中应用的 `extend_showcase_gear.py`** | **有严重缺陷**：`import_glb` 判断写错会把全场景对象吞进 `SHOWCASE_FX`；标签挂错集合；保存早于取景；标题与实际尺寸不符 |
| **另一款运行中应用的 `build_gallery.py` 与图库图** | **有缺陷**：灯光只覆盖原点附近导致远处品类全黑（15:49 版 `gallery_all.png` 几乎全黑）；16:14 改成只渲染角色行后不再有全品类总览；其余 7 张品类图陈旧/裁切/标签压字（`gallery_legacy.png` 仍是 v4 之前的旧模型）；不设 `save_version=0` 留下 169 MB `.blend1`；"每品类相机书签"并未真正创建独立相机 |

---

## 1. 本项目资产逐项审阅

### 1.1 角色 Soldier / Worker / Hero

管线：`generate_human_mpfb.py` → `human_retarget.py` → `add_clothing.py` → `finalize_human.py` → `export_character_lods.py`。

| 资产 | 三角面 | 图元/网格 | 材质 | 贴图 | 骨骼/蒙皮 | 动作 | 高度 | 大小 | 结论 |
|---|---:|---:|---:|---:|---|---:|---:|---:|---|
| `soldier.glb` | 43,534 | 18 / 16 | 18 | 32 | 1 skin / 53 骨 | 12 段 | 1.70 m | 12.87 MiB | 通过 |
| `worker.glb` | 43,534 | 18 / 16 | 18 | 30 | 1 skin / 53 骨 | 12 段 | 1.70 m | 12.94 MiB | 通过 |
| `hero.glb` | 43,534 | 18 / 16 | 18 | 32 | 1 skin / 53 骨 | 12 段 | 1.70 m | 13.45 MiB | 通过 |
| `human/soldier_human.glb`（中间产物） | 57,476 | 8 / 8 | 8 | 11 | 53 骨 | 0 | — | 20.97 MiB | 不随包发布（构建时 `copy-assets` 跳过 `models/human`） |
| `human/soldier_rigged.glb`（中间产物） | 49,870 | 13 / 8 | 13 | 15 | 53 骨 | 25 | — | 23.62 MiB | 不随包发布（同上） |

LOD / FBX / 碰撞（`asset-pipeline/models/characters/`，指标见 `human_lod_metrics.json`）：

| 文件 | 三角面 | 相对 LOD0 | 动作 | 说明 |
|---|---:|---:|---:|---|
| `SM_Human_Soldier_LOD0.glb` | 43,534 | 100% | 12 | 与 `soldier.glb` 相同 |
| `SM_Human_Soldier_LOD1.glb` | 23,064 | 53.0% | 12 | 53 骨、18 材质、16 网格保留 |
| `SM_Human_Soldier_LOD2.glb` | 10,781 | 24.8% | 12 | 同上 |
| `SM_Human_Soldier.fbx` | — | — | 12 | 16.49 MB，嵌入贴图 |
| `SM_Human_Soldier_Collision.glb` | 256 | 胶囊 | — | r = 0.30 m，h = 1.72 m，中心 z = 0.86 m，15,708 B |

审阅记录：

- 造型与配色符合要求且三者一眼可区分：**Soldier** 橄榄绿头盔/战术背心 + 橄榄臂章 + 林地迷彩；**Worker** 黄色安全帽 + 橙色反光背心 + 黄色臂章 + 蓝灰迷彩；**Hero** 黑色头盔/黑色背心 + 红色章 + 更深色迷彩。脸/眼/发/手套/护膝/靴/弹匣包/电台与天线细节完整，无穿模、无缺面、无明显 UV 拉伸。
- 动作：`final_anim_{aim,run,walk,shoot,die}.png`、`soldier_{idle,aim,run,walk,crouch,crouchwalk,die}_*.png` 逐张查看，无关节爆裂/脚底漂浮；`aim`/`shoot` 双手持枪姿态合理。
- 贴图与规范：每材质 BaseColor/Normal/ORM 走 glTF PBR；UV 全在 [0.003, 0.998]，`uvOutside01 = false`；18 个材质/30–32 张内嵌图，无外部依赖。
- 需注意（非缺陷，已记录）：
  1. 导入 `soldier/worker/hero.glb` 会多出一个根网格 `Icosphere`（骨骼自定义形状辅助体，42 顶点，约 1.9×2.0×2.0 m，集合 `glTF_not_exported`，`hide_render=False`）；消费方必须按名称/集合过滤，运行时加载器已过滤。
  2. GLB 未写 `TANGENT`，Three.js 在存在 normalMap 时由 MikkTSpace 自动生成切线，渲染无异常。
  3. 中间产物（`models/human/*.glb`）会进入审计和 Godot 清单，但不进入安装包，避免误当正式资产引用。

### 1.2 旧版占位道具升级 v4（`tools/blender/upgrade_legacy_props.py`）

v3 审阅发现问题并在 v4 修复：

1. **金属材质 BaseColor 全黑**：`metallic = 1.0` 的材质用 Cycles `DIFFUSE COLOR` 通道烘焙结果恒黑 → 改为 EMIT 烘焙 Base Color 插槽（`_bake_socket_via_emit()`），金属件贴图恢复正常明暗。
2. **弹药箱**：整体偏暗、无磨损/锈迹 → 重调橄榄绿/钢色 color ramp，增加掉漆亮边、锈斑噪声与粗糙度变化，钢制搭扣/提手/铰链与黄铜弹带清晰可见，黑色 stencil 文字 `7.62 MM / LOT 04-26 / 500 CTG` 在四面均可读。
3. **反坦克拒马**：锈色过深（近黑）且暗边发黑 → 锈色 ramp 提到 `(0.070, 0.028, 0.012) → (0.560, 0.250, 0.072)`，`dark_edge` 修正为 `clamp(smix + 0.016·edge)`，钢梁底色 `(0.27, 0.28, 0.29)`、粗糙度 `(0.36, 0.58)`；成图为橙褐锈钢梁 + 钢色夹箍。
4. **沙袋**：颜色发灰白 → 调成较深的骆驼色麻布 + 橄榄织带 + 麻绳扎口，编织法线/粗糙度与接触 AO 自然。

| 资产（`src/renderer/assets/models/`） | 三角面 | 大小 | 尺寸 X×Y×Z（m） | 贴图 | 材质/图 | UV | 结论 |
|---|---:|---:|---|---:|---|---|---|
| `prop_Prop_WoodCrate.glb` | 4,480 | 2.82 MB | 0.866 × 0.642 × 0.649 | 3×1024² | 1 / 3 | [0.004, 0.996] | 通过：暖棕木板 + 钢色包角 + 正面 `SUPPLY / 7.62 MM` 标记 |
| `prop_Prop_AmmoBox.glb` | 2,604 | 2.40 MB | 0.612 × 0.429 × 0.404 | 3×1024² | 1 / 3 | [0.003, 0.997] | 通过：橄榄绿钢箱，搭扣/提手/铰链/弹带/锈迹/文字清晰 |
| `prop_Prop_TankTrap.glb` | 716 | 3.05 MB | 1.702 × 1.702 × 1.290 | 3×1024² | 1 / 3 | [0.002, 0.998] | 通过：橙褐锈蚀钢梁 + 银灰夹箍；强光下略偏橙，可接受 |
| `prop_Prop_Sandbag_0_0.glb` | 692 | 0.98 MB | 0.610 × 0.348 × 0.197 | 3×512² | 1 / 3 | [0.002, 0.998] | 通过：单只骆驼色麻袋，麻布纹理/缝线/织带清晰 |
| `prop_Prop_Sandbag_0_1.glb` | 1,384 | 1.13 MB | 1.208 × 0.371 × 0.197 | 3×512² | 1 / 3 | [0.002, 0.998] | 通过：两只叠放沙袋，形态/褶皱自然 |
| `prop_Prop_Sandbag_1_0.glb` | 1,948 | 1.22 MB | 1.210 × 0.367 × 0.392 | 3×512² | 1 / 3 | [0.003, 0.998] | 通过：两层交错沙袋墙，带橄榄织带与麻绳 |

- 每件 1 个材质、3 张内嵌图（`*_BaseColor` / `*_Normal` / `*_ORM`），ORM 同时接 Occlusion(R)/Roughness(G)/Metallic(B)，`TANGENT` 存在，法线方向正确，包围盒底面 `z = 0`（贴地）；源 `.blend` 在 `asset-pipeline/blend/legacy_*.blend`。
- 审阅图 24 张：`screenshots/asset_review/legacy_{wcrate,ammo,tanktrap,sandbag_a,sandbag_b,sandbag_c}_{threeq,front,back,top}.png`，全部逐张检查通过。
- 指标：`asset-pipeline/legacy_props_metrics.json`。

### 1.3 `SM_SupplyCrate`（新 PBR 资产）

- 8,434 三角面，4 个网格/图元（`LOD0`/`LOD1`/`LOD2` + `SM_SupplyCrate-col`），1 材质 `M_SupplyCrate_PBR`，3 张 PBR 贴图，`TANGENT` 存在，UV [0.004, 0.996]；尺寸约 1.25 × 1.14 × 0.79 m。审阅图 `screenshots/asset_review/crate_glb_{front,back,side,threeq,top}.png`、`crate_lod1_*`、`crate_lod2_*`（4 张）通过；LOD1/LOD2 轮廓与 UV 保持良好，木纹/金属包边/白色模板字样清晰。
- 源文件 `asset-pipeline/models/SM_SupplyCrate.glb`、`asset-pipeline/blend/SM_SupplyCrate.blend`；展示只用 LOD0，LOD1/2 与碰撞在展示 `.blend` 里隐藏。

### 1.4 Poly Haven CC0 道具（12 个，源资产未改）

| 资产 | 三角面 | 大小 | 材质/贴图 | 备注 |
|---|---:|---:|---|---|
| `props/Barrel_01.glb` | 2,682 | 677 KB | 1 / 3 | 红锈油桶，UV 在 [0,1] |
| `props/ammo_box.glb` | 4,382 | 1.40 MB | 1 / 3 | 军绿弹药箱，5 网格/图元，UV 在 [0,1] |
| `props/boulder_01.glb` | 26,611 | 4.59 MB | 1 / 3 | 巨石，27k 面，场景点缀 |
| `props/concrete_road_barrier.glb` | 15,999 | 2.63 MB | 1 / 3 | 混凝土路障 |
| `props/concrete_road_barrier_02.glb` | 16,000 | 2.63 MB | 1 / 3 | 混凝土路障（带钢筋） |
| `props/medical_box.glb` | 3,718 | 1.88 MB | 1 / 3 | 医疗箱，5 网格/图元 |
| `props/metal_jerrycan_green.glb` | 9,636 | 2.53 MB | 1 / 3 | 绿色金属油桶，5 网格/图元 |
| `props/old_military_crate.glb` | 15,996 | 2.54 MB | 1 / 3 | 旧军用木箱，10 网格/图元 |
| `props/portable_generator.glb` | 15,999 | 4.63 MB | 2 / 7 | 便携发电机（含玻璃材质），5 图元 |
| `props/rock_07.glb` | 14,844 | 2.01 MB | 1 / 3 | 小岩石，带 COLOR_0 顶点色 |
| `props/rock_09.glb` | 12,416 | 1.87 MB | 1 / 3 | 小岩石，网格节点名 `rock_09_LOD0` |
| `props/wooden_military_crate.glb` | 15,997 | 2.68 MB | 1 / 3 | 木质军用箱 |

- 审阅图 `screenshots/asset_review/prop_*_{front,threeq}.png` 全部查看：贴图/法线/AO 正常、无破面，均为 Poly Haven CC0 摄影测量扫描件（来源与许可见 `docs/ASSET_LICENSES.md`）。
- 共性记录：无 `TANGENT`（运行时推导）；无 LOD/碰撞（源资产形态，场景道具可接受）；保留源原点（多数不以底面为原点），摆放时需按包围盒落地——`build_showcase.py` 已按世界包围盒统一贴地。

### 1.5 载具（Defilade 社区模组，源资产未改）

| 资产 | 三角面 | 材质/贴图 | 大小 | 观察 | 结论 |
|---|---:|---|---:|---|---|
| `vehicles/t64.glb` | 41,648 | 5 / 5 | 3.46 MB | 5 网格；仅 BaseColor 贴图（GLB 内无 metallicRoughness/Normal 图，源资产限制）；UV 的 U 最大 20.81（平铺重复包裹，非缺陷）；无 TANGENT、无 LOD/碰撞 | 通过（审阅图 `vehicle_t64_{front,back,side,threeq,top}.png`，绿涂装/履带/炮塔细节清晰） |
| `vehicles/bmpt.glb` | 39,024 | 5 / 13 | 17.93 MB | 32 网格 + 53 空节点；5 组 BaseColor/MetallicRoughness/Normal，`TANGENT` 存在；UV 的 V 到 1.675（RepeatWrapping 平铺）；无 LOD/碰撞 | 通过（审阅图 `vehicle_bmpt_*.png`，迷彩/反应装甲/双机炮清晰） |

### 1.6 建筑（程序化 PBR）

| 资产 | 三角面 | 图元/网格 | 材质 | 贴图 | UV | 结论 |
|---|---:|---:|---:|---:|---|---|
| `buildings/hq.glb` | 18,744 | 7 / 7 | 7 | 6 | 2 m 三平面平铺（有意超出 0–1，RepeatWrapping） | 通过（`building_hq_{front,back,threeq,top}.png`） |
| `buildings/barracks.glb` | 12,416 | 7 / 7 | 7 | 6 | 同上 | 通过（`building_barracks_*.png`） |
| `buildings/factory.glb` | 14,528 | 7 / 7 | 7 | 6 | 同上 | 通过（`building_factory_*.png`） |

- 三栋建筑的白色旗/横幅/信标使用 `M_TeamAccent`，运行时由 `BuildingRenderer.ts` 按阵营染色，白色是设计值而非缺陷；建筑无 LOD/碰撞属于既定方案（静态建筑，占地由游戏数据定义）。
- 三张建筑在展示图和游戏内截图（`docs/images/base-showcase.jpg`、`building-selected.jpg`）中观感一致：混凝土/涂装钢板/窗玻璃/沙袋/警示黄/橡胶 7 种材质分区正确。

### 1.7 审计与导入校验

- `python tools/audit_assets.py`：`AUDIT_OK 42 assets`，仅 1 条预期警告（`WARN_NO_UV asset-pipeline/models/characters/SM_Human_Soldier_Collision.glb`）。报告见 `docs/ASSET_AUDIT.md`（42 行合计 618,481 三角面；`TANGENT` 8/42——6 个 v4 旧道具 + `SM_SupplyCrate` + `bmpt.glb`；其余由 Three.js 运行时推导）。
- Godot 4.5.1：`sync_assets.py` 同步运行期全部 GLB（已补入 6 个 `prop_Prop_*.glb`）后 `--headless --import` + `verify_glb_report.py` → **41/41 ok，0 失败**（`tools/godot_verify/verify_report.json`）。
- 复跑回归（16:10–16:13）：`tsc --noEmit` 0 错；`eslint` 0 错；Vitest 41/41；`build` 成功（`out/renderer/assets` 123 文件 / 150.33 MB）；Playwright E2E 7/7；`build:win` 成功（`RTS Shooter Setup 1.0.0.exe` 221.66 MB、`RTS-Shooter-Portable.exe` 221.46 MB）；打包产物验证 `verify-packaged.mjs`：`props=12, propInstances=40, buildingsRendered=2, vehicles=[t64,bmpt], buildings=[hq,barracks,factory], animated=6, soldier/hero/worker=true`。
- 展示文件 `asset-pipeline/blend/AssetShowcase.blend`（由 `tools/blender/build_showcase.py` 无头重建）：8 行 36 件、160 网格、约 430,298 三角面；8 个 `SHOWCASE_*` 品类集合均非空（`SHOWCASE_Weapons` 3、`SHOWCASE_FX` 6、`SHOWCASE_Characters` 51…），相机 (36.4, −31.2, 50.0)，1920×1080；`screenshots/showcase/asset_showcase.png` 2.19 MB 已复核（修正了标题/标签重叠问题，见 §3）。实时 Blender 5.3.1 窗口打开该文件并切到相机 + 材质预览模式。

---

## 2. 另一款并行运行应用的审阅（只读，未修改）

审阅方式：不运行、不改写其脚本；只读取 `tools/blender/{generate_weapons,generate_fx,render_weapons_fx,extend_showcase_gear,build_gallery}.py`、解析其 9 个 GLB 的 glTF JSON、查看其全部渲染图（`screenshots/weapons_fx/`、`screenshots/weapons_fx_review/`、`screenshots/gallery/`、`screenshots/weapons_fx/`），并检查过一次其 `extend_showcase_gear.py` 写出的 `AssetShowcase.blend` 的集合结构（诊断用，随后由我方 `build_showcase.py` 完整重建覆盖）。

抓取快照（其文件仍在变动，结论以对应快照为准）：

| 快照目录 | 时间 | 内容 |
|---|---|---|
| `build-temp/other_app_snapshot/` | 15:52 抓取 | 5 个脚本、`weapons_fx`/`weapons_fx_review`/`gallery` 全部 PNG、9 个 GLB、`other_app_asset_showcase.png` |
| `build-temp/other_app_snapshot/round2_1614/` | 16:14 | 其改版中的 `build_gallery.py`（13,287 B，16:13:36）、`gallery_all.png`（16:06:46）、`AssetGallery.blend` |
| `build-temp/other_app_snapshot/round3_1615/` | 16:15 | `build_gallery.py`（14,094 B，SHA256 前 12 位 `5E8D6C97FA5E`，16:14:12）、5 个脚本、`gallery_*.png`（含 16:14:41 的 `gallery_all.png` 与新出现的 `gallery_hero_row.png` 16:14:45） |

快照 A 脚本哈希（SHA256 前 12 位）：`generate_weapons.py` `DE59A904FB8B`（15:36:01）、`render_weapons_fx.py` `F56B70D6525F`（15:42:42）、`generate_fx.py` `E313F96D4FC6`（15:43:27）、`extend_showcase_gear.py` `BE70F5F1A85B`（15:46:40）、`build_gallery.py` `9857A0C5EC9D`（至 16:13 前）。快照时其窗口为 Blender 4.5.5 LTS 打开的 `AssetGallery.blend`（非本项目要求的 5.3.1，仅记录）。16:27 收尾复核：上述 5 个脚本、全部 9 张 `screenshots/gallery/gallery_*.png`、`AssetGallery.blend(.blend1)` 的修改时间与哈希均与 round3 快照一致，未再变动；其 Blender 进程在收尾时已不在运行。

### 2.1 武器（`weapons/rifle.glb`、`sniper.glb`、`pistol.glb`）

| 资产 | 三角面 | 图元 | 材质 | 内嵌贴图 | 大小 | 实测包围盒（m） | 脚本声称 |
|---|---:|---:|---:|---:|---:|---|---|
| `rifle.glb` | 252 | 4 | 4 | 12 | 1.27 MB | 0.718 × 0.272 × 0.060 | `generate_weapons.py` L149 "全长约 0.90 m" |
| `sniper.glb` | 388 | 4 | 4 | 12 | 1.27 MB | 1.008 × 0.252 × 0.076 | L181 "全长约 1.25 m" |
| `pistol.glb` | 120 | 3 | 4→3 | 9 | 1.01 MB | 0.224 × 0.194 × 0.028 | 无长度说明 |

问题清单：

1. **低模方盒拼装，达不到"写实武器"**：三把武器合计不到 800 三角面，枪身/护木/枪托是未经倒角的长方体拼接（`weapons_fx_review/weapon_rifle_threeq.png`、`weapon_sniper_threeq.png`、`weapon_pistol_threeq.png`、`weapons_lineup.png`、`weapons_closeup.png` 可证）；缺少扳机护圈、拉机柄、导轨细节、圆角与倒角，观感与写实角色/载具明显不在同一档次。
2. **尺寸与脚本注释/展示标题不一致**：步枪/狙击枪实测全长只有标称的约 80%（0.72 m vs "约 0.90 m"、1.01 m vs "约 1.25 m"）。`extend_showcase_gear.py` L178 的标题 "WEAPONS - procedural PBR, real-world scale" 名不副实（其 `build_gallery.py` 在 16:14 更新后 L39 已改成实测的 `0.72 / 1.01 / 0.22 m`，但 `generate_weapons.py` 注释与 `extend_showcase_gear.py` 标题未同步）。
3. **资产规范缺失**：无 LOD、无碰撞、无 `TANGENT`；9 个材质 `doubleSided = true`（GLB JSON 实测），薄板/圆柱单面即可，双面渲染徒增开销且易出背面阴影瑕疵；每把武器只有 1 个根节点、1 个网格数据块，数据块名残留 `Cylinder` / `Cylinder.003` / `Cube.018`，没有枪口/瞄具/弹匣挂点。
4. **贴图量不低但收益低**：9–12 张内嵌图 × 3–4 材质带来 1.0–1.3 MB/把，但几何过于简单，近景仍是方盒。

### 2.2 FX（`fx/{explosion_fireball,smoke_puff,dust_debris,muzzle_flash,tracer,shell_casing}.glb`）

| 资产 | 三角面 | 材质 | 贴图 | 大小 | alpha 模式 | 实测问题 |
|---|---:|---:|---:|---:|---|---|
| `explosion_fireball.glb` | 400 | 2 | **0** | 13 KB | OPAQUE | 两个同心球，渲染为**肉色/扁桃色光滑圆球**（`fx_fireball_threeq.png`、`gallery_fx.png`），无火焰层次/亮核/烟/透明边缘；球体半径 1 m |
| `smoke_puff.glb` | 400 | 1 | **0** | 14 KB | BLEND | 多个二十面体球拼成**白色多面体硬块**（`fx_smoke_threeq.png`），棱角明显像石头/雕塑，不像烟 |
| `dust_debris.glb` | 280 | 1 | **0** | 13 KB | OPAQUE | 14 个缩放二十面体小球（`fx_debris_top.png` 中是白色圆点/小石子），无尘土半透明感 |
| `muzzle_flash.glb` | 44 | 1 | **0** | 3.6 KB | OPAQUE | 4 片交叉平面 + 一个小圆锥（`fx_muzzle_threeq.png`、`fx_muzzle_front.png`），不透明、无渐变，不像枪口焰 |
| `tracer.glb` | 28 | 1 | **0** | 2.6 KB | OPAQUE | 0.5 m 细圆柱，纯色 + emissive，无拖尾/渐变 |
| `shell_casing.glb` | 88 | 1 | **0** | 5.0 KB | OPAQUE | 0.06 m 小圆柱，在图库/展示中几乎不可见（`gallery_fx.png` 的 "Casing" 标签下几乎空无一物） |

问题清单：

1. **全部为纯色材质，零贴图**：审计与 GLB JSON 均为 `images = 0`、`baseColorFactor` 直出，没有任何 BaseColor/Normal/ORM/AO/Emissive 贴图或 alpha 贴图；与本项目要求"每件资产有真实 PBR 贴图"以及其自身"写实 FX"目标不符（少数带 `KHR_materials_emissive_strength`）。
2. **造型/观感不成立**：见上表；`weapons_fx_review/fx_lineup.png` 与 `screenshots/gallery/gallery_fx.png` 中火球、烟团、碎屑的体积和配色明显失真/简陋；烟团虽然 `alphaMode = BLEND`，但材质本身是白色常数色，没有噪声或软边贴图。
3. **规范缺失**：无 LOD、无 TANGENT、无碰撞（FX 可无碰撞，仅记录）；6 个格子的数据块名为 `Icosphere` / `Icosphere.002` / `Icosphere.007` / `Plane` / `Cylinder.001` / `Cylinder`，无 `SM_`/`M_` 以外统一命名；全部材质 `doubleSided = true`；`muzzle_flash` 等非 BLEND 透明材质不能产生叠加发光效果。
4. **原点不落地**：6 个 GLB 的包围盒均以原点为中心（fireball Y −1..1 m；smoke ±0.55/±0.66；dust ±0.267；muzzle ±0.055；tracer ±0.25；casing ±0.03），并非"底面 z=0"；消费方若把节点放在地面高度会有一半埋入地下。需要按包围盒重新贴地（我方 `build_showcase.py` 已按包围盒贴地；其 `extend_showcase_gear.py` 用 `0.05 - mn.z` 偏移也做了贴地）。

### 2.3 `extend_showcase_gear.py`（快照哈希 `BE70F5F1A85B`，未改）

实测/代码审阅确认的缺陷（行号对应该快照）：

1. **`import_glb` 集合链接逻辑写错（L63–70）**：`before = set(bpy.data.objects)` 存的是对象而非名称，`new = [o for o in bpy.data.objects if o.name not in before]` 恒为真，于是每次导入都会把**当前场景全部对象**重新链接进目标集合。实测其写出的旧 `AssetShowcase.blend` 中全部 265 个对象（164 网格[含地面]、53 空物体、3 骨架、1 相机、3 灯、41 字体）都落在 `SHOWCASE_FX` 里，`SHOWCASE_Weapons` 及其余 7 个 `SHOWCASE_*` 集合全部为空。更糟的是 L97–101 的清理逻辑会先删除 `SHOWCASE_Weapons`/`SHOWCASE_FX` 里的全部对象再重建——对该产物重跑一次脚本会把整个展示场景删光。
2. **标签链接到 `scene.collection`（L82）**：`add_text` 把文字对象挂到场景根集合而不是目标行集合，且未随行居中；实测所有 `TXT_fx_*` 落在 x = 2.25、y = −3.96（叠在一起），`TXT_Rifle`/`TXT_Sniper`/`TXT_Pistol` 落在 x = 2.25、y = −4.06，不在对应武器下方（而 `TXT_ROW_FX`/`TXT_ROW_Weapons` 在场景根集合，`TXT_fx_Casing` 与物件完全脱节）。
3. **排布基准粗糙**：用地面平面（200 m 级）的 bbox 求中心（L108–116），行 y 取全体网格最前缘再退 1.6 m（L139），x 起点 `base_x - 2.0`（L140/L160），结果两行直接压在 `BUILDINGS` 标题区域上（复核先前渲染 `asset_showcase.png` 可见火球/烟团盖住标题文字）。
4. **先保存后取景（L183 vs L186–200）**：`save_as_mainfile` 在相机重新定位与改分辨率之前执行；保存进 `.blend` 的相机停在 (2.25, −65.26, 38.31)、1920×1080，而渲染出的 PNG 用的是 `dist = max(size.x, size.y) * 1.15`（L194）这一粗暴公式在 1600×1000 下的另一套相机；且该公式对深长/扁平布局没有宽高比修正，容易把内容拉成很小一条。
5. **未禁用备份版本**：保存时未设 `save_version = 0`，留下 170 MB 的 `AssetShowcase.blend1`（该文件由我方 16:16 清理；另一应用自己的 `AssetGallery.blend1` 169.1 MB 仍在，未动）。
6. **标题与内容不符**：L178 "real-world scale" 与实际 0.72/1.01/0.22 m 尺寸及低模造型不符。

> 说明：我方 `build_showcase.py` 已改为直接导入 3 把武器 + 6 个 FX 作为两行，当前 `AssetShowcase.blend` 已干净重建（见 §3）；`extend_showcase_gear.py` 保留未动，仅作证据与评估记录，不应再对当前展示文件运行。

### 2.4 `build_gallery.py` 与图库 PNG

审阅期间该应用正在持续改自己的图库脚本：`gallery_all.png` 于 16:06:46、16:14:41 两次重渲，16:14:45 新增 `gallery_hero_row.png`，`build_gallery.py` 在 16:13–16:14 更新到 14,094 B（`5E8D6C97FA5E`）。以下结论针对**快照 B/C（16:15）**，更晚的改动可能继续修复其中部分问题：

1. **灯光覆盖不足 → 远处品类全黑**：三盏面光全部集中在原点附近（L151–160：Key `(6, -8, 9)` 3000 W、Fill `(-8, -5, 5)` 900 W、Rim `(2, 9, 7)` 1600 W；世界背景 `(0.045, 0.055, 0.075)` 强度 0.45/0.55），而各品类行沿 −Y 方向排到几十米外，平方反比衰减使原点之外的模型几乎无光。15:49 版 `gallery_all.png` 中只有建筑行可见，角色/武器/FX/道具/旧道具几乎全黑（1600×1000 画面绝大部分是黑的）。
2. **16:14 的"修复"把 `gallery_all` 变成了角色单行特写**：新 `gallery_all.png` 只对第一行 `GAL_characters` 取景（L283–300），画面变成清晰的 "CHARACTERS 角色" 特写（构图、曝光、标签都不错，是其目前最好的一张），但不再包含其余 8 个品类；同时 16:14:45 又生成了一张几乎相同的 `gallery_hero_row.png`，功能重复。由于远处行仍未补光，只要相机重新拍全品类仍会黑。
3. **其余 7 张品类图陈旧或取景错误**（快照时仍是 15:49–15:51 的旧渲染）：
   - `gallery_legacy.png`（15:49:25）**已过期**：渲染时 `prop_Prop_*.glb` 还是旧版 v1 占位模型，而 v4 升级在 15:54–15:58 完成；图里不是当前发布资产。
   - `gallery_buildings.png`：War Factory 卷帘门的极近特写裁切，无完整建筑、无标题/标签。
   - `gallery_vehicles.png`：T-64 炮塔/车体的极近裁切，BMPT 不在画面内。
   - `gallery_props.png`：物体小且挤在左上，标签在左边缘被裁（`…el_07`），标题落在画面中部。
   - `gallery_weapons.png`：三把武器很小且方盒感更明显，标题 "WEAPONS 武器" 与 `Sniper` 标签重叠，`Pistol` 标签脱离对应物体。
   - `gallery_fx.png`：巨大的肉色火球、灰白多面体烟团、白点碎屑、几乎不可见的弹壳；标题 "FX 特效" 压住 `Dust` 标签；标签 `Casing` 下没有可辨物体。
   - `gallery_characters.png`：15:51:53 已修复（过滤了 `Icosphere`/`WGT-`/`BoneShape` 辅助体），构图正常。
4. **取景公式只按水平 FOV 估算**：`fov = 2·atan(0.5·sensor_width/lens)`（L295）后对 width 和 depth 都乘 0.60/0.62 再除以 `tan(fov/2)`（L296–297），未按画面纵横比折算垂直视场，也没有给标签留边，导致宽扁行被裁切、边缘标签出框（gallery_legacy 左侧的 "ox"、"TankTra…" 被切）。
5. **保存/备份/相机书签问题**：
   - `add_label` 把字体对象挂到 `scene.collection`（L194）而非对应的 `GAL_*` 集合；
   - 每次运行 `save_as_mainfile`（L348）不设 `save_version = 0`，留下 169.1 MB 的 `AssetGallery.blend1`；
   - 各品类单独运行都覆盖同一个 `AssetGallery.blend`，文件只反映最后一次运行的状态；
   - L326–344 所谓"为每个品类建一个相机书签"只是把**同一台**相机挪到各品类位置并在 frame 1 添加名为 `CAM_<key>` 的 timeline marker，没有创建独立相机、也没有把 marker 绑定到相机；保存后实际只有一台停在最后处理品类的相机；
   - L353–363 的 `setup_viewport()` 在 `-b` 无界面运行时找不到窗口，不产生效果（不是错误，仅说明其注释意图未实现）。
6. **少量文案/一致性**：`gallery_weapons.png` 的说明写 "真实比例（0.72 / 1.01 / 0.22 m）" 与其 `generate_weapons.py` 注释（0.90/1.25 m）互相矛盾；"12 段真人动捕" 等描述与本项目角色一致（非缺陷）。

### 2.5 展示图对比（我方重建 vs 其追加结果）

- 我方 `tools/blender/build_showcase.py` 已直接导入 3 把武器与 6 个 FX，8 行 36 件完整成图（`screenshots/showcase/asset_showcase.png`，1920×1080）：角色/道具/新箱子/旧道具/武器/特效/载具/建筑全部入画、各自有行标题与物体标签，尺寸比例与 36° 斜俯视构图使纵深远近可读；武器行标题改为 "WEAPONS - procedural PBR (rifle / sniper / pistol)"，不再声称 "real-world scale"。
- 对比之下，其旧版 `extend_showcase_gear.py` 追加后的展示图（快照 `other_app_asset_showcase.png`）只有前 6 行被拉得很小、武器/FX 行寥寥几件并压在 `BUILDINGS` 标题文字上（肉色火球圆球盖住 "procedural" 字样），整体内容只占画面左下三分之一。
- 其武器/FX 若要在游戏内正式使用，建议其作者优先处理：FX 贴图/透明混合/落地原点、武器比例与倒角、去掉 doubleSided、补 LOD 与碰撞、重拍 7 张品类图（含 v4 旧道具）并修复灯光与备份文件。本会话未改动其任何文件。

---

## 3. 本次审阅中我方修改的文件（仅本项目自有资产/脚本/文档）

| 文件 | 修改内容 |
|---|---|
| `tools/blender/upgrade_legacy_props.py` | v4：EMIT 烘焙金属 BaseColor（修 v3 全黑）；弹药箱磨损/锈迹/stencil；拒马锈色 ramp + dark_edge + 钢梁；沙袋骆驼色麻布/织带/麻绳 |
| `src/renderer/assets/models/prop_Prop_{WoodCrate,AmmoBox,TankTrap,Sandbag_0_0,Sandbag_0_1,Sandbag_1_0}.glb` | 由 v4 重新导出覆盖（6 个，3 张贴图内嵌、TANGENT、UV 0–1、z=0 贴地） |
| `tools/blender/build_showcase.py` | 原生导入武器（3）与 FX（6）两行（不再需要运行 `extend_showcase_gear.py`）；整体 8 行排布 + 对角 36° 斜俯视相机自适应取景（按真实内容点集迭代居中/缩放）；行标题贴地放在标签前方（z=0.05，y 前移 0.35 m）解决标题压住 `Barracks`/`BMPT Terminator` 标签；武器行标题去掉 "real-world scale" |
| `tools/blender/live_showcase_view.py` | 新增：实时 Blender 打开 `AssetShowcase.blend` 后切 Material Preview + 相机视图 + 隐藏叠加层 + 缩放，便于桌面直接看到成图视角 |
| `tools/godot_verify/sync_assets.py` | 改为同步 `src/renderer/assets/models/**.glb`（含 6 个 v4 旧道具与 weapons/fx）+ 管线里的 `SM_SupplyCrate` 与角色 LOD/碰撞 |
| `asset-pipeline/legacy_props_metrics.json` | v4 指标（6 资产三角面/字节/包围盒/烘焙统计/贴图名） |
| `asset-pipeline/asset_audit.json`、`docs/ASSET_AUDIT.md` | 重新生成（42 个 GLB） |
| `asset-pipeline/blend/AssetShowcase.blend`、`screenshots/showcase/asset_showcase.png` | 由 `build_showcase.py` 无头重建并渲染 |
| `asset-pipeline/blend/AssetShowcase.blend1` | 删除我方旧的 166.5 MB 自动备份（未动其 `AssetGallery.blend1`） |
| `docs/ASSET_REVIEW.md`（本文件）及 `README.md`、`asset-pipeline/README.md`、`docs/ASSET_LICENSES.md`、`docs/BUILD.md`、`src/renderer/assets/models/MANIFEST.md` 等 | 新增审阅报告、同步资产数量/验证结果/新产物说明 |

另一款应用的文件（`generate_weapons.py`、`generate_fx.py`、`render_weapons_fx.py`、`extend_showcase_gear.py`、`build_gallery.py`、`weapons/*`、`fx/*`、`screenshots/{gallery,weapons_fx,weapons_fx_review}/`、`AssetGallery.blend*`）**均未修改**；只把它们在 15:52、16:14、16:15 的版本复制到 `build-temp/other_app_snapshot/` 作证据留存。

---

## 4. 复验记录（2026-12-17 16:10–16:20）

| 检查 | 结果 |
|---|---|
| `pnpm exec tsc --noEmit` | 退出码 0 |
| `pnpm run lint` | 退出码 0 |
| `pnpm exec vitest run` | 12 个文件 / 41 个测试全部通过 |
| `pnpm run build` | 成功；`out/renderer/assets` 123 文件 / 150.33 MB（`models/human` 开发目录跳过） |
| `pnpm run e2e` | 7/7 通过（1.1 min） |
| `pnpm run build:win` | 成功；Setup 221,661,089 B、Portable 221,455,112 B |
| `node build-temp/verify-packaged.mjs` | `{"soldier":true,"hero":true,"worker":true,"props":12,"vehicles":["t64","bmpt"],"buildings":["hq","barracks","factory"],"vehiclesRendered":0,"buildingsRendered":2,"animated":6,"propInstances":40,"drawCalls":1,"quality":"medium"}` |
| `python tools/audit_assets.py` | `AUDIT_OK 42 assets`（仅碰撞胶囊无 UV 警告） |
| Godot 4.5.1 `--import` + `verify_glb_report.py` | 41/41 ok，failed 为空 |
| `python tools/blender/build_showcase.py`（5.3.1 无头） | 退出码 0；`SHOWCASE_SAVED ... items=36 meshes=160 tris~430298`；PNG 2.19 MB |
| 实时 Blender 5.3.1 | 打开 `asset-pipeline/blend/AssetShowcase.blend`，材质预览 + 相机视图，窗口可见 |

---

## 5. 待跟进（建议，不阻塞）

1. 另一款应用中武器/FX 的观感与规范问题（§2.1–2.2）需其自行修复后再纳入"写实资产"范围；本报告仅如实记录。
2. 另一款应用图库的灯光、旧品类图重渲（尤其 `gallery_legacy.png` 必须基于 v4 模型重拍）、`save_version = 0`、标签集合与相机书签（§2.4）待其修复；其 `extend_showcase_gear.py` 的 `import_glb` bug（§2.3）风险最高，修复前不要对 `AssetShowcase.blend` 重跑该脚本。
3. 本项目 GLB 仍由 Three.js 在运行时推导切线（仅 8/42 内嵌 TANGENT）；若后续要跨引擎（Godot/UE）复用，可考虑在导出时统一写入 TANGENT。
4. 中间产物 `src/renderer/assets/models/human/*.glb` 不随包发布；`asset-pipeline/` 与 `tools/godot_verify/assets/` 的副本仅用于校验。
