// 真实 PBR 材质加载：把 Poly Haven CC0 摄影测量贴图（1k JPG）接入 Three.js MeshStandardMaterial。
// 贴图缺失时自动回退到程序化顶点色资源，保证工程可离线运行。
import * as THREE from 'three';

export interface PbrSet {
  map: THREE.Texture | null;
  normalMap: THREE.Texture | null;
  roughnessMap: THREE.Texture | null;
  aoMap: THREE.Texture | null;
}

export const enum PbrKind { Ground = 0, Gravel = 1, Rock = 2, Metal = 3, Wood = 4, Concrete = 5 }

const TEXTURE_IDS: Record<PbrKind, string> = {
  [PbrKind.Ground]: 'dirt',
  [PbrKind.Gravel]: 'gravel',
  [PbrKind.Rock]: 'rock_face',
  [PbrKind.Metal]: 'blue_metal_plate',
  [PbrKind.Wood]: 'wood_table',
  [PbrKind.Concrete]: 'brick_wall_10',
};

/** 异步加载 PBR 贴图集（缺图不报错，返回 null 通道）。
 *  默认只加载地形实际使用的 Ground（4 张，其余 5 套从未被渲染器引用，避免启动时白白解码 20 张 1k 贴图）。 */
export async function loadPbrTextures(
  onProgress?: (r: number) => void,
  kinds: readonly PbrKind[] = [PbrKind.Ground],
): Promise<Map<PbrKind, PbrSet>> {
  const loader = new THREE.TextureLoader();
  const result = new Map<PbrKind, PbrSet>();
  const load = (url: string, srgb = false): Promise<THREE.Texture | null> =>
    new Promise((resolve) => {
      loader.load(url, (t) => {
        t.wrapS = t.wrapT = THREE.RepeatWrapping;
        // 只有 albedo 是 sRGB；法线/粗糙度/AO 必须保持线性，否则会压暗并扭曲光照。
        t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
        // 各向异性过滤：斜视角下 32× 平铺地面贴图保持清晰（默认 1 会明显发糊）。
        t.anisotropy = 8;
        resolve(t);
      }, undefined, () => resolve(null));
    });

  let done = 0;
  await Promise.all(kinds.map(async (kind) => {
    const id = TEXTURE_IDS[kind];
    const base = `assets/textures/pbr/${id}`;
    const [map, normalMap, roughnessMap, aoMap] = await Promise.all([
      load(`${base}_diffuse.jpg`, true),
      load(`${base}_nor_gl.jpg`),
      load(`${base}_rough.jpg`),
      load(`${base}_ao.jpg`),
    ]);
    result.set(kind, { map, normalMap, roughnessMap, aoMap });
    done++;
    onProgress?.(done / Math.max(1, kinds.length));
  }));
  return result;
}

/** 用 PBR 贴图集构建材质（贴图缺失时保留默认色）。 */
export function buildPbrMaterial(set: PbrSet, color = 0xffffff): THREE.MeshStandardMaterial {
  const mat = new THREE.MeshStandardMaterial({
    color,
    map: set.map,
    normalMap: set.normalMap,
    roughnessMap: set.roughnessMap,
    aoMap: set.aoMap,
    roughness: 0.9,
    metalness: 0.0,
  });
  if (set.map) set.map.repeat.set(32, 32);
  if (set.normalMap) set.normalMap.repeat.set(32, 32);
  if (set.roughnessMap) set.roughnessMap.repeat.set(32, 32);
  if (set.aoMap) set.aoMap.repeat.set(32, 32);
  return mat;
}
