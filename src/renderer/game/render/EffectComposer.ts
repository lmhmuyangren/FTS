// 可选后处理：Bloom + FXAA（可通过设置关闭；低配模式自动降级）。
import * as THREE from 'three';
import { EffectComposer as ThreeComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { FXAAShader } from 'three/addons/shaders/FXAAShader.js';

export class PostFX {
  private composer: ThreeComposer | null = null;
  private bloom: UnrealBloomPass | null = null;
  private fxaa: ShaderPass | null = null;
  enabled = true;

  constructor(
    private readonly renderer: THREE.WebGLRenderer,
    private readonly scene: THREE.Scene,
    private readonly camera: THREE.Camera,
  ) {}

  /** 根据画质档位重建后处理链。 */
  configure(quality: 'low' | 'medium' | 'high', width: number, height: number): void {
    if (quality === 'low') { this.enabled = false; this.dispose(); return; }
    this.enabled = true;
    this.dispose();
    const composer = new ThreeComposer(this.renderer);
    const renderPass = new RenderPass(this.scene, this.camera);
    composer.addPass(renderPass); this.renderPass = renderPass;
    if (quality === 'high') {
      const bloom = new UnrealBloomPass(new THREE.Vector2(width, height), 0.5, 0.4, 0.85);
      composer.addPass(bloom); this.bloom = bloom;
    }
    const fxaa = new ShaderPass(FXAAShader);
    const pixelRatio = this.renderer.getPixelRatio();
    fxaa.material.uniforms['resolution']!.value.set(1 / (width * pixelRatio), 1 / (height * pixelRatio));
    composer.addPass(fxaa); this.fxaa = fxaa;
    this.composer = composer;
  }

  setSize(width: number, height: number): void {
    if (!this.composer) return;
    this.composer.setSize(width, height);
    const pixelRatio = this.renderer.getPixelRatio();
    this.fxaa?.material.uniforms['resolution']!.value.set(1 / (width * pixelRatio), 1 / (height * pixelRatio));
  }

  /** 切换相机（RTS / 英雄）时更新 RenderPass。 */
  setCamera(camera: THREE.Camera): void {
    if (this.renderPass) this.renderPass.camera = camera;
  }
  private renderPass: RenderPass | null = null;

  render(): void {
    if (this.enabled && this.composer) this.composer.render();
    else this.renderer.render(this.scene, this.camera as THREE.Camera);
  }

  dispose(): void {
    this.composer?.dispose(); this.composer = null;
    this.bloom = null; this.fxaa = null; this.renderPass = null;
  }
}
