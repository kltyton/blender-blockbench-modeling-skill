# 风格化高模烘焙与手绘 PBR 贴图管线（Stylized Baking & Hand-Painted Workflows）

> 本手册蒸馏 **Stylized Station**、**Polygon Runway**、**3dEx** 与 **Blender Guru** 的风格化游戏资产管线，打通从高模雕刻/倒角到低模烘焙（Normal / AO / Curvature / Gradient）与清晰分层材质的实战规范。

---

## 1. 高低模烘焙 6 条硬核纪律（High-to-Low Baking）

将高模倒角、凿痕、软硬边缘完美转移到低模时，90% 的“黑边/投影鬼影/锯齿”都来自以下 6 个细节：

| 检查项 | 正确规范 | 违背后果 |
| --- | --- | --- |
| **1. 平滑组与 UV 接缝强绑定** | **凡标记 `Mark Sharp`（硬边）的折角，必须同步标记 `Mark Seam` 并拆开 UV 岛**；全平滑低模则依赖法线贴图补偿曲率 | 硬边不拆 UV 会在折角处烘出明显黑线/亮缝（Normal Seam Artifact） |
| **2. UV 边距（Padding / Margin）** | 2048 贴图岛间距 ≥ `16 px`（1024 ≥ `8 px`，512 ≥ `4 px`），烘焙 `Margin` 设为 `16 px` | 远距离 Mipmap 降采样时底色渗入边缘，模型接缝发黑或漏白 |
| **3. Cage（笼罩）与射线距离** | 使用低模复制外推（`Alt+S`）形成的独立 `Cage` 包裹整个高模；或对复杂重叠部件拆分成同名配对（`partA_high` / `partA_low`）分批烘焙 | 射线距离过大导致相邻部件（如剑柄与护手）互相投影出黑色鬼影 |
| **4. 色彩空间分离** | **Normal / Roughness / Metallic / AO / Curvature 贴图一律 `Non-Color`（线性空间）**；仅 `Base Color` 使用 `sRGB` | 法线贴图误设为 sRGB 会导致全模型光照方向扭曲发灰 |
| **5. 法线绿通道方向（OpenGL vs DirectX）** | Blender / Unity / glTF / Godot 用 **OpenGL（`+Y` 朝上）**；Unreal Engine / 3ds Max 默认 **DirectX（`-Y` 朝下）**，跨引擎必须确认或翻转 G 通道 | 凹凸完全反转，凹槽变凸起、倒角受光上下颠倒 |
| **6. 低模与高模剪影对齐** | 低模核心轮廓必须紧贴高模大形（特别是圆柱边缘与尖角），绝不能把方形低模硬套圆形高模 | 剪影锯齿严重，侧面观察法线贴图瞬间露馅 |

---

## 2. 风格化材质五层叠加公式（Stylized Station / 3dEx 范式）

摆脱“纯色塑料感”和“脏乱写实噪点”的核心，是按视觉主次叠出 **5 层受控色彩变化**：

1. **Layer 1 · 主色与大方向明度渐变（Base + Top-Down Gradient）**：
   - 利用烘焙的 **Position / World Z Gradient**，让物件/角色自然呈现**上亮下暗**（通常底部压暗 15%–25% 并略偏冷/偏紫，引导视线聚焦上半身/头部/武器刃口）。
2. **Layer 2 · 结构缝隙压暗（Baked AO + Hue Shift）**：
   - 将 **Ambient Occlusion** 乘入底色，但**绝不乘纯黑**！用深饱和冷色或暗暖色（如深靛蓝、深棕红、深紫）叠加在凹槽、腋下、领口、螺栓底部，立刻建立立体体积感。
3. **Layer 3 · 边缘磨损与受光提亮（Curvature / Pointiness Edge Highlight）**：
   - 在 Cycles 中可用 `Bevel` 节点与原 `Normal` 点积或 `Geometry -> Pointiness`（高密网格）提取凸边，给所有受光硬边加一条克制的亮色/微去饱和高光线（风格化辨识度的灵魂）。
4. **Layer 4 · 大笔触色彩微扰动（Painterly Color & Roughness Variation）**：
   - 用低频手绘笔触或大尺度程序化噪波（非高频电视雪花噪点！）给同材质面制造 `±5%` 的色相/明度起伏，并在 `Roughness` 上做出 **边缘更光滑（`0.25–0.35`）、凹槽更粗糙（`0.65–0.85`）** 的反光对比。
5. **Layer 5 · 焦点色彩与发光点缀（Focal Point Accent）**：
   - 遵循 **60% 主色 / 30% 辅色 / 10% 高对比点缀色** 法则；发光部件（`Emission`）只放在关键视觉焦点，并用暗色包边衬托。

---

## 3. 风格化低模 & 色板工作流（Polygon Runway / Imphenzia 范式）

对于无需复杂手绘 UV 的轻量风格化游戏资产、场景道具与独立游戏模型：

- **Color Palette Atlas（色板贴图流）**：
  - 全场景共享一张 `64×64` 或 `256×256` 渐变色板贴图，每个纯色/渐变块将对应面的 UV 缩放至一个小块内（渐变块可保留纵向 UV 长度做出无需手绘的自然渐变！），Draw Call 骤降且色彩天然统一。
- **Flat Shading vs Smooth Shading 边界**：
  - 刻意低模晶格风（Low-Poly Faceted）可保持全平直着色，但需精准控制三角面折线朝向使受光面节奏美观；
  - 风格化平滑低模则用 `Shade Smooth` + `Weighted Normal` 或法线传递，配合至少 `2` 段倒角保持轮廓圆润。
- **Roughness 速查基准（风格化非写实）**：
  - 风格化布料/皮革：`0.68–0.85`（带轻微 Sheen）
  - 风格化哑光漆/皮肤/橡胶：`0.45–0.65`（严禁 `0.1` 惨白高光塑料皮）
  - 风格化木头/石材：`0.55–0.78`（棱边略降至 `0.40`）
  - 风格化金属（`Metallic = 0.85–1.0`）：`0.22–0.38`（底色明度不要低于 `0.35`，否则非 HDR 环境下发黑如炭）
