// 渲染器总装：WebGL2、场景、光照、相机、实例化单位、地形、迷雾、粒子、后处理、上下文丢失处理。
import * as THREE from 'three';
import type { World } from '../core/World';
import type { Grid } from '../nav/Grid';
import { Config } from '../core/Config';
import { TerrainRenderer } from './TerrainRenderer';
import { InstancedUnitRenderer } from './InstancedUnitRenderer';
import { CameraRig } from './CameraRig';
import { FogOfWar } from './FogOfWar';
import { ParticleSystem } from './ParticleSystem';
import { DecalPool } from './DecalPool';
import { PostFX } from './EffectComposer';
import { DebugDraw } from './DebugDraw';
import { AnimationState, animationSystem } from '../systems/AnimationSystem';
import type { VisionState } from '../systems/VisionSystem';
import { Vec3 } from '../math/Vec3';
import { Frustum } from '../math/Frustum';
import { AnimatedSoldierRenderer } from './AnimatedSoldierRenderer';
import { loadModels, modelForKind, type ModelLibrary } from './ModelLoader';
import { loadPbrTextures, PbrKind } from './PbrMaterials';

export type Quality = 'low' | 'medium' | 'high';

const _heroPos = new Vec3();
const _pv = new THREE.Matrix4();
const _frustum = new Frustum();
const _nearIds: number[] = [];

export class Renderer {
  readonly renderer: THREE.WebGLRenderer;
  readonly scene = new THREE.Scene();
  readonly camera: CameraRig;
  readonly terrain: TerrainRenderer;
  readonly units: InstancedUnitRenderer;
  readonly fog: FogOfWar;
  readonly particles: ParticleSystem;
  readonly decals: DecalPool;
  readonly postfx: PostFX;
  readonly debug: DebugDraw;
  readonly animation = new AnimationState();
  /** 写实骨骼模型库与近景动画渲染器（异步加载；未就绪时为 null）。 */
  models: ModelLibrary | null = null;
  animated: AnimatedSoldierRenderer | null = null;
  contextLost = false;
  onContextRestored: (() => void) | null = null;
  private quality: Quality = 'medium';

  constructor(canvas: HTMLCanvasElement, world: World, grid: Grid) {
    this.renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: false, // 用 FXAA 代替，省性能
      powerPreference: 'high-performance',
    });
    if (!this.renderer.capabilities.isWebGL2) {
      console.warn('WebGL2 不可用，降级到 WebGL1（Three.js 兼容模式）');
    }
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.0;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    const w = canvas.clientWidth || 1600, h = canvas.clientHeight || 900;
    this.renderer.setSize(w, h, false);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, Config.MAX_PIXEL_RATIO));

    this.scene.background = new THREE.Color(0x87b6d9);
    this.scene.fog = new THREE.Fog(0x87b6d9, 100, 250);

    this.camera = new CameraRig(w / h);
    this.units = new InstancedUnitRenderer();
    this.terrain = new TerrainRenderer(grid);
    this.fog = new FogOfWar();
    this.particles = new ParticleSystem();
    this.decals = new DecalPool();
    this.postfx = new PostFX(this.renderer, this.scene, this.camera.rtsCamera);
    this.debug = new DebugDraw();

    this.scene.add(this.terrain.mesh);
    this.scene.add(this.units.group);
    this.scene.add(this.fog.mesh);
    this.scene.add(this.particles.points);
    this.scene.add(this.decals.group);
    this.scene.add(this.debug.object);

    this.setupLights(world);
    this.applyQuality(this.quality, w, h);
    this.bindContextEvents(canvas);
  }

  private setupLights(world: World): void {
    void world;
    const hemi = new THREE.HemisphereLight(0xbfd9ff, 0x4a4a30, 0.7);
    this.scene.add(hemi);
    const sun = new THREE.DirectionalLight(0xfff4e0, 1.1);
    sun.position.set(60, 100, 40);
    sun.castShadow = true;
    sun.shadow.mapSize.set(Config.SHADOW_MAP_SIZE, Config.SHADOW_MAP_SIZE);
    const d = 130;
    sun.shadow.camera.left = -d; sun.shadow.camera.right = d;
    sun.shadow.camera.top = d; sun.shadow.camera.bottom = -d;
    sun.shadow.camera.near = 1; sun.shadow.camera.far = 300;
    sun.shadow.bias = -0.0005;
    this.scene.add(sun);
    this.scene.add(sun.target);
  }

  private bindContextEvents(canvas: HTMLCanvasElement): void {
    canvas.addEventListener('webglcontextlost', (e) => {
      e.preventDefault();
      this.contextLost = true;
      console.warn('WebGL 上下文丢失，仿真已暂停');
    });
    canvas.addEventListener('webglcontextrestored', () => {
      this.contextLost = false;
      console.warn('WebGL 上下文恢复，重建资源');
      this.onContextRestored?.();
    });
  }

  applyQuality(q: Quality, width = this.renderer.domElement.clientWidth, height = this.renderer.domElement.clientHeight): void {
    this.quality = q;
    const pr = q === 'low' ? Config.LOW_QUALITY_PIXEL_RATIO : Math.min(window.devicePixelRatio, Config.MAX_PIXEL_RATIO);
    this.renderer.setPixelRatio(pr);
    this.renderer.shadowMap.enabled = q !== 'low';
    this.fog.setEnabled(q !== 'low');
    this.postfx.configure(q, width, height);
  }
  getQuality(): Quality { return this.quality; }

  /** 异步加载写实 GLB 模型（含骨骼动画）。失败则继续使用程序化几何。 */
  async loadRealisticModels(onProgress?: (r: number, label: string) => void): Promise<boolean> {
    // 1) 真实 PBR 贴图（地面）：异步，失败回退顶点色
    const pbr = await loadPbrTextures((r) => onProgress?.(r * 0.4, '加载真实 PBR 贴图'));
    const applied = this.terrain.applyPbr(pbr.get(PbrKind.Ground) ?? null);
    if (!applied) this.terrain.useFallback();

    // 2) 写实 GLB 骨骼模型
    const lib = await loadModels((r, label) => onProgress?.(0.4 + r * 0.6, label));
    this.models = lib;
    if (!lib.soldier && !lib.hero && !lib.worker) return applied;
    this.animated = new AnimatedSoldierRenderer(lib);
    this.scene.add(this.animated.group);
    return true;
  }

  resize(width: number, height: number): void {
    this.renderer.setSize(width, height, false);
    this.camera.setAspect(width / height);
    this.postfx.setSize(width, height);
  }

  /** 主渲染：更新相机、单位实例、迷雾、粒子、动画，然后出图。 */
  render(world: World, vision: VisionState, dt: number, alpha: number, heroPos: Vec3 | null): void {
    if (this.contextLost) return;
    // 英雄渲染位置（alpha 插值）
    if (heroPos) {
      _heroPos.copy(heroPos);
    }
    this.camera.update(dt, heroPos, alpha);
    const activeCam = this.camera.active;
    this.postfx.setCamera(activeCam);

    // 视锥（动画剔除用），复用模块级对象零分配
    _pv.multiplyMatrices(activeCam.projectionMatrix, activeCam.matrixWorldInverse);
    _frustum.setFromProjectionView(_pv);
    animationSystem(world, this.animation, dt, _frustum, activeCam);

    this.units.update(world, activeCam, alpha, this.animation.phase);
    // 写实近景单位：英雄模式下英雄 + 镜头附近单位（最多 24 个，避免动画开销爆炸）。
    if (this.animated && this.models) {
      _nearIds.length = 0;
      const camPos = activeCam.position;
      for (let id = 0; id < Config.MAX_ENTITIES && _nearIds.length < 24; id++) {
        if (!world.entities.isAlive(id)) continue;
        const kind = world.unit.kind[id]!;
        if (kind > 4) continue; // 只渲染步兵/英雄
        if (world.unit.heroFlag[id] === 1 || this.camera.heroMode) { _nearIds.push(id); continue; }
        const dx = world.transform.px[id]! - camPos.x, dz = world.transform.pz[id]! - camPos.z;
        if (dx * dx + dz * dz < 35 * 35) _nearIds.push(id);
      }
      const kind = world.unit.heroFlag[_nearIds[0] ?? -1] === 1 ? 4 : 2;
      const model = modelForKind(this.models, kind as never) ?? this.models.soldier;
      this.animated.update(world, activeCam, dt, alpha, _nearIds, model);
    }
    this.fog.update(vision);
    this.particles.update(dt);
    this.decals.update(dt);
    this.postfx.render();
  }

  dispose(): void {
    this.units.dispose(); this.terrain.dispose(); this.fog.dispose();
    this.particles.dispose(); this.decals.dispose(); this.postfx.dispose();
    this.debug.dispose(); this.renderer.dispose();
  }
}
