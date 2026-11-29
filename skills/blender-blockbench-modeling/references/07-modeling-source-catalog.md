# 既有建模 Skill 对标分析与资料来源索引

> 本手册记录本 Skill 在构建前对国内外既有 Blender / Blockbench 建模 Skill 的对标审计结果，以及所蒸馏的权威创作者与官方规范来源。

---

## 1. 市面上既有建模 Skill 对标与补缺矩阵

| 既有 Skill / 仓库 | 核心长处（已吸收保留） | 核心短板（本 Skill 重点补齐） |
| --- | --- | --- |
| **`blender-modeling-workflow`**（本机 / `ifBars/blender-agent-studio`） | 清晰的 7 阶段成品质量契约（拒绝灰盒交付）、程序化脚本无状态可复现规范、多视角与新鲜 GLB 重导验证 | 偏重脚本工程流程，缺乏具体**硬表面修改器栈次序、平面 vs 曲面 N-gon 边界、极点与卡线排障**，且无 Blockbench 覆盖 |
| **`blender-asset-validation`**（本机 / `ifBars/blender-agent-studio`） | 完备的几何/材质/层级指标分类与门禁分级（`gate / defect / warning`） | 侧重事后检测，未覆盖硬表面修改器倒序检测与 Blockbench 模型格式专项审计 |
| **`blender-character-workflow`**（本机 / `ifBars/blender-agent-studio`） | 角色多视角比例对照、极限姿态变形验收、连续掌指与鞋履构造、服装表面贴合检查 | 偏重验证协议，未系统拆解面向变形的**面部眼/口/法令纹环、肩马鞍环、肘膝三环与钻石减线**布线规则 |
| **`blender-iterative-refinement`**（本机 / `ifBars/blender-agent-studio`） | “先评审再修改”分离原则、单家族打透再复用、保留基线防退化 | 仅负责迭代流程治理，不提供具体拓扑与像素贴图技法 |
| **`arjun988/blender-skills` & `EL4CTEO/blender-skills`**（GitHub 开源） | 非破坏修改器栈与重拓扑/UV 分模块组织思路 | 偏零散文档提示，缺乏统一的 Blender+Blockbench 跨平台建模规范与零依赖自动化检查脚本 |
| **`jasonjgardner/blockbench-mcp-plugin`**（GitHub 开源） | Blockbench MCP 工具调用规范与基础低模/立方体操作引导 | 缺乏 **Jappa 原版像素画美学（色相偏移/禁枕头阴影/禁条带化）、防 Mixel 量化标准、Java 22.5° vs Bedrock UV 限制与动画防滑步骨树规范** |

---

## 2. 权威建模博主与官方文档来源映射

### Blender 建模方向
- **Josh Gambrell & Ponte Ryuurui（Blender Bros）**：硬表面非破坏修改器栈顺序（`Mirror/Weld → Boolean → Bevel(Clamp Overlap) → Weighted Normal(Keep Sharp)`）、平面 N-gon 合法性与曲面 N-gon 禁令、Shrinkwrap 曲面投射、重顶点清理与 Texel Density 统一 → [02](02-blender-hard-surface-topology.md) · [04](04-blender-uv-texel-and-materials.md) · [08](08-subd-topology-and-redirection.md)
- **Arrimus 3D / Topology Guides / Elementza**：Sub-D 四边面步降重导（`3-to-1` / `4-to-2` / `5-to-3`）、圆柱相交护环、极点退离倒角边与 `Miter Outer = Arc` 倒角收口 → [08](08-subd-topology-and-redirection.md)
- **Stylized Station / Polygon Runway / 3dEx**：高低模 Cage 烘焙（Sharp 边绑定 UV 切缝、OpenGL vs DirectX 法线绿通道）、风格化五层 PBR 材质叠加公式（世界渐变/AO色偏/Curvature提亮/笔触Roughness/焦点色）与 Color Palette Atlas 极速低模流 → [09](09-stylized-baking-and-handpainted.md)
- **Grant Abbitt**：风格化与低模游戏资产建模、剪影优先大形起稿、四边面极点控制与分段数按观察距离克制 → [01](01-form-silhouette-and-proportion.md) · [02](02-blender-hard-surface-topology.md) · [08](08-subd-topology-and-redirection.md)
- **Dikko（*Modelling for Animation*）& Joey Carlino**：可动画角色拓扑标准——面部眼周/口周/法令纹同心环、肩部马鞍环与 A-Pose 建模、肘膝三环非对称间距与菱形折叠、3-to-1 四边面减线、早期简绑弯折实测 → [03](03-blender-character-deformation.md)
- **Blender Guru（Andrew Price）**：真实物理尺度（1 BU = 1 m）、边缘微倒角捕光、PBR 反照率能量守恒与粗糙度微瑕疵、棋盘格 UV 拉伸检查 → [01](01-form-silhouette-and-proportion.md) · [04](04-blender-uv-texel-and-materials.md) · [09](09-stylized-baking-and-handpainted.md)
- **VV_Purple（Bilibili《Blender二期CG公益课》P7–P8 / P16）**：高密铠甲代理合并传权（`Data Transfer`）、单层纯四边面代理布料红线（`Surface Deform`）、骨骼前 `Ctrl+A` 归零变换 → [02](02-blender-hard-surface-topology.md) · [03](03-blender-character-deformation.md)

### Blockbench & Minecraft 建模方向
- **ArtsByKev**：Blockbench 低模剪影与大中小体块层次、零 Mixel 像素密度统一、手绘环境光遮蔽（AO）、Freeform Mesh 低模与游戏就绪资产规划 → [01](01-form-silhouette-and-proportion.md) · [05](05-blockbench-modeling-and-pixel-uv.md) · [10](10-blockbench-freeform-and-plugins.md)
- **Ewan Howell**：CEM Template Loader 原版实体模板与禁改原版根骨 Pivot 铁律、清洁大纲层级、Java 与 Bedrock 格式边界处理 → [05](05-blockbench-modeling-and-pixel-uv.md) · [10](10-blockbench-freeform-and-plugins.md)
- **Jasper Boerstra（Jappa）& Official Minecraft Style Guide**：现代原版 Minecraft 16px/格美术标准、色相偏移（Hue Shifting）、反枕头阴影、反条带化、造型克制（纹理承担表面细节） → [05](05-blockbench-modeling-and-pixel-uv.md)
- **酒石酸菌等 B 站 Blockbench 教程生态、Hytale/PS1 低模流 & Blockbench 插件生态（GeckoLib / Baked AO / Plaster / Animated Java / ParticleCue Studio）**：网格捕捉防小数像素偏移、`Inflate 0.05–0.1` 根治 Z-fighting、Java 单轴 `±22.5°/±45°` 与 `[-16, 32]` 边界、Bedrock `ZYX` 与 Per-Face UV 无 90° 旋转限制、Alpha Cutout 防渲染排序穿帮 → [05](05-blockbench-modeling-and-pixel-uv.md) · [06](06-modeling-pitfalls-and-diagnosis.md) · [10](10-blockbench-freeform-and-plugins.md)
