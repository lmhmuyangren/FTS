# 资产审计报告（模型 / UV / 贴图 / 骨骼 / 优化 / 导出）

> 由 `tools/audit_assets.py` 自动解析 GLB 生成；数据源 `asset-pipeline/asset_audit.json`。
> 检查维度：三角面数/顶点、UV（TEXCOORD_0 及范围）、PBR 贴图通道（BaseColor/Normal/MetallicRoughness/AO）、
> 骨骼蒙皮（skin/joints/weights）、动画片段、LOD 节点、碰撞体节点、文件大小。

## 汇总

| 资产 | 三角面 | 顶点 | 材质 | 贴图 | UV | 法线 | 骨骼/关节 | 动画 | LOD | 碰撞 | 大小 |
|---|---:|---:|---:|---:|---|---|---|---:|---|---|---:|
| `asset-pipeline/models/SM_SupplyCrate.glb` | 8,434 | 14,038 | 1 | 3 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 2997 KB |
| `asset-pipeline/models/buildings/SM_field_outpost.glb` | 8,531 | 15,284 | 13 | 25 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 1278 KB |
| `asset-pipeline/models/buildings/SM_helipad.glb` | 10,962 | 16,983 | 19 | 30 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 1375 KB |
| `asset-pipeline/models/buildings/SM_medical_tent.glb` | 4,458 | 8,768 | 13 | 30 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 969 KB |
| `asset-pipeline/models/buildings/SM_outpost.glb` | 21,242 | 40,411 | 19 | 36 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 2634 KB |
| `asset-pipeline/models/buildings/SM_research.glb` | 12,708 | 20,870 | 15 | 30 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 1556 KB |
| `asset-pipeline/models/characters/SM_Human_Soldier_Collision.glb` | 256 | 544 | 1 | 0 | **无** | 有 | - | 0 | - | 有 | 15 KB |
| `asset-pipeline/models/characters/SM_Human_Soldier_LOD0.glb` | 43,534 | 30,619 | 18 | 32 | 有 | 有 | 1/53 | 12 | LOD0 | - | 13182 KB |
| `asset-pipeline/models/characters/SM_Human_Soldier_LOD1.glb` | 23,064 | 18,789 | 18 | 32 | 有 | 有 | 1/53 | 12 | LOD1 | - | 12394 KB |
| `asset-pipeline/models/characters/SM_Human_Soldier_LOD2.glb` | 10,781 | 9,380 | 18 | 32 | 有 | 有 | 1/53 | 12 | LOD2 | - | 11844 KB |
| `asset-pipeline/models/characters/gunner/SM_Human_Gunner_Collision.glb` | 256 | 544 | 1 | 0 | **无** | 有 | - | 0 | - | 有 | 15 KB |
| `asset-pipeline/models/characters/gunner/SM_Human_Gunner_LOD0.glb` | 43,534 | 30,619 | 18 | 32 | 有 | 有 | 1/53 | 12 | LOD0 | - | 13551 KB |
| `asset-pipeline/models/characters/gunner/SM_Human_Gunner_LOD1.glb` | 23,064 | 18,789 | 18 | 32 | 有 | 有 | 1/53 | 12 | LOD1 | - | 12763 KB |
| `asset-pipeline/models/characters/gunner/SM_Human_Gunner_LOD2.glb` | 10,781 | 9,380 | 18 | 32 | 有 | 有 | 1/53 | 12 | LOD2 | - | 12214 KB |
| `asset-pipeline/models/characters/medic/SM_Human_Medic_Collision.glb` | 256 | 544 | 1 | 0 | **无** | 有 | - | 0 | - | 有 | 15 KB |
| `asset-pipeline/models/characters/medic/SM_Human_Medic_LOD0.glb` | 43,534 | 30,619 | 18 | 32 | 有 | 有 | 1/53 | 12 | LOD0 | - | 13747 KB |
| `asset-pipeline/models/characters/medic/SM_Human_Medic_LOD1.glb` | 23,064 | 18,789 | 18 | 32 | 有 | 有 | 1/53 | 12 | LOD1 | - | 12959 KB |
| `asset-pipeline/models/characters/medic/SM_Human_Medic_LOD2.glb` | 10,781 | 9,380 | 18 | 32 | 有 | 有 | 1/53 | 12 | LOD2 | - | 12410 KB |
| `asset-pipeline/models/characters/recon/SM_Human_Recon_Collision.glb` | 256 | 544 | 1 | 0 | **无** | 有 | - | 0 | - | 有 | 15 KB |
| `asset-pipeline/models/characters/recon/SM_Human_Recon_LOD0.glb` | 43,534 | 30,619 | 18 | 32 | 有 | 有 | 1/53 | 12 | LOD0 | - | 13830 KB |
| `asset-pipeline/models/characters/recon/SM_Human_Recon_LOD1.glb` | 23,064 | 18,789 | 18 | 32 | 有 | 有 | 1/53 | 12 | LOD1 | - | 13042 KB |
| `asset-pipeline/models/characters/recon/SM_Human_Recon_LOD2.glb` | 10,781 | 9,380 | 18 | 32 | 有 | 有 | 1/53 | 12 | LOD2 | - | 12492 KB |
| `asset-pipeline/models/characters/sniper/SM_Human_Sniper_Collision.glb` | 256 | 544 | 1 | 0 | **无** | 有 | - | 0 | - | 有 | 15 KB |
| `asset-pipeline/models/characters/sniper/SM_Human_Sniper_LOD0.glb` | 43,534 | 30,619 | 18 | 32 | 有 | 有 | 1/53 | 12 | LOD0 | - | 13425 KB |
| `asset-pipeline/models/characters/sniper/SM_Human_Sniper_LOD1.glb` | 23,064 | 18,789 | 18 | 32 | 有 | 有 | 1/53 | 12 | LOD1 | - | 12637 KB |
| `asset-pipeline/models/characters/sniper/SM_Human_Sniper_LOD2.glb` | 10,781 | 9,380 | 18 | 32 | 有 | 有 | 1/53 | 12 | LOD2 | - | 12087 KB |
| `asset-pipeline/models/fortifications/SM_barbed_wire.glb` | 7,012 | 10,372 | 5 | 12 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 690 KB |
| `asset-pipeline/models/fortifications/SM_bunker.glb` | 2,905 | 4,811 | 12 | 28 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 819 KB |
| `asset-pipeline/models/fortifications/SM_camo_net.glb` | 3,022 | 2,744 | 6 | 13 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 492 KB |
| `asset-pipeline/models/fortifications/SM_concrete_bunker.glb` | 3,929 | 7,383 | 10 | 21 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 722 KB |
| `asset-pipeline/models/fortifications/SM_concrete_wall.glb` | 1,708 | 2,936 | 6 | 9 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 299 KB |
| `asset-pipeline/models/fortifications/SM_landmine.glb` | 6,368 | 9,072 | 5 | 12 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 649 KB |
| `asset-pipeline/models/fortifications/SM_mg_nest.glb` | 5,836 | 11,488 | 8 | 18 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 873 KB |
| `asset-pipeline/models/fortifications/SM_tank_trench.glb` | 7,864 | 16,228 | 6 | 15 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 1026 KB |
| `asset-pipeline/models/fx_support/SM_Fx_AirstrikeBeacon.glb` | 3,342 | 4,434 | 7 | 13 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 1658 KB |
| `asset-pipeline/models/fx_support/SM_Fx_ExplosionHD.glb` | 1,392 | 2,967 | 7 | 6 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 871 KB |
| `asset-pipeline/models/fx_support/SM_Fx_ShockwaveRing.glb` | 516 | 1,215 | 5 | 5 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 689 KB |
| `asset-pipeline/models/fx_support/SM_Fx_SmokeScreen.glb` | 2,280 | 3,168 | 4 | 7 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 988 KB |
| `asset-pipeline/models/vehicles/SM_Vehicle_Howitzer_D30.glb` | 14,065 | 39,457 | 2 | 1 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 2726 KB |
| `asset-pipeline/models/vehicles/SM_Vehicle_MLRS_HIMARS.glb` | 40,163 | 69,324 | 4 | 9 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 11205 KB |
| `asset-pipeline/models/vehicles/SM_Vehicle_SPAAG_Pantsir.glb` | 53,940 | 118,298 | 5 | 12 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 13526 KB |
| `asset-pipeline/models/vehicles/SM_ammo_truck.glb` | 16,411 | 27,892 | 14 | 24 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 1824 KB |
| `asset-pipeline/models/vehicles/SM_apc_stryker.glb` | 15,098 | 23,526 | 8 | 9 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 1333 KB |
| `asset-pipeline/models/vehicles/SM_attack_heli.glb` | 17,755 | 27,467 | 8 | 9 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 1523 KB |
| `asset-pipeline/models/vehicles/SM_excavator.glb` | 20,092 | 32,844 | 9 | 12 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 1870 KB |
| `asset-pipeline/models/vehicles/SM_ifv_bradley.glb` | 22,347 | 33,809 | 9 | 9 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 1833 KB |
| `asset-pipeline/models/vehicles/SM_laser_aa.glb` | 23,855 | 36,422 | 14 | 18 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 2145 KB |
| `asset-pipeline/models/vehicles/SM_mbt_leopard.glb` | 30,579 | 46,067 | 9 | 9 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 2467 KB |
| `asset-pipeline/models/vehicles/SM_spaag_gepard.glb` | 28,216 | 41,799 | 10 | 12 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 2289 KB |
| `asset-pipeline/models/vehicles/SM_supply_truck.glb` | 16,758 | 27,127 | 11 | 15 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 1604 KB |
| `asset-pipeline/models/vehicles/SM_utility_heli.glb` | 8,682 | 14,540 | 7 | 6 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 825 KB |
| `asset-pipeline/models/weapons/SM_Weapon_ATGM.glb` | 4,679 | 7,341 | 8 | 15 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 601 KB |
| `asset-pipeline/models/weapons/SM_Weapon_Grenade.glb` | 2,369 | 2,919 | 6 | 12 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 325 KB |
| `asset-pipeline/models/weapons/SM_Weapon_MG.glb` | 4,942 | 8,690 | 6 | 6 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 526 KB |
| `asset-pipeline/models/weapons/SM_Weapon_Mortar.glb` | 6,199 | 9,657 | 7 | 12 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 677 KB |
| `asset-pipeline/models/weapons/SM_Weapon_RPG.glb` | 4,562 | 6,757 | 7 | 15 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 560 KB |
| `buildings/barracks.glb` | 12,416 | 17,012 | 7 | 6 | 有 | 有 | - | 0 | - | - | 697 KB |
| `buildings/factory.glb` | 14,528 | 21,516 | 7 | 6 | 有 | 有 | - | 0 | - | - | 850 KB |
| `buildings/field_outpost.glb` | 5,316 | 8,979 | 12 | 25 | 有 | 有 | - | 0 | SM_field_outpost_LOD0 | - | 920 KB |
| `buildings/helipad.glb` | 6,804 | 9,620 | 18 | 30 | 有 | 有 | - | 0 | SM_helipad_LOD0 | - | 946 KB |
| `buildings/hq.glb` | 18,744 | 25,987 | 7 | 6 | 有 | 有 | - | 0 | - | - | 1015 KB |
| `buildings/medical_tent.glb` | 2,788 | 5,194 | 12 | 30 | 有 | 有 | - | 0 | SM_medical_tent_LOD0 | - | 726 KB |
| `buildings/outpost.glb` | 13,276 | 24,231 | 18 | 36 | 有 | 有 | - | 0 | SM_outpost_LOD0 | - | 1763 KB |
| `buildings/research.glb` | 7,912 | 12,224 | 14 | 30 | 有 | 有 | - | 0 | SM_research_LOD0 | - | 1070 KB |
| `fortifications/barbed_wire.glb` | 3,986 | 5,554 | 4 | 12 | 有 | 有 | - | 0 | SM_barbed_wire_LOD0 | - | 432 KB |
| `fortifications/bunker.glb` | 1,800 | 2,768 | 11 | 28 | 有 | 有 | - | 0 | SM_bunker_LOD0 | - | 670 KB |
| `fortifications/camo_net.glb` | 1,880 | 1,620 | 5 | 13 | 有 | 有 | - | 0 | SM_camo_net_LOD0 | - | 416 KB |
| `fortifications/concrete_bunker.glb` | 2,438 | 4,290 | 9 | 21 | 有 | 有 | - | 0 | SM_concrete_bunker_LOD0 | - | 531 KB |
| `fortifications/concrete_wall.glb` | 1,060 | 1,644 | 5 | 9 | 有 | 有 | - | 0 | SM_concrete_wall_LOD0 | - | 219 KB |
| `fortifications/landmine.glb` | 3,952 | 5,284 | 4 | 12 | 有 | 有 | - | 0 | SM_landmine_LOD0 | - | 441 KB |
| `fortifications/mg_nest.glb` | 3,628 | 6,664 | 7 | 18 | 有 | 有 | - | 0 | SM_mg_nest_LOD0 | - | 607 KB |
| `fortifications/tank_trench.glb` | 4,884 | 9,740 | 5 | 15 | 有 | 有 | - | 0 | SM_tank_trench_LOD0 | - | 679 KB |
| `fx/dust_debris.glb` | 280 | 308 | 1 | 0 | 有 | 有 | - | 0 | - | - | 12 KB |
| `fx/explosion_fireball.glb` | 400 | 268 | 2 | 0 | 有 | 有 | - | 0 | - | - | 13 KB |
| `fx/muzzle_flash.glb` | 44 | 58 | 1 | 0 | 有 | 有 | - | 0 | - | - | 3 KB |
| `fx/shell_casing.glb` | 88 | 100 | 1 | 0 | 有 | 有 | - | 0 | - | - | 4 KB |
| `fx/smoke_puff.glb` | 400 | 315 | 1 | 0 | 有 | 有 | - | 0 | - | - | 13 KB |
| `fx/tracer.glb` | 28 | 34 | 1 | 0 | 有 | 有 | - | 0 | - | - | 2 KB |
| `fx_support/airstrike_beacon.glb` | 1,110 | 1,470 | 6 | 13 | 有 | 有 | - | 0 | SM_Fx_AirstrikeBeacon_LOD0 | - | 511 KB |
| `fx_support/explosion_hd.glb` | 460 | 981 | 6 | 6 | 有 | 有 | - | 0 | SM_Fx_ExplosionHD_LOD0 | - | 317 KB |
| `fx_support/shockwave_ring.glb` | 168 | 397 | 4 | 5 | 有 | 有 | - | 0 | SM_Fx_ShockwaveRing_LOD0 | - | 261 KB |
| `fx_support/smoke_screen.glb` | 756 | 1,048 | 3 | 7 | 有 | 有 | - | 0 | SM_Fx_SmokeScreen_LOD0 | - | 342 KB |
| `gunner.glb` | 43,534 | 30,619 | 18 | 32 | 有 | 有 | 1/53 | 12 | - | - | 3905 KB |
| `hero.glb` | 43,534 | 30,619 | 18 | 32 | 有 | 有 | 1/53 | 12 | - | - | 3902 KB |
| `human/soldier_human.glb` | 57,476 | 33,731 | 8 | 11 | 有 | 有 | 1/53 | 0 | - | - | 21471 KB |
| `human/soldier_rigged.glb` | 49,870 | 28,364 | 13 | 9 | 有 | 有 | 1/53 | 25 | - | - | 24189 KB |
| `medic.glb` | 43,534 | 30,619 | 18 | 32 | 有 | 有 | 1/53 | 12 | - | - | 3943 KB |
| `prop_Prop_AmmoBox.glb` | 2,604 | 4,007 | 1 | 3 | 有 | 有 | - | 0 | - | - | 315 KB |
| `prop_Prop_Sandbag_0_0.glb` | 692 | 665 | 1 | 3 | 有 | 有 | - | 0 | - | - | 217 KB |
| `prop_Prop_Sandbag_0_1.glb` | 1,384 | 1,371 | 1 | 3 | 有 | 有 | - | 0 | - | - | 270 KB |
| `prop_Prop_Sandbag_1_0.glb` | 1,948 | 1,852 | 1 | 3 | 有 | 有 | - | 0 | - | - | 304 KB |
| `prop_Prop_TankTrap.glb` | 716 | 1,224 | 1 | 3 | 有 | 有 | - | 0 | - | - | 183 KB |
| `prop_Prop_WoodCrate.glb` | 4,480 | 7,856 | 1 | 3 | 有 | 有 | - | 0 | - | - | 548 KB |
| `props/Barrel_01.glb` | 2,682 | 2,081 | 1 | 3 | 有 | 有 | - | 0 | - | - | 286 KB |
| `props/ammo_box.glb` | 4,382 | 4,074 | 1 | 3 | 有 | 有 | - | 0 | - | - | 267 KB |
| `props/boulder_01.glb` | 26,611 | 56,938 | 1 | 3 | 有 | 有 | - | 0 | - | - | 2215 KB |
| `props/concrete_road_barrier.glb` | 15,999 | 8,782 | 1 | 3 | 有 | 有 | - | 0 | - | - | 554 KB |
| `props/concrete_road_barrier_02.glb` | 16,000 | 8,565 | 1 | 3 | 有 | 有 | - | 0 | - | - | 573 KB |
| `props/medical_box.glb` | 3,718 | 3,411 | 1 | 3 | 有 | 有 | - | 0 | - | - | 317 KB |
| `props/metal_jerrycan_green.glb` | 9,636 | 6,762 | 1 | 3 | 有 | 有 | - | 0 | - | - | 498 KB |
| `props/old_military_crate.glb` | 15,996 | 14,110 | 1 | 3 | 有 | 有 | - | 0 | - | - | 672 KB |
| `props/portable_generator.glb` | 15,999 | 18,082 | 2 | 5 | 有 | 有 | - | 0 | - | - | 1016 KB |
| `props/rock_07.glb` | 14,844 | 7,914 | 1 | 3 | 有 | 有 | - | 0 | - | - | 601 KB |
| `props/rock_09.glb` | 12,416 | 6,628 | 1 | 3 | 有 | 有 | - | 0 | rock_09_LOD0 | - | 454 KB |
| `props/supply_crate.glb` | 8,434 | 14,038 | 1 | 3 | 有 | 有 | - | 0 | LOD0/1/2 | 有 | 912 KB |
| `props/wooden_military_crate.glb` | 15,997 | 13,317 | 1 | 3 | 有 | 有 | - | 0 | - | - | 716 KB |
| `recon.glb` | 43,534 | 30,619 | 18 | 32 | 有 | 有 | 1/53 | 12 | - | - | 3963 KB |
| `sniper.glb` | 43,534 | 30,619 | 18 | 32 | 有 | 有 | 1/53 | 12 | - | - | 3893 KB |
| `soldier.glb` | 43,534 | 30,619 | 18 | 32 | 有 | 有 | 1/53 | 12 | - | - | 3899 KB |
| `vehicles/ammo_truck.glb` | 10,232 | 16,420 | 13 | 24 | 有 | 有 | - | 0 | SM_ammo_truck_LOD0 | - | 1197 KB |
| `vehicles/apc_stryker.glb` | 9,412 | 13,912 | 7 | 9 | 有 | 有 | - | 0 | SM_apc_stryker_LOD0 | - | 829 KB |
| `vehicles/attack_heli.glb` | 11,040 | 15,815 | 7 | 9 | 有 | 有 | - | 0 | SM_attack_heli_LOD0 | - | 917 KB |
| `vehicles/bmpt.glb` | 39,024 | 64,692 | 5 | 13 | 有 | 有 | - | 0 | - | - | 10038 KB |
| `vehicles/excavator.glb` | 12,492 | 19,194 | 8 | 12 | 有 | 有 | - | 0 | SM_excavator_LOD0 | - | 1161 KB |
| `vehicles/howitzer_d30.glb` | 8,267 | 23,270 | 1 | 1 | 有 | 有 | - | 0 | SM_Vehicle_Howitzer_D30_LOD0 | - | 1174 KB |
| `vehicles/ifv_bradley.glb` | 13,896 | 19,960 | 8 | 9 | 有 | 有 | - | 0 | SM_ifv_bradley_LOD0 | - | 1112 KB |
| `vehicles/laser_aa.glb` | 14,848 | 21,715 | 13 | 18 | 有 | 有 | - | 0 | SM_laser_aa_LOD0 | - | 1363 KB |
| `vehicles/mbt_leopard.glb` | 19,016 | 27,149 | 8 | 9 | 有 | 有 | - | 0 | SM_mbt_leopard_LOD0 | - | 1490 KB |
| `vehicles/mlrs_himars.glb` | 23,619 | 36,540 | 3 | 9 | 有 | 有 | - | 0 | SM_Vehicle_MLRS_HIMARS_LOD0 | - | 3165 KB |
| `vehicles/spaag_gepard.glb` | 17,544 | 24,566 | 9 | 12 | 有 | 有 | - | 0 | SM_spaag_gepard_LOD0 | - | 1393 KB |
| `vehicles/spaag_pantsir.glb` | 31,723 | 67,854 | 4 | 12 | 有 | 有 | - | 0 | SM_Vehicle_SPAAG_Pantsir_LOD0 | - | 5394 KB |
| `vehicles/supply_truck.glb` | 10,440 | 16,352 | 10 | 15 | 有 | 有 | - | 0 | SM_supply_truck_LOD0 | - | 1022 KB |
| `vehicles/t64.glb` | 41,648 | 45,108 | 5 | 5 | 有 | 有 | - | 0 | - | - | 1838 KB |
| `vehicles/utility_heli.glb` | 5,400 | 8,668 | 6 | 6 | 有 | 有 | - | 0 | SM_utility_heli_LOD0 | - | 514 KB |
| `weapons/atgm_launcher.glb` | 2,900 | 4,196 | 7 | 15 | 有 | 有 | - | 0 | SM_Weapon_ATGM_LOD0 | - | 416 KB |
| `weapons/grenade.glb` | 1,466 | 1,601 | 5 | 12 | 有 | 有 | - | 0 | SM_Weapon_Grenade_LOD0 | - | 236 KB |
| `weapons/mg.glb` | 3,064 | 5,010 | 5 | 6 | 有 | 有 | - | 0 | SM_Weapon_MG_LOD0 | - | 328 KB |
| `weapons/mortar.glb` | 3,848 | 5,622 | 6 | 12 | 有 | 有 | - | 0 | SM_Weapon_Mortar_LOD0 | - | 453 KB |
| `weapons/pistol.glb` | 120 | 228 | 3 | 9 | 有 | 有 | - | 0 | - | - | 1037 KB |
| `weapons/rifle.glb` | 252 | 456 | 4 | 12 | 有 | 有 | - | 0 | - | - | 1296 KB |
| `weapons/rpg.glb` | 2,828 | 3,847 | 6 | 15 | 有 | 有 | - | 0 | SM_Weapon_RPG_LOD0 | - | 388 KB |
| `weapons/sniper.glb` | 388 | 672 | 4 | 12 | 有 | 有 | - | 0 | - | - | 1304 KB |
| `worker.glb` | 43,534 | 30,619 | 18 | 30 | 有 | 有 | 1/53 | 12 | - | - | 3859 KB |
| **合计** | **1,810,631** | | | | | | | | | | |

## 自动检查结论

- **UV**：128/133 个资产含 TEXCOORD_0；UV 超出 [0,1] 的资产：`buildings/barracks.glb`, `buildings/factory.glb`, `buildings/hq.glb`, `vehicles/bmpt.glb`, `vehicles/t64.glb`。
  - 建筑 `hq/barracks/factory` 使用 **2 m 世界立方投影平铺 UV**（超出 0–1 为设计使然，贴图 RepeatWrapping 平铺）；
    角色（含战术穿戴与 LOD1/LOD2）/ 道具 / 载具 / SM_SupplyCrate 的 UV 均在 [0,1] 内且不重叠。
- **法线**：133/133 含 NORMAL；**切线 TANGENT**：79/133（运行时 Three.js 通过 normalMap 自动求切线，无需存储）。
- **骨骼蒙皮**：24 个角色 GLB 含 skin（1 skin，关节数 SM_Human_Gunner_LOD0.glb=53, SM_Human_Gunner_LOD1.glb=53, SM_Human_Gunner_LOD2.glb=53, SM_Human_Medic_LOD0.glb=53, SM_Human_Medic_LOD1.glb=53, SM_Human_Medic_LOD2.glb=53, SM_Human_Recon_LOD0.glb=53, SM_Human_Recon_LOD1.glb=53, SM_Human_Recon_LOD2.glb=53, SM_Human_Sniper_LOD0.glb=53, SM_Human_Sniper_LOD1.glb=53, SM_Human_Sniper_LOD2.glb=53, SM_Human_Soldier_LOD0.glb=53, SM_Human_Soldier_LOD1.glb=53, SM_Human_Soldier_LOD2.glb=53, gunner.glb=53, hero.glb=53, medic.glb=53, recon.glb=53, sniper.glb=53, soldier.glb=53, soldier_human.glb=53, soldier_rigged.glb=53, worker.glb=53，图元数 [8, 13, 18]，材质数 [8, 13, 18]，JOINTS_0+WEIGHTS_0），共 289 段骨骼动画。
- **LOD**：88 个资产含 LOD 节点/分级：`asset-pipeline/models/SM_SupplyCrate.glb`, `asset-pipeline/models/buildings/SM_field_outpost.glb`, `asset-pipeline/models/buildings/SM_helipad.glb`, `asset-pipeline/models/buildings/SM_medical_tent.glb`, `asset-pipeline/models/buildings/SM_outpost.glb`, `asset-pipeline/models/buildings/SM_research.glb`, `asset-pipeline/models/characters/SM_Human_Soldier_LOD0.glb`, `asset-pipeline/models/characters/SM_Human_Soldier_LOD1.glb`, `asset-pipeline/models/characters/SM_Human_Soldier_LOD2.glb`, `asset-pipeline/models/characters/gunner/SM_Human_Gunner_LOD0.glb`, `asset-pipeline/models/characters/gunner/SM_Human_Gunner_LOD1.glb`, `asset-pipeline/models/characters/gunner/SM_Human_Gunner_LOD2.glb`, `asset-pipeline/models/characters/medic/SM_Human_Medic_LOD0.glb`, `asset-pipeline/models/characters/medic/SM_Human_Medic_LOD1.glb`, `asset-pipeline/models/characters/medic/SM_Human_Medic_LOD2.glb`, `asset-pipeline/models/characters/recon/SM_Human_Recon_LOD0.glb`, `asset-pipeline/models/characters/recon/SM_Human_Recon_LOD1.glb`, `asset-pipeline/models/characters/recon/SM_Human_Recon_LOD2.glb`, `asset-pipeline/models/characters/sniper/SM_Human_Sniper_LOD0.glb`, `asset-pipeline/models/characters/sniper/SM_Human_Sniper_LOD1.glb`, `asset-pipeline/models/characters/sniper/SM_Human_Sniper_LOD2.glb`, `asset-pipeline/models/fortifications/SM_barbed_wire.glb`, `asset-pipeline/models/fortifications/SM_bunker.glb`, `asset-pipeline/models/fortifications/SM_camo_net.glb`, `asset-pipeline/models/fortifications/SM_concrete_bunker.glb`, `asset-pipeline/models/fortifications/SM_concrete_wall.glb`, `asset-pipeline/models/fortifications/SM_landmine.glb`, `asset-pipeline/models/fortifications/SM_mg_nest.glb`, `asset-pipeline/models/fortifications/SM_tank_trench.glb`, `asset-pipeline/models/fx_support/SM_Fx_AirstrikeBeacon.glb`, `asset-pipeline/models/fx_support/SM_Fx_ExplosionHD.glb`, `asset-pipeline/models/fx_support/SM_Fx_ShockwaveRing.glb`, `asset-pipeline/models/fx_support/SM_Fx_SmokeScreen.glb`, `asset-pipeline/models/vehicles/SM_Vehicle_Howitzer_D30.glb`, `asset-pipeline/models/vehicles/SM_Vehicle_MLRS_HIMARS.glb`, `asset-pipeline/models/vehicles/SM_Vehicle_SPAAG_Pantsir.glb`, `asset-pipeline/models/vehicles/SM_ammo_truck.glb`, `asset-pipeline/models/vehicles/SM_apc_stryker.glb`, `asset-pipeline/models/vehicles/SM_attack_heli.glb`, `asset-pipeline/models/vehicles/SM_excavator.glb`, `asset-pipeline/models/vehicles/SM_ifv_bradley.glb`, `asset-pipeline/models/vehicles/SM_laser_aa.glb`, `asset-pipeline/models/vehicles/SM_mbt_leopard.glb`, `asset-pipeline/models/vehicles/SM_spaag_gepard.glb`, `asset-pipeline/models/vehicles/SM_supply_truck.glb`, `asset-pipeline/models/vehicles/SM_utility_heli.glb`, `asset-pipeline/models/weapons/SM_Weapon_ATGM.glb`, `asset-pipeline/models/weapons/SM_Weapon_Grenade.glb`, `asset-pipeline/models/weapons/SM_Weapon_MG.glb`, `asset-pipeline/models/weapons/SM_Weapon_Mortar.glb`, `asset-pipeline/models/weapons/SM_Weapon_RPG.glb`, `buildings/field_outpost.glb`, `buildings/helipad.glb`, `buildings/medical_tent.glb`, `buildings/outpost.glb`, `buildings/research.glb`, `fortifications/barbed_wire.glb`, `fortifications/bunker.glb`, `fortifications/camo_net.glb`, `fortifications/concrete_bunker.glb`, `fortifications/concrete_wall.glb`, `fortifications/landmine.glb`, `fortifications/mg_nest.glb`, `fortifications/tank_trench.glb`, `fx_support/airstrike_beacon.glb`, `fx_support/explosion_hd.glb`, `fx_support/shockwave_ring.glb`, `fx_support/smoke_screen.glb`, `props/rock_09.glb`, `props/supply_crate.glb`, `vehicles/ammo_truck.glb`, `vehicles/apc_stryker.glb`, `vehicles/attack_heli.glb`, `vehicles/excavator.glb`, `vehicles/howitzer_d30.glb`, `vehicles/ifv_bradley.glb`, `vehicles/laser_aa.glb`, `vehicles/mbt_leopard.glb`, `vehicles/mlrs_himars.glb`, `vehicles/spaag_gepard.glb`, `vehicles/spaag_pantsir.glb`, `vehicles/supply_truck.glb`, `vehicles/utility_heli.glb`, `weapons/atgm_launcher.glb`, `weapons/grenade.glb`, `weapons/mg.glb`, `weapons/mortar.glb`, `weapons/rpg.glb`。
- **碰撞体**：42 个资产含碰撞体：`asset-pipeline/models/SM_SupplyCrate.glb`, `asset-pipeline/models/buildings/SM_field_outpost.glb`, `asset-pipeline/models/buildings/SM_helipad.glb`, `asset-pipeline/models/buildings/SM_medical_tent.glb`, `asset-pipeline/models/buildings/SM_outpost.glb`, `asset-pipeline/models/buildings/SM_research.glb`, `asset-pipeline/models/characters/SM_Human_Soldier_Collision.glb`, `asset-pipeline/models/characters/gunner/SM_Human_Gunner_Collision.glb`, `asset-pipeline/models/characters/medic/SM_Human_Medic_Collision.glb`, `asset-pipeline/models/characters/recon/SM_Human_Recon_Collision.glb`, `asset-pipeline/models/characters/sniper/SM_Human_Sniper_Collision.glb`, `asset-pipeline/models/fortifications/SM_barbed_wire.glb`, `asset-pipeline/models/fortifications/SM_bunker.glb`, `asset-pipeline/models/fortifications/SM_camo_net.glb`, `asset-pipeline/models/fortifications/SM_concrete_bunker.glb`, `asset-pipeline/models/fortifications/SM_concrete_wall.glb`, `asset-pipeline/models/fortifications/SM_landmine.glb`, `asset-pipeline/models/fortifications/SM_mg_nest.glb`, `asset-pipeline/models/fortifications/SM_tank_trench.glb`, `asset-pipeline/models/fx_support/SM_Fx_AirstrikeBeacon.glb`, `asset-pipeline/models/fx_support/SM_Fx_ExplosionHD.glb`, `asset-pipeline/models/fx_support/SM_Fx_ShockwaveRing.glb`, `asset-pipeline/models/fx_support/SM_Fx_SmokeScreen.glb`, `asset-pipeline/models/vehicles/SM_Vehicle_Howitzer_D30.glb`, `asset-pipeline/models/vehicles/SM_Vehicle_MLRS_HIMARS.glb`, `asset-pipeline/models/vehicles/SM_Vehicle_SPAAG_Pantsir.glb`, `asset-pipeline/models/vehicles/SM_ammo_truck.glb`, `asset-pipeline/models/vehicles/SM_apc_stryker.glb`, `asset-pipeline/models/vehicles/SM_attack_heli.glb`, `asset-pipeline/models/vehicles/SM_excavator.glb`, `asset-pipeline/models/vehicles/SM_ifv_bradley.glb`, `asset-pipeline/models/vehicles/SM_laser_aa.glb`, `asset-pipeline/models/vehicles/SM_mbt_leopard.glb`, `asset-pipeline/models/vehicles/SM_spaag_gepard.glb`, `asset-pipeline/models/vehicles/SM_supply_truck.glb`, `asset-pipeline/models/vehicles/SM_utility_heli.glb`, `asset-pipeline/models/weapons/SM_Weapon_ATGM.glb`, `asset-pipeline/models/weapons/SM_Weapon_Grenade.glb`, `asset-pipeline/models/weapons/SM_Weapon_MG.glb`, `asset-pipeline/models/weapons/SM_Weapon_Mortar.glb`, `asset-pipeline/models/weapons/SM_Weapon_RPG.glb`, `props/supply_crate.glb`；其余运行时碰撞由包围盒计算。
- **FBX 交付物**（不在 GLB 解析范围内）：`asset-pipeline/models/SM_SupplyCrate.fbx`、`asset-pipeline/models/characters/SM_Human_Soldier.fbx`（LOD0 + 12 clip + 内嵌贴图），指标见 `asset-pipeline/*_metrics.json`。
- **导出规范**：全部为 glTF 2.0 二进制（GLB），Y-up，单位米；模型朝向 +Z（Blender 中 -Y 为正面）；
  命名：`SM_<Name>`（静态模型）/ `soldier|worker|hero`（角色，含动画）/ `<id>`（Poly Haven 道具原名）。

## 逐项详情

### `asset-pipeline/models/SM_SupplyCrate.glb`

- 三角面 / 顶点：8,434 / 14,038；图元 4，节点 4
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 1、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.0, 0.996, 1.0]）；法线：有；切线：有
- LOD 节点：SM_SupplyCrate_LOD0, SM_SupplyCrate_LOD1, SM_SupplyCrate_LOD2；碰撞节点：SM_SupplyCrate-col
- 原始包围盒尺寸（未计节点缩放）：x=1.25 y=1.14 z=0.79（glTF Y-up，单位米）

### `asset-pipeline/models/buildings/SM_field_outpost.glb`

- 三角面 / 顶点：8,531 / 15,284；图元 37，节点 4
- 材质 13 个，内嵌图片 25 张；贴图通道：BaseColor 9、MetallicRoughness 8、Normal 8、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_field_outpost_LOD0, SM_field_outpost_LOD1, SM_field_outpost_LOD2；碰撞节点：SM_field_outpost-col
- 原始包围盒尺寸（未计节点缩放）：x=4.6 y=5.05 z=3.5（glTF Y-up，单位米）

### `asset-pipeline/models/buildings/SM_helipad.glb`

- 三角面 / 顶点：10,962 / 16,983；图元 55，节点 4
- 材质 19 个，内嵌图片 30 张；贴图通道：BaseColor 12、MetallicRoughness 12、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.011, 0.996, 0.996]）；法线：有；切线：有
- LOD 节点：SM_helipad_LOD0, SM_helipad_LOD1, SM_helipad_LOD2；碰撞节点：SM_helipad-col
- 原始包围盒尺寸（未计节点缩放）：x=9.39 y=4.9 z=9.68（glTF Y-up，单位米）

### `asset-pipeline/models/buildings/SM_medical_tent.glb`

- 三角面 / 顶点：4,458 / 8,768；图元 37，节点 4
- 材质 13 个，内嵌图片 30 张；贴图通道：BaseColor 10、MetallicRoughness 10、Normal 10、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.005, 0.996, 0.996]）；法线：有；切线：有
- LOD 节点：SM_medical_tent_LOD0, SM_medical_tent_LOD1, SM_medical_tent_LOD2；碰撞节点：SM_medical_tent-col
- 原始包围盒尺寸（未计节点缩放）：x=8.74 y=3.92 z=6.35（glTF Y-up，单位米）

### `asset-pipeline/models/buildings/SM_outpost.glb`

- 三角面 / 顶点：21,242 / 40,411；图元 55，节点 4
- 材质 19 个，内嵌图片 36 张；贴图通道：BaseColor 13、MetallicRoughness 13、Normal 13、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.004, 0.988, 0.996]）；法线：有；切线：有
- LOD 节点：SM_outpost_LOD0, SM_outpost_LOD1, SM_outpost_LOD2；碰撞节点：SM_outpost-col
- 原始包围盒尺寸（未计节点缩放）：x=11.8 y=8.66 z=11.8（glTF Y-up，单位米）

### `asset-pipeline/models/buildings/SM_research.glb`

- 三角面 / 顶点：12,708 / 20,870；图元 43，节点 4
- 材质 15 个，内嵌图片 30 张；贴图通道：BaseColor 11、MetallicRoughness 11、Normal 11、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.004, 0.996, 0.996]）；法线：有；切线：有
- LOD 节点：SM_research_LOD0, SM_research_LOD1, SM_research_LOD2；碰撞节点：SM_research-col
- 原始包围盒尺寸（未计节点缩放）：x=11.52 y=10.65 z=9.19（glTF Y-up，单位米）

### `asset-pipeline/models/characters/SM_Human_Soldier_Collision.glb`

- 三角面 / 顶点：256 / 544；图元 1，节点 1
- 材质 1 个，内嵌图片 0 张；贴图通道：BaseColor 0、MetallicRoughness 0、Normal 0、Occlusion 0、Emissive 0
- UV：**缺失**；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.6 y=1.72 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/SM_Human_Soldier_LOD0.glb`

- 三角面 / 顶点：43,534 / 30,619；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- LOD 节点：LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/SM_Human_Soldier_LOD1.glb`

- 三角面 / 顶点：23,064 / 18,789；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- LOD 节点：LOD1；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/SM_Human_Soldier_LOD2.glb`

- 三角面 / 顶点：10,781 / 9,380；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.005, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- LOD 节点：LOD2；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/gunner/SM_Human_Gunner_Collision.glb`

- 三角面 / 顶点：256 / 544；图元 1，节点 1
- 材质 1 个，内嵌图片 0 张；贴图通道：BaseColor 0、MetallicRoughness 0、Normal 0、Occlusion 0、Emissive 0
- UV：**缺失**；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.6 y=1.72 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/gunner/SM_Human_Gunner_LOD0.glb`

- 三角面 / 顶点：43,534 / 30,619；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- LOD 节点：LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/gunner/SM_Human_Gunner_LOD1.glb`

- 三角面 / 顶点：23,064 / 18,789；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- LOD 节点：LOD1；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/gunner/SM_Human_Gunner_LOD2.glb`

- 三角面 / 顶点：10,781 / 9,380；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.005, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- LOD 节点：LOD2；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/medic/SM_Human_Medic_Collision.glb`

- 三角面 / 顶点：256 / 544；图元 1，节点 1
- 材质 1 个，内嵌图片 0 张；贴图通道：BaseColor 0、MetallicRoughness 0、Normal 0、Occlusion 0、Emissive 0
- UV：**缺失**；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.6 y=1.72 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/medic/SM_Human_Medic_LOD0.glb`

- 三角面 / 顶点：43,534 / 30,619；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- LOD 节点：LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/medic/SM_Human_Medic_LOD1.glb`

- 三角面 / 顶点：23,064 / 18,789；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- LOD 节点：LOD1；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/medic/SM_Human_Medic_LOD2.glb`

- 三角面 / 顶点：10,781 / 9,380；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.005, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- LOD 节点：LOD2；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/recon/SM_Human_Recon_Collision.glb`

- 三角面 / 顶点：256 / 544；图元 1，节点 1
- 材质 1 个，内嵌图片 0 张；贴图通道：BaseColor 0、MetallicRoughness 0、Normal 0、Occlusion 0、Emissive 0
- UV：**缺失**；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.6 y=1.72 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/recon/SM_Human_Recon_LOD0.glb`

- 三角面 / 顶点：43,534 / 30,619；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- LOD 节点：LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/recon/SM_Human_Recon_LOD1.glb`

- 三角面 / 顶点：23,064 / 18,789；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- LOD 节点：LOD1；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/recon/SM_Human_Recon_LOD2.glb`

- 三角面 / 顶点：10,781 / 9,380；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.005, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- LOD 节点：LOD2；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/sniper/SM_Human_Sniper_Collision.glb`

- 三角面 / 顶点：256 / 544；图元 1，节点 1
- 材质 1 个，内嵌图片 0 张；贴图通道：BaseColor 0、MetallicRoughness 0、Normal 0、Occlusion 0、Emissive 0
- UV：**缺失**；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.6 y=1.72 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/sniper/SM_Human_Sniper_LOD0.glb`

- 三角面 / 顶点：43,534 / 30,619；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- LOD 节点：LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/sniper/SM_Human_Sniper_LOD1.glb`

- 三角面 / 顶点：23,064 / 18,789；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- LOD 节点：LOD1；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/characters/sniper/SM_Human_Sniper_LOD2.glb`

- 三角面 / 顶点：10,781 / 9,380；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.005, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- LOD 节点：LOD2；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `asset-pipeline/models/fortifications/SM_barbed_wire.glb`

- 三角面 / 顶点：7,012 / 10,372；图元 13，节点 4
- 材质 5 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.004, 0.996, 0.996]）；法线：有；切线：有
- LOD 节点：SM_barbed_wire_LOD0, SM_barbed_wire_LOD1, SM_barbed_wire_LOD2；碰撞节点：SM_barbed_wire-col
- 原始包围盒尺寸（未计节点缩放）：x=3.17 y=1.46 z=0.77（glTF Y-up，单位米）

### `asset-pipeline/models/fortifications/SM_bunker.glb`

- 三角面 / 顶点：2,905 / 4,811；图元 34，节点 4
- 材质 12 个，内嵌图片 28 张；贴图通道：BaseColor 10、MetallicRoughness 9、Normal 9、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.004, 0.993, 0.996]）；法线：有；切线：有
- LOD 节点：SM_bunker_LOD0, SM_bunker_LOD1, SM_bunker_LOD2；碰撞节点：SM_bunker-col
- 原始包围盒尺寸（未计节点缩放）：x=4.91 y=3.91 z=3.93（glTF Y-up，单位米）

### `asset-pipeline/models/fortifications/SM_camo_net.glb`

- 三角面 / 顶点：3,022 / 2,744；图元 16，节点 4
- 材质 6 个，内嵌图片 13 张；贴图通道：BaseColor 5、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.002, 0.004, 0.998, 0.998]）；法线：有；切线：有
- LOD 节点：SM_camo_net_LOD0, SM_camo_net_LOD1, SM_camo_net_LOD2；碰撞节点：SM_camo_net-col
- 原始包围盒尺寸（未计节点缩放）：x=5.06 y=2.12 z=3.66（glTF Y-up，单位米）

### `asset-pipeline/models/fortifications/SM_concrete_bunker.glb`

- 三角面 / 顶点：3,929 / 7,383；图元 28，节点 4
- 材质 10 个，内嵌图片 21 张；贴图通道：BaseColor 8、MetallicRoughness 8、Normal 8、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.004, 0.994, 0.996]）；法线：有；切线：有
- LOD 节点：SM_concrete_bunker_LOD0, SM_concrete_bunker_LOD1, SM_concrete_bunker_LOD2；碰撞节点：SM_concrete_bunker-col
- 原始包围盒尺寸（未计节点缩放）：x=5.29 y=4.63 z=5.27（glTF Y-up，单位米）

### `asset-pipeline/models/fortifications/SM_concrete_wall.glb`

- 三角面 / 顶点：1,708 / 2,936；图元 16，节点 4
- 材质 6 个，内嵌图片 9 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.982, 0.997]）；法线：有；切线：有
- LOD 节点：SM_concrete_wall_LOD0, SM_concrete_wall_LOD1, SM_concrete_wall_LOD2；碰撞节点：SM_concrete_wall-col
- 原始包围盒尺寸（未计节点缩放）：x=4.28 y=2.66 z=0.64（glTF Y-up，单位米）

### `asset-pipeline/models/fortifications/SM_landmine.glb`

- 三角面 / 顶点：6,368 / 9,072；图元 13，节点 4
- 材质 5 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.991, 0.995]）；法线：有；切线：有
- LOD 节点：SM_landmine_LOD0, SM_landmine_LOD1, SM_landmine_LOD2；碰撞节点：SM_landmine-col
- 原始包围盒尺寸（未计节点缩放）：x=1.11 y=0.35 z=0.38（glTF Y-up，单位米）

### `asset-pipeline/models/fortifications/SM_mg_nest.glb`

- 三角面 / 顶点：5,836 / 11,488；图元 22，节点 4
- 材质 8 个，内嵌图片 18 张；贴图通道：BaseColor 6、MetallicRoughness 6、Normal 6、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.016, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_mg_nest_LOD0, SM_mg_nest_LOD1, SM_mg_nest_LOD2；碰撞节点：SM_mg_nest-col
- 原始包围盒尺寸（未计节点缩放）：x=2.95 y=1.23 z=2.99（glTF Y-up，单位米）

### `asset-pipeline/models/fortifications/SM_tank_trench.glb`

- 三角面 / 顶点：7,864 / 16,228；图元 16，节点 4
- 材质 6 个，内嵌图片 15 张；贴图通道：BaseColor 5、MetallicRoughness 5、Normal 5、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.004, 0.989, 0.996]）；法线：有；切线：有
- LOD 节点：SM_tank_trench_LOD0, SM_tank_trench_LOD1, SM_tank_trench_LOD2；碰撞节点：SM_tank_trench-col
- 原始包围盒尺寸（未计节点缩放）：x=6.52 y=1.92 z=3.8（glTF Y-up，单位米）

### `asset-pipeline/models/fx_support/SM_Fx_AirstrikeBeacon.glb`

- 三角面 / 顶点：3,342 / 4,434；图元 19，节点 4
- 材质 7 个，内嵌图片 13 张；贴图通道：BaseColor 5、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.002, 0.061, 0.998, 0.998]）；法线：有；切线：有
- LOD 节点：SM_Fx_AirstrikeBeacon_LOD0, SM_Fx_AirstrikeBeacon_LOD1, SM_Fx_AirstrikeBeacon_LOD2；碰撞节点：SM_Fx_AirstrikeBeacon-col
- 原始包围盒尺寸（未计节点缩放）：x=1.54 y=2.37 z=1.48（glTF Y-up，单位米）

### `asset-pipeline/models/fx_support/SM_Fx_ExplosionHD.glb`

- 三角面 / 顶点：1,392 / 2,967；图元 19，节点 4
- 材质 7 个，内嵌图片 6 张；贴图通道：BaseColor 4、MetallicRoughness 1、Normal 1、Occlusion 0、Emissive 1
- UV：有（TEXCOORD_0 范围 [0.002, 0.003, 0.998, 0.998]）；法线：有；切线：有
- LOD 节点：SM_Fx_ExplosionHD_LOD0, SM_Fx_ExplosionHD_LOD1, SM_Fx_ExplosionHD_LOD2；碰撞节点：SM_Fx_ExplosionHD-col
- 原始包围盒尺寸（未计节点缩放）：x=3.62 y=3.17 z=3.74（glTF Y-up，单位米）

### `asset-pipeline/models/fx_support/SM_Fx_ShockwaveRing.glb`

- 三角面 / 顶点：516 / 1,215；图元 13，节点 4
- 材质 5 个，内嵌图片 5 张；贴图通道：BaseColor 3、MetallicRoughness 1、Normal 1、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.002, 0.041, 0.998, 0.998]）；法线：有；切线：有
- LOD 节点：SM_Fx_ShockwaveRing_LOD0, SM_Fx_ShockwaveRing_LOD1, SM_Fx_ShockwaveRing_LOD2；碰撞节点：SM_Fx_ShockwaveRing-col
- 原始包围盒尺寸（未计节点缩放）：x=3.4 y=1.29 z=3.4（glTF Y-up，单位米）

### `asset-pipeline/models/fx_support/SM_Fx_SmokeScreen.glb`

- 三角面 / 顶点：2,280 / 3,168；图元 10，节点 4
- 材质 4 个，内嵌图片 7 张；贴图通道：BaseColor 3、MetallicRoughness 2、Normal 2、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.002, 0.015, 0.998, 0.998]）；法线：有；切线：有
- LOD 节点：SM_Fx_SmokeScreen_LOD0, SM_Fx_SmokeScreen_LOD1, SM_Fx_SmokeScreen_LOD2；碰撞节点：SM_Fx_SmokeScreen-col
- 原始包围盒尺寸（未计节点缩放）：x=4.79 y=2.4 z=1.84（glTF Y-up，单位米）

### `asset-pipeline/models/vehicles/SM_Vehicle_Howitzer_D30.glb`

- 三角面 / 顶点：14,065 / 39,457；图元 4，节点 4
- 材质 2 个，内嵌图片 1 张；贴图通道：BaseColor 1、MetallicRoughness 0、Normal 0、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.001, 0.002, 0.999, 0.997]）；法线：有；切线：有
- LOD 节点：SM_Vehicle_Howitzer_D30_LOD0, SM_Vehicle_Howitzer_D30_LOD1, SM_Vehicle_Howitzer_D30_LOD2；碰撞节点：SM_Vehicle_Howitzer_D30-col
- 原始包围盒尺寸（未计节点缩放）：x=4.88 y=1.6 z=5.41（glTF Y-up，单位米）

### `asset-pipeline/models/vehicles/SM_Vehicle_MLRS_HIMARS.glb`

- 三角面 / 顶点：40,163 / 69,324；图元 10，节点 4
- 材质 4 个，内嵌图片 9 张；贴图通道：BaseColor 3、MetallicRoughness 3、Normal 3、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.0, -0.004, 1.0, 0.998]）；法线：有；切线：有
- LOD 节点：SM_Vehicle_MLRS_HIMARS_LOD0, SM_Vehicle_MLRS_HIMARS_LOD1, SM_Vehicle_MLRS_HIMARS_LOD2；碰撞节点：SM_Vehicle_MLRS_HIMARS-col
- 原始包围盒尺寸（未计节点缩放）：x=2.58 y=2.52 z=7.0（glTF Y-up，单位米）

### `asset-pipeline/models/vehicles/SM_Vehicle_SPAAG_Pantsir.glb`

- 三角面 / 顶点：53,940 / 118,298；图元 13，节点 4
- 材质 5 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.001, 0.003, 0.999, 0.999]）；法线：有；切线：有
- LOD 节点：SM_Vehicle_SPAAG_Pantsir_LOD0, SM_Vehicle_SPAAG_Pantsir_LOD1, SM_Vehicle_SPAAG_Pantsir_LOD2；碰撞节点：SM_Vehicle_SPAAG_Pantsir-col
- 原始包围盒尺寸（未计节点缩放）：x=2.43 y=4.2 z=8.0（glTF Y-up，单位米）

### `asset-pipeline/models/vehicles/SM_ammo_truck.glb`

- 三角面 / 顶点：16,411 / 27,892；图元 40，节点 4
- 材质 14 个，内嵌图片 24 张；贴图通道：BaseColor 8、MetallicRoughness 8、Normal 8、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.015, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_ammo_truck_LOD0, SM_ammo_truck_LOD1, SM_ammo_truck_LOD2；碰撞节点：SM_ammo_truck-col
- 原始包围盒尺寸（未计节点缩放）：x=2.95 y=4.0 z=8.18（glTF Y-up，单位米）

### `asset-pipeline/models/vehicles/SM_apc_stryker.glb`

- 三角面 / 顶点：15,098 / 23,526；图元 22，节点 4
- 材质 8 个，内嵌图片 9 张；贴图通道：BaseColor 3、MetallicRoughness 3、Normal 3、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.984, 0.995]）；法线：有；切线：有
- LOD 节点：SM_apc_stryker_LOD0, SM_apc_stryker_LOD1, SM_apc_stryker_LOD2；碰撞节点：SM_apc_stryker-col
- 原始包围盒尺寸（未计节点缩放）：x=3.06 y=3.9 z=7.17（glTF Y-up，单位米）

### `asset-pipeline/models/vehicles/SM_attack_heli.glb`

- 三角面 / 顶点：17,755 / 27,467；图元 22，节点 4
- 材质 8 个，内嵌图片 9 张；贴图通道：BaseColor 3、MetallicRoughness 3、Normal 3、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.986, 0.995]）；法线：有；切线：有
- LOD 节点：SM_attack_heli_LOD0, SM_attack_heli_LOD1, SM_attack_heli_LOD2；碰撞节点：SM_attack_heli-col
- 原始包围盒尺寸（未计节点缩放）：x=13.65 y=4.89 z=16.64（glTF Y-up，单位米）

### `asset-pipeline/models/vehicles/SM_excavator.glb`

- 三角面 / 顶点：20,092 / 32,844；图元 25，节点 4
- 材质 9 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.006, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_excavator_LOD0, SM_excavator_LOD1, SM_excavator_LOD2；碰撞节点：SM_excavator-col
- 原始包围盒尺寸（未计节点缩放）：x=2.6 y=4.05 z=8.14（glTF Y-up，单位米）

### `asset-pipeline/models/vehicles/SM_ifv_bradley.glb`

- 三角面 / 顶点：22,347 / 33,809；图元 25，节点 4
- 材质 9 个，内嵌图片 9 张；贴图通道：BaseColor 3、MetallicRoughness 3、Normal 3、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.984, 0.995]）；法线：有；切线：有
- LOD 节点：SM_ifv_bradley_LOD0, SM_ifv_bradley_LOD1, SM_ifv_bradley_LOD2；碰撞节点：SM_ifv_bradley-col
- 原始包围盒尺寸（未计节点缩放）：x=3.47 y=4.1 z=6.68（glTF Y-up，单位米）

### `asset-pipeline/models/vehicles/SM_laser_aa.glb`

- 三角面 / 顶点：23,855 / 36,422；图元 40，节点 4
- 材质 14 个，内嵌图片 18 张；贴图通道：BaseColor 6、MetallicRoughness 6、Normal 6、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.985, 0.995]）；法线：有；切线：有
- LOD 节点：SM_laser_aa_LOD0, SM_laser_aa_LOD1, SM_laser_aa_LOD2；碰撞节点：SM_laser_aa-col
- 原始包围盒尺寸（未计节点缩放）：x=3.0 y=3.6 z=7.57（glTF Y-up，单位米）

### `asset-pipeline/models/vehicles/SM_mbt_leopard.glb`

- 三角面 / 顶点：30,579 / 46,067；图元 25，节点 4
- 材质 9 个，内嵌图片 9 张；贴图通道：BaseColor 3、MetallicRoughness 3、Normal 3、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_mbt_leopard_LOD0, SM_mbt_leopard_LOD1, SM_mbt_leopard_LOD2；碰撞节点：SM_mbt_leopard-col
- 原始包围盒尺寸（未计节点缩放）：x=3.81 y=4.25 z=10.11（glTF Y-up，单位米）

### `asset-pipeline/models/vehicles/SM_spaag_gepard.glb`

- 三角面 / 顶点：28,216 / 41,799；图元 28，节点 4
- 材质 10 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_spaag_gepard_LOD0, SM_spaag_gepard_LOD1, SM_spaag_gepard_LOD2；碰撞节点：SM_spaag_gepard-col
- 原始包围盒尺寸（未计节点缩放）：x=3.68 y=3.9 z=7.29（glTF Y-up，单位米）

### `asset-pipeline/models/vehicles/SM_supply_truck.glb`

- 三角面 / 顶点：16,758 / 27,127；图元 31，节点 4
- 材质 11 个，内嵌图片 15 张；贴图通道：BaseColor 5、MetallicRoughness 5、Normal 5、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_supply_truck_LOD0, SM_supply_truck_LOD1, SM_supply_truck_LOD2；碰撞节点：SM_supply_truck-col
- 原始包围盒尺寸（未计节点缩放）：x=2.95 y=4.1 z=7.32（glTF Y-up，单位米）

### `asset-pipeline/models/vehicles/SM_utility_heli.glb`

- 三角面 / 顶点：8,682 / 14,540；图元 19，节点 4
- 材质 7 个，内嵌图片 6 张；贴图通道：BaseColor 2、MetallicRoughness 2、Normal 2、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_utility_heli_LOD0, SM_utility_heli_LOD1, SM_utility_heli_LOD2；碰撞节点：SM_utility_heli-col
- 原始包围盒尺寸（未计节点缩放）：x=13.9 y=4.92 z=15.36（glTF Y-up，单位米）

### `asset-pipeline/models/weapons/SM_Weapon_ATGM.glb`

- 三角面 / 顶点：4,679 / 7,341；图元 22，节点 4
- 材质 8 个，内嵌图片 15 张；贴图通道：BaseColor 5、MetallicRoughness 5、Normal 5、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.006, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_Weapon_ATGM_LOD0, SM_Weapon_ATGM_LOD1, SM_Weapon_ATGM_LOD2；碰撞节点：SM_Weapon_ATGM-col
- 原始包围盒尺寸（未计节点缩放）：x=0.21 y=0.64 z=1.54（glTF Y-up，单位米）

### `asset-pipeline/models/weapons/SM_Weapon_Grenade.glb`

- 三角面 / 顶点：2,369 / 2,919；图元 16，节点 4
- 材质 6 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.991, 0.997]）；法线：有；切线：有
- LOD 节点：SM_Weapon_Grenade_LOD0, SM_Weapon_Grenade_LOD1, SM_Weapon_Grenade_LOD2；碰撞节点：SM_Weapon_Grenade-col
- 原始包围盒尺寸（未计节点缩放）：x=0.09 y=0.17 z=0.11（glTF Y-up，单位米）

### `asset-pipeline/models/weapons/SM_Weapon_MG.glb`

- 三角面 / 顶点：4,942 / 8,690；图元 16，节点 4
- 材质 6 个，内嵌图片 6 张；贴图通道：BaseColor 2、MetallicRoughness 2、Normal 2、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.006, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_Weapon_MG_LOD0, SM_Weapon_MG_LOD1, SM_Weapon_MG_LOD2；碰撞节点：SM_Weapon_MG-col
- 原始包围盒尺寸（未计节点缩放）：x=0.61 y=0.43 z=1.77（glTF Y-up，单位米）

### `asset-pipeline/models/weapons/SM_Weapon_Mortar.glb`

- 三角面 / 顶点：6,199 / 9,657；图元 19，节点 4
- 材质 7 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_Weapon_Mortar_LOD0, SM_Weapon_Mortar_LOD1, SM_Weapon_Mortar_LOD2；碰撞节点：SM_Weapon_Mortar-col
- 原始包围盒尺寸（未计节点缩放）：x=1.22 y=1.45 z=0.9（glTF Y-up，单位米）

### `asset-pipeline/models/weapons/SM_Weapon_RPG.glb`

- 三角面 / 顶点：4,562 / 6,757；图元 19，节点 4
- 材质 7 个，内嵌图片 15 张；贴图通道：BaseColor 5、MetallicRoughness 5、Normal 5、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.004, 0.991, 0.996]）；法线：有；切线：有
- LOD 节点：SM_Weapon_RPG_LOD0, SM_Weapon_RPG_LOD1, SM_Weapon_RPG_LOD2；碰撞节点：SM_Weapon_RPG-col
- 原始包围盒尺寸（未计节点缩放）：x=0.15 y=0.27 z=1.78（glTF Y-up，单位米）

### `buildings/barracks.glb`

- 三角面 / 顶点：12,416 / 17,012；图元 7，节点 7
- 材质 7 个，内嵌图片 6 张；贴图通道：BaseColor 3、MetallicRoughness 0、Normal 3、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [-1.369, -1.376, 2.347, 2.376]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=9.73 y=6.3 z=9.0（glTF Y-up，单位米）

### `buildings/factory.glb`

- 三角面 / 顶点：14,528 / 21,516；图元 7，节点 7
- 材质 7 个，内嵌图片 6 张；贴图通道：BaseColor 3、MetallicRoughness 0、Normal 3、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [-2.509, -1.885, 3.51, 2.885]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=15.95 y=7.1 z=11.12（glTF Y-up，单位米）

### `buildings/field_outpost.glb`

- 三角面 / 顶点：5,316 / 8,979；图元 12，节点 1
- 材质 12 个，内嵌图片 25 张；贴图通道：BaseColor 9、MetallicRoughness 8、Normal 8、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_field_outpost_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=4.6 y=5.05 z=3.5（glTF Y-up，单位米）

### `buildings/helipad.glb`

- 三角面 / 顶点：6,804 / 9,620；图元 18，节点 1
- 材质 18 个，内嵌图片 30 张；贴图通道：BaseColor 12、MetallicRoughness 12、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.011, 0.996, 0.996]）；法线：有；切线：有
- LOD 节点：SM_helipad_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=9.39 y=4.9 z=9.68（glTF Y-up，单位米）

### `buildings/hq.glb`

- 三角面 / 顶点：18,744 / 25,987；图元 7，节点 7
- 材质 7 个，内嵌图片 6 张；贴图通道：BaseColor 3、MetallicRoughness 0、Normal 3、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [-2.577, -2.279, 3.572, 3.291]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=17.75 y=9.54 z=15.27（glTF Y-up，单位米）

### `buildings/medical_tent.glb`

- 三角面 / 顶点：2,788 / 5,194；图元 12，节点 1
- 材质 12 个，内嵌图片 30 张；贴图通道：BaseColor 10、MetallicRoughness 10、Normal 10、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.005, 0.996, 0.996]）；法线：有；切线：有
- LOD 节点：SM_medical_tent_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=8.74 y=3.92 z=6.35（glTF Y-up，单位米）

### `buildings/outpost.glb`

- 三角面 / 顶点：13,276 / 24,231；图元 18，节点 1
- 材质 18 个，内嵌图片 36 张；贴图通道：BaseColor 13、MetallicRoughness 13、Normal 13、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.004, 0.988, 0.996]）；法线：有；切线：有
- LOD 节点：SM_outpost_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=11.8 y=8.66 z=11.8（glTF Y-up，单位米）

### `buildings/research.glb`

- 三角面 / 顶点：7,912 / 12,224；图元 14，节点 1
- 材质 14 个，内嵌图片 30 张；贴图通道：BaseColor 11、MetallicRoughness 11、Normal 11、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.004, 0.996, 0.996]）；法线：有；切线：有
- LOD 节点：SM_research_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=11.52 y=10.65 z=9.19（glTF Y-up，单位米）

### `fortifications/barbed_wire.glb`

- 三角面 / 顶点：3,986 / 5,554；图元 4，节点 1
- 材质 4 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.004, 0.996, 0.996]）；法线：有；切线：有
- LOD 节点：SM_barbed_wire_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=3.16 y=1.46 z=0.74（glTF Y-up，单位米）

### `fortifications/bunker.glb`

- 三角面 / 顶点：1,800 / 2,768；图元 11，节点 1
- 材质 11 个，内嵌图片 28 张；贴图通道：BaseColor 10、MetallicRoughness 9、Normal 9、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.004, 0.993, 0.996]）；法线：有；切线：有
- LOD 节点：SM_bunker_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=4.91 y=3.91 z=3.93（glTF Y-up，单位米）

### `fortifications/camo_net.glb`

- 三角面 / 顶点：1,880 / 1,620；图元 5，节点 1
- 材质 5 个，内嵌图片 13 张；贴图通道：BaseColor 5、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.002, 0.004, 0.998, 0.998]）；法线：有；切线：有
- LOD 节点：SM_camo_net_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=5.05 y=2.11 z=3.66（glTF Y-up，单位米）

### `fortifications/concrete_bunker.glb`

- 三角面 / 顶点：2,438 / 4,290；图元 9，节点 1
- 材质 9 个，内嵌图片 21 张；贴图通道：BaseColor 8、MetallicRoughness 8、Normal 8、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.004, 0.994, 0.996]）；法线：有；切线：有
- LOD 节点：SM_concrete_bunker_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=5.29 y=4.63 z=5.27（glTF Y-up，单位米）

### `fortifications/concrete_wall.glb`

- 三角面 / 顶点：1,060 / 1,644；图元 5，节点 1
- 材质 5 个，内嵌图片 9 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.982, 0.997]）；法线：有；切线：有
- LOD 节点：SM_concrete_wall_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=4.28 y=2.66 z=0.64（glTF Y-up，单位米）

### `fortifications/landmine.glb`

- 三角面 / 顶点：3,952 / 5,284；图元 4，节点 1
- 材质 4 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.991, 0.995]）；法线：有；切线：有
- LOD 节点：SM_landmine_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.11 y=0.35 z=0.38（glTF Y-up，单位米）

### `fortifications/mg_nest.glb`

- 三角面 / 顶点：3,628 / 6,664；图元 7，节点 1
- 材质 7 个，内嵌图片 18 张；贴图通道：BaseColor 6、MetallicRoughness 6、Normal 6、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.016, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_mg_nest_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=2.95 y=1.23 z=2.99（glTF Y-up，单位米）

### `fortifications/tank_trench.glb`

- 三角面 / 顶点：4,884 / 9,740；图元 5，节点 1
- 材质 5 个，内嵌图片 15 张；贴图通道：BaseColor 5、MetallicRoughness 5、Normal 5、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.004, 0.989, 0.996]）；法线：有；切线：有
- LOD 节点：SM_tank_trench_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=6.52 y=1.92 z=3.8（glTF Y-up，单位米）

### `fx/dust_debris.glb`

- 三角面 / 顶点：280 / 308；图元 1，节点 1
- 材质 1 个，内嵌图片 0 张；贴图通道：BaseColor 0、MetallicRoughness 0、Normal 0、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.0, 0.528, 1.0, 1.0]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=1.37 y=0.53 z=1.59（glTF Y-up，单位米）

### `fx/explosion_fireball.glb`

- 三角面 / 顶点：400 / 268；图元 2，节点 1
- 材质 2 个，内嵌图片 0 张；贴图通道：BaseColor 0、MetallicRoughness 0、Normal 0、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.0, 0.528, 1.0, 1.0]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=2 y=2 z=2.0（glTF Y-up，单位米）

### `fx/muzzle_flash.glb`

- 三角面 / 顶点：44 / 58；图元 1，节点 1
- 材质 1 个，内嵌图片 0 张；贴图通道：BaseColor 0、MetallicRoughness 0、Normal 0、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [-0.0, 0.0, 1.0, 1.0]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.23 y=0.11 z=0.23（glTF Y-up，单位米）

### `fx/shell_casing.glb`

- 三角面 / 顶点：88 / 100；图元 1，节点 1
- 材质 1 个，内嵌图片 0 张；贴图通道：BaseColor 0、MetallicRoughness 0、Normal 0、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.0, 0.0, 1.0, 0.99]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.01 y=0.06 z=0.01（glTF Y-up，单位米）

### `fx/smoke_puff.glb`

- 三角面 / 顶点：400 / 315；图元 1，节点 1
- 材质 1 个，内嵌图片 0 张；贴图通道：BaseColor 0、MetallicRoughness 0、Normal 0、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.0, 0.528, 1.0, 1.0]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=1.39 y=1.1 z=1.32（glTF Y-up，单位米）

### `fx/tracer.glb`

- 三角面 / 顶点：28 / 34；图元 1，节点 1
- 材质 1 个，内嵌图片 0 张；贴图通道：BaseColor 0、MetallicRoughness 0、Normal 0、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.0, 0.0, 1.0, 0.99]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.02 y=0.5 z=0.02（glTF Y-up，单位米）

### `fx_support/airstrike_beacon.glb`

- 三角面 / 顶点：1,110 / 1,470；图元 6，节点 1
- 材质 6 个，内嵌图片 13 张；贴图通道：BaseColor 5、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.002, 0.061, 0.998, 0.998]）；法线：有；切线：有
- LOD 节点：SM_Fx_AirstrikeBeacon_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.54 y=2.37 z=1.48（glTF Y-up，单位米）

### `fx_support/explosion_hd.glb`

- 三角面 / 顶点：460 / 981；图元 6，节点 1
- 材质 6 个，内嵌图片 6 张；贴图通道：BaseColor 4、MetallicRoughness 1、Normal 1、Occlusion 0、Emissive 1
- UV：有（TEXCOORD_0 范围 [0.002, 0.003, 0.998, 0.998]）；法线：有；切线：有
- LOD 节点：SM_Fx_ExplosionHD_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=3.62 y=3.17 z=3.74（glTF Y-up，单位米）

### `fx_support/shockwave_ring.glb`

- 三角面 / 顶点：168 / 397；图元 4，节点 1
- 材质 4 个，内嵌图片 5 张；贴图通道：BaseColor 3、MetallicRoughness 1、Normal 1、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.002, 0.041, 0.998, 0.998]）；法线：有；切线：有
- LOD 节点：SM_Fx_ShockwaveRing_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=3.4 y=1.29 z=3.4（glTF Y-up，单位米）

### `fx_support/smoke_screen.glb`

- 三角面 / 顶点：756 / 1,048；图元 3，节点 1
- 材质 3 个，内嵌图片 7 张；贴图通道：BaseColor 3、MetallicRoughness 2、Normal 2、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.002, 0.015, 0.998, 0.998]）；法线：有；切线：有
- LOD 节点：SM_Fx_SmokeScreen_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=4.79 y=2.4 z=1.84（glTF Y-up，单位米）

### `gunner.glb`

- 三角面 / 顶点：43,534 / 30,619；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `hero.glb`

- 三角面 / 顶点：43,534 / 30,619；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `human/soldier_human.glb`

- 三角面 / 顶点：57,476 / 33,731；图元 8，节点 62
- 材质 8 个，内嵌图片 11 张；贴图通道：BaseColor 8、MetallicRoughness 0、Normal 3、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.002, 0.998, 0.993]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 0 段：
- 原始包围盒尺寸（未计节点缩放）：x=1.06 y=1.82 z=0.45（glTF Y-up，单位米）

### `human/soldier_rigged.glb`

- 三角面 / 顶点：49,870 / 28,364；图元 13，节点 62
- 材质 13 个，内嵌图片 9 张；贴图通道：BaseColor 13、MetallicRoughness 0、Normal 2、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.007, 0.007, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 25 段：A_TPose, aim, Crouch_Fwd_Loop, crouch_idle, Crouch_Idle_Loop, crouch_walk, Death01, die, hit, Hit_Chest, idle, Idle_Loop, Interact, interact, Jog_Fwd_Loop, Pistol_Aim_Neutral, Pistol_Reload, Pistol_Shoot, reload, run, shoot, sprint, Sprint_Loop, walk, Walk_Loop
- 原始包围盒尺寸（未计节点缩放）：x=0.99 y=1.69 z=0.42（glTF Y-up，单位米）

### `medic.glb`

- 三角面 / 顶点：43,534 / 30,619；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `prop_Prop_AmmoBox.glb`

- 三角面 / 顶点：2,604 / 4,007；图元 1，节点 1
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 1、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.005, 0.997, 0.997]）；法线：有；切线：有
- 原始包围盒尺寸（未计节点缩放）：x=0.61 y=0.4 z=0.43（glTF Y-up，单位米）

### `prop_Prop_Sandbag_0_0.glb`

- 三角面 / 顶点：692 / 665；图元 1，节点 1
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 1、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.002, 0.042, 0.998, 0.998]）；法线：有；切线：有
- 原始包围盒尺寸（未计节点缩放）：x=0.61 y=0.2 z=0.35（glTF Y-up，单位米）

### `prop_Prop_Sandbag_0_1.glb`

- 三角面 / 顶点：1,384 / 1,371；图元 1，节点 1
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 1、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.014, 0.997, 0.997]）；法线：有；切线：有
- 原始包围盒尺寸（未计节点缩放）：x=1.21 y=0.2 z=0.37（glTF Y-up，单位米）

### `prop_Prop_Sandbag_1_0.glb`

- 三角面 / 顶点：1,948 / 1,852；图元 1，节点 1
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 1、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.993, 0.997]）；法线：有；切线：有
- 原始包围盒尺寸（未计节点缩放）：x=1.21 y=0.39 z=0.37（glTF Y-up，单位米）

### `prop_Prop_TankTrap.glb`

- 三角面 / 顶点：716 / 1,224；图元 1，节点 1
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 1、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.002, 0.002, 0.93, 0.998]）；法线：有；切线：有
- 原始包围盒尺寸（未计节点缩放）：x=1.7 y=1.29 z=1.7（glTF Y-up，单位米）

### `prop_Prop_WoodCrate.glb`

- 三角面 / 顶点：4,480 / 7,856；图元 1，节点 1
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 1、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.004, 0.996, 0.996]）；法线：有；切线：有
- 原始包围盒尺寸（未计节点缩放）：x=0.87 y=0.65 z=0.64（glTF Y-up，单位米）

### `props/Barrel_01.glb`

- 三角面 / 顶点：2,682 / 2,081；图元 1，节点 1
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.008, 0.008, 0.995, 0.988]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.56 y=0.88 z=0.56（glTF Y-up，单位米）

### `props/ammo_box.glb`

- 三角面 / 顶点：4,382 / 4,074；图元 5，节点 5
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.018, 0.011, 0.985, 0.982]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.09 y=0.18 z=0.26（glTF Y-up，单位米）

### `props/boulder_01.glb`

- 三角面 / 顶点：26,611 / 56,938；图元 1，节点 1
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.001, 0.002, 0.998, 0.999]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=1.27 y=1.01 z=1.84（glTF Y-up，单位米）

### `props/concrete_road_barrier.glb`

- 三角面 / 顶点：15,999 / 8,782；图元 1，节点 1
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.002, 0.002, 0.998, 0.998]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=1.54 y=0.83 z=0.64（glTF Y-up，单位米）

### `props/concrete_road_barrier_02.glb`

- 三角面 / 顶点：16,000 / 8,565；图元 1，节点 1
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.002, 0.002, 0.998, 0.998]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=1.56 y=1.11 z=0.44（glTF Y-up，单位米）

### `props/medical_box.glb`

- 三角面 / 顶点：3,718 / 3,411；图元 5，节点 5
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.989, 0.997]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.53 y=0.12 z=0.52（glTF Y-up，单位米）

### `props/metal_jerrycan_green.glb`

- 三角面 / 顶点：9,636 / 6,762；图元 5，节点 5
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.002, 0.046, 0.997, 0.998]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.35 y=0.52 z=0.17（glTF Y-up，单位米）

### `props/old_military_crate.glb`

- 三角面 / 顶点：15,996 / 14,110；图元 10，节点 10
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.001, 0.004, 0.991, 0.999]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.93 y=0.36 z=0.68（glTF Y-up，单位米）

### `props/portable_generator.glb`

- 三角面 / 顶点：15,999 / 18,082；图元 5，节点 4
- 材质 2 个，内嵌图片 5 张；贴图通道：BaseColor 2、MetallicRoughness 2、Normal 2、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.002, 0.002, 0.998, 0.998]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.82 y=0.59 z=0.56（glTF Y-up，单位米）

### `props/rock_07.glb`

- 三角面 / 顶点：14,844 / 7,914；图元 1，节点 1
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.0, 0.0, 0.927, 1.0]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.17 y=0.14 z=0.32（glTF Y-up，单位米）

### `props/rock_09.glb`

- 三角面 / 顶点：12,416 / 6,628；图元 1，节点 1
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.0, 0.026, 1.0, 1.0]）；法线：有；切线：无
- LOD 节点：rock_09_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=0.07 y=0.03 z=0.15（glTF Y-up，单位米）

### `props/supply_crate.glb`

- 三角面 / 顶点：8,434 / 14,038；图元 4，节点 4
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 1、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.0, 0.996, 1.0]）；法线：有；切线：有
- LOD 节点：SM_SupplyCrate_LOD0, SM_SupplyCrate_LOD1, SM_SupplyCrate_LOD2；碰撞节点：SM_SupplyCrate-col
- 原始包围盒尺寸（未计节点缩放）：x=1.25 y=1.14 z=0.79（glTF Y-up，单位米）

### `props/wooden_military_crate.glb`

- 三角面 / 顶点：15,997 / 13,317；图元 3，节点 3
- 材质 1 个，内嵌图片 3 张；贴图通道：BaseColor 1、MetallicRoughness 1、Normal 1、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.001, 0.019, 0.999, 0.999]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=1.24 y=0.42 z=0.73（glTF Y-up，单位米）

### `recon.glb`

- 三角面 / 顶点：43,534 / 30,619；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `sniper.glb`

- 三角面 / 顶点：43,534 / 30,619；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `soldier.glb`

- 三角面 / 顶点：43,534 / 30,619；图元 18，节点 70
- 材质 18 个，内嵌图片 32 张；贴图通道：BaseColor 18、MetallicRoughness 10、Normal 12、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

### `vehicles/ammo_truck.glb`

- 三角面 / 顶点：10,232 / 16,420；图元 13，节点 1
- 材质 13 个，内嵌图片 24 张；贴图通道：BaseColor 8、MetallicRoughness 8、Normal 8、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.015, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_ammo_truck_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=2.95 y=3.99 z=8.17（glTF Y-up，单位米）

### `vehicles/apc_stryker.glb`

- 三角面 / 顶点：9,412 / 13,912；图元 7，节点 1
- 材质 7 个，内嵌图片 9 张；贴图通道：BaseColor 3、MetallicRoughness 3、Normal 3、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.984, 0.995]）；法线：有；切线：有
- LOD 节点：SM_apc_stryker_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=3.06 y=3.89 z=7.17（glTF Y-up，单位米）

### `vehicles/attack_heli.glb`

- 三角面 / 顶点：11,040 / 15,815；图元 7，节点 1
- 材质 7 个，内嵌图片 9 张；贴图通道：BaseColor 3、MetallicRoughness 3、Normal 3、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.986, 0.995]）；法线：有；切线：有
- LOD 节点：SM_attack_heli_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=13.65 y=4.89 z=16.64（glTF Y-up，单位米）

### `vehicles/bmpt.glb`

- 三角面 / 顶点：39,024 / 64,692；图元 32，节点 83
- 材质 5 个，内嵌图片 13 张；贴图通道：BaseColor 5、MetallicRoughness 5、Normal 5、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.0, -0.9, 1.0, 1.675]）；法线：有；切线：有
- 原始包围盒尺寸（未计节点缩放）：x=6.88 y=4.25 z=3.51（glTF Y-up，单位米）

### `vehicles/excavator.glb`

- 三角面 / 顶点：12,492 / 19,194；图元 8，节点 1
- 材质 8 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.006, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_excavator_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=2.6 y=4.05 z=8.14（glTF Y-up，单位米）

### `vehicles/howitzer_d30.glb`

- 三角面 / 顶点：8,267 / 23,270；图元 1，节点 1
- 材质 1 个，内嵌图片 1 张；贴图通道：BaseColor 1、MetallicRoughness 0、Normal 0、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.001, 0.002, 0.999, 0.997]）；法线：有；切线：有
- LOD 节点：SM_Vehicle_Howitzer_D30_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=4.88 y=1.6 z=5.4（glTF Y-up，单位米）

### `vehicles/ifv_bradley.glb`

- 三角面 / 顶点：13,896 / 19,960；图元 8，节点 1
- 材质 8 个，内嵌图片 9 张；贴图通道：BaseColor 3、MetallicRoughness 3、Normal 3、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.984, 0.995]）；法线：有；切线：有
- LOD 节点：SM_ifv_bradley_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=3.47 y=4.1 z=6.68（glTF Y-up，单位米）

### `vehicles/laser_aa.glb`

- 三角面 / 顶点：14,848 / 21,715；图元 13，节点 1
- 材质 13 个，内嵌图片 18 张；贴图通道：BaseColor 6、MetallicRoughness 6、Normal 6、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.985, 0.995]）；法线：有；切线：有
- LOD 节点：SM_laser_aa_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=3.0 y=3.59 z=7.57（glTF Y-up，单位米）

### `vehicles/mbt_leopard.glb`

- 三角面 / 顶点：19,016 / 27,149；图元 8，节点 1
- 材质 8 个，内嵌图片 9 张；贴图通道：BaseColor 3、MetallicRoughness 3、Normal 3、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_mbt_leopard_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=3.81 y=4.25 z=10.11（glTF Y-up，单位米）

### `vehicles/mlrs_himars.glb`

- 三角面 / 顶点：23,619 / 36,540；图元 3，节点 1
- 材质 3 个，内嵌图片 9 张；贴图通道：BaseColor 3、MetallicRoughness 3、Normal 3、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.0, 0.0, 1.0, 0.998]）；法线：有；切线：有
- LOD 节点：SM_Vehicle_MLRS_HIMARS_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=2.57 y=2.48 z=7.0（glTF Y-up，单位米）

### `vehicles/spaag_gepard.glb`

- 三角面 / 顶点：17,544 / 24,566；图元 9，节点 1
- 材质 9 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_spaag_gepard_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=3.68 y=3.9 z=7.29（glTF Y-up，单位米）

### `vehicles/spaag_pantsir.glb`

- 三角面 / 顶点：31,723 / 67,854；图元 4，节点 1
- 材质 4 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.001, 0.003, 0.999, 0.999]）；法线：有；切线：有
- LOD 节点：SM_Vehicle_SPAAG_Pantsir_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=2.43 y=4.2 z=8（glTF Y-up，单位米）

### `vehicles/supply_truck.glb`

- 三角面 / 顶点：10,440 / 16,352；图元 10，节点 1
- 材质 10 个，内嵌图片 15 张；贴图通道：BaseColor 5、MetallicRoughness 5、Normal 5、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_supply_truck_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=2.95 y=4.09 z=7.32（glTF Y-up，单位米）

### `vehicles/t64.glb`

- 三角面 / 顶点：41,648 / 45,108；图元 5，节点 7
- 材质 5 个，内嵌图片 5 张；贴图通道：BaseColor 5、MetallicRoughness 0、Normal 0、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.001, -0.998, 20.806, -0.003]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=3.29 y=1.76 z=8.13（glTF Y-up，单位米）

### `vehicles/utility_heli.glb`

- 三角面 / 顶点：5,400 / 8,668；图元 6，节点 1
- 材质 6 个，内嵌图片 6 张；贴图通道：BaseColor 2、MetallicRoughness 2、Normal 2、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_utility_heli_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=13.9 y=4.92 z=15.36（glTF Y-up，单位米）

### `weapons/atgm_launcher.glb`

- 三角面 / 顶点：2,900 / 4,196；图元 7，节点 1
- 材质 7 个，内嵌图片 15 张；贴图通道：BaseColor 5、MetallicRoughness 5、Normal 5、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.006, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_Weapon_ATGM_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=0.21 y=0.64 z=1.54（glTF Y-up，单位米）

### `weapons/grenade.glb`

- 三角面 / 顶点：1,466 / 1,601；图元 5，节点 1
- 材质 5 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.991, 0.997]）；法线：有；切线：有
- LOD 节点：SM_Weapon_Grenade_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=0.09 y=0.17 z=0.11（glTF Y-up，单位米）

### `weapons/mg.glb`

- 三角面 / 顶点：3,064 / 5,010；图元 5，节点 1
- 材质 5 个，内嵌图片 6 张；贴图通道：BaseColor 2、MetallicRoughness 2、Normal 2、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.006, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_Weapon_MG_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=0.61 y=0.43 z=1.77（glTF Y-up，单位米）

### `weapons/mortar.glb`

- 三角面 / 顶点：3,848 / 5,622；图元 6，节点 1
- 材质 6 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.005, 0.005, 0.995, 0.995]）；法线：有；切线：有
- LOD 节点：SM_Weapon_Mortar_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=1.21 y=1.44 z=0.9（glTF Y-up，单位米）

### `weapons/pistol.glb`

- 三角面 / 顶点：120 / 228；图元 3，节点 1
- 材质 3 个，内嵌图片 9 张；贴图通道：BaseColor 3、MetallicRoughness 3、Normal 3、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [-0.0, 0.0, 1.0, 1.0]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.22 y=0.19 z=0.03（glTF Y-up，单位米）

### `weapons/rifle.glb`

- 三角面 / 顶点：252 / 456；图元 4，节点 1
- 材质 4 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.0, 0.0, 1.0, 1.0]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=0.72 y=0.27 z=0.06（glTF Y-up，单位米）

### `weapons/rpg.glb`

- 三角面 / 顶点：2,828 / 3,847；图元 6，节点 1
- 材质 6 个，内嵌图片 15 张；贴图通道：BaseColor 5、MetallicRoughness 5、Normal 5、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.004, 0.004, 0.991, 0.996]）；法线：有；切线：有
- LOD 节点：SM_Weapon_RPG_LOD0；碰撞节点：无
- 原始包围盒尺寸（未计节点缩放）：x=0.14 y=0.27 z=1.78（glTF Y-up，单位米）

### `weapons/sniper.glb`

- 三角面 / 顶点：388 / 672；图元 4，节点 1
- 材质 4 个，内嵌图片 12 张；贴图通道：BaseColor 4、MetallicRoughness 4、Normal 4、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [-0.0, 0.0, 1.0, 1.0]）；法线：有；切线：无
- 原始包围盒尺寸（未计节点缩放）：x=1.01 y=0.25 z=0.08（glTF Y-up，单位米）

### `worker.glb`

- 三角面 / 顶点：43,534 / 30,619；图元 18，节点 70
- 材质 18 个，内嵌图片 30 张；贴图通道：BaseColor 18、MetallicRoughness 9、Normal 11、Occlusion 0、Emissive 0
- UV：有（TEXCOORD_0 范围 [0.003, 0.003, 0.998, 0.998]）；法线：有；切线：无
- 骨骼：1 个 skin / 53 关节；JOINTS_0=True，WEIGHTS_0=True
- 动画 12 段：aim, crouch_idle, crouch_walk, die, hit, idle, interact, reload, run, shoot, sprint, walk
- 原始包围盒尺寸（未计节点缩放）：x=1.0 y=1.71 z=0.6（glTF Y-up，单位米）

