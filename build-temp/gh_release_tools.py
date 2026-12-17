# -*- coding: utf-8 -*-
"""Create GitHub Release 'dev-tools-2026-12-17' with dsh/tools archives (Blender/Godot/blender-mcp addon).

Token is read from the local git credential helper (never printed to stdout).
"""
import json
import os
import ssl
import subprocess
import sys
import urllib.error
import urllib.request

REPO = "lmhmuyangren/FTS"
TAG = "dev-tools-2026-12-17"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DSH_TOOLS = os.path.abspath(os.path.join(ROOT, "..", "tools"))
UPLOAD = os.path.join(ROOT, "build-temp", "tools-upload")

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


def api(method, url, body=None, headers=None):
    hdrs = dict(HEADERS)
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, context=CTX, timeout=120) as r:
            raw = r.read()
            return r.status, (json.loads(raw.decode("utf-8")) if raw else None)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


BODY = """# 开发工具备份（dsh/tools）

`dsh/tools` 下的第三方开发工具原样归档（Blender 便携版 + MPFB2 扩展、Godot 4.5.1、blender-mcp 插件）。

| 附件 | 大小 | 说明 |
|---|---|---|
| `blender-4.5.5-windows-x64.zip` | 398.9 MB | Blender 4.5.5 便携版官方压缩包原文件（`dsh/tools` 原始下载，未改动） |
| `blender-4.5.5-windows-x64-with-mpfb.zip` | 457.1 MB | 解压后的 `blender/blender-4.5.5-windows-x64/` 目录完整打包（含已安装的 `4.5/extensions/user_default/mpfb` 扩展），解压即用 |
| `godot-4.5.1-stable-win64.zip` | 76.9 MB | Godot 4.5.1 主程序 + 控制台程序（`godot/` 目录） |
| `blender_mcp_addon.py` | 385 KB | mcp-for-blender（原 blender-mcp）Blender 插件，GPL-3.0-or-later，© 2025 Siddharth Ahuja；仓库内副本 `tools/blender-mcp/blender_mcp_addon.py` |

SHA-256：

```
0674f9ce87d65d35015645a24dd0a3221f93b95d81a5b2be72c49991f32f23af  blender-4.5.5-windows-x64.zip
27c4cd501b7ee1f3a1862b2ffe80c1785a59e236e3f2d69652c5a2caaa016b3c  blender-4.5.5-windows-x64-with-mpfb.zip
3c322702f709ff031ccd938622ccd295a7adcc00293d5e1daad0b4de72407aa1  godot-4.5.1-stable-win64.zip
ad98efe466525b3df9bf6c296cfca6eb40e73c703ae523bae6948cbe29ee9dee  blender_mcp_addon.py
```

> 这些是可执行文件/压缩包（最大 457 MB），超出 GitHub 单文件 100 MB 限制，因此作为 Release 附件备份，不进 git 对象库。
> 项目主程序可运行版本见 [v0.1.0](https://github.com/lmhmuyangren/FTS/releases/tag/v0.1.0)。
"""

ASSETS = [
    (os.path.join(DSH_TOOLS, "blender-4.5.5-windows-x64.zip"), "blender-4.5.5-windows-x64.zip"),
    (os.path.join(UPLOAD, "blender-4.5.5-windows-x64-with-mpfb.zip"), "blender-4.5.5-windows-x64-with-mpfb.zip"),
    (os.path.join(UPLOAD, "godot-4.5.1-stable-win64.zip"), "godot-4.5.1-stable-win64.zip"),
    (os.path.join(DSH_TOOLS, "blender_mcp_addon.py"), "blender_mcp_addon.py"),
]


def upload(path, name, rid):
    url = f"https://uploads.github.com/repos/{REPO}/releases/{rid}/assets?name={name}"
    cfg = (
        f'header = "Authorization: Bearer {TOKEN}"\n'
        'header = "Accept: application/vnd.github+json"\n'
        'header = "Content-Type: application/octet-stream"\n'
        'header = "User-Agent: rts-shooter-release-script"\n'
    )
    cmd = ["curl", "--ssl-no-revoke", "-sS", "-X", "POST", "-K", "-", "--max-time", "0",
           "--data-binary", "@" + path, url]
    r = subprocess.run(cmd, input=cfg.encode("utf-8"), capture_output=True)
    out = r.stdout.decode("utf-8", "replace")
    try:
        return json.loads(out)
    except Exception:
        return {"error": out[:500], "stderr": r.stderr.decode("utf-8", "replace")[:300]}


def main():
    status, data = api("POST", f"https://api.github.com/repos/{REPO}/releases", body=json.dumps({
        "tag_name": TAG,
        "target_commitish": "main",
        "name": "开发工具备份：Blender 4.5.5 (+MPFB2) / Godot 4.5.1 / blender-mcp 插件",
        "body": BODY,
        "draft": False,
        "prerelease": False,
    }).encode("utf-8"), headers={"Content-Type": "application/json"})
    if status == 422:
        print("release exists? fetching by tag", flush=True)
        status, data = api("GET", f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}")
    if status not in (200, 201) or not isinstance(data, dict):
        print("CREATE RELEASE FAILED", status, data if isinstance(data, str) else str(data)[:500], flush=True)
        sys.exit(1)
    rid = data["id"]
    print("RELEASE", rid, data.get("html_url"), "tag", data.get("tag_name"), flush=True)

    existing = {a["name"]: a["id"] for a in data.get("assets", [])}
    for path, name in ASSETS:
        if not os.path.isfile(path):
            print("MISSING ASSET FILE", path, flush=True)
            sys.exit(1)
        if name in existing:
            api("DELETE", f"https://api.github.com/repos/{REPO}/releases/assets/{existing[name]}")
        size = os.path.getsize(path)
        print(f"UPLOAD {name} ({size / 1048576:.1f} MB) ...", flush=True)
        res = upload(path, name, rid)
        if not isinstance(res, dict) or res.get("state") != "uploaded":
            print("UPLOAD FAILED", name, str(res)[:500], flush=True)
            sys.exit(1)
        print("  OK", res.get("name"), res.get("size"), res.get("browser_download_url"), flush=True)

    st, rel_data = api("GET", f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}")
    if st == 200:
        print("FINAL", rel_data.get("html_url"), "assets:", flush=True)
        for a in rel_data.get("assets", []):
            print("  -", a["name"], a["size"], a["state"], a["browser_download_url"], flush=True)


if __name__ == "__main__":
    main()
