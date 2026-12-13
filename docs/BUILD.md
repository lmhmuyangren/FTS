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
| `pnpm build` | `tsc --noEmit && electron-vite build`：先类型检查，再构建 main / preload / renderer 三个入口到 `out/` |
| `pnpm build:win` | `electron-vite build && electron-builder --win --x64`：构建并生成 Windows x64 安装包（配合 `electron-builder.yml`） |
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

**客户端热更新说明**：仅对 `src/preload/` 的改动会由 client-plugin HMR 接收器在页面内热重载（前提是 `pnpm run dev:web` 正在运行）；对 `src/main/`、`src/renderer/` 与 `packages/` 普通代码的修改需要重新构建对应 Web 产物并刷新窗口才会生效。

---

## 5. 生产构建

```powershell
pnpm build
```

该命令依次执行：

1. `tsc --noEmit`：全量类型检查，**零错误**才继续。
2. `electron-vite build`：产出三入口：
   - `out/main/index.js`（主进程，约 4.9 kB）
   - `out/preload/index.js`（preload，约 1.3 kB）
   - `out/renderer/index.html` + `assets/*.js|css`（渲染进程，单 bundle 约 1.4 MB）

构建产物目录：`rts-game/out/`。

---

## 6. Windows 打包

```powershell
pnpm build:win
```

- 等价于 `electron-vite build && electron-builder --win --x64`。
- 配置文件：`electron-builder.yml`（应用 id、图标、目标格式等）。
- 产物默认位于 `rts-game/dist/`（nsis 安装包或 win-unpacked 目录，具体取决于配置）。
- macOS / Linux 打包**未验证**（当前仅提供 `--win --x64` 脚本与配置）。

---

## 7. 测试

```powershell
pnpm test          # Vitest：7 个单测文件，共 21 个单元测试全部通过
pnpm e2e           # Playwright：Electron 冒烟（需先 pnpm build）
```

单元测试覆盖：`ecs.test.ts`（实体增删/槽位复用/容量/指定 id）、`rng.test.ts`（确定性/状态恢复/范围）、`damage.test.ts`（伤害矩阵）、`astar.test.ts`（直线/绕障/不可达）、`flowfield.test.ts`（距离场/缓存/方向）、`harvest.test.ts`（采集结算）、`save.test.ts`（快照往返 + RNG 状态）。

> `vitest.config.ts` 已把测试收集范围限定为 `tests/unit/**/*.test.ts`，因此 `pnpm test` 只跑 21 个单元测试；E2E 由 Playwright 配置（`playwright.config.ts`，`testDir: ./tests/e2e`）单独运行。E2E 在无物理 GPU 的容器/CI 中通过 `--no-sandbox` + SwiftShader 软件渲染 WebGL，测试内已自动配置。

---

## 8. 常见问题

- **`pnpm dev` 启动报 electron 找不到**：先执行 `pnpm approve-builds` 允许 electron 安装脚本，再 `pnpm install`。
- **esbuild 平台二进制缺失**：同上，允许 `@esbuild/*` 构建脚本后重装。
- **WebGL 上下文丢失**：渲染器监听 `webglcontextlost`，会暂停渲染；刷新窗口或等待 `webglcontextrestored` 自动重建资源。
- **存档位置**：Electron 模式下位于 `app.getPath('userData')/saves/*.json`（存档名正则 `^[A-Za-z0-9_-]{1,64}$`）；非 Electron 环境回退 `localStorage`（`rts-save-*` 前缀）。
