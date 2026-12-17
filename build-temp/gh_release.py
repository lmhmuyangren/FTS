# -*- coding: utf-8 -*-
"""Create GitHub Release v0.1.0 for lmhmuyangren/FTS and upload runnable Windows assets.

Token is read from the local git credential helper (never printed).
Usage: python build-temp/gh_release.py
"""
import json
import os
import ssl
import subprocess
import sys
import urllib.error
import urllib.request

REPO = "lmhmuyangren/FTS"
TAG = "v0.1.0"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def get_token():
    out = subprocess.check_output(
        ["git", "credential", "fill"],
        input=b"protocol=https\nhost=github.com\npath=lmhmuyangren/FTS.git\n\n",
        cwd=ROOT,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"},
    ).decode("utf-8", "replace")
    for line in out.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("no github credential found")


TOKEN = get_token()
HEADERS = {
    "Authorization": "Bearer " + TOKEN,
    "Accept": "application/vnd.github+json",
    "User-Agent": "rts-shooter-release-script",
    "X-GitHub-Api-Version": "2022-11-28",
}


def api(method, url, data=None, headers=None):
    hdrs = dict(HEADERS)
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, context=CTX, timeout=120) as r:
            body = r.read()
            return r.status, (json.loads(body.decode("utf-8")) if body else None)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        return e.code, body


BODY = """# RTS Shooter v0.1.0

3D RTS + 英雄越肩射击（TypeScript + Three.js + Electron）首个可运行版本。

## 下载（Windows x64）

| 文件 | 大小 | 说明 |
|---|---|---|
| `RTS-Shooter-Setup-0.1.0.exe` | 169.75 MB | NSIS 安装包：选择安装目录，创建桌面与开始菜单快捷方式 |
| `RTS-Shooter-Portable-0.1.0.exe` | 169.56 MB | 便携版：双击直接运行，无需安装 |

> 安装包未做代码签名，Windows SmartScreen 提示「已保护你的电脑」时选择「更多信息 → 仍要运行」。

SHA-256：

```
94de79b66c85291a0fc444c6870a54607734dfe3bf3c166c2ab77dc880ac1582  RTS-Shooter-Setup-0.1.0.exe
0dcfc446be3f54d79641cfe0c8bf8234f39bf7fff08b6d418ca9ee05d7faf3da  RTS-Shooter-Portable-0.1.0.exe
```

## 本版本内容

- **全部模型已入库，且每个模型都是单独的文件**：
  - 运行时模型 75 个 GLB：`src/renderer/assets/models/`（角色 7、道具 19、载具 15、建筑 8、工事 8、武器 8、特效 9、空袭信标 1）
  - 管线模型 56 个 GLB（LOD0/LOD1/LOD2 + `-col` 碰撞）+ 41 个 FBX：`asset-pipeline/models/`
  - 建模源 `.blend`：`asset-pipeline/blend/`（仅 3 个 >100 MB 的总览文件未入库）
- **Defilade 资产补充集 39 个 GLB 全部接入玩法**：野战哨所、研究所、直升机坪、补给/弹药卡车、挖掘机、豹2、格帕德、激光防空、Pantsir、武装/通用直升机、5 件支援武器（机枪/RPG/手雷/迫击炮阵地/ATGM 阵地）、4 个 FX（空袭信标/烟幕/冲击波环/高清爆炸）、伪装网、坦克壕沟、混凝土掩体、4 个职业变体。
- **加载与画质优化**：75 个模型在首屏加载遮罩期间约 2 秒全部加载（加载期暂停渲染）；运行时 GLB 贴图重编码（内嵌贴图 151 MB → 26 MB）；画布 MSAA、各向异性过滤、默认镜头拉近、迷雾调亮、圆形粒子贴图。
- **重要修复**：`HealthSystem` 同帧销毁投射物导致所有投射物武器零伤害；中画质下英雄越肩相机不生效；命令卡 6 页签（指令/建筑/工事/步兵/载具/空军）；英雄 G 手雷；武器模型按右手骨骼对齐。
- **验证**：单元测试 14 文件 69 项通过；Playwright E2E 7/7；模拟真人游玩 45/45；资产审计 133、Godot 导入 133/133；打包产物 75 个模型全部加载。

## 运行环境

- Windows 10/11 x64（显卡支持 WebGL2；已在 AMD Radeon 核显 / D3D11 实测）。
- 从源码运行：`pnpm install && pnpm dev`（或 `pnpm build:win` 重新打包）。
"""

ASSETS = [
    ("dist/RTS-Shooter-Setup-0.1.0.exe", "RTS-Shooter-Setup-0.1.0.exe"),
    ("dist/RTS-Shooter-Portable-0.1.0.exe", "RTS-Shooter-Portable-0.1.0.exe"),
]


def main():
    status, data = api("POST", f"https://api.github.com/repos/{REPO}/releases", data=json.dumps({
        "tag_name": TAG,
        "target_commitish": "main",
        "name": "RTS Shooter v0.1.0",
        "body": BODY,
        "draft": False,
        "prerelease": False,
    }).encode("utf-8"), headers={"Content-Type": "application/json"})
    if status == 422:
        print("release exists? fetching by tag")
        status, data = api("GET", f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}")
    if status not in (200, 201) or not isinstance(data, dict):
        print("CREATE RELEASE FAILED", status, data if isinstance(data, str) else str(data)[:500])
        sys.exit(1)
    rid = data["id"]
    print("RELEASE", rid, data.get("html_url"), "tag", data.get("tag_name"))

    existing = {a["name"]: a["id"] for a in data.get("assets", [])}
    for rel, name in ASSETS:
        path = os.path.join(ROOT, rel)
        if not os.path.isfile(path):
            print("MISSING ASSET FILE", path)
            sys.exit(1)
        if name in existing:
            api("DELETE", f"https://api.github.com/repos/{REPO}/releases/assets/{existing[name]}")
        size = os.path.getsize(path)
        print(f"UPLOAD {name} ({size / 1048576:.2f} MB) ...")
        with open(path, "rb") as f:
            body = f.read()
        st, res = api("POST", f"https://uploads.github.com/repos/{REPO}/releases/{rid}/assets?name={name}",
                      data=body, headers={"Content-Type": "application/octet-stream"})
        if st not in (200, 201):
            print("UPLOAD FAILED", name, st, res if isinstance(res, str) else str(res)[:300])
            sys.exit(1)
        print("  OK", res.get("name"), res.get("size"), res.get("browser_download_url"))

    st, rel_data = api("GET", f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}")
    if st == 200:
        print("FINAL", rel_data.get("html_url"), "assets:")
        for a in rel_data.get("assets", []):
            print("  -", a["name"], a["size"], a["browser_download_url"])


if __name__ == "__main__":
    main()
