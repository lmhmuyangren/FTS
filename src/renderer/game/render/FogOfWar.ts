// 战争迷雾：128x128 动态纹理（2m/格），自定义 Shader 叠加到地面，三态（未探索/已探索/可见）。
// 每 0.2s 更新一次（由 VisionSystem 驱动），非每帧。
import * as THREE from 'three';
import { Config } from '../core/Config';
import type { VisionState } from '../systems/VisionSystem';

const G = Config.FOG_GRID;

export class FogOfWar {
  readonly mesh: THREE.Mesh;
  private readonly data = new Uint8Array(G * G * 4);
  private readonly texture: THREE.DataTexture;
  private lastVersion = -1;
  private readonly uniforms: { uFog: { value: THREE.Texture }; uEnabled: { value: number } };

  constructor() {
    // 初始化为未探索（黑色）
    for (let i = 0; i < G * G; i++) { this.data[i * 4] = 0; this.data[i * 4 + 1] = 0; }
    this.texture = new THREE.DataTexture(this.data, G, G, THREE.RGBAFormat);
    this.texture.magFilter = THREE.LinearFilter;
    this.texture.minFilter = THREE.LinearFilter;
    this.texture.needsUpdate = true;

    this.uniforms = { uFog: { value: this.texture }, uEnabled: { value: 1 } };
    const material = new THREE.ShaderMaterial({
      uniforms: this.uniforms as unknown as Record<string, THREE.IUniform>,
      transparent: true,
      depthWrite: false,
      vertexShader: /* glsl */`
        varying vec2 vUv;
        void main() {
          // PlaneGeometry 绕 X 轴 -90° 后，UV 的 V 轴指向 -Z，而视野纹理按 +Z 递增写入；
          // 这里翻转 V，否则可见圆盘会在地图上沿 Z 轴镜像到另一侧（基地看起来永远是黑的）。
          vUv = vec2(uv.x, 1.0 - uv.y);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: /* glsl */`
        uniform sampler2D uFog;
        uniform float uEnabled;
        varying vec2 vUv;
        float fogAt(vec2 uv) {
          return texture2D(uFog, uv).r;
        }
        void main() {
          if (uEnabled < 0.5) discard;
          // 5 点模糊：64/128 网格的整格台阶在近景会明显锯齿，羽化约 2 个纹素。
          vec2 texel = vec2(${(1 / G).toFixed(6)});
          float v = fogAt(vUv) * 0.4
            + fogAt(vUv + vec2(texel.x, 0.0)) * 0.15
            + fogAt(vUv - vec2(texel.x, 0.0)) * 0.15
            + fogAt(vUv + vec2(0.0, texel.y)) * 0.15
            + fogAt(vUv - vec2(0.0, texel.y)) * 0.15;
          // v: 0=未探索, 0.5=已探索, 1=可见
          // 未探索用「深蓝半透明」而不是纯黑：既能区分未探索/已探索，又不会让战场像被黑布盖住一样看不清。
          float alpha = (1.0 - v) * 0.78;
          vec3 color = mix(vec3(0.035, 0.05, 0.075), vec3(0.06, 0.075, 0.10), v * 2.0);
          gl_FragColor = vec4(color, alpha);
        }
      `,
    });
    const size = Config.GRID_SIZE * Config.CELL_SIZE;
    const geo = new THREE.PlaneGeometry(size, size);
    geo.rotateX(-Math.PI / 2);
    this.mesh = new THREE.Mesh(geo, material);
    this.mesh.position.y = 6; // 覆盖在地形之上、单位之下（用 depthTest 关闭避免遮挡）
    (material as THREE.ShaderMaterial).depthTest = false;
    this.mesh.renderOrder = 10;
    this.mesh.name = 'fog';
  }

  /** 视野版本变化时上传纹理（每 0.2s）。 */
  update(vision: VisionState): void {
    if (vision.version === this.lastVersion) return;
    this.lastVersion = vision.version;
    for (let i = 0; i < G * G; i++) {
      // 三态来源：当前可见(2) / 已探索(1) / 未探索(0)。
      const state = vision.visible[i] === 2 ? 2 : vision.explored[i] === 1 ? 1 : 0;
      // 红通道存三态：0 / 0.5 / 1
      this.data[i * 4] = state === 2 ? 255 : state === 1 ? 128 : 0;
      this.data[i * 4 + 1] = 0;
      this.data[i * 4 + 2] = 0;
      this.data[i * 4 + 3] = 255;
    }
    this.texture.needsUpdate = true;
  }

  setEnabled(on: boolean): void { this.uniforms.uEnabled.value = on ? 1 : 0; }

  /** WebGL 上下文恢复后强制重传迷雾纹理。 */
  invalidate(): void { this.lastVersion = -1; this.texture.needsUpdate = true; }

  dispose(): void {
    this.texture.dispose();
    this.mesh.geometry.dispose();
    (this.mesh.material as THREE.Material).dispose();
  }
}
