# 全面审查与完善记录（2026-12-17 第二轮）

> 目标：「读取项目的所有文件和代码，还有哪些不够完善，需要优化的，全部完善优化」。
> 本轮通读了 `src/`（主进程 / preload / 渲染进程全部 core、systems、nav、render、input、ai、data、audio、save、ui、math）、
> `tests/`、`tools/` 构建脚本与全部文档，对照第一轮交付（Defilade 资产补充集）的已知限制，
> 定位并修复了下列问题；全部改动均有类型检查、ESLint、单测、构建、E2E 与运行时验证佐证。

---

## 1. 修复 / 完善清单

| # | 类别 | 位置 | 问题 | 处理 |
|---|---|---|---|---|
| 1 | 资产接入 | `render/ModelLoader.ts`、`render/VehicleRenderer.ts`、`render/BuildingRenderer.ts`、`render/InstancedUnitRenderer.ts`、`render/AnimatedSoldierRenderer.ts`、`render/Renderer.ts` | 补充集 39 个 GLB 只进了资产库/审计，游戏内完全不加载：4 个职业变体、5 栋建筑、8 件工事、13 辆载具、5 件支援武器、4 个 FX 都是「死资产」 | 接入 4 个职业变体、`outpost`/`medical_tent`、5 种工事、4 辆载具（共 14 个运行时 GLB）：`ModelLibrary` 新增 `classes`，`buildings` 映射扩展到 10 种实体，`modelForKind` 按 `EntityKind` 选骨骼模型，`VehicleRenderer` 按类型+队伍映射 5 种载具（各模型真实车宽缩放），实例化回退几何扩展到 25 类；`Renderer` 仅隐藏模型确实就绪的批次 |
| 2 | 新玩法实体 | `core/Types.ts`、`core/Kinds.ts`（新）、`data/units.json`、`data/buildings.json`、`data/DataTypes.ts`、`data/DataLoader.ts` | 没有兵种职业、新建筑、工事、载具的玩法定义 | 在 `EntityKind` 末尾追加 15 个类型（12–26，旧存档/枚举值不变）；新增 `core/Kinds.ts` 统一分类与生产规则（`producerKindFor/canProduce/isStructureKind/isInfantryKind/isVehicleKind/isResourceKind/isCombatantKind`）；`units.json` +8 个单位、`buildings.json` +7 个建筑/工事；DataLoader schema 增加可选 `heal` |
| 3 | 工事行为 | `systems/FortificationSystem.ts`（新）、`core/Game.ts`、`nav/Grid.ts` | 工事没有任何行为（README 记为未实现） | 新系统每 tick：混凝土墙完工后写入 `Grid.dynamic` 动态阻挡（摧毁/未完工解除并失效流场）、地雷 2.4 m 触发 120 爆炸伤害 + 4.5 m 溅射 50% 并自毁、铁丝网 3.2 m 内减速敌方步兵、医疗帐篷 7 m 内 6 HP/s 治疗友军步兵、医疗兵随身 2 HP/s 治疗；前哨基地/机枪阵地/掩体通过战斗系统自动开火 |
| 4 | 枚举区间假设 | `MovementSystem`、`CombatSystem`、`CommandSystem`、`CoverSystem`、`RescueSystem`、`SelectionController`、`Minimap.tsx`、`Overlay2D.ts`、`UnitPortrait.tsx`、`EnemyAIController` | 多处用 `kind >= 5 && kind <= 9`、`kind >= EntityKind.Crystal`、`kind >= EntityKind.HQ` 等数字区间判断，新增枚举值（12–26）会被误判为建筑/资源/不可开火 | 全部改为 `Kinds.ts` 语义判断；`MovementSystem` 改为按 `speedByKind <= 0` 判定静止单位；`CoverSystem`/`RescueSystem` 的伤员判定、掩体提供者同步修正 |
| 5 | 玩家建造的防御建筑无火力 | `systems/CommandSystem.ts`、`core/World.ts` | `Build` 命令创建建筑时只写生命/视野，**不写战斗字段**（伤害/射程/冷却/投射物），玩家建造的前哨基地/机枪阵地/掩体永远不会开火 | 抽出 `applyDefToEntity(world, id, def)` 同时供 `spawnEntity` 与 `Build` 复用；`Build` 额外校验只能放建筑/工事、并发生成类型后的间距按两者半径计算（小工事可贴近摆放） |
| 6 | 生产队列 | `systems/CommandSystem.ts`、`systems/SimContext.ts`、`core/World.ts`、`core/Game.ts`、`ui/CommandCard.tsx` | 队列只能入队，不能取消/退款；生产建筑被毁队列费用蒸发；任何建筑都能排任何单位 | 新增 `CommandType.CancelProduction`：取消队尾一项并全额退款、清空时重置计时；`World.destroyEntity` 返还被毁生产建筑队列内已付费用；`Produce` 用 `canProduce` 门控；`Game.produce/findProducer` 用 `producerKindFor`；`Game.cancelProduction()` + `UiSnapshot` 新增 `selectedWorkers/producerId/queue/queueProgress` |
| 7 | 英雄射击 | `input/HeroController.ts` | 垂直俯仰只影响镜头，命中仍是水平锥形（README 已知限制） | 命中改为沿准星方向（yaw + pitch）的 3D 射线：与实体中心（按高度/占地取半径）做圆柱近似求交，曳光沿 3D 方向绘制；保留 `pitch=0` 时与旧行为一致；换弹时长改读 `weapons.json` 的 `rifle.reloadTime`（缺省 1.8 s），武器数据不再孤立 |
| 8 | 渲染器重入缺陷 | `render/Renderer.ts` | `loadRealisticModels` 以 `models && animated` 为守卫：若角色 GLB 全部加载失败（`animated === null`），每次重开对局都会重新加载全部 GLB 并**重复创建 Prop/Vehicle/Building 渲染器并重复挂到场景** | 改用 `this.models` 作为守卫（加载结束即赋值），重开对局直接复用 |
| 9 | 医疗/救援 | `systems/RescueSystem.ts` | ① 施救者搜索会把**建筑**（速度 0、永远走不到）当成救援者；② 施救完成后施救者的 `RESCUING(10)` 状态可能残留；③ 新兵种（kind ≥ 12）被 `kind >= HQ` 误判为建筑永不倒地 | 施救者只限可移动作战单位/工程兵，医疗兵权重 ×4、英雄 ×0.6；完成后清理 `RESCUING`；伤员判定改用 `isInfantryKind/isVehicleKind`；`CommandType.Move` 替换魔法数字 `1` |
| 10 | 采集闭环 | `systems/HarvestSystem.ts`、`systems/CleanupSystem.ts` | 矿点被采空后工人回基地卸载完就 **Idle 发呆**，不再去下一个矿点；枯竭矿点在世界里留下缩成 0.01 的空壳占实体槽与血条 | 卸载后若原矿点枯竭/被移除，自动寻找最近同类矿点并重新进入 `Harvesting`（清路径立即寻路）；`CleanupSystem` 直接销毁枯竭资源实体 |
| 11 | 音频 | `systems/AudioSystem.ts`、`core/Game.ts` | `bindAudioEvents` 在每次 `start()` 重复调用；且 `audio.resume()` 只在切换英雄模式时调用，RTS 模式下**永远没有声音** | 音效事件绑定并入 `bindWorldEvents` 的一次性守卫；`start()` 注册 `pointerdown/keydown` 首次手势监听启动 `AudioContext`，`dispose()` 移除 |
| 12 | 地图/阵营 | `data/maps/arena02.json`（新）、`data/DataLoader.ts`、`ui/GameMenu.tsx`、`ui/Settings.ts`、`App.tsx`、`core/Game.ts`、`src/main/index.ts`、`render/BuildingRenderer.ts` | 主菜单地图下拉只有写死的 `arena01`（`defaultValue`）无法选择；`factions.json` 从未被加载，阵营选择无效果 | 新增第二张地图 `arena02`（河谷阵地 02）与 `MAPS/MAP_IDS` 注册表、`loadData(world, mapId)`；`Settings.mapId`（主进程白名单同步校验）持久化；`factions.json` 纳入 zod 加载；阵营决定建筑识别色（联盟 蓝/红，部落 红/蓝）`Renderer.setFaction → BuildingRenderer.setFaction` |
| 13 | 读档一致性 | `core/Game.ts` | 读档后不重建导航网格与掩体点：新工事动态阻挡会残留、掩体点仍指向旧实体 id | `load()` 成功后 `grid.build(currentMap)`（清动态阻挡并重建地形）、`fort.reset()`、`flow.invalidate()`、`rebuildCoverPoints` |
| 14 | 命令卡 / HUD | `ui/CommandCard.tsx`、`ui/Hud.tsx`、`ui/SelectionPanel.tsx`、`ui/i18n.ts`、`ui/styles.css` | 命令卡只有 5 个按钮、不区分可用性（没选工人也能点建造）；生产队列不可见；toast 连续弹出时旧计时器会提前清掉新提示；部分文案硬编码中文 | 命令卡分「指令 / 建造·工事 / 训练·生产」三组：9 种可建造建筑/工事（未选工程兵禁用、激活态高亮）、11 种可生产单位、队列非空时显示「取消生产 (n)」；HUD 使用 i18n 的 HP/AMMO/就绪；toast 计时器去竞态；选择面板文案 i18n；移除 `Config.MAX_UNITS > 0 && null` 死代码 |
| 15 | 加载性能 | `render/ModelLoader.ts` | 35 个 GLB（约 100 MB）串行加载，首次进入对局进度条很慢 | 6 路并发加载（完成数/总数上报进度），失败仍逐项回退程序化几何 |
| 16 | 清理 | `core/Config.ts`、`ui/SelectionPanel.tsx`、`render/AnimatedSoldierRenderer.ts`、`input/HeroController.ts` | `HERD_RESPAWN` 废弃别名、`state === 9` / `kind === 4` 魔法数字、`as never` 强转、未用变量 | 删除废弃别名；改用 `UNIT_STATE_WOUNDED` / `EntityKind.Hero` / `EntityKind` 类型与具名导入 |
| 17 | 文档 | `README.md`、`docs/ARCHITECTURE.md`、`docs/BUILD.md`、`docs/CONTROLS.md`、`docs/DEFILADE_SET.md`、`docs/DEFILADE_ANALYSIS.md`、`src/renderer/assets/models/MANIFEST.md` | 多处过期/失实：简介「10 段动作」（实为 12）、验证表仍是 42 GLB / 41 测试 / 123 文件、限制条目已过时 | 全部同步本轮实现、数字与命令；新增本文件 `docs/OPTIMIZATION.md` |

### 新增 / 修改的关键文件

- 新增：`src/renderer/game/core/Kinds.ts`、`src/renderer/game/systems/FortificationSystem.ts`、`src/renderer/game/data/maps/arena02.json`、`tests/unit/defilade-content.test.ts`、`docs/OPTIMIZATION.md`、`build-temp/verify-defilade-runtime.mjs`。
- 修改（源码）：`core/{Types,World,Game,Config}.ts`、`data/{DataLoader,DataTypes,units.json,buildings.json}`、`systems/{SimContext,CommandSystem,CombatSystem,MovementSystem,CoverSystem,RescueSystem,HarvestSystem,CleanupSystem,AudioSystem}.ts`、`ai/{BuildOrder,EnemyAIController}.ts`、`input/{HeroController,SelectionController}.ts`、`render/{ModelLoader,Renderer,BuildingRenderer,VehicleRenderer,InstancedUnitRenderer,AnimatedSoldierRenderer,Overlay2D,CameraRig}.ts`、`ui/{CommandCard,Hud,SelectionPanel,Minimap,UnitPortrait,GameMenu,Settings,i18n}.tsx|ts`、`styles.css`、`App.tsx`、`main/index.ts`。
- 未触碰并行应用文件：`tools/blender/{generate_weapons,generate_fx,render_weapons_fx,extend_showcase_gear,build_gallery}.py`、`models/weapons/{rifle,sniper,pistol}.glb`、`models/fx/*.glb`、`AssetGallery.blend*`、`screenshots/{gallery,weapons_fx*}`；资产 GLB 本身未改动（审计 132/132、Godot 132/132 保持有效）。

---

## 2. 新增测试（`tests/unit/defilade-content.test.ts`，15 项）

- 全部新增实体类型均有定义、分类函数与生产建筑规则正确；地图注册表与 `arena02` 加载；兵营可训练新职业、不能生产坦克。
- 取消生产：单项取消全额退款并重置计时；多项时只取消队尾且保留队首计时；带队列建筑被摧毁返还已付费用。
- 工事：混凝土墙完工阻挡/摧毁解除/在建不阻挡；地雷直击 96（爆炸 120×轻甲 0.8）、溅射 48、不伤友军、自毁；铁丝网只减速范围内敌方步兵；医疗帐篷 6 HP/s、医疗兵 2 HP/s、敌我不混、满血不溢出；前哨基地自动开火打掉敌方士兵血量；资源点不被误伤。
- 英雄 3D 俯仰瞄准：水平命中；俯角 −0.45 rad 时 8 m 外地面敌人不被命中（仍消耗弹药）。

原 12 个测试文件 41 项全部保持通过（`settings-fog.test.ts` 的 `toEqual` 期望同步加入 `mapId`）。

---

## 3. 验证结果（2026-12-17 第二轮）

| 检查 | 命令 | 结果 |
|---|---|---|
| 类型检查 | `pnpm run typecheck` | 通过（0 错误） |
| 代码检查 | `pnpm run lint` | 通过（0 问题） |
| 单元测试 | `pnpm test` | **13 个文件 / 56 个测试全部通过** |
| 生产构建 | `pnpm run build` | 成功：`out/main/index.js` 6.89 kB、`out/preload/index.js` 1.57 kB、`out/renderer` 136 模块（JS 1,697.19 kB + CSS 6.10 kB）；`copy-assets` **182 文件 / 258.47 MB** |
| E2E 冒烟 | `pnpm run e2e` | **7 / 7 通过**（SwiftShader 软件渲染） |
| 运行时验证 | `node build-temp/verify-defilade-runtime.mjs` | `classes=[medic,recon,gunner,sniper]`、`vehicles=[t64,ifv_bradley,apc_stryker,howitzer_d30,bmpt,mlrs_himars]`、`buildings=[hq,barracks,factory,outpost,medical_tent,barbed_wire,landmine,mg_nest,bunker,concrete_wall]`、`props=12`、`factions=[alliance,horde]`、`defs=22`；场景渲染 buildings=10 / vehicles=5 / animated=13；命令卡 22 个按钮；取消生产 队列 2→1、晶体 900→950；页面零报错；截图 `build-temp/renders/defilade_runtime.png` |
| Windows 打包 | `pnpm run build:win` | 成功：`RTS Shooter Setup 1.0.0.exe` 288.83 MB、`RTS-Shooter-Portable.exe` 288.63 MB、`win-unpacked` 537 MB（`app.asar` 278.67 MB） |
| 打包产物启动验证 | `node build-temp/verify-packaged.mjs` | `soldier/hero/worker=true`、`props=12`、`vehicles=[ifv_bradley,t64,apc_stryker,howitzer_d30,mlrs_himars,bmpt]`、`buildings=[hq,barracks,factory,medical_tent,barbed_wire,outpost,landmine,mg_nest,bunker,concrete_wall]`、`vehiclesRendered=0`（开局无载具）、`buildingsRendered=2`、`animated=6`、`propInstances=40` |
| 资产审计 / Godot | 资产 GLB 未改动 | 沿用第一轮结果：审计 132 assets、Godot 132/132 ok |

---

## 4. 仍保留的已知限制（未在本轮强行处理）

1. **其余补充集资产未接入玩法**：野外哨所、研究所、直升机坪、补给/弹药卡车、豹2、武装/通用直升机、挖掘机、Pantsir、5 件支援武器、4 个 FX 补充、伪装网、坦克壕沟、混凝土掩体只存在于资产库/总览；接入方式可复用本轮模式（`EntityKind` 追加 → `Kinds.ts` → `ModelLoader` → 渲染映射 → 数据 → 测试）。
2. **命中为圆柱近似**：英雄射线与子弹命中是 2D 圆柱近似，不是逐三角形物理射线；空军/隧道/多层建筑等 3D 场景不支持。
3. **`debug.stats.drawCalls` 在后处理开启时只统计最后一个 pass**（`renderer.info` 在 EffectComposer 多 pass 后只保留最后一道全屏 pass）；F3 面板中的 DrawCalls 在 medium/high 画质下不具参考性（low 画质准确）。
4. **鼠标→地面使用 y=0 平面**：高地地形上点击命中点有轻微偏移。
5. **无完整 RVO/ORCA**、无联机/回放/语音、无 macOS/Linux 打包验证（同 README 已知限制）。
6. **MOD 载具许可以及部分资产非商业限制**（见 `docs/ASSET_LICENSES.md`）不变。

---

## 5. 第三轮（2026-12-17）：加载 / 画质 / 流畅度 + 剩余资产全部接入 + 真人游玩回归

> 目标：「优化一下项目这个游戏运行加载以及游玩的问题解决出现的问题，加载不能太慢而且所有道具和角色都能正常使用和运行；
> 并且补充所有还没有的资产（尚未接入玩法的补充集资产）都要全部完整仔细完成」；过程中根据反馈追加：
> 「不能只打开界面后就结束，还要模拟真人进行玩才能找出问题」「运行速度卡顿不流畅，而且清晰度不够模型运行的时候不清晰」。

### 5.1 修复 / 完善清单

| # | 类别 | 位置 | 问题 | 处理 |
|---|---|---|---|---|
| 1 | 投射物武器全部失效（严重回归） | `systems/HealthSystem.ts` | `healthSystem` 把所有 `hp<=0` 的存活实体当死亡销毁；战斗系统/英雄手雷用 `world.createEntity()` 生成的投射物没有生命值槽（`health.clear` 后 hp=0），且 `healthSystem` 在同 tick 的 `combatSystem` 之后运行 → **炮弹/手雷/火箭弹一生成就被销毁，坦克/步战车/火炮/火箭炮/RPG/迫击炮/ATGM/Pantsir/手雷在真实对局中全部零伤害**（单测逐系统调用未暴露） | 循环开头 `if (!isTargetableKind(kind)) continue;`（投射物/装饰/资源不参与生死判定）；`expansion.test.ts` 的手雷用例改为带 `healthSystem` 的完整 tick 顺序，并新增坦克炮弹命中用例 |
| 2 | 英雄越肩相机失效 | `render/EffectComposer.ts` | 改写为「仅 high 走 EffectComposer」后，medium/low 直接渲染仍用构造时传入的 `rtsCamera`，`setCamera()` 只更新 `RenderPass.camera` → **默认中画质下按 Tab 进入英雄模式仍是俯视相机** | 新增 `activeCamera` 字段，`setCamera()` 同步更新，直接渲染用 `activeCamera`；`play-session` 断言 `activeIsHero && 相机位于英雄身后低空` |
| 3 | 加载慢 / 游玩中卡顿 | `render/ModelLoader.ts`、`App.tsx`、`core/Game.ts`、`tools/optimize_runtime_glbs.py`（新） | 运行时 GLB 共 324 MB（角色每个 ~20 MB，内嵌 1024² PNG）；后台流式加载时每加载一个 GLB 与渲染争抢 GPU（SwiftShader 下实测每模型 5–11 秒阻塞）→ 进局慢且游玩中卡顿 | ① 新增 `tools/optimize_runtime_glbs.py`：PIL 重编码内嵌贴图（不透明 PNG→JPEG q90、带 alpha PNG 保留 alpha 限长边 512），只改图片 bufferView，几何/动画/材质字节保留；66 个文件贴图 151.19 MB→26.33 MB，`models/` 324 MB→201 MB（备份 `build-temp/glb-backup-pre-opt/` 210 MB；脚本显式跳过并行应用只读的 `weapons/{rifle,sniper,pistol}.glb`，首次运行时曾误优化这 3 个文件，已从备份原样还原并保持 15:36 mtime）；② `CORE_MODEL_KEYS` 纳入全部 75 个模型、8 路并发，在 loading 遮罩期间加载；③ `Game.setLoading(true)`（`App.handleStart` finally 复位）在加载期间暂停 rAF 3D 渲染，把 GPU/主线程让给解码；④ 地面 PBR 只加载 `Ground` 4 张并并行，各向异性 8。实测（AMD Radeon iGPU，D3D11）：点击开始→进入对局 **3.3 s**（`coreMs 1937 ms`、`pbrMs 52 ms`），75 个模型全部就绪、零失败；SwiftShader 下 4.8 s |
| 4 | 画质发糊 | `render/Renderer.ts`、`EffectComposer.ts`、`PbrMaterials.ts`、`ModelLoader.ts`、`FogOfWar.ts`、`CameraRig.ts` | medium 画质走 FXAA 全屏模糊；贴图无各向异性过滤；默认镜头 70 m 让 1.8 m 士兵只有十几像素；未探索迷雾纯黑 alpha 0.92 把地图盖死；地图外露出大片天蓝色背景 | ① `WebGLRenderer({ antialias: true })` 画布 MSAA；medium/low 直接渲染不再经过 FXAA；high 的 EffectComposer 用两块 4×MSAA RT + Bloom + OutputPass；② 地面贴图 `anisotropy=8`、模型贴图 `anisotropy=4`（`sharpenTextures`）；③ 默认相机距离 70→52 m；④ 迷雾改为深蓝半透明（未探索 alpha 0.78 / 已探索 0.39）；⑤ 加 1400 m 荒土垫面遮住地图外天空；⑥ 资源点配色（晶体青蓝 / 能量琥珀）替代白色占位多面体 |
| 5 | 近景特效遮屏 / 粒子方块 | `render/FxModelRenderer.ts`（新）、`render/ParticleSystem.ts`、`render/Renderer.ts` | 英雄技能半径 15–25 m 直接把 3–5 m 的爆炸模型放大到 20–50 m；`fx_support` 的烟幕/冲击波卡片在越肩视角贴脸变成巨大半透明面片；`PointsMaterial` 无贴图，爆炸粒子是橙色硬边方块 | 模型特效尺寸按半径钳制，`setViewer()` 注入相机位置/视角模式：越肩或距爆点 <24 m 只保留火球/烟团/碎屑，远距（RTS/远处战斗）才叠加 `explosion_hd`/`shockwave_ring`/`smoke_screen`；`ParticleSystem` 用 64² 径向渐变 `DataTexture` 圆形粒子贴图 |
| 6 | 剩余 19 类玩法实体接入 | `core/Types.ts`、`core/Kinds.ts`、`data/{units,buildings}.json`、`DataTypes.ts`、`DataLoader.ts` | 补充集剩余资产只在资产库/总览：野战哨所、研究所、直升机坪、补给/弹药卡车、豹2、格帕德、激光防空、Pantsir、武装/通用直升机、挖掘机、5 件支援武器、4 个 FX 补充、伪装网、坦克壕沟、混凝土掩体 | `EntityKind` 追加 27–45（旧值不变）；`Kinds.ts` 新增 `AIR_KINDS/SUPPORT_VEHICLE_KINDS/TRAIN_AIR_KINDS/isAirKind/isSupportVehicleKind/isTargetableKind` 等，`producerKindFor` 增补火箭筒兵→兵营、7 种载具→工厂、2 种直升机→直升机坪；`units.json` +11 单位、`buildings.json` +9 建筑/工事；`DataTypes/DataLoader` 增 `incomeCrystal/incomeEnergy`；`ai/BuildOrder` 增加火箭筒兵、豹2 |
| 7 | 空军单位 | `systems/MovementSystem.ts`、`NavigationSystem.ts`、`CoverSystem.ts`、`RescueSystem.ts`、`core/Config.ts` | 无空中单位逻辑 | `AIR_ALTITUDE=9`；MovementSystem 空军分支直线飞向目标并悬停于 `grid.heightAt + 9`；导航/分离力/掩体/伤员流程跳过空军；`VehicleRenderer` 按实体 `py` 渲染 |
| 8 | 工事/支援行为 | `systems/FortificationSystem.ts`、`CombatSystem.ts`、`core/SimContext.ts` | 伪装网、坦克壕沟、混凝土掩体、迫击炮/ATGM 阵地、空袭信标、治疗光环、被动收入无行为 | `FortificationState` 增加 `camoNets/camoNetCount/airstrikes`；`isConcealed()` 让隐蔽友军被敌方自动索敌有效射程减半；坦克壕沟减速敌方地面载具（`slow 0.2`）；`def.heal` 通用治疗光环（建筑/医疗兵/通用直升机/弹药卡车，步兵+载具友军）；`incomeCrystal/incomeEnergy` 被动产出（研究所、补给/弹药卡车、挖掘机）；空袭信标完工 2 s 后 3.2 s 倒计时、5 个落点各 90 爆炸伤害并自毁；迫击炮/ATGM/混凝土掩体/野战哨所自动开火（CombatSystem 自动索敌改为最近目标并支持建筑/工事）；`isTargetableKind` 阻止索敌/溅射投射物与资源 |
| 9 | 英雄手雷 / 武器模型 | `input/HeroController.ts`、`render/AnimatedSoldierRenderer.ts` | 支援武器模型（mg/rpg/grenade）未出现在角色身上；无 G 手雷 | G 键在准星方向 16 m 抛出手雷投射物（0.7 s 飞行、55 爆炸 + 5 m 溅射、冷却 6 s）；`WEAPON_BY_KIND` 给工程兵/步兵/医疗/侦察/英雄/机枪手/狙击手/火箭筒兵挂对应武器 GLB，武器按 `hand_r` 与 `middle_01_r` 骨骼逐帧对齐（`WEAPON_MUZZLE` 处理不同原生枪口轴），所有角色 `spine_03` 挂手雷；兵营新增火箭筒兵 |
| 10 | 命令卡 / 界面 | `ui/CommandCard.tsx`、`ui/i18n.ts`、`ui/UnitPortrait.tsx`、`ui/styles.css` | 命令卡只有「指令/建造·工事/训练·生产」三组，无法区分建筑/工事/步兵/载具/空军；新单位无文案 | 6 个页签 `指令/建筑/工事/步兵/载具/空军`（`.cmd-tab`，底部 `.cmd-footer` 英雄切换）；按 `BUILDING_KINDS/FORTIFICATION_KINDS/TRAIN_*_KINDS` 动态生成按钮；未选工程兵时建造/工事按钮禁用；i18n 增补 9 条建造、10 条生产、6 条页签文案；头像图标支持空军/火箭筒兵 |
| 11 | 渲染映射 | `render/{ModelLoader,VehicleRenderer,BuildingRenderer,InstancedUnitRenderer}.ts`、`PropLayout.ts` | 新模型无渲染映射 | `VEHICLE_IDS` 15、`BUILDING_IDS` 19（含 `weapon_mortar/weapon_atgm/airstrike_beacon`）、`WEAPON_IDS` 6、`FX_IDS` 9、`CLASS_IDS` 4、`PROP_IDS` 19（复制 `SM_SupplyCrate.glb` → `props/supply_crate.glb`，并接入 `prop_Prop_*` 6 个旧道具）；`KIND_LIST` 扩到 44 类回退几何；渲染器在模型缺失时 `ensureModel()` 按需补载；`syncModelVisibility()` 仅在模型确实就绪时隐藏实例化批次 |
| 12 | 文档 | `README.md`、`docs/{OPTIMIZATION,DEFILADE_SET,ARCHITECTURE,CONTROLS,BUILD}.md`、`src/renderer/assets/{README.md,models/MANIFEST.md}`、`docs/ASSET_AUDIT.md`（重生成） | 第二轮文档写着「剩余资产未接入」「antialias:false/FXAA」「35 GLB 6 路并发」「13 文件 56 测试」等过期内容 | 全部同步为第三轮实现与数字 |

### 5.2 新增测试与验证脚本

- `tests/unit/expansion.test.ts`（新，13 项）：数据/分类与生产规则（含直升机坪/RPG 兵）、模型加载表（`ALL_MODEL_KEYS` 文件均存在、`CORE=ALL`、`BACKGROUND` 为空）、空军直线飞行与 9 m 悬停、直升机坪生产、被动收入（研究所/补给卡车/弹药卡车/挖掘机、未完工不产出）、治疗光环（通用直升机/弹药卡车）、伪装网隐蔽（13 m 外敌方射程 14 m 不索敌 → 摧毁伪装网后被索敌）、最近目标自动索敌、坦克壕沟减速（只对敌方地面载具）、铁丝网、迫击炮 35 m 自动火力、空袭信标倒计时/伤害/不伤友军/自毁、英雄手雷（含 `healthSystem` 同 tick 回归）、坦克炮弹投射物回归。
- `build-temp/play-session.mjs`（新，**模拟真人游玩**，Playwright 真实鼠标/键盘事件，默认硬件 GPU）：开始游戏并测量加载（75 模型/无失败/核心 1.9 s）→ 点选/框选工程兵 → 右键晶体采集 → 等晶体入库 → Tab 英雄模式（检查越肩相机确实位于英雄身后）→ WASD 移动、左键射击耗弹、R 换弹补满、G 手雷投射物、Q/E 冷却、F 冲刺位移、模型特效激活 → Tab 返回 → 点主基地经命令卡训练工程兵、队列 3 项取消队尾退款 +50、出队 → 选工人点「兵营」右键放置工地并等完工 → 点兵营训练步兵/医疗兵 → 工事页签建铁丝网 → 建战车工厂、直升机坪 → 工事页签建空袭信标并验证空袭后自毁 → 工厂生产步兵战车、机场生产武装直升机（py>6）→ ESC 暂停菜单保存/继续/读取并恢复运行 → 批量生成全部剩余 36 类检查渲染器识别 → 实机战斗回归（两辆豹2 自动索敌投射物伤害敌方步兵 100→22/48/40/48）→ 全程无页面错误。**45 / 45 通过**，截图 `build-temp/renders/play-01…06-*.png`。
- `build-temp/verify-defilade-runtime.mjs`（更新）：断言 75 个模型加载、19 种建筑/工事、15 辆载具、6 武器、9 FX、19 道具全部可用，场景渲染 19 建筑 / 14 载具 / 14 骨骼角色，零报错；截图 `build-temp/renders/defilade_runtime.png`。

### 5.3 第三轮验证结果（2026-12-17）

| 检查 | 命令 | 结果 |
|---|---|---|
| 类型检查 | `pnpm run typecheck` | 通过（0 错误） |
| 代码检查 | `pnpm run lint` | 通过（0 问题） |
| 单元测试 | `pnpm exec vitest run` | **14 个文件 / 69 个测试全部通过** |
| 生产构建 | `pnpm run build` | 成功：`out/main/index.js`、`out/preload/index.js`、`out/renderer` 136 模块（JS 1,730.02 kB + CSS 6.56 kB）；`copy-assets` **183 文件 / 139.43 MB** |
| E2E 冒烟 | `pnpm run e2e` | **7 / 7 通过**（SwiftShader；含「500 单位 drawcall ≤ 200」——中画质改直接渲染后该断言统计到真实 draw call，仍通过） |
| 模拟真人游玩 | `node build-temp/play-session.mjs` | **45 / 45 通过**（硬件 GPU：AMD Radeon iGPU / ANGLE D3D11；加载 3.3 s；开局 FPS 82；零页面错误） |
| 运行时验证 | `node build-temp/verify-defilade-runtime.mjs` | 75 模型全部加载；buildings 19 / vehicles 14 / animated 14；队列取消退款 2→1、晶体 901.8→952.7；零报错 |
| 资产审计 | `python tools/audit_assets.py` | `AUDIT_OK 133 assets`（仅 5 个碰撞胶囊无 UV 的预期警告） |
| Godot 导入验证 | `sync_assets.py` + `--headless --import` + `verify_glb_report.py` | **133 / 133 ok，0 failed**（含从备份还原的 3 个只读武器 GLB 重新同步） |
| Windows 打包 | `pnpm run build:win` + `node build-temp/verify-packaged.mjs` | Setup 169.75 MB / Portable 169.56 MB / win-unpacked 418 MB（app.asar 159.67 MB）；打包后 asar 内 75 个模型全部加载，drawCalls=198，零报错 |

### 5.4 仍保留的已知限制（第三轮后）

1. **写实骨骼模型上限 24 个近景步兵**：超出的步兵用实例化回退几何（性能预算取舍；第三轮后已无「占位胶囊」默认状态——首屏即加载全部模型）。
2. **`drawCalls` 为真实统计**：中/低画质直接渲染后 `renderer.info.render.calls` 反映真实值（含阴影 pass）；密集展示场景约 700 次，正常对局 + 500 单位基准仍 ≤ 200（E2E 断言）。
3. **模组载具许可**：`mlrs_himars`、`spaag_pantsir`、`t64`、`bmpt` 非商业，`howitzer_d30` CC-BY-4.0 需署名 42manako；商业发行前须替换或取得授权。
4. **命中为圆柱近似**：英雄射线与子弹命中不是逐三角形物理射线。
5. **手动/脚本触发的 `play-session` 是 Playwright 级「真人输入」**（真实鼠标点击/拖拽/按键，不是游戏内 API 直调），但不覆盖长时间对局的经济/平衡与所有 AI 难度下的完整胜负流程。
6. **空军无独立碰撞/空战**：直升机直线飞行、悬停与对地/对单位射击；空中单位之间无空战规避，也不阻挡地面单位。
