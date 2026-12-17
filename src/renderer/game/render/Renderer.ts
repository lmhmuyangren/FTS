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
import { BuildingRenderer, structureModelKinds } from './BuildingRenderer';
import {
  CORE_MODEL_KEYS, BACKGROUND_MODEL_KEYS, createModelLibrary, loadModelKeys, modelForKind,
  type ModelLibrary,
} from './ModelLoader';
import { FxModelRenderer } from './FxModelRenderer';
import { loadPbrTextures, PbrKind } from './PbrMaterials';
import { PropRenderer } from './PropRenderer';
import { PROP_IDS, type PropPlacement } from './PropLayout';
import { VehicleRenderer, VEHICLE_MODEL_BY_KIND } from './VehicleRenderer';
import { EntityKind } from '../core/Types';
import { isInfantryKind } from '../core/Kinds';

export type Quality = 'low' | 'medium' | 'high';

const _heroPos = new Vec3();
const _pv = new THREE.Matrix4();
const _frustum = new Frustum();
const _nearIds: number[] = [];
const _nearCandidates: number[] = [];
const _emptyIds: readonly number[] = [];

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
  /** 静态摄影测量道具渲染（掩体 + 战场杂物）。 */
  props: PropRenderer | null = null;
  /** 真实 PBR 坦克（玩家 T-64 / 敌方 BMPT）。 */
  vehicles: VehicleRenderer | null = null;
  /** 写实军用建筑与工事。 */
  buildings: BuildingRenderer | null = null;
  /** 模型化瞬态特效（爆炸/命中/曳光/烟幕）。 */
  modelFx: FxModelRenderer | null = null;
  /** 加载耗时统计（毫秒）：首屏 PBR、首屏核心建筑、后台流式加载耗时（调试/性能回归用）。 */
  readonly loadStats = { pbrMs: 0, coreMs: 0, backgroundMs: 0, backgroundDone: false };
  private propLayout: readonly PropPlacement[] = [];
  private propsLoadedCount = -1;
  private faction = 'alliance';
  contextLost = false;
  onContextRestored: (() => void) | null = null;
  onContextLost: (() => void) | null = null;
  private quality: Quality = 'medium';
  private readonly grid: Grid;
  private readonly apron: THREE.Mesh;

  constructor(canvas: HTMLCanvasElement, world: World, grid: Grid) {
    this.grid = grid;
    this.renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: true, // 画布 MSAA：比全屏 FXAA 清晰，中/低画质直接渲染即可保持边缘锐利
      powerPreference: 'high-performance',
    });
    if (!this.renderer.capabilities.isWebGL2) {
      console.warn('WebGL2 不可用，降级到 WebGL1（Three.js 兼容模式）');
    }
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    // ACES 会压暗中间调；配合 1.15 曝光与 2.4 的太阳强度，白天战场才不会被压成黄昏。
    this.renderer.toneMappingExposure = 1.15;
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
    // 地图外围垫一层荒土地面：镜头贴近地图边缘时不再露出大片天蓝色背景（看起来像贴图缺失）。
    const apron = new THREE.Mesh(
      new THREE.PlaneGeometry(1400, 1400),
      new THREE.MeshStandardMaterial({ color: 0x55483a, roughness: 1, metalness: 0 }),
    );
    apron.rotation.x = -Math.PI / 2;
    apron.position.y = -0.6;
    apron.name = 'terrain-apron';
    this.apron = apron;
    this.scene.add(apron);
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
    const hemi = new THREE.HemisphereLight(0xbfd9ff, 0x6b5a3a, 1.0);
    this.scene.add(hemi);
    const sun = new THREE.DirectionalLight(0xfff4e0, 2.4);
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
      this.onContextLost?.();
    });
    canvas.addEventListener('webglcontextrestored', () => {
      this.contextLost = false;
      console.warn('WebGL 上下文恢复，重建资源');
      this.onContextRestored?.();
    });
  }

  applyQuality(q: Quality, width = this.renderer.domElement.clientWidth, height = this.renderer.domElement.clientHeight): void {
    this.quality = q;
    this.renderer.setPixelRatio(this.pixelRatio());
    this.renderer.shadowMap.enabled = q !== 'low';
    this.fog.setEnabled(q !== 'low');
    this.postfx.configure(q, width, height);
  }
  getQuality(): Quality { return this.quality; }

  /** 画质对应的像素比（低配固定 1，其它按设备 DPI 上限裁剪）。 */
  private pixelRatio(): number {
    return this.quality === 'low'
      ? Config.LOW_QUALITY_PIXEL_RATIO
      : Math.min(window.devicePixelRatio, Config.MAX_PIXEL_RATIO);
  }

  /** 由 Game 在开局/重开时注入玩家阵营（决定建筑识别色）。 */
  setFaction(faction: string): void {
    this.faction = faction;
    this.buildings?.setFaction(faction);
  }

  /** 由 Game 在地图加载后注入确定性道具布局。 */
  setPropLayout(layout: readonly PropPlacement[]): void {
    this.propLayout = layout;
    this.props?.setLayout(layout);
  }

  /** 异步加载写实 GLB 模型（含骨骼动画）。失败则继续使用程序化几何。 */
  async loadRealisticModels(onProgress?: (r: number, label: string) => void): Promise<boolean> {
    // 重开对局会再次调用：模型库（或已开始加载）时直接复用，避免重复占用显存/重复添加场景。
    if (this.models) return true;
    // 1) 地面 PBR 贴图：只加载地形实际使用的 Ground（4 张），失败回退顶点色。
    const tPbr = performance.now();
    const pbr = await loadPbrTextures((r) => onProgress?.(r * 0.25, '加载真实 PBR 贴图'));
    const applied = this.terrain.applyPbr(pbr.get(PbrKind.Ground) ?? null);
    if (!applied) this.terrain.useFallback();
    this.loadStats.pbrMs = Math.round(performance.now() - tPbr);

    // 2) 模型渲染器一次性建好；模型按阶段/按需填充到同一个 lib（渲染器每帧按 lib 实时查找）：
    //    - 首屏（遮罩期间）：仅 HQ/兵营/工厂 3 栋建筑；
    //    - 后台：英雄/工程兵/步兵、武器、模型特效、全部道具；
    //    - 按需：职业变体、载具、补充建筑/工事（渲染器首次见到对应实体时 ensureModel）。
    const lib = createModelLibrary();
    this.models = lib;
    this.props = new PropRenderer(this.grid, lib);
    this.props.setLayout(this.propLayout);
    this.scene.add(this.props.group);
    this.vehicles = new VehicleRenderer(lib);
    this.scene.add(this.vehicles.group);
    this.buildings = new BuildingRenderer(lib);
    this.buildings.setFaction(this.faction);
    this.scene.add(this.buildings.group);
    this.animated = new AnimatedSoldierRenderer(lib);
    this.scene.add(this.animated.group);
    this.modelFx = new FxModelRenderer(lib);
    this.scene.add(this.modelFx.group);
    this.particles.setModelFx(this.modelFx);

    const tCore = performance.now();
    await loadModelKeys(lib, CORE_MODEL_KEYS, undefined, (r, label) => onProgress?.(0.25 + r * 0.75, label));
    this.loadStats.coreMs = Math.round(performance.now() - tCore);
    // 后台流式加载（不阻塞进入对局；完成一个登记一个，渲染器即时启用）。
    const tBg = performance.now();
    void loadModelKeys(lib, BACKGROUND_MODEL_KEYS).then(() => {
      this.loadStats.backgroundMs = Math.round(performance.now() - tBg);
      this.loadStats.backgroundDone = true;
    });
    return applied || lib.loaded.size > 0;
  }

  /** 每帧同步「GLB 是否就绪」→ 隐藏/恢复对应的实例化回退几何（覆盖核心、后台与按需加载）。 */
  private syncModelVisibility(): void {
    const lib = this.models;
    if (!lib) return;
    for (const kind of structureModelKinds()) {
      this.units.setKindVisible(kind, !this.buildings?.hasModel(kind));
    }
    for (const key of Object.keys(VEHICLE_MODEL_BY_KIND)) {
      const kind = Number(key) as EntityKind;
      const map = VEHICLE_MODEL_BY_KIND[kind];
      this.units.setKindVisible(kind, !(map && lib.vehicles.has(map.player) && lib.vehicles.has(map.enemy)));
    }
    // 全部道具模型到齐后用真实模型重建一次道具布局（此前显示低模占位）。
    if (this.props && this.propsLoadedCount !== lib.props.size && lib.props.size >= PROP_IDS.length) {
      this.propsLoadedCount = lib.props.size;
      this.props.setLayout(this.propLayout);
    }
  }

  resize(width: number, height: number): void {
    // DPI/窗口变化时同步像素比，否则画布会一直沿用创建时的比例。
    this.renderer.setPixelRatio(this.pixelRatio());
    this.renderer.setSize(width, height, false);
    this.camera.setAspect(width / height);
    this.postfx.setSize(width, height);
  }

  /** WebGL 上下文恢复：重传动态纹理、重建后处理目标、标记材质/阴影重建。 */
  restoreAfterContextLoss(): void {
    this.fog.invalidate();
    this.particles.invalidate();
    this.renderer.shadowMap.needsUpdate = true;
    this.scene.traverse((obj) => {
      const m = (obj as THREE.Mesh).material;
      if (!m) return;
      if (Array.isArray(m)) { for (const item of m) item.needsUpdate = true; }
      else m.needsUpdate = true;
    });
    // 后处理 RT 在上下文丢失时全部失效，必须按当前画质重新创建。
    const w = this.renderer.domElement.clientWidth || 1600;
    const h = this.renderer.domElement.clientHeight || 900;
    this.postfx.configure(this.quality, w, h);
    this.renderer.setPixelRatio(this.pixelRatio());
    this.renderer.setSize(w, h, false);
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

    // 先收集写实近景单位：英雄 + 镜头附近步兵（最多 24 个，避免动画开销爆炸）。
    // 这些 id 要从实例化批次里剔除，否则队伍色胶囊会把骨骼士兵整个罩住。
    _nearIds.length = 0;
    if (this.animated && this.models) {
      const camPos = activeCam.position;
      // 英雄永远使用骨骼模型（即使不在距离阈值内）。
      if (modelForKind(this.models, EntityKind.Hero) ?? this.models.soldier) {
        for (let id = 0; id < Config.MAX_ENTITIES; id++) {
          if (world.entities.isAlive(id) && world.unit.heroFlag[id] === 1) { _nearIds.push(id); break; }
        }
      }
      // 再按距离收集近景步兵：阈值随镜头拉远而放宽（否则中景全部退化成队伍色胶囊），
      // 但最多 24 个骨骼模型，超出部分继续用实例化占位体，保证 500 单位性能预算。
      const nearRadius = Math.min(90, Math.max(40, this.camera.distance * 1.6));
      const nearRadiusSq = nearRadius * nearRadius;
      _nearCandidates.length = 0;
      for (let id = 0; id < Config.MAX_ENTITIES; id++) {
        if (!world.entities.isAlive(id)) continue;
        const kind = world.unit.kind[id]!;
        // 载具（坦克/步战车/装甲车/火炮/火箭炮）由 VehicleRenderer 用真实 GLB 渲染，不要再用士兵骨骼模型替代。
        if (!isInfantryKind(kind)) continue;
        if (world.unit.heroFlag[id] === 1) continue;
        // 该类型没有可用 GLB 时不要隐藏实例化占位体，否则单位会凭空消失。
        if (!(modelForKind(this.models, kind as EntityKind) ?? this.models.soldier)) continue;
        const dx = world.transform.px[id]! - camPos.x, dz = world.transform.pz[id]! - camPos.z;
        if (dx * dx + dz * dz < nearRadiusSq) _nearCandidates.push(id);
      }
      // 按“离相机由近到远”挑选，优先保证画面中心的单位使用写实模型。
      _nearCandidates.sort((a, b) => {
        const ax = world.transform.px[a]! - camPos.x, az = world.transform.pz[a]! - camPos.z;
        const bx = world.transform.px[b]! - camPos.x, bz = world.transform.pz[b]! - camPos.z;
        return ax * ax + az * az - (bx * bx + bz * bz);
      });
      for (let k = 0; k < _nearCandidates.length && _nearIds.length < 24; k++) {
        _nearIds.push(_nearCandidates[k]!);
      }
      this.units.setHidden(_nearIds);
    } else {
      this.units.setHidden(_emptyIds);
    }

    this.syncModelVisibility();
    this.units.update(world, activeCam, alpha, this.animation.phase);
    this.buildings?.update(world, alpha);
    if (this.vehicles) this.vehicles.update(world, alpha);
    if (this.animated && this.models) {
      this.animated.update(world, activeCam, dt, alpha, _nearIds);
    }
    this.fog.update(vision);
    this.modelFx?.setViewer(activeCam.position, this.camera.heroMode);
    this.particles.update(dt);
    this.modelFx?.update(dt);
    this.decals.update(dt);
    this.postfx.render();
  }

  dispose(): void {
    this.props?.dispose();
    this.vehicles?.dispose();
    this.buildings?.dispose();
    this.animated?.dispose();
    this.particles.setModelFx(null);
    this.modelFx?.dispose();
    this.units.dispose(); this.terrain.dispose(); this.fog.dispose();
    this.scene.remove(this.apron);
    this.apron.geometry.dispose();
    (this.apron.material as THREE.Material).dispose();
    this.particles.dispose(); this.decals.dispose(); this.postfx.dispose();
    this.debug.dispose(); this.renderer.dispose();
  }
}
