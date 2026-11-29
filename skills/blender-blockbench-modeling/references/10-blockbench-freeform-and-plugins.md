# Blockbench 自由网格、多风格体素与插件生态进阶（Freeform, Hytale/PS1 & Plugins）

> 本手册补齐 Blockbench 在传统 Minecraft 方块之外的高阶建模范式——包括 **Generic Model（Freeform Mesh 自由网格）**、**Hytale / 高清体素分层策略**、**PS1 / Retro 低模美学**，以及生产环境高频必装插件的实操规范与避坑要点。

---

## 1. 格式选型与能力边界速查

| Blockbench 格式 | 支持自由网格 (Mesh) | 旋转限制 | UV 模式 | 适用引擎 / 目标 |
| --- | --- | --- | --- | --- |
| **Java Block/Item** | 否（仅 Cuboid） | 元素单轴 `0° / ±22.5° / ±45°`；坐标 `[-16, 32]` | Per-Face UV（支持 90° 旋转） | Minecraft Java 原版方块/物品/数据包 |
| **Bedrock Entity (`.geo.json`)** | 否（仅 Cuboid，配 Locator） | 骨骼组自由三轴 `ZYX`（元素也可自由旋转但建议绑组） | Box UV 或 Per-Face UV（无原生 90° UV 旋转） | 基岩版、GeckoLib、AzureLib、YSM、ParticleCue |
| **OptiFine JEM / CEM** | 否（仅 Cuboid） | 继承原版实体骨骼层级，**严禁移动原版根骨 Pivot** | Box UV 为主 | OptiFine / EMF / ETF 实体替换 |
| **Generic Model（自由模型）** | **支持（Cuboid + Mesh 混用）** | 完全自由三轴 + 骨骼层级 | 自由多边形 UV + 像素网格吸附 | Unity、Unreal、Godot、glTF/GLB、FBX、PS1/低模独立游戏 |

---

## 2. Freeform Mesh（自由网格）与 PS1 / Retro 低模规范

在 Blockbench `Generic Model` 中使用自由网格（顶点/边/面挤出、环切、焊接、倒角）时：

1. **先搭低密基本体，绝不贪多段数**：
   - 风格化/Retro 圆柱控制在 `6 / 8 / 12` 边，球体优先用 `Icosphere` 或低段数八面体倒角；保证每根边都对剪影有贡献。
2. **四边面优先与折角三角流向**：
   - 导出 GLB/FBX 时引擎会自动三角化；对于非共面的弯曲四边面（特别是膝盖、裙摆、斗篷折角），手动用切边锁定对角线方向，防止引擎自动拆成凹陷折痕。
3. **PS1 / 复古像素贴图铁律**：
   - 贴图尺寸严格用 `2 的幂`（`64×64`、`128×128`、`256×256`），引擎采样模式设 **`Nearest / Point`（最近邻过滤，关闭双线性模糊）**，关闭或限制 Mipmap 防远景糊成一团。
   - 使用受限色板（16~32 色）+ 手绘顶部受光与底部深色阴影，保留像素网格 Crisp 边缘。
4. **Alpha 透明渲染防穿帮**：
   - 发丝、披风破损边缘、树叶、眼镜片等贴图尽量用 **Alpha Cutout（硬镂空，非 0 即 255）**；确实需要半透明玻璃/水晶/光效层时，拆成独立子物体或独立材质，避免游戏引擎半透明深度排序错乱（Z-Sorting Bug）。

---

## 3. Hytale / 高清风格化体素的“层级零 Mixel”法则

当项目需要比原版 Minecraft（16 px/格）更高的表现力（如 32 px/格 或 Hytale 风格 64 px/格角色 + 32 px/格世界道具）：

- **同一资产内部必须 100% 统一像素密度**（不可身体 32px 而配饰 64px，更不可把 16×16 像素块强行拉伸到 20×8 几何体上）。
- **角色与场景分层允许固定整数倍（2×）**：如场景建筑 `32 px/m`，主角与精细武器 `64 px/m`，绝不允许出现 `1.37×` 这类非整数倍混搭。
- **贴图岛间距与防止 UV 渗色**：
  - 开启像素网格吸附（Pixel Grid Snap），UV 顶点严格落在整数像素边界；
  - 若目标引擎启用了抗锯齿或 Mipmap，各 UV 岛之间留 `1–2 px` 间隙并用同色外扩（Texture Bleeding / Plaster 插件补边），彻底消除黑边/白边缝隙。

---

## 4. Blockbench 生产级必装插件清单与避坑

| 插件名称 | 核心用途 | 实战避坑提醒 |
| --- | --- | --- |
| **GeckoLib Animation Utils / AzureLib** | 导出带骨骼层级、Easing 曲线与粒子/音效关键帧的 MC Mod 模型与动画 | 导出前务必检查 `format_version` 与目标模组加载器版本匹配；模型名与纹理路径全小写无空格 |
| **CEM Template Loader**（Ewan Howell） | 一键生成原版实体精确骨骼树与默认 Pivot | **只能在新加的子组里改造型与动画**，切勿直接拖动原版根骨 Pivot，否则进游戏整只生物错位飞天 |
| **Baked AO** | 将体素块之间的遮挡关系自动烘焙到像素贴图作为手绘阴影底稿 | 烘焙前先关闭透明/半透明装饰层与 `Inflate` 外套层，否则会在皮肤上烘出整片死黑 |
| **Plaster** | 自动清理多边形/方块 UV 边缘透明杂色、补齐贴图岛外扩色 | 导出到 Unity/UE/Godot 开启 Mipmap 的像素模型强烈推荐跑一遍，根治远处黑缝 |
| **Animated Java** | 把 Blockbench 骨骼动画转译为 Minecraft 原版数据包（Display Entities） | 严格受限于 Java Item 渲染空间与模型数量上限，单骨元素越精简性能越好 |
| **ParticleCue Studio**（本机工作台） | 在 Blockbench 内直接编辑/预览 Snowstorm/LumenFX 暴雪粒子，并与骨骼 `Locator` 绑定时间轴事件帧 | 需要在模型里提前在武器尖端/脚底/胸口建好语义清晰的 `Locator` 节点，供粒子发射点精准挂接 |
