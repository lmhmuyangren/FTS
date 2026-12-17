# RTS Shooter 架构文档

> 本文档描述 **RTS Shooter**（`rts-shooter` v0.1.0）的实际实现架构，对应源码位于 `src/renderer/game/`（渲染进程）、`src/main/`（Electron 主进程）与 `src/preload/`（安全桥接层）。所有描述均以已实现代码为准。

---

## 1. 总览

RTS Shooter 是一个运行在 Electron 中的 3D 即时战略 + 英雄射击混合游戏。技术栈为 **TypeScript 5.5（strict）+ Three.js 0.169（WebGL2）+ React 18 + Electron 31 + Vite 5 / electron-vite 2 + zod + Vitest + Playwright**。

整体分层：

| 层 | 主要目录 | 职责 |
| --- | --- | --- |
| 主进程 | `src/main/index.ts` | BrowserWindow、菜单、单实例锁、F11 全屏、IPC 存档/设置、安全策略 |
| 预加载层 | `src/preload/index.ts` | `contextBridge` 暴露白名单 API，参数与路径校验 |
| 渲染进程 — 仿真核心 | `src/renderer/game/core/` | ECS、World、固定步长主循环、时钟、RNG、事件总线、对象池、Game 总控 |
| 渲染进程 — 系统 | `src/renderer/game/systems/` | 命令、导航、移动、战斗、生命、生产、采集、建造、工事/战地医疗、视野、音频、清理、动画 |
| 渲染进程 — 导航 | `src/renderer/game/nav/` | Grid、A*、FlowField、SpatialHash、Formation、NavAgent |
| 渲染进程 — 渲染 | `src/renderer/game/render/` | Renderer、InstancedMesh 合批、地形、迷雾、粒子、贴花、后处理、相机、调试绘制、道具/载具/建筑/骨骼角色渲染 |
| 渲染进程 — 输入 | `src/renderer/game/input/` | InputManager、SelectionController、CommandController、HeroController |
| 渲染进程 — 数据 | `src/renderer/game/data/` | JSON 数据定义 + zod 校验 + 初始实体生成 |
| 渲染进程 — AI | `src/renderer/game/ai/` | 分阶段敌方 AI、建造序列、编队、效用评分 |
| 渲染进程 — 存档 | `src/renderer/game/save/` | 快照序列化/反序列化、SaveManager |
| 渲染进程 — UI | `src/renderer/game/ui/`、`src/renderer/App.tsx` | React HUD、小地图、命令卡、菜单、i18n |

**核心设计目标**：确定性仿真（固定步长 + 可播种 RNG）、热路径零分配（SoA + 预分配 TypedArray + 对象池）、渲染与仿真解耦（alpha 插值）、单一数据流向（输入 → 命令缓冲 → 系统 → 组件 → 渲染 → React UI）。

---

## 2. ECS：SoA 结构化数组与对象池

### 2.1 EntityStore（`core/ECS.ts`）

- 预分配 `Config.MAX_ENTITIES = 4096` 个实体槽位。
- `alive: Uint8Array` 标记存活，`generation: Uint16Array` 防止悬空引用（销毁时 generation +1，uint16 回绕）。
- `free: number[]` 空闲表在构造时**倒序**填充，使小 id 优先复用；`create()` 从尾部 `pop()`，`destroy()` 归还 id。容量耗尽返回 `-1`。
- `createWithId(id)` 供存档还原按原始 id 恢复实体（从空闲表 `splice` 移除）；`clear()` 重置全部状态。
- `countAlive` 提供 O(1) 存活计数。

### 2.2 组件 Store（全部 SoA / TypedArray）

所有组件以 **entityId 为下标**的并行数组存储，热路径零分配：

| Store | 关键字段 |
| --- | --- |
| `TransformStore` | `px/py/pz`、`prevX/prevY/prevZ`（供 alpha 插值）、`yaw`、`sx/sy/sz`；`set()`、`savePrev()` |
| `VelocityStore` | `vx/vy/vz` |
| `UnitStore` | `kind`、`team`、`state`、`selected`、`target`(-1 无)、`moveX/moveZ`、`hasMove`、`stuckTimer`、`repathTimer`、`waypoint`、`pathLen`、`heroFlag` |
| `HealthStore` | `hp`、`maxHp`、`armor`（护甲类型） |
| `CombatStore` | `damage`、`range`、`cooldown`、`timer`、`attackType`、`splash`、`slow`、`projectile`、`speed` |
| `HarvestStore` | `carrying`、`carryKind`、`resourceId`、`rate`、`timer`、`capacity` |
| `ProductionStore` | `queue: Int32Array(N*8)`（每实体最多 8 个队列项）、`queueLen`、`timer`、`rallyX/rallyZ` |
| `ConstructionStore` | `buildKind`、`progress`、`buildTime`、`builder`、`completed` |
| `VisionStore` | `radius` |
| `HeroStore` | `shield/maxShield`、`ammo/maxAmmo`、`reloadTimer`、`skillQ/skillE`、`respawnTimer` |
| `ProjectileStore` | `vx/vy/vz`、`damage`、`owner`、`team`、`ttl`、`splash`、`slow`、`attackType` |
| `ResourceStore` | `amount`、`kind` |

每个 Store 提供 `clear(id)` 用于实体销毁时归零槽位。

### 2.3 World（`core/World.ts`）

`World` 聚合全部 Store、`EventBus`、`Rng(seed=12345)`、数据定义（`unitDefs`/`buildingDefs`/`weaponDefs`/`factionDefs`、`playerFaction`）、双方资源（初始晶体 500、能量 200、人口上限 200）、双方主基地 id、`gameOver`/`winner`。

- `spawnEntity(world, opt)` 按 JSON 定义（`UnitDef`/`BuildingDef`）一次性初始化全部组件（战斗/视野字段由 `applyDefToEntity()` 写入，玩家建造的防御工事共用同一函数）；英雄额外初始化护盾/弹药。
- `destroyEntity(id)` 在清理槽位前：释放未完工工地的建造者、返还未完成生产队列的已付费用。
- `spawnResource()` 生成中立资源节点（晶体/能量）。
- `resourcesOf(team)` 与 `emitResources()` 供经济系统使用。

### 2.4 对象池（`core/Pool.ts`）

通用 `Pool<T>`：`factory`、`reset`、`prealloc`；`acquire()` 复用或新建并 reset，`releaseAll()` 把游标归零。粒子系统另用固定环形缓冲（`MAX_PARTICLES = 2000`）实现零分配。**确定性 RNG 见第 6 节。**

---

## 3. 固定步长主循环

### 3.1 GameLoop（`core/GameLoop.ts`）

- rAF 驱动：`realDt = min(0.1, (now - lastTime)/1000)`，避免后台标签页的巨大跳变。
- 失焦暂停：`focusPaused` 由 `Game.start()` 中 `window.blur/focus` 事件切换；为 `true` 时既不推进仿真也不执行 tick，但仍渲染。
- 每帧：`onSyncTime(realDt)` 返回本帧应执行的 tick 数 → 循环调用 `onTick()` → `onRender(realDt, 0)`。渲染的 `alpha` 由 `Time` 持有，Game 的 render 回调内部直接读取 `this.time.alpha`。

### 3.2 Time（`core/Time.ts`）

- `FIXED_DT = 1/30`（30 Hz），`MAX_CATCHUP_TICKS = 5`。
- `advance(realDt)`：累加器消费整数个固定步长；超过 5 步的上限时**丢弃余量**，防止“死亡螺旋”。`alpha = accumulator / FIXED_DT`。
- `paused` 时不累加，`alpha = 0`。`onTick()` 累加 `simTime += FIXED_DT` 并递增 `tick`。
- `simTime`/`tick` 随存档保存，读档后恢复。

### 3.3 渲染插值

`TransformStore` 在每个 tick 开始时由 `MovementSystem` 调用 `savePrev(id)` 保存上一 tick 位置；渲染时按 `prev + (curr - prev) * alpha` 插值，英雄位置与单位实例矩阵均使用同一 alpha，保证画面平滑。

---

## 4. 系统固定执行顺序（`core/Game.ts` 的 `tick()`）

每个 tick 严格按下列顺序执行（注释与代码一致）：

1. **Input** — `handleInputTick(dt)`：处理 Tab 模式切换、F3 调试、英雄控制（`HeroController`）或非英雄模式下的选择（`SelectionController`）与命令卡输入（`CommandController`）。ESC 暂停由 React `App.tsx` 统一处理并调用 `Game.setPaused()`，避免与建造模式取消重复触发。
2. **Command** — `commandSystem(ctx)`：消费玩家命令缓冲。
3. **AI** — `aiUpdate.update(ctx, dt)`：敌方 AI 写入命令缓冲；因其在 Command 之后写入，**同 tick 再执行一次 `commandSystem(ctx)`**，确保 AI 命令当帧生效。
4. **重建空间哈希** — `rebuildHash()`：清空并按所有存活实体当前位置插入 `SpatialHash`。
5. **Navigation** — `navigationSystem(ctx)`：卡住 2 秒或路径失效的单位重新 A* 寻路。
6. **Movement** — `movementSystem(ctx)`：路径跟随、分离力、地形贴合、边界裁剪、卡住检测。
7. **Combat** — `combatSystem(ctx)`：投射物推进与命中、自动索敌、开火、溅射/减速、伤害矩阵。
8. **Health** — `healthSystem(ctx)`：死亡处理、护盾恢复、胜负判定（仅主基地被毁；英雄阵亡进入 15 秒复活队列，不再以英雄全灭判负）。只处理 `isTargetableKind()` 的实体——投射物/装饰/资源没有生命值槽（`hp===0`），若不跳过，战斗系统同 tick 刚生成的炮弹/手雷会被本系统立即销毁（第三轮修复的回归缺陷）。
9. **Production** — `productionSystem(ctx)`：队列出兵（费用已在入队时扣除）、人口检查、集结点。
10. **Harvest** — `harvestSystem(ctx)`：工人往返资源点与基地、携带量、储量枯竭与结算。
11. **Construction** — `constructionSystem(ctx)`：工人推进建造进度，完成后恢复建筑满血。
11b. **工事与战地医疗** — `fortificationSystem(ctx, fort, dt)`：完工混凝土墙写入 `Grid.dynamic` 动态阻挡（摧毁后解除并 `flow.invalidate()`）、地雷触发爆炸 + 溅射、铁丝网范围内减速敌方步兵、坦克壕沟内减速敌方地面载具（空军不受影响）；伪装网注册到 `FortificationState.camoNets`，`isConcealed(team,x,z)` 让隐蔽中的玩家单位被敌方自动索敌的有效射程减半；建筑/医疗兵/通用直升机/弹药卡车的 `def.heal` 提供范围治疗（步兵与载具友军）；`incomeCrystal/incomeEnergy` 建筑与载具（研究所、补给卡车、弹药卡车、挖掘机）持续产出资源；空袭信标完工 2 秒后进入 3.2 秒倒计时，随后在 5 个落点各造成半径 4 m / 90 爆炸伤害（每实体只结算一次、不伤友军）并自毁。
12. **Vision** — `visionSystem(world, vision, dt)`：内部节流 0.2 秒更新 128×128 视野三态。
13. **Animation**（渲染阶段）— `animationSystem` 按视锥更新动画相位。
14. **Audio** — `audioSystem(world, audio)`：事件驱动播放音效。
15. **Cleanup** — `cleanupSystem(ctx)`。
16. **英雄复活** — `updateRespawn(dt)`：15 秒后于己方基地旁重生英雄。
17. **胜负停机** — `gameOver` 时置 `time.paused = true`。

`SimContext`（`systems/SimContext.ts`）是每 tick 传给所有系统的共享依赖包：`world`、`grid`、`astar`、`flow`、`hash`、`paths[]`（按实体 id 缓存的 `PathResult`）、`commands`（命令缓冲）、`fx`（特效接收器，默认 `NOOP_FX`）。命令缓冲为固定容量 256、单条最多 64 个单位的预分配环形结构（typed array），热路径零分配；命令类型包括 Move/Attack/Harvest/Build/Stop/Produce/AttackMove/Patrol/Return/CancelProduction（取消队尾并退款）。`core/Kinds.ts` 集中提供 `isStructureKind/isInfantryKind/isVehicleKind/isResourceKind/isCombatantKind/producerKindFor/canProduce`，替代散落的枚举区间判断（新增实体类型追加在 `EntityKind` 末尾）。

---

## 5. 渲染层

### 5.1 Renderer 总装（`render/Renderer.ts`）

- `THREE.WebGLRenderer`（`antialias:true` 画布 MSAA）、sRGB 输出、ACES 色调映射（曝光 1.15）、PCF 软阴影（阴影图 2048²）。WebGL2 不可用时降级到 WebGL1 兼容模式。
- 光照：半球光 `1.0`（天空冷色/地面暖色）+ 定向太阳 `2.4`；这是经过实机截图校准的白天战场亮度，避免 ACES 把中间调压成黄昏。
- 场景包含：半球光 + 定向光（带阴影）、地形网格、地图外围荒土垫面（`terrain-apron`，避免镜头靠近地图边缘时露出大片天空色）、实例化单位组、**摄影测量道具组**、**真实载具组**、**写实建筑/工事组**、**模型特效组 `FxModelRenderer`**、迷雾平面、粒子、贴花、调试对象。
- `applyQuality(low|medium|high)`：low 关闭阴影与战争迷雾、像素比 1；medium 直接渲染（画布 MSAA，无全屏后处理）；high 走 EffectComposer（4×MSAA 离屏 RT + UnrealBloom + OutputPass）。不再使用会整体发糊的 FXAA。
- 加载期暂停渲染：`Game.setLoading(true)` 让加载遮罩期间的 rAF 渲染直接返回，把 GPU / 主线程让给贴图解码，进入对局后不再有后台流式加载造成的卡顿。
- 绑定 `webglcontextlost/restored` 事件：上下文丢失时暂停仿真并跳过渲染，恢复后重建迷雾/粒子/后处理资源。
- `loadRealisticModels()` 在首屏遮罩期间并发加载 `CORE_MODEL_KEYS` 全部 75 个模型（3 个基础角色 + 4 个职业变体 + 19 个道具 + 15 辆载具 + 19 个建筑/工事/武器阵地/空袭信标 + 6 把武器 + 9 个 FX），加载完成前保持程序化几何，失败也自动回退；`BACKGROUND_MODEL_KEYS` 为空，`ensureModel()` 作为缺失时的按需补充；`loadStats` 记录 `pbrMs/coreMs/backgroundMs`。`setPropLayout()` 注入与掩体共用的确定性布局；`setFaction()` 注入玩家阵营识别色。重复调用（重开对局）直接复用已加载模型，不会重复创建渲染器。

### 5.2 实例化单位渲染（`render/InstancedUnitRenderer.ts`）

- 按 `EntityKind` 建立 `THREE.InstancedMesh` 批次（`KIND_LIST` 共 44 类：原有 10 类 + 补充集全部兵种/载具/建筑/工事/空袭信标的回退几何），每批容量 `MAX_UNITS = 500`。500 单位时 draw call ≈ 单位类型数。载具与建筑/工事在对应 GLB 加载成功后隐藏实例化批次（`syncModelVisibility()` 每帧按 `hasModel` 判断），改由 `VehicleRenderer`/`BuildingRenderer` 绘制。
- 资源点配色：`Crystal` 青蓝 `0x6fd3ff`、`EnergyNode` 琥珀 `0xffc44d`（它们不在 `units.json` 中，`colorByKind` 为 0，此前渲染成白色占位多面体）。
- 每帧遍历 4096 个槽位，构建实例矩阵：`prev→curr` alpha 插值 + 动画上下浮动（仅移动单位）+ 建造进度缩放（0.2→1.0）。
- **视锥剔除**：模块级 `Frustum` 按投影视图矩阵构建，逐实例 `intersectsSphere(_probe, 4)` 剔除；**距离 LOD** 体现在按类型切换不同程序化几何精度（CapsuleGeometry 段数差异）。
- **每实例颜色**：队伍色 + 敌方红色调 + 选中绿色高亮 + 低血量红色调。
- **近景骨骼模型**：`AnimatedSoldierRenderer` 对英雄与相机附近最多 24 个步兵使用 GLB 骨骼模型（`SkeletonUtils.clone` 克隆、AnimationMixer 按状态切换 12 段动作：`idle`/`walk`/`run`/`sprint`/`crouch_idle`/`crouch_walk`/`aim`/`shoot`/`reload`/`hit`/`die`/`interact`）；同一实体 id/kind 复用时重建实例，远景仍走 InstancedMesh。
- **手持武器与手雷**：`WEAPON_BY_KIND` 给每个兵种挂对应 GLB（工程兵手枪、步兵/医疗/侦察/英雄步枪、机枪手 `mg`、狙击手 `sniper`、火箭筒兵 `rpg`）；武器包围盒居中后每帧对齐到右手骨骼（位置 = `hand_r`，枪口方向 = `hand_r → middle_01_r`，按各武器原生枪口轴 `WEAPON_MUZZLE` 换算基矩阵）；所有角色在 `spine_03` 挂一枚手雷模型。模型按需 `ensureModel`，到达后自动挂上。
- **近景筛选**：阈值随镜头距离自适应（`clamp(distance×1.6, 40, 90)` 米），候选按到相机距离由近到远排序，最多取 24 个；避免中景拉远时整批步兵退化成队伍色胶囊，同时锁住动画开销。
- **去重叠**：先收集近景 id，再调用 `units.setHidden(ids)` 让这些实体跳过实例化胶囊；否则队伍色胶囊会整个罩住写实士兵（只有步枪/脚部露出的「红胶囊」现象）。`Renderer` 每帧重排：收集 id → 写实例（跳过隐藏）→ 载具/建筑 → 骨骼动画。
- **draw call 控制**：士兵的穿戴件在 Blender 导出前按材质合并为 9 个 `Gear_*` 蒙皮网格，整角色 16 网格 / 18 个 primitive（18 个 PBR 材质）；每名近景士兵约 18 次 draw call，24 个近景约 432 次，而不是 3000+ 次。
- **一次性动作边沿检测**：攻击状态循环 `aim`；`world.combat.timer`/`world.hero.reloadTimer` 上升沿触发 `shoot`/`reload`，用 `LoopOnce + clampWhenFinished` 播放，不会被每帧重置；`hit`/`die` 同样一次性，阵亡后停在最后一帧。
- **掩体姿态**：`isNearCoverPoint(x,z)` 为真时，待机用 `crouch_idle`、移动用 `crouch_walk`，让「贴近掩体」在视觉上成立。
- **载具替换**：`Renderer.loadRealisticModels()` 对每个载具类型检查玩家/敌方模型都存在后调用 `units.setKindVisible(kind,false)` 隐藏方块回退批次；`VehicleRenderer` 渲染 Tank/Ifv/Apc/Howitzer/Mlrs，不再被骨骼步兵渲染器重复绘制。
- **资产回退**：GLB/PBR 资源异步加载失败时保留程序化几何（八面体晶体、二十面体能量、球体投射物、盒体坦克/兵营、柱体主基地/工厂、胶囊单位/英雄），不影响对局启动。

### 5.3 地形、迷雾、粒子、贴花、后处理

- **地形**（`TerrainRenderer.ts`）：由 `Grid.heights` 生成的网格，与寻路共用同一高度图。
- **迷雾**（`FogOfWar.ts`）：128×128 `DataTexture` + 自定义 Shader 叠加层；红通道存三态 **0=未探索、0.5=已探索、1=当前可见**；仅在 `VisionState.version` 变化时上传纹理（每 0.2 秒），非每帧。每个雾格对应 2 m 世界距离，片元着色器翻转 V 并做 5 抽头羽化，消除网格锯齿；未探索区为深蓝半透明（alpha 0.78）而非纯黑、已探索区 alpha 0.39，既能区分三态又不会把战场盖成一片黑；小地图复用同一雾层（离屏 `ImageData` 缓存，避免每帧上万次 `fillRect`）。
- **粒子**（`ParticleSystem.ts`）：2000 粒子环形缓冲 + `THREE.Points` 单批绘制，支持命中/爆炸/死亡/曳光，重力模拟；`PointsMaterial` 使用 64² 径向渐变 `DataTexture` 圆形贴图（否则每个粒子是硬边方块，越肩近景下是橙色大方块）；实现 `FxSink` 接口供战斗系统回调，并旁路通知 `ModelFxRenderer`。
- **模型化特效**（`FxModelRenderer.ts`）：把 9 个 FX GLB（`fx/*` 6 个体块型 + `fx_support/*` 3 个 HD 卡片型）池化克隆（单键上限 10、全局上限 72），播放「放大 + 上升 + 旋转 + 透明淡出」。爆炸尺寸按半径钳制；`setViewer()` 注入相机位置与视角模式：越肩/距爆点 <24 m 时只保留火球/烟团/碎屑（否则 3–5 m 的烟幕卡片会贴脸遮住整个画面），远距离（RTS 视角/远处战斗）才叠加 `explosion_hd` / `shockwave_ring` / `smoke_screen`。
- **贴花**（`DecalPool.ts`）与**调试绘制**（`DebugDraw.ts`，F3 切换）：对象池化。
- **后处理**（`EffectComposer.ts`）：仅 `high` 画质创建 EffectComposer（`RenderPass + UnrealBloomPass(0.45,0.4,0.85) + OutputPass`，两个离屏 RT 各 4×MSAA）；medium/low 直接 `renderer.render(scene, activeCamera)`。`setCamera()` 同时更新直接渲染相机与 `RenderPass.camera`（第三轮修复：中画质下英雄模式相机不生效）。
- **PBR 通道**：地面 albedo 用 sRGB，法线/粗糙度/AO 保持线性（`NoColorSpace`），否则法线会被 sRGB 解码扭曲、整片地形偏暗；`PbrMaterials` 给地面贴图设 `anisotropy=8`，`ModelLoader.sharpenTextures` 给模型贴图设 `anisotropy=4`。

### 5.4 相机（`render/CameraRig.ts`）

- RTS 俯视透视相机（FOV 50，俯角 45°–80°，`distance ∈ [20,140]`，默认 52 m）与英雄越肩相机（FOV 70，位于英雄后上方 5 m / 2.5 m）双模式。
- `setHeroMode()` 启动 0.35 秒 smoothstep 平滑过渡（位置与注视目标同时插值）；`pan()`（方向键）、`zoom()`（滚轮）、`rotate()`（中键拖拽）、`setPitch()`（`[`/`]`）、`focusOn()`（空格回基地）。

### 5.5 摄影测量道具与确定性布局（`render/PropLayout.ts`、`PropRenderer.ts`）

- `buildPropLayout(map, decorCount)` 用固定种子 LCG 生成道具摆放，**同一地图每次构建结果完全一致**（单测锁定）；返回 `{ props, covers }`。
- 掩体组不再把单个模型放大成巨墙：每个障碍用 2–4 件 2–4 米的真实比例道具沿边缘成组摆放，`covers` 与 `map.obstacles` 一一对应。
- `Game` 在开局/重开时调用 `registerStaticCover(layout.covers)` 注册到 `CoverSystem`，使「看得见的掩体」真的提供掩体判定。
- `PropRenderer` 用 `cloneModel()` 克隆 12 个 Poly Haven GLB，按单件 `diameter` 缩放并贴地；模型未加载时用程序化几何占位。
- 布局只读、无随机副作用，渲染与仿真共享同一份 `PropLayout`，避免「视觉掩体」和「逻辑掩体」错位。

### 5.6 真实载具（`render/VehicleRenderer.ts`）

- `VEHICLE_MODEL_BY_KIND`（14 类）：Tank → 玩家 `t64.glb` / 敌方 `bmpt.glb`；HeavyTank → `mbt_leopard.glb`；Ifv → `ifv_bradley.glb`；Apc → `apc_stryker.glb`；Howitzer → `howitzer_d30.glb`；Mlrs → `mlrs_himars.glb`；Spaag → `spaag_gepard.glb`；LaserAa → `laser_aa.glb`；Pantsir → `spaag_pantsir.glb`；SupplyTruck → `supply_truck.glb`；AmmoTruck → `ammo_truck.glb`；Excavator → `excavator.glb`；AttackHeli → `attack_heli.glb`；UtilityHeli → `utility_heli.glb`（`unit.team` 判定）。
- 每个实体一个 `THREE.Group`，首次创建时计算包围盒：长轴不在 Z 时旋转 90°，再按各模型真实外廓（`MODEL_WIDTH`）统一缩放，并按包围盒最低点补偿贴地，避免履带/车轮/旋翼埋进地形；模型缺失时 `ensureModel()` 按需加载并继续用实例化回退几何。
- 直升机等空中单位由 `MovementSystem` 的空军分支按直线飞行（跳过 A*/流场/分离力/掩体），`py = grid.heightAt + Config.AIR_ALTITUDE(9)` 悬停在地形上方；`VehicleRenderer` 按实体 `py` 定位，因此直升机不会贴地。
- 每帧从 `TransformStore` 读取 `prev→curr` alpha 插值位置，`yaw` 加上模型自身旋转偏移；不重复计算包围盒。
- 实体死亡或 id 复用后移除旧 Group；`dispose()` 在渲染器销毁时清理。
- 模型许可为非商业（Defilade 社区 MOD），详见 `assets/models/vehicles/README.md`。

### 5.7 写实建筑（`render/BuildingRenderer.ts`）

- `BUILDING_MODEL_BY_KIND` 共 19 种实体：HQ / 兵营 / 工厂 / 前哨基地 / 野战哨所 / 研究所 / 直升机坪 / 医疗帐篷（`buildings/*.glb`）、8 件工事（`fortifications/*.glb`）、迫击炮阵地 `weapon_mortar`（`weapons/mortar.glb`）、反坦克导弹阵地 `weapon_atgm`（`weapons/atgm_launcher.glb`）、空袭信标 `airstrike_beacon`（`fx_support/airstrike_beacon.glb`）。
- `ModelLoader` 以 `building:*` 键加载（工事、武器阵地、信标同样归入 `buildings` 映射）；`BuildingRenderer` 首次见到实体时克隆模板，按包围盒缩放到 `size.x * 缩放系数`（原有三栋 1.7 倍放大，补充集建筑/工事为真实米制 1:1），并按 `min.y` 补偿贴地，避免基座陷入地形；模型未就绪时调用 `ensureModel()` 并保留实例化回退。
- `M_TeamAccent` 材质逐栋克隆后按队伍染色（`setFaction()`：联盟 = 玩家蓝/敌方红，部落 = 玩家红/敌方蓝），低血量转橙色并提高自发光；选中时地面显示绿色环。
- 建造中按 `construction.progress/buildTime` 把整体从 20% 缩放到 100%，完成后恢复 1；未完成时隐藏选中环。
- 模型缺失时保留原实例化方块几何作为回退（逐类型判断，不整体回退）。

### 5.8 资产加载与独立检视器

- `ModelLoader.ts` 共 75 个 GLB：`soldier/worker/hero`、`class:{medic,recon,gunner,sniper}`、`prop:*`（19）、`vehicle:*`（15）、`building:*`（8 建筑 + 8 工事 + 空袭信标 + `weapon_mortar` + `weapon_atgm` = 19）、`weapon:*`（6）、`fx:*`（9，其中 `smoke_screen/shockwave_ring/explosion_hd` 位于 `fx_support/`）。`CORE_MODEL_KEYS` 包含全部 75 个键，8 路并发在首屏加载；`cloneModel()` 用 `SkeletonUtils.clone` 保留骨骼，静态道具/建筑直接克隆。`modelForKind()` 为步兵职业选择对应模型（缺失时回退 `soldier`）。
- 运行时 GLB 贴图优化：`tools/optimize_runtime_glbs.py` 把 `src/renderer/assets/models` 下的内嵌贴图重编码（不透明 PNG→JPEG q90、带 alpha 的 PNG 保留并限长边 512），只重写 GLB 的图片 bufferView，几何/UV/材质/动画 buffer 逐字节保留；66 个文件处理后内嵌贴图体积 151.19 MB → 26.33 MB，`models/` 目录 324 MB → 201 MB；原文件备份在 `build-temp/glb-backup-pre-opt/`（210 MB）。并行应用只读的 `weapons/{rifle,sniper,pistol}.glb` 在脚本中显式跳过。
- `AnimatedSoldierRenderer` 对 `isInfantryKind()`（工程兵/步兵/英雄/4 职业/火箭筒兵）生效，载具不再用士兵模型顶替。
- `tools/playcanvas-viewer/` 是独立的 PlayCanvas 2.24.4 检视器：本地引擎副本、GLB 目录、拖拽、动作选择、线框/旋转/轨道相机；不进入游戏运行时。启动 `node tools/playcanvas-viewer/serve.mjs` 后访问 4174 端口。
- 资产来源/面数/许可见 `src/renderer/assets/models/MANIFEST.md` 与 `docs/ASSET_LICENSES.md`。

---

## 6. 确定性 RNG、事件总线与数据驱动

### 6.1 确定性 RNG（`core/Rng.ts`）

- **xorshift128**，种子经 splitmix32 扩展为 4 个非零状态字（`x,y,z,w`）。
- 提供 `nextUint()`、`next()`∈[0,1)、`range()`、`int()`、`chance()`；**禁止在仿真中使用 `Math.random()`**（粒子系统使用独立固定种子 42 的 Rng）。
- `getState()/setState()` 导出/恢复全部状态字，随存档保存，保证读档后随机序列一致。

### 6.2 事件总线（`core/EventBus.ts`）

- 强类型 `emit/on/off/clear`，`GameEventMap` 在 `core/Types.ts` 定义（如 `unit:damaged`、`unit:died`、`game:over`、`resource:changed`、`mode:changed`、`hero:respawn`、`build:placed`、`toast`）。
- 监听器数组预分配，`off()` 用“末尾元素填充 + pop”原地删除，零临时分配。
- 用途：UI toast、音频触发、胜负界面切换、资源条更新。

### 6.3 数据驱动（`data/`）

- `units.json`、`buildings.json`（含补充集建筑与 7 种工事）、`weapons.json`、`factions.json`、`maps/arena01.json`、`maps/arena02.json` 定义单位/建筑/武器/阵营/地图数值。
- `DataLoader.loadData(world, mapId = 'arena01')` 用 **zod** schema 校验后写入 `World` 的定义表，按 `MAPS` 注册表选择地图并按 `map.seed` 播种 `world.rng`；`MAP_IDS` 供主菜单地图下拉使用。
- `setupInitialEntities()` 生成双方主基地、双方英雄、各 5 名工人及所有资源节点。
- 伤害矩阵 `systems/Damage.ts` 当前为代码常量表（攻击类型 None/Kinetic/Explosive/Energy × 护甲类型 None/Light/Heavy/Structure/EnergyShield），注释标明后续可迁移到 JSON。

---

## 7. 导航子系统（`nav/`）

| 模块 | 机制 |
| --- | --- |
| `Grid` | 256×256 网格、格宽 1、世界范围 [-128,128]；`heights` 高度图（正弦叠加 + 可播种噪声）、`blocked` 静态圆形障碍、`dynamic` 运行时动态阻挡（混凝土墙，`setDynamicCircle()/clearDynamic()`）、`slope` 坡度缓存；`isBlocked()` 同时检查静态与动态阻挡，`canBuild()` 校验坡度与占用。 |
| `AStar` | 八方向 + octile 可采纳启发式 + 禁止穿角 + 坡度惩罚；预分配 `g/f/came/closed/stamp/open`；`generation` 戳避免每次清零；上限 20000 次迭代；回溯后做**视线平滑**（`lineClear` 采样拉直路径）；返回可复用 `PathResult`（`xs/zs/length`，容量 256）。 |
| `FlowField` | 对同一目标做一次 BFS/Dijkstra 生成 `distance`/`direction` 场，供大部队共享；目标不变时复用缓存；`directionAt(x,z)` 查询弧度方向，不可达返回 NaN。 |
| `SpatialHash` | 均匀网格（格宽 4）+ 链表数组（`head`/`next` typed array），`forEachNear()` 热路径零分配回调遍历，用于索敌、分离力、建造/采集邻近查询。 |
| `Formation` | `Line`/`Grid`/`Wedge` 三种队形槽位，按中心、朝向 yaw 与间距旋转到世界坐标（AI 总攻使用）。 |
| `NavAgent` | `separation()` 基于 SpatialHash 的分离力（局部避障），供 MovementSystem 调用。 |

**避障现状**：`MovementSystem` 使用「路径跟随 + 分离力 + 卡住 2 秒重寻路」的简化方案，**不是完整 RVO/动态避让**。

---

## 8. AI（`ai/`）

`EnemyAIController` 按 `reactionDelay` 节流（easy/normal/hard 由 `economyMultiplier` 与 `reactionDelay` 区分）：

- 定期按经济倍率补贴资源；空闲工人下发采集命令；战斗单位加入 `Squad`。
- 分阶段：`Opening → Expansion → Harass → Assault`（有兵营 / 部队 ≥4 / 部队 ≥6 时推进）。
- `BUILD_ORDER` 定义工人×5、兵营、步兵×4、医疗兵×1、战车工厂、坦克×2、步兵×6、机枪手×2、步兵战车×1、坦克×4 的建造序列；`producerKindFor()` 决定各兵种的生产建筑。
- `Squad.assignFormation()` 分配队形；总攻阶段对玩家主基地下发 Attack 命令；`UtilityScoring.retreatScore()` 触发撤退。
- AI 仅通过写 `CommandBuffer` 影响世界，与玩家输入走同一条命令管线。

---

## 9. 存档快照序列化（`save/`）

- `SnapshotSerializer.serialize(world, simTime, tick)` 生成 `GameSnapshot`（`version:1`）：版本、`seed`（RNG 四字状态）、`simTime`、`tick`、`mapId`、双方 HQ id、双方资源数组，以及每个存活实体的紧凑数组字段（`t/u/h/c/r/hrv/con/p/v/hero`）。其中 `p` 保存生产队列（长度/计时/集结点/8 个队列项），`hero` 保存护盾、弹药、换弹与 Q/E 冷却。
- `deserialize()`：`world.clear()` → 恢复 RNG/资源/HQ → `createEntityWithId(e.id)` 按**原始 id** 还原（保持 target/HQ 引用有效）→ 逐字段写回 SoA，并把 `prevX/Y/Z` 置为当前位置（避免读档后插值跳变）。
- `SaveManager` 优先调用 preload 白名单 API（`saveGame/loadGame/listSaves/deleteSave`）；无 Electron 环境回退 `localStorage`（键前缀 `rts-save-`）。
- `Game.save()/load()` 由暂停菜单调用；读档后清空路径/命令/建造模式/复活队列，重置选择与编队、重建导航网格（清除旧动态阻挡）、重置工事状态与流场、重建掩体点，并 `vision.version++` 强制迷雾重绘。

---

## 10. 数据流图

```mermaid
flowchart TD
    subgraph 输入层
        A[键鼠事件<br/>InputManager] --> B[SelectionController<br/>选择/编队]
        A --> C[CommandController<br/>右键智能命令/相机]
        A --> D[HeroController<br/>行动模式]
        E[EnemyAIController] --> F[(CommandBuffer<br/>容量256)]
        B --> F
        C --> F
        D -->|直接改组件| W
    end

    F -->|commandSystem 消费| S[固定步长 tick<br/>GameLoop + Time]

    subgraph 系统链（固定顺序）
        S --> G1[Command]
        G1 --> G2[AI → Command 再执行]
        G2 --> G3[Navigation]
        G3 --> G4[Movement]
        G4 --> G5[Combat]
        G5 --> G6[Health]
        G6 --> G7[Production]
        G7 --> G8[Harvest]
        G8 --> G9[Construction]
        G9 --> G10[Vision]
        G10 --> G11[Audio]
        G11 --> G12[Cleanup]
    end

    G1 & G2 & G3 & G4 & G5 & G6 & G7 & G8 & G9 --> W[(World<br/>ECS SoA 组件表)]
    G5 -.FX 事件.-> EV[EventBus]
    G6 -.胜负/提示.-> E2[EventBus]
    S -->|每 tick 重建| HASH[SpatialHash]
    HASH -.邻近查询.-> G3
    HASH --> G4
    G5 --> G4

    W -->|alpha 插值读取| R[Renderer]
    W -->|VisionState| R
    R --> R1[InstancedMesh 合批<br/>视锥剔除 + LOD]
    R --> R2[地形 / 迷雾三态 / 粒子 / 后期]
    R1 --> IMG[WebGL2 画面]
    G5 -.FxSink.-> R

    W -->|pushUi 每 0.1s| UI[React HUD<br/>Game.onUi]
    E2 --> UI
    UI -->|菜单/命令卡/小地图| F
    UI -->|Minimap 右键| F
```

文字版主链：**键鼠/AI → CommandBuffer → commandSystem → 组件（SoA）→ 各系统 → World 组件表 → Renderer（alpha 插值）→ Canvas + React UI**；UI 与 AI 的意图又回流到 `CommandBuffer`，形成闭环。

---

## 11. 关键数值（Config.ts）

| 常量 | 值 | 说明 |
| --- | --- | --- |
| `TICK_RATE` / `FIXED_DT` | 30 / 1/30 | 仿真频率与步长 |
| `MAX_CATCHUP_TICKS` | 5 | 单帧最大追帧数 |
| `MAX_ENTITIES` / `MAX_UNITS` | 4096 / 500 | ECS 容量 / 单位渲染目标 |
| `GRID_SIZE` / `CELL_SIZE` / `MAP_EXTENT` | 256 / 1 / 128 | 导航网格与世界范围 |
| `FOG_GRID` / `FOG_UPDATE_INTERVAL` | 128 / 0.2s | 迷雾分辨率（2m/格）与更新间隔 |
| `HERO_RESPAWN` / `SUPPLY_CAP` | 15 / 200 | 英雄复活秒数 / 人口上限 |
| `AIR_ALTITUDE` | 9 | 直升机相对地形高度的悬停高度（米） |
| `SPATIAL_CELL` | 4 | 空间哈希格宽 |

---

## 12. 数据流与线程模型说明

- 仿真与渲染都在渲染进程的同一个 JS 线程；仿真由 rAF 内的累积器按固定步长推进，渲染每帧执行，二者通过 `alpha` 插值衔接。
- UI 状态由 `Game.pushUi()` 每 0.1 秒推送一次 `UiSnapshot` 给 React（FPS 用 0.5 秒窗口统计），React 不直接读写 ECS。
- Electron 主进程不参与仿真，仅提供窗口/IPC 存档与设置；渲染进程通过 `window.api` 白名单 API 访问文件系统，无法触碰任意路径。

---

## 13. Electron 安全边界、设置与日志

- **窗口**：1600×900，最小 1280×720，`show:false` + `ready-to-show` 显示；`nodeIntegration:false`、`contextIsolation:true`、`sandbox:true`、`webSecurity:true`；单实例锁，第二实例聚焦已有窗口；自定义菜单与 F11 全屏（菜单 accelerator + `before-input-event` 兜底）。
- **preload 白名单**（`src/preload/index.ts`）：`saveGame/loadGame/listSaves/deleteSave/getSettings/setSettings/quit/getVersion/openLogs/log`。存档名必须匹配 `^[A-Za-z0-9_-]{1,64}$`，存档 JSON ≤20 MB，设置对象 ≤64 KB，日志 ≤8192 字符；不暴露 `ipcRenderer` 或任意文件路径。
- **主进程二次校验**：存档名正则、设置字段白名单（`quality`/`language`/`difficulty`/`volume`/`faction`/`mapId`）与音量裁剪、日志去控制字符并限长。存档写入 `userData/saves/*.json`，设置写入 `userData/settings.json`（`before-quit` 再落盘），日志追加到 `userData/logs/renderer.log`。
- **导航防护**：`will-navigate` 阻止外部跳转（开发模式仅允许本地 dev server），`setWindowOpenHandler` 拒绝新窗口。
- **测试隔离**：E2E 通过 `RTS_USER_DATA` 把 `userData` 指向 `test-results/electron-user-data`，避免污染真实用户存档与设置。
