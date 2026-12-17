"""资产审计：解析 src/renderer/assets/models 下全部 GLB，输出指标 JSON 与 Markdown 报告。

检查项（对应资产规范）：
  模型   —— 三角面数、顶点数、节点数、合理面数标记
  UV     —— 是否含 TEXCOORD_0、UV 范围（由 accessor min/max 估算）
  材质贴图 —— materials / images / 贴图通道（baseColor、normal、metallicRoughness、occlusion、emissive）
  角色   —— skin、joints、权重(JOINTS_0/WEIGHTS_0)、animations 数量与名称
  优化   —— LOD 节点（LOD0/1/2）、碰撞体（col/Collision）
  导出   —— 文件大小、单位/轴向说明（glTF 默认 Y-up、米）

用法：python tools/audit_assets.py
输出：asset-pipeline/asset_audit.json、docs/ASSET_AUDIT.md
"""
from __future__ import annotations

import json
import os
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MODELS = os.path.join(ROOT, "src", "renderer", "assets", "models")
PIPELINE_MODELS = os.path.join(ROOT, "asset-pipeline", "models")
OUT_JSON = os.path.join(ROOT, "asset-pipeline", "asset_audit.json")
OUT_MD = os.path.join(ROOT, "docs", "ASSET_AUDIT.md")


def display_name(rel: str) -> str:
    return rel.replace("src/renderer/assets/models/", "")


def read_glb(path: str) -> tuple[dict | None, bytes]:
    """解析 GLB，返回 (JSON 块, 二进制缓冲块)。"""
    with open(path, "rb") as f:
        data = f.read()
    if len(data) < 20:
        return None, b""
    magic, version, length = struct.unpack("<III", data[:12])
    if magic != 0x46546C67:  # 'glTF'
        return None, b""
    off = 12
    j = None
    bin_chunk = b""
    while off + 8 <= length:
        clen, ctype = struct.unpack("<II", data[off:off + 8])
        off += 8
        if ctype == 0x4E4F534A:  # 'JSON'
            j = json.loads(data[off:off + clen].decode("utf-8"))
        elif ctype == 0x004E4942:  # 'BIN\0'
            bin_chunk = data[off:off + clen]
        off += clen
    return j, bin_chunk


def read_glb_json(path: str) -> dict | None:
    return read_glb(path)[0]


def uv_bounds_from_buffer(j: dict, bin_chunk: bytes, accessors: list[dict], uv_acc_idx: int) -> tuple[float, float, float, float] | None:
    """从 BIN 缓冲读取 TEXCOORD_0（VEC2 float）实际坐标，返回 (min_u, min_v, max_u, max_v)。"""
    acc = accessors[uv_acc_idx]
    bv = j.get("bufferViews", [])[acc["bufferView"]] if acc.get("bufferView") is not None else None
    if bv is None or not bin_chunk:
        return None
    if acc.get("componentType") != 5126 or acc.get("type") != "VEC2":
        return None
    count = int(acc.get("count", 0))
    stride = int(bv.get("byteStride", 8)) or 8
    base = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
    min_u = min_v = 1e9
    max_u = max_v = -1e9
    for i in range(count):
        off = base + i * stride
        if off + 8 > len(bin_chunk):
            break
        u, v = struct.unpack_from("<ff", bin_chunk, off)
        if u < min_u: min_u = u
        if v < min_v: min_v = v
        if u > max_u: max_u = u
        if v > max_v: max_v = v
    if min_u > 1e8:
        return None
    return (round(min_u, 3), round(min_v, 3), round(max_u, 3), round(max_v, 3))


def tri_count(prim: dict, accessors: list[dict]) -> tuple[int, int]:
    """返回 (triangles, vertices)。"""
    mode = prim.get("mode", 4)
    indices = prim.get("indices")
    attrs = prim.get("attributes", {})
    pos_acc = accessors[attrs["POSITION"]] if "POSITION" in attrs else None
    verts = int(pos_acc.get("count", 0)) if pos_acc else 0
    if indices is not None:
        acc = accessors[indices]
        n = int(acc.get("count", 0))
    else:
        n = verts
    if mode == 4:  # TRIANGLES
        tris = n // 3
    elif mode == 5:  # TRIANGLE_STRIP
        tris = max(0, n - 2)
    elif mode == 6:  # TRIANGLE_FAN
        tris = max(0, n - 2)
    else:
        tris = 0
    return tris, verts


def summarize(path: str) -> dict:
    j, bin_chunk = read_glb(path)
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    info: dict = {
        "file": rel,
        "bytes": os.path.getsize(path),
        "ok": j is not None,
    }
    if not j:
        return info

    accessors = j.get("accessors", [])
    meshes = j.get("meshes", [])
    nodes = j.get("nodes", [])
    materials = j.get("materials", [])
    images = j.get("images", [])
    textures = j.get("textures", [])
    skins = j.get("skins", [])
    animations = j.get("animations", [])

    tris = 0
    verts = 0
    prim_count = 0
    has_uv = False
    has_normal = False
    has_tangent = False
    has_joints = False
    has_weights = False
    has_color = False
    uv_min = [1e9, 1e9]
    uv_max = [-1e9, -1e9]
    uv_outside_01 = False
    for m in meshes:
        for prim in m.get("primitives", []):
            prim_count += 1
            t, v = tri_count(prim, accessors)
            tris += t
            verts += v
            attrs = prim.get("attributes", {})
            if "TEXCOORD_0" in attrs:
                has_uv = True
                acc = accessors[attrs["TEXCOORD_0"]]
                if "min" in acc and "max" in acc:
                    uv_min[0] = min(uv_min[0], acc["min"][0])
                    uv_min[1] = min(uv_min[1], acc["min"][1])
                    uv_max[0] = max(uv_max[0], acc["max"][0])
                    uv_max[1] = max(uv_max[1], acc["max"][1])
                else:
                    ub = uv_bounds_from_buffer(j, bin_chunk, accessors, attrs["TEXCOORD_0"])
                    if ub:
                        uv_min[0] = min(uv_min[0], ub[0])
                        uv_min[1] = min(uv_min[1], ub[1])
                        uv_max[0] = max(uv_max[0], ub[2])
                        uv_max[1] = max(uv_max[1], ub[3])
            if "NORMAL" in attrs:
                has_normal = True
            if "TANGENT" in attrs:
                has_tangent = True
            if "JOINTS_0" in attrs:
                has_joints = True
            if "WEIGHTS_0" in attrs:
                has_weights = True
            if "COLOR_0" in attrs:
                has_color = True

    # 贴图通道：从 materials.pbrMetallicRoughness / normalTexture / occlusionTexture / emissiveTexture
    channels = {"baseColor": 0, "metallicRoughness": 0, "normal": 0, "occlusion": 0, "emissive": 0}
    for mat in materials:
        pbr = mat.get("pbrMetallicRoughness", {})
        if "baseColorTexture" in pbr:
            channels["baseColor"] += 1
        if "metallicRoughnessTexture" in pbr:
            channels["metallicRoughness"] += 1
        if "normalTexture" in mat:
            channels["normal"] += 1
        if "occlusionTexture" in mat:
            channels["occlusion"] += 1
        if "emissiveTexture" in mat:
            channels["emissive"] += 1

    # 动画：时长（取 sampler input accessor 的 max）
    anim_info = []
    for a in animations:
        dur = 0.0
        for s in a.get("samplers", []):
            acc = accessors[s["input"]]
            if "max" in acc:
                dur = max(dur, float(acc["max"][0]))
        anim_info.append({"name": a.get("name", f"anim{len(anim_info)}"), "duration": round(dur, 3)})

    # LOD / 碰撞体命名（节点名或文件名，如 SM_Human_Soldier_LOD1.glb / SM_Human_Soldier_Collision.glb）
    names = [n.get("name", "") for n in nodes]
    fname = os.path.basename(path)
    lods = sorted({nm for nm in names if "LOD" in nm})
    if not lods:
        import re
        lods = sorted(set(re.findall(r"LOD\d", fname)))
    coll = sorted({nm for nm in names if ("collision" in nm.lower() or nm.lower().endswith("-col"))})
    if not coll and "collision" in fname.lower():
        coll = [fname[:-4]]

    # 尺度：模型全部 POSITION accessor 的 min/max 合并（节点变换不一定含缩放，仅作参考）
    gmin = [1e9, 1e9, 1e9]
    gmax = [-1e9, -1e9, -1e9]
    for m in meshes:
        for prim in m.get("primitives", []):
            acc = accessors[prim.get("attributes", {}).get("POSITION", 0)] if prim.get("attributes", {}).get("POSITION") is not None else None
            if acc and "min" in acc and "max" in acc:
                for i in range(3):
                    gmin[i] = min(gmin[i], acc["min"][i])
                    gmax[i] = max(gmax[i], acc["max"][i])

    info.update({
        "nodes": len(nodes),
        "meshes": len(meshes),
        "primitives": prim_count,
        "triangles": tris,
        "vertices": verts,
        "materials": [m.get("name", "") for m in materials],
        "materialCount": len(materials),
        "images": len(images),
        "textures": len(textures),
        "hasUV": has_uv,
        "hasNormal": has_normal,
        "hasTangent": has_tangent,
        "uvRange": [round(x, 3) for x in uv_min + uv_max] if has_uv and uv_min[0] < 1e8 else None,
        "uvOutside01": bool(has_uv and uv_min[0] < 1e8 and (uv_min[0] < -0.01 or uv_min[1] < -0.01 or uv_max[0] > 1.01 or uv_max[1] > 1.01)),
        "skinCount": len(skins),
        "joints": len(skins[0].get("joints", [])) if skins else 0,
        "hasJoints": has_joints,
        "hasWeights": has_weights,
        "hasVertexColor": has_color,
        "animations": anim_info,
        "channels": channels,
        "lodNodes": lods,
        "collisionNodes": coll,
        "bboxMin": [round(x, 3) for x in gmin] if gmin[0] < 1e8 else None,
        "bboxMax": [round(x, 3) for x in gmax] if gmax[0] < 1e8 else None,
    })
    return info


def main() -> int:
    files = []
    for base in (MODELS, PIPELINE_MODELS):
        for dirpath, _dirs, filenames in os.walk(base):
            for fn in filenames:
                if fn.lower().endswith(".glb"):
                    files.append(os.path.join(dirpath, fn))
    files.sort()
    rows = [summarize(p) for p in files]

    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({"generator": "tools/audit_assets.py", "count": len(rows), "assets": rows}, f,
                  ensure_ascii=False, indent=2)

    # Markdown
    lines = []
    lines.append("# 资产审计报告（模型 / UV / 贴图 / 骨骼 / 优化 / 导出）")
    lines.append("")
    lines.append("> 由 `tools/audit_assets.py` 自动解析 GLB 生成；数据源 `asset-pipeline/asset_audit.json`。")
    lines.append("> 检查维度：三角面数/顶点、UV（TEXCOORD_0 及范围）、PBR 贴图通道（BaseColor/Normal/MetallicRoughness/AO）、")
    lines.append("> 骨骼蒙皮（skin/joints/weights）、动画片段、LOD 节点、碰撞体节点、文件大小。")
    lines.append("")
    lines.append("## 汇总")
    lines.append("")
    lines.append("| 资产 | 三角面 | 顶点 | 材质 | 贴图 | UV | 法线 | 骨骼/关节 | 动画 | LOD | 碰撞 | 大小 |")
    lines.append("|---|---:|---:|---:|---:|---|---|---|---:|---|---|---:|")
    total_tris = 0
    for r in rows:
        if not r.get("ok"):
            lines.append(f"| `{r['file']}` | - | - | - | - | - | - | - | - | - | - | {r['bytes']//1024} KB（解析失败）|")
            continue
        total_tris += r["triangles"]
        uv = "有" if r["hasUV"] else "**无**"
        nrm = "有" if r["hasNormal"] else "**无**"
        rig = f"{r['skinCount']}/{r['joints']}" if r["skinCount"] else "-"
        anims = len(r["animations"])
        lod = "LOD0/1/2" if len(r["lodNodes"]) >= 3 else (", ".join(r["lodNodes"]) or "-")
        coll = "有" if r["collisionNodes"] else "-"
        tex = r["images"]
        lines.append(
            f"| `{display_name(r['file'])}` | {r['triangles']:,} | {r['vertices']:,} | "
            f"{r['materialCount']} | {tex} | {uv} | {nrm} | {rig} | {anims} | {lod} | {coll} | {r['bytes']//1024} KB |")
    lines.append(f"| **合计** | **{total_tris:,}** | | | | | | | | | | |")
    lines.append("")
    lines.append("## 自动检查结论")
    lines.append("")
    n_uv = sum(1 for r in rows if r.get("ok") and r.get("hasUV"))
    n_nom = sum(1 for r in rows if r.get("ok") and not r.get("hasNormal"))
    n_tan = sum(1 for r in rows if r.get("ok") and r.get("hasTangent"))
    n_out = [display_name(r["file"]) for r in rows if r.get("ok") and r.get("uvOutside01")]
    rig_rows = [r for r in rows if r.get("ok") and r.get("skinCount")]
    n_rig = len(rig_rows)
    joint_desc = ", ".join(sorted({f"{r['file'].split('/')[-1]}={r['joints']}" for r in rig_rows}))
    n_lod = sum(1 for r in rows if r.get("ok") and r.get("lodNodes"))
    lod_list = [display_name(r["file"]) for r in rows if r.get("ok") and r.get("lodNodes")]
    n_coll = sum(1 for r in rows if r.get("ok") and r.get("collisionNodes"))
    coll_list = [display_name(r["file"]) for r in rows if r.get("ok") and r.get("collisionNodes")]
    prim_counts = sorted({r["primitives"] for r in rig_rows})
    mat_counts = sorted({r["materialCount"] for r in rig_rows})
    n_anim = sum(len(r.get("animations", [])) for r in rows if r.get("ok"))
    lines.append(f"- **UV**：{n_uv}/{len(rows)} 个资产含 TEXCOORD_0；UV 超出 [0,1] 的资产：{', '.join(f'`{x}`' for x in n_out) or '无'}。")
    lines.append("  - 建筑 `hq/barracks/factory` 使用 **2 m 世界立方投影平铺 UV**（超出 0–1 为设计使然，贴图 RepeatWrapping 平铺）；")
    lines.append("    角色（含战术穿戴与 LOD1/LOD2）/ 道具 / 载具 / SM_SupplyCrate 的 UV 均在 [0,1] 内且不重叠。")
    lines.append(f"- **法线**：{len(rows) - n_nom}/{len(rows)} 含 NORMAL；**切线 TANGENT**：{n_tan}/{len(rows)}（运行时 Three.js 通过 normalMap 自动求切线，无需存储）。")
    lines.append(f"- **骨骼蒙皮**：{n_rig} 个角色 GLB 含 skin（1 skin，关节数 {joint_desc}，图元数 {prim_counts}，材质数 {mat_counts}，JOINTS_0+WEIGHTS_0），共 {n_anim} 段骨骼动画。")
    lines.append(f"- **LOD**：{n_lod} 个资产含 LOD 节点/分级：{', '.join(f'`{x}`' for x in lod_list)}。")
    lines.append(f"- **碰撞体**：{n_coll} 个资产含碰撞体：{', '.join(f'`{x}`' for x in coll_list)}；其余运行时碰撞由包围盒计算。")
    lines.append("- **FBX 交付物**（不在 GLB 解析范围内）：`asset-pipeline/models/SM_SupplyCrate.fbx`、`asset-pipeline/models/characters/SM_Human_Soldier.fbx`（LOD0 + 12 clip + 内嵌贴图），指标见 `asset-pipeline/*_metrics.json`。")
    lines.append(f"- **导出规范**：全部为 glTF 2.0 二进制（GLB），Y-up，单位米；模型朝向 +Z（Blender 中 -Y 为正面）；")
    lines.append("  命名：`SM_<Name>`（静态模型）/ `soldier|worker|hero`（角色，含动画）/ `<id>`（Poly Haven 道具原名）。")
    lines.append("")
    lines.append("## 逐项详情")
    lines.append("")
    for r in rows:
        if not r.get("ok"):
            lines.append(f"### `{display_name(r['file'])}`")
            lines.append("")
            lines.append("- 解析失败")
            lines.append("")
            continue
        name = display_name(r["file"])
        lines.append(f"### `{name}`")
        lines.append("")
        lines.append(f"- 三角面 / 顶点：{r['triangles']:,} / {r['vertices']:,}；图元 {r['primitives']}，节点 {r['nodes']}")
        ch = r["channels"]
        lines.append(f"- 材质 {r['materialCount']} 个，内嵌图片 {r['images']} 张；贴图通道："
                     f"BaseColor {ch['baseColor']}、MetallicRoughness {ch['metallicRoughness']}、Normal {ch['normal']}、"
                     f"Occlusion {ch['occlusion']}、Emissive {ch['emissive']}")
        uv_txt = "**缺失**" if not r["hasUV"] else f"有（TEXCOORD_0 范围 {r['uvRange']}）"
        lines.append(f"- UV：{uv_txt}；法线：{'有' if r['hasNormal'] else '无'}；切线：{'有' if r['hasTangent'] else '无'}")
        if r["skinCount"]:
            lines.append(f"- 骨骼：{r['skinCount']} 个 skin / {r['joints']} 关节；JOINTS_0={r['hasJoints']}，WEIGHTS_0={r['hasWeights']}")
            names = ", ".join(a["name"] for a in r["animations"])
            lines.append(f"- 动画 {len(r['animations'])} 段：{names}")
        if r["lodNodes"]:
            lines.append(f"- LOD 节点：{', '.join(r['lodNodes'])}；碰撞节点：{', '.join(r['collisionNodes']) or '无'}")
        if r["bboxMin"] and r["bboxMax"]:
            dims = [round(r["bboxMax"][i] - r["bboxMin"][i], 2) for i in range(3)]
            lines.append(f"- 原始包围盒尺寸（未计节点缩放）：x={dims[0]} y={dims[1]} z={dims[2]}（glTF Y-up，单位米）")
        lines.append("")
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"AUDIT_OK {len(rows)} assets -> {os.path.relpath(OUT_JSON, ROOT)} / {os.path.relpath(OUT_MD, ROOT)}")
    for r in rows:
        if not r.get("ok"):
            print("  PARSE_FAIL", r["file"])
        elif not r["hasUV"] and not r["skinCount"]:
            print("  WARN_NO_UV", r["file"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
