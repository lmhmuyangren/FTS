# RTS Shooter 开发、构建与打包指南

> 适用平台：Windows（打包脚本为 `--win --x64`）。项目使用 **pnpm 10.33.2**（由 `package.json` 的 `packageManager` 字段固定），请在项目根目录 `rts-game/` 下执行下列命令。

---

## 1. 环境准备

- **Node.js**：建议 20 LTS 或更高版本（Electron 31 / Vite 5 所需）。
- **pnpm 10.x**（仓库锁定 `pnpm@10.33.2`）：

```powershell
corepack enable
corepack prepare pnpm@10.33.2 --activate
# 或：npm install -g pnpm@10.33.2
```

- Windows 打包额外需要 electron-builder 的依赖（nsis / nsis-resources）。`build:win` 产出 x64 的 NSIS 安装包与 portable exe。
- 网络受限或 GitHub 直连失败时，可设置镜像环境变量（本项目已在受限环境验证通过）：
  ```powershell
  $env:ELECTRON_MIRROR='https://npmmirror.com/mirrors/electron/'
  $env:ELECTRON_BUILDER_BINARIES_MIRROR='https://npmmirror.com/mirrors/electron-builder-binaries/'
  # 若 NSIS 自检报“temp folder”，把 TEMP/TMP 指向项目内可写目录：
  $env:TEMP=(Join-Path (Get-Location) 'build-temp'); $env:TMP=$env:TEMP
  ```
  `electron-builder.yml` 已设置 `signAndEditExecutable: false` 以跳过代码签名工具解压（无开发者模式的 Windows 上符号链接创建会失败）。正式发布如需 Authenticode 签名，请改为 `true` 并配置证书。

---

## 2. 安装依赖

```powershell
pnpm install
```

### ⚠️ pnpm 10 的构建脚本审批

从 pnpm 10 开始，**依赖包的安装脚本（postinstall）默认不会执行**。本项目依赖 `electron`、`esbuild`（及 electron-builder 相关包）需要运行各自的构建/下载脚本才能正常工作（例如 electron 二进制下载、esbuild 平台二进制）。若安装后出现 `electron` 无法启动、`esbuild` 报 “You installed esbuild ... binary was not installed” 之类错误，请执行：

```powershell
pnpm approve-builds
```

该命令会列出等待审批的依赖（如 `electron`、`esbuild`、`@esbuild/win32-x64` 等）；用空格勾选后确认，随后重新运行：

```powershell
pnpm install
```

也可在项目根目录的 `pnpm-workspace.yaml` / `.npmrc` 中持久化允许列表（示例）：

```yaml
# pnpm-workspace.yaml
onlyBuiltDependencies:
  - electron
  - esbuild
```

> 审批只影响安装脚本的执行权限，不改变源码。

---

## 3. 常用脚本

`package.json` 中定义：

| 命令 | 作用 |
| --- | --- |
| `pnpm dev` | 启动 `electron-vite dev`：开发模式（热更新、加载 `VITE_DEV_SERVER_URL`） |
| `pnpm build` | `tsc --noEmit && electron-vite build && node tools/build/copy-assets.mjs`：类型检查 → 构建三入口 → 复制 GLB/贴图到 `out/renderer/assets/` |
| `pnpm build:win` | `pnpm run build && node tools/build/package-win.mjs`：先执行完整构建（含资产复制），再由包装器设置可写临时目录并生成 Windows x64 安装包 |
| `pnpm assets:viewer` | 启动 PlayCanvas 本地资产检视器（`http://localhost:4174/tools/playcanvas-viewer/index.html`） |
| `pnpm typecheck` | `tsc --noEmit`，仅类型检查 |
| `pnpm test` | `vitest run`，运行单元测试 |
| `pnpm test:watch` | `vitest` 监听模式 |
| `pnpm lint` | `eslint src tests --ext .ts,.tsx` |
| `pnpm format` | Prettier 格式化 `src/**/*.{ts,tsx}` |
| `pnpm e2e` | `playwright test`，Electron 端到端冒烟测试（需要先构建出 `out/main/index.js`） |

---

## 4. 开发流程

```powershell
# 1) 安装并审批构建脚本
pnpm install
pnpm approve-builds   # 勾选 electron / esbuild 后确认
pnpm install

# 2) 启动开发模式（Electron 窗口，热更新）
pnpm dev

# 3) 编码时持续检查
pnpm typecheck
pnpm lint
pnpm test
```

开发模式下 `src/main/index.ts` 通过 `process.env.VITE_DEV_SERVER_URL` 判断加载 dev server；生产模式加载 `out/renderer/index.html`。

**客户端热更新说明**：`pnpm dev` 由 electron-vite 启动，渲染进程支持 Vite HMR；主进程与 preload 的改动会由 electron-vite 监听并触发重启/重载。生产构建（`pnpm build` / `pnpm build:win`）后的 `out/` 产物不会自动热更新，需要重新执行构建。

---

## 5. 生产构建

```powershell
pnpm build
```

该命令依次执行：

1. `tsc --noEmit`：全量类型检查，**零错误**才继续。
2. `electron-vite build`：产出三入口：
   - `out/main/index.js`（主进程，约 6.8 kB）
   - `out/preload/index.js`（preload，约 1.6 kB）
   - `out/renderer/index.html` + `assets/*.js|css`（渲染进程，单 bundle 约 1.73 MB + CSS 约 6.6 kB）
3. `node tools/build/copy-assets.mjs`：把 `src/renderer/assets/` 下的 GLB 与 PBR 贴图复制到
   `out/renderer/assets/`（当前 **183 个文件 / 139.43 MB**）。electron-vite 不会自动复制非 import 的静态二进制，
   漏掉这一步会在打包后出现「模型加载失败 → 回退方块」。
   - 角色：`out/renderer/assets/models/{soldier,worker,hero,medic,recon,gunner,sniper}.glb`（`models/human/` 下的 `.blend` 源文件与中间 GLB 为开发专用，脚本会跳过，不进入安装包）；运行时 GLB 内嵌贴图已由 `tools/optimize_runtime_glbs.py` 重编码（见 §8），单角色约 4 MB
   - 道具：`out/renderer/assets/models/props/*.glb`（12 个 Poly Haven CC0 + `supply_crate.glb`）与 `out/renderer/assets/models/prop_Prop_*.glb`（6 个 v4 旧版占位道具），共 19 个
   - 武器 / FX：`out/renderer/assets/models/weapons/*.glb`（8 个：并行应用 3 个 + 补充集 5 件支援武器）、`out/renderer/assets/models/fx/*.glb`（6 个；质量问题见 `docs/ASSET_REVIEW.md` §2）、`fx_support/*.glb`（4 个 RGBA 特效）
   - 载具：`out/renderer/assets/models/vehicles/*.glb`（15 个：t64/bmpt + 10 辆程序化 + HIMARS/D-30/Pantsir；运行时全部 15 个模型在首屏加载）
   - 建筑/工事：`out/renderer/assets/models/buildings/*.glb`（8 个）、`out/renderer/assets/models/fortifications/*.glb`（8 个）
   - 贴图：`out/renderer/assets/textures/pbr/*`、`out/renderer/assets/textures/character/*`（含 `camo_hero_albedo.png`、`camo_worker_albedo.png`、`boots_dark_albedo.png`）

> 运行时 GLB 贴图优化：`python tools/optimize_runtime_glbs.py`（Pillow）扫描 `src/renderer/assets/models/`，
> 把不透明 PNG 重编码为 JPEG q90、带 alpha 的 PNG 保留 alpha 并限制长边 512、超尺寸 JPEG 缩到 512；
> **只改写 GLB 中图片的 bufferView**，几何/UV/材质/动画 buffer 不变。首次运行把原文件备份到
> `build-temp/glb-backup-pre-opt/`（210 MB）。实测 66 个文件的内嵌贴图 151.19 MB → 26.33 MB，`models/` 324 MB → 201 MB。脚本显式跳过并行应用只读的 `weapons/{rifle,sniper,pistol}.glb`（不修改它们）。

构建产物目录：`rts-game/out/`。可用下列命令自检：

```powershell
Get-ChildItem out/renderer/assets -Recurse -File | Measure-Object -Property Length -Sum
Test-Path out/renderer/assets/models/vehicles/t64.glb
```

---

## 6. Windows 打包

```powershell
pnpm build:win
```

- 等价于 `pnpm run build && node tools/build/package-win.mjs`。
- `package-win.mjs` 会先把 `TEMP`/`TMP` 指向项目内 `build-temp/tmp`，再调用 `electron-builder --win --x64`；
  这是为了绕开「生成 NSIS 卸载器时系统临时目录不可写」导致的 `Exit code: null`（本次交付复现并修复）。
- 配置文件：`electron-builder.yml`（应用 id、图标、目标格式等）。
- 已验证产物（2026-12-17 第三轮重新打包）：`dist/RTS-Shooter-Setup-0.1.0.exe`（NSIS x64 安装包，**169.75 MB**）、`dist/RTS-Shooter-Portable-0.1.0.exe`（portable，**169.56 MB**）、`dist/win-unpacked/RTS Shooter.exe`（418 MB 目录，`app.asar` 159.67 MB）。第二轮为 288.83 MB——体积下降来自 `tools/optimize_runtime_glbs.py` 对运行时 GLB 内嵌贴图的重编码（66 个自有文件贴图 151.19 MB→26.33 MB；并行应用只读的 3 个武器 GLB 原样保留）。
- 打包后启动验证：Playwright 直接启动 `dist/win-unpacked/RTS Shooter.exe`（`build-temp/verify-packaged.mjs`），asar 内的角色（soldier/hero/worker）、19 个道具、15 辆载具、19 种建筑/工事、6 武器、9 个 FX 共 75 个模型全部加载成功；6 个骨骼动画单位、40 个道具实例、2 栋初始建筑正常渲染，`drawCalls=198`（中画质直接渲染真实统计）。
- macOS / Linux 打包**未验证**（当前仅提供 `--win --x64` 脚本与配置）。

---

## 7. 测试

```powershell
pnpm test          # Vitest：14 个单测文件，共 69 个单元测试全部通过
pnpm e2e           # Playwright：7 项 Electron 冒烟测试（需先 pnpm build）
node build-temp/play-session.mjs   # 模拟真人游玩（真实鼠标/键盘，45 项检查；默认硬件 GPU，PLAY_SOFT=1 强制 SwiftShader）
node build-temp/verify-defilade-runtime.mjs   # 75 个模型 / 全建筑工事载具渲染 + 取消生产退款验证
```

单元测试覆盖：`ecs.test.ts`（实体增删/槽位复用/容量/指定 id）、`rng.test.ts`（确定性/状态恢复/范围）、`damage.test.ts`（伤害矩阵）、`astar.test.ts`（直线/绕障/不可达）、`flowfield.test.ts`（距离场/缓存/方向）、`harvest.test.ts`（采集结算）、`save.test.ts`（快照往返 + RNG/队列/英雄状态）、`systems.test.ts`（掩体/伤员救援）、`construction.test.ts`（建造流程/生产门控/入队扣费）、`settings-fog.test.ts`（设置规范化/迷雾三态）、`hero-benchmark.test.ts`（换弹/射击/技能 + 500 实体仿真基准）、`prop-layout.test.ts`（道具布局确定性/避让/掩体导出）、`defilade-content.test.ts`（补充集数据/分类与生产规则、取消生产退款、混凝土墙/地雷/铁丝网/医疗帐篷/医疗兵/前哨基地、英雄 3D 俯仰瞄准、第二张地图）、`expansion.test.ts`（第三轮：空军飞行/直升机坪/被动收入/治疗光环/伪装网/坦克壕沟/迫击炮/空袭信标/英雄手雷/坦克炮弹投射物回归 + 模型加载表）。

E2E（`tests/e2e/smoke.spec.ts`）覆盖：启动→开始对局→HUD、框选并下令（断言单位位移）、Tab 英雄模式、500 单位 drawcall ≤200（中画质直接渲染后统计真实 draw call）、ESC 暂停/恢复、摧毁敌方基地触发胜利并返回主菜单、设置写回主进程。

> `vitest.config.ts` 已把测试收集范围限定为 `tests/unit/**/*.test.ts`；E2E 由 Playwright 配置（`playwright.config.ts`，`testDir: ./tests/e2e`）单独运行。E2E 在无物理 GPU 的容器/CI 中通过 `--no-sandbox` + SwiftShader 软件渲染 WebGL，测试内已自动配置，并把 `userData` 隔离到 `test-results/electron-user-data`。

---

## 8. 资产生成与检视（可复现）

所有模型都由仓库内脚本生成，不依赖手工拖拽。工具链统一使用本机安装的
**Blender 5.3.1**：`D:\Program Files\Blender Foundation\Blender 5.3\blender.exe`（旧便携版 4.5.5 已停用）。
详细规格、指标与证据见 [`asset-pipeline/README.md`](../asset-pipeline/README.md)。

```powershell
$bl = 'D:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$env:TEMP = (Join-Path (Get-Location) 'build-temp\blender-temp'); $env:TMP = $env:TEMP
New-Item -ItemType Directory -Force $env:TEMP | Out-Null

# 0) 下载 Poly Haven CC0 资产与 PlayCanvas 引擎（已入库，可跳过）
node --use-system-ca tools/assets/fetch_assets.mjs polyhaven
node --use-system-ca tools/assets/fetch_assets.mjs playcanvas

# 1) 新 PBR 资产：SM_SupplyCrate（LOD0/1/2 + 碰撞 + 7 张 1024 烘焙贴图 + GLB/FBX + Cycles 渲染）
& $bl -b -t 6 --python tools/blender/generate_supply_crate.py
& $bl -b -t 6 --python tools/blender/render_supply_crate.py

# 2) 角色：MPFB2 真人肉体 -> UAL1 动捕重定向 -> 工装与战术穿戴 -> PBR 导出 -> LOD/FBX/碰撞
$env:BLENDER_USER_RESOURCES = (Join-Path (Get-Location) 'build-temp\mpfb-resources')  # 仅 MPFB 步骤需要
& $bl -b -t 6 --python tools/blender/generate_human_mpfb.py    # 肉体 + 工装 + 骨架（soldier_human / soldier_rigged）
& $bl -b -t 6 --python tools/blender/human_retarget.py          # 12 段动捕重定向烘焙
& $bl -b -t 6 --python tools/blender/add_clothing.py            # 83 件穿戴 -> 9 个 Gear_* 合并蒙皮网格 + 身体遮罩
& $bl -b -t 6 --python tools/blender/finalize_human.py          # 导出 soldier.glb / hero.glb / worker.glb
& $bl -b -t 6 --python tools/blender/export_character_lods.py   # LOD1/LOD2 + FBX + 胶囊碰撞
& $bl -b -t 6 --python tools/blender/render_human_preview.py -- --src src/renderer/assets/models/soldier.glb --out screenshots/final_human --prefix soldier --views front,threeq,back,head --res 800x1060 --samples 24

# 3) 既有资产生成脚本（保留，可重跑）
& $bl -b -t 6 --python tools/blender/generate_buildings.py      # HQ/兵营/工厂（3 栋，7 图元/栋）
& $bl -b -t 6 --python tools/blender/convert_props.py           # Poly Haven 道具 -> GLB（12 个）
& $bl -b -t 6 --python tools/blender/upgrade_legacy_props.py    # 6 个旧版占位道具 v4（重烘焙 PBR + 24 张审阅图）
& $bl -b -t 6 --python tools/blender/build_showcase.py          # 总览 8 行 36 件（含武器 3 / FX 6）-> AssetShowcase.blend + PNG（save_version=0）

# 4) 运行时 GLB 贴图优化（可选；已执行并入库，原文件备份在 build-temp/glb-backup-pre-opt/）
python tools/optimize_runtime_glbs.py

# 5) 审计 + Godot 4.5.1 导入验证
python tools/audit_assets.py
python tools/godot_verify/sync_assets.py
& 'C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\tools\godot\Godot_v4.5.1-stable_win64_console.exe' --headless --path tools/godot_verify --import
python tools/godot_verify/verify_glb_report.py

# 6) 独立检视器（PlayCanvas 2.24.4，本地引擎副本）
pnpm assets:viewer
# 浏览器打开 http://localhost:4174/tools/playcanvas-viewer/index.html
```

实时 Blender 展示（不关闭窗口）：

```powershell
# 方式 A：直接启动实时窗口打开最新 AssetShowcase.blend 并应用取景脚本（不改动/保存文件）
Start-Process $bl -ArgumentList '"<repo>\asset-pipeline\blend\AssetShowcase.blend" --python "<repo>\tools\blender\live_showcase_view.py"'
# 方式 B：启动 9876 端口 MCP 服务（blender_mcp），通过 MCP 在已打开窗口执行 build_showcase.py
python tools/blender/start_mcp_server.py
```

> 注意：`AssetShowcase.blend` 已由 `build_showcase.py` 原生导入武器 3 与 FX 6；不要对当前文件运行另一应用的
> `extend_showcase_gear.py`（其 `import_glb` 判断 bug 会把全场景对象吞进 `SHOWCASE_FX` 且清理逻辑会删对象，详见 `docs/ASSET_REVIEW.md` §2.3）。

产物与来源：

- 角色：`src/renderer/assets/models/{soldier,worker,hero}.glb`（MPFB2 肉体 + 工装 + 9 个 `Gear_*` 穿戴网格，53 骨骼 / 18 材质 / 30–32 贴图 / 12 段动捕，43,534 tris）；LOD/FBX/碰撞在 `asset-pipeline/models/characters/`（LOD1 23,064 / LOD2 10,781 / 胶囊 256 tris）。
- 旧版占位道具 v4：`src/renderer/assets/models/prop_Prop_*.glb`（6 个，1 材质 / 3 贴图 / TANGENT / UV 0–1 / z=0），指标 `asset-pipeline/legacy_props_metrics.json`。
- 新资产：`asset-pipeline/models/SM_SupplyCrate.glb/.fbx`（LOD0 5,232 / LOD1 2,354 / LOD2 836 / 碰撞 12 tris，GLB 内合计 8,434 tris，ORM 打包，UV 无重叠）；源文件 `asset-pipeline/blend/SM_SupplyCrate.blend`。
- 总览：`asset-pipeline/blend/AssetShowcase.blend`（实时 Blender 中打开）+ `screenshots/showcase/asset_showcase.png`（15 行 / 3 列 / 75 件 / 259 网格 / 约 868,687 三角形）；补充集管线与指标见 [`docs/DEFILADE_SET.md`](DEFILADE_SET.md)。
- 道具：`src/renderer/assets/models/props/*.glb` + `manifest.json`（12 个，Poly Haven CC0）。
- 武器 / FX：`src/renderer/assets/models/weapons/*.glb`（3）、`fx/*.glb`（6）——并行应用产出，已纳入审计/Godot/打包，质量缺陷见 `docs/ASSET_REVIEW.md` §2。
- 载具：`src/renderer/assets/models/vehicles/*.glb`（t64/bmpt 与 mlrs_himars/spaag_pantsir/howitzer_d30 为社区 MOD，非商业/署名授权；其余 10 辆为补充集程序化原创）。
- 建筑/工事：`src/renderer/assets/models/buildings/*.glb`（hq/barracks/factory 每栋 7 图元；outpost/field_outpost/research/helipad/medical_tent 为补充集原创）、`fortifications/*.glb`（8 件补充集工事）。
- 贴图：`src/renderer/assets/textures/pbr/`（28 张 CC0）、`textures/character/`（程序化 + 派生迷彩/靴子主色）、`textures/legacy/`（v4 道具烘焙贴图）。
- 许可汇总：`docs/ASSET_LICENSES.md`；自动审计：`docs/ASSET_AUDIT.md`（133 个 GLB，直接打印到终端时中文可能受控制台编码影响，建议用 `-Encoding UTF8` 读取或加 `--out` JSON）；逐项审阅与并行应用问题清单：`docs/ASSET_REVIEW.md`；逐项来源：`src/renderer/assets/models/MANIFEST.md`。

> 脚本里的 `convert_props.py` 会先复制 multi-user mesh 再减面，避免
> `Modifiers cannot be applied to multi-user data`。`fir_tree_01` 因源模型约 700 万面被跳过。
> 载具模型仅用于非商业 Demo；商业发行前必须替换或取得书面授权。
> 当前终端的 `Get-Content` 若显示中文乱码，请加 `-Encoding UTF8`；新脚本统一为 UTF-8 / 纯 ASCII。

---

## 9. 常见问题

- **`pnpm dev` 启动报 electron 找不到**：先执行 `pnpm approve-builds` 允许 electron 安装脚本，再 `pnpm install`。
- **esbuild 平台二进制缺失**：同上，允许 `@esbuild/*` 构建脚本后重装。
- **`build:win` 在 NSIS 阶段报 `Exit code: null. Command failed: ...Setup...exe` 或 “temp folder”**：这是 electron-builder 生成卸载器时在受限环境执行安装器被拦截/临时目录不可写。`tools/build/package-win.mjs` 已自动把 `TEMP`/`TMP` 指向 `build-temp/tmp`；若仍失败，可手动执行：
  ```powershell
  New-Item -ItemType Directory -Force build-temp\tmp | Out-Null
  $env:TEMP=(Join-Path (Get-Location) 'build-temp\tmp'); $env:TMP=$env:TEMP
  pnpm exec electron-builder --win --x64
  ```
- **WebGL 上下文丢失**：渲染器监听 `webglcontextlost`，会暂停仿真与渲染；等待 `webglcontextrestored` 自动重建迷雾/粒子/后处理资源。
- **存档位置**：Electron 模式下位于 `app.getPath('userData')/saves/*.json`（存档名正则 `^[A-Za-z0-9_-]{1,64}$`）；非 Electron 环境回退 `localStorage`（`rts-save-*` 前缀）。设置写入 `userData/settings.json`，日志写入 `userData/logs/renderer.log`。
