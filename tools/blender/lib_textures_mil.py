"""Defilade-style military PBR texture set (procedural, seamless, numpy only).

Generates the extra albedo / normal / roughness triples used by the Defilade-set
buildings, fortifications, vehicles and support weapons, plus RGBA alpha maps
for camo netting / FX.  All outputs go to ``asset-pipeline/textures/defilade_set``.

Run inside Blender python (numpy available) or system python with numpy:
    blender -b --python tools/blender/lib_textures_mil.py
    python -c "import sys; sys.path.insert(0,'tools/blender'); import lib_textures_mil as m; m.ensure_military_textures()"
"""
import os
import sys
import zlib
import struct
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUTDIR = os.path.join(ROOT, 'asset-pipeline', 'textures', 'defilade_set')
sys.path.insert(0, HERE)
import lib_textures as LT  # noqa: E402

_fbm = LT.fbm
_rng = LT._rng
_nrm = LT._normal_from_height
_write = LT.write_png

_CACHE = {}


def write_png_rgba(path, arr):
    """arr: HxWx4 float [0,1] or uint8."""
    a = arr if arr.dtype == np.uint8 else np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8)
    h, w, c = a.shape
    assert c == 4
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw.extend(a[y].tobytes())

    def chunk(tag, data):
        return (struct.pack('>I', len(data)) + tag + data +
                struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff))

    png = (b'\x89PNG\r\n\x1a\n' +
           chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) +
           chunk(b'IDAT', zlib.compress(bytes(raw), 6)) +
           chunk(b'IEND', b''))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)
    return path


def _rough_rgb(rough):
    return np.clip(rough, 0.0, 1.0)[..., None].repeat(3, axis=2)


def _emit(name, albedo, height, rough, strength=1.2):
    albedo = np.clip(albedo, 0, 1).astype(np.float32)
    rough = np.clip(rough, 0.04, 1.0).astype(np.float32)
    normal = _nrm(height.astype(np.float32), strength=strength)
    a = _write(os.path.join(OUTDIR, f'{name}_albedo.png'), albedo)
    b = _write(os.path.join(OUTDIR, f'{name}_normal.png'), normal)
    c = _write(os.path.join(OUTDIR, f'{name}_rough.png'), _rough_rgb(rough))
    return (a, b, c)


# ------------------------------------------------------------------ generators
def make_paint(name, base, seed, wear=0.55, rough_base=0.52, size=512, dirt=0.35):
    """Matte military CARC-style paint: mottled tone, chips, streaks, subtle grime."""
    rng = _rng(seed)
    n = _fbm(size, size, 5, 4, rng)
    chips = _fbm(size, size, 34, 3, _rng(seed + 1))
    streak = _fbm(size, size, 9, 2, _rng(seed + 2))
    grime = _fbm(size, size, 3, 3, _rng(seed + 3))
    core = np.array(base, np.float32)
    dark = core * 0.62
    light = np.clip(core * 1.30 + 0.03, 0, 1)
    col = dark[None, None, :] + (light - dark)[None, None, :] * n[..., None]
    # brownish dust / grime patches
    g = np.clip((grime - 0.55) * 2.2, 0, 1) * dirt
    col = col * (1 - g[..., None]) + np.array([0.26, 0.22, 0.16], np.float32)[None, None, :] * g[..., None]
    # paint chips to bare steel
    mask = (chips > (0.78 - wear * 0.12))[..., None]
    chip_col = np.array([0.16, 0.16, 0.17], np.float32)[None, None, :]
    col = np.where(mask, chip_col, col)
    streak_tint = 0.86 + 0.20 * streak[..., None]
    albedo = np.clip(col * streak_tint, 0, 1)
    rough = np.where(mask[..., 0], 0.38, np.clip(rough_base + 0.22 * (n - 0.5) + 0.18 * g + 0.10 * chips, 0, 1))
    height = np.clip(0.55 * n + 0.25 * chips + 0.20 * streak, 0, 1)
    return _emit(name, albedo, height, rough, strength=0.9)


def make_camo_blob(name, palette, thresholds, seed, size=512, rough_base=0.62, scale=3):
    """Large blotch camouflage (woodland / desert) for vehicles, tents, nets."""
    rng = _rng(seed)
    n1 = _fbm(size, size, scale, 5, rng)
    n2 = _fbm(size, size, scale * 2, 4, _rng(seed + 11))
    n3 = _fbm(size, size, scale * 6, 3, _rng(seed + 23))
    cols = [np.array(c, np.float32) for c in palette]
    img = np.empty((size, size, 3), np.float32)
    img[:] = cols[0]
    t1, t2, t3 = thresholds
    img[n1 > t1] = cols[1]
    img[(n1 < t2) & (n2 > 0.42)] = cols[2]
    img[(n3 > t3) & (n1 > 0.40)] = cols[3] if len(cols) > 3 else cols[2]
    if len(cols) > 4:
        img[(n2 > 0.80) & (n3 < 0.32)] = cols[4]
    tint = 0.86 + 0.26 * n3[..., None] * 0.5 + 0.13 * n2[..., None]
    albedo = np.clip(img * tint, 0, 1)
    rough = np.clip(rough_base + 0.18 * (n2 - 0.5) + 0.10 * (n3 - 0.5), 0, 1)
    height = np.clip(0.45 * n1 + 0.35 * n2 + 0.20 * n3, 0, 1)
    return _emit(name, albedo, height, rough, strength=0.7)


def make_rust(name, seed=2401, size=512):
    rng = _rng(seed)
    n = _fbm(size, size, 6, 5, rng)
    pit = _fbm(size, size, 40, 3, _rng(seed + 1))
    streak = _fbm(size, size, 4, 3, _rng(seed + 2))
    brown = np.array([0.30, 0.13, 0.05], np.float32)
    orange = np.array([0.52, 0.25, 0.08], np.float32)
    dark = np.array([0.11, 0.07, 0.05], np.float32)
    t = np.clip((n - 0.3) * 1.6, 0, 1)[..., None]
    col = dark[None, None, :] + (brown - dark)[None, None, :] * (t * 1.2)
    col = col * (1 - (pit[..., None] * 0.45)) + orange[None, None, :] * (pit[..., None] * 0.45 * (0.4 + 0.6 * t))
    col = col * (0.84 + 0.32 * streak[..., None])
    albedo = np.clip(col, 0, 1)
    rough = np.clip(0.68 + 0.24 * pit + 0.10 * n, 0, 1)
    height = np.clip(0.5 * n + 0.5 * pit, 0, 1)
    return _emit(name, albedo, height, rough, strength=1.5)


def make_wood(name, tint=(0.42, 0.30, 0.18), seed=2501, size=512, planks=7):
    """Weathered timber planks: vertical grain lines + plank seams + knots."""
    rng = _rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    grain = _fbm(size, size, 3, 4, rng)
    fine = _fbm(size, size, 48, 2, _rng(seed + 1))
    warp = np.sin((xx / size * planks * 2 * np.pi) + 6.0 * (grain - 0.5)) * 0.5 + 0.5
    seam = np.abs(((xx / size * planks) % 1.0) - 0.5) * 2.0
    plank_shift = np.floor(xx / size * planks).astype(np.int32)
    rv = np.zeros(planks, np.float32)
    for i in range(planks):
        rv[i] = 0.78 + 0.36 * _rng(seed + 100 + i).random()
    tone = rv[plank_shift % planks]
    core = np.array(tint, np.float32)
    shade = tone * (0.72 + 0.42 * grain) * (0.90 + 0.18 * warp) * (0.94 + 0.10 * fine)
    seam_dark = np.where(seam < 0.06, 0.42, 1.0).astype(np.float32)
    albedo = np.clip(core[None, None, :] * (shade * seam_dark)[..., None], 0, 1)
    rough = np.clip(0.78 + 0.16 * grain + 0.08 * fine, 0, 1)
    height = np.clip(0.5 * warp + 0.3 * grain + 0.2 * fine + np.where(seam < 0.06, -0.4, 0.0), 0, 1)
    return _emit(name, albedo, height, rough, strength=1.8)


def make_earth(name, seed=2601, size=512):
    rng = _rng(seed)
    n = _fbm(size, size, 6, 5, rng)
    grit = _fbm(size, size, 44, 2, _rng(seed + 1))
    clod = _fbm(size, size, 14, 3, _rng(seed + 2))
    dark = np.array([0.13, 0.10, 0.065], np.float32)
    light = np.array([0.36, 0.29, 0.19], np.float32)
    col = dark[None, None, :] + (light - dark)[None, None, :] * (0.35 + 0.65 * n)[..., None]
    col = col * (0.82 + 0.30 * clod[..., None]) * (0.92 + 0.14 * grit[..., None])
    albedo = np.clip(col, 0, 1)
    rough = np.clip(0.86 + 0.12 * n, 0, 1)
    height = np.clip(0.45 * n + 0.4 * clod + 0.15 * grit, 0, 1)
    return _emit(name, albedo, height, rough, strength=1.8)


def make_canvas(name, color, seed, size=512, weave=110, rough_base=0.86, stains=0.25):
    rng = _rng(seed)
    n = _fbm(size, size, 5, 4, rng)
    n2 = _fbm(size, size, 20, 3, _rng(seed + 7))
    stain = _fbm(size, size, 3, 3, _rng(seed + 13))
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    wv = (np.sin(xx * (2 * np.pi * weave / size)) * np.sin(yy * (2 * np.pi * weave / size)) * 0.5 + 0.5)
    c = np.array(color, np.float32)
    shade = (0.80 + 0.22 * n + 0.08 * n2) * (0.94 + 0.08 * wv)
    col = c[None, None, :] * shade[..., None]
    st = np.clip((stain - 0.58) * 2.4, 0, 1) * stains
    col = col * (1 - st[..., None]) + (c * 0.45)[None, None, :] * st[..., None]
    albedo = np.clip(col, 0, 1)
    rough = np.clip(rough_base + 0.10 * n2 + 0.05 * wv, 0, 1)
    height = np.clip(0.5 * wv + 0.3 * n + 0.2 * n2, 0, 1)
    return _emit(name, albedo, height, rough, strength=1.4)


def make_hazard(name, size=512, stripes=8):
    """Yellow/black 45-degree hazard striping."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    s = ((xx + yy) / size * stripes) % 1.0
    yellow = np.array([0.86, 0.62, 0.05], np.float32)
    black = np.array([0.055, 0.055, 0.055], np.float32)
    m = (s < 0.5)[..., None]
    rng = _rng(2701)
    wear = _fbm(size, size, 30, 3, rng)
    col = np.where(m, yellow[None, None, :], black[None, None, :])
    col = col * (0.82 + 0.30 * wear[..., None])
    chalk = (wear > 0.78)[..., None]
    col = np.where(chalk, np.array([0.30, 0.28, 0.24], np.float32)[None, None, :], col)
    albedo = np.clip(col, 0, 1)
    rough = np.clip(0.55 + 0.25 * wear, 0, 1)
    height = np.clip(0.4 + 0.3 * wear, 0, 1)
    return _emit(name, albedo, height, rough, strength=0.8)


# ------------------------------------------------------------------ RGBA maps
def make_camonet_rgba(name='camonet', size=512):
    """Camo netting: leafy blotches with irregular see-through holes (alpha)."""
    rng = _rng(3101)
    n1 = _fbm(size, size, 10, 4, rng)
    n2 = _fbm(size, size, 26, 3, _rng(3111))
    n3 = _fbm(size, size, 54, 2, _rng(3121))
    green = np.array([0.17, 0.21, 0.11], np.float32)
    brown = np.array([0.28, 0.21, 0.12], np.float32)
    dark = np.array([0.07, 0.09, 0.05], np.float32)
    img = np.empty((size, size, 3), np.float32)
    img[:] = green
    img[n1 > 0.55] = brown
    img[(n2 > 0.60) & (n1 < 0.48)] = dark
    albedo = np.clip(img * (0.82 + 0.32 * n3[..., None]), 0, 1)
    # density mask: netting is mostly present but has holes
    holes = (n2 > 0.66) & (n3 < 0.42)
    edge = _fbm(size, size, 40, 2, _rng(3131))
    alpha = np.where(holes & (edge < 0.62), 0.0, 0.92).astype(np.float32)
    rgba = np.dstack([albedo, alpha])
    path = write_png_rgba(os.path.join(OUTDIR, f'{name}_rgba.png'), rgba)
    height = np.clip(0.4 * n3 + 0.35 * n2 + 0.25 * n1, 0, 1)
    normal = _nrm(height, strength=2.0)
    npath = _write(os.path.join(OUTDIR, f'{name}_normal.png'), normal)
    rpath = _write(os.path.join(OUTDIR, f'{name}_rough.png'), _rough_rgb(np.clip(0.86 + 0.1 * n3, 0, 1)))
    return path, npath, rpath


def make_smoke_rgba(name='smoke_fx', size=512):
    """Billowy smoke puff atlas tile: soft cloud, alpha fades to 0 at borders."""
    rng = _rng(3201)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = (xx / size) * 2 - 1
    v = (yy / size) * 2 - 1
    r = np.sqrt(u * u + v * v)
    n = _fbm(size, size, 5, 5, rng)
    n2 = _fbm(size, size, 14, 3, _rng(3211))
    radial = np.clip(1.0 - r * (0.82 + 0.3 * (n - 0.5)), 0, 1)
    density = np.clip(radial * 1.35 + (n - 0.5) * 0.8 + (n2 - 0.5) * 0.25, 0, 1)
    density = np.power(density, 1.1)
    alpha = np.clip((density - 0.16) * 1.7, 0, 1) * 0.62
    border = np.clip((1.0 - r) * 2.6, 0, 1)
    alpha = alpha * border * border
    # light grey top-lit, darker under-side
    shade = 0.48 + 0.40 * density + 0.14 * (n - 0.5) - 0.18 * np.clip(v, 0, 1)
    rgb = np.stack([shade * 0.96, shade * 0.96, shade * 0.97], axis=-1)
    rgba = np.dstack([np.clip(rgb, 0, 1), alpha])
    return write_png_rgba(os.path.join(OUTDIR, f'{name}_rgba.png'), rgba)


def make_flare_rgba(name='flare_fx', size=256):
    """Radial glow / muzzle flash sprite (hot core -> orange -> red -> transparent)."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = (xx / size) * 2 - 1
    v = (yy / size) * 2 - 1
    r = np.sqrt(u * u + v * v)
    ang = np.arctan2(v, u)
    spikes = 0.35 * np.cos(ang * 6.0) ** 2 + 0.20 * np.cos(ang * 10.0 + 0.6) ** 2
    fall = np.clip(1.0 - r * (1.05 - spikes), 0, 1)
    core = np.clip(1.0 - r * 2.2, 0, 1)
    alpha = np.clip(fall * 1.6, 0, 1) ** 1.3
    border = np.clip((1.0 - np.maximum(np.abs(u), np.abs(v))) * 5.0, 0, 1)
    alpha = alpha * border
    R = np.clip(0.55 + 0.75 * fall, 0, 1)
    G = np.clip(0.22 + 0.75 * core + 0.25 * fall, 0, 1)
    B = np.clip(0.06 + 0.70 * core * core, 0, 1)
    rgba = np.dstack([np.stack([R, G, B], axis=-1), alpha])
    return write_png_rgba(os.path.join(OUTDIR, f'{name}_rgba.png'), rgba)


def make_shockwave_rgba(name='shockwave_fx', size=256):
    """Dust / shockwave ring seen from above (alpha ring with noisy breakup)."""
    rng = _rng(3301)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = (xx / size) * 2 - 1
    v = (yy / size) * 2 - 1
    r = np.sqrt(u * u + v * v)
    n = _fbm(size, size, 9, 4, rng)
    ring = np.exp(-((r - (0.68 + 0.06 * (n - 0.5))) ** 2) / 0.012)
    inner = np.clip(1.0 - r, 0, 1) * 0.18
    border = np.clip((1.0 - np.maximum(np.abs(u), np.abs(v))) * 6.0, 0, 1)
    alpha = np.clip((ring * (0.65 + 0.6 * n) + inner) * np.clip((1.0 - r) * 6, 0, 1), 0, 1) * border
    shade = 0.62 + 0.28 * n
    rgb = np.stack([shade * 0.92, shade * 0.84, shade * 0.70], axis=-1)
    rgba = np.dstack([np.clip(rgb, 0, 1), alpha])
    return write_png_rgba(os.path.join(OUTDIR, f'{name}_rgba.png'), rgba)


# ------------------------------------------------------------------ registry
def _build_all():
    os.makedirs(OUTDIR, exist_ok=True)
    sets = {}
    # military paint variants
    sets['olive_paint'] = make_paint('olive_paint', (0.24, 0.27, 0.17), 2101, wear=0.55)
    sets['tan_paint'] = make_paint('tan_paint', (0.50, 0.42, 0.27), 2201, wear=0.50)
    sets['gray_paint'] = make_paint('gray_paint', (0.30, 0.32, 0.33), 2301, wear=0.45)
    sets['yellow_paint'] = make_paint('yellow_paint', (0.72, 0.52, 0.08), 2351, wear=0.65)
    sets['white_paint'] = make_paint('white_paint', (0.70, 0.70, 0.66), 2361, wear=0.35, dirt=0.25)
    sets['red_paint'] = make_paint('red_paint', (0.52, 0.07, 0.05), 2371, wear=0.25, dirt=0.15)
    # camouflage
    sets['camo_woodland'] = make_camo_blob(
        'camo_woodland',
        [(0.20, 0.25, 0.14), (0.31, 0.26, 0.16), (0.10, 0.13, 0.08), (0.14, 0.19, 0.10), (0.36, 0.32, 0.20)],
        (0.52, 0.42, 0.66), 2151, rough_base=0.62)
    sets['camo_desert'] = make_camo_blob(
        'camo_desert',
        [(0.55, 0.47, 0.31), (0.40, 0.32, 0.20), (0.28, 0.22, 0.14), (0.66, 0.58, 0.41)],
        (0.54, 0.44, 0.68), 2251, rough_base=0.66)
    sets['camo_sniper'] = make_camo_blob(
        'camo_sniper',
        [(0.14, 0.19, 0.10), (0.23, 0.19, 0.11), (0.07, 0.10, 0.06), (0.30, 0.28, 0.15)],
        (0.50, 0.40, 0.64), 2381, rough_base=0.74, scale=5)
    # weathered materials
    sets['rust'] = make_rust('rust')
    sets['wood'] = make_wood('wood')
    sets['wood_dark'] = make_wood('wood_dark', (0.27, 0.19, 0.11), seed=2511, planks=6)
    sets['earth'] = make_earth('earth')
    sets['canvas_green'] = make_canvas('canvas_green', (0.27, 0.30, 0.19), 2651, weave=120)
    sets['canvas_white'] = make_canvas('canvas_white', (0.66, 0.65, 0.59), 2661, weave=120, stains=0.30)
    sets['hazard'] = make_hazard('hazard')
    # RGBA
    camonet = make_camonet_rgba('camonet')
    smoke = make_smoke_rgba('smoke_fx')
    flare = make_flare_rgba('flare_fx')
    shock = make_shockwave_rgba('shockwave_fx')
    extra = {
        'camonet_rgba': camonet[0], 'camonet_normal': camonet[1], 'camonet_rough': camonet[2],
        'smoke_rgba': smoke, 'flare_rgba': flare, 'shockwave_rgba': shock,
    }
    return sets, extra


def ensure_military_textures():
    """Returns (sets, extra): sets[name] = (albedo, normal, rough); extra[name] = path."""
    if _CACHE:
        return _CACHE
    sets, extra = _build_all()
    for k, v in sets.items():
        for p in v:
            if not (os.path.exists(p) and os.path.getsize(p) > 0):
                raise RuntimeError(f'texture generation failed: {k} {p}')
    for k, p in extra.items():
        if not (os.path.exists(p) and os.path.getsize(p) > 0):
            raise RuntimeError(f'texture generation failed: {k} {p}')
    _CACHE.update(sets)
    _CACHE['__extra__'] = extra
    return _CACHE


if __name__ == '__main__':
    t = ensure_military_textures()
    print('MIL_TEXTURES', len(t), 'files ->', OUTDIR)
    for k, v in t.items():
        if k == '__extra__':
            print('  extra', list(v.keys()))
        else:
            print('  ', k, [os.path.basename(p) for p in v])
