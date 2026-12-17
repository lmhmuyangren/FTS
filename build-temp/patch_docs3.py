# -*- coding: utf-8 -*-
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


p = "README.md"
s = read(p)
s = rep(
    s,
    "| `pnpm build:win` | 上一轮交付已验证（`dist/RTS Shooter Setup 1.0.0.exe` 221.66 MB、`dist/RTS-Shooter-Portable.exe` 221.46 MB、`dist/win-unpacked/` 428.44 MB）；`package-win.mjs` 自动把 TEMP/TMP 指向项目内可写目录。本轮新增运行时资产后安装包体积会随嵌入的 GLB/贴图增长 |",
    "| `pnpm build:win` | **成功（本轮重新打包）**：`dist/RTS Shooter Setup 1.0.0.exe`（NSIS x64，288.83 MB）、`dist/RTS-Shooter-Portable.exe`（portable，288.63 MB）、`dist/win-unpacked/`（537 MB，`app.asar` 278.67 MB）；`package-win.mjs` 自动把 TEMP/TMP 指向项目内可写目录 |",
    "readme buildwin",
)
s = rep(
    s,
    "| 打包产物启动验证 | Playwright 直接启动 `dist/win-unpacked/RTS Shooter.exe`：asar 内 `soldier/hero/worker` 全部为真、12 个道具、`t64/bmpt`、`hq/barracks/factory` 全部加载成功，6 个骨骼动画单位、40 个道具实例、2 栋建筑正常渲染，HUD/进入对局正常 |",
    "| 打包产物启动验证 | Playwright 直接启动 `dist/win-unpacked/RTS Shooter.exe`（`build-temp/verify-packaged.mjs`）：asar 内 `soldier/hero/worker` 全部为真、`props=12`、`vehicles=[t64,bmpt,ifv_bradley,apc_stryker,howitzer_d30,mlrs_himars]`、`buildings=[hq,barracks,factory,outpost,medical_tent,barbed_wire,landmine,mg_nest,bunker,concrete_wall]` 全部加载成功；6 个骨骼动画单位、40 个道具实例、2 栋初始建筑正常渲染，HUD/进入对局正常 |",
    "readme packaged",
)
write(p, s)

p = "docs/BUILD.md"
s = read(p)
s = rep(
    s,
    "- 已验证产物：`dist/RTS Shooter Setup 1.0.0.exe`（NSIS x64 安装包，221.66 MB）、`dist/RTS-Shooter-Portable.exe`（portable，221.46 MB）、`dist/win-unpacked/RTS Shooter.exe`（428.44 MB 目录，`app.asar` 170.48 MB）。体积增长来自 MPFB2 真人角色（每变体 12.9–13.5 MiB，内嵌 30–32 张贴图）+ 武器/FX/建筑/载具 GLB 与文本贴图。\n- 打包后启动验证：Playwright 直接启动 `dist/win-unpacked/RTS Shooter.exe`（`build-temp/verify-packaged.mjs`），asar 内的角色（soldier/hero/worker）、12 个道具、t64/bmpt 坦克、hq/barracks/factory 建筑 GLB 与 PBR 贴图均加载成功，6 个骨骼动画单位、40 个道具实例与建筑正常渲染。",
    "- 已验证产物（2026-12-17 第二轮重新打包）：`dist/RTS Shooter Setup 1.0.0.exe`（NSIS x64 安装包，288.83 MB）、`dist/RTS-Shooter-Portable.exe`（portable，288.63 MB）、`dist/win-unpacked/RTS Shooter.exe`（537 MB 目录，`app.asar` 278.67 MB）。体积增长来自 MPFB2 真人角色与 4 个职业变体（每变体 12.9–13.5 MiB，内嵌 30–32 张贴图）+ 补充集 39 个 GLB（载具/建筑/工事/武器/FX）与文本贴图。\n- 打包后启动验证：Playwright 直接启动 `dist/win-unpacked/RTS Shooter.exe`（`build-temp/verify-packaged.mjs`），asar 内的角色（soldier/hero/worker）、12 个道具、6 辆载具（t64/bmpt/ifv_bradley/apc_stryker/howitzer_d30/mlrs_himars）、10 种建筑/工事 GLB 与 PBR 贴图均加载成功，6 个骨骼动画单位、40 个道具实例与初始建筑正常渲染。",
    "build win",
)
write(p, s)

p = "docs/OPTIMIZATION.md"
s = read(p)
s = rep(
    s,
    "| 资产审计 / Godot | 资产 GLB 未改动 | 沿用第一轮结果：审计 132 assets、Godot 132/132 ok |",
    "| Windows 打包 | `pnpm run build:win` | 成功：`RTS Shooter Setup 1.0.0.exe` 288.83 MB、`RTS-Shooter-Portable.exe` 288.63 MB、`win-unpacked` 537 MB（`app.asar` 278.67 MB） |\n| 打包产物启动验证 | `node build-temp/verify-packaged.mjs` | `soldier/hero/worker=true`、`props=12`、`vehicles=[ifv_bradley,t64,apc_stryker,howitzer_d30,mlrs_himars,bmpt]`、`buildings=[hq,barracks,factory,medical_tent,barbed_wire,outpost,landmine,mg_nest,bunker,concrete_wall]`、`vehiclesRendered=0`（开局无载具）、`buildingsRendered=2`、`animated=6`、`propInstances=40` |\n| 资产审计 / Godot | 资产 GLB 未改动 | 沿用第一轮结果：审计 132 assets、Godot 132/132 ok |",
    "opt packaged",
)
write(p, s)
print("ok")
