# RTS Shooter（3D 即时战略 + 英雄射击）

一个用 **TypeScript + Three.js + Electron** 实现的 3D RTS + 英雄射击混合游戏。玩家既能以经典 RTS 视角框选部队、建造基地、采集资源、指挥作战，也能按 `Tab` 切换到英雄越肩视角，亲自瞄准射击、释放技能。项目为纯程序化实现：**无外部美术与音频资源**，单位/地形均为几何体，音效由代码合成。

---

## 快速开始

```powershell
# 进入项目目录
cd rts-game

# 安装依赖（pnpm 10 可能需要先允许构建脚本）
pnpm install
pnpm approve-builds       # 勾选 electron / esbuild 后确认，然后重新 pnpm install

# 开发模式（Electron 窗口 + 热更新）
pnpm dev

# 类型检查 + 构建三入口到 out/
pnpm build

# Windows x64 打包（产出 NSIS 安装包 + portable exe 到 dist/）
pnpm build:win
# 已验证产物：dist/RTS Shooter Setup 1.0.0.exe、dist/RTS-Shooter-Portable.exe、
#              dist/win-unpacked/RTS Shooter.exe

# 测试 / 代码检查
pnpm test
pnpm lint
```

启动后在菜单选择难度（简单/普通/困难）、画质（低/中/高）并点击「开始游戏」。详见 [BUILD.md](docs/BUILD.md)。

---

## 操作简述

**RTS 视角（默认）**

| 操作 | 按键 |
| --- | --- |
| 左键点选 / 拖拽框选 | 选择单位（Shift 追加、Ctrl 减选、双击选同类） |
| 右键 | 智能命令（移动 / 攻击 / 采集 / 建造落点） |
| WASD / 滚轮 / 中键拖拽 | 平移 / 缩放 / 旋转相机；`[` `]` 调俯角 |
| 空格 | 相机回主基地 |
| Ctrl+1..9 / 1..9 | 设置 / 呼出编队 |
| S / A | 停止 / 攻击移动 |
| ESC | 暂停菜单（建造模式下先取消建造） |

**英雄行动模式（Tab 切换）**

| 操作 | 按键 |
| --- | --- |
| WASD / Shift | 移动（相对相机）/ 冲刺 |
| 鼠标 / 左键 | 瞄准 / 射击 |
| R / Q / E / F | 换弹 / 技能 Q / 技能 E / 交互（预留） |

**全局**：F3 调试面板、F11 全屏、ESC 暂停。完整按键表见 [CONTROLS.md](docs/CONTROLS.md)。

---

## 已实现功能清单

- **RTS 建造、采集、生产、框选与指挥**：左键点选/框选/Shift 追加/Ctrl 减选/双击同类、Ctrl+1..9 编队；右键智能命令（移动/攻击/采集/建造落点）；命令卡建造兵营与工厂、生产工人/士兵/坦克；工人往返资源点采集晶体与能量、储量枯竭自动换点、建造进度与完工结算、生产队列/资源扣除/人口上限/集结点。
- **Tab 英雄射击模式**：越肩相机与 0.35 秒平滑过渡、WASD 移动与 Shift 冲刺、鼠标瞄准、左键射击（武器冷却/弹匣/1.8 秒换弹）、Q/E 范围伤害技能与冷却、护盾恢复、英雄阵亡 15 秒后在基地复活。
- **寻路：A\* + 流场**：256×256 导航网格（可播种高度图/静态障碍/坡度）、八方向 A*（禁穿角、坡度惩罚、视线平滑、generation 戳零清零）、FlowField 群体共享距离/方向场、SpatialHash 邻近查询、Line/Grid/Wedge 队形、路径跟随 + 分离力 + 卡住 2 秒重寻路。
- **战争迷雾**：64×64 视野网格，0.2 秒节流更新，三态（未探索/已探索/当前可见），DataTexture + 自定义 Shader 叠加，小地图同步显示迷雾。
- **伤害矩阵**：攻击类型（动能/爆炸/能量）× 护甲类型（无/轻/重/建筑/能量护盾）倍率表；即时命中与投射物、AOE 溅射、减速效果、曳光/命中/爆炸特效。
- **AI 分阶段**：开局建造 → 扩张 → 骚扰 → 总攻；建造序列（工人、兵营、步兵、工厂、坦克）、队伍编组与队形、撤退效用评分、简单动机撤退、三档难度（经济倍率/反应延迟），AI 与玩家共用命令缓冲管线。
- **小地图**：Canvas2D 绘制单位/资源/迷雾/相机框，左键定位相机、右键下达移动命令。
- **存档**：快照序列化（RNG 状态、simTime/tick、资源、原始实体 id 与全部 SoA 组件字段），Electron 白名单 API 读写 `userData/saves/`，非 Electron 回退 localStorage；暂停菜单可存/读 `autosave`。
- **Electron 白名单 API**：contextBridge 暴露存档/设置/版本/退出/日志，参数正则校验与路径白名单；nodeIntegration 关闭、contextIsolation/sandbox/webSecurity 开启，禁止外部导航与新窗口。
- **确定性仿真与性能基建**：固定步长 1/30、最多 5 次追帧、alpha 插值、失焦暂停；4096 容量 SoA ECS + generation 防悬空 + 对象池；xorshift128 可播种 RNG（存档续播一致）；强类型事件总线；zod 校验的 JSON 数据驱动；InstancedMesh 按类型合批（500 单位 ≈ <12 draw call）、视锥剔除、LOD、粒子/贴花池、Bloom + FXAA 后处理、WebGL 上下文丢失恢复。
- **Defilade 风格战术行为**：掩体系统（建筑/车辆四周生成掩体点，低血单位自动寻找掩体）、伤员救援系统（低于 35% 血量倒地、20 秒抢救窗口、队友/医疗兵自动施救，超时阵亡）。
- **写实模型与动画**：Blender 4.5.5 生成的人体比例士兵/工程兵/英雄 GLB（含 47 节点骨骼 + 6 段动画：idle/walk/run/shoot/hit/die）、步枪与沙袋/木箱/弹药箱/反坦克障碍道具 GLB；Three.js AnimationMixer 按单位状态切换动作，近景/英雄模式显示，远景仍用 InstancedMesh 保证性能。资产缺失自动回退程序化几何。
- **真实 PBR 贴图**：28 张 Poly Haven CC0 摄影测量贴图（7 种材质 × 4 通道：diffuse/normal/roughness/AO），异步加载并应用到地形，带加载进度条；来源与许可证见 `assets/textures/pbr/MANIFEST.md`。
- **工具链**：Godot 4.5.1（模型预览/后续引擎选项）、Blender 4.5.5 LTS + blender-mcp（MIT 开源 MCP，`.mcp.json` 已配置）、多源并发下载器（`tools/fast_download.ps1`）。
- **测试与验证**：25 个单元测试通过；TypeScript 类型检查零错误；ESLint 零问题；electron-vite 三入口构建成功；Playwright Electron 冒烟 3 项全部通过（`pnpm e2e`）。

---

## 已知限制

- **未实现联机 / 回放 / 语音**：本项目为单机本地对战，无网络同步、观战回放、语音聊天功能。
- **无完整 RVO 动态避让**：本地 AI 与单位的避障为「路径跟随 + 局部分离力 + 卡住后重寻路」的简化方案，不是完整 RVO/ORCA 动态避让，密集单位拥堵时表现有限。
- **无真人动作捕捉（mocap）**：Defilade 的 99% 动画来自真人 mocap；本项目的 6 段骨骼动画是 Blender 程序化关键帧，动作节奏可辨识但不是真实演员表演，也没有担架拖拽/抛绳救援等复杂交互动画。
- **模型为程序化生成**：士兵/道具由脚本按写实比例与战术装备轮廓生成，非人工雕刻的高精度模型；细节（面部、布料褶皱、装备纹理）有限。若要达到 Defilade 级别需替换为专业美术模型。
- **未实现壕沟 / 铁丝网 / 地雷 / 隧道 / 建筑驻守 / 可破坏战场**：这些是 Defilade 的核心玩法，本项目当前仅实现掩体利用与伤员救援两个行为系统，工事/破坏系统尚未落地。
- **无音频文件**：所有音效由 Web Audio 振荡器程序化合成（`SoundBank`），无外部音频素材，音色较简单。
- **macOS / Linux 打包未验证**：`build:win` 仅针对 Windows x64；其他平台打包脚本与图标配置未提供/未测试。
- **500 单位 60FPS 为设计目标，需实机验证**：写实骨骼动画仅用于近景 ≤24 个单位，远景仍用 InstancedMesh；实际帧率取决于硬件与场景，尚未在目标机器上做完整性能基准测试。
- **Godot 仅作为资产预览/备选引擎**：主工程仍为 Electron + Three.js；Godot 未接入游戏运行时。

---

## 技术栈

- **语言/运行时**：TypeScript 5.6+、Node.js 20+、pnpm 10.33.2
- **桌面壳**：Electron 31、electron-vite 2、electron-builder 24
- **渲染**：Three.js 0.169（WebGL2、InstancedMesh、ShaderMaterial、EffectComposer/FXAA/Bloom）
- **UI**：React 18 + ReactDOM、Vite 5、CSS
- **数据校验**：zod 3
- **测试**：Vitest 2、Playwright 1.48（Electron `_electron`）
- **质量工具**：ESLint 8 + @typescript-eslint、Prettier 3

---

## 目录结构简述

```
rts-game/
├── docs/
│   ├── ARCHITECTURE.md      # 架构：ECS / 主循环 / 系统顺序 / 渲染 / 导航 / 数据流 / 存档
│   ├── CONTROLS.md          # 全部按键表
│   └── BUILD.md             # 开发/构建/打包/测试步骤
├── electron-builder.yml     # Windows 打包配置
├── electron.vite.config.ts  # main / preload / renderer 三入口
├── package.json             # 脚本与依赖（rts-shooter v1.0.0）
├── src/
│   ├── main/index.ts        # Electron 主进程：窗口/菜单/IPC/安全策略
│   ├── preload/index.ts     # contextBridge 白名单 API
│   └── renderer/
│       ├── main.tsx / App.tsx / index.html
│       └── game/
│           ├── core/        # ECS、World、Game、GameLoop、Time、Rng、EventBus、Pool、Config、Types
│           ├── systems/     # Command / Navigation / Movement / Combat / Health / Production /
│           │                # Harvest / Construction / Vision / Audio / Cleanup / Damage / Animation / SimContext
│           ├── nav/         # Grid / AStar / FlowField / SpatialHash / Formation / NavAgent
│           ├── render/      # Renderer / InstancedUnitRenderer / Terrain / FogOfWar / ParticleSystem /
│           │                # DecalPool / EffectComposer / CameraRig / DebugDraw
│           ├── input/       # InputManager / SelectionController / CommandController / HeroController
│           ├── ai/          # EnemyAIController / BuildOrder / Squad / UtilityScoring
│           ├── data/        # JSON（units/buildings/weapons/factions/maps）+ zod DataLoader / DataTypes
│           ├── audio/       # AudioEngine / SoundBank（程序化音效）
│           ├── save/        # SnapshotSerializer / SaveManager
│           ├── ui/          # Hud / Minimap / CommandCard / GameMenu / ResourceBar / ... / i18n / styles.css
│           └── math/        # Vec3 / Mat4 / Quat / AABB / Frustum
└── tests/
    ├── unit/                # 7 个 Vitest 单测文件（21 个用例）
    └── e2e/smoke.spec.ts    # Playwright Electron 冒烟用例
```

---

## 测试与验证结果

本次交付前在 `rts-game` 目录实际执行并确认：

| 验证项 | 结果 |
| --- | --- |
| `pnpm typecheck`（`tsc --noEmit`） | **通过，零类型错误** |
| `pnpm test`（Vitest 单测） | **8 个单测文件、25 个测试全部通过**（含新增掩体/伤员救援系统） |
| `pnpm e2e`（Playwright Electron 冒烟） | **3 个 E2E 测试全部通过**：启动→进入对局→框选并下令（断言单位位移）→Tab 英雄模式。无物理 GPU 环境使用 SwiftShader 软件渲染 |
| `pnpm exec electron-vite build` | **成功**：`out/main/index.js`、`out/preload/index.js`、`out/renderer/`（125 模块，JS 约 1,607 kB + CSS 5.60 kB）三入口均构建完成 |
| 写实资产生成 | **Blender 4.5.5 LTS** 生成 `soldier/worker/hero.glb`（1 skin、6 动画）+ 6 个道具 GLB；**28 张 Poly Haven CC0 PBR 贴图**并发下载完成 |
| 工具链 | **Godot 4.5.1**（`--version` 验证通过）、**blender-mcp**（uv 安装 + 插件 + `.mcp.json`）|
| `pnpm --version` | 10.33.2（与 `packageManager` 字段一致） |

> 环境提示：本工作区通过 pnpm 镜像安装 Electron 二进制（`ELECTRON_MIRROR=https://npmmirror.com/mirrors/electron/`）；受限容器运行 E2E 需 `--no-sandbox` 与 SwiftShader，测试内已自动配置。

---

## 相关文档

- [架构文档](docs/ARCHITECTURE.md)
- [操作说明](docs/CONTROLS.md)
- [构建指南](docs/BUILD.md)
- [Defilade 深度分析与演进路线](docs/DEFILADE_ANALYSIS.md)
