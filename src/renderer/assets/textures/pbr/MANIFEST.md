# PBR 贴图来源清单（CC0 公共领域）

全部贴图来自 [Poly Haven](https://polyhaven.com/)，官方 API `https://api.polyhaven.com/files/<id>`，
分辨率为 1k JPG，许可证 [CC0 1.0](https://polyhaven.com/license)（可任意商用，无需署名）。

下载日期：2026-12-13。下载脚本：`tools/download_textures.ps1`（28 文件并发下载）。

| 资源 ID | 用途 | 通道 |
|---|---|---|
| `dirt` | 地表泥土（地形默认） | diffuse / nor_gl / rough / ao |
| `gravel` | 碎石地面 | 同上 |
| `brown_mud_02` | 泥泞地面（壕沟） | 同上 |
| `rock_face` | 岩石/山地 | 同上 |
| `brick_wall_10` | 砖墙/建筑 | 同上 |
| `blue_metal_plate` | 金属板材（车辆/道具） | 同上 |
| `wood_table` | 木材（木箱/工事） | 同上 |

每通道 4 张：`*_diffuse.jpg`（albedo）、`*_nor_gl.jpg`（OpenGL 法线）、`*_rough.jpg`（粗糙度）、`*_ao.jpg`（环境遮蔽）。

代码中 `PbrMaterials.ts` 的 `PbrKind` 映射到上述资源 ID；缺失时回退程序化顶点色。
