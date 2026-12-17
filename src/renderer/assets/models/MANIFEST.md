# 3D 模型来源清单

本目录包含四类资产：**程序化角色**、**程序化军用建筑**、**Poly Haven CC0 摄影测量道具**、
**Defilade 社区 MOD 真实载具**。全部走「写实比例 + PBR 材质」路线；
运行时由 `ModelLoader.ts` 异步加载，缺失时回退到程序化几何，保证工程离线可运行。

---

## 1. 角色（MPFB2 真人肉体 + 工装 + 战术穿戴）

角色由 **Blender 5.3.1 + MPFB2（MakeHuman Blender 扩展）** 生成：先构建完整真人肉体
（真实面部、手、足、皮肤 PBR 贴图、头发、眉毛、睫毛、眼睛），再穿上工装与鞋，
并在其之上穿戴 83 件战术装备（长袖、手套、战术头盔、封闭式背心、肩带/背包带、
弹匣包、背包、腰带/带扣/腰包、护膝、金属扣件、臂章等），按材质合并为 9 个 `Gear_*` 蒙皮网格。
`game_engine` 骨架 53 根骨骼、蒙皮权重完整；动画来自 **UAL1（Universal Animation Library，真人动捕）** 重定向烘焙。
导出 glTF 2.0 二进制（GLB，Y-up，含骨骼蒙皮、12 段动画与内嵌 PBR 贴图）。

生成脚本（按管线顺序）：

- `tools/blender/generate_human_mpfb.py` — MPFB2 创建真人人体（肉体 + 眼眉睫发 + 工装与鞋）、加 `game_engine` 骨架与权重
- `tools/blender/human_retarget.py` — 把 UAL1 动捕重定向到真人骨架，烘焙为 12 段游戏 clip
- `tools/blender/add_clothing.py` — 装备 83 件穿戴部件（9 个 `Gear_*` 合并网格，合计 18,904 tris）；按权重遮罩被覆盖的肉体面（-9,060 面，安全校验 0 误遮），剩余 8,636 tris 的 `base` 网格；UV 网格单元打包；派生变体主色贴图
- `tools/blender/finalize_human.py` — 重建标准 PBR 材质、贴图降采样到 ≤1024、按变体替换迷彩主色，
  导出 `soldier.glb / hero.glb / worker.glb`
- `tools/blender/export_character_lods.py` — 生成 LOD1/LOD2、FBX（LOD0 + 12 clip + 内嵌贴图）与胶囊碰撞体
- `tools/blender/render_human_preview.py` — 从 `.blend` 或导出的 `.glb` 做 Cycles 预览（支持 `--pose`）
- `tools/blender/generate_soldier_v2.py` — 初代程序化士兵，仅作历史对照与回退

| 文件 | 三角形 | 网格 / 图元 | 材质 / 贴图 | 骨骼 | 动画片段 | 大小 |
|---|---:|---:|---:|---:|---|---:|
| `soldier.glb` | 43,534 | 16 / 18 | 18 / 32 | 53 | idle, walk, run, sprint, crouch_idle, crouch_walk, aim, shoot, reload, hit, die, interact | 12.87 MiB |
| `hero.glb` | 43,534 | 16 / 18 | 18 / 32 | 53 | 同上 12 段 | 13.45 MiB |
| `worker.glb` | 43,534 | 16 / 18 | 18 / 30 | 53 | 同上 12 段 | 12.94 MiB |

角色规格：

- 身高约 **1.70 m**（含头盔与靴；审计包围盒 1.002 × 1.714 × 0.60 m）。
- 网格：16 个蒙皮网格 / 18 个图元 / 43,534 三角面：
  肉体（遮罩后 8,636 tris，3 图元）+ 头部细节（`high-poly`、眉、睫毛、头发）+ 工装（`male_worksuit01`）+ 鞋（`shoes06`）
  + 9 个战术穿戴网格（`Gear_Sleeves / Helmet / Vest / Pouches / NylonGear / LeatherGear / MetalGear / ClothGear / PatchGear`，合计 18,904 tris）。
- 骨架：`game_engine` 53 根骨骼（含手指），蒙皮权重完整（1 skin，`JOINTS_0 + WEIGHTS_0`）。
- 材质：18 个 Principled PBR 材质（`M_Human_Skin / Lips / Ears / Brow / Lashes / Eye / Hair / Cloth / Boots / Canvas / Nylon / Leather / Metal / Worksuit` + 变体 `Helmet / Vest / Patch / Camo` 的 `_Hero` / `_Worker` 覆盖），
  内嵌 30–32 张贴图：皮肤/眉眼睫/头发来自 MakeHuman 真实贴图并重建为 PBR；迷彩/靴子/头盔/背心/帆布/尼龙/皮革/金属/臂章为本项目程序化贴图与变体派生贴图（`camo_hero_albedo.png`、`camo_worker_albedo.png`、`boots_dark_albedo.png`）。
- 配色区分：Soldier 橄榄绿头盔/背心 + 橄榄臂章 + 林地迷彩；Worker 黄色安全帽 + 橙色反光背心 + 黄色臂章 + 蓝灰迷彩；Hero 黑色头盔/背心 + 红色臂章 + 深色迷彩。
- UV：全部落在 [0.003, 0.998] 且无重叠；每个穿戴部件用独立网格单元拼图打包。
- 动作：**12 段真人动捕**（UAL1 重定向，159 通道/段），覆盖站/走/跑/冲刺、蹲姿移动与待机、
  据枪瞄准、单发射击、换弹、受击、阵亡、交互。
  射击/换弹/受击/阵亡为一次性片段（`LoopOnce` + `clampWhenFinished`），其余循环播放。
- 优化：`asset-pipeline/models/characters/` 提供 LOD0（43,534 tris）/ LOD1（23,064，53.0%）/
  LOD2（10,781，24.8%，三级均保留 53 关节、18 材质与 12 clip）、
  `SM_Human_Soldier.fbx`（16.49 MB，LOD0 + 12 clip + 内嵌贴图）与胶囊碰撞体
  `SM_Human_Soldier_Collision.glb`（256 tris，半径 0.30 m、高 1.72 m）。
- 导入注意：glTF 导入会附带骨骼自定义形状辅助网格 `Icosphere`（42 顶点，集合 `glTF_not_exported`，`hide_render=False`），消费方需过滤。
- 中间产物 `human/soldier_human.glb`（57,476 tris）与 `human/soldier_rigged.glb`（49,870 tris、25 动作）仅用于管线，`copy-assets` 不复制进运行时包体。
- 逐张审阅与指标：`docs/ASSET_REVIEW.md` §1.1、`screenshots/final_human/`（32 张）、`screenshots/asset_review/char_*.png`。

---

## 2. 道具（Poly Haven CC0）

`props/` 下 12 个 GLB 由 `tools/blender/convert_props.py` 从 Poly Haven 1k glTF
转换：高模减面、归中贴地、贴图重打包为 JPEG。来源均为 **CC0（公共领域）**，
可商用、可修改、无需署名（本项目仍保留出处）。逐项尺寸/面数/来源见
`props/manifest.json`。

| 文件 | 角色 | 三角形 | 大小 |
|---|---|---:|---:|
| `concrete_road_barrier.glb` | 混凝土路障 / 掩体 | 15,999 | 2.63 MB |
| `concrete_road_barrier_02.glb` | 混凝土路障 / 掩体 | 16,000 | 2.63 MB |
| `old_military_crate.glb` | 军用补给箱 | 15,996 | 2.54 MB |
| `wooden_military_crate.glb` | 木质弹药箱 | 15,997 | 2.74 MB |
| `ammo_box.glb` | 弹药盒 | 4,382 | 1.40 MB |
| `medical_box.glb` | 医疗箱 | 3,718 | 1.88 MB |
| `Barrel_01.glb` | 油桶 | 2,682 | 0.66 MB |
| `metal_jerrycan_green.glb` | 军用油桶 | 9,636 | 2.53 MB |
| `portable_generator.glb` | 便携发电机 | 15,999 | 4.63 MB |
| `boulder_01.glb` | 巨石 / 掩体 | 26,611 | 4.59 MB |
| `rock_07.glb` | 岩石 | 14,844 | 2.05 MB |
| `rock_09.glb` | 岩石 | 12,416 | 1.87 MB |

- 源站：<https://polyhaven.com>，均为 CC0。
- `fir_tree_01` 未纳入：源模型约 700 万面 / 478 MB，超出实时渲染预算。
- `boulder_01` 减面后仍保留 26.6k 面以维持轮廓；其余超过 16k 的模型均减到约 16k。

---

## 3. 建筑（本项目原创）

`buildings/` 下三栋写实军用建筑由 `tools/blender/generate_buildings.py` 程序化生成：
参数化几何 + 倒角/平滑着色 + 程序化 PBR 混凝土/涂装钢板/帆布贴图，
按材质合并后每栋 7 个图元（GLB 内嵌 JPEG 贴图）。

| 文件 | 游戏内用途 | 三角形 | 图元 | 大小 |
|---|---|---:|---:|---:|
| `hq.glb` | 指挥掩体（玩家/敌方 HQ） | 18,744 | 7 | 1.00 MB |
| `barracks.glb` | 兵营 | 12,416 | 7 | 0.69 MB |
| `factory.glb` | 战车工厂 | 14,528 | 7 | 0.84 MB |

- 构件：HQ 混凝土基座/双层指挥楼/雷达罩/天线/沙袋工事/门廊岗哨；
  兵营坡屋顶营房/水塔/轮胎/木箱；工厂弧形波纹钢屋顶/卷帘门/行车梁/排气管。
- `M_TeamAccent`（识别带、旗帜、信标）与 `M_WindowGlass`（窗）为独立材质，
  运行时 `BuildingRenderer.ts` 只克隆并染色队伍色，不改动贴图材质。
- UV 统一 2 m 立方投影；模型面朝 `-Y`（glTF 导出后 `+Z`），与单位朝向约定一致。
- 建造中按进度整体缩放（20% → 100%），完成时隐藏进度，选中显示地面环。

---

## 4. 载具（Defilade 社区 MOD，非商业）

`vehicles/` 下两个真实坦克 GLB 来自 **Defilade Community Mods**（VannilaCat），
仅用于免费非商业 Demo。完整许可见 `vehicles/LICENSE.txt`，署名与改动说明见
`vehicles/README.md`。

| 文件 | 游戏内用途 | 三角形 | 材质/贴图 | 大小 |
|---|---|---:|---:|---:|
| `t64.glb` | 玩家主战坦克 | 41,648 | 5 / 5 | 3.46 MB |
| `bmpt.glb` | 敌方主战坦克 | 39,024 | 5 / 13 | 17.93 MB |

- **T-64 MBT** by Muhamad Mirza Arrafi（原模型 CC BY 4.0），社区调整材质/比例/动画节点。
- **BMPT Terminator** by rran81，源自 WARNO mod，社区整理。
- 仓库：<https://github.com/VannilaCat/Defilade-Community-Mods>
- 运行时只做包围盒缩放与 `+Z` 朝向对齐，不改动模型数据。
- **商业发行前必须替换或取得书面授权。**

---

## 5. 旧版占位道具 v4（本项目原创，PBR 重烘焙）

由 `tools/blender/upgrade_legacy_props.py`（v4）在 Blender 5.3.1 中程序化建模、展开 0–1 UV、
烘焙 PBR 贴图（金属材质 BaseColor 用 EMIT 通道烘焙）并导出；源文件 `asset-pipeline/blend/legacy_*.blend`，
贴图 `asset-pipeline/textures/legacy/`，指标 `asset-pipeline/legacy_props_metrics.json`，审阅图 `screenshots/asset_review/legacy_*.png`（24 张）。

| 文件 | 用途 | 三角形 | 尺寸 X×Y×Z（m） | 贴图 | 大小 |
|---|---|---:|---|---:|---:|
| `prop_Prop_WoodCrate.glb` | 补给木箱（暖棕木板 + 钢包角 + `SUPPLY / 7.62 MM`） | 4,480 | 0.866 × 0.642 × 0.649 | 3×1024² | 2.82 MB |
| `prop_Prop_AmmoBox.glb` | 弹药箱（橄榄绿钢箱 + 搭扣/铰链/弹带/锈迹 + `7.62 MM / LOT 04-26 / 500 CTG`） | 2,604 | 0.612 × 0.429 × 0.404 | 3×1024² | 2.40 MB |
| `prop_Prop_TankTrap.glb` | 反坦克拒马（橙褐锈钢梁 + 钢夹箍） | 716 | 1.702 × 1.702 × 1.290 | 3×1024² | 3.05 MB |
| `prop_Prop_Sandbag_0_0.glb` | 单只沙袋（骆驼色麻布 + 缝线） | 692 | 0.610 × 0.348 × 0.197 | 3×512² | 0.98 MB |
| `prop_Prop_Sandbag_0_1.glb` | 双只叠放沙袋 | 1,384 | 1.208 × 0.371 × 0.197 | 3×512² | 1.13 MB |
| `prop_Prop_Sandbag_1_0.glb` | 双层沙袋墙（橄榄织带 + 麻绳） | 1,948 | 1.210 × 0.367 × 0.392 | 3×512² | 1.22 MB |

- 每件 1 材质 + 3 张内嵌图（BaseColor / Normal / ORM：AO·Roughness·Metallic），`TANGENT` 存在，UV 在 [0.002, 0.998]，底面 z = 0 贴地。
- v4 修复：金属 BaseColor 全黑（DIFFUSE → EMIT 烘焙）、弹药箱磨损/锈迹、拒马锈色与暗边、沙袋骆驼色麻布配色。

---

## 6. 武器与 FX（并行应用产出，质量未达标，仅记录）

`weapons/{rifle,sniper,pistol}.glb`（252 / 388 / 120 tris，4/4/3 材质，12/12/9 贴图，实测全长 0.718 / 1.008 / 0.224 m）与
`fx/{explosion_fireball,smoke_puff,dust_debris,muzzle_flash,tracer,shell_casing}.glb`（400/400/280/44/28/88 tris，全部 0 贴图、纯色材质）。
由并行应用脚本 `tools/blender/generate_weapons.py`、`generate_fx.py` 生成，已进入审计/Godot/打包流程与 showcase 展示；
详细缺陷（低模方盒、FX 无贴图/肉色圆球/多面体烟团、原点不落地、尺寸注释不符等）见 [`docs/ASSET_REVIEW.md`](../../../../docs/ASSET_REVIEW.md) §2.1–2.2。
本目录不修改其 GLB。

---

## 7. 新 PBR 资产：`SM_SupplyCrate`（本项目原创）

由 `tools/blender/generate_supply_crate.py` 在 Blender 5.3.1 中程序化建模、展开 UV、
烘焙与导出，存放于 `asset-pipeline/`（不进入游戏运行时包体，作为管线交付与 Godot 验证资产）。

| 项 | 规格 |
|---|---|
| 尺寸 | 1.25 × 0.7875 × 0.7725 m（Z-up，原点地面中心） |
| 高模 / LOD0 / LOD1 / LOD2 / 碰撞 | 133,948（烘焙源）/ 5,232 / 2,354（45.0%）/ 836（16.0%）/ 12 tris |
| 材质与贴图 | 1 个 `M_SupplyCrate_PBR`，内嵌 BaseColor / Normal（切线空间，cage 0.04 m）/ ORM（AO·Roughness·Metallic）；1024² |
| 独立贴图 | `asset-pipeline/textures/SM_SupplyCrate_{BaseColor,Normal,Roughness,Metallic,AO,ORM,Curvature}.png` |
| UV | 1024² 展开，覆盖 64.4%，重叠像素 0，范围 [0.004, 0.996] |
| 导出 | `asset-pipeline/models/SM_SupplyCrate.glb`（LOD0/1/2 + `SM_SupplyCrate-col` 碰撞）、`SM_SupplyCrate.fbx`、`blend/SM_SupplyCrate.blend` |
| 渲染证据 | `asset-pipeline/renders/crate_{final,front,back,lods}.png`（Cycles） |

完整指标、烘焙记录与复现命令见 [`asset-pipeline/README.md`](../../../asset-pipeline/README.md)。

---

## 8. 许可证汇总

| 资产 | 许可证 | 商用 |
|---|---|---|
| 角色网格/骨架/程序化贴图/战术穿戴 | 本项目原创 | 随项目 |
| 旧版占位道具 v4（6 个） | 本项目原创 | 随项目 |
| 武器 3 / FX 6（并行应用生成） | 本项目原创（贴图复用 `lib_textures.py`） | 随项目（质量见 `docs/ASSET_REVIEW.md`） |
| SM_SupplyCrate 几何/UV/烘焙贴图 | 本项目原创 | 随项目 |
| MakeHuman / MPFB2 人体与系统资产 | GPL-3.0（MakeHuman） | 可以（遵守 GPL） |
| UAL1 动作库 | MIT（Quaternius Universal Animation Library） | 可以 |
| Poly Haven 道具 | CC0 1.0 | 可以 |
| Defilade T-64 | 原模型 CC BY 4.0 + 整合包非商业 | 需授权 |
| Defilade BMPT | 整合包非商业 | 需授权 |
| PlayCanvas 引擎（检视器） | MIT | 可以 |
| Three.js / Electron / Blender | MIT / MIT / GPL | 可以 |

详见 [`docs/ASSET_LICENSES.md`](../../../../docs/ASSET_LICENSES.md)。


---

## 9. Defilade 资产补充集（2026-12-17，39 个新 GLB）

对照 Defilade 图鉴品类（建筑 / 工事 / 载具 / 支援武器 / 兵种 / 效果）新增，全部走 Blender 5.3.1
「模型 + UV 打包 [0,1] + PBR 贴图 + LOD0/1/2 + 碰撞 + GLB/FBX + Godot 校验」管线；
详见 [`docs/DEFILADE_SET.md`](../../../../docs/DEFILADE_SET.md)。

| 目录 / 文件 | 内容 | LOD0 面数 | 说明 |
|---|---|---:|---|
| `buildings/{outpost,field_outpost,research,helipad,medical_tent}.glb` | 前哨基地 / 野战哨所 / 研究所 / 直升机坪 / 医疗帐篷 | 13,276 / 5,316 / 7,912 / 6,804 / 2,788 | 多材质 PBR，UV [0,1] 无重叠，LOD1/2 + 碰撞 + FBX 在 `asset-pipeline/models/buildings/` |
| `fortifications/{barbed_wire,landmine,camo_net,tank_trench,concrete_wall,mg_nest,bunker,concrete_bunker}.glb` | 8 件工事 | 3,986 / 3,952 / 1,880 / 4,884 / 1,060 / 3,628 / 1,800 / 2,438 | `camo_net`/`bunker` 含 RGBA 镂空伪装网（alphaMode BLEND） |
| `vehicles/{supply_truck,ammo_truck,mbt_leopard,ifv_bradley,apc_stryker,spaag_gepard,laser_aa,attack_heli,utility_heli,excavator}.glb` | 10 辆程序化载具 | 10,440 / 10,232 / 19,016 / 13,896 / 9,412 / 17,544 / 14,848 / 11,040 / 5,400 / 12,492 | 米制真实比例，轮式/履带/旋翼/动臂均为几何体 + PBR |
| `vehicles/{mlrs_himars,howitzer_d30,spaag_pantsir}.glb` | 3 个 Defilade 社区 MOD 转制载具 | 23,619 / 8,267 / 31,723 | 署名与许可写入 GLB extras；管线 LOD1/2 + 碰撞 + FBX |
| `weapons/{mg,atgm_launcher,mortar,rpg,grenade}.glb` | 5 件支援武器 | 3,064 / 2,900 / 3,848 / 2,828 / 1,466 | 与并行应用的 `rifle/sniper/pistol.glb` 并存，未改动后者 |
| `fx_support/{airstrike_beacon,smoke_screen,shockwave_ring,explosion_hd}.glb` | 4 个 RGBA 透明贴图特效 | 1,110 / 756 / 168 / 460 | alphaMode BLEND，与并行应用 `fx/*.glb` 分目录并存 |
| `medic.glb / recon.glb / gunner.glb / sniper.glb` | 4 个角色职业变体 | 43,534 ×4 | 同 MPFB 肉体 + 工装 + 9 个 `Gear_*` 穿戴 + 53 骨 + 12 clip；LOD1/2、FBX、胶囊碰撞在 `asset-pipeline/models/characters/<class>/` |

- 管线资产（LOD0/1/2 + `-col` 碰撞 GLB + FBX + 源 `.blend`）：`asset-pipeline/models/{fortifications,buildings,vehicles,weapons,fx_support}/`、`asset-pipeline/blend/`。
- 指标：`asset-pipeline/defilade_*_metrics.json`；逐资产渲染：`screenshots/defilade_review/`（42 张）；总览：`screenshots/showcase/asset_showcase.png`（75 件）。
- 运行期加载（2026-12-17 第三轮更新）：补充集 **39 个 GLB 已全部接入运行时**——4 个职业变体、`outpost/medical_tent/field_outpost/research/helipad`、`fortifications/*` 8 件工事、`weapons/{mg,atgm_launcher,mortar,rpg,grenade}.glb`、`fx_support/*` 4 个 RGBA 特效、`vehicles/*` 15 辆载具（含 `mbt_leopard/spaag_gepard/laser_aa/spaag_pantsir/supply_truck/ammo_truck/excavator/attack_heli/utility_heli`）；`ModelLoader.ts` 共 75 个加载键，全部在首屏加载。`props/supply_crate.glb` 也复制进运行时道具目录（`SM_SupplyCrate` 的 GLB 副本）。
- 运行时贴图优化：`tools/optimize_runtime_glbs.py` 重新编码了 `src/renderer/assets/models/` 中 66 个自有 GLB 的内嵌贴图（并行应用只读的 `weapons/{rifle,sniper,pistol}.glb` 显式跳过、未改动）（不透明 PNG→JPEG q90、带 alpha PNG 保留 alpha 限长边 512，只改图片 bufferView；几何/UV/材质/动画 buffer 不变），内嵌贴图 151.19 MB → 26.33 MB；原文件备份在 `build-temp/glb-backup-pre-opt/`。本目录 `MANIFEST` 表中列出的面数/贴图/尺寸为生成时指标，不受重编码影响；`asset-pipeline/models/**` 管线 GLB/FBX 未改动。
