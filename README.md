# RTS Shooter（3D 即时战略 + 英雄射击）

一个用 **TypeScript + Three.js + Electron** 实现的 3D RTS + 英雄射击混合游戏。玩家既能以经典 RTS 视角框选部队、建造基地、采集资源、指挥作战，也能按 `Tab` 切换到英雄越肩视角，亲自瞄准射击、释放技能。近景使用 Blender 生成的写实 GLB 骨骼士兵（12 段动作）与 4 个职业变体（医疗兵/侦察兵/机枪手/狙击手）、Poly Haven CC0 摄影测量道具、Defilade 社区 MOD 与 Defilade 资产补充集的真实载具、写实军用建筑与工事 GLB——**补充集 39 个 GLB 已全部接入玩法**（建筑/工事/载具/支援武器/特效/职业变体），首屏约 2 秒加载全部 75 个运行时模型（已做贴图重编码优化），画布 MSAA 抗锯齿 + 各向异性过滤，地面使用 Poly Haven CC0 PBR 贴图。资产缺失或加载失败时自动回退程序化几何，音效全部由 Web Audio 代码合成。

---

## 下载与运行（v0.1.0 可运行版本）

GitHub Release：[v0.1.0](https://github.com/lmhmuyangren/FTS/releases/tag/v0.1.0)（Windows x64，免安装直接运行）

| Release 附件 | 大小 | 说明 |
|---|---|---|
| `RTS-Shooter-Setup-0.1.0.exe` | 169.75 MB | NSIS 安装包：选择安装目录，创建桌面与开始菜单快捷方式，从「RTS Shooter」启动 |
| `RTS-Shooter-Portable-0.1.0.exe` | 169.56 MB | 便携版：双击直接运行，无需安装 |

SHA-256：
`RTS-Shooter-Setup-0.1.0.exe` = `94de79b66c85291a0fc444c6870a54607734dfe3bf3c166c2ab77dc880ac1582`
`RTS-Shooter-Portable-0.1.0.exe` = `0dcfc446be3f54d79641cfe0c8bf8234f39bf7fff08b6d418ca9ee05d7faf3da`

> 安装包未做代码签名，Windows SmartScreen 可能提示「已保护你的电脑」，点「更多信息 → 仍要运行」即可。
> 打包后的 `app.asar` 内含全部 75 个运行时模型（角色/道具/载具/建筑/工事/武器/特效），首次进入对局在加载遮罩期间约 2 秒全部加载完成。

**仓库内全部模型均为单个模型一个文件**（没有任何「把全部模型打进同一个文件」的合集）：

- 运行时模型（75 个独立 GLB）：`src/renderer/assets/models/`
  - 角色 7：`soldier.glb`、`worker.glb`、`hero.glb`、`medic.glb`、`recon.glb`、`gunner.glb`、`sniper.glb`
  - 道具 19：`props/*.glb`（13 个，含 `supply_crate.glb`）+ `prop_Prop_*.glb`（6 个）
  - 载具 15：`vehicles/*.glb`　建筑 8：`buildings/*.glb`　工事 8：`fortifications/*.glb`
  - 武器 8：`weapons/*.glb`（步枪/狙击枪/手枪/机枪/RPG/手雷 6 个手持武器 + 迫击炮 `mortar.glb`、反坦克导弹 `atgm_launcher.glb` 2 个阵地模型）
  - 特效与信标 10：`fx/*.glb`（6 个体块特效）+ `fx_support/{smoke_screen,shockwave_ring,explosion_hd}.glb`（3 个 HD 特效）+ `fx_support/airstrike_beacon.glb`（空袭信标，建筑类）
- 管线模型（LOD0/LOD1/LOD2 + `-col` 碰撞体 + FBX，同样每个文件一个模型）：`asset-pipeline/models/`（56 个 GLB + 41 个 FBX）
- 建模源文件：`asset-pipeline/blend/`（各资产 `.blend` 源文件）与**建模源总览文件** `AssetShowcase.blend`（148.3 MiB，75 件总览，实时 Blender 窗口打开的就是它）与 `AssetGallery.blend`（169.1 MiB，并行应用图库原文件）——两者超过 GitHub 100 MB 单文件上限，使用 **Git LFS** 入库（见 `.gitattributes`；克隆前安装 Git LFS，`git lfs pull` 拉取）
- 角色管线中间产物：`src/renderer/assets/models/human/`（`soldier_human.blend/.glb`、`soldier_rigged.blend/.glb`、`soldier_equipped.blend`）同样以 Git LFS 入库
- 审阅/实机截图与过程产物：`screenshots/`（263 个文件）、`build-temp/` 下的渲染图 `renders/`、`fxtex/`、贴图优化前原始 GLB 备份 `glb-backup-pre-opt/`（69 个）、Defilade MOD 源模型 `defilade-mods/`（5 个）、`UAL1.blend`、验证脚本（`play-session.mjs`、`verify-defilade-runtime.mjs`、`verify-packaged.mjs`、`measure-load.mjs` 等）与构建日志均已入库
- 未入库（可重建 / 临时 / 第三方下载缓存）：`node_modules/`、`out/`、`dist/`（可运行版本见 Release）、`build-temp/` 下的 `polyhaven/`、`downloads/`、`makehuman_assets/`、`mpfb-resources/`、`blender-temp/`、`blender-tmp/`、`other_app_snapshot/`、`git-sha1-backup/`、`tools/godot_verify/assets/`（`sync_assets.py` 生成的模型副本）、`test-results/` 与 `*.blend1` 自动备份

## 开发工具（dsh/tools）

项目使用的第三方开发工具（`dsh/tools`，约 1.5 GB）随 Release 发布：[dev-tools-2026-12-17](https://github.com/lmhmuyangren/FTS/releases/tag/dev-tools-2026-12-17)

| Release 附件 | 大小 | 说明 |
|---|---|---|
| `blender-4.5.5-windows-x64.zip` | 398.9 MB | Blender 4.5.5 便携版官方压缩包原文件（`dsh/tools` 原始文件） |
| `blender-4.5.5-windows-x64-with-mpfb.zip` | 457.1 MB | 解压后的 Blender 4.5.5 便携版目录（含已安装的 `4.5/extensions/user_default/mpfb` 扩展），解压即用 |
| `godot-4.5.1-stable-win64.zip` | 76.9 MB | Godot 4.5.1 主程序 + 控制台程序（用于 `tools/godot_verify` 导入验证） |
| `blender_mcp_addon.py` | 385 KB | mcp-for-blender（原 blender-mcp）Blender 插件，GPL-3.0-or-later；仓库内副本见 `tools/blender-mcp/blender_mcp_addon.py` |

> 说明：这些是第三方可执行文件/压缩包（单文件最大 457 MB，超出 Git 100 MB 限制且不适合占用 Git LFS 配额），因此以 Release 附件形式备份，不进入 git 对象库。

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
# 已验证产物：dist/RTS-Shooter-Setup-0.1.0.exe、dist/RTS-Shooter-Portable-0.1.0.exe、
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
| 方向键 / 滚轮 / 中键拖拽 | 平移 / 缩放 / 旋转相机；`[` `]` 调俯角 |
| 空格 | 相机回主基地 |
| Ctrl+1..9 / 1..9 | 设置 / 呼出编队 |
| S / A | 停止 / 攻击移动 |
| ESC | 暂停菜单（建造模式下先取消建造） |

**英雄行动模式（Tab 切换）**

| 操作 | 按键 |
| --- | --- |
| WASD / Shift | 移动（相对相机）/ 按住加速 |
| 鼠标移动 | 水平转向瞄准；垂直俯仰（视觉） |
| 左键 / 右键 | 射击 / 能量冲击波（5 秒冷却） |
| R / Q / E / G / F | 换弹 / 范围技能 Q / 范围技能 E / 手雷 G（6 秒冷却） / 冲刺（2 秒冷却） |

**全局**：F3 调试面板、F11 全屏、ESC 暂停。完整按键表见 [CONTROLS.md](docs/CONTROLS.md)。

---

## 已实现功能清单

- **RTS 建造、采集、生产、框选与指挥**：左键点选/框选/Shift 追加/Ctrl 减选/双击同类、Ctrl+1..9 编队；右键智能命令（移动/攻击/采集/建造落点）；命令卡分 6 个页签「指令 / 建筑 / 工事 / 步兵 / 载具 / 空军」——可建造 7 种建筑（兵营、战车工厂、前哨基地、医疗帐篷、野战哨所、研究所、直升机坪）与 11 种工事（铁丝网、地雷、机枪阵地、掩体、混凝土墙、伪装网、坦克壕沟、混凝土掩体、迫击炮阵地、反坦克导弹阵地、空袭信标），训练 7 种步兵（工程兵、步兵、医疗兵、侦察兵、机枪手、狙击手、火箭筒兵）、13 种地面载具（主战坦克、豹2、步兵战车、装甲输送车、牵引榴弹炮、多管火箭炮、自行高炮、激光防空车、Pantsir、补给卡车、弹药卡车、挖掘机）与 2 种直升机（武装/通用）；未选中工程兵时建造按钮禁用、有队列时显示「取消生产 (n)」；工人往返资源点采集晶体与能量、矿点枯竭后自动改去最近的同类矿点、建造进度与完工结算、生产队列（入队扣费，支持取消队尾并全额退款，生产建筑被毁时返还队列内已付费用）/人口上限/集结点；生产建筑只能生产对应单位类型（`core/Kinds.ts` 统一规则，按 `producerKindFor` 自动找到对应生产建筑）。
- **Tab 英雄射击模式**：越肩相机与 0.35 秒平滑过渡（`CameraRig.heroCamera`，中画质直接渲染路径同样生效）、WASD 移动与 Shift 加速、鼠标水平瞄准与垂直俯仰（俯仰角参与 3D 射线命中判定）、左键射击（武器冷却/弹匣/换弹时长取 `weapons.json` 的 `rifle` 定义）、右键能量冲击波、**G 手雷**（16 m 落点投射物、0.7 秒后 55 爆炸伤害 + 5 米溅射、6 秒冷却）、F 冲刺、Q/E 范围伤害技能与冷却、护盾恢复、英雄阵亡 15 秒后在基地复活。
- **寻路：A\* + 流场**：256×256 导航网格（可播种高度图/静态障碍/坡度）、八方向 A*（禁穿角、坡度惩罚、视线平滑、generation 戳零清零）、FlowField 群体共享距离/方向场、SpatialHash 邻近查询、Line/Grid/Wedge 队形、路径跟随 + 分离力 + 卡住 2 秒重寻路。
- **战争迷雾**：128×128 视野网格（2 m 一格），0.2 秒节流更新，三态（未探索/已探索/当前可见），DataTexture + 自定义 Shader 叠加 + 5 抽头羽化，小地图同步显示迷雾。
- **伤害矩阵**：攻击类型（动能/爆炸/能量）× 护甲类型（无/轻/重/建筑/能量护盾）倍率表；即时命中与投射物、AOE 溅射、减速效果、曳光/命中/爆炸特效。
- **AI 分阶段**：开局建造 → 扩张 → 骚扰 → 总攻；建造序列（工人、兵营、步兵、医疗兵、战车工厂、坦克、机枪手、步兵战车）、队伍编组与队形、撤退效用评分、简单动机撤退、三档难度（经济倍率/反应延迟），AI 与玩家共用命令缓冲管线；新增兵种/载具通过 `isCombatantKind()` 自动编入进攻队。
- **小地图**：Canvas2D 绘制单位/资源/迷雾/相机框，左键点击/拖拽定位相机、右键下达智能命令。
- **存档**：快照序列化（RNG 状态、simTime/tick、资源、原始实体 id 与全部 SoA 组件字段、生产队列、英雄弹药与技能冷却），Electron 白名单 API 读写 `userData/saves/`，非 Electron 回退 localStorage；暂停菜单可存/读 `autosave`。
- **Electron 白名单 API**：contextBridge 暴露存档/设置/版本/退出/日志，参数正则校验与路径白名单；nodeIntegration 关闭、contextIsolation/sandbox/webSecurity 开启，禁止外部导航与新窗口。
- **确定性仿真与性能基建**：固定步长 1/30、最多 5 次追帧、alpha 插值、失焦暂停；4096 容量 SoA ECS + generation 防悬空 + 对象池；xorshift128 可播种 RNG（存档续播一致）；强类型事件总线；zod 校验的 JSON 数据驱动（单位/建筑/武器/阵营/地图）；**全部 75 个 GLB 在首屏遮罩期间 8 路并发加载**（加载期暂停 rAF 渲染，`CORE_MODEL_KEYS` 全量；`ensureModel()` 按需兜底；运行时贴图经 Pillow 重编码优化：66 个文件内嵌贴图 151.19→26.33 MB，模型目录 324→201 MB（并行应用只读的 rifle/sniper/pistol 3 个武器 GLB 原样跳过））；InstancedMesh 按类型合批（44 类回退批次，500 单位 ≈ <12 draw call）、视锥剔除、LOD、粒子/贴花池、画布 MSAA + 各向异性过滤（地面 8× / 模型 4×）、仅高画质启用 Bloom（4×MSAA 离屏 RT + OutputPass）、WebGL 上下文丢失恢复。
- **Defilade 风格战术行为**：掩体系统（建筑/工事四周与静态掩体组生成掩体点，低血作战单位自动寻找掩体）、伤员救援系统（低于 35% 血量倒地、20 秒抢救窗口、队友/医疗兵自动施救且医疗兵优先、医疗兵随身治疗 2 HP/s、超时阵亡）、工事与战地医疗系统（混凝土墙完工后写入导航动态阻挡、地雷触发爆炸 + 溅射、铁丝网减速敌方步兵、**坦克壕沟减速敌方地面载具**、**伪装网让 4.5 m 内友军被敌方自动索敌射程减半**、医疗帐篷 6 HP/s、医疗兵/通用直升机/弹药卡车范围治疗、前哨基地/机枪阵地/掩体/迫击炮阵地/反坦克导弹阵地/混凝土掩体自动开火、**空袭信标 3.2 秒倒计时后 5 点空袭并自毁**、研究所/补给卡车/弹药卡车/挖掘机被动产出资源）。
- **写实模型与动画**：Blender 5.3.1 + MPFB2 生成的真人级士兵/工程兵/英雄 GLB（53 骨骼蒙皮、12 段 UAL1 真人动捕：idle/walk/run/sprint/crouch_idle/crouch_walk/aim/shoot/reload/hit/die/interact）；先构建完整肉体，再穿工装并叠加 83 件战术穿戴（长袖/手套/头盔/背心/肩带/弹匣包/背包/腰带/腰包/护膝/扣件/臂章等），按材质合并为 9 个蒙皮网格（合计 43,534 三角形、16 网格 / 18 图元、18 个 PBR 材质、30–32 张内嵌贴图，UV 无重叠）。状态机按移动速度/攻击/换弹/受击/阵亡/掩体切换动作，射击与换弹用计时器上升沿触发一次性片段。近景/英雄模式显示骨骼模型并从实例化批次剔除对应 id，远景仍用 InstancedMesh 保证性能。另有 4 个职业变体 `medic/recon/gunner/sniper.glb` 与火箭筒兵（共用 `soldier.glb`），由 `modelForKind` 按兵种选择模型。**手持武器**：`WEAPON_BY_KIND` 给每个兵种挂对应武器 GLB（手枪/步枪/机枪/狙击枪/火箭筒），逐帧按右手 `hand_r` 与 `middle_01_r` 骨骼对齐枪口方向；所有角色 `spine_03` 挂手雷模型。
- **摄影测量道具与真实掩体**：19 个道具 GLB（12 个 Poly Haven CC0 混凝土路障/军用箱/弹药盒/医疗箱/油桶/发电机/巨石/岩石 + `SM_SupplyCrate` + 6 个 `prop_Prop_*` 旧道具），减面到约 16k 三角形；`PropLayout.ts` 用固定种子确定性摆放，每个地图障碍用 2–4 件 2–4 米的道具成组构成可见掩体并注册到 `CoverSystem`，避免「视觉掩体」与「逻辑掩体」错位，也避免把单个模型拉成巨墙。
- **真实载具（15 辆 GLB，14 类实体）**：坦克玩家 T-64（41,648 三角形/5 贴图）/ 敌方 BMPT（39,024 三角形/13 贴图，Defilade 社区 MOD）；补充集步兵战车 Bradley、装甲车 Stryker、D-30 榴弹炮、HIMARS 火箭炮、豹2 主战坦克、格帕德自行高炮、激光防空车、Pantsir 弹炮合一、补给卡车、弹药卡车、挖掘机、武装直升机、通用直升机；`VehicleRenderer` 按 `EntityKind` + 队伍选模型、按真实外廓缩放、长轴对齐 `+Z`、alpha 插值贴地（直升机按悬停高度 `py` 渲染），并隐藏对应的实例化方块回退几何。非商业许可与署名见 `docs/ASSET_LICENSES.md`。
- **写实军用建筑**：HQ 指挥掩体（18,744 三角形）、兵营（12,416）、战车工厂（14,528），由 `generate_buildings.py` 程序化生成；补充集 5 栋建筑（前哨基地/野战哨所/研究所/直升机坪/医疗帐篷）、8 件工事、迫击炮阵地（`weapons/mortar.glb`）、反坦克导弹阵地（`weapons/atgm_launcher.glb`）与空袭信标（`fx_support/airstrike_beacon.glb`）共 19 种实体全部走 `BuildingRenderer`：按真实米制 1:1 渲染（原有三栋按 1.7 倍放大）、贴地、按队伍色染色识别带与旗帜（阵营切换互换）、建造中按进度缩放、选中显示地面环。
- **Defilade 资产补充集（39 个新 GLB，2026-12-17）**：对照 Defilade 图鉴补充 5 栋建筑（前哨基地/野战哨所/研究所/直升机坪/医疗帐篷）、8 件工事（铁丝网/地雷/伪装网/坦克壕沟/混凝土墙/机枪阵地/掩体/混凝土掩体）、13 辆载具（10 辆程序化：补给/弹药卡车、主战坦克、步兵战车、8×8 装甲车、自行高炮、激光防空车、武装/通用直升机、挖掘机；+ 3 辆 Defilade MOD 转制：HIMARS、D-30、Pantsir）、5 件支援武器（机枪/ATGM/迫击炮/RPG/手雷）、4 个 RGBA 特效（空袭信标/烟幕/冲击波环/高清爆炸）、4 个角色职业变体（医疗兵/侦察兵/机枪手/狙击手）；全部含 UV [0,1] 打包、PBR 贴图、LOD0/1/2 + 碰撞、GLB/FBX，审计 133/133、Godot 导入 133/133 ok，并全部导入实时 Blender 总览（75 件 / 15 行 / 3 列）。**39 个 GLB 已全部接入运行时**（`ModelLoader` 75 个模型键、`EntityKind` 12–45、数据定义、渲染器、命令卡 6 页签、工事/空军/被动收入/治疗/伪装/空袭系统、武器骨骼挂载、`FxModelRenderer` 模型特效）。详见 [docs/DEFILADE_SET.md](docs/DEFILADE_SET.md) 与 [docs/OPTIMIZATION.md](docs/OPTIMIZATION.md)。
- **两张地图与阵营配色**：`arena01`（竞技场 01）与 `arena02`（河谷阵地 02，不同种子/地形起伏/矿点/障碍），主菜单可选择并持久化到 `settings.json`；阵营（联盟/部落）决定玩家建筑的识别色（蓝/红互换）。
- **PlayCanvas 资产检视器**：`tools/playcanvas-viewer/` 内置 PlayCanvas 2.24.4 本地副本，可浏览项目 GLB（含三栋建筑）、拖拽本地模型、选择动作、线框/自动旋转/轨道相机，用于独立检查比例、材质与动画，不进入游戏运行时。
- **真实 PBR 贴图**：28 张 Poly Haven CC0 摄影测量贴图（7 种材质 × 4 通道：diffuse/normal/roughness/AO），异步加载并应用到地形，带加载进度条；来源与许可证见 `assets/textures/pbr/MANIFEST.md`。
- **工具链**：Blender 5.3.1（`D:\Program Files\Blender Foundation\Blender 5.3`，角色/道具/载具管线，可复现脚本）、blender-mcp（MIT 开源 MCP，`.mcp.json` 已配置）、PlayCanvas 2.24.4 独立检视器、Godot 4.5.1（模型导入验证/后续引擎选项）、多源并发下载器（`tools/fast_download.ps1`）。
- **测试与验证**：14 个单元测试文件、69 个测试通过；TypeScript 类型检查零错误；ESLint 零问题；electron-vite 三入口构建成功并复制全部 GLB/贴图（183 文件 / 139.43 MB）；Playwright Electron 冒烟 7 项全部通过（`pnpm e2e`）；**模拟真人游玩脚本 `build-temp/play-session.mjs` 45 项检查全部通过**（真实鼠标/键盘：采集、英雄射击/换弹/手雷/技能、命令卡训练/取消退款、建造兵营/工厂/机场/工事/空袭信标、载具与直升机生产、存读档、全类型渲染、实机战斗回归）；`build-temp/verify-defilade-runtime.mjs` 验证 75 个模型全部加载；资产审计 133 assets、Godot 导入 133/133 ok。

---

## 写实资产实机验收

以下截图由 Playwright 启动已构建的 Electron 应用（`out/main/index.js`）实拍，1600×900，
无物理 GPU 环境使用 SwiftShader 软件渲染；不是 Blender 离线渲染。

| 战场合成：T-64/BMPT + 摄影测量掩体 + 骨骼士兵 | 近景士兵：据枪瞄准 |
|---|---|
| ![战场合成](docs/images/game-realistic.jpg) | ![士兵瞄准](docs/images/soldier-aim.jpg) |

| 近景士兵：奔跑动作 | 说明 |
|---|---|
| ![士兵奔跑](docs/images/soldier-run.jpg) | 角色为 1 蒙皮网格 / 约 14 材质图元；近景 id 会从实例化批次剔除，避免队伍色胶囊罩住骨骼模型。白天光照经 ACES + OutputPass 校准。 |

| 写实基地：HQ + 兵营 + 工厂 + T-64 + 士兵 | 选中兵营：队伍色识别带 + 地面选中环 |
|---|---|
| ![写实基地](docs/images/base-showcase.jpg) | ![选中兵营](docs/images/building-selected.jpg) |

| 建造中的兵营（50% 进度） | 说明 |
|---|---|
| ![建造中](docs/images/building-construction.jpg) | 建筑首次出现时按 20% → 100% 整体缩放，完成后恢复满尺寸；识别带/旗帜按队伍染色，低血量转橙色。 |

> 角色仍是程序化关键帧模型，细节达不到真人扫描/mocap 的 Defilade 水准；
> 坦克与道具是真实扫描/MOD 资产。限制与后续路线见 [DEFILADE_ANALYSIS.md](docs/DEFILADE_ANALYSIS.md)。

### PlayCanvas 资产检视器

`pnpm assets:viewer` 在本地启动独立检视器（`tools/playcanvas-viewer/`，PlayCanvas 2.24.4 本地副本，MIT），
可检查 GLB 的比例、PBR 材质、骨骼动作与线框，不进入游戏运行时。

![PlayCanvas 资产检视器](docs/images/playcanvas-viewer.jpg)

---

## 已知限制

- **未实现联机 / 回放 / 语音**：本项目为单机本地对战，无网络同步、观战回放、语音聊天功能。
- **英雄射击为 3D 俯仰射线 + 圆柱命中近似**：鼠标垂直移动决定射线俯仰并参与命中判定（可越过或命中不同高度的目标），但命中体是围绕实体中心的圆柱近似，不是逐三角形物理射线；Q/E/冲击波技能仍为水平范围伤害。
- **生产队列**：入队时扣费；已支持取消队尾一项并全额退款、生产建筑被摧毁时返还队列内已付费用；不支持取消队列中间项、建造加速或队列重排。
- **无完整 RVO 动态避让**：本地 AI 与单位的避障为「路径跟随 + 局部分离力 + 卡住后重寻路」的简化方案，不是完整 RVO/ORCA 动态避让，密集单位拥堵时表现有限。
- **角色动画为真人动捕重定向，但非 Defilade 原片**：角色的 12 段动画来自 **UAL1（Universal Animation Library）真人动捕**重定向到 MakeHuman 真人骨架，覆盖站/走/跑/冲刺/蹲/瞄准/射击/换弹/受击/阵亡/交互；节奏与姿态接近真实，但并非 Defilade 原演员表演，也没有担架拖拽/抛绳救援等复杂交互动画。
- **角色为 MakeHuman 生成的真人级模型，非人工雕刻**：士兵/工程兵/英雄由 Blender + MPFB2（MakeHuman）生成真实人体解剖网格（面部、手、皮肤 PBR、头发等），并换迷彩军装材质；相比人工雕刻的高精度模型，细节（布料褶皱、混凝土破损、装备分件精度）仍有差距。道具是 Poly Haven 摄影测量扫描件、坦克是社区 MOD 的真实模型；角色若要达到 Defilade 的雕刻级精度仍需专业美术制作。
- **军用建筑与工事为程序化生成**：由脚本按写实比例与工事轮廓生成，非人工雕刻的高精度模型；细节（混凝土破损、布料褶皱）有限。
- **部分载具为第三方授权**：T-64/BMPT、HIMARS、Pantsir 来自 Defilade 社区 MOD，仅允许免费非商业使用；D-30 为 CC-BY-4.0（须署名 42manako）。商业发行前必须替换或取得原作者书面授权（见 `docs/ASSET_LICENSES.md`）。
- **部分 Defilade 玩法仍未实现 / 已实现情况**：已实现铁丝网减速、地雷触发、混凝土墙阻挡、机枪/掩体/前哨基地/迫击炮阵地/反坦克导弹阵地/混凝土掩体自动火力、医疗帐篷/医疗兵/通用直升机/弹药卡车治疗、坦克壕沟减速地面载具、伪装网隐蔽（敌方索敌射程减半）、研究所/补给卡车/弹药卡车/挖掘机被动产出、空袭信标倒计时空袭、直升机直线飞行与 9 m 悬停；未实现建筑驻守、可破坏掩体、空军之间的空战规避。补充集 39 个 GLB 已全部接入玩法，没有留在资产库的「死资产」。
- **空军无碰撞/空战**：直升机直线飞行、悬停与对地/对单位射击，不参与 A* 寻路、分离力与掩体，也不阻挡地面单位。
- **无音频文件**：所有音效由 Web Audio 振荡器程序化合成（`SoundBank`），无外部音频素材，音色较简单。
- **macOS / Linux 打包未验证**：`build:win` 仅针对 Windows x64；其他平台打包脚本与图标配置未提供/未测试。
- **500 单位 60FPS 为设计目标，需实机验证**：写实骨骼动画仅用于近景 ≤24 个单位，远景仍用 InstancedMesh；第三轮在 AMD Radeon 核显（ANGLE D3D11）上实测开局 82 FPS、密集展示场景 30–50 FPS，尚未在所有目标机器上做完整性能基准测试；SwiftShader 软件渲染下模拟时间会慢于真实时间（`GameLoop` 实时步长上限 0.1 s）。
- **Godot 仅作为资产预览/备选引擎**：主工程仍为 Electron + Three.js；Godot 未接入游戏运行时。

---

## 技术栈

- **语言/运行时**：TypeScript 5.5（strict）、Node.js 20+、pnpm 10.33.2
- **桌面壳**：Electron 31、electron-vite 2、electron-builder 24
- **渲染**：Three.js 0.169（WebGL2、InstancedMesh、ShaderMaterial、画布 MSAA、EffectComposer 4×MSAA RT/Bloom/OutputPass）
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
│   ├── ASSET_LICENSES.md    # 第三方资产许可与署名
│   ├── DEFILADE_ANALYSIS.md # Defilade / 红警对比与写实路线
│   └── BUILD.md             # 开发/构建/打包/资产管线/测试步骤
├── electron-builder.yml     # Windows 打包配置
├── electron.vite.config.ts  # main / preload / renderer 三入口
├── package.json             # 脚本与依赖（rts-shooter v0.1.0）
├── src/
│   ├── main/index.ts        # Electron 主进程：窗口/菜单/IPC/安全策略
│   ├── preload/index.ts     # contextBridge 白名单 API
│   └── renderer/
│       ├── main.tsx / App.tsx / index.html
│       ├── assets/
│       │   ├── models/      # soldier/worker/hero + 4 职业变体 + props/ + vehicles/ + buildings/ + fortifications/ + weapons/ + fx/ + fx_support/ + MANIFEST.md
│       │   └── textures/    # PBR 地面贴图 + 程序化角色贴图
│       └── game/
│           ├── core/        # ECS、World、Game、GameLoop、Time、Rng、EventBus、Pool、Config、Types、Kinds（分类/生产规则）
│           ├── systems/     # Command / Navigation / Movement / Combat / Health / Production /
│           │                # Harvest / Construction / Fortification（工事/空军支援/治疗/被动收入/空袭） / Vision / Audio / Cleanup / Damage / Animation / SimContext
│           ├── nav/         # Grid / AStar / FlowField / SpatialHash / Formation / NavAgent
│           ├── render/      # Renderer / InstancedUnitRenderer / Terrain / FogOfWar / ParticleSystem /
│           │                # FxModelRenderer / DecalPool / EffectComposer / CameraRig / DebugDraw /
│           │                # ModelLoader / AnimatedSoldierRenderer / PropLayout / PropRenderer / VehicleRenderer / BuildingRenderer
│           ├── input/       # InputManager / SelectionController / CommandController / HeroController
│           ├── ai/          # EnemyAIController / BuildOrder / Squad / UtilityScoring
│           ├── data/        # JSON（units/buildings/weapons/factions/maps: arena01/arena02）+ zod DataLoader / DataTypes
│           ├── audio/       # AudioEngine / SoundBank（程序化音效）
│           ├── save/        # SnapshotSerializer / SaveManager
│           ├── ui/          # Hud / Minimap / CommandCard / GameMenu / ResourceBar / ... / i18n / styles.css
│           └── math/        # Vec3 / Mat4 / Quat / AABB / Frustum
├── tools/
│   ├── blender/             # generate_soldier_v2.py / generate_buildings.py / convert_props.py / lib_textures.py / generate_defilade_*.py
│   ├── optimize_runtime_glbs.py  # 运行时 GLB 内嵌贴图重编码（PNG→JPEG / 限长边 512，只改图片 bufferView）
│   ├── playcanvas-viewer/   # 独立资产检视器（本地 PlayCanvas 2.24.4）
│   ├── assets/              # fetch_assets.mjs 下载器
│   └── build/copy-assets.mjs  # 构建时复制 GLB/贴图到 out/
└── tests/
    ├── unit/                # 14 个 Vitest 单测文件（69 个用例）
    └── e2e/smoke.spec.ts    # Playwright Electron 冒烟用例（7 项）
```

---

## 测试与验证结果

本次交付前在 `rts-game` 目录实际执行并确认：

| 验证项 | 结果 |
| --- | --- |
| `pnpm typecheck`（`tsc --noEmit`） | **通过，零类型错误** |
| `pnpm test`（Vitest 单测） | **14 个单测文件、69 个测试全部通过**（含 ECS/A*/流场/伤害/采集/存档/建造/生产/设置/迷雾/英雄控制/道具布局/500 实体基准、第二轮 Defilade 补充集 15 项，以及第三轮 `expansion.test.ts` 13 项：数据/分类与生产规则、模型加载表、空军飞行、直升机坪、被动收入、治疗光环、伪装网、坦克壕沟、迫击炮、空袭信标、英雄手雷、坦克炮弹投射物回归） |
| `pnpm e2e`（Playwright Electron 冒烟） | **7 个 E2E 测试全部通过**：启动→进入对局→框选并下令（断言单位位移）→Tab 英雄模式→500 单位 drawcall 预算（中画质改直接渲染后统计到真实 draw call，仍 ≤200）→暂停/恢复→摧毁敌方基地触发胜利→设置写回。无物理 GPU 环境使用 SwiftShader 软件渲染 |
| 模拟真人游玩（第三轮） | `node build-temp/play-session.mjs` **45 / 45 项检查通过**（真实鼠标/键盘事件，硬件 GPU：AMD Radeon iGPU / ANGLE D3D11）：点击开始→进入对局 **3.3 s**（`coreMs 1937 ms`、`pbrMs 52 ms`，75 模型全部就绪）→点选/框选工程兵→右键晶体采集并入库→Tab 英雄模式（越肩相机位于英雄身后低空）→WASD 移动 / 左键射击耗弹 / R 换弹补满 / G 手雷投射物 / Q/E 冷却 / F 冲刺 / 模型特效激活→Tab 返回→命令卡训练工程兵 + 取消队尾退款 +50→放置兵营并等完工→训练步兵/医疗兵→建铁丝网→建战车工厂/直升机坪→建空袭信标并等空袭自毁→生产步兵战车/武装直升机（悬停 py=10.1）→ESC 保存/继续/读取→批量生成 36 类全部实体渲染正常→实机战斗回归（两辆豹2 自动索敌炮弹伤害敌方步兵 100→22/48/40/48）→全程零页面错误；截图 `build-temp/renders/play-01…06-*.png` |
| `pnpm build` | **成功**：`out/main/index.js`（6.89 kB）、`out/preload/index.js`（1.57 kB）、`out/renderer/`（136 模块，JS 1,730.02 kB + CSS 6.56 kB）；`copy-assets` 复制 **183 个文件 / 139.43 MB** 到 `out/renderer/assets`（跳过不随包分发的 `models/human/` 源文件 `.blend` 与中间 GLB） |
| `pnpm build:win` | **成功（第三轮重新打包）**：`dist/RTS-Shooter-Setup-0.1.0.exe`（NSIS x64，**169.75 MB** / 178,000,025 字节）、`dist/RTS-Shooter-Portable-0.1.0.exe`（portable，**169.56 MB** / 177,794,080 字节）、`dist/win-unpacked/`（418 MB，`app.asar` 159.67 MB / 167,420,503 字节）；较第二轮（288.83 MB）缩小约 41%，来自运行时 GLB 贴图重编码；`package-win.mjs` 自动把 TEMP/TMP 指向项目内可写目录 |
| 打包产物启动验证 | Playwright 直接启动 `dist/win-unpacked/RTS Shooter.exe`（`build-temp/verify-packaged.mjs`）：asar 内 `soldier/hero/worker` 全部为真、`props=19`、`vehicles` 全部 15 个模型（t64/bmpt/ifv_bradley/apc_stryker/howitzer_d30/mlrs_himars/mbt_leopard/spaag_gepard/laser_aa/spaag_pantsir/supply_truck/ammo_truck/excavator/attack_heli/utility_heli）与 `buildings` 全部 19 个模型（hq/barracks/factory/outpost/medical_tent/field_outpost/research/helipad + 8 工事 + airstrike_beacon/weapon_mortar/weapon_atgm）加载成功；6 个骨骼动画单位、40 个道具实例、2 栋初始建筑渲染正常，`drawCalls=198`（中画质真实统计），HUD/进入对局正常 |
| 写实资产生成 | **Blender 5.3.1**（本机安装版）：`soldier/worker/hero.glb` + 4 个职业变体（MPFB2 肉体 + 工装 + 战术穿戴，18 图元 / 16 网格 / 18 PBR 材质 / 30–32 张贴图 / 43,534 三角形 / 53 骨骼 / 12 段动捕）；角色 LOD1 23,064 / LOD2 10,781 / FBX / 胶囊碰撞体（256 tris）；`SM_SupplyCrate`（8,434 tris，LOD0/1/2 + 碰撞 + 3 张 PBR 贴图）；6 个旧版占位道具 v4；12 个 Poly Haven CC0 道具；15 辆载具（2 原有 + 10 程序化 + 3 MOD 转制）；8 栋建筑（3 原有 + 5 补充）；8 件工事；5 件支援武器；4 个 RGBA FX 补充；`AssetShowcase.blend`（15 行 / 3 列 / 75 件 / 259 网格 / 约 86.9 万三角形，实时总览）。**运行时 GLB 经 `tools/optimize_runtime_glbs.py` 重编码贴图**：66 个文件（并行应用只读的 `weapons/{rifle,sniper,pistol}.glb` 原样跳过并已从备份逐字节还原、mtime 保持 15:36）内嵌贴图 151.19 MB → 26.33 MB，模型目录 324 MB → 201 MB（原始备份 `build-temp/glb-backup-pre-opt/` 210 MB，几何/动画/材质不变） |
| 资产验证 | `tools/audit_assets.py` 审计 **133 个 GLB**（新增运行时 `props/supply_crate.glb`；`docs/ASSET_AUDIT.md`，唯一警告为 5 个碰撞胶囊无 UV）；`sync_assets.py` 同步 133 个 GLB（66 个因贴图优化变更）→ **Godot 4.5.1** 无界面 `--import` + `verify_glb_report.py` 验证 **133/133 ok**，报告 `tools/godot_verify/verify_report.json`；补充集覆盖表与逐项指标见 [docs/DEFILADE_SET.md](docs/DEFILADE_SET.md)，早期审阅与并行应用问题清单见 [docs/ASSET_REVIEW.md](docs/ASSET_REVIEW.md) |
| 运行时验证（第三轮） | `node build-temp/verify-defilade-runtime.mjs`：`loaded=75 failed=[]`、`classes=[medic,recon,gunner,sniper]`、`vehicles=15`、`buildings=19`（含 weapon_mortar/weapon_atgm/airstrike_beacon）、`weapons=6`、`fx=9`、`props=19`、`defs=41`；场景内渲染 19 栋建筑/工事、14 辆载具、14 个骨骼角色；取消生产后队列 2→1、晶体 901.8→952.7；页面零报错；截图 `build-temp/renders/defilade_runtime.png` |
| 实机截图 | Playwright 启动构建后的 Electron 应用：`docs/images/game-realistic.jpg`、`soldier-aim.jpg`、`soldier-run.jpg`、`base-showcase.jpg`、`building-selected.jpg`、`building-construction.jpg`；第三轮真人对局截图 `build-temp/renders/play-01-start.png`（开局）、`play-02-hero.png`（越肩视角）、`play-03-hero-skill.png`（技能/粒子）、`play-04-barracks.png`（建造完成）、`play-05-all-kinds.png`（全部实体）、`play-06-combat.png`（豹2 交战）、`defilade_runtime.png`（全资产陈列） |
| 工具链 | **Godot 4.5.1**（`--version` 验证通过）、**blender-mcp**（uv 安装 + 插件 + `.mcp.json`）|
| `pnpm --version` | 10.33.2（与 `packageManager` 字段一致） |

> 环境提示：本工作区通过 pnpm 镜像安装 Electron 二进制（`ELECTRON_MIRROR=https://npmmirror.com/mirrors/electron/`）；受限容器运行 E2E 需 `--no-sandbox` 与 SwiftShader，测试内已自动配置。Windows NSIS 打包需要可写临时目录，`tools/build/package-win.mjs` 已自动固定到 `build-temp/tmp`，详见 [BUILD.md](docs/BUILD.md)。

---

## 相关文档

- [架构文档](docs/ARCHITECTURE.md)
- [操作说明](docs/CONTROLS.md)
- [构建指南](docs/BUILD.md)
- [资产逐项审阅与问题清单](docs/ASSET_REVIEW.md)
- [资产自动审计](docs/ASSET_AUDIT.md)
- [资产许可与来源](docs/ASSET_LICENSES.md)
- [Defilade 深度分析与演进路线](docs/DEFILADE_ANALYSIS.md)
- [Defilade 资产补充集](docs/DEFILADE_SET.md)
- [全面审查与完善记录（第二、三轮）](docs/OPTIMIZATION.md)
