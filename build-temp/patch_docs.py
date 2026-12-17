import io, os

ROOT = r"C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\rts-game"


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


def write(rel, s):
    open(os.path.join(ROOT, rel), "w", encoding="utf-8").write(s)


def must_replace(s, old, new, tag):
    assert old in s, "NOT FOUND: " + tag
    return s.replace(old, new, 1)


# ---------------- asset-pipeline/README.md ----------------
p = "asset-pipeline/README.md"
s = read(p)
s += """

---

## 交付物 3：Defilade 资产补充集（2026-12-17）

对照 Defilade 图鉴截图中缺少的模型种类，补充 **39 个运行时 GLB**（32 个全新原创程序化资产 +
3 个 Defilade 社区 MOD 载具转制 + 4 个角色职业变体），全套走同一 Blender 5.3.1 管线：
单一网格多材质 → `Smart UV Project` + `Pack Islands`（全部落在 [0,1]、无重叠）→ LOD1（45%）/
LOD2（16%）+ `-col` 包围盒碰撞 → GLB（LOD0 运行期 + LOD0/1/2+col 管线）+ FBX（LOD0+col）+
源 `.blend` + 指标 JSON；PBR 为程序化 BaseColor + Normal + Roughness/Metallic 贴图（17 套新贴图 +
既有 `lib_textures.py` 贴图，输出 `textures/defilade_set/`，6.7 MB）。

| 分组 | 资产数 | LOD0 三角形 | 文件 | 指标 |
|---|---:|---:|---|---|
| 工事 `fortifications/` | 8 | 23,628 | 铁丝网 / 地雷 / 伪装网 / 坦克壕沟 / 混凝土墙 / 机枪阵地 / 掩体 / 混凝土掩体 | `defilade_fortifications_metrics.json` |
| 建筑 `buildings/` | 5 | 36,096 | 前哨基地 / 野战哨所 / 研究所 / 直升机坪 / 医疗帐篷 | `defilade_buildings_metrics.json` |
| 程序化载具 `vehicles/` | 10 | 124,320 | 补给卡车 / 弹药卡车 / 主战坦克 / 步兵战车 / 8×8 装甲车 / 自行高炮 / 激光防空车 / 武装直升机 / 通用直升机 / 挖掘机 | `defilade_vehicles_metrics.json` |
| MOD 载具 `vehicles/` | 3 | 63,609 | `mlrs_himars` / `howitzer_d30` / `spaag_pantsir`（转制 + LOD1/2 + 碰撞 + FBX，保留原作者署名 extras） | `defilade_mod_vehicles_metrics.json` |
| 支援武器 `weapons/` | 5 | 14,106 | `mg` / `atgm_launcher` / `mortar` / `rpg` / `grenade`（未触碰并行应用的 rifle/sniper/pistol） | `defilade_weapons_metrics.json` |
| FX 补充 `fx_support/` | 4 | 2,494 | `airstrike_beacon` / `smoke_screen` / `shockwave_ring` / `explosion_hd`（RGBA alphaMode=BLEND） | `defilade_fx_support_metrics.json` |
| 角色职业 | 4 | 174,136 | `medic.glb` / `recon.glb` / `gunner.glb` / `sniper.glb`（同 53 骨 / 12 clip，各含 LOD1/2、FBX、胶囊碰撞） | `defilade_classes_metrics.json` |

- 源 `.blend`：`blend/fortifications/SM_*.blend`、`blend/buildings/SM_*.blend`、`blend/vehicles/SM_*.blend`、
  `blend/weapons/SM_*.blend`、`blend/fx_support/SM_*.blend`；角色职业位于 `models/characters/<class>/`。
- 脚本：`tools/blender/lib_kit.py`、`lib_textures_mil.py`、`generate_defilade_{fortifications,buildings,vehicles,weapons,fx_support}.py`、
  `convert_defilade_mod_vehicles.py`、`export_class_variants.py`；展示由 `build_showcase.py` 扩展（15 行 / 3 列 / 75 件）。
- 最新计数：运行期模型 76 个 GLB、管线模型 56 个 GLB + 41 个 FBX；`tools/audit_assets.py` 审计 **132 assets**
  （新资产全部含 UV/NORMAL/TANGENT/PBR/LOD/碰撞）；Godot 4.5.1 导入验证 **132/132 ok**。
  （上文 `已知限制` 中「42 个 GLB 中仅 8 个内嵌 TANGENT」为补充集之前的历史数字；新资产全部内嵌 TANGENT，角色 GLB 与既有角色一致由引擎推导。）
- 逐项指标、覆盖对照与限制详见 [`docs/DEFILADE_SET.md`](../docs/DEFILADE_SET.md)，逐资产渲染见 `screenshots/defilade_review/`（42 张）。
- 许可：原创部分本项目所有；`mlrs_himars` / `spaag_pantsir` 为 Sketchfab Standard（经 Defilade Community Mods，非商业），
  `howitzer_d30` 为 CC-BY-4.0（署名 42manako）；详见 `docs/ASSET_LICENSES.md`。
"""
write(p, s)

# ---------------- docs/ASSET_LICENSES.md ----------------
p = "docs/ASSET_LICENSES.md"
s = read(p)
old = """| `vehicles/bmpt.glb` | **rran81**，源自 *BMPT Terminator – Russian Army (WARNO mod)*；社区整理 | 随整合包分发适用非商业许可 |"""
new = """| `vehicles/bmpt.glb` | **rran81**，源自 *BMPT Terminator – Russian Army (WARNO mod)*；社区整理 | 随整合包分发适用非商业许可 |
| `vehicles/mlrs_himars.glb` | **rran81**，源自 *M142 HIMARS – US Army (WARNO mod)*（[Sketchfab](https://sketchfab.com/3d-models/m142-himars-us-army-warno-mod-77813273fa3f4064988284465d452f37)）；`convert_defilade_mod_vehicles.py` 转制（缩放/归中/合并 + LOD1/2 + 碰撞 + FBX） | Sketchfab Standard，经 Defilade Community Mods 非商业分发；**必须署名** |
| `vehicles/spaag_pantsir.glb` | **rran81**，源自 *Pantsir-S1 SPAAGM – Russian Army (WARNO mod)*（[Sketchfab](https://sketchfab.com/3d-models/pantsir-s1-spaagm-russian-army-warno-mod-186abc9a365b49f7b5639ae1b7c4416e)）；同上转制 | Sketchfab Standard，经 Defilade Community Mods 非商业分发；**必须署名** |
| `vehicles/howitzer_d30.glb` | **42manako**，*D-30 howitzer*（[Sketchfab](https://sketchfab.com/3d-models/d-30-howitzer-0f37641766054d9c9ff0666158b26426)）；同上转制 | **CC-BY-4.0**（必须署名 42manako） |"""
s = must_replace(s, old, new, "lic table")
old2 = """> **商业发行前必须替换这两个载具模型，或取得 VannilaCat 与相应原作者的书面授权。**"""
new2 = """> **商业发行前必须替换这些载具模型，或取得 VannilaCat 与相应原作者的书面授权。**
>
> 补充集新增资产（`fortifications/` 8、`buildings/` 5 栋 Defilade 建筑、`vehicles/` 10 辆程序化载具、
> `weapons/` 5 件支援武器、`fx_support/` 4 个 FX、4 个角色职业变体及 20 张职业贴图）均为**本项目原创**
> （本项目脚本 + 程序化贴图），随项目分发；其作者/许可元数据写在 `docs/DEFILADE_SET.md` 与各指标 JSON。"""
s = must_replace(s, old2, new2, "lic note")
write(p, s)

# ---------------- src/renderer/assets/models/MANIFEST.md ----------------
p = "src/renderer/assets/models/MANIFEST.md"
s = read(p)
s += """

---

## 9. Defilade 资产补充集（2026-12-17，39 个新 GLB）

对照 Defilade 图鉴品类（建筑 / 工事 / 载具 / 支援武器 / 兵种 / 效果）新增，全部走 Blender 5.3.1
「模型 + UV 打包 [0,1] + PBR 贴图 + LOD0/1/2 + 碰撞 + GLB/FBX + Godot 校验」管线；
详见 [`docs/DEFILADE_SET.md`](../../../../docs/DEFILADE_SET.md)。

| 目录 / 文件 | 内容 | LOD0 面数 | 说明 |
|---|---|---:|---|
| `buildings/{outpost,field_outpost,research,helipad,medical_tent}.glb` | 前哨基地 / 野战哨所 / 研究所 / 直升机坪 / 医疗帐篷 | 13,276 / 5,316 / 7,912 / 6,804 / 2,788 | 多材质 PBR，UV [0,1] 无重叠，LOD1/2 + 碰撞 + FBX 在 `asset-pipeline/models/buildings/` |
| `fortifications/{barbed_wire,landmine,camo_net,tank_trench,concrete_wall,mg_nest,bunker,concrete_bunker}.glb` | 8 件工事 | 3,986 / 3,952 / 1,880 / 4,884 / 1,060 / 3,628 / 1,800 / 2,438 | `camo_net`/`bunker` 含 RGBA 镂空伪装网（alphaMode BLEND） |
| `vehicles/{supply_truck,ammo_truck,mbt_leopard,ifv_bradley,apc_stryker,spaag_gepard,laser_aa,attack_heli,utility_heli,excavator}.glb` | 10 辆程序化载具 | 10,440 / 10,232 / 19,016 / 13,896 / 9,412 / 17,544 / 14,848 / 11,040 / 5,400 / 12,492 | 米制真实比例，轮式/履带/旋翼/动臂均为几何体 + PBR |
| `vehicles/{mlrs_himars,howitzer_d30,spaag_pantsir}.glb` | 3 个 Defilade 社区 MOD 转制载具 | 23,619 / 8,267 / 31,723 | 署名与许可写入 GLB extras；管线 LOD1/2 + 碰撞 + FBX |
| `weapons/{mg,atgm_launcher,mortar,rpg,grenade}.glb` | 5 件支援武器 | 3,064 / 2,900 / 3,848 / 2,828 / 1,466 | 与并行应用的 `rifle/sniper/pistol.glb` 并存，未改动后者 |
| `fx_support/{airstrike_beacon,smoke_screen,shockwave_ring,explosion_hd}.glb` | 4 个 RGBA 透明贴图特效 | 1,110 / 756 / 168 / 460 | alphaMode BLEND，与并行应用 `fx/*.glb` 分目录并存 |
| `medic.glb / recon.glb / gunner.glb / sniper.glb` | 4 个角色职业变体 | 43,534 ×4 | 同 MPFB 肉体 + 工装 + 9 个 `Gear_*` 穿戴 + 53 骨 + 12 clip；LOD1/2、FBX、胶囊碰撞在 `asset-pipeline/models/characters/<class>/` |

- 管线资产（LOD0/1/2 + `-col` 碰撞 GLB + FBX + 源 `.blend`）：`asset-pipeline/models/{fortifications,buildings,vehicles,weapons,fx_support}/`、`asset-pipeline/blend/`。
- 指标：`asset-pipeline/defilade_*_metrics.json`；逐资产渲染：`screenshots/defilade_review/`（42 张）；总览：`screenshots/showcase/asset_showcase.png`（75 件）。
- 运行期加载：这些新资产目前仅进入资产库 / 总览 / 审计 / Godot 校验，尚未接入 `ModelLoader.ts` 与游戏建造菜单。
"""
write(p, s)

# ---------------- docs/DEFILADE_ANALYSIS.md ----------------
p = "docs/DEFILADE_ANALYSIS.md"
s = read(p)
s += """

---

## 9. Defilade 资产补充集（2026-12-17 更新）

针对 Defilade 图鉴中此前缺失的品类，已新增 39 个运行时 GLB，全部经 Blender 5.3.1
「模型 → UV 打包 → PBR 贴图 → LOD/碰撞 → GLB/FBX → Godot 4.5.1 导入校验」：

- **载具（13）**：程序化 10 辆（补给/弹药卡车、主战坦克、履带 IFV、8×8 APC、双 35mm SPAAG、
  激光防空车、武装/通用直升机、挖掘机）+ Defilade 社区 MOD 转制 3 辆（HIMARS 火箭炮、
  D-30 榴弹炮、Pantsir-S1），连同原有 T-64 / BMPT 共 15 辆载具模型。
- **建筑（+5）**：前哨基地、野战哨所、研究所、直升机坪、医疗帐篷（连同原有 HQ / 兵营 / 工厂共 8 栋）。
- **工事（8）**：铁丝网、地雷、伪装网、坦克壕沟、混凝土墙、机枪阵地、覆土掩体、混凝土碉堡
  （补齐了 §6「工事：堑壕/雷区/铁丝网/机枪巢」的模型侧缺口；行为系统仍待接入）。
- **兵种/职业（+4）**：医疗兵、侦察兵、机枪手、狙击手（重贴图职业变体，同 53 骨骼 + 12 段动捕）；
  连同 soldier / worker / hero 共 7 套角色。
- **支援武器（5）**：通用机枪、ATGM 发射器、81mm 迫击炮、RPG、手雷（补充「重武器/间接火力」模型）。
- **效果（+4）**：空袭信标、烟幕、冲击波环、高清爆炸（RGBA 透明贴图卡片，补充原 FX 套件的不足）。

全部 75 件资产（既有 36 + 新增 39）在实时 Blender 5.3.1 窗口的 `AssetShowcase.blend`（15 行 / 3 列）中持续展示；
审计 132/132、Godot 导入 132/132 ok。详见 [`DEFILADE_SET.md`](DEFILADE_SET.md)。
"""
write(p, s)

# ---------------- tools/blender/live_showcase_view.py ----------------
p = "tools/blender/live_showcase_view.py"
s = read(p)
s = must_replace(s, "zooms into the frame so the 8 asset rows are visible as soon as the window opens.",
                 "zooms into the frame so the 15 asset rows (3 columns, 75 assets) are visible as soon as the window opens.",
                 "live docstring")
write(p, s)

# ---------------- README.md (root) ----------------
p = "README.md"
s = read(p)
marker = "- **写实军用建筑**：HQ 指挥掩体"
idx = s.find(marker)
assert idx >= 0, "README marker"
line_end = s.find("\n", idx)
bullet = ("\n- **Defilade 资产补充集（39 个新 GLB，2026-12-17）**：对照 Defilade 图鉴补充 5 栋建筑（前哨基地/野战哨所/研究所/直升机坪/医疗帐篷）、"
          "8 件工事（铁丝网/地雷/伪装网/坦克壕沟/混凝土墙/机枪阵地/掩体/混凝土掩体）、13 辆载具（10 辆程序化：补给/弹药卡车、主战坦克、步兵战车、8×8 装甲车、自行高炮、激光防空车、武装/通用直升机、挖掘机；+ 3 辆 Defilade MOD 转制：HIMARS、D-30、Pantsir）、"
          "5 件支援武器（机枪/ATGM/迫击炮/RPG/手雷）、4 个 RGBA 特效（空袭信标/烟幕/冲击波环/高清爆炸）、4 个角色职业变体（医疗兵/侦察兵/机枪手/狙击手）；"
          "全部含 UV [0,1] 打包、PBR 贴图、LOD0/1/2 + 碰撞、GLB/FBX，审计 132/132、Godot 导入 132/132 ok，并全部导入实时 Blender 总览（75 件 / 15 行 / 3 列）。详见 [docs/DEFILADE_SET.md](docs/DEFILADE_SET.md)。")
s = s[:line_end] + bullet + s[line_end:]
write(p, s)
print("docs updated")
