# 运行时资源目录

本目录存放游戏实际加载的美术资源，构建时由 `tools/build/copy-assets.mjs`
整体复制到 `out/renderer/assets/` 并打进 `app.asar`：

- `models/`：写实士兵/工程兵/英雄（Blender 5.3.1 + MPFB2 真人肉体 + 工装 + 83 件战术穿戴，9 个 `Gear_*` 网格 /
  53 骨骼 / 18 材质 / 12 段动捕 / 43,534 tris）与 4 个职业变体（`medic/recon/gunner/sniper.glb`）、
  19 个运行时道具（12 个 Poly Haven CC0 摄影测量 + `props/supply_crate.glb` + 6 个 v4 旧版占位道具 `prop_Prop_*.glb`，烘焙 PBR + TANGENT）、
  15 辆载具（`vehicles/`：t64/bmpt + 10 辆补充集程序化载具 + HIMARS/D-30/Pantsir）、
  8 栋建筑（`buildings/`：hq/barracks/factory + outpost/field_outpost/research/helipad/medical_tent）、
  8 件工事（`fortifications/`）、
  8 把武器（`weapons/`：并行应用的 rifle/sniper/pistol + 补充集 mg/atgm_launcher/mortar/rpg/grenade）、
  6+3 个 FX（`fx/` 并行应用产出 + `fx_support/` 补充集中的 smoke_screen/shockwave_ring/explosion_hd；`fx_support/airstrike_beacon.glb` 作为可建造空袭信标）。
  **以上全部已接入运行时**（`ModelLoader` 75 个模型键，首屏全量加载，对应 `EntityKind` 12–45）。
  运行时 GLB 的内嵌贴图已由 `tools/optimize_runtime_glbs.py` 重编码（不透明 PNG→JPEG q90、带 alpha PNG 限长边 512），
  只改图片 bufferView（并行应用只读的 `weapons/{rifle,sniper,pistol}.glb` 跳过不改），原始文件备份在 `build-temp/glb-backup-pre-opt/`，模型目录由 324 MB 降到 201 MB。
  来源、面数、许可与生成脚本见 [`models/MANIFEST.md`](models/MANIFEST.md) 与 [`docs/DEFILADE_SET.md`](../../../../docs/DEFILADE_SET.md)。
- `textures/pbr/`：28 张 Poly Haven CC0 地面 PBR 贴图（albedo/normal/rough/AO）。
- `textures/character/`：程序化角色与建筑的 PBR 贴图及变体派生主色（`camo_hero_albedo.png`、
  `camo_worker_albedo.png`、`boots_dark_albedo.png`）；多数已内嵌 GLB，这里保留源文件便于比对/重新打包。

资源缺失或加载失败时，运行时自动回退程序化几何与顶点色地形，玩法闭环不受影响：

- 单位：`InstancedUnitRenderer.ts` 用胶囊/立方体/圆柱/八面体占位。
- 道具/载具/建筑：`PropRenderer` / `VehicleRenderer` / `BuildingRenderer`
  在对应 GLB 未加载时保留实例化几何。
- 地形：`TerrainRenderer.ts` 用程序化顶点色。
- 音效：`SoundBank.ts` 用 Web Audio 程序化合成，不依赖音频文件。

重新生成：见 [`docs/BUILD.md`](../../../../docs/BUILD.md) 的「写实资产管线」。
