# Blender / Blockbench 成品级建模 Skill

[English](README.md) | [简体中文](README_zh.md)

> [!WARNING]
> **Research and educational purposes only. / 仅供研究与教育学习用途。**
>
> Do not use this material to harm others, bypass applicable laws, or violate the terms of service of a platform or model provider.
>
> 请勿将本仓库内容用于伤害他人、规避适用法律法规或违反任何平台及模型服务提供商的使用条款。

> [!NOTE]
> **版权与侵权删除声明**
>
> 本仓库对公开 3D 建模流程、拓扑规范与教学技术资料进行了系统整理与提炼，仅用于研究与学习交流。若本仓库中的任何内容、引用或资料涉嫌侵犯原作者或权利人的合法权益，请联系仓库维护者 [@kltyton](https://github.com/kltyton) 或直接提交 [Issue](https://github.com/kltyton/blender-blockbench-modeling-skill/issues)，核实后将第一时间删除相关内容。

---

## 简介

面向 **Blender**（硬表面非破坏修改器栈、Sub-D 拓扑重导、可动画角色变形拓扑、风格化烘焙与 AI 3D 手办级网格/贴图精修）与 **Blockbench**（Minecraft Java 22.5° 规范、Bedrock `.geo.json` 体素及游戏低模 `poly_mesh`、Freeform Mesh、零 Mixel 像素密度规范与 Jappa 色相偏移画法）的独立建模技能仓库。

## 核心能力

- **10 条成品级建模红线与 6 阶段生产闭环**（`skills/blender-blockbench-modeling/SKILL.md`）：覆盖剪影分级、流形拓扑、统一纹素密度、动画/特效 Locator 预埋，以及三档资产形态（手办级高模 → 游戏低模 `poly_mesh` → 清晰 MC 体素模型）。
- **10 份按领域分层的高密度参考手册**（`skills/blender-blockbench-modeling/references/`）：
  - `01-form-silhouette-and-proportion.md` — 大中小形体比例与剪影可读性
  - `02-blender-hard-surface-topology.md` — 非破坏 Bevel / Weighted Normal / 布尔硬表面流程
  - `03-blender-character-deformation.md` — 关节布线、四边面流向与绑定前置规范
  - `04-blender-uv-texel-and-materials.md` — UV 接缝规划、纹素密度与 PBR/NPR 材质校准
  - `05-blockbench-modeling-and-pixel-uv.md` — Minecraft Java/Bedrock 限制、零 Mixel 与 Jappa 上色
  - `06-modeling-pitfalls-and-diagnosis.md` — 着色黑斑、极点/N-gon、Z-Fighting 与枢轴排障手册
  - `07-modeling-source-catalog.md` — 技术与教学参考资料索引
  - `08-subd-topology-and-redirection.md` — Sub-D 循环边转向与支撑边布线
  - `09-stylized-baking-and-handpainted.md` — 高低模法线/AO/曲率烘焙与风格化手绘贴图
  - `10-blockbench-freeform-and-plugins.md` — Blockbench Freeform Mesh、`poly_mesh` 与插件工作流
- **离线审计与 AI 3D 打磨脚本**（`skills/blender-blockbench-modeling/scripts/`）：
  - `audit_blockbench_model.py` — 零依赖检查 `.bbmodel` / `.geo.json`（Java 22.5° 旋转合规、Z-Fighting、Mixel 一致性、UV 越界、骨骼与 Locator 命名）。
  - `audit_blender_mesh.py` — Blender 无头网格审计（缩放/变换归零、非流形与孤立点、N-gon、法线朝向、UV 覆盖与面数预算）。
  - `polish_3d_figure.py` — 可复用的 AI 3D 手办精修工具（Taubin 保形去噪、4096×4096 BVH 射线正面高清投影融合、PVC 粗糙度校准与手部几何精修）。
- **可复用起步模板**（`skills/blender-blockbench-modeling/examples/`）：
  - `blender_hardsurface_starter.py` — Blender 硬表面非破坏修改器栈起点脚本。
  - `blockbench_character_template.geo.json` — 已预埋动画/粒子 Locator 的 Bedrock 角色骨架模板。

## 目录结构

```text
.
├── README.md
├── README_zh.md
└── skills/
    └── blender-blockbench-modeling/
        ├── SKILL.md
        ├── references/          # 10 份按领域分层的建模手册
        ├── scripts/             # Blockbench/Blender 审计与 AI 3D 打磨脚本
        └── examples/            # 硬表面起点脚本与 Bedrock 角色模板
```

## 安装方式

将 `skills/blender-blockbench-modeling` 复制或建立软链接/目录联接到 AI 编程智能体的技能目录：

- **Antigravity**：`~/.gemini/config/skills/blender-blockbench-modeling`
- **Codex**：`~/.codex/skills/blender-blockbench-modeling`
- **其他支持 `SKILL.md` 的智能体**：放入对应的全局或项目技能根目录即可。

## 脚本用法

### 审计 Blockbench 模型

```bash
python skills/blender-blockbench-modeling/scripts/audit_blockbench_model.py path/to/model.geo.json
```

### 审计 Blender 网格

```bash
blender --background path/to/model.blend --python skills/blender-blockbench-modeling/scripts/audit_blender_mesh.py
```

### 精修 AI 生成的 3D 手办模型

```bash
blender --background --python skills/blender-blockbench-modeling/scripts/polish_3d_figure.py -- --input raw_model.glb --front-ref front_hd.png --output polished_model.glb
```

## 配套系列仓库

- **成品级建模 Skill（本仓库）**：[kltyton/blender-blockbench-modeling-skill](https://github.com/kltyton/blender-blockbench-modeling-skill)
- **防僵硬动画 Skill**：[kltyton/blender-blockbench-animation-skill](https://github.com/kltyton/blender-blockbench-animation-skill)
- **通用粒子特效 Skill 与跨引擎 MCP**：[kltyton/universal-particle-vfx-skill](https://github.com/kltyton/universal-particle-vfx-skill)
