/* PlayCanvas 资产检视器：独立查看本项目的 GLB（角色/道具/载具/建筑），不改游戏运行时。
 * 引擎本地副本见 vendor/playcanvas.min.js（playcanvas@2.24.4, MIT）。
 * 通过 app.assets 加载 container 资源，instantiateRenderEntity() 生成实体；
 * 骨骼片段用 AnimComponent.addAnimationState 直接播放。 */
(async function () {
  const pc = window.pc;
  const canvas = document.getElementById('canvas');
  const status = document.getElementById('status');
  const catalog = document.getElementById('catalog');
  const clipSelect = document.getElementById('clip');

  const CATALOG = [
    ['士兵（写实 v2）', '/src/renderer/assets/models/soldier.glb'],
    ['工程兵', '/src/renderer/assets/models/worker.glb'],
    ['英雄', '/src/renderer/assets/models/hero.glb'],
    ['T-64 坦克（社区 MOD）', '/src/renderer/assets/models/vehicles/t64.glb'],
    ['BMPT 坦克（社区 MOD）', '/src/renderer/assets/models/vehicles/bmpt.glb'],
    ['指挥掩体 HQ', '/src/renderer/assets/models/buildings/hq.glb'],
    ['兵营', '/src/renderer/assets/models/buildings/barracks.glb'],
    ['战车工厂', '/src/renderer/assets/models/buildings/factory.glb'],
    ['混凝土路障', '/src/renderer/assets/models/props/concrete_road_barrier.glb'],
    ['军用木箱', '/src/renderer/assets/models/props/old_military_crate.glb'],
    ['弹药箱', '/src/renderer/assets/models/props/ammo_box.glb'],
    ['油桶', '/src/renderer/assets/models/props/Barrel_01.glb'],
    ['巨石', '/src/renderer/assets/models/props/boulder_01.glb'],
    ['便携发电机', '/src/renderer/assets/models/props/portable_generator.glb'],
  ];
  for (const [label, url] of CATALOG) {
    const opt = document.createElement('option');
    opt.value = url;
    opt.textContent = label;
    catalog.appendChild(opt);
  }

  let app;
  try {
    const device = await pc.createGraphicsDevice(canvas, { deviceTypes: ['webgl2'], antialias: true });
    const options = new pc.AppOptions();
    options.graphicsDevice = device;
    options.componentSystems = [
      pc.RenderComponentSystem, pc.CameraComponentSystem,
      pc.LightComponentSystem, pc.AnimComponentSystem,
    ];
    options.resourceHandlers = [pc.TextureHandler, pc.ContainerHandler];
    app = new pc.AppBase(canvas);
    app.init(options);
    app.setCanvasFillMode(pc.FILLMODE_FILL_WINDOW);
    app.setCanvasResolution(pc.RESOLUTION_AUTO);
    app.start();
  } catch (e) {
    status.textContent = '引擎初始化失败：' + e.message;
    return;
  }

  // 场景：暗灰摄影棚 + 柔和三点光 + 地面
  app.scene.ambientLight = new pc.Color(0.22, 0.25, 0.29);
  const camera = new pc.Entity('ViewerCamera');
  camera.addComponent('camera', {
    clearColor: new pc.Color(0.07, 0.08, 0.09),
    fov: 42, nearClip: 0.05, farClip: 500,
    toneMapping: pc.TONEMAP_ACES, gammaCorrection: pc.GAMMA_SRGB,
  });
  app.root.addChild(camera);

  function light(name, angles, color, intensity) {
    const e = new pc.Entity(name);
    e.addComponent('light', { type: 'directional', color: new pc.Color(...color), intensity, castShadows: true });
    e.setLocalEulerAngles(...angles);
    app.root.addChild(e);
  }
  light('Key', [35, 30, 0], [1, 0.95, 0.88], 1.5);
  light('Fill', [-25, -50, 0], [0.65, 0.78, 1], 0.7);
  light('Rim', [55, 205, 0], [1, 1, 1], 0.9);

  const ground = new pc.Entity('Ground');
  ground.addComponent('render', { type: 'plane', material: (() => {
    const m = new pc.StandardMaterial();
    m.diffuse = new pc.Color(0.10, 0.11, 0.12);
    m.gloss = 0.25;
    m.update();
    return m;
  })() });
  ground.setLocalScale(40, 1, 40);
  app.root.addChild(ground);

  let current = null;
  let currentAsset = null;
  let spin = false;
  let wire = false;
  let yaw = 28, pitch = 18, dist = 4, focus = new pc.Vec3(0, 1, 0);

  function clearModel() {
    if (current) { current.destroy(); current = null; }
    if (currentAsset) { app.assets.remove(currentAsset); currentAsset.unload(); currentAsset = null; }
    clipSelect.innerHTML = '<option value="">（模型动作）</option>';
  }

  function frame(entity) {
    let min = null, max = null;
    for (const mi of entity.findComponents('render').flatMap((r) => r.meshInstances)) {
      const a = mi.aabb;
      const lo = a.getMin(), hi = a.getMax();
      if (!min) { min = lo.clone(); max = hi.clone(); }
      else { min.min(lo); max.max(hi); }
    }
    if (!min) return;
    focus = new pc.Vec3((min.x + max.x) / 2, (min.y + max.y) / 2, (min.z + max.z) / 2);
    const size = Math.max(max.x - min.x, max.y - min.y, max.z - min.z, 0.2);
    dist = size * 1.9;
  }

  function load(url, label) {
    clearModel();
    status.textContent = '加载 ' + (label || url) + ' …';
    const asset = new pc.Asset('model-' + Date.now(), 'container', { url });
    currentAsset = asset;
    asset.on('load', () => {
      if (currentAsset !== asset) return;
      const entity = asset.resource.instantiateRenderEntity();
      app.root.addChild(entity);
      current = entity;
      frame(entity);
      const tracks = asset.resource.animations || [];
      if (tracks.length) {
        entity.addComponent('anim');
        for (const track of tracks) {
          entity.anim.addAnimationState(track.name, track, 1, !/die|hit|shoot|reload/.test(track.name));
        }
      }
      clipSelect.innerHTML = '<option value="">（静态姿态）</option>' +
        tracks.map((t) => `<option value="${t.name}">${t.name}</option>`).join('');
      status.textContent = `${label || url}\n${entity.findComponents('render').length} 个渲染节点 · ${tracks.length} 个动作`;
    });
    asset.on('error', () => { status.textContent = '加载失败：' + url; });
    app.assets.add(asset);
    app.assets.load(asset);
  }

  catalog.addEventListener('change', () => load(catalog.value, catalog.selectedOptions[0].textContent));
  clipSelect.addEventListener('change', () => {
    if (!current || !current.anim || !clipSelect.value) return;
    current.anim.play(clipSelect.value);
  });
  document.getElementById('wire').addEventListener('click', (e) => {
    wire = !wire;
    e.target.style.opacity = wire ? '1' : '';
    if (current) for (const r of current.findComponents('render')) for (const mi of r.meshInstances) {
      mi.material.wireframe = wire; mi.material.update();
    }
  });
  document.getElementById('spin').addEventListener('click', (e) => {
    spin = !spin; e.target.style.opacity = spin ? '1' : '';
  });
  document.getElementById('reset').addEventListener('click', () => { yaw = 28; pitch = 18; });

  // 鼠标轨道控制
  let drag = false, lastX = 0, lastY = 0;
  canvas.addEventListener('pointerdown', (e) => { drag = true; lastX = e.clientX; lastY = e.clientY; });
  window.addEventListener('pointerup', () => { drag = false; });
  window.addEventListener('pointermove', (e) => {
    if (!drag) return;
    yaw += (e.clientX - lastX) * 0.35;
    pitch = Math.max(-80, Math.min(80, pitch - (e.clientY - lastY) * 0.3));
    lastX = e.clientX; lastY = e.clientY;
  });
  canvas.addEventListener('wheel', (e) => { dist = Math.max(0.6, dist * (1 + Math.sign(e.deltaY) * 0.1)); e.preventDefault(); }, { passive: false });
  window.addEventListener('dragover', (e) => e.preventDefault());
  window.addEventListener('drop', (e) => {
    e.preventDefault();
    const f = e.dataTransfer.files[0];
    if (f && /\.glb$/i.test(f.name)) load(URL.createObjectURL(f), f.name);
  });
  window.addEventListener('resize', () => app.resizeCanvas());

  app.on('update', (dt) => {
    if (spin) yaw += dt * 22;
    const rad = pitch * Math.PI / 180;
    camera.setPosition(
      focus.x + Math.sin(yaw * Math.PI / 180) * Math.cos(rad) * dist,
      focus.y + Math.sin(rad) * dist,
      focus.z + Math.cos(yaw * Math.PI / 180) * Math.cos(rad) * dist,
    );
    camera.lookAt(focus);
  });

  load(catalog.value, catalog.selectedOptions[0].textContent);
})();
