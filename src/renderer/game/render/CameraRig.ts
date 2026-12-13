// 相机装置：RTS 俯视（正交/透视混合，俯角 45°–80°）与英雄越肩（FOV70）双模式，0.35s 平滑过渡。
import * as THREE from 'three';
import { Config } from '../core/Config';
import { Vec3 } from '../math/Vec3';

const _target = new Vec3();

export class CameraRig {
  readonly rtsCamera: THREE.PerspectiveCamera;
  readonly heroCamera: THREE.PerspectiveCamera;
  active: THREE.PerspectiveCamera;
  /** 当前模式：false=RTS, true=英雄。 */
  heroMode = false;
  /** RTS 相机参数。 */
  focusX = 0; focusZ = 0; distance = 70; pitch = 60 * Math.PI / 180; yaw = 0;
  /** 过渡插值。 */
  private transition = 1;
  private readonly fromPos = new THREE.Vector3();
  private readonly toPos = new THREE.Vector3();
  private readonly fromTarget = new THREE.Vector3();
  private readonly toTarget = new THREE.Vector3();

  constructor(aspect: number) {
    this.rtsCamera = new THREE.PerspectiveCamera(50, aspect, 0.5, 1000);
    this.heroCamera = new THREE.PerspectiveCamera(Config.HERO_FOV, aspect, 0.1, 1000);
    this.active = this.rtsCamera;
    this.updateRts(0);
  }

  /** 切换模式，启动 0.35s 平滑过渡。 */
  setHeroMode(on: boolean): void {
    if (this.heroMode === on) return;
    this.fromPos.copy(this.active.position);
    this.fromTarget.set(this.focusX, 0, this.focusZ);
    this.heroMode = on;
    this.transition = 0;
    this.active = on ? this.heroCamera : this.rtsCamera;
  }

  /** 每帧更新相机位置与朝向。 */
  update(dt: number, heroPos: Vec3 | null, alpha: number): void {
    if (this.heroMode) this.updateHero(heroPos, alpha);
    else this.updateRts(dt);
    if (this.transition < 1) {
      this.transition = Math.min(1, this.transition + dt / Config.CAMERA_TRANSITION);
      const t = this.transition * this.transition * (3 - 2 * this.transition); // smoothstep
      // 过渡期间把活动相机位置从旧位置插值到新位置
      const dest = this.heroMode ? this.heroCamera : this.rtsCamera;
      this.toPos.copy(dest.position);
      dest.position.lerpVectors(this.fromPos, this.toPos, t);
    }
  }

  private updateRts(dt: number): void {
    void dt;
    const cam = this.rtsCamera;
    const horizontal = Math.cos(this.pitch) * this.distance;
    const y = Math.sin(this.pitch) * this.distance;
    cam.position.set(
      this.focusX + Math.sin(this.yaw) * horizontal,
      y,
      this.focusZ + Math.cos(this.yaw) * horizontal,
    );
    cam.lookAt(this.focusX, 0, this.focusZ);
    cam.updateMatrixWorld();
  }

  private updateHero(heroPos: Vec3 | null, alpha: number): void {
    const cam = this.heroCamera;
    if (!heroPos) return;
    // 越肩：相机在英雄后上方
    const yaw = this.heroYaw;
    const back = 5, up = 2.5, side = 1.2;
    const hx = THREE.MathUtils.lerp(0, heroPos.x, 1); // 渲染位置（alpha 由外部已插值）
    void alpha;
    cam.position.set(
      hx - Math.sin(yaw) * back + Math.cos(yaw) * side,
      heroPos.y + up,
      heroPos.z - Math.cos(yaw) * back - Math.sin(yaw) * side,
    );
    // 瞄准点：英雄前方
    _target.set(heroPos.x + Math.sin(yaw) * 20, heroPos.y + 1.5, heroPos.z + Math.cos(yaw) * 20);
    cam.lookAt(_target.x, _target.y, _target.z);
    cam.updateMatrixWorld();
  }

  heroYaw = 0;

  /** RTS 相机平移（WASD）。 */
  pan(dx: number, dz: number): void {
    const c = Math.cos(this.yaw), s = Math.sin(this.yaw);
    this.focusX += dx * c - dz * s;
    this.focusZ += dx * s + dz * c;
    const lim = Config.MAP_EXTENT - 10;
    this.focusX = Math.max(-lim, Math.min(lim, this.focusX));
    this.focusZ = Math.max(-lim, Math.min(lim, this.focusZ));
  }

  /** 缩放。 */
  zoom(delta: number): void {
    this.distance = Math.max(20, Math.min(140, this.distance + delta));
  }

  /** 旋转（中键拖拽）。 */
  rotate(delta: number): void { this.yaw += delta; }

  /** 俯角调整。 */
  setPitch(p: number): void {
    this.pitch = Math.max(Config.CAMERA_MIN_PITCH, Math.min(Config.CAMERA_MAX_PITCH, p));
  }

  /** 回到基地。 */
  focusOn(x: number, z: number): void { this.focusX = x; this.focusZ = z; }

  setAspect(aspect: number): void {
    this.rtsCamera.aspect = aspect; this.rtsCamera.updateProjectionMatrix();
    this.heroCamera.aspect = aspect; this.heroCamera.updateProjectionMatrix();
  }
}
