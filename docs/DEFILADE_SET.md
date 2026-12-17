# Defilade 资产补充集（Defilade-set，2026-12-17）

> 对照 Defilade 图鉴截图（`C:\Users\lmh12\Desktop\11.19\新建文件夹 (2)` 的 4 张品类图）中
> 缺少的模型种类，用 **Blender 5.3.1** 全流程补充的 39 个运行时 GLB（32 个全新原创 + 3 个
> Defilade 社区 MOD 模型转制 + 4 个角色职业变体）。
>
> 既有的 36 件资产（3 角色、12 CC0 道具、补给箱、6 旧道具、3 武器、6 FX、2 载具、3 建筑）
> 与另一并行应用的 `weapons/{rifle,sniper,pistol}.glb`、`fx/*.glb`、`Generator scripts`
> **均未改动**；新内容全部写入新文件/新目录，并全部导入实时 Blender 总览场景
> `asset-pipeline/blend/AssetShowcase.blend`（15 行 / 3 列 / 75 件 / 259 网格 / ≈86.9 万三角形）。

---

## 1. 品类覆盖对照（Defilade 图鉴 → 本项目）

| 图鉴品类 | 图鉴条目 | 本项目资产 | 状态 |
|---|---|---|---|
| 载具 | 多管火箭发射车 | `vehicles/mlrs_himars.glb`（M142 HIMARS，MOD 转制） | 新增 |
| 载具 | M119 / 牵引榴弹炮 | `vehicles/howitzer_d30.glb`（D-30 122mm，MOD 转制） | 新增 |
| 载具 | 补给卡车、弹药卡车 | `vehicles/supply_truck.glb`、`vehicles/ammo_truck.glb` | 新增 |
| 载具 | 豹2坦克 | `vehicles/mbt_leopard.glb`（现代主战坦克，7 负重轮 + 楔形炮塔 + 120mm） | 新增 |
| 载具 | 布雷德利步兵战车 | `vehicles/ifv_bradley.glb`（履带 IFV + 25mm 机炮 + 双联 ATGM） | 新增 |
| 载具 | 斯特赖克装甲车 | `vehicles/apc_stryker.glb`（8×8 APC + 遥控武器站） | 新增 |
| 载具 | 格帕德防空炮 | `vehicles/spaag_gepard.glb`（双 35mm SPAAG + 搜索/跟踪雷达） | 新增 |
| 载具 | 马克斯激光防空车 | `vehicles/laser_aa.glb`（8×8 定向能防空车，发光镜头） | 新增 |
| 载具 | 阿帕奇直升机 | `vehicles/attack_heli.glb`（串列座舱、短翼火箭巢、机炮、长弓雷达罩） | 新增 |
| 载具 | 黑鹰直升机 | `vehicles/utility_heli.glb`（宽机身、16m 旋翼、救援绞盘） | 新增 |
| 载具 | 挖掘机 | `vehicles/excavator.glb`（履带挖掘机，动臂/斗杆/铲斗 + 液压缸） | 新增 |
| 载具 | （已有）主战坦克 | `vehicles/t64.glb`、`vehicles/bmpt.glb`（Defilade MOD，原有） | 原有 |
| 载具 | 防空导弹车（补充） | `vehicles/spaag_pantsir.glb`（Pantsir-S1，MOD 转制） | 新增 |
| 建筑 | 前哨基地 | `buildings/outpost.glb`（Hesco 围墙/大门/岗楼/指挥集装箱/通信塔/帐篷） | 新增 |
| 建筑 | 野战哨所 | `buildings/field_outpost.glb`（架空木台 + 沙袋掩体 + 伪装网顶） | 新增 |
| 建筑 | 兵营 | `buildings/barracks.glb`（原有） | 原有 |
| 建筑 | 工厂 | `buildings/factory.glb`（原有 War Factory） | 原有 |
| 建筑 | 研究所 | `buildings/research.glb`（双层实验楼 + 雷达罩 + 卫星天线 + 太阳能板 + 发电机） | 新增 |
| 建筑 | 直升机坪 | `buildings/helipad.glb`（八角混凝土坪 + H 标记 + 边缘灯 + 塔台 + 加油点 + 风向袋） | 新增 |
| 建筑 | 医疗帐篷 | `buildings/medical_tent.glb`（白色帆布脊帐篷 + 红十字 + 担架/药箱） | 新增 |
| 工事 | 铁丝网 | `fortifications/barbed_wire.glb` | 新增 |
| 工事 | 地雷 | `fortifications/landmine.glb`（反坦克雷 + 2 枚反步兵雷 + 警示牌） | 新增 |
| 工事 | 伪装网 | `fortifications/camo_net.glb`（RGBA 透明镂空网 + 支杆/拉绳） | 新增 |
| 工事 | 坦克壕沟 | `fortifications/tank_trench.glb`（土方剖面 + 木板护坡 + 栈板 + 梯 + 沙袋） | 新增 |
| 工事 | 混凝土墙 | `fortifications/concrete_wall.glb`（预制 T 墙 + 吊环/钢筋） | 新增 |
| 工事 | 反坦克陷阱 | `prop_Prop_TankTrap.glb`（原有） | 原有 |
| 工事 | 机枪阵地 | `fortifications/mg_nest.glb`（沙袋马蹄形 + 三脚架机枪 + 弹药箱） | 新增 |
| 工事 | 掩体 | `fortifications/bunker.glb`（覆土圆木掩体 + 射击孔 + 伪装网） | 新增 |
| 工事 | 混凝土掩体 | `fortifications/concrete_bunker.glb`（八角混凝土碉堡 + 4 射击孔） | 新增 |
| 步兵 / 兵种 | 步枪班/支援班 | `soldier.glb`（原有）；`gunner.glb`（机枪手） | 新增 |
| 步兵 / 兵种 | 工兵班 | `worker.glb`（原有） | 原有 |
| 步兵 / 兵种 | 特种部队 | `hero.glb`（原有） | 原有 |
| 步兵 / 兵种 | 医疗兵 | `medic.glb`（白盔 + 红十字臂章） | 新增 |
| 步兵 / 兵种 | 侦察班 | `recon.glb`（沙漠沙色套装） | 新增 |
| 步兵 / 兵种 | 狙击手组 | `sniper.glb`（深绿迷彩套装） | 新增 |
| 支援武器 | —（图鉴为兵种，本项目补模型） | `weapons/mg.glb`、`weapons/atgm_launcher.glb`、`weapons/mortar.glb`、`weapons/rpg.glb`、`weapons/grenade.glb` | 新增 |
| 效果渲染 | 空袭 | `fx_support/airstrike_beacon.glb`（红烟 + 信号灯 + 三脚信标） | 新增 |
| 效果渲染 | —（补充高质量贴图 FX） | `fx_support/smoke_screen.glb`、`fx_support/shockwave_ring.glb`、`fx_support/explosion_hd.glb` | 新增 |
| 服装 / 穿戴 | 肉体 → 衣物 → 穿戴 | 4 个职业变体沿用同一 MPFB 真人肉体 + 工装 + 9 个 `Gear_*` 穿戴蒙皮 + 53 骨骼；新增 20 张职业配色贴图（迷彩/工装/头盔/背心/臂章 × 4） | 新增 |

图鉴中的 13 个班种/小队（步枪班、机枪班、反坦克班、迫击炮班、反坦克导弹班等）在项目里以
**角色职业变体（7 套：soldier / worker / hero / medic / recon / gunner / sniper）+ 支援武器模型**
落地；未为每个班种单独制作独立人体网格。

---

## 2. 统一工艺管线（模型 + UV + 贴图 + 烘焙 + 绑定 + 优化 + 导出 + 引擎测试）

共用工具：`tools/blender/lib_kit.py`（bmesh 单网格多材质构建 / UV 打包 / LOD / 碰撞 / 导出 / 指标）、
`tools/blender/lib_textures_mil.py`（新增军用 PBR 贴图与 RGBA 特效贴图）、`tools/blender/lib_textures.py`（原有 11 套角色/建筑贴图）。

| 维度 | 落地方式 |
|---|---|
| **模型** | 米制（1 BU = 1 m），Blender Z-up、正面 `-Y`（glTF 导出后 Y-up、正面 `+Z`），原点位于包围盒地面中心（`min z = 0`）；倒角（Bevel，2 段）硬表面 + 按 38° 自动锐边；全部三角化后导出。 |
| **低模 / 面数** | 每个新资产 LOD0 在 1.0k–19.0k 三角形（车辆 9.4k–19.0k，建筑 2.8k–13.3k，工事 1.1k–4.9k，支援武器 1.5k–3.8k，FX 0.17k–1.1k）；MOD 载具 8.3k–31.7k。 |
| **UV** | 每个资产在合并后的单一网格上 `Smart UV Project`（66°）→ `Average Islands Scale` → `Pack Islands`（旋转、0.004 边距、CONCAVE），全部落在 **[0,1]** 且无重叠（`uv.inside01 = true`，覆盖率 0.10–0.86）。MOD 载具保留原作者烘焙 UV（`mlrs_himars`/`spaag_pantsir` 为平铺/重叠 UV）。 |
| **材质贴图** | 每材质 Principled PBR：BaseColor（sRGB）+ Normal（Non-Color，NormalMap 节点）+ Roughness 贴图（导出器自动打包为 `metallicRoughnessTexture`，G=粗糙度，B=金属度因子）；发光/玻璃/橡胶/激光镜头为标量/自发光材质。新增 17 套 512² 可平铺贴图（橄榄/沙/灰/黄/白/红涂装、林地/沙漠/狙击迷彩、锈、木材 ×2、泥土、绿/白帆布、警示斜纹、迷彩网/烟/焰/冲击波 RGBA）。 |
| **烘焙** | 新资产为**程序化 PBR 贴图直出**（同既有建筑/角色工艺），无高模→低模烘焙需求；全套管线保留 `SM_SupplyCrate` 的 Cycles 法线/AO/曲率/金属/粗糙度烘焙（`asset-pipeline/textures/SM_SupplyCrate_*.png`，见 `asset-pipeline/README.md` 交付物 1）。 |
| **角色额外** | 4 个新职业（medic / recon / gunner / sniper）由 `soldier_equipped.blend` 重贴图派生：53 骨骼 `game_engine` 蒙皮、12 段 UAL1 动捕 clip（159 通道/段）、18 材质、32 张贴图，43,534 tris；每个职业含 LOD0/LOD1(23,064)/LOD2(10,781)、FBX（12 clip + 内嵌贴图）、胶囊碰撞（r 0.30 m / h 1.72 m / 256 tris）。 |
| **优化项** | 每个新资产：`<name>.glb` 运行时 LOD0（`src/renderer/assets/models/…`）+ 管线包 `SM_<Name>.glb`（LOD0 + LOD1 45% + LOD2 16% + `SM_<Name>-col` 包围盒碰撞，12 tris）+ `SM_<Name>.fbx`（LOD0 + 碰撞）。FX 为广告牌卡片，LOD1/LOD2 为等价副本（不抽面，防止透明卡片塌陷）。 |
| **导出规范** | 命名：`SM_<PascalName>` 静态网格、`SM_Human_<Class>` 角色、`SM_Vehicle_<Name>` 载具、`SM_Weapon_<Name>` 武器、`SM_Fx_<Name>` 特效、`-col` 碰撞体、`M_<Name>` 材质；GLB（glTF 2.0，`export_tangents=True`，JPEG 内嵌或 RGBA PNG）+ FBX（`FBX_SCALE_ALL`，Y-up / -Z forward，内嵌贴图）。 |
| **引擎测试** | `tools/godot_verify/sync_assets.py` 同步全部 132 个 GLB（76 运行期 + 56 管线）→ Godot 4.5.1 `--headless --import` → `verify_glb_report.py`：**132/132 ok，0 failed**；`tools/audit_assets.py`：**132 assets**（仅 5 个胶囊碰撞体无 UV 的预期警告）。 |
| **Blender 展示** | `tools/blender/build_showcase.py` 无界面重建 `AssetShowcase.blend`（15 行 / 3 列 / 75 件）并渲染 `screenshots/showcase/asset_showcase.png`；实时 Blender 5.3.1 窗口（`AssetShowcase.blend` + `tools/blender/live_showcase_view.py`）保持打开、相机视图 + 材质预览、全部 75 件入画。 |

---

## 3. 指标总表

### 3.1 工事（`asset-pipeline/defilade_fortifications_metrics.json`）

| 资产 | 文件 | LOD0 / LOD1 / LOD2 tris | 尺寸 m (X×Y×Z) | 材质 / 贴图 | UV 覆盖 | 运行期 / 管线 / FBX |
|---|---|---:|---|---:|---:|---|
| 铁丝网 | `fortifications/barbed_wire.glb` | 3,986 / 1,746 / 1,268 | 3.16 × 0.74 × 1.46 | 4 / 12 | 0.25 | 440 / 690 / 1,860 KB |
| 地雷 | `fortifications/landmine.glb` | 3,952 / 1,778 / 626 | 1.11 × 0.38 × 0.35 | 4 / 12 | 0.43 | 450 / 649 / 1,676 KB |
| 伪装网 | `fortifications/camo_net.glb` | 1,880 / 842 / 288 | 5.05 × 3.66 × 2.11 | 5 / 13 | 0.69 | 424 / 492 / 1,675 KB |
| 坦克壕沟 | `fortifications/tank_trench.glb` | 4,884 / 2,196 / 772 | 6.52 × 3.80 × 1.92 | 5 / 15 | 0.18 | 695 / 1,026 / 1,848 KB |
| 混凝土墙 | `fortifications/concrete_wall.glb` | 1,060 / 476 / 160 | 4.28 × 0.64 × 2.66 | 5 / 9 | 0.71 | 226 / 299 / 1,184 KB |
| 机枪阵地 | `fortifications/mg_nest.glb` | 3,628 / 1,628 / 568 | 2.95 × 2.99 × 1.23 | 7 / 18 | 0.26 | 622 / 873 / 2,118 KB |
| 掩体 | `fortifications/bunker.glb` | 1,800 / 809 / 284 | 4.91 × 3.93 × 3.91 | 11 / 28 | 0.59 | 698 / 819 / 3,015 KB |
| 混凝土掩体 | `fortifications/concrete_bunker.glb` | 2,438 / 1,096 / 383 | 5.29 × 5.27 × 4.63 | 9 / 21 | 0.45 | 552 / 722 / 2,258 KB |

### 3.2 建筑（`asset-pipeline/defilade_buildings_metrics.json`）

| 资产 | 文件 | LOD0 / LOD1 / LOD2 tris | 尺寸 m | 材质 / 贴图 | UV 覆盖 | 运行期 / 管线 / FBX |
|---|---|---:|---|---:|---:|---|
| 前哨基地 | `buildings/outpost.glb` | 13,276 / 5,967 / 1,987 | 11.8 × 11.8 × 8.66 | 18 / 36 | 0.10 | 1,803 / 2,634 / 4,775 KB |
| 野战哨所 | `buildings/field_outpost.glb` | 5,316 / 2,392 / 811 | 4.60 × 3.50 × 5.05 | 12 / 25 | 0.21 | 943 / 1,278 / 2,909 KB |
| 研究所 | `buildings/research.glb` | 7,912 / 3,560 / 1,224 | 11.52 × 9.19 × 10.66 | 14 / 30 | 0.32 | 1,099 / 1,556 / 3,390 KB |
| 直升机坪 | `buildings/helipad.glb` | 6,804 / 3,060 / 1,086 | 9.39 × 9.69 × 4.90 | 18 / 30 | 0.47 | 974 / 1,375 / 3,364 KB |
| 医疗帐篷 | `buildings/medical_tent.glb` | 2,788 / 1,249 / 409 | 8.74 × 6.35 × 3.92 | 12 / 30 | 0.46 | 771 / 969 / 4,273 KB |

### 3.3 程序化载具（`asset-pipeline/defilade_vehicles_metrics.json`）

| 资产 | 文件 | LOD0 / LOD1 / LOD2 tris | 尺寸 m | 材质 / 贴图 | UV 覆盖 | 运行期 / 管线 / FBX |
|---|---|---:|---|---:|---:|---|
| 补给卡车 6×6 | `vehicles/supply_truck.glb` | 10,440 / 4,698 / 1,608 | 2.95 × 7.32 × 4.09 | 10 / 15 | 0.18 | 1,045 / 1,604 / 2,186 KB |
| 弹药卡车 + 吊臂 | `vehicles/ammo_truck.glb` | 10,232 / 4,603 / 1,564 | 2.95 × 8.17 × 3.99 | 13 / 24 | 0.14 | 1,228 / 1,824 / 3,047 KB |
| 主战坦克 (120mm) | `vehicles/mbt_leopard.glb` | 19,016 / 8,556 / 2,995 | 3.81 × 10.11 × 4.25 | 8 / 9 | 0.14 | 1,498 / 2,467 / 1,582 KB |
| 履带步兵战车 | `vehicles/ifv_bradley.glb` | 13,896 / 6,252 / 2,187 | 3.47 × 6.68 × 4.10 | 8 / 9 | 0.18 | 1,122 / 1,833 / 1,418 KB |
| 8×8 装甲车 | `vehicles/apc_stryker.glb` | 9,412 / 4,234 / 1,440 | 3.06 × 7.17 × 3.89 | 7 / 9 | 0.24 | 837 / 1,333 / 1,345 KB |
| 双 35mm 自行高炮 | `vehicles/spaag_gepard.glb` | 17,544 / 7,894 / 2,766 | 3.68 × 7.29 × 3.90 | 9 / 12 | 0.16 | 1,406 / 2,289 / 1,826 KB |
| 激光防空车 | `vehicles/laser_aa.glb` | 14,848 / 6,680 / 2,315 | 3.00 × 7.57 × 3.59 | 13 / 18 | 0.14 | 1,381 / 2,145 / 2,431 KB |
| 武装直升机 | `vehicles/attack_heli.glb` | 11,040 / 4,967 / 1,736 | 13.65 × 16.64 × 4.89 | 7 / 9 | 0.19 | 925 / 1,523 / 1,370 KB |
| 通用直升机 | `vehicles/utility_heli.glb` | 5,400 / 2,429 / 841 | 13.90 × 15.36 × 4.92 | 6 / 6 | 0.28 | 520 / 825 / 948 KB |
| 挖掘机 | `vehicles/excavator.glb` | 12,492 / 5,620 / 1,968 | 2.60 × 8.14 × 4.05 | 8 / 12 | 0.17 | 1,174 / 1,870 / 1,822 KB |

> 尺寸含天线/旋翼/吊臂外廓（如卡车高度 4.1 m 为天线，车体高约 3.0 m；直升机 X/Y 尺寸为旋翼直径）。
> 材质/贴图数为管线 GLB（含碰撞代理材质）；运行期 LOD0 各少 1 个代理材质。

### 3.4 Defilade 社区 MOD 载具转制（`asset-pipeline/defilade_mod_vehicles_metrics.json`）

| 资产 | 运行期文件 | 来源 / 作者 / 许可 | LOD0 / LOD1 / LOD2 tris | 尺寸 m | 材质 / 贴图 |
|---|---|---|---:|---|---:|
| M142 HIMARS 火箭炮 | `vehicles/mlrs_himars.glb` | *M142 HIMARS – US Army (WARNO mod)* by **rran81**，Sketchfab Standard（经 Defilade Community Mods，非商业） | 23,619 / 11,809 / 4,723 | 2.57 × 7.00 × 2.48 | 3 / 9 |
| D-30 122mm 榴弹炮 | `vehicles/howitzer_d30.glb` | *D-30 howitzer* by **42manako**，CC-BY-4.0 | 8,267 / 4,133 / 1,653 | 4.88 × 5.40 × 1.60 | 1 / 1 |
| Pantsir-S1 弹炮合一 | `vehicles/spaag_pantsir.glb` | *Pantsir-S1 SPAAGM – Russian Army (WARNO mod)* by **rran81**，Sketchfab Standard（经 Defilade Community Mods，非商业） | 31,723 / 15,861 / 6,344 | 2.43 × 8.00 × 4.20 | 4 / 12 |

转制处理：合并为单网格 `SM_Vehicle_<Name>_LOD0`、按真实车长统一缩放（7.0 / 5.4 / 8.0 m）、长轴对齐 Y、
原点归中贴地、保留原作者烘焙 UV（`mlrs_himars` 4 层 UV / `spaag_pantsir` 4 层 UV；`howitzer_d30` 仅 BaseColor 贴图）、
新增 LOD1/LOD2（50% / 20% Decimate）+ 包围盒碰撞 + 管线 GLB/FBX + 源 `.blend`；
作者/来源/许可写入对象自定义属性（GLB `extras`）。D-30 为放列状态（大架展开，宽 4.88 m）。

### 3.5 支援武器（`asset-pipeline/defilade_weapons_metrics.json`）

| 资产 | 文件 | LOD0 / LOD1 / LOD2 tris | 尺寸 m | 材质 / 贴图 | UV 覆盖 | 运行期 / 管线 / FBX |
|---|---|---:|---|---:|---:|---|
| 通用机枪 7.62 | `weapons/mg.glb` | 3,064 / 1,377 / 489 | 0.61 × 1.78 × 0.43 | 5 / 6 | 0.35 | 333 / 526 / 847 KB |
| 反坦克导弹发射器 | `weapons/atgm_launcher.glb` | 2,900 / 1,304 / 463 | 0.21 × 1.54 × 0.64 | 7 / 15 | 0.45 | 431 / 601 / 1,698 KB |
| 81mm 迫击炮 | `weapons/mortar.glb` | 3,848 / 1,730 / 609 | 1.22 × 0.90 × 1.44 | 6 / 12 | 0.36 | 463 / 677 / 1,528 KB |
| 火箭筒 RPG | `weapons/rpg.glb` | 2,828 / 1,271 / 451 | 0.15 × 1.78 × 0.27 | 6 / 15 | 0.43 | 402 / 560 / 1,774 KB |
| 手雷 | `weapons/grenade.glb` | 1,466 / 658 / 233 | 0.09 × 0.11 × 0.17 | 5 / 12 | 0.54 | 248 / 325 / 1,340 KB |

> 未触碰另一应用的 `weapons/{rifle,sniper,pistol}.glb`（252 / 388 / 120 tris，15:36 未变）。

### 3.6 FX 补充（`asset-pipeline/defilade_fx_support_metrics.json`，RGBA alphaMode=BLEND）

| 资产 | 文件 | tris | 尺寸 m | 材质 / 贴图 | 运行期 / 管线 / FBX |
|---|---|---:|---|---:|---|
| 空袭信标 | `fx_support/airstrike_beacon.glb` | 1,110 | 1.54 × 1.48 × 2.37 | 6 / 13 | 1,509 / 1,658 / 1,409 KB |
| 烟幕 | `fx_support/smoke_screen.glb` | 756 | 4.79 × 1.84 × 2.40 | 3 / 7 | 883 / 988 / 833 KB |
| 冲击波环 | `fx_support/shockwave_ring.glb` | 168 | 3.40 × 3.40 × 1.29 | 4 / 5 | 644 / 689 / 531 KB |
| 高清爆炸 | `fx_support/explosion_hd.glb` | 460 | 3.62 × 3.75 × 3.18 | 6 / 6 | 769 / 871 / 642 KB |

> 使用 `smoke_fx_rgba` / `red_smoke_rgba` / `dust_fx_rgba` / `flare_fx_rgba` / `shockwave_fx_rgba`（512² 椭圆径向淡出 + 噪声），
> 与另一应用 `fx/*.glb`（6 个纯色无贴图模型）分目录并存，未修改其文件。

### 3.7 角色职业变体（`asset-pipeline/defilade_classes_metrics.json`）

| 职业 | 文件 | 配色 | tris | LOD1 / LOD2 | 关节 / 动画 | 材质 / 贴图 | FBX | 碰撞 |
|---|---|---|---:|---|---:|---:|---:|---|
| 医疗兵 | `medic.glb` | 白盔 + 白底红十字臂章 + 浅橄榄迷彩 | 43,534 | 23,064 / 10,781 | 53 / 12 | 18 / 32 | 16.7 MB | 256 tris 胶囊 |
| 侦察兵 | `recon.glb` | 沙漠沙色迷彩 / 沙色盔与背心 | 43,534 | 23,064 / 10,781 | 53 / 12 | 18 / 32 | 16.8 MB | 256 tris 胶囊 |
| 机枪手 | `gunner.glb` | 深橄榄套装 + 黄色支援臂章 | 43,534 | 23,064 / 10,781 | 53 / 12 | 18 / 32 | 16.5 MB | 256 tris 胶囊 |
| 狙击手 | `sniper.glb` | 深绿迷彩 + 深绿盔/背心 | 43,534 | 23,064 / 10,781 | 53 / 12 | 18 / 32 | 16.3 MB | 256 tris 胶囊 |

- 派生自 `soldier_equipped.blend`（完整肉体 → 工装 → 9 个 `Gear_*` 蒙皮穿戴 → 53 骨 → 12 clip），
  覆盖 5 个材质（`M_Human_Camo / Worksuit / Helmet / Vest / Patch`）为 `_Medic / _Recon / _Gunner / _Sniper` 变体；
  新贴图 `class_<class>_*_albedo.png`（20 张）由原贴图 numpy 着色/十字绘制生成。
- 交付物目录：`asset-pipeline/models/characters/<class>/SM_Human_<Class>_{LOD0,LOD1,LOD2}.glb`、`.fbx`、`_Collision.glb`。

---

## 4. 文件与脚本

| 路径 | 说明 |
|---|---|
| `tools/blender/lib_kit.py` | 新增：bmesh 构建器 + UV 打包 + LOD/碰撞 + GLB/FBX 导出 + 指标 |
| `tools/blender/lib_textures_mil.py` | 新增：17 套程序化军用 PBR 贴图 + 6 张 RGBA 特效贴图（输出 `asset-pipeline/textures/defilade_set/`，6.7 MB） |
| `tools/blender/generate_defilade_fortifications.py` | 生成 8 件工事 |
| `tools/blender/generate_defilade_buildings.py` | 生成 5 栋建筑 |
| `tools/blender/generate_defilade_vehicles.py` | 生成 10 辆程序化载具 |
| `tools/blender/convert_defilade_mod_vehicles.py` | 转制 3 个 Defilade MOD 载具（HIMARS / D-30 / Pantsir） |
| `tools/blender/generate_defilade_weapons.py` | 生成 5 件支援武器（运行期文件 `weapons/{mg,atgm_launcher,mortar,rpg,grenade}.glb`） |
| `tools/blender/generate_defilade_fx_support.py` | 生成 4 个 RGBA 特效（`fx_support/*.glb`） |
| `tools/blender/export_class_variants.py` | 从 `soldier_equipped.blend` 导出 4 个职业变体 + LOD/FBX/碰撞 |
| `tools/blender/build_showcase.py` | 扩展为 15 行 / 3 列 / 75 件（新增角色职业、支援武器、FX 补充、MOD 载具、程序化载具 A/B、Defilade 建筑、工事）；光照随场景尺寸缩放；相机 AZ 22° / EL 36° 自适应取景 |
| `tools/audit_assets.py` | 复用；审计 132 个 GLB（`asset-pipeline/asset_audit.json`、`docs/ASSET_AUDIT.md`） |
| `tools/godot_verify/sync_assets.py` | 扩展为同步 76 个运行期 GLB + 56 个管线 GLB（`assets/models/**`、`assets/pipeline/**`） |
| `screenshots/defilade_review/` | 42 张 Cycles 逐资产审阅图（每件 `*_threeq.png`，坦克 3 视角，直升机坪 2 视角，4 职业 `class_*_threeq.png`） |
| `screenshots/showcase/asset_showcase.png` | 1920×1080 EEVEE 总览渲染（75 件） |
| `build-temp/desktop_live.png` | 实时 Blender 5.3.1 窗口截图（资产总览，不关闭） |
| `asset-pipeline/defilade_*_metrics.json` | 6 份指标（fortifications / buildings / vehicles / mod_vehicles / weapons / fx_support / classes） |

### 复现命令（PowerShell，在 `rts-game/` 下）

```powershell
$bl = 'D:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
& $bl -b -t 6 --python tools/blender/generate_defilade_fortifications.py
& $bl -b -t 6 --python tools/blender/generate_defilade_buildings.py
& $bl -b -t 6 --python tools/blender/generate_defilade_vehicles.py
& $bl -b -t 6 --python tools/blender/convert_defilade_mod_vehicles.py
& $bl -b -t 6 --python tools/blender/generate_defilade_weapons.py
& $bl -b -t 6 --python tools/blender/generate_defilade_fx_support.py
& $bl -b -t 6 --python tools/blender/export_class_variants.py
& $bl -b -t 8 --python tools/blender/build_showcase.py

python tools/audit_assets.py
python tools/godot_verify/sync_assets.py
& 'C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\tools\godot\Godot_v4.5.1-stable_win64_console.exe' --headless --path tools/godot_verify --import
python tools/godot_verify/verify_glb_report.py

# 实时展示窗口（不关闭；关闭后重开用同一命令）
Start-Process 'D:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -ArgumentList `
  '"C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\rts-game\asset-pipeline\blend\AssetShowcase.blend" --python "C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\rts-game\tools\blender\live_showcase_view.py"'
```

---

## 5. 验证结果（2026-12-17 17:20–17:50）

| 检查 | 结果 |
|---|---|
| `python tools/audit_assets.py` | **AUDIT_OK 132 assets**；新资产全部含 UV（[0,1] 内）、NORMAL、TANGENT、BaseColor/MetallicRoughness/Normal 贴图、LOD0/1/2 节点、`-col` 碰撞节点；仅 5 个胶囊碰撞体无 UV 的预期警告 |
| `Godot 4.5.1 --headless --import` + `verify_glb_report.py` | **132 / 132 ok，failed=0**（`tools/godot_verify/verify_report.json`） |
| `build_showcase.py`（Blender 5.3.1 无头） | 退出码 0；`items=75 meshes=259 tris~868687`；`AssetShowcase.blend` 155.5 MB；`asset_showcase.png` 2.33 MB |
| 实时 Blender 5.3.1 | PID 23364 打开 `AssetShowcase.blend`，相机视图 + 材质预览 + 隐藏叠加层，75 件全部在场景中；窗口在前台保持打开（`build-temp/desktop_live.png`） |
| 另一并行应用文件 | `generate_weapons.py` / `generate_fx.py` / `render_weapons_fx.py` / `extend_showcase_gear.py` / `build_gallery.py`、`weapons/{rifle,sniper,pistol}.glb`、`fx/*.glb`、`screenshots/{gallery,weapons_fx*}`、`AssetGallery.blend*` 的修改时间保持 15:36–16:14 未变（只读引用） |

---

## 6. 已知限制

1. **程序化建模精度**：新建筑/工事/载具/武器为参数化硬表面（倒角 + PBR 贴图 + 细部构件），
   非人工雕刻/扫描级；适合 RTS 俯视与中景，近景细节（焊缝、布料褶皱、混凝土破损）有限。
2. **MOD 载具许可**：`mlrs_himars`、`spaag_pantsir`（Sketchfab Standard，经 Defilade Community Mods 非商业分发）与
   `howitzer_d30`（CC-BY-4.0，需署名 42manako）沿用与 T-64/BMPT 相同的非商业限制，商业发行前须替换或取得授权。
3. **MOD 载具 UV/贴图**：保留原作者 UV（平铺/重叠，覆盖 >1）与贴图；`howitzer_d30` 仅 BaseColor 贴图（无 MR/Normal），
   与 `t64.glb` 的源资产限制相同。未对 MOD 源 GLB 本身做任何改动（仅转换输出副本）。
4. **角色职业变体**：4 个新职业通过重贴图实现（同网格/同动画），非独立人体造型；班种专属装备（医疗包、狙击伪装网等）未新增几何。
5. **FX 为广告牌卡片**：`smoke_screen` / `explosion_hd` / `airstrike_beacon` 为交叉透明卡片 + 发光核心，
   在实时引擎（Three.js/Godot）中按 alpha blend 使用效果最佳；Cycles 静态审阅图中多卡片叠加会显得偏实。
6. **运行时接入范围（2026-12-17 第三轮已全部接入）**：第二轮接入 14 个 GLB（4 职业变体、`outpost`/`medical_tent`、5 工事、4 载具）；第三轮把**剩余 25 个 GLB 全部接入玩法**（见 §8）：`field_outpost`/`research`/`helipad`、`supply_truck`/`ammo_truck`/`mbt_leopard`/`spaag_gepard`/`laser_aa`/`attack_heli`/`utility_heli`/`excavator`/`spaag_pantsir`、5 件支援武器（`mg`/`rpg` 挂到机枪手/火箭筒兵骨骼，`grenade` 挂到全部角色并作为英雄 G 手雷，`mortar`/`atgm_launcher` 作为可建造的迫击炮/反坦克导弹阵地）、4 个 `fx_support`（`airstrike_beacon` 作为可建造空袭信标，`smoke_screen`/`shockwave_ring`/`explosion_hd` 作为 `FxModelRenderer` 的远距 HD 爆炸/烟幕特效）、`camo_net`/`tank_trench`/`concrete_bunker`。运行时 75 个模型全部在首屏加载（`CORE_MODEL_KEYS`），无资产再留在资产库外。
7. **角色 GLB 无 TANGENT**：与原有 soldier/worker/hero 一致，由引擎在存在 normalMap 时自动生成切线。
8. **运行时 GLB 贴图重编码**：`tools/optimize_runtime_glbs.py` 把 `src/renderer/assets/models/` 内嵌贴图统一重编码（不透明 PNG→JPEG q90、带 alpha 的 PNG 保留 alpha 并限长边 512），只改写图片 bufferView，几何/材质/动画数据不变；并行应用只读的 `weapons/{rifle,sniper,pistol}.glb` 在脚本中显式跳过（已从备份逐字节还原、mtime 保持 15:36）；原始 GLB 备份在 `build-temp/glb-backup-pre-opt/`。管线目录 `asset-pipeline/models/**` 的 LOD/FBX 交付物未改动。


---

## 7. 运行时接入（2026-12-17 第二轮「全面完善优化」）

| 资产 | 接入方式 |
|---|---|
| `medic.glb` / `recon.glb` / `gunner.glb` / `sniper.glb` | `EntityKind.Medic=12 / Recon=13 / Gunner=14 / Sniper=15`；`units.json` 定义（医疗兵带随身治疗 2 HP/s，医疗兵优先施救）；兵营生产；`ModelLibrary.classes` 加载，`modelForKind()` 选择，`AnimatedSoldierRenderer` 近景渲染（同 53 骨/12 段动捕，实体 id/kind 复用重建） |
| `buildings/outpost.glb`、`buildings/medical_tent.glb` | `EntityKind.Outpost=20`（1500 HP、18 动能伤害/16 射程自动火力、24 视野）、`MedicalTent=21`（6 HP/s、7 m 范围治疗友军步兵）；工程兵建造；`BuildingRenderer` 1:1 米制渲染 |
| `fortifications/{barbed_wire,landmine,mg_nest,bunker,concrete_wall}.glb` | `EntityKind.BarbedWire=22`、`Landmine=23`、`MgNest=24`、`Bunker=25`、`ConcreteWall=26`；工程兵建造；`FortificationSystem`：墙完工写入 `Grid.dynamic` 动态阻挡（摧毁解除）、地雷 2.4 m 触发 120 爆炸伤害 + 4.5 m 溅射 50%、铁丝网 3.2 m 内减速 50%、MG 阵地/掩体自动火力；均注册为掩体提供者（地雷/铁丝网除外） |
| `vehicles/{ifv_bradley,apc_stryker,howitzer_d30,mlrs_himars}.glb` | `EntityKind.Ifv=16`、`Apc=17`、`Howitzer=18`、`Mlrs=19`；战车工厂生产；`VehicleRenderer` 按类型+队伍映射，按真实车宽缩放，长轴对齐 +Z |
| `soldier/worker/hero` | 不变（仍为 `EntityKind.Soldier/Worker/Hero`；`modelForKind` 改为 `switch` 并返回 `null` 给非步兵） |

未接入运行时的补充集资产保留在 `src/renderer/assets/models/`（并随 `copy-assets` 复制、参与审计/Godot 校验/总览），后续可按同一模式（`EntityKind` 追加 + `Kinds.ts` 分类 + `ModelLoader` 路径 + 渲染映射 + 数据定义 + 测试）继续接入。

---

## 8. 运行时接入（2026-12-17 第三轮：剩余资产全部接入）

| 资产 | 接入方式 |
|---|---|
| `buildings/field_outpost.glb`、`buildings/research.glb`、`buildings/helipad.glb` | `EntityKind.FieldOutpost=27`（800 HP、10 动能/15 射程/0.5 s 自动火力、30 视野）、`Research=28`（900 HP、+2.5 能量/s 被动产出、16 视野）、`Helipad=29`（800 HP、生产武装/通用直升机）；工程兵可在「建筑」页签建造；`BuildingRenderer` 1:1 米制渲染；`InstancedUnitRenderer` 回退几何 |
| `buildings/research`（同上） | `data/buildings.json` `incomeEnergy: 2.5`，`FortificationSystem` 每 tick 结算产出（未完工不产出、仅玩家） |
| `vehicles/supply_truck.glb`、`vehicles/ammo_truck.glb`、`vehicles/excavator.glb` | `EntityKind.SupplyTruck=36`（+1.5 晶体/s）、`AmmoTruck=37`（+1.5 能量/s，并带 5 HP/s / 7 m 治疗光环）、`Excavator=38`（+3 晶体/s）；战车工厂生产；属于支援载具（不进入救援流程、不被 AI 编入进攻队）；`VehicleRenderer` 映射与 `MODEL_WIDTH`（1.6 / 1.6 / 1.8 m 车宽基准按模型外廓） |
| `vehicles/mbt_leopard.glb`、`spaag_gepard.glb`、`laser_aa.glb`、`spaag_pantsir.glb` | `EntityKind.HeavyTank=32`（520 HP、65 爆炸/3.5 m 溅射/20 射程/1.8 s）、`Spaag=33`（16 动能/0.3 s/20 射程/弹速 55）、`LaserAa=34`（42 能量即时命中/24 射程）、`Pantsir=35`（50 爆炸/2 m 溅射/26 射程/弹速 60）；战车工厂生产；`VehicleRenderer` 14 类映射 |
| `vehicles/attack_heli.glb`、`utility_heli.glb` | `EntityKind.AttackHeli=30`（280 HP、34 动能/1.5 m 溅射/18 射程/0.9 s、弹速 50、速度 9）、`UtilityHeli=31`（320 HP、26 视野、4 HP/s / 7 m 治疗光环、速度 10）；直升机坪（`producerKindFor → Helipad`）生产；`Kinds.AIR_KINDS`：`MovementSystem` 直线飞行并按 `Config.AIR_ALTITUDE=9` 悬停在地形上方，`NavigationSystem`/`CoverSystem`/分离力/救援系统跳过；`VehicleRenderer` 按 `py` 渲染 |
| `weapons/mg.glb`、`weapons/rpg.glb` | `AnimatedSoldierRenderer.WEAPON_BY_KIND`：机枪手（Gunner）持 `mg`、火箭筒兵（`EntityKind.RpgSoldier=41`，兵营生产，60 爆炸/2.2 m 溅射/16 射程/弹速 30/110 HP）持 `rpg`；武器包围盒居中后逐帧对齐 `hand_r` 骨骼（枪口方向 `hand_r → middle_01_r`，按原生枪口轴换算） |
| `weapons/grenade.glb` | 所有角色 `spine_03` 挂一枚手雷模型；英雄模式 **G 键**投掷手雷（`EntityKind.Projectile`，16 m 落点、0.7 s 飞行、55 爆炸 + 5 m 溅射、冷却 6 s），由 `CombatSystem` 按投射物规则结算，`isTargetableKind()` 保证敌方不会索敌/击落投射物 |
| `weapons/mortar.glb`、`weapons/atgm_launcher.glb` | 作为可建造武器阵地：`EntityKind.MortarPit=39`（`building:weapon_mortar`，240 HP、70 爆炸/5 m 溅射/42 射程/3.5 s/弹速 26）、`AtgmPost=40`（`building:weapon_atgm`，260 HP、110 爆炸/1.5 m 溅射/32 射程/4.5 s/弹速 35）；自动开火走 `CombatSystem` |
| `fx_support/airstrike_beacon.glb` | `EntityKind.AirstrikeBeacon=45`（60 HP、120 晶体/60 能量、2 s 建造；工事页签可建造）；`FortificationSystem`：完工 2 s 后进入 `AIRSTRIKE_DELAY=3.2 s` 倒计时，随后在 `AIRSTRIKE_POINTS` 5 个落点各造成半径 4 m / 90 爆炸伤害（`_struck` 去重、不伤友军）并销毁信标；玩家方触发时弹出「空袭已抵达」toast |
| `fx_support/smoke_screen.glb`、`shockwave_ring.glb`、`explosion_hd.glb` | `ModelLoader.FX_IDS` + `FxModelRenderer`：`ParticleSystem` 引爆/命中/死亡/曳光时旁路驱动模型特效（池化、淡出）；爆炸半径 ≥8 m 远距时追加 `smoke_screen`；越肩/距爆点 <24 m 时自动跳过 HD 卡片模型，避免 3–5 m 半透明面片遮挡镜头 |
| `fortifications/camo_net.glb` | `EntityKind.CamoNet=42`（120 HP、5×2.1×3.6 m）；`FortificationState.camoNets` 注册中心与半径 4.5 m，`isConcealed(team,x,z)` 让伪装网内的玩家单位被敌方自动索敌的有效射程减半；`CombatSystem` 自动索敌读取 |
| `fortifications/tank_trench.glb` | `EntityKind.TankTrench=43`（500 HP、6.5×1.9×3.8 m）；`FortificationSystem` 对 4.5 m 内敌方**地面载具**施加 `slow 0.2`（步兵与空军不受影响） |
| `fortifications/concrete_bunker.glb` | `EntityKind.ConcreteBunker=44`（1200 HP、24 动能/17 射程/0.7 s 自动火力、20 视野）；可建造工事；`BuildingRenderer` 渲染 |

> 第二轮已接入的 14 个 GLB（4 职业变体、`outpost`/`medical_tent`、5 工事、4 载具）见 §7。
> 至此补充集 39 个 GLB 全部进入运行时：`ModelLoader` 加载表 75 个键（`classes 4 / props 19 / vehicles 15 / buildings 19 / weapons 6 / fx 9`），
> 新实体枚举值 12–45 追加在 `EntityKind` 末尾（旧枚举值/存档不变），`tests/unit/expansion.test.ts` 13 项覆盖数据/分类、生产规则、空军飞行、被动产出、治疗光环、伪装网、坦克壕沟、迫击炮、空袭信标、手雷（含 `healthSystem` 同 tick 回归）与模型加载表。

### 第三轮验证（2026-12-17 19:00–19:50）

| 检查 | 结果 |
|---|---|
| `python tools/audit_assets.py` | `AUDIT_OK 133 assets`（新增运行时 `props/supply_crate.glb`；仍仅 5 个碰撞胶囊无 UV 的预期警告） |
| `sync_assets.py` + Godot 4.5.1 `--headless --import` + `verify_glb_report.py` | 同步 133 个 GLB（66 个因贴图优化变更；并行应用只读的 3 个武器 GLB 跳过）；**133 / 133 ok，0 failed** |
| 运行时验证 `node build-temp/verify-defilade-runtime.mjs` | `loaded=75 failed=[]`；`classes=[medic,recon,gunner,sniper]`、`vehicles=15`、`buildings=19`（含 `weapon_mortar/weapon_atgm/airstrike_beacon`）、`weapons=6`、`fx=9`、`props=19`；场景渲染 buildings=19 / vehicles=14 / animated=14；页面零报错 |
