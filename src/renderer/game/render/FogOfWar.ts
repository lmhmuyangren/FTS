// 战争迷雾：64x64 动态纹理，自定义 Shader 叠加到地面，三态（未探索/已探索/可见）。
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
          vUv = uv;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: /* glsl */`
        uniform sampler2D uFog;
        uniform float uEnabled;
        varying vec2 vUv;
        void main() {
          if (uEnabled < 0.5) discard;
          float v = texture2D(uFog, vUv).r;
          // v: 0=未探索(全黑), 0.5=已探索(半暗), 1=可见(透明)
          float alpha = 1.0 - v;
          vec3 color = mix(vec3(0.0), vec3(0.05, 0.06, 0.08), v);
          gl_FragColor = vec4(color, alpha * 0.92);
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
      const state = vision.visible[i]!;
      // 红通道存三态：0 / 0.5 / 1
      this.data[i * 4] = state === 2 ? 255 : state === 1 ? 128 : 0;
      this.data[i * 4 + 1] = 0;
      this.data[i * 4 + 2] = 0;
      this.data[i * 4 + 3] = 255;
    }
    this.texture.needsUpdate = true;
  }

  setEnabled(on: boolean): void { this.uniforms.uEnabled.value = on ? 1 : 0; }

  dispose(): void {
    this.texture.dispose();
    this.mesh.geometry.dispose();
    (this.mesh.material as THREE.Material).dispose();
  }
}
