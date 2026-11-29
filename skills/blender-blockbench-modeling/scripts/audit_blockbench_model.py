#!/usr/bin/env python3
"""
Static modeling, UV/pixel-density, Z-fighting, and format-limit auditor for Blockbench models.
Supports:
  - Blockbench native `.bbmodel`
  - Minecraft Bedrock / GeckoLib / AzureLib `.geo.json`
  - Minecraft Java Block / Item `.json`

Checks derived from ArtsByKev, Ewan Howell, Jappa/Minecraft Style Guide & Blockbench specs:
  1. JAVA_INVALID_ROTATION   : Java Block/Item element rotating on >1 axis or angle not in {-45, -22.5, 0, 22.5, 45}
  2. JAVA_BOUNDS_EXCEEDED    : Java Block/Item cube coordinate outside [-16, 32]
  3. Z_FIGHTING_COPLANAR     : Two axis-aligned cubes sharing an exact overlapping face plane (gap == 0)
  4. MIXEL_DENSITY_MISMATCH  : Per-face UV pixel density diverging > 1.6x across faces/elements (mixed pixels / stretching)
  5. NON_INTEGER_BOX_UV      : Box-UV cube using fractional dimensions (causes UV truncation/half-pixel blur)
  6. ZERO_OR_NEGATIVE_CUBE   : Cube with negative size or degenerate 0-volume (all 3 dims == 0)
  7. DUPLICATE_BONE_NAME     : Duplicate bone/group names in hierarchy (breaks Bedrock/GeckoLib export)
  8. DEFAULT_CUBE_NAMING     : Excessive generic `cube` naming in large models (hurts rigging/maintenance)
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

JAVA_ALLOWED_ANGLES = (-45.0, -22.5, 0.0, 22.5, 45.0)


def is_close_int(x: float, eps: float = 1e-3) -> bool:
    return abs(x - round(x)) <= eps


def extract_cubes_and_meta(data: dict[str, Any], fmt_hint: str) -> tuple[str, list[dict[str, Any]], list[str]]:
    """Return (detected_format, normalized_cubes, bone_names)."""
    cubes: list[dict[str, Any]] = []
    bones: list[str] = []

    # 1. Java Block / Item `.json`
    if fmt_hint == "java" or (fmt_hint == "auto" and "elements" in data and "meta" not in data):
        for idx, el in enumerate(data.get("elements") or []):
            frm = el.get("from") or [0, 0, 0]
            to = el.get("to") or [0, 0, 0]
            size = [float(to[i]) - float(frm[i]) for i in range(3)]
            rot = el.get("rotation")
            cubes.append({
                "name": el.get("name") or f"element_{idx}",
                "from": [float(v) for v in frm],
                "to": [float(v) for v in to],
                "size": size,
                "inflate": 0.0,
                "java_rot": rot,
                "rot3": None,
                "box_uv": False,
                "faces": el.get("faces") or {},
            })
        return "java_block_item", cubes, bones

    # 2. Bedrock `.geo.json`
    if fmt_hint == "bedrock" or (fmt_hint == "auto" and "minecraft:geometry" in data):
        geoms = data.get("minecraft:geometry") or []
        for g in geoms:
            desc = g.get("description") or {}
            tw = float(desc.get("texture_width") or 16)
            th = float(desc.get("texture_height") or 16)
            for b in g.get("bones") or []:
                bname = str(b.get("name") or "")
                if bname:
                    bones.append(bname)
                for cidx, c in enumerate(b.get("cubes") or []):
                    org = [float(v) for v in (c.get("origin") or [0, 0, 0])]
                    sz = [float(v) for v in (c.get("size") or [0, 0, 0])]
                    inf = float(c.get("inflate") or 0.0)
                    frm = [org[i] - inf for i in range(3)]
                    to = [org[i] + sz[i] + inf for i in range(3)]
                    uv = c.get("uv")
                    is_box = isinstance(uv, list)
                    faces = uv if isinstance(uv, dict) else {}
                    cubes.append({
                        "name": f"{bname}:cube_{cidx}",
                        "from": frm,
                        "to": to,
                        "size": sz,
                        "inflate": inf,
                        "java_rot": None,
                        "rot3": c.get("rotation") or b.get("rotation"),
                        "box_uv": is_box,
                        "faces": faces,
                        "tex_size": (tw, th),
                    })
        return "bedrock_geo", cubes, bones

    # 3. Blockbench native `.bbmodel`
    if fmt_hint == "bbmodel" or (fmt_hint == "auto" and "meta" in data and "elements" in data):
        meta = data.get("meta") or {}
        model_fmt = str(meta.get("model_format") or "free")
        is_java_bb = "java_block" in model_fmt
        box_uv_global = bool(meta.get("box_uv", False))
        res = data.get("resolution") or {}
        tw = float(res.get("width") or 16)
        th = float(res.get("height") or 16)

        def collect_outliner(nodes: Any) -> None:
            if not isinstance(nodes, list):
                return
            for n in nodes:
                if isinstance(n, dict):
                    if n.get("name"):
                        bones.append(str(n["name"]))
                    collect_outliner(n.get("children"))

        collect_outliner(data.get("outliner"))

        for el in data.get("elements") or []:
            if el.get("type", "cube") != "cube":
                continue
            frm_raw = [float(v) for v in (el.get("from") or [0, 0, 0])]
            to_raw = [float(v) for v in (el.get("to") or [0, 0, 0])]
            inf = float(el.get("inflate") or 0.0)
            sz = [to_raw[i] - frm_raw[i] for i in range(3)]
            frm = [frm_raw[i] - inf for i in range(3)]
            to = [to_raw[i] + inf for i in range(3)]
            rot3 = el.get("rotation")
            cubes.append({
                "name": str(el.get("name") or "cube"),
                "from": frm,
                "to": to,
                "size": sz,
                "inflate": inf,
                "java_rot": None,
                "rot3": rot3,
                "box_uv": bool(el.get("box_uv", box_uv_global)),
                "faces": el.get("faces") or {},
                "tex_size": (tw, th),
            })
        return ("bbmodel_java_block" if is_java_bb else f"bbmodel_{model_fmt}"), cubes, bones

    raise ValueError("Unrecognized model file: expected `.bbmodel`, Bedrock `.geo.json`, or Java block/item `.json`.")


def face_world_dims(size: list[float], face_name: str) -> tuple[float, float] | None:
    dx, dy, dz = abs(size[0]), abs(size[1]), abs(size[2])
    if face_name in ("north", "south"):
        return dx, dy
    if face_name in ("east", "west"):
        return dz, dy
    if face_name in ("up", "down"):
        return dx, dz
    return None


def overlap_1d(a0: float, a1: float, b0: float, b1: float, eps: float = 1e-4) -> bool:
    return min(a1, b1) - max(a0, b0) > eps


def audit_model(fmt: str, cubes: list[dict[str, Any]], bones: list[str]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    is_java = "java_block" in fmt

    # Duplicate bone names
    seen_b: set[str] = set()
    dups: set[str] = set()
    for b in bones:
        if b in seen_b:
            dups.add(b)
        seen_b.add(b)
    for d in sorted(dups):
        findings.append({
            "severity": "ERROR", "code": "DUPLICATE_BONE_NAME", "target": d,
            "detail": f"Duplicate bone/group name '{d}' breaks Bedrock/GeckoLib animation targeting."
        })

    densities: list[tuple[str, float]] = []
    generic_names = 0

    for c in cubes:
        name = c["name"]
        if name.lower() in ("cube", "element") or name.lower().startswith("cube."):
            generic_names += 1

        sz = c["size"]
        # 1. Negative / zero volume cube
        if any(s < -1e-4 for s in sz) or all(abs(s) < 1e-4 for s in sz):
            findings.append({
                "severity": "ERROR", "code": "ZERO_OR_NEGATIVE_CUBE", "target": name,
                "detail": f"Invalid cube size {sz}; fix inverted from/to bounds or remove zero-volume cube."
            })

        # 2. Java Block/Item bounds & rotation limits
        if is_java:
            coords = c["from"] + c["to"]
            if any(v < -16.001 or v > 32.001 for v in coords):
                findings.append({
                    "severity": "ERROR", "code": "JAVA_BOUNDS_EXCEEDED", "target": name,
                    "detail": f"Java block/item cube bounds {c['from']}..{c['to']} exceed legal [-16, 32] range."
                })
            if c["java_rot"]:
                ang = float(c["java_rot"].get("angle") or 0.0)
                if not any(abs(ang - a) < 1e-2 for a in JAVA_ALLOWED_ANGLES):
                    findings.append({
                        "severity": "ERROR", "code": "JAVA_INVALID_ROTATION", "target": name,
                        "detail": f"Java rotation angle {ang} deg violates standard 22.5 deg step set {JAVA_ALLOWED_ANGLES}."
                    })
            elif c["rot3"]:
                non_zero = [float(v) for v in c["rot3"] if abs(float(v)) > 1e-3]
                if len(non_zero) > 1:
                    findings.append({
                        "severity": "ERROR", "code": "JAVA_INVALID_ROTATION", "target": name,
                        "detail": f"Java block/item cube rotates on {len(non_zero)} axes ({c['rot3']}); only single-axis rotation is legal."
                    })
                elif len(non_zero) == 1 and not any(abs(non_zero[0] - a) < 1e-2 for a in JAVA_ALLOWED_ANGLES):
                    findings.append({
                        "severity": "ERROR", "code": "JAVA_INVALID_ROTATION", "target": name,
                        "detail": f"Java block/item rotation {non_zero[0]} deg is outside legal {JAVA_ALLOWED_ANGLES}."
                    })

        # 3. Non-integer Box UV dimensions
        if c["box_uv"]:
            frac_dims = [round(s, 3) for s in sz if abs(s) > 1e-4 and not is_close_int(s)]
            if frac_dims:
                findings.append({
                    "severity": "WARN", "code": "NON_INTEGER_BOX_UV", "target": name,
                    "detail": f"Box-UV cube has fractional size {sz}; Box UV truncates fractional sizes causing half-pixel blur/mixels."
                })

        # 4. Per-face UV pixel density & aspect ratio check
        for fname, fdata in (c["faces"] or {}).items():
            if not isinstance(fdata, dict):
                continue
            dims = face_world_dims(sz, fname)
            if not dims or dims[0] < 1e-3 or dims[1] < 1e-3:
                continue
            uv = fdata.get("uv")
            uv_sz = fdata.get("uv_size")
            if isinstance(uv, list) and len(uv) == 4:
                du, dv = abs(float(uv[2]) - float(uv[0])), abs(float(uv[3]) - float(uv[1]))
            elif isinstance(uv, list) and len(uv) == 2 and isinstance(uv_sz, list) and len(uv_sz) == 2:
                du, dv = abs(float(uv_sz[0])), abs(float(uv_sz[1]))
            else:
                continue
            if du < 1e-4 or dv < 1e-4:
                continue
            rot_uv = int(fdata.get("rotation") or 0) % 180
            w, h = (dims[1], dims[0]) if rot_uv == 90 else dims
            du_per_u = du / w
            dv_per_v = dv / h
            aspect_ratio = max(du_per_u, dv_per_v) / max(min(du_per_u, dv_per_v), 1e-6)
            if aspect_ratio > 1.5:
                findings.append({
                    "severity": "WARN", "code": "UV_PIXEL_STRETCH", "target": f"{name}.{fname}",
                    "detail": f"Non-square pixels on face (UV aspect distortion {aspect_ratio:.2f}x); pixels will look stretched."
                })
            densities.append((f"{name}.{fname}", math.sqrt(du_per_u * dv_per_v)))

    # 5. Global Mixel consistency across faces
    if len(densities) >= 2:
        vals = sorted(d for _, d in densities)
        median = vals[len(vals) // 2]
        if median > 1e-6:
            outliers = [(t, d) for t, d in densities if (d / median > 1.6 or median / max(d, 1e-6) > 1.6)]
            if outliers:
                sample = ", ".join(f"{t}({d:.2f} vs med {median:.2f})" for t, d in outliers[:4])
                findings.append({
                    "severity": "ERROR", "code": "MIXEL_DENSITY_MISMATCH", "target": f"{len(outliers)} faces",
                    "detail": f"Inconsistent pixel density (Mixels) >1.6x vs median: {sample}."
                })

    # 6. Axis-aligned coplanar Z-fighting check (exact plane match + overlapping 2D area)
    aa_cubes = [c for c in cubes if not c["java_rot"] and (not c["rot3"] or all(abs(float(r)) < 1e-3 for r in c["rot3"]))]
    zfight_hits = 0
    for i in range(len(aa_cubes)):
        a = aa_cubes[i]
        af, at = a["from"], a["to"]
        for j in range(i + 1, len(aa_cubes)):
            b = aa_cubes[j]
            bf, bt = b["from"], b["to"]
            # Check each axis for exact coplanar face with 2D overlap
            hit = False
            for ax in range(3):
                o1, o2 = (ax + 1) % 3, (ax + 2) % 3
                if not (overlap_1d(af[o1], at[o1], bf[o1], bt[o1]) and overlap_1d(af[o2], at[o2], bf[o2], bt[o2])):
                    continue
                # Same-side coplanar faces (e.g., two cubes sharing top face at same Y AND overlapping inside or along same plane)
                for pa, pb in ((af[ax], bf[ax]), (at[ax], bt[ax])):
                    if abs(pa - pb) < 1e-4:
                        hit = True
                        break
                if hit:
                    break
            if hit:
                zfight_hits += 1
                if zfight_hits <= 6:
                    findings.append({
                        "severity": "ERROR", "code": "Z_FIGHTING_COPLANAR", "target": f"{a['name']} <-> {b['name']}",
                        "detail": "Axis-aligned cubes share an exact coplanar overlapping face (gap=0); add Inflate 0.05-0.1 or offset >= 0.02."
                    })

    # 7. Default cube naming check on large models
    if len(cubes) >= 12 and (generic_names / len(cubes)) >= 0.7:
        findings.append({
            "severity": "WARN", "code": "DEFAULT_CUBE_NAMING", "target": "*",
            "detail": f"{generic_names}/{len(cubes)} cubes use generic 'cube' names; name semantic parts for clean rigging & maintenance."
        })

    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit Blockbench `.bbmodel`, Bedrock `.geo.json`, or Java `.json` models.")
    ap.add_argument("path", type=Path, help="Path to model file")
    ap.add_argument("--format", choices=("auto", "bbmodel", "bedrock", "java"), default="auto")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero on WARN as well as ERROR")
    ap.add_argument("--json", action="store_true", dest="as_json", help="Print structured JSON output")
    args = ap.parse_args()

    if not args.path.exists():
        print(f"File not found: {args.path}", file=sys.stderr)
        return 2

    data = json.loads(args.path.read_text(encoding="utf-8-sig"))
    fmt, cubes, bones = extract_cubes_and_meta(data, args.format)
    findings = audit_model(fmt, cubes, bones)
    errors = [f for f in findings if f["severity"] == "ERROR"]
    warns = [f for f in findings if f["severity"] == "WARN"]

    if args.as_json:
        print(json.dumps({
            "file": str(args.path),
            "format": fmt,
            "cubes_checked": len(cubes),
            "bones_checked": len(bones),
            "error_count": len(errors),
            "warn_count": len(warns),
            "findings": findings,
        }, ensure_ascii=False, indent=2))
    else:
        print(f"Blockbench Model Audit ({fmt}): {args.path.name}")
        print(f"Cubes: {len(cubes)} | Bones: {len(bones)} | ERROR: {len(errors)} | WARN: {len(warns)}")
        for f in findings:
            print(f"  [{f['severity']:5s}] [{f['code']}] {f['target']} -> {f['detail']}")
        if not findings:
            print("  PASS: No modeling, UV density, or Z-fighting defects detected.")

    if errors or (args.strict and warns):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
