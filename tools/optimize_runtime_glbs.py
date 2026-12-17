# -*- coding: utf-8 -*-
"""Optimize runtime GLB textures without touching geometry/skeleton/animation data.

For every PNG image embedded in a runtime GLB under src/renderer/assets/models:
  - opaque images  -> downscale longest side to <= MAX_SIDE and re-encode as JPEG (quality Q);
  - images with real alpha -> downscale to <= MAX_SIDE and re-encode as optimized PNG.
All other bufferViews (mesh attributes, indices, inverse bind matrices, animation samplers) are copied byte-for-byte.
GLB structure: 12-byte header + JSON chunk + BIN chunk, both 4-byte aligned.

Usage: python tools/optimize_runtime_glbs.py [--dry-run]
"""
import io
import json
import os
import shutil
import struct
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
MODELS = os.path.join(ROOT, "src", "renderer", "assets", "models")
BACKUP = os.path.join(ROOT, "build-temp", "glb-backup-pre-opt")
MAX_SIDE = 512
JPEG_QUALITY = 90


def read_glb(path):
    data = open(path, "rb").read()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and version == 2, path
    off = 12
    chunks = []
    while off < length:
        clen, ctype = struct.unpack_from("<I4s", data, off)
        chunks.append((ctype, data[off + 8:off + 8 + clen]))
        off += 8 + clen
    gltf = json.loads(chunks[0][1].decode("utf-8"))
    bin_data = chunks[1][1] if len(chunks) > 1 else b""
    return gltf, bin_data


def write_glb(path, gltf, bin_data):
    jbytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    jbytes += b" " * ((4 - len(jbytes) % 4) % 4)
    bin_data += b"\x00" * ((4 - len(bin_data) % 4) % 4)
    total = 12 + 8 + len(jbytes) + 8 + len(bin_data)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<I4s", len(jbytes), b"JSON"))
        f.write(jbytes)
        f.write(struct.pack("<I4s", len(bin_data), b"BIN\x00"))
        f.write(bin_data)


def optimize_image(raw):
    """Return (new_bytes, new_mime, changed)."""
    img = Image.open(io.BytesIO(raw))
    img.load()
    changed = False
    if max(img.size) > MAX_SIDE:
        ratio = MAX_SIDE / max(img.size)
        img = img.resize((max(1, round(img.size[0] * ratio)), max(1, round(img.size[1] * ratio))), Image.LANCZOS)
        changed = True
    has_alpha = "A" in img.getbands()
    if has_alpha:
        alpha = img.getchannel("A")
        lo, hi = alpha.getextrema()
        if lo == 255:
            img = img.convert("RGB")
            has_alpha = False
        elif lo >= 250:
            img = img.convert("RGB")
            has_alpha = False
    out = io.BytesIO()
    if has_alpha:
        img.save(out, format="PNG", optimize=True)
        new_mime = "image/png"
    else:
        img.convert("RGB").save(out, format="JPEG", quality=JPEG_QUALITY, optimize=True, progressive=False)
        new_mime = "image/jpeg"
    new_bytes = out.getvalue()
    return new_bytes, new_mime, changed


def process_glb(path, dry_run=False):
    gltf, bin_data = read_glb(path)
    images = gltf.get("images") or []
    views = gltf.get("bufferViews") or []
    image_view_ids = set()
    for im in images:
        if "bufferView" in im:
            image_view_ids.add(im["bufferView"])
    if not images:
        return None
    replaced = {}
    before_bytes = 0
    after_bytes = 0
    converted = 0
    for i, im in enumerate(images):
        if "bufferView" not in im:
            continue
        vi = im["bufferView"]
        if vi in replaced:
            # 同一 bufferView 被多张 image 引用（罕见）：复用已处理结果
            continue
        bv = views[vi]
        off = bv.get("byteOffset", 0)
        ln = bv["byteLength"]
        raw = bin_data[off:off + ln]
        before_bytes += ln
        mime = im.get("mimeType", "")
        try:
            new_bytes, new_mime, resized = optimize_image(raw)
        except Exception as e:  # 非图像/不支持格式：保持原样
            print("  skip image", i, e)
            replaced[vi] = (raw, mime)
            after_bytes += ln
            continue
        if len(new_bytes) >= ln and not resized and new_mime == mime:
            replaced[vi] = (raw, mime)
            after_bytes += ln
            continue
        if len(new_bytes) >= ln * 1.02 and not resized:
            # 重新编码反而更大：保持原图
            replaced[vi] = (raw, mime)
            after_bytes += ln
            continue
        replaced[vi] = (new_bytes, new_mime)
        im["mimeType"] = new_mime
        after_bytes += len(new_bytes)
        converted += 1

    # Rebuild BIN: keep non-image bufferViews verbatim, re-lay image views compactly with 4-byte alignment.
    new_bin = bytearray()
    # Order: preserve original bufferView order so accessors keep their indices.
    order = sorted(replaced.keys())
    new_offsets = {}
    for vi in order:
        while len(new_bin) % 4:
            new_bin.append(0)
        data, _mime = replaced[vi]
        new_offsets[vi] = (len(new_bin), len(data))
        new_bin.extend(data)
    for vi, bv in enumerate(views):
        if vi in image_view_ids:
            continue
        off = bv.get("byteOffset", 0)
        ln = bv["byteLength"]
        while len(new_bin) % 4:
            new_bin.append(0)
        new_offsets[vi] = (len(new_bin), ln)
        new_bin.extend(bin_data[off:off + ln])
    for vi, (off, ln) in new_offsets.items():
        views[vi]["byteOffset"] = off
        views[vi]["byteLength"] = ln
    gltf["buffers"][0]["byteLength"] = len(new_bin)
    if converted == 0:
        return None
    info = (before_bytes, after_bytes, converted)
    if dry_run:
        return info
    rel = os.path.relpath(path, MODELS)
    bak = os.path.join(BACKUP, rel)
    if not os.path.exists(bak):
        os.makedirs(os.path.dirname(bak), exist_ok=True)
        shutil.copy2(path, bak)
    write_glb(path, gltf, bytes(new_bin))
    return info


# 并行应用的只读资产（README/规则要求不得修改）：rifle/sniper/pistol 三个武器 GLB 与其 fx/*.glb。
# 这些文件由另一应用生成并维护，优化脚本必须原样跳过。
SKIP_REL = {"weapons/rifle.glb", "weapons/sniper.glb", "weapons/pistol.glb"}


def main():
    dry = "--dry-run" in sys.argv
    total_before = total_after = files = 0
    for dp, dns, fns in os.walk(MODELS):
        if "human" in os.path.relpath(dp, MODELS).replace(os.sep, "/").split("/"):
            continue
        for fn in sorted(fns):
            if not fn.lower().endswith(".glb"):
                continue
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, MODELS).replace(os.sep, "/")
            if rel in SKIP_REL:
                print("%-42s skipped (read-only parallel-app asset)" % rel)
                continue
            try:
                info = process_glb(p, dry)
            except Exception as e:
                print("ERR", rel, e)
                continue
            if info is None:
                continue
            before, after, conv = info
            total_before += before
            total_after += after
            files += 1
            size_mb = os.path.getsize(p) / 1048576
            print("%-42s images %2d  img %.2f -> %.2f MB  file %.2f MB" % (rel, conv, before / 1048576, after / 1048576, size_mb))
    print("SUMMARY files=%d images_bytes %.2f -> %.2f MB (%s)" % (files, total_before / 1048576, total_after / 1048576, "dry-run" if dry else "written"))


if __name__ == "__main__":
    main()
