# 占位资源目录

本目录预留给美术/音频资源（`models/`、`textures/`、`sounds/`、`fonts/`）。
项目当前**不依赖任何外部资源**即可完整运行：

- 模型缺失时由 `InstancedUnitRenderer.ts` 用程序化几何体（胶囊/立方体/圆柱/八面体）替代。
- 地形贴图由 `TerrainRenderer.ts` 用程序化顶点色生成。
- 音效由 `SoundBank.ts` 用 Web Audio 程序化合成 AudioBuffer。

如需替换，把对应文件放进子目录并在加载器中接入即可，不影响现有玩法闭环。
