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
  /** RTS 相机参数（默认 52 m：士兵/工事/载具在 1080p 下约 30 px 高，既能看清全局也不会小成像素点）。 */
  focusX = 0; focusZ = 0; distance = 52; pitch = 60 * Math.PI / 180; yaw = 0;
  /** 过渡插值。 */
  private transition = 1;
  private readonly fromPos = new THREE.Vector3();
  private readonly toPos = new THREE.Vector3();
  private readonly fromTarget = new THREE.Vector3();
  private readonly toTarget = new THREE.Vector3();
  /** 当前实际注视点（用于切换模式时从旧朝向平滑过渡）。 */
  private readonly currentTarget = new THREE.Vector3();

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
    this.fromTarget.copy(this.currentTarget);
    this.heroMode = on;
    this.transition = 0;
    this.active = on ? this.heroCamera : this.rtsCamera;
  }

  /** 每帧更新相机位置与朝向。 */
  update(dt: number, heroPos: Vec3 | null, alpha: number): void {
    if (this.heroMode) this.updateHero(heroPos, alpha);
    else this.updateRts(dt);
    const cam = this.active;
    if (this.transition < 1) {
      this.transition = Math.min(1, this.transition + dt / Config.CAMERA_TRANSITION);
      const t = this.transition * this.transition * (3 - 2 * this.transition); // smoothstep
      // 过渡期间位置和注视点同时插值，避免位置还在飞、朝向先瞬移。
      this.toPos.copy(cam.position);
      cam.position.lerpVectors(this.fromPos, this.toPos, t);
      _target.set(
        this.fromTarget.x + (this.toTarget.x - this.fromTarget.x) * t,
        this.fromTarget.y + (this.toTarget.y - this.fromTarget.y) * t,
        this.fromTarget.z + (this.toTarget.z - this.fromTarget.z) * t,
      );
      cam.lookAt(_target.x, _target.y, _target.z);
      this.currentTarget.copy(_target);
    } else {
      cam.lookAt(this.toTarget.x, this.toTarget.y, this.toTarget.z);
      this.currentTarget.copy(this.toTarget);
    }
    cam.updateMatrixWorld();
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
    this.toTarget.set(this.focusX, 0, this.focusZ);
  }

  private updateHero(heroPos: Vec3 | null, alpha: number): void {
    if (!heroPos) return;
    void alpha;
    const cam = this.heroCamera;
    // 越肩：相机在英雄后上方（yaw 决定朝向，pitch 只影响注视高度）
    const yaw = this.heroYaw;
    const back = 5, up = 2.5, side = 1.2;
    cam.position.set(
      heroPos.x - Math.sin(yaw) * back + Math.cos(yaw) * side,
      heroPos.y + up,
      heroPos.z - Math.cos(yaw) * back - Math.sin(yaw) * side,
    );
    // 瞄准点：英雄前方（俯仰改变注视高度）
    const aimY = heroPos.y + 1.5 + Math.tan(this.heroPitch) * 20;
    this.toTarget.set(heroPos.x + Math.sin(yaw) * 20, aimY, heroPos.z + Math.cos(yaw) * 20);
  }

  heroYaw = 0;
  /** 英雄瞄准俯仰（影响相机注视点，并作为 HeroController 3D 射线射击方向的纵向分量）。 */
  heroPitch = 0;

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
