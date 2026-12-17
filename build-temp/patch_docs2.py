# -*- coding: utf-8 -*-
"""Second-goal docs sync: record runtime integration + fixes across README / ARCHITECTURE / BUILD / CONTROLS / DEFILADE docs."""
import os

ROOT = r"C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\rts-game"


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def write(rel, s):
    with open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def rep(s, old, new, tag):
    assert old in s, "NOT FOUND: " + tag
    return s.replace(old, new, 1)


# ============================== README.md ==============================
p = "README.md"
s = read(p)
s = rep(
    s,
    "近景使用 Blender 生成的写实 GLB 骨骼士兵（10 段动作）、Poly Haven CC0 摄影测量道具、Defilade 社区 MOD 的真实坦克，以及程序化生成的写实军用建筑；",
    "近景使用 Blender 生成的写实 GLB 骨骼士兵（12 段动作）与 4 个职业变体（医疗兵/侦察兵/机枪手/狙击手）、Poly Haven CC0 摄影测量道具、Defilade 社区 MOD 与 Defilade 资产补充集的真实载具、写实军用建筑与工事 GLB；",
    "readme intro",
)
s = rep(
    s,
    "- **RTS 建造、采集、生产、框选与指挥**：左键点选/框选/Shift 追加/Ctrl 减选/双击同类、Ctrl+1..9 编队；右键智能命令（移动/攻击/采集/建造落点）；命令卡建造兵营与工厂、生产工人/士兵/坦克；工人往返资源点采集晶体与能量、储量枯竭自动换点、建造进度与完工结算、生产队列（入队扣费）/人口上限/集结点。",
    "- **RTS 建造、采集、生产、框选与指挥**：左键点选/框选/Shift 追加/Ctrl 减选/双击同类、Ctrl+1..9 编队；右键智能命令（移动/攻击/采集/建造落点）；命令卡分「指令 / 建造·工事 / 训练·生产」三组，可建造兵营、战车工厂、前哨基地、医疗帐篷与 5 种工事（铁丝网/地雷/机枪阵地/掩体/混凝土墙），训练 4 个兵种职业（医疗兵/侦察兵/机枪手/狙击手）与 4 种载具（步兵战车/装甲输送车/牵引榴弹炮/多管火箭炮），未选中工程兵时建造按钮禁用、有队列时显示「取消生产」；工人往返资源点采集晶体与能量、矿点枯竭后自动改去最近的同类矿点、建造进度与完工结算、生产队列（入队扣费，支持取消队尾并全额退款，生产建筑被毁时返还队列内已付费用）/人口上限/集结点；生产建筑只能生产对应单位类型（`core/Kinds.ts` 统一规则）。",
    "readme bullet rts",
)
s = rep(
    s,
    "- **Tab 英雄射击模式**：越肩相机与 0.35 秒平滑过渡、WASD 移动与 Shift 加速、鼠标水平瞄准/垂直俯仰、左键射击（武器冷却/弹匣/1.8 秒换弹）、右键能量冲击波、F 冲刺、Q/E 范围伤害技能与冷却、护盾恢复、英雄阵亡 15 秒后在基地复活。",
    "- **Tab 英雄射击模式**：越肩相机与 0.35 秒平滑过渡、WASD 移动与 Shift 加速、鼠标水平瞄准与垂直俯仰（俯仰角参与 3D 射线命中判定，可越过或命中不同高度的目标）、左键射击（武器冷却/弹匣/换弹时长取 `weapons.json` 的 `rifle` 定义）、右键能量冲击波、F 冲刺、Q/E 范围伤害技能与冷却、护盾恢复、英雄阵亡 15 秒后在基地复活。",
    "readme bullet hero",
)
s = rep(
    s,
    "- **AI 分阶段**：开局建造 → 扩张 → 骚扰 → 总攻；建造序列（工人、兵营、步兵、工厂、坦克）、队伍编组与队形、撤退效用评分、简单动机撤退、三档难度（经济倍率/反应延迟），AI 与玩家共用命令缓冲管线。",
    "- **AI 分阶段**：开局建造 → 扩张 → 骚扰 → 总攻；建造序列（工人、兵营、步兵、医疗兵、战车工厂、坦克、机枪手、步兵战车）、队伍编组与队形、撤退效用评分、简单动机撤退、三档难度（经济倍率/反应延迟），AI 与玩家共用命令缓冲管线；新增兵种/载具通过 `isCombatantKind()` 自动编入进攻队。",
    "readme bullet ai",
)
s = rep(
    s,
    "强类型事件总线；zod 校验的 JSON 数据驱动；InstancedMesh 按类型合批（500 单位 ≈ <12 draw call）、视锥剔除、LOD、粒子/贴花池、Bloom + FXAA 后处理、WebGL 上下文丢失恢复。",
    "强类型事件总线；zod 校验的 JSON 数据驱动（单位/建筑/武器/阵营/地图）；GLB 模型 6 路并发加载；InstancedMesh 按类型合批（500 单位 ≈ <12 draw call）、视锥剔除、LOD、粒子/贴花池、Bloom + FXAA 后处理、WebGL 上下文丢失恢复。",
    "readme bullet perf",
)
s = rep(
    s,
    "- **Defilade 风格战术行为**：掩体系统（建筑/车辆四周生成掩体点，低血单位自动寻找掩体）、伤员救援系统（低于 35% 血量倒地、20 秒抢救窗口、队友/医疗兵自动施救，超时阵亡）。",
    "- **Defilade 风格战术行为**：掩体系统（建筑/工事四周与静态掩体组生成掩体点，低血作战单位自动寻找掩体）、伤员救援系统（低于 35% 血量倒地、20 秒抢救窗口、队友/医疗兵自动施救且医疗兵优先、医疗兵随身治疗 2 HP/s、超时阵亡）、工事与战地医疗系统（混凝土墙完工后写入导航动态阻挡、地雷触发爆炸 + 溅射、铁丝网范围内减速敌方步兵、医疗帐篷范围治疗 6 HP/s、前哨基地/机枪阵地/掩体自动开火）。",
    "readme bullet defilade",
)
s = rep(
    s,
    "近景/英雄模式显示骨骼模型并从实例化批次剔除对应 id，远景仍用 InstancedMesh 保证性能。",
    "近景/英雄模式显示骨骼模型并从实例化批次剔除对应 id，远景仍用 InstancedMesh 保证性能。另有 4 个职业变体 `medic/recon/gunner/sniper.glb`（同一肉体 + 工装 + 9 个穿戴网格 + 53 骨 + 12 段动捕，重贴图职业配色），由 `modelForKind` 按兵种选择模型。",
    "readme bullet chars",
)
s = rep(
    s,
    "- **真实坦克载具**：玩家 T-64（41,648 三角形/5 贴图）、敌方 BMPT（39,024 三角形/13 贴图），均为 Defilade 社区 MOD 的 PBR 模型；`VehicleRenderer` 自动按包围盒缩放、长轴对齐 `+Z`、alpha 插值，并隐藏原方块坦克实例。非商业许可与署名见 `docs/ASSET_LICENSES.md`。",
    "- **真实载具（6 辆 GLB）**：坦克玩家 T-64（41,648 三角形/5 贴图）/ 敌方 BMPT（39,024 三角形/13 贴图，Defilade 社区 MOD），以及补充集步兵战车 Bradley、装甲车 Stryker、D-30 榴弹炮、HIMARS 火箭炮；`VehicleRenderer` 按 `EntityKind` + 队伍选模型、按真实车宽缩放、长轴对齐 `+Z`、alpha 插值贴地，并隐藏对应的实例化方块回退几何。非商业许可与署名见 `docs/ASSET_LICENSES.md`。",
    "readme bullet vehicles",
)
s = rep(
    s,
    "`BuildingRenderer` 统一缩放贴地、按队伍色染色识别带与旗帜、建造中按进度缩放、选中显示地面环。",
    "`BuildingRenderer` 统一缩放贴地、按队伍色染色识别带与旗帜、建造中按进度缩放、选中显示地面环；补充集的前哨基地、医疗帐篷与 5 种工事（机枪阵地/掩体/混凝土墙/铁丝网/地雷）走同一管线，按真实米制 1:1 渲染（原有三栋按 1.7 倍放大），识别色随玩家阵营切换。",
    "readme bullet buildings",
)
s = rep(
    s,
    "全部含 UV [0,1] 打包、PBR 贴图、LOD0/1/2 + 碰撞、GLB/FBX，审计 132/132、Godot 导入 132/132 ok，并全部导入实时 Blender 总览（75 件 / 15 行 / 3 列）。详见 [docs/DEFILADE_SET.md](docs/DEFILADE_SET.md)。",
    "全部含 UV [0,1] 打包、PBR 贴图、LOD0/1/2 + 碰撞、GLB/FBX，审计 132/132、Godot 导入 132/132 ok，并全部导入实时 Blender 总览（75 件 / 15 行 / 3 列）。**其中 4 个职业变体、前哨基地/医疗帐篷、5 种工事、4 辆载具已接入运行时**（ModelLoader、渲染器、命令卡建造/生产菜单、工事行为系统），其余（野战哨所、研究所、直升机坪、补给/弹药卡车、豹2、武装/通用直升机、挖掘机、3 件 MOD/程序化载具、5 件支援武器、4 个 FX 补充、伪装网、坦克壕沟、混凝土掩体）留在资产库/总览。详见 [docs/DEFILADE_SET.md](docs/DEFILADE_SET.md) 与 [docs/OPTIMIZATION.md](docs/OPTIMIZATION.md)。",
    "readme bullet set",
)
s = rep(
    s,
    "- **PlayCanvas 资产检视器**：",
    "- **两张地图与阵营配色**：`arena01`（竞技场 01）与 `arena02`（河谷阵地 02，不同种子/地形起伏/矿点/障碍），主菜单可选择并持久化到 `settings.json`；阵营（联盟/部落）决定玩家建筑的识别色（蓝/红互换）。\n- **PlayCanvas 资产检视器**：",
    "readme bullet maps",
)
s = rep(
    s,
    "- **测试与验证**：12 个单元测试文件、41 个测试通过；TypeScript 类型检查零错误；ESLint 零问题；electron-vite 三入口构建成功并复制全部 GLB/贴图；Playwright Electron 冒烟 7 项全部通过（`pnpm e2e`）。",
    "- **测试与验证**：13 个单元测试文件、56 个测试通过；TypeScript 类型检查零错误；ESLint 零问题；electron-vite 三入口构建成功并复制全部 GLB/贴图（182 文件 / 258.47 MB）；Playwright Electron 冒烟 7 项全部通过（`pnpm e2e`）；另用 `build-temp/verify-defilade-runtime.mjs` 在构建后的 Electron 应用内验证新模型加载/渲染、命令卡按钮与取消生产退款。",
    "readme bullet tests",
)

# 已知限制
s = rep(
    s,
    "- **英雄射击为水平锥形判定**：鼠标垂直移动只改变越肩镜头俯仰与准星视觉，子弹/技能命中仍在水平面按前方锥形与半径结算，不是全 3D 射线命中。\n- **生产费用在入队时扣除**：队列最多 8 项，未提供取消队列/退款操作；建筑被摧毁时未完成队列不返还资源。",
    "- **英雄射击为 3D 俯仰射线 + 圆柱命中近似**：鼠标垂直移动决定射线俯仰并参与命中判定（可越过或命中不同高度的目标），但命中体是围绕实体中心的圆柱近似，不是逐三角形物理射线；Q/E/冲击波技能仍为水平范围伤害。\n- **生产队列**：入队时扣费；已支持取消队尾一项并全额退款、生产建筑被摧毁时返还队列内已付费用；不支持取消队列中间项、建造加速或队列重排。",
    "readme limits 1",
)
s = rep(
    s,
    "- **三栋军用建筑为程序化生成**：由脚本按写实比例与工事轮廓生成，非人工雕刻的高精度模型；细节（混凝土破损、布料褶皱）有限。",
    "- **军用建筑与工事为程序化生成**：由脚本按写实比例与工事轮廓生成，非人工雕刻的高精度模型；细节（混凝土破损、布料褶皱）有限。",
    "readme limits buildings",
)
s = rep(
    s,
    "- **两辆坦克为非商业授权**：T-64/BMPT 来自 Defilade 社区 MOD，仅允许免费非商业使用；商业发行前必须替换或取得 VannilaCat 与原作者书面授权（见 `docs/ASSET_LICENSES.md`）。\n- **未实现壕沟 / 铁丝网 / 地雷 / 隧道 / 建筑驻守 / 可破坏战场**：这些是 Defilade 的核心玩法，本项目当前仅实现掩体利用与伤员救援两个行为系统，工事/破坏系统尚未落地。",
    "- **部分载具为第三方授权**：T-64/BMPT、HIMARS、Pantsir 来自 Defilade 社区 MOD，仅允许免费非商业使用；D-30 为 CC-BY-4.0（须署名 42manako）。商业发行前必须替换或取得原作者书面授权（见 `docs/ASSET_LICENSES.md`）。\n- **部分 Defilade 玩法仍未实现**：已实现铁丝网减速、地雷触发、混凝土墙阻挡、机枪阵地/掩体/前哨基地火力、医疗帐篷/医疗兵治疗；仍未实现坦克壕沟、伪装网隐蔽、建筑驻守、可破坏掩体。补充集中的部分资产（野战哨所、研究所、直升机坪、补给/弹药卡车、豹2、武装/通用直升机、挖掘机、5 件支援武器、4 个 FX 补充、伪装网、坦克壕沟、混凝土掩体）仅在资产库/总览中，未接入玩法。",
    "readme limits 2",
)
s = rep(
    s,
    "│       │   ├── models/      # soldier/worker/hero + props/ + vehicles/ + buildings/ + MANIFEST.md",
    "│       │   ├── models/      # soldier/worker/hero + 4 职业变体 + props/ + vehicles/ + buildings/ + fortifications/ + weapons/ + fx/ + fx_support/ + MANIFEST.md",
    "readme tree models",
)
s = rep(
    s,
    "│           ├── core/        # ECS、World、Game、GameLoop、Time、Rng、EventBus、Pool、Config、Types",
    "│           ├── core/        # ECS、World、Game、GameLoop、Time、Rng、EventBus、Pool、Config、Types、Kinds（分类/生产规则）",
    "readme tree core",
)
s = rep(
    s,
    "│           │                # Harvest / Construction / Vision / Audio / Cleanup / Damage / Animation / SimContext",
    "│           │                # Harvest / Construction / Fortification（工事/医疗） / Vision / Audio / Cleanup / Damage / Animation / SimContext",
    "readme tree systems",
)
s = rep(
    s,
    "│           ├── data/        # JSON（units/buildings/weapons/factions/maps）+ zod DataLoader / DataTypes",
    "│           ├── data/        # JSON（units/buildings/weapons/factions/maps: arena01/arena02）+ zod DataLoader / DataTypes",
    "readme tree data",
)
s = rep(s, "    ├── unit/                # 12 个 Vitest 单测文件（41 个用例）", "    ├── unit/                # 13 个 Vitest 单测文件（56 个用例）", "readme tree tests")

# 测试与验证结果表
s = rep(
    s,
    "| `pnpm test`（Vitest 单测） | **12 个单测文件、41 个测试全部通过**（含 ECS/A*/流场/伤害/采集/存档/建造/生产/设置/迷雾/英雄控制/道具布局/500 实体基准） |",
    "| `pnpm test`（Vitest 单测） | **13 个单测文件、56 个测试全部通过**（含 ECS/A*/流场/伤害/采集/存档/建造/生产/设置/迷雾/英雄控制/道具布局/500 实体基准，以及新增的 Defilade 补充集数据/取消生产退款/工事与医疗系统/3D 俯仰瞄准/第二张地图 15 项用例） |",
    "readme verify test",
)
s = rep(
    s,
    "| `pnpm build` | **成功**：`out/preload/index.js`（1.57 kB）、`out/renderer/`（132 模块，JS 1,664.90 kB + CSS 5.82 kB）；`copy-assets` 复制 **123 个文件 / 150.33 MB** 到 `out/renderer/assets`（跳过不随包分发的 `models/human/` 源文件 `.blend` 与中间 GLB） |",
    "| `pnpm build` | **成功**：`out/main/index.js`（6.89 kB）、`out/preload/index.js`（1.57 kB）、`out/renderer/`（136 模块，JS 1,697.19 kB + CSS 6.10 kB）；`copy-assets` 复制 **182 个文件 / 258.47 MB** 到 `out/renderer/assets`（跳过不随包分发的 `models/human/` 源文件 `.blend` 与中间 GLB） |",
    "readme verify build",
)
s = rep(
    s,
    "| `pnpm build:win` | **成功**：`dist/RTS Shooter Setup 1.0.0.exe`（NSIS x64，221.66 MB）、`dist/RTS-Shooter-Portable.exe`（portable，221.46 MB）、`dist/win-unpacked/`（428.44 MB，`app.asar` 170.48 MB）；`package-win.mjs` 自动把 TEMP/TMP 指向项目内可写目录 |",
    "| `pnpm build:win` | 上一轮交付已验证（`dist/RTS Shooter Setup 1.0.0.exe` 221.66 MB、`dist/RTS-Shooter-Portable.exe` 221.46 MB、`dist/win-unpacked/` 428.44 MB）；`package-win.mjs` 自动把 TEMP/TMP 指向项目内可写目录。本轮新增运行时资产后安装包体积会随嵌入的 GLB/贴图增长 |",
    "readme verify buildwin",
)
s = rep(
    s,
    "| 写实资产生成 | **Blender 5.3.1**（本机安装版）：`soldier/worker/hero.glb`（MPFB2 肉体 + 工装 + 战术穿戴，18 图元 / 16 网格 / 18 PBR 材质 / 30–32 张贴图 / 43,534 三角形 / 53 骨骼 / 12 段动捕，12.87–13.45 MiB）；角色 LOD1 23,064（53.0%）/ LOD2 10,781（24.8%）/ FBX（16.49 MB）/ 胶囊碰撞体（256 tris，r 0.30 m / h 1.72 m）；`SM_SupplyCrate`（8,434 tris，LOD0/1/2 + 碰撞 + 3 张 PBR 贴图）；6 个旧版占位道具 v4（烘焙 BaseColor/Normal/ORM + TANGENT，UV 0–1，z=0 贴地）；12 个 Poly Haven CC0 道具；2 辆载具；3 栋程序化 PBR 建筑；`AssetShowcase.blend`（8 行 36 件 / 160 网格 / 约 43 万三角形，实时总览） |",
    "| 写实资产生成 | **Blender 5.3.1**（本机安装版）：`soldier/worker/hero.glb` + 4 个职业变体（MPFB2 肉体 + 工装 + 战术穿戴，18 图元 / 16 网格 / 18 PBR 材质 / 30–32 张贴图 / 43,534 三角形 / 53 骨骼 / 12 段动捕）；角色 LOD1 23,064 / LOD2 10,781 / FBX / 胶囊碰撞体（256 tris）；`SM_SupplyCrate`（8,434 tris，LOD0/1/2 + 碰撞 + 3 张 PBR 贴图）；6 个旧版占位道具 v4；12 个 Poly Haven CC0 道具；15 辆载具（2 原有 + 10 程序化 + 3 MOD 转制）；8 栋建筑（3 原有 + 5 补充）；8 件工事；5 件支援武器；4 个 RGBA FX 补充；`AssetShowcase.blend`（15 行 / 3 列 / 75 件 / 259 网格 / 约 86.9 万三角形，实时总览） |",
    "readme verify assets",
)
s = rep(
    s,
    "| 资产验证 | `tools/audit_assets.py` 审计 **42 个 GLB**（`docs/ASSET_AUDIT.md`，唯一警告为碰撞胶囊无 UV）；**Godot 4.5.1** 无界面 `--import` + `verify_glb_report.py` 验证 **41/41 ok**（含 6 个 v4 旧道具、角色 LOD1/LOD2/胶囊、箱体与全部场景 GLB），报告 `tools/godot_verify/verify_report.json`；逐资产审阅与并行应用问题清单见 [docs/ASSET_REVIEW.md](docs/ASSET_REVIEW.md) |",
    "| 资产验证 | `tools/audit_assets.py` 审计 **132 个 GLB**（`docs/ASSET_AUDIT.md`，唯一警告为 5 个碰撞胶囊无 UV）；**Godot 4.5.1** 无界面 `--import` + `verify_glb_report.py` 验证 **132/132 ok**，报告 `tools/godot_verify/verify_report.json`；补充集覆盖表与逐项指标见 [docs/DEFILADE_SET.md](docs/DEFILADE_SET.md)，早期审阅与并行应用问题清单见 [docs/ASSET_REVIEW.md](docs/ASSET_REVIEW.md) |\n| 运行时验证（本轮） | `node build-temp/verify-defilade-runtime.mjs`：`models.classes=[medic,recon,gunner,sniper]`、`vehicles=[t64,ifv_bradley,apc_stryker,howitzer_d30,bmpt,mlrs_himars]`、`buildings=[hq,barracks,factory,outpost,medical_tent,barbed_wire,landmine,mg_nest,bunker,concrete_wall]`、`props=12`；场景内渲染 10 栋建筑/工事、5 辆载具、13 个骨骼角色，命令卡 22 个按钮；取消生产后队列 2→1、晶体 900→950；页面零报错；截图 `build-temp/renders/defilade_runtime.png` |",
    "readme verify assets2",
)
write(p, s)

# ============================== docs/ARCHITECTURE.md ==============================
p = "docs/ARCHITECTURE.md"
s = read(p)
s = rep(
    s,
    "| 渲染进程 — 系统 | `src/renderer/game/systems/` | 命令、导航、移动、战斗、生命、生产、采集、建造、视野、音频、清理、动画 |",
    "| 渲染进程 — 系统 | `src/renderer/game/systems/` | 命令、导航、移动、战斗、生命、生产、采集、建造、工事/战地医疗、视野、音频、清理、动画 |",
    "arch layer systems",
)
s = rep(
    s,
    "`World` 聚合全部 Store、`EventBus`、`Rng(seed=12345)`、数据定义（`unitDefs`/`buildingDefs`/`weaponDefs`）、双方资源（初始晶体 500、能量 200、人口上限 200）、双方主基地 id、`gameOver`/`winner`。\n\n- `spawnEntity(world, opt)` 按 JSON 定义（`UnitDef`/`BuildingDef`）一次性初始化全部组件；英雄额外初始化护盾/弹药。",
    "`World` 聚合全部 Store、`EventBus`、`Rng(seed=12345)`、数据定义（`unitDefs`/`buildingDefs`/`weaponDefs`/`factionDefs`、`playerFaction`）、双方资源（初始晶体 500、能量 200、人口上限 200）、双方主基地 id、`gameOver`/`winner`。\n\n- `spawnEntity(world, opt)` 按 JSON 定义（`UnitDef`/`BuildingDef`）一次性初始化全部组件（战斗/视野字段由 `applyDefToEntity()` 写入，玩家建造的防御工事共用同一函数）；英雄额外初始化护盾/弹药。\n- `destroyEntity(id)` 在清理槽位前：释放未完工工地的建造者、返还未完成生产队列的已付费用。",
    "arch world",
)
s = rep(
    s,
    "- `destroyEntity(id)` 先清理所有组件槽位再交还 id。\n",
    "",
    "arch world dup",
)
s = rep(
    s,
    "11. **Construction** — `constructionSystem(ctx)`：工人推进建造进度，完成后恢复建筑满血。\n12. **Vision**",
    "11. **Construction** — `constructionSystem(ctx)`：工人推进建造进度，完成后恢复建筑满血。\n11b. **工事与战地医疗** — `fortificationSystem(ctx, fort, dt)`：完工混凝土墙写入 `Grid.dynamic` 动态阻挡（摧毁后解除并 `flow.invalidate()`）、地雷触发爆炸 + 溅射、铁丝网范围内减速敌方步兵、医疗帐篷与医疗兵范围治疗。\n12. **Vision**",
    "arch tick order",
)
s = rep(
    s,
    "命令类型包括 Move/Attack/Harvest/Build/Stop/Produce/AttackMove/Patrol/Return。",
    "命令类型包括 Move/Attack/Harvest/Build/Stop/Produce/AttackMove/Patrol/Return/CancelProduction（取消队尾并退款）。`core/Kinds.ts` 集中提供 `isStructureKind/isInfantryKind/isVehicleKind/isResourceKind/isCombatantKind/producerKindFor/canProduce`，替代散落的枚举区间判断（新增实体类型追加在 `EntityKind` 末尾）。",
    "arch simcontext",
)
s = rep(
    s,
    "- 场景包含：半球光 + 定向光（带阴影）、地形网格、实例化单位组、**摄影测量道具组**、**真实坦克组**、**写实建筑组**、迷雾平面、粒子、贴花、调试对象。",
    "- 场景包含：半球光 + 定向光（带阴影）、地形网格、实例化单位组、**摄影测量道具组**、**真实载具组**、**写实建筑/工事组**、迷雾平面、粒子、贴花、调试对象。",
    "arch renderer scene",
)
s = rep(
    s,
    "- `loadRealisticModels()` 异步加载 `soldier/worker/hero`、12 个道具与 2 辆坦克；`setPropLayout()` 注入与掩体共用的确定性布局。加载完成前保持程序化几何，加载失败也自动回退。",
    "- `loadRealisticModels()` 异步并发加载 `soldier/worker/hero` + 4 个职业变体、12 个道具、6 辆载具、5 栋建筑 + 5 件工事；`setPropLayout()` 注入与掩体共用的确定性布局；`setFaction()` 注入玩家阵营识别色。加载完成前保持程序化几何，加载失败也自动回退；重复调用（重开对局）直接复用已加载模型，不会重复创建渲染器。",
    "arch renderer load",
)
s = rep(
    s,
    "- 按 `EntityKind` 建立 `THREE.InstancedMesh` 批次（工人/士兵/坦克/英雄/主基地/兵营/工厂/晶体/能量节点/投射物，共 10 类），每批容量 `MAX_UNITS = 500`。500 单位时 draw call ≈ 单位类型数（< 12）。坦克与 HQ/兵营/工厂在对应 GLB 加载成功后隐藏实例化批次，改由 `VehicleRenderer`/`BuildingRenderer` 绘制。",
    "- 按 `EntityKind` 建立 `THREE.InstancedMesh` 批次（原有 10 类 + 4 个职业兵种 + 4 种载具 + 2 栋建筑 + 5 种工事，共 25 类），每批容量 `MAX_UNITS = 500`。500 单位时 draw call ≈ 单位类型数。载具与建筑/工事在对应 GLB 加载成功后隐藏实例化批次，改由 `VehicleRenderer`/`BuildingRenderer` 绘制。",
    "arch instanced",
)
s = rep(
    s,
    "- **载具替换**：真实 GLB 坦克就绪后调用 `units.setKindVisible(EntityKind.Tank,false)` 隐藏方块坦克批次；`VehicleRenderer` 只渲染 `EntityKind.Tank`，不会再被骨骼步兵渲染器重复绘制。",
    "- **载具替换**：`Renderer.loadRealisticModels()` 对每个载具类型检查玩家/敌方模型都存在后调用 `units.setKindVisible(kind,false)` 隐藏方块回退批次；`VehicleRenderer` 渲染 Tank/Ifv/Apc/Howitzer/Mlrs，不再被骨骼步兵渲染器重复绘制。",
    "arch vehicle hide",
)
s = rep(
    s,
    "- 玩家 `EntityKind.Tank` → `t64.glb`；敌方 → `bmpt.glb`（`unit.team` 判定）。\n- 每个实体一个 `THREE.Group`，首次创建时计算包围盒：长轴不在 Z 时旋转 90°，再按真实车宽 `TARGET_WIDTH=3.4` 统一缩放（不限制长度，保留坦克自身长宽比），并按包围盒最低点补偿贴地，避免履带埋进地形。",
    "- `VEHICLE_MODEL_BY_KIND`：Tank → 玩家 `t64.glb` / 敌方 `bmpt.glb`；Ifv → `ifv_bradley.glb`；Apc → `apc_stryker.glb`；Howitzer → `howitzer_d30.glb`；Mlrs → `mlrs_himars.glb`（`unit.team` 判定）。\n- 每个实体一个 `THREE.Group`，首次创建时计算包围盒：长轴不在 Z 时旋转 90°，再按各模型真实车宽（`MODEL_WIDTH`：t64/bmpt 3.4、bradley 3.47、stryker 3.06、d30 4.88、himars 2.57 m）统一缩放，并按包围盒最低点补偿贴地，避免履带/车轮埋进地形；模型缺失时该单位继续用实例化回退几何。",
    "arch vehicle renderer",
)
s = rep(
    s,
    "- HQ / 兵营 / 工厂使用 `assets/models/buildings/*.glb`（Blender 程序化生成，见 MANIFEST 第 3 节），每栋 7 个材质图元（约 7 次 draw call）。\n- `ModelLoader` 以 `building:*` 键加载；`BuildingRenderer` 首次见到实体时克隆模板，按包围盒统一缩放到建筑占地（`size.x * 1.7`），并按 `min.y` 补偿贴地，避免基座陷入地形。\n- `M_TeamAccent` 材质逐栋克隆后按队伍染色（玩家蓝 / 敌方红），低血量转橙色并提高自发光；选中时地面显示绿色环。",
    "- HQ / 兵营 / 工厂使用 `assets/models/buildings/*.glb`（Blender 程序化生成，见 MANIFEST 第 3 节），每栋 7 个材质图元（约 7 次 draw call）；补充集建筑 `outpost/medical_tent` 与工事 `barbed_wire/landmine/mg_nest/bunker/concrete_wall`（`assets/models/fortifications/*.glb`）走同一管线，共 10 种实体类型。\n- `ModelLoader` 以 `building:*` 键加载（工事同样归入 `buildings` 映射）；`BuildingRenderer` 首次见到实体时克隆模板，按包围盒缩放到 `size.x * 缩放系数`（原有三栋 1.7 倍放大，新增建筑/工事为真实米制 1:1），并按 `min.y` 补偿贴地，避免基座陷入地形。\n- `M_TeamAccent` 材质逐栋克隆后按队伍染色（`setFaction()`：联盟 = 玩家蓝/敌方红，部落 = 玩家红/敌方蓝），低血量转橙色并提高自发光；选中时地面显示绿色环。",
    "arch building renderer",
)
s = rep(
    s,
    "- `ModelLoader.ts` 以 `soldier/worker/hero`、`prop:*`、`vehicle:*`、`building:*` 四类键并发加载 GLB；`cloneModel()` 用 `SkeletonUtils.clone` 保留骨骼，静态道具/建筑直接克隆。\n- `AnimatedSoldierRenderer` 只对 `Worker/Soldier/Hero` 生效，坦克不再用士兵模型顶替。",
    "- `ModelLoader.ts` 以 `soldier/worker/hero`、`class:{medic,recon,gunner,sniper}`、`prop:*`、`vehicle:*`、`building:*`（含 5 件工事）共 35 个 GLB、6 路并发加载；`cloneModel()` 用 `SkeletonUtils.clone` 保留骨骼，静态道具/建筑直接克隆。`modelForKind()` 为步兵职业选择对应模型（缺失时回退 `soldier`）。\n- `AnimatedSoldierRenderer` 对 `isInfantryKind()`（工程兵/步兵/英雄/4 职业）生效，载具不再用士兵模型顶替。",
    "arch modelloader",
)
s = rep(
    s,
    "- `units.json`、`buildings.json`、`weapons.json`、`factions.json`、`maps/arena01.json` 定义单位/建筑/武器/阵营/地图数值。\n- `DataLoader.loadData()` 用 **zod** schema 校验后写入 `World` 的定义表，并按 `map.seed` 播种 `world.rng`。",
    "- `units.json`、`buildings.json`（含补充集建筑与 7 种工事）、`weapons.json`、`factions.json`、`maps/arena01.json`、`maps/arena02.json` 定义单位/建筑/武器/阵营/地图数值。\n- `DataLoader.loadData(world, mapId = 'arena01')` 用 **zod** schema 校验后写入 `World` 的定义表，按 `MAPS` 注册表选择地图并按 `map.seed` 播种 `world.rng`；`MAP_IDS` 供主菜单地图下拉使用。",
    "arch data",
)
s = rep(
    s,
    "| `Grid` | 256×256 网格、格宽 1、世界范围 [-128,128]；`heights` 高度图（正弦叠加 + 可播种噪声）、`blocked` 静态圆形障碍、`slope` 坡度缓存；`canBuild()` 校验坡度与占用。 |",
    "| `Grid` | 256×256 网格、格宽 1、世界范围 [-128,128]；`heights` 高度图（正弦叠加 + 可播种噪声）、`blocked` 静态圆形障碍、`dynamic` 运行时动态阻挡（混凝土墙，`setDynamicCircle()/clearDynamic()`）、`slope` 坡度缓存；`isBlocked()` 同时检查静态与动态阻挡，`canBuild()` 校验坡度与占用。 |",
    "arch grid",
)
s = rep(
    s,
    "- `BUILD_ORDER` 定义工人×5、兵营、步兵×4、战车工厂、坦克×2、步兵×6、坦克×4 的建造序列。",
    "- `BUILD_ORDER` 定义工人×5、兵营、步兵×4、医疗兵×1、战车工厂、坦克×2、步兵×6、机枪手×2、步兵战车×1、坦克×4 的建造序列；`producerKindFor()` 决定各兵种的生产建筑。",
    "arch ai",
)
s = rep(
    s,
    "- `Game.save()/load()` 由暂停菜单调用；读档后清空路径/命令/建造模式/复活队列，重置选择与编队，并 `vision.version++` 强制迷雾重绘。",
    "- `Game.save()/load()` 由暂停菜单调用；读档后清空路径/命令/建造模式/复活队列，重置选择与编队、重建导航网格（清除旧动态阻挡）、重置工事状态与流场、重建掩体点，并 `vision.version++` 强制迷雾重绘。",
    "arch save",
)
s = rep(
    s,
    "设置字段白名单（`quality`/`language`/`difficulty`/`volume`/`faction`）",
    "设置字段白名单（`quality`/`language`/`difficulty`/`volume`/`faction`/`mapId`）",
    "arch settings",
)
write(p, s)

# ============================== docs/BUILD.md ==============================
p = "docs/BUILD.md"
s = read(p)
s = rep(
    s,
    "   - `out/renderer/index.html` + `assets/*.js|css`（渲染进程，单 bundle 约 1.64 MB + CSS 约 5.8 kB）",
    "   - `out/renderer/index.html` + `assets/*.js|css`（渲染进程，单 bundle 约 1.70 MB + CSS 约 6.1 kB）",
    "build bundle",
)
s = rep(
    s,
    "   `out/renderer/assets/`（当前 123 个文件 / 150.33 MB）。electron-vite 不会自动复制非 import 的静态二进制，",
    "   `out/renderer/assets/`（当前 182 个文件 / 258.47 MB）。electron-vite 不会自动复制非 import 的静态二进制，",
    "build assets size",
)
s = rep(
    s,
    "   - 角色：`out/renderer/assets/models/{soldier,worker,hero}.glb`（`models/human/` 下的 `.blend` 源文件与中间 GLB 为开发专用，脚本会跳过，不进入安装包）",
    "   - 角色：`out/renderer/assets/models/{soldier,worker,hero,medic,recon,gunner,sniper}.glb`（`models/human/` 下的 `.blend` 源文件与中间 GLB 为开发专用，脚本会跳过，不进入安装包）",
    "build assets chars",
)
s = rep(
    s,
    "   - 载具：`out/renderer/assets/models/vehicles/{t64,bmpt}.glb`\n   - 建筑：`out/renderer/assets/models/buildings/{hq,barracks,factory}.glb`",
    "   - 载具：`out/renderer/assets/models/vehicles/*.glb`（15 个：t64/bmpt + 10 辆程序化 + HIMARS/D-30/Pantsir；运行时加载 t64/bmpt/ifv_bradley/apc_stryker/howitzer_d30/mlrs_himars）\n   - 建筑/工事：`out/renderer/assets/models/buildings/*.glb`（8 个）、`out/renderer/assets/models/fortifications/*.glb`（8 个）\n   - 补充集其它：`weapons/*.glb` 5 件支援武器、`fx_support/*.glb` 4 个 RGBA 特效（与并行应用的 weapons/fx 分目录并存）",
    "build assets more",
)
s = rep(
    s,
    "pnpm test          # Vitest：12 个单测文件，共 41 个单元测试全部通过",
    "pnpm test          # Vitest：13 个单测文件，共 56 个单元测试全部通过",
    "build test count",
)
s = rep(
    s,
    "`hero-benchmark.test.ts`（换弹/射击/技能 + 500 实体仿真基准）、`prop-layout.test.ts`（道具布局确定性/避让/掩体导出）。",
    "`hero-benchmark.test.ts`（换弹/射击/技能 + 500 实体仿真基准）、`prop-layout.test.ts`（道具布局确定性/避让/掩体导出）、`defilade-content.test.ts`（补充集数据/分类与生产规则、取消生产退款、混凝土墙/地雷/铁丝网/医疗帐篷/医疗兵/前哨基地、英雄 3D 俯仰瞄准、第二张地图）。",
    "build test coverage",
)
s = rep(
    s,
    "- 总览：`asset-pipeline/blend/AssetShowcase.blend`（实时 Blender 中打开）+ `screenshots/showcase/asset_showcase.png`（8 行 36 件 / 160 网格 / 约 430,298 三角形）。",
    "- 总览：`asset-pipeline/blend/AssetShowcase.blend`（实时 Blender 中打开）+ `screenshots/showcase/asset_showcase.png`（15 行 / 3 列 / 75 件 / 259 网格 / 约 868,687 三角形）；补充集管线与指标见 [`docs/DEFILADE_SET.md`](DEFILADE_SET.md)。",
    "build showcase",
)
s = rep(
    s,
    "- 许可汇总：`docs/ASSET_LICENSES.md`；自动审计：`docs/ASSET_AUDIT.md`（42 个 GLB，",
    "- 许可汇总：`docs/ASSET_LICENSES.md`；自动审计：`docs/ASSET_AUDIT.md`（132 个 GLB，",
    "build audit count",
)
s = rep(
    s,
    "- 载具：`src/renderer/assets/models/vehicles/{t64,bmpt}.glb`（Defilade 社区 MOD，非商业）。\n- 建筑：`src/renderer/assets/models/buildings/{hq,barracks,factory}.glb`（每栋 7 图元，程序化 PBR）。",
    "- 载具：`src/renderer/assets/models/vehicles/*.glb`（t64/bmpt 与 mlrs_himars/spaag_pantsir/howitzer_d30 为社区 MOD，非商业/署名授权；其余 10 辆为补充集程序化原创）。\n- 建筑/工事：`src/renderer/assets/models/buildings/*.glb`（hq/barracks/factory 每栋 7 图元；outpost/field_outpost/research/helipad/medical_tent 为补充集原创）、`fortifications/*.glb`（8 件补充集工事）。",
    "build artifacts vehicles",
)
write(p, s)

# ============================== docs/CONTROLS.md ==============================
p = "docs/CONTROLS.md"
s = read(p)
s = rep(
    s,
    "- 移动（清除建造模式）、停止 `S`、攻击 `A`\n- 建造兵营 / 建造战车工厂（点击后进入放置模式，再用右键在合法地形落点）\n- 生产工人 / 士兵 / 坦克（对应 HQ / 兵营 / 工厂）\n- 英雄切换 `Tab`",
    "- 指令组：移动（清除建造模式）、停止 `S`、攻击移动 `A`、取消生产（队列非空时出现，每次取消队尾一项并全额退款）\n- 建造 / 工事组：兵营、战车工厂、前哨基地、医疗帐篷、铁丝网、地雷、机枪阵地、掩体、混凝土墙（需要选中工程兵；点击进入放置模式，再用右键在合法地形落点，再次点击同一按钮取消）\n- 训练 / 生产组：工程兵（HQ）、步兵/医疗兵/侦察兵/机枪手/狙击手（兵营）、主战坦克/步兵战车/装甲输送车/牵引榴弹炮/多管火箭炮（战车工厂）\n- 英雄切换 `Tab`",
    "controls cmd card",
)
s = rep(
    s,
    "| **鼠标移动** | 水平位移改变英雄瞄准朝向（`heroYaw += mouseDX * 0.003`）；垂直位移改变镜头俯仰（`heroPitch`，仅视觉，范围 ±0.45 rad）。 |\n| **左键（按住）** | 射击：受武器冷却与弹药限制，在水平面按前方锥形命中最近敌人；弹药耗尽自动进入 1.8 秒换弹。 |",
    "| **鼠标移动** | 水平位移改变英雄瞄准朝向（`heroYaw += mouseDX * 0.003`）；垂直位移改变镜头与射击俯仰（`heroPitch`，范围 ±0.45 rad，参与 3D 射线命中）。 |\n| **左键（按住）** | 射击：受武器冷却与弹药限制，沿准星方向（yaw + pitch）做 3D 射线，命中圆柱半径内的最近敌人；弹药耗尽自动换弹（时长取 `weapons.json` 的 `rifle.reloadTime`，缺省 1.8 秒）。 |",
    "controls hero mouse",
)
s = rep(
    s,
    "| **R** | 手动换弹（1.8 秒，弹匣未满时）。 |",
    "| **R** | 手动换弹（弹匣未满时，时长同上）。 |",
    "controls R",
)
s = rep(
    s,
    "- 生产命令在入队时校验并扣除资源（队列最多 8 项）；人口满时队列暂停，建筑未完工时拒绝入队。\n- 用户可在主菜单选择难度（easy/normal/hard）、画质（low/medium/high）、音量与语言（中文/English）。",
    "- 生产命令在入队时校验并扣除资源（队列最多 8 项）；人口满时队列暂停，建筑未完工时拒绝入队，建筑类型不匹配时拒绝（兵营不能造坦克等）；`取消生产` 取消队尾一项并全额退款。\n- 用户可在主菜单选择地图（竞技场 01 / 河谷阵地 02）、难度（easy/normal/hard）、阵营（联盟/部落）、画质（low/medium/high）、音量与语言（中文/English）；阵亡/摧毁敌方主基地后可「再来一局」或返回主菜单。",
    "controls notes",
)
write(p, s)

# ============================== docs/DEFILADE_SET.md ==============================
p = "docs/DEFILADE_SET.md"
s = read(p)
s = rep(
    s,
    "6. **运行时接入**：新资产已进入资产库、总览、审计与 Godot 导入校验，但**未接入游戏玩法/建造菜单/模型加载器**\n   （`ModelLoader.ts` 仍只加载原有 `soldier/worker/hero`、12 道具、`t64/bmpt`、`hq/barracks/factory`、`weapons/{rifle,sniper,pistol}`、`fx/*`），\n   避免影响并行应用的改动与既有打包产物。",
    "6. **运行时接入范围（2026-12-17 第二轮已扩展）**：已接入 `ModelLoader.ts` 与渲染/玩法链路——\n   4 个职业变体（`Medic/Recon/Gunner/Sniper` 实体 + 兵营生产）、`outpost`/`medical_tent` 建筑、`barbed_wire`/`landmine`/`mg_nest`/`bunker`/`concrete_wall` 工事\n   （工事系统：动态阻挡/触发爆炸/减速/治疗/自动火力）、`ifv_bradley`/`apc_stryker`/`howitzer_d30`/`mlrs_himars` 4 辆载具（战车工厂生产）。\n   尚未接入玩法的资产：`field_outpost`/`research`/`helipad`、`supply_truck`/`ammo_truck`/`mbt_leopard`/`spaag_gepard`/`laser_aa`/`attack_heli`/`utility_heli`/`excavator`/`spaag_pantsir`、\n   5 件支援武器（`mg` 等仅模型）、4 个 `fx_support`、`camo_net`/`tank_trench`/`concrete_bunker`；详见 `docs/OPTIMIZATION.md`。",
    "defilade_set limitation 6",
)
s += """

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
"""
write(p, s)

# ============================== src/renderer/assets/models/MANIFEST.md ==============================
p = "src/renderer/assets/models/MANIFEST.md"
s = read(p)
s = rep(
    s,
    "- 运行期加载：这些新资产目前仅进入资产库 / 总览 / 审计 / Godot 校验，尚未接入 `ModelLoader.ts` 与游戏建造菜单。",
    "- 运行期加载（2026-12-17 第二轮更新）：4 个职业变体（`medic/recon/gunner/sniper.glb`）、`outpost/medical_tent`、`fortifications/{barbed_wire,landmine,mg_nest,bunker,concrete_wall}.glb`、`vehicles/{ifv_bradley,apc_stryker,howitzer_d30,mlrs_himars}.glb` 已接入 `ModelLoader.ts`、渲染器、命令卡建造/生产菜单与工事行为系统；其余资产仅进入资产库 / 总览 / 审计 / Godot 校验。",
    "manifest runtime note",
)
write(p, s)

# ============================== docs/DEFILADE_ANALYSIS.md ==============================
p = "docs/DEFILADE_ANALYSIS.md"
s = read(p)
s = rep(
    s,
    "  （补齐了 §6「工事：堑壕/雷区/铁丝网/机枪巢」的模型侧缺口；行为系统仍待接入）。",
    "  （补齐了 §6「工事：堑壕/雷区/铁丝网/机枪巢」的模型侧缺口；第二轮已将混凝土墙/地雷/铁丝网/机枪阵地/掩体接入行为系统）。",
    "defilade_analysis fort note",
)
write(p, s)

print("docs patched OK")
