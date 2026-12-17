"""程序化写实 PBR 贴图生成（Blender 内置 numpy + 手写 PNG，无第三方依赖）。

纹理全部可平铺（seamless），用于士兵制服/战术背心/头盔/皮质手套/枪械金属。
生成结果保存到 src/renderer/assets/textures/character/，并被打包进 GLB。
"""
import os
import zlib
import struct
import numpy as np

_TEX_CACHE = {}


def _rng(seed):
    return np.random.default_rng(seed)


def _smooth(t):
    return t * t * (3.0 - 2.0 * t)


def value_noise(h, w, freq, rng):
    """可平铺的 value noise：频域网格随机值 + 双线性平滑插值。"""
    freq = max(2, int(freq))
    grid = rng.random((freq, freq)).astype(np.float32)
    ys = np.arange(h, dtype=np.float32) * (freq / h)
    xs = np.arange(w, dtype=np.float32) * (freq / w)
    y0 = np.floor(ys).astype(np.int32) % freq
    x0 = np.floor(xs).astype(np.int32) % freq
    y1 = (y0 + 1) % freq
    x1 = (x0 + 1) % freq
    fy = _smooth(ys - np.floor(ys))[:, None]
    fx = _smooth(xs - np.floor(xs))[None, :]
    g00 = grid[np.ix_(y0, x0)]
    g10 = grid[np.ix_(y1, x0)]
    g01 = grid[np.ix_(y0, x1)]
    g11 = grid[np.ix_(y1, x1)]
    top = g00 * (1 - fx) + g01 * fx
    bot = g10 * (1 - fx) + g11 * fx
    return top * (1 - fy) + bot * fy


def fbm(h, w, base_freq, octaves, rng, persistence=0.5):
    out = np.zeros((h, w), np.float32)
    amp = 1.0
    norm = 0.0
    f = base_freq
    for _ in range(octaves):
        out += value_noise(h, w, f, rng) * amp
        norm += amp
        amp *= persistence
        f *= 2
    out /= max(norm, 1e-6)
    return np.clip(out, 0, 1)


def _normal_from_height(height, strength=1.0):
    gy, gx = np.gradient(height.astype(np.float32))
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(height)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    nx /= ln; ny /= ln; nz /= ln
    return np.stack([(nx * 0.5 + 0.5), (ny * 0.5 + 0.5), (nz * 0.5 + 0.5)], axis=-1)


def _to8(img):
    return np.clip(img * 255.0 + 0.5, 0, 255).astype(np.uint8)


def write_png(path, arr):
    """arr: HxWx3 float [0,1] 或 uint8。"""
    a = arr if arr.dtype == np.uint8 else _to8(arr)
    h, w, c = a.shape
    assert c == 3
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw.extend(a[y].tobytes())
    def chunk(tag, data):
        return (struct.pack('>I', len(data)) + tag + data +
                struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff))
    png = (b'\x89PNG\r\n\x1a\n' +
           chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) +
           chunk(b'IDAT', zlib.compress(bytes(raw), 9)) +
           chunk(b'IEND', b''))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)
    return path


def _fabric_height(h, w, seed, weave=96, wrinkle=0.0):
    rng = _rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    weave_h = (np.sin(xx * (2 * np.pi * weave / w)) *
               np.sin(yy * (2 * np.pi * weave / h)) * 0.5 + 0.5)
    fine = fbm(h, w, 12, 3, rng) * 0.6 + 0.4
    if wrinkle > 0:
        fine = fine * (0.75 + 0.25 * fbm(h, w, 3, 2, rng))
    return np.clip(weave_h * 0.55 + fine * 0.45, 0, 1)


def make_camo(outdir, size=1024):
    rng = _rng(20261214)
    n1 = fbm(size, size, 3, 5, rng)
    n2 = fbm(size, size, 6, 4, _rng(17))
    n3 = fbm(size, size, 18, 3, _rng(31))
    base = np.array([0.42, 0.38, 0.27], np.float32)      # 沙色基底
    olive = np.array([0.24, 0.27, 0.16], np.float32)
    brown = np.array([0.30, 0.21, 0.13], np.float32)
    dark = np.array([0.12, 0.14, 0.09], np.float32)
    cream = np.array([0.58, 0.54, 0.40], np.float32)
    img = np.empty((size, size, 3), np.float32)
    img[:] = base
    m1 = n1 > 0.54
    img[m1] = olive
    m2 = (n1 < 0.43) & (n2 > 0.38)
    img[m2] = brown
    m3 = (n3 > 0.66) & (n1 > 0.38)
    img[m3] = dark
    m4 = (n2 > 0.78) & (n3 < 0.35)
    img[m4] = cream
    # 布料织纹 + 轻微光照起伏（保持平光，避免烘焙高光）
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    weave = (np.sin(xx * (2 * np.pi * 220 / size)) *
             np.sin(yy * (2 * np.pi * 220 / size))).astype(np.float32)
    tint = (0.94 + 0.06 * weave)[..., None] * (0.9 + 0.2 * n3[..., None])
    albedo = np.clip(img * tint, 0, 1)
    rough = np.clip(0.82 + 0.12 * n2 + 0.04 * weave, 0, 1)[..., None].repeat(3, axis=2)
    height = _fabric_height(size, size, 77, weave=220)
    normal = _normal_from_height(height, strength=1.8)
    p1 = write_png(os.path.join(outdir, 'uniform_camo_albedo.png'), albedo)
    p2 = write_png(os.path.join(outdir, 'uniform_camo_normal.png'), normal)
    p3 = write_png(os.path.join(outdir, 'uniform_camo_rough.png'), rough)
    return p1, p2, p3


def make_fabric(name, color, seed, outdir, size=512, weave=80, rough_base=0.86):
    rng = _rng(seed)
    n = fbm(size, size, 5, 4, rng)
    n2 = fbm(size, size, 22, 3, _rng(seed + 7))
    c = np.array(color, np.float32)
    shade = (0.86 + 0.18 * n + 0.06 * n2)[..., None]
    albedo = np.clip(c[None, None, :] * shade, 0, 1)
    rough = np.clip(rough_base + 0.1 * n2, 0, 1)[..., None].repeat(3, axis=2)
    height = _fabric_height(size, size, seed + 3, weave=weave)
    normal = _normal_from_height(height, strength=1.4)
    a = write_png(os.path.join(outdir, f'{name}_albedo.png'), albedo)
    b = write_png(os.path.join(outdir, f'{name}_normal.png'), normal)
    cpath = write_png(os.path.join(outdir, f'{name}_rough.png'), rough)
    return a, b, cpath


def make_leather(outdir, size=512):
    rng = _rng(411)
    n = fbm(size, size, 6, 5, rng)
    crease = fbm(size, size, 2, 3, _rng(99))
    pores = fbm(size, size, 40, 2, _rng(123))
    base = np.array([0.105, 0.078, 0.055], np.float32)
    albedo = np.clip(base[None, None, :] * (0.72 + 0.5 * n[..., None]) *
                     (0.88 + 0.18 * pores[..., None]), 0, 1)
    rough = np.clip(0.52 + 0.25 * n + 0.08 * crease, 0, 1)[..., None].repeat(3, axis=2)
    height = np.clip(0.55 * n + 0.3 * crease + 0.15 * pores, 0, 1)
    normal = _normal_from_height(height, strength=2.2)
    return (write_png(os.path.join(outdir, 'leather_albedo.png'), albedo),
            write_png(os.path.join(outdir, 'leather_normal.png'), normal),
            write_png(os.path.join(outdir, 'leather_rough.png'), rough))


def make_concrete(outdir, size=512):
    """军用混凝土：骨料颗粒 + 风化污渍 + 模板接缝，平铺使用。"""
    rng = _rng(1201)
    n = fbm(size, size, 7, 5, rng)
    stain = fbm(size, size, 3, 3, _rng(1202))
    pores = fbm(size, size, 48, 2, _rng(1203))
    base = np.array([0.44, 0.43, 0.40], np.float32)
    albedo = np.clip(
        base[None, None, :]
        * (0.74 + 0.30 * n[..., None])
        * (0.88 + 0.20 * stain[..., None])
        * (0.95 + 0.10 * pores[..., None]),
        0, 1,
    )
    rough = np.clip(0.78 + 0.16 * n + 0.05 * pores, 0, 1)[..., None].repeat(3, axis=2)
    height = np.clip(0.55 * n + 0.25 * pores + 0.20 * stain, 0, 1)
    normal = _normal_from_height(height, strength=1.4)
    return (write_png(os.path.join(outdir, 'concrete_albedo.png'), albedo),
            write_png(os.path.join(outdir, 'concrete_normal.png'), normal),
            write_png(os.path.join(outdir, 'concrete_rough.png'), rough))


def make_painted_metal(outdir, size=512):
    """军绿涂装钢板：比枪金属更亮，适合厂房/屋顶/油桶。"""
    rng = _rng(1301)
    n = fbm(size, size, 5, 4, rng)
    scratch = fbm(size, size, 42, 2, _rng(1302))
    rust = fbm(size, size, 9, 3, _rng(1303))
    base = np.array([0.33, 0.35, 0.28], np.float32)
    albedo = np.clip(
        base[None, None, :]
        * (0.80 + 0.35 * n[..., None])
        * (0.92 + 0.14 * scratch[..., None])
        * (0.96 + 0.08 * rust[..., None]),
        0, 1,
    )
    rough = np.clip(0.46 + 0.26 * n + 0.08 * rust, 0, 1)[..., None].repeat(3, axis=2)
    height = np.clip(0.55 * n + 0.30 * scratch + 0.15 * rust, 0, 1)
    normal = _normal_from_height(height, strength=1.2)
    return (write_png(os.path.join(outdir, 'painted_metal_albedo.png'), albedo),
            write_png(os.path.join(outdir, 'painted_metal_normal.png'), normal),
            write_png(os.path.join(outdir, 'painted_metal_rough.png'), rough))


def make_metal(outdir, size=512):
    rng = _rng(777)
    n = fbm(size, size, 4, 4, rng)
    scratch = fbm(size, size, 50, 2, _rng(778))
    base = np.array([0.16, 0.17, 0.18], np.float32)
    albedo = np.clip(base[None, None, :] * (0.65 + 0.5 * n[..., None]) *
                     (0.9 + 0.15 * scratch[..., None]), 0, 1)
    rough = np.clip(0.30 + 0.30 * n + 0.12 * scratch, 0, 1)[..., None].repeat(3, axis=2)
    height = np.clip(0.6 * scratch + 0.4 * n, 0, 1)
    normal = _normal_from_height(height, strength=1.5)
    return (write_png(os.path.join(outdir, 'gunmetal_albedo.png'), albedo),
            write_png(os.path.join(outdir, 'gunmetal_normal.png'), normal),
            write_png(os.path.join(outdir, 'gunmetal_rough.png'), rough))


def make_skin(outdir, size=512):
    rng = _rng(2026)
    n = fbm(size, size, 8, 4, rng)
    pores = fbm(size, size, 55, 2, _rng(2027))
    base = np.array([0.56, 0.38, 0.27], np.float32)
    albedo = np.clip(base[None, None, :] * (0.86 + 0.22 * n[..., None]) *
                     (0.96 + 0.06 * pores[..., None]), 0, 1)
    rough = np.clip(0.48 + 0.15 * n, 0, 1)[..., None].repeat(3, axis=2)
    height = 0.6 * pores + 0.4 * n
    normal = _normal_from_height(height, strength=0.8)
    return (write_png(os.path.join(outdir, 'skin_albedo.png'), albedo),
            write_png(os.path.join(outdir, 'skin_normal.png'), normal),
            write_png(os.path.join(outdir, 'skin_rough.png'), rough))


def make_helmet(outdir, size=512):
    rng = _rng(31415)
    n = fbm(size, size, 5, 4, rng)
    chip = fbm(size, size, 30, 3, _rng(31416))
    base = np.array([0.19, 0.21, 0.14], np.float32)
    albedo = np.clip(base[None, None, :] * (0.85 + 0.25 * n[..., None]), 0, 1)
    # 边缘掉漆：露出深色底材
    mask = (chip > 0.66)[..., None]
    albedo = np.where(mask, np.array([0.10, 0.10, 0.09], np.float32)[None, None, :], albedo)
    rough = np.clip(0.55 + 0.3 * n + 0.1 * chip, 0, 1)[..., None].repeat(3, axis=2)
    height = _fabric_height(size, size, 91, weave=60)
    normal = _normal_from_height(height, strength=1.2)
    return (write_png(os.path.join(outdir, 'helmet_albedo.png'), albedo),
            write_png(os.path.join(outdir, 'helmet_normal.png'), normal),
            write_png(os.path.join(outdir, 'helmet_rough.png'), rough))


def ensure_character_textures(outdir):
    """生成/复用全部角色贴图，返回 {name: (albedo, normal, rough)}。"""
    if _TEX_CACHE:
        return _TEX_CACHE
    os.makedirs(outdir, exist_ok=True)
    jobs = {
        'camo': lambda: make_camo(outdir, 1024),
        'vest': lambda: make_fabric('vest_olive', (0.17, 0.19, 0.12), 501, outdir),
        'helmet': lambda: make_helmet(outdir),
        'leather': lambda: make_leather(outdir),
        'metal': lambda: make_metal(outdir),
        'skin': lambda: make_skin(outdir),
        'nylon': lambda: make_fabric('nylon_black', (0.055, 0.06, 0.055), 601, outdir, rough_base=0.72),
        # 工程兵高可视背心 / 帆布工具袋：写实织物但颜色醒目，便于战场识别。
        'hivis': lambda: make_fabric('vest_hivis', (0.62, 0.20, 0.04), 701, outdir, rough_base=0.78),
        'canvas': lambda: make_fabric('canvas_khaki', (0.33, 0.29, 0.20), 801, outdir, rough_base=0.9),
        'concrete': lambda: make_concrete(outdir),
        'painted_metal': lambda: make_painted_metal(outdir),
    }
    for name, fn in jobs.items():
        paths = fn()
        if not all(os.path.exists(p) and os.path.getsize(p) > 0 for p in paths):
            raise RuntimeError(f'texture generation failed: {name}')
        _TEX_CACHE[name] = paths
    return _TEX_CACHE
