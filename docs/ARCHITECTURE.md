# RTS Shooter 架构文档

> 本文档描述 **RTS Shooter**（`rts-shooter` v1.0.0）的实际实现架构，对应源码位于 `src/renderer/game/`（渲染进程）、`src/main/`（Electron 主进程）与 `src/preload/`（安全桥接层）。所有描述均以已实现代码为准。

---

## 1. 总览

RTS Shooter 是一个运行在 Electron 中的 3D 即时战略 + 英雄射击混合游戏。技术栈为 **TypeScript + Three.js（WebGL2）+ React 18 + Electron 31 + Vite 5 / electron-vite 2 + zod + Vitest + Playwright**。

整体分层：

| 层 | 主要目录 | 职责 |
| --- | --- | --- |
| 主进程 | `src/main/index.ts` | BrowserWindow、菜单、单实例锁、F11 全屏、IPC 存档/设置、安全策略 |
| 预加载层 | `src/preload/index.ts` | `contextBridge` 暴露白名单 API，参数与路径校验 |
| 渲染进程 — 仿真核心 | `src/renderer/game/core/` | ECS、World、固定步长主循环、时钟、RNG、事件总线、对象池、Game 总控 |
| 渲染进程 — 系统 | `src/renderer/game/systems/` | 命令、导航、移动、战斗、生命、生产、采集、建造、视野、音频、清理、动画 |
| 渲染进程 — 导航 | `src/renderer/game/nav/` | Grid、A*、FlowField、SpatialHash、Formation、NavAgent |
| 渲染进程 — 渲染 | `src/renderer/game/render/` | Renderer、InstancedMesh 合批、地形、迷雾、粒子、贴花、后处理、相机、调试绘制 |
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

`World` 聚合全部 Store、`EventBus`、`Rng(seed=12345)`、数据定义（`unitDefs`/`buildingDefs`/`weaponDefs`）、双方资源（初始晶体 500、能量 200、人口上限 200）、双方主基地 id、`gameOver`/`winner`。

- `spawnEntity(world, opt)` 按 JSON 定义（`UnitDef`/`BuildingDef`）一次性初始化全部组件；英雄额外初始化护盾/弹药。
- `spawnResource()` 生成中立资源节点（晶体/能量）。
- `destroyEntity(id)` 先清理所有组件槽位再交还 id。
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

1. **Input** — `handleInputTick(dt)`：处理 Tab 模式切换、F3 调试、ESC 暂停、英雄控制（`HeroController`）或非英雄模式下的选择（`SelectionController`）与命令卡输入（`CommandController`）。
2. **Command** — `commandSystem(ctx)`：消费玩家命令缓冲。
3. **AI** — `aiUpdate.update(ctx, dt)`：敌方 AI 写入命令缓冲；因其在 Command 之后写入，**同 tick 再执行一次 `commandSystem(ctx)`**，确保 AI 命令当帧生效。
4. **重建空间哈希** — `rebuildHash()`：清空并按所有存活实体当前位置插入 `SpatialHash`。
5. **Navigation** — `navigationSystem(ctx)`：卡住 2 秒或路径失效的单位重新 A* 寻路。
6. **Movement** — `movementSystem(ctx)`：路径跟随、分离力、地形贴合、边界裁剪、卡住检测。
7. **Combat** — `combatSystem(ctx)`：投射物推进与命中、自动索敌、开火、溅射/减速、伤害矩阵。
8. **Health** — `healthSystem(ctx)`：死亡处理、护盾恢复、胜负判定（主基地被毁 / 英雄全灭）。
9. **Production** — `productionSystem(ctx)`：队列出兵、资源扣除、人口检查、集结点。
10. **Harvest** — `harvestSystem(ctx)`：工人往返资源点与基地、携带量、储量枯竭与结算。
11. **Construction** — `constructionSystem(ctx)`：工人推进建造进度，完成后恢复建筑满血。
12. **Vision** — `visionSystem(world, vision, dt)`：内部节流 0.2 秒更新 64×64 视野三态。
13. **Animation**（渲染阶段）— `animationSystem` 按视锥更新动画相位。
14. **Audio** — `audioSystem(world, audio)`：事件驱动播放音效。
15. **Cleanup** — `cleanupSystem(ctx)`。
16. **英雄复活** — `updateRespawn(dt)`：15 秒后于己方基地旁重生英雄。
17. **胜负停机** — `gameOver` 时置 `time.paused = true`。

`SimContext`（`systems/SimContext.ts`）是每 tick 传给所有系统的共享依赖包：`world`、`grid`、`astar`、`flow`、`hash`、`paths[]`（按实体 id 缓存的 `PathResult`）、`commands`（命令缓冲）、`fx`（特效接收器，默认 `NOOP_FX`）。命令缓冲为固定容量 256、单条最多 64 个单位的预分配环形结构（typed array），热路径零分配；命令类型包括 Move/Attack/Harvest/Build/Stop/Produce/AttackMove/Patrol/Return。

---

## 5. 渲染层

### 5.1 Renderer 总装（`render/Renderer.ts`）

- `THREE.WebGLRenderer`（`antialias:false`，用 FXAA 代替）、sRGB 输出、ACES 色调映射、PCF 软阴影（阴影图 2048²）。WebGL2 不可用时降级到 WebGL1 兼容模式。
- 场景包含：半球光 + 定向光（带阴影）、地形网格、实例化单位组、迷雾平面、粒子、贴花、调试对象。
- `applyQuality(low|medium|high)`：low 关闭阴影与迷雾、像素比 1、关闭后处理；medium 开 FXAA；high 额外开 UnrealBloom。
- 绑定 `webglcontextlost/restored` 事件，上下文丢失时停止渲染（仿真由上层暂停）。

### 5.2 实例化单位渲染（`render/InstancedUnitRenderer.ts`）

- 按 `EntityKind` 建立 `THREE.InstancedMesh` 批次（工人/士兵/坦克/英雄/主基地/兵营/工厂/晶体/能量节点/投射物，共 10 类），每批容量 `MAX_UNITS = 500`。500 单位时 draw call ≈ 单位类型数（< 12）。
- 每帧遍历 4096 个槽位，构建实例矩阵：`prev→curr` alpha 插值 + 动画上下浮动（仅移动单位）+ 建造进度缩放（0.2→1.0）。
- **视锥剔除**：模块级 `Frustum` 按投影视图矩阵构建，逐实例 `intersectsSphere(_probe, 4)` 剔除；**距离 LOD** 体现在按类型切换不同程序化几何精度（CapsuleGeometry 段数差异）。
- **每实例颜色**：队伍色 + 敌方红色调 + 选中绿色高亮 + 低血量红色调。
- 几何体为程序化生成（无美术资源）：八面体（晶体）、二十面体（能量）、球体（投射物）、盒体（坦克/兵营）、柱体（主基地/工厂）、胶囊（单位/英雄）。

### 5.3 地形、迷雾、粒子、贴花、后处理

- **地形**（`TerrainRenderer.ts`）：由 `Grid.heights` 生成的网格，与寻路共用同一高度图。
- **迷雾**（`FogOfWar.ts`）：64×64 `DataTexture` + 自定义 Shader 叠加层；红通道存三态 **0=未探索（全黑）、0.5=已探索（半暗）、1=当前可见（透明）**；仅在 `VisionState.version` 变化时上传纹理（每 0.2 秒），非每帧。
- **粒子**（`ParticleSystem.ts`）：2000 粒子环形缓冲 + `THREE.Points` 单批绘制，支持命中/爆炸/死亡/曳光，重力模拟；实现 `FxSink` 接口供战斗系统回调。
- **贴花**（`DecalPool.ts`）与**调试绘制**（`DebugDraw.ts`，F3 切换）：对象池化。
- **后处理**（`EffectComposer.ts`）：RenderPass + 可选 UnrealBloom + FXAA；切换相机时同步 `RenderPass.camera`。

### 5.4 相机（`render/CameraRig.ts`）

- RTS 俯视透视相机（FOV 50，俯角 45°–80°，`distance ∈ [20,140]`）与英雄越肩相机（FOV 70）双模式。
- `setHeroMode()` 启动 0.35 秒 smoothstep 平滑过渡；`pan()`（WASD）、`zoom()`（滚轮）、`rotate()`（中键拖拽）、`setPitch()`（`[`/`]`）、`focusOn()`（空格回基地）。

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

- `units.json`、`buildings.json`、`weapons.json`、`factions.json`、`maps/arena01.json` 定义单位/建筑/武器/阵营/地图数值。
- `DataLoader.loadData()` 用 **zod** schema 校验后写入 `World` 的定义表，并按 `map.seed` 播种 `world.rng`。
- `setupInitialEntities()` 生成双方主基地、双方英雄、各 5 名工人及所有资源节点。
- 伤害矩阵 `systems/Damage.ts` 当前为代码常量表（攻击类型 None/Kinetic/Explosive/Energy × 护甲类型 None/Light/Heavy/Structure/EnergyShield），注释标明后续可迁移到 JSON。

---

## 7. 导航子系统（`nav/`）

| 模块 | 机制 |
| --- | --- |
| `Grid` | 256×256 网格、格宽 1、世界范围 [-128,128]；`heights` 高度图（正弦叠加 + 可播种噪声）、`blocked` 静态圆形障碍、`slope` 坡度缓存；`canBuild()` 校验坡度与占用。 |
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
- `BUILD_ORDER` 定义工人×5、兵营、步兵×4、战车工厂、坦克×2、步兵×6、坦克×4 的建造序列。
- `Squad.assignFormation()` 分配队形；总攻阶段对玩家主基地下发 Attack 命令；`UtilityScoring.retreatScore()` 触发撤退。
- AI 仅通过写 `CommandBuffer` 影响世界，与玩家输入走同一条命令管线。

---

## 9. 存档快照序列化（`save/`）

- `SnapshotSerializer.serialize(world, simTime, tick)` 生成 `GameSnapshot`（`version:1`）：版本、`seed`（RNG 四字状态）、`simTime`、`tick`、`mapId`、双方 HQ id、双方资源数组，以及每个存活实体的紧凑数组字段（`t/u/h/c/r/hrv/con/v/hero`）。
- `deserialize()`：`world.clear()` → 恢复 RNG/资源/HQ → `createEntityWithId(e.id)` 按**原始 id** 还原（保持 target/HQ 引用有效）→ 逐字段写回 SoA，并把 `prevX/Y/Z` 置为当前位置（避免读档后插值跳变）。
- `SaveManager` 优先调用 preload 白名单 API（`saveGame/loadGame/listSaves/deleteSave`）；无 Electron 环境回退 `localStorage`（键前缀 `rts-save-`）。
- `Game.save()/load()` 由暂停菜单调用；读档后 `vision.version++` 强制迷雾重绘。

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
| `FOG_GRID` / `FOG_UPDATE_INTERVAL` | 64 / 0.2s | 迷雾分辨率与更新间隔 |
| `HERD_RESPAWN` / `SUPPLY_CAP` | 15 / 200 | 英雄复活秒数 / 人口上限 |
| `SPATIAL_CELL` | 4 | 空间哈希格宽 |

---

## 12. 数据流与线程模型说明

- 仿真与渲染都在渲染进程的同一个 JS 线程；仿真由 rAF 内的累积器按固定步长推进，渲染每帧执行，二者通过 `alpha` 插值衔接。
- UI 状态由 `Game.pushUi()` 每 0.1 秒推送一次 `UiSnapshot` 给 React（FPS 用 0.5 秒窗口统计），React 不直接读写 ECS。
- Electron 主进程不参与仿真，仅提供窗口/IPC 存档与设置；渲染进程通过 `window.api` 白名单 API 访问文件系统，无法触碰任意路径。
