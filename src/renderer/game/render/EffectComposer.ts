// 可选后处理：高画质才走 EffectComposer（UnrealBloom + 4×MSAA 离屏 RT + OutputPass）；
// 中/低画质直接渲染到默认帧缓冲（画布开启 antialias MSAA，比原来的 FXAA 全屏模糊更清晰也更快）。
import * as THREE from 'three';
import { EffectComposer as ThreeComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

export class PostFX {
  private composer: ThreeComposer | null = null;
  private renderPass: RenderPass | null = null;
  enabled = false;

  /** 当前出图相机（RTS / 英雄切换时由 Renderer 同步更新，直接渲染路径也必须跟随）。 */
  private activeCamera: THREE.Camera;

  constructor(
    private readonly renderer: THREE.WebGLRenderer,
    private readonly scene: THREE.Scene,
    camera: THREE.Camera,
  ) {
    this.activeCamera = camera;
  }

  /** 根据画质档位重建后处理链：仅 high 启用 Bloom 合成器，medium/low 直接出图。 */
  configure(quality: 'low' | 'medium' | 'high', width: number, height: number): void {
    this.dispose();
    if (quality !== 'high') { this.enabled = false; return; }
    this.enabled = true;
    const composer = new ThreeComposer(this.renderer);
    // WebGL2 多重采样离屏渲染目标：Bloom 合成链同样保持 4×MSAA 边缘锐利（不再叠加会发糊的 FXAA）。
    composer.renderTarget1.samples = 4;
    composer.renderTarget2.samples = 4;
    const renderPass = new RenderPass(this.scene, this.activeCamera);
    composer.addPass(renderPass);
    this.renderPass = renderPass;
    composer.addPass(new UnrealBloomPass(new THREE.Vector2(width, height), 0.45, 0.4, 0.85));
    // EffectComposer 在离屏 RT 中渲染时不会自动做色调映射/sRGB 编码；
    // 少了 OutputPass 会把线性颜色直接显示，画面会暗 3–5 倍。
    composer.addPass(new OutputPass());
    this.composer = composer;
  }

  setSize(width: number, height: number): void {
    if (!this.composer) return;
    this.composer.setSize(width, height);
  }

  /** 切换相机（RTS / 英雄）时更新直接渲染相机与 RenderPass。 */
  setCamera(camera: THREE.Camera): void {
    this.activeCamera = camera;
    if (this.renderPass) this.renderPass.camera = camera;
  }

  render(): void {
    if (this.enabled && this.composer) this.composer.render();
    else this.renderer.render(this.scene, this.activeCamera);
  }

  dispose(): void {
    this.composer?.dispose();
    this.composer = null;
    this.renderPass = null;
    this.enabled = false;
  }
}
