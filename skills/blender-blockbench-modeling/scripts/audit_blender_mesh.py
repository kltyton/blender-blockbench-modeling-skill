#!/usr/bin/env python3
"""
Headless Blender (`bpy`) modeling, topology, UV, and modifier-stack auditor.
Run via:
  blender --background scene.blend --python audit_blender_mesh.py -- [--deforming] [--strict] [--json]

Checks derived from Blender Bros, Dikko, Grant Abbitt, Blender Guru & production gates:
  1. NEGATIVE_SCALE          : Any object with negative scale (implicitly flips normals!)
  2. UNAPPLIED_SCALE         : Mesh object with non-unit scale != (1, 1, 1) (breaks bevels & UV unwrap)
  3. DOUBLE_VERTICES         : Unmerged coincident vertices (< 1e-4 distance)
  4. ZERO_AREA_FACES         : Degenerate polygons with area < 1e-7
  5. NGON_ON_CURVED_OR_RIG   : N-gons (>4 verts) on deforming meshes or curved/smooth-shaded zones
  6. MISSING_UV_MAP          : Visible mesh without any UV layer
  7. MODIFIER_STACK_ORDER    : Bevel placed BEFORE Boolean, or Weighted Normal placed BEFORE Bevel/Boolean,
                               or Bevel missing Clamp Overlap
  8. NON_MANIFOLD_EDGES      : Interior/3+-face non-manifold edges on meshes
  9. DEFAULT_OBJECT_NAME     : Generic `Cube.001` / `Cylinder.002` naming
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

DEFAULT_NAME_RE = re.compile(r"^(Cube|Sphere|Cylinder|Cone|Plane|Circle|Torus|Icosphere|Grid)(\.\d+)?$", re.I)


def audit_mesh_object(obj: Any, bmesh_mod: Any, mathutils_mod: Any, force_deforming: bool) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    name = obj.name
    mesh = obj.data

    # 1 & 2. Transform / Scale checks
    sx, sy, sz = obj.scale
    if sx < 0 or sy < 0 or sz < 0:
        findings.append({
            "severity": "ERROR", "code": "NEGATIVE_SCALE", "object": name,
            "detail": f"Negative object scale ({sx:.3f}, {sy:.3f}, {sz:.3f}) flips face normals; run Ctrl+A Apply Scale and Shift+N."
        })
    elif any(abs(s - 1.0) > 1e-3 for s in (sx, sy, sz)):
        findings.append({
            "severity": "ERROR", "code": "UNAPPLIED_SCALE", "object": name,
            "detail": f"Unapplied non-unit scale ({sx:.3f}, {sy:.3f}, {sz:.3f}) distorts Bevel, Solidify, and UV Unwrap; run Ctrl+A -> Scale."
        })

    # 9. Default generic object name
    if DEFAULT_NAME_RE.match(name):
        findings.append({
            "severity": "WARN", "code": "DEFAULT_OBJECT_NAME", "object": name,
            "detail": f"Generic primitive name '{name}'; rename semantically before export/rigging."
        })

    # 6. Missing UV map
    if len(mesh.polygons) > 0 and len(mesh.uv_layers) == 0:
        findings.append({
            "severity": "WARN", "code": "MISSING_UV_MAP", "object": name,
            "detail": "Mesh has no UV map layer; unwrap and verify with Checker Texture before texturing/export."
        })

    # 7. Hard-surface modifier stack order (Blender Bros rules)
    mods = [m for m in obj.modifiers if m.show_viewport or m.show_render]
    mod_types = [m.type for m in mods]
    if "BOOLEAN" in mod_types and "BEVEL" in mod_types:
        last_bool = max(i for i, t in enumerate(mod_types) if t == "BOOLEAN")
        first_bev = min(i for i, t in enumerate(mod_types) if t == "BEVEL")
        if first_bev < last_bool:
            findings.append({
                "severity": "ERROR", "code": "MODIFIER_STACK_ORDER", "object": name,
                "detail": "Bevel modifier sits ABOVE Boolean modifier; move Bevel below Boolean so cut edges receive bevels."
            })
    if "WEIGHTED_NORMAL" in mod_types:
        wn_idx = min(i for i, t in enumerate(mod_types) if t == "WEIGHTED_NORMAL")
        geo_after = [t for i, t in enumerate(mod_types) if i > wn_idx and t in ("BOOLEAN", "BEVEL", "SOLIDIFY", "MIRROR", "SUBSURF")]
        if geo_after:
            findings.append({
                "severity": "ERROR", "code": "MODIFIER_STACK_ORDER", "object": name,
                "detail": f"Weighted Normal sits above geometry modifiers {geo_after}; place Weighted Normal at the bottom of the stack."
            })
        for m in mods:
            if m.type == "WEIGHTED_NORMAL" and not getattr(m, "keep_sharp", True):
                findings.append({
                    "severity": "WARN", "code": "WEIGHTED_NORMAL_KEEP_SHARP", "object": name,
                    "detail": f"Weighted Normal modifier '{m.name}' has Keep Sharp unchecked."
                })
    for m in mods:
        if m.type == "BEVEL" and not getattr(m, "use_clamp_overlap", True):
            findings.append({
                "severity": "WARN", "code": "BEVEL_NO_CLAMP", "object": name,
                "detail": f"Bevel modifier '{m.name}' has Clamp Overlap disabled (risk of self-intersecting normals)."
            })

    # BMesh topology inspection
    bm = bmesh_mod.new()
    try:
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()

        # 3. Coincident double vertices using KDTree
        if len(bm.verts) >= 2:
            kd = mathutils_mod.kdtree.KDTree(len(bm.verts))
            for i, v in enumerate(bm.verts):
                kd.insert(v.co, i)
            kd.balance()
            dup_count = 0
            for i, v in enumerate(bm.verts):
                hits = kd.find_range(v.co, 1e-4)
                if any(idx > i for _co, idx, _dist in hits):
                    dup_count += 1
            if dup_count > 0:
                findings.append({
                    "severity": "ERROR", "code": "DOUBLE_VERTICES", "object": name,
                    "detail": f"Found {dup_count} coincident/unmerged vertex pairs (<0.0001); run M -> Merge by Distance."
                })

        # 4. Zero-area degenerate faces
        zero_faces = sum(1 for f in bm.faces if f.calc_area() < 1e-7)
        if zero_faces > 0:
            findings.append({
                "severity": "ERROR", "code": "ZERO_AREA_FACES", "object": name,
                "detail": f"Found {zero_faces} zero-area degenerate face(s); clean geometry before bevel/export."
            })

        # 8. Non-manifold interior edges (>2 linked faces)
        bad_edges = sum(1 for e in bm.edges if len(e.link_faces) > 2)
        if bad_edges > 0:
            findings.append({
                "severity": "ERROR", "code": "NON_MANIFOLD_EDGES", "object": name,
                "detail": f"Found {bad_edges} non-manifold edge(s) shared by >2 faces (internal faces or broken Boolean)."
            })

        # 5. N-gons on deforming meshes or curved/smooth faces
        has_armature = force_deforming or any(m.type == "ARMATURE" for m in mods) or any(m.type == "SUBSURF" for m in mods)
        ngons = [f for f in bm.faces if len(f.verts) > 4]
        if ngons:
            curved_ngons = 0
            for f in ngons:
                if f.smooth:
                    # Check normal angle against adjacent faces
                    adj_angles = [f.normal.angle(nf.normal, 0.0) for e in f.edges for nf in e.link_faces if nf != f]
                    if any(a > 0.15 for a in adj_angles):
                        curved_ngons += 1
            if has_armature:
                findings.append({
                    "severity": "ERROR", "code": "NGON_ON_CURVED_OR_RIG", "object": name,
                    "detail": f"Deforming/Sub-D mesh contains {len(ngons)} N-gon(s); retopologize to clean quads to prevent pinching."
                })
            elif curved_ngons > 0:
                findings.append({
                    "severity": "WARN", "code": "NGON_ON_CURVED_OR_RIG", "object": name,
                    "detail": f"{curved_ngons} smooth-shaded N-gon(s) border curved transitions (risk of shading smears/pinching)."
                })
    finally:
        bm.free()

    return findings


def main() -> int:
    try:
        import bmesh  # type: ignore
        import bpy  # type: ignore
        import mathutils  # type: ignore
    except ImportError:
        print("Run inside Blender: blender --background scene.blend --python audit_blender_mesh.py -- [args]", file=sys.stderr)
        return 2

    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Audit Blender mesh topology, transforms, UVs, and modifier stack.")
    ap.add_argument("--deforming", action="store_true", help="Treat all meshes as deforming character/Sub-D assets (strict zero N-gon)")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero on WARN as well as ERROR")
    ap.add_argument("--json", action="store_true", dest="as_json", help="Print structured JSON output")
    args = ap.parse_args(argv)

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    findings: list[dict[str, Any]] = []
    for obj in meshes:
        findings.extend(audit_mesh_object(obj, bmesh, mathutils, args.deforming))

    errors = [f for f in findings if f["severity"] == "ERROR"]
    warns = [f for f in findings if f["severity"] == "WARN"]

    if args.as_json:
        print(json.dumps({
            "blend": bpy.data.filepath,
            "meshes_checked": len(meshes),
            "error_count": len(errors),
            "warn_count": len(warns),
            "findings": findings,
        }, ensure_ascii=False, indent=2))
    else:
        print(f"Blender Mesh Audit: {bpy.data.filepath or '<unsaved>'}")
        print(f"Meshes checked: {len(meshes)} | ERROR: {len(errors)} | WARN: {len(warns)}")
        for f in findings:
            print(f"  [{f['severity']:5s}] [{f['code']}] {f['object']} -> {f['detail']}")
        if not findings:
            print("  PASS: Clean topology, transforms, UVs, and modifier stack.")

    if errors or (args.strict and warns):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
