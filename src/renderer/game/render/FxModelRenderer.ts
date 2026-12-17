// 模型化瞬态特效渲染：把 fx/*.glb 与 fx_support/*.glb 克隆为池化实例，
// 在命中/爆炸/开火/死亡时播放「放大 + 上升 + 透明淡出」动画（ParticleSystem 的粒子点云负责火花，本渲染器负责体块）。
import * as THREE from 'three';
import { cloneModel, type ModelLibrary } from './ModelLoader';

interface FxOpts {
  /** 生命周期内额外放大比例（相对基础缩放）。 */
  growth?: number;
  /** 每秒上升高度（米）。 */
  rise?: number;
  /** 水平旋转速度（弧度/秒）。 */
  spin?: number;
}

interface FxInstance {
  key: string;
  group: THREE.Group;
  materials: THREE.Material[];
  baseOpacity: number[];
  sx: number; sy: number; sz: number;
  age: number;
  ttl: number;
  growth: number;
  rise: number;
  spin: number;
  active: boolean;
}

const MAX_ACTIVE = 72;
const MAX_PER_KEY = 10;
const UP = new THREE.Vector3(0, 1, 0);
const _dir = new THREE.Vector3();

export class FxModelRenderer {
  readonly group = new THREE.Group();
  private readonly pools = new Map<string, FxInstance[]>();
  private readonly active: FxInstance[] = [];
  private readonly viewer = new THREE.Vector3();
  private heroView = false;

  constructor(private readonly models: ModelLibrary) {
    this.group.name = 'fx-models';
  }

  /** 每帧由 Renderer 注入当前相机位置与视角模式：近距离/越肩时跳过带大面积面片的 HD 特效模型。 */
  setViewer(pos: THREE.Vector3, heroMode: boolean): void {
    this.viewer.copy(pos);
    this.heroView = heroMode;
  }

  get activeCount(): number { return this.active.length; }

  /** 播放一个模型特效实例。模型尚未加载（或达到上限）时静默忽略。 */
  spawn(key: string, x: number, y: number, z: number, scale = 1, ttl = 0.4, opts: FxOpts = {}): void {
    const template = this.models.fx.get(key);
    if (!template || this.active.length >= MAX_ACTIVE) return;
    const inst = this.acquire(key, template);
    if (!inst) return;
    inst.age = 0;
    inst.ttl = ttl;
    inst.sx = scale; inst.sy = scale; inst.sz = scale;
    inst.growth = opts.growth ?? 0;
    inst.rise = opts.rise ?? 0;
    inst.spin = opts.spin ?? 0;
    inst.group.position.set(x, y, z);
    inst.group.quaternion.identity();
    inst.group.rotation.set(0, 0, 0);
    inst.group.scale.setScalar(scale);
    inst.group.visible = true;
    for (let i = 0; i < inst.materials.length; i++) {
      const m = inst.materials[i] as THREE.MeshStandardMaterial;
      m.transparent = true;
      m.depthWrite = false;
      m.opacity = inst.baseOpacity[i]!;
    }
    inst.active = true;
    this.active.push(inst);
  }

  private acquire(key: string, template: { scene: THREE.Group; animations: THREE.AnimationClip[]; skeleton: THREE.Skeleton | null }): FxInstance | null {
    let pool = this.pools.get(key);
    if (!pool) { pool = []; this.pools.set(key, pool); }
    for (const it of pool) if (!it.active) return it;
    if (pool.length >= MAX_PER_KEY) return null;
    const group = cloneModel(template);
    const materials: THREE.Material[] = [];
    const baseOpacity: number[] = [];
    group.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      const own = (m: THREE.Material): THREE.Material => {
        const c = m.clone();
        materials.push(c);
        baseOpacity.push((m as THREE.MeshStandardMaterial).opacity ?? 1);
        return c;
      };
      mesh.material = Array.isArray(mesh.material) ? mesh.material.map(own) : own(mesh.material);
      mesh.castShadow = false;
      mesh.receiveShadow = false;
      mesh.frustumCulled = false;
    });
    group.visible = false;
    this.group.add(group);
    const inst: FxInstance = {
      key, group, materials, baseOpacity, sx: 1, sy: 1, sz: 1, age: 0, ttl: 1, growth: 0, rise: 0, spin: 0, active: false,
    };
    pool.push(inst);
    return inst;
  }

  // —— 由 ParticleSystem 回调的高层特效 ——

  onImpact(x: number, y: number, z: number): void {
    this.spawn('smoke_puff', x, y, z, 0.38, 0.5, { growth: 1.4, rise: 0.8, spin: 1.2 });
  }

  onExplosion(x: number, y: number, z: number, radius: number): void {
    // 英雄技能半径可达 15–25 m：模型特效尺寸必须钳制，否则 3 m 的爆炸模型会放大到几十米、盖住整个基地。
    const r = Math.max(1, Math.min(radius, 25));
    // 越肩/贴近镜头的爆炸：fx_support 的 HD 模型含烟幕面片与地面圆环，近距离会变成遮天蔽日的半透明大块；
    // 近距离只保留体块型 FX（火球/烟团/碎屑）+ 圆形粒子，远距离（RTS 视角/远处战斗）才叠加 HD 冲击波/烟幕模型。
    const closeUp = this.heroView || Math.hypot(x - this.viewer.x, z - this.viewer.z) < 24;
    // 越肩视角下英雄紧贴镜头（约 5 m）：火球/烟团再缩小一档，避免糊住整个屏幕中心。
    const fireball = closeUp ? Math.min(0.85, Math.max(0.35, r * 0.1)) : Math.min(2.2, Math.max(0.5, r * 0.22));
    const smoke = closeUp ? Math.min(0.7, Math.max(0.3, r * 0.1)) : Math.min(1.5, Math.max(0.45, r * 0.25));
    const dust = closeUp ? Math.min(0.8, Math.max(0.3, r * 0.12)) : Math.min(1.3, Math.max(0.35, r * 0.2));
    this.spawn('explosion_fireball', x, y + 0.4, z, fireball, 0.45, { growth: 1.1, rise: 0.4 });
    this.spawn('smoke_puff', x, y + 0.6, z, smoke, 1.0, { growth: 1.2, rise: 1.0, spin: 0.6 });
    this.spawn('dust_debris', x, y + 0.2, z, dust, 0.8, { growth: 0.5 });
    if (closeUp) return;
    const hd = Math.min(1.5, Math.max(0.35, r * 0.12));
    const ring = Math.min(2.2, Math.max(0.35, r * 0.16));
    this.spawn('explosion_hd', x, y + 0.2, z, hd, 0.55, { growth: 0.4, spin: 0.4 });
    this.spawn('shockwave_ring', x, y + 0.08, z, ring, 0.5, { growth: 1.3 });
    // 大范围爆炸（英雄技能 / 火箭炮齐射 / 空袭）追加烟幕（同样钳制尺寸，避免大片半透明面片遮住战场）。
    if (radius >= 8) {
      const screen = Math.min(1.6, Math.max(0.8, radius * 0.08));
      this.spawn('smoke_screen', x, y, z, screen, 3.0, { growth: 0.25 });
    }
  }

  onDeath(x: number, y: number, z: number): void {
    this.spawn('dust_debris', x, y + 0.1, z, 0.6, 0.7, { growth: 0.7 });
    this.spawn('smoke_puff', x, y + 0.5, z, 0.8, 1.1, { growth: 1.2, rise: 0.9, spin: 0.8 });
  }

  onTracer(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number): void {
    const dx = x1 - x0, dy = y1 - y0, dz = z1 - z0;
    const len = Math.hypot(dx, dy, dz);
    if (len < 0.1) return;
    this.spawn('muzzle_flash', x0, y0, z0, 1.2, 0.07);
    this.spawn('shell_casing', x0, y0 - 0.35, z0, 1.0, 0.8, { rise: 1.2, spin: 6 });
    // 曳光：模型基准长 0.5 m（沿 +Y），放在射线 55% 处并拉伸到实际线段长度（上限 8 m 防止过粗）。
    const t = 0.55;
    const inst = this.spawnAt('tracer', x0 + dx * t, y0 + dy * t, z0 + dz * t, 0.06);
    if (inst) {
      _dir.set(dx / len, dy / len, dz / len);
      inst.group.quaternion.setFromUnitVectors(UP, _dir);
      const stretch = Math.min(len, 8) / 0.5;
      inst.sy = 0.06 * stretch;
      inst.ttl = 0.06;
      inst.group.scale.set(inst.sx, inst.sy, inst.sz);
    }
  }

  private spawnAt(key: string, x: number, y: number, z: number, scale: number): FxInstance | null {
    const template = this.models.fx.get(key);
    if (!template || this.active.length >= MAX_ACTIVE) return null;
    const inst = this.acquire(key, template);
    if (!inst) return null;
    inst.age = 0; inst.ttl = 0.06; inst.sx = scale; inst.sy = scale; inst.sz = scale;
    inst.growth = 0; inst.rise = 0; inst.spin = 0;
    inst.group.position.set(x, y, z);
    inst.group.visible = true;
    for (let i = 0; i < inst.materials.length; i++) {
      (inst.materials[i] as THREE.MeshStandardMaterial).opacity = inst.baseOpacity[i]!;
    }
    inst.active = true;
    this.active.push(inst);
    return inst;
  }

  update(dt: number): void {
    for (let i = this.active.length - 1; i >= 0; i--) {
      const inst = this.active[i]!;
      inst.age += dt;
      const t = inst.age / inst.ttl;
      if (t >= 1) {
        inst.active = false;
        inst.group.visible = false;
        const last = this.active.pop()!;
        if (i < this.active.length) this.active[i] = last;
        continue;
      }
      const grow = 1 + inst.growth * t;
      inst.group.scale.set(inst.sx * grow, inst.sy * grow, inst.sz * grow);
      inst.group.position.y += inst.rise * dt;
      inst.group.rotation.y += inst.spin * dt;
      const fade = Math.min(1, (1 - t) * 1.6);
      for (let k = 0; k < inst.materials.length; k++) {
        (inst.materials[k] as THREE.MeshStandardMaterial).opacity = inst.baseOpacity[k]! * fade;
      }
    }
  }

  dispose(): void {
    for (const pool of this.pools.values()) {
      for (const inst of pool) {
        this.group.remove(inst.group);
        for (const m of inst.materials) m.dispose();
      }
    }
    this.pools.clear();
    this.active.length = 0;
  }
}
