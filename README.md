# Blender & Blockbench Production Modeling Skill

[English](README.md) | [简体中文](README_zh.md)

> [!WARNING]
> **Research and educational purposes only.**
>
> Do not use this material to harm others, bypass applicable laws, or violate the terms of service of a platform or model provider.

> [!NOTE]
> **Copyright & Takedown Notice**
>
> This repository synthesizes publicly shared 3D modeling workflows, topology standards, and educational references for research and study. If any material, reference, or attribution in this repository infringes upon the rights of the original author or copyright holder, please contact [@kltyton](https://github.com/kltyton) or open an [Issue](https://github.com/kltyton/blender-blockbench-modeling-skill/issues) and the relevant content will be removed promptly.

---

## Overview

An independent agent skill repository for production-ready 3D asset creation across **Blender** (non-destructive hard-surface stacks, Sub-D topology redirection, animation-ready character deformation, stylized baking, and AI-3D figure mesh/texture polishing) and **Blockbench** (Minecraft Java 22.5° rules, Bedrock `.geo.json` voxel & low-poly `poly_mesh` geometry, Freeform Mesh, zero-mixel UV discipline, and Jappa hue-shifted pixel art).

## Key Capabilities

- **10 Production Modeling Hard Rules & 6-Stage Workflow** (`skills/blender-blockbench-modeling/SKILL.md`): Enforces silhouette hierarchy, clean manifold topology, uniform texel density, pivot/locator readiness for animation and VFX, and three-tier asset delivery (high-detail figure → game-ready low-poly `poly_mesh` → crisp Minecraft voxel).
- **10 Modular Domain Reference Guides** (`skills/blender-blockbench-modeling/references/`):
  - `01-form-silhouette-and-proportion.md` — Primary/secondary/tertiary shapes and readable silhouettes
  - `02-blender-hard-surface-topology.md` — Non-destructive Bevel/Weighted Normal/Boolean workflows
  - `03-blender-character-deformation.md` — Joint edge loops, limb flow, and clean rigging prep
  - `04-blender-uv-texel-and-materials.md` — UV seams, texel density consistency, and PBR/NPR calibration
  - `05-blockbench-modeling-and-pixel-uv.md` — Minecraft Java/Bedrock constraints, zero-mixel discipline, and Jappa shading
  - `06-modeling-pitfalls-and-diagnosis.md` — Shading artifacts, N-gon/pole defects, Z-fighting, and pivot bugs
  - `07-modeling-source-catalog.md` — Curated technical and educational reference index
  - `08-subd-topology-and-redirection.md` — Sub-D loop redirection and clean support edges
  - `09-stylized-baking-and-handpainted.md` — High-to-low normal/AO/curvature baking and stylized texturing
  - `10-blockbench-freeform-and-plugins.md` — Blockbench Freeform Mesh, `poly_mesh`, and ecosystem conventions
- **Deterministic Audit & AI-3D Polishing Scripts** (`skills/blender-blockbench-modeling/scripts/`):
  - `audit_blockbench_model.py` — Offline zero-dependency validator for Blockbench `.bbmodel` / `.geo.json` (Java 22.5° rotation compliance, Z-fighting, mixel density, UV bounds, hierarchy & locator readiness).
  - `audit_blender_mesh.py` — Headless Blender mesh auditor (transforms, manifold/loose geometry, N-gons, normals, UV coverage, triangle budgets).
  - `polish_3d_figure.py` — Reusable Blender post-processing tool for AI-generated 3D figures (Taubin surface fairing, 4096×4096 BVH raycast front projection blending, PVC roughness calibration, and clean hand geometry polishing).
- **Starter Templates** (`skills/blender-blockbench-modeling/examples/`):
  - `blender_hardsurface_starter.py` — Non-destructive Blender hard-surface starter script.
  - `blockbench_character_template.geo.json` — Animation- and VFX-locator-ready Bedrock character template.

## Repository Structure

```text
.
├── README.md
├── README_zh.md
└── skills/
    └── blender-blockbench-modeling/
        ├── SKILL.md
        ├── references/          # 10 domain-layered modeling handbooks
        ├── scripts/             # Blockbench/Blender mesh auditors & AI-3D figure polisher
        └── examples/            # Hard-surface starter & Bedrock character template
```

## Installation

Copy or symlink `skills/blender-blockbench-modeling` into your AI coding agent's skills directory:

- **Antigravity**: `~/.gemini/config/skills/blender-blockbench-modeling`
- **Codex**: `~/.codex/skills/blender-blockbench-modeling`
- **Other `SKILL.md`-compatible agents**: Place `skills/blender-blockbench-modeling` in your configured skills root.

## Script Usage

### Audit a Blockbench Model

```bash
python skills/blender-blockbench-modeling/scripts/audit_blockbench_model.py path/to/model.geo.json
```

### Audit a Blender Mesh

```bash
blender --background path/to/model.blend --python skills/blender-blockbench-modeling/scripts/audit_blender_mesh.py
```

### Polish an AI-Generated 3D Figure

```bash
blender --background --python skills/blender-blockbench-modeling/scripts/polish_3d_figure.py -- --input raw_model.glb --front-ref front_hd.png --output polished_model.glb
```

## Companion Repositories

- **Modeling Skill** (this repo): [kltyton/blender-blockbench-modeling-skill](https://github.com/kltyton/blender-blockbench-modeling-skill)
- **Animation Skill**: [kltyton/blender-blockbench-animation-skill](https://github.com/kltyton/blender-blockbench-animation-skill)
- **Universal Particle VFX Skill & MCP Server**: [kltyton/universal-particle-vfx-skill](https://github.com/kltyton/universal-particle-vfx-skill)
