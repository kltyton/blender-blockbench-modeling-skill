---
name: blender-blockbench-modeling
description: >-
  Design, model, retopologize, UV-unwrap, texture, and audit production-ready 3D assets in
  Blender and Blockbench (Minecraft Java Block/Item, Bedrock geo.json, GeckoLib/AzureLib,
  low-poly/stylized/hard-surface/character GLB & FBX). Use whenever creating, refining,
  script-generating, or reviewing 3D models to prevent blocky graybox output, curved-surface
  shading artifacts, bad deformation topology, unapplied scale, UV stretching, Z-fighting,
  mixels (inconsistent pixel density), and Java/Bedrock format rotation/UV failures.
---

# Blender & Blockbench Production Modeling Skill

本技能融合本机与开源既有建模 Skill 的工程验收框架（`blender-modeling-workflow`、`blender-asset-validation`、`blender-character-workflow`、`blender-iterative-refinement`、`blockbench-mcp`），并深度蒸馏全网顶尖建模创作者方法论——**Blender Bros / Josh Gambrell**（硬表面与修改器栈）、**Grant Abbitt**（风格化与低模游戏资产）、**Dikko & Joey Carlino**（可动画角色拓扑）、**Blender Guru**（比例、倒角受光与 PBR 质感）、**ArtsByKev & Ewan Howell & Jappa / Minecraft Style Guide**（Blockbench 体素克制、零 Mixel 像素密度、UV 防穿模与像素色相偏移）——解决 AI 建模常见的“灰盒拼装感、曲面黑斑拉丝、关节弯折塌陷、UV 拉伸、像素粗细不一、Z-fighting 闪烁与导出报错”。

> **核心信条**：建模质量由**剪影与大中小形体比例**决定上限，由**干净拓扑、正确法线、一致像素密度（Texel Density）与动画友好的关节/Pivot 布局**守住底线。**绝不用贴图或灯光掩盖烂形体，也绝不把白模灰盒当作终稿交付。**

---

## 0. 开工前置契约（必先明确 4 项约束）

在放置第一个几何体之前，明确以下 4 项硬边界：

1. **目标平台与格式限制**：
   - **Blender 渲染 / 通用引擎（GLB / FBX）**：`Z-up`，真实物理尺度（1 BU = 1 m），需明确是 `Sub-D 细分流`、`硬表面 Boolean+Bevel+Weighted Normal 流` 还是 `显式低模游戏资产`。
   - **Blockbench — Java Block/Item**：单方块 `16×16×16` 网格（允许坐标范围 `-16 ~ 32`），元素**仅允许单轴旋转**（标准原版限制为 `0° / ±22.5° / ±45°`），支持 Per-Face UV 与 90° UV 旋转。
   - **Blockbench — Bedrock / GeckoLib / AzureLib（`.geo.json`）**：`Y-up`，支持骨骼组自由三轴旋转（`ZYX` 欧拉序），常用 Box UV 或 Per-Face UV（注意 Per-Face UV 无原生 90° 旋转限制）。
2. **完成度目标**：默认按**成品级（Finished Quality）**交付（干净轮廓、合理倒角/受光边、可信连接结构、完整 UV 与区分材质），除非用户明确要求 `Blockout / Graybox / PS1 风格 / 严格体素低模`。
3. **是否需要动画绑定**：
   - 静态硬表面允许在**纯平面**上合理保留 N-gon 并配合 `Weighted Normal`；
   - **凡需蒙皮变形的曲面/角色关节必须纯四边面（Quad-dominant）**并按解剖环线布线；Blockbench 动画模型必须在建模末期、K 帧前彻底锁死关节 Pivot 与骨骼父子树。
4. **像素/贴图密度基准**：Blender 确定统一 `Texel Density`（如 `10.24 px/cm`）；Minecraft / Blockbench 严格锁定统一基准（默认 **`16 px / 方块`** 或全资产统一 `32 px / 方块`），**严禁混用不同像素尺寸（Zero Mixels）**。

---

## 1. 不可妥协的 10 条建模与拓扑工程红线

| 编号 | 红线规则 | 违背后果 | 详细依据 |
| --- | --- | --- | --- |
| **M01** | **先大形与剪影（大中小体块 70/20/10），后次级结构，最后微细节** | 比例失调、局部堆砌碎块、灰盒拼装感 | [01-形体与剪影](references/01-form-silhouette-and-proportion.md) |
| **M02** | **任何可见功能件必须有合理物理连接（支架/铰链/插槽/包边），禁止浮空或无理由穿插** | 部件像悬浮贴片、近看穿帮 | [01-形体与剪影](references/01-form-silhouette-and-proportion.md) |
| **M03** | **Blender 修改器、倒角、UV 展开前必须 `Ctrl+A` 应用缩放（Scale = 1.0），且无负缩放** | 倒角宽窄歪斜、UV 必然拉伸、法线反转 | [02-Blender 硬表面](references/02-blender-hard-surface-topology.md) |
| **M04** | **Blender 硬表面修改器栈严守次序：`Mirror/Weld → Boolean → Bevel(Clamp Overlap) → Weighted Normal(Keep Sharp)`** | 倒角不生效或炸裂、布尔切口大片黑斑拉丝 | [02-Blender 硬表面](references/02-blender-hard-surface-topology.md) |
| **M05** | **曲面、细分面与可变形关节严禁出现 N-gon 或 5 极点落在倒角/高光曲面上** | 平滑着色产生放射状黑斑、捏皱、弯折塌陷 | [02-硬表面](references/02-blender-hard-surface-topology.md) · [03-角色拓扑](references/03-blender-character-deformation.md) |
| **M06** | **角色面部必做眼/口同心环与法令纹环，肩部做马鞍环，肘膝内折侧加密 ≥3 环并尽早绑骨弯折实测** | 微笑拉扯撕裂、抬臂腋下塌陷、屈膝穿模 | [03-角色拓扑](references/03-blender-character-deformation.md) |
| **M07** | **UV 切缝藏于背面/结构折缝，必挂棋盘格验无拉伸且全模型 Texel Density 一致** | 贴图拉长糊烂、相邻部件清晰度割裂 | [04-UV 与材质](references/04-blender-uv-texel-and-materials.md) |
| **M08** | **Blockbench 严禁 Mixel（混用像素密度）与随意小数像素坐标；能用贴图表现的细节不用几十个碎方块硬堆** | 一眼廉价非原版、半像素模糊与面数爆炸 | [05-Blockbench 建模](references/05-blockbench-modeling-and-pixel-uv.md) |
| **M09** | **严禁双面零间距共面（Z-fighting）；Blockbench 叠层衣物/护甲必用 `Inflate 0.05–0.1` 或微小外偏** | 游戏内表面剧烈闪烁穿帮 | [05-Blockbench 建模](references/05-blockbench-modeling-and-pixel-uv.md) |
| **M10** | **像素贴图必用色相偏移（Hue Shifting）+ 顶亮底暗光影逻辑；严禁纯黑/纯白脏阴影、枕头阴影与条带化** | 灰脏塑料感、缺乏体素立体层次 | [05-Blockbench 建模](references/05-blockbench-modeling-and-pixel-uv.md) |

---

## 2. 六阶段生产闭环（Blender / Blockbench 通用）

1. **阶段 1 · 契约与多视角参考**：确定格式硬限制、尺度、风格与正/侧/背参考图（绝不凭单张遮挡照脑补四足/背面结构）。
2. **阶段 2 · 灰盒大形与比例（Graybox）**：只搭主轮廓体块、空间间隙与关节 Pivot 位置；从正、侧、背、顶、透视 5 视图核对比例与剪影，未过绝不雕细节。
3. **阶段 3 · 一级与二级结构（Primary & Secondary Forms）**：替换占位体为真实构造（支撑件、接缝、开孔、护甲分层、体素凹凸层次），确保纯剪影一眼可辨。
4. **阶段 4 · 拓扑清理、倒角与法线（Topology & Shading）**：
   - Blender：`Ctrl+A` 归零缩放 → `M` 按距离合并重顶点 → `Shift+N` 统一法线朝外 → 清理曲面 N-gon 与错位极点 → 合理倒角受光边与 `Weighted Normal`；角色在此阶段即做简易绑骨弯折测试。
   - Blockbench：核对 Java 22.5° 单轴或 Bedrock 限制 → 检查所有叠加层 `Inflate` 防 Z-fighting → 删内部不可见废面 → 锁定动画级骨骼树与关节 Pivot。
5. **阶段 5 · UV、像素密度与材质/贴图**：
   - Blender：藏缝展开 → 棋盘格验正方形无拉伸 → 统一 Texel Density → 搭 PBR 材质（清晰区分金属度/粗糙度/微瑕疵，忌纯灰与无变化死色）。
   - Blockbench：按需选 Box UV 或 Per-Face UV → 锁 1:1 像素正方形与统一像素密度（留岛间距防渗色）→ 依 Jappa 色相偏移与手绘 AO 绘贴图。
6. **阶段 6 · 静态脚本审计、导出与全新重导验收**：
   - 运行本 Skill 自带的静态审计脚本；
   - 导出目标格式（GLB / FBX / `.geo.json` / Java `.json`），在干净进程中**全新重新导入**并核对尺寸、命名、材质、UV、朝向与多视角视觉证据。

---

## 3. 按需加载参考手册索引（Progressive Disclosure）

| 任务需求 | 必读参考手册 |
| --- | --- |
| 轮廓比例、大中小体块节奏、真实构造与风格化低模克制原则 | [01-form-silhouette-and-proportion.md](references/01-form-silhouette-and-proportion.md) |
| Blender 硬表面修改器栈、Boolean+Bevel+Weighted Normal、N-gon/极点/卡线与法线清理 | [02-blender-hard-surface-topology.md](references/02-blender-hard-surface-topology.md) |
| Blender 角色动画拓扑（眼口法令纹环、肩马鞍环、肘膝三环、钻石减线、弯折实测） | [03-blender-character-deformation.md](references/03-blender-character-deformation.md) |
| Blender UV 切缝、棋盘格拉伸检查、Texel Density 统一与 PBR 材质区分 | [04-blender-uv-texel-and-materials.md](references/04-blender-uv-texel-and-materials.md) |
| Blockbench 建模规范：Java 22.5° vs Bedrock、Box/Per-Face UV、禁 Mixel、Inflate 防闪烁、Jappa 色相偏移与原版风格 | [05-blockbench-modeling-and-pixel-uv.md](references/05-blockbench-modeling-and-pixel-uv.md) |
| 按症状排查着色黑斑、倒角炸裂、UV 拉伸、Mixel、Z-fighting、穿模与导出报错 | [06-modeling-pitfalls-and-diagnosis.md](references/06-modeling-pitfalls-and-diagnosis.md) |
| 既有建模 Skill 对标差距分析与国际/国内建模博主来源映射 | [07-modeling-source-catalog.md](references/07-modeling-source-catalog.md) |
| Sub-D 拓扑重导（3-to-1 / 4-to-2 / 5-to-3）、曲面开孔与 Shrinkwrap 曲率保真、Bevel Miter 进阶 | [08-subd-topology-and-redirection.md](references/08-subd-topology-and-redirection.md) |
| 风格化高模到低模烘焙（Cage / 硬边拆 UV / 通道方向）与五层手绘 PBR 材质公式 | [09-stylized-baking-and-handpainted.md](references/09-stylized-baking-and-handpainted.md) |
| Blockbench 自由网格（Freeform Mesh）、PS1/Hytale 风格规范与必装插件生态（CEM / Baked AO / Plaster / ParticleCue） | [10-blockbench-freeform-and-plugins.md](references/10-blockbench-freeform-and-plugins.md) |

### 可执行与可复用模板示例（`examples/`）

- [blender_hardsurface_starter.py](examples/blender_hardsurface_starter.py)：Blender 3.x/4.x/5.x 非破坏硬表面脚本模板（规范修改器栈 + 归零缩放 + Smart UV + PBR 分材，0 审计报错）。
- [blockbench_character_template.geo.json](examples/blockbench_character_template.geo.json)：动画与粒子就绪的 Bedrock 角色模型模板（`root/waist/upper_body` 与双腿独立防滑步 + `inflate` 叠层防闪烁 + VFX `locators`）。

---

## 4. 自动化建模与拓扑审计脚本（交付前必跑）

- **Blockbench 模型审计（`.bbmodel` / Bedrock `.geo.json` / Java Block-Item `.json`）**：
  ```powershell
  python scripts/audit_blockbench_model.py <path-to-model> --format auto
  ```
  自动检测：Java Block/Item 违规非 `±22.5°/±45°` 或多轴旋转、超出 Java `[-16, 32]` 坐标边界、精确共面零间距 Z-fighting 风险、UV 像素密度严重不一致（Mixel / 贴图拉伸）、零尺寸/负尺寸方块、默认未命名元素过多与重复骨骼名。

- **AI-3D 成品打磨工具（Taubin 保体积光顺 + 4K BVH 光追参考图投射 + PVC 粗糙度校准）**：
  ```powershell
  blender --background --python scripts/polish_3d_figure.py -- --glb <in.glb> --front <front_ultra_hd.png> --out-tex <out_4k.png> [--out-glb <out_polished.glb>] [--size 4096] [--taubin-iters 5]
  ```
  当复杂有机/二次元角色先经云端多视图/高分 3D 模型（如 Colab Ultra 20x `Hunyuan3D-2.1` 3.3B DiT `octree=512` + `768` PBR + RealESRGAN 4×）生成底模后，必跑本工具消除神经网格微凹凸、油腻粗糙度斑块与微距发糊，并对粘连手指进行无缝 5 指重塑与独立腕骨刚性绑骨。
  - **三档资产分层路线**：① 手办级高模（`~80k–120k` 面 + 4K 投射贴图 + 精修 5 指）；② **KBR 基岩版游戏低模 `poly_mesh`**（`~3k–6k` 三角面、统一 1024 贴图、按骨骼拆 `poly_mesh`、`normalized_uvs: true`、X 镜像右手绕序、过滤退化面 `|ab×ac|>1e-6`、附 `kltyton_bedrock_runtime` 元数据）；③ **Blockbench MC 体素模型**（统一 `1.0` 或 `2.0 px/unit` Per-Face UV，零 Mixel、零 Z-fighting）。

- **Blender 网格与修改器栈无头审计（`.blend`）**：
  ```powershell
  blender --background <path-to-scene.blend> --python scripts/audit_blender_mesh.py -- [--deforming] [--json]
  ```
  自动检测：未应用非 `1.0` 缩放（`UNAPPLIED_SCALE`）、负缩放法线翻转风险（`NEGATIVE_SCALE`）、零面积退化面、重叠未合并顶点（`DOUBLE_VERTICES`）、缺失 UV 通道、曲面/高占比 N-gon、非流形边、硬表面修改器栈倒序（如 Bevel 在 Boolean 之前、Weighted Normal 在 Bevel 之前、Bevel 未勾 `Clamp Overlap`）、以及 `Cube.001` 式默认垃圾命名。

---

## 5. 最终交付验收门禁

1. **多视角与距离验真**：在正、侧、背、顶、透视 5 视图及目标游戏观察距离下审阅，剪影清晰、无灰盒残余、无浮空部件、无穿模。
2. **脚本静态审计通过**：对应审计脚本 0 `ERROR`，所有 `WARN` 经人工结合资产语义复核确认。
3. **跨流程衔接就绪**：若资产将进入动画阶段，须保证 Pivot/骨骼命名/关节重叠包边或四边面环线完全满足 `blender-blockbench-animation` Skill 前置条件。
4. **全新重导验证**：导出后在独立干净进程重新导入交付文件，确认几何、UV、贴图路径、缩放与朝向 100% 一致。
