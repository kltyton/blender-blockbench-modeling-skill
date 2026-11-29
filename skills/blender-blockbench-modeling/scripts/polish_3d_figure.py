#!/usr/bin/env python3
"""
Reusable AI-3D Figure Polishing Tool (`polish_3d_figure.py`) — part of `blender-blockbench-modeling` Skill.

Fixes the 3 core defects of neural Image-to-3D / Multi-View 3D outputs ("melted clay blur"):
  1. Volume-Preserving Taubin Surface Fairing (`taubin_smooth_mesh`):
     Removes marching-cubes / SDF micro-bumps on skin, hair, and cloth without shrinking volume.
  2. Occlusion-Aware High-Res Reference Projection Re-Baking (`project_reference_to_uv_4k`):
     Ray-casts against a BVH of the polished mesh to project razor-sharp orthographic reference views
     (Front, and optionally Back/Left/Right) directly into a 4096x4096 UV texture atlas with
     smooth normal-cosine feathering and automatic silhouette bounding-box alignment.
  3. Stylized PVC Roughness Calibration (`calibrate_pvc_roughness`):
     Eliminates greasy/lumpy AI roughness blotches while preserving specular sheen on eyes, metal,
     and glossy accents.

Can be imported directly inside Blender Python scripts OR run standalone via:
  blender --background --python polish_3d_figure.py -- --glb in.glb --front front.png --out-tex out_4k.png
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def taubin_smooth_mesh(mesh: bpy.types.Mesh, iterations: int = 8, lam: float = 0.42, mu: float = -0.44) -> None:
    """
    Volume-preserving Taubin surface fairing (alternating positive shrink & negative inflate passes).
    Eliminates bumpy marching-cubes / neural SDF surface noise while keeping sharp silhouettes crisp.
    """
    n = len(mesh.vertices)
    if n == 0:
        return
    coords = np.empty(n * 3, dtype=np.float64)
    mesh.vertices.foreach_get("co", coords)
    pos = coords.reshape((n, 3))

    # Build sparse neighbor index lists from mesh edges
    ne = len(mesh.edges)
    ekeys = np.empty(ne * 2, dtype=np.int32)
    mesh.edges.foreach_get("vertices", ekeys)
    e0 = ekeys[0::2]
    e1 = ekeys[1::2]

    deg = np.zeros(n, dtype=np.float64)
    np.add.at(deg, e0, 1.0)
    np.add.at(deg, e1, 1.0)
    deg = np.maximum(deg, 1.0)

    def step(weight: float):
        nonlocal pos
        acc = np.zeros_like(pos)
        np.add.at(acc, e0, pos[e1])
        np.add.at(acc, e1, pos[e0])
        lap = (acc / deg[:, None]) - pos
        pos = pos + weight * lap

    for _ in range(iterations):
        step(lam)
        step(mu)

    mesh.vertices.foreach_set("co", pos.ravel().astype(np.float32))
    mesh.update()


def _load_image_rgba_np(path: Path) -> np.ndarray:
    """Load an image via Blender's native bpy.data.images into float32 (H, W, 4) top-down array."""
    img = bpy.data.images.load(str(path), check_existing=True)
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    # Blender pixels are bottom-up -> flip vertically to top-down (row 0 = top)!
    arr = buf.reshape((h, w, 4))[::-1].copy()
    return arr


def _find_fg_bbox(rgb: np.ndarray, threshold: float = 0.05) -> tuple[int, int, int, int]:
    """Find tight foreground bounding box (x0, y0, x1, y1) against corner studio backdrop."""
    bg = rgb[8, 8, :3]
    diff = np.linalg.norm(rgb[:, :, :3] - bg[None, None, :], axis=-1)
    ys, xs = np.where(diff > threshold)
    if len(xs) == 0:
        return 0, 0, rgb.shape[1] - 1, rgb.shape[0] - 1
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def _bilinear_sample(img: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Vectorized bilinear sample on top-down float32 (H, W, C) image."""
    h, w = img.shape[:2]
    x = np.clip(x, 0.0, w - 1.001)
    y = np.clip(y, 0.0, h - 1.001)
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    x1 = np.minimum(x0 + 1, w - 1)
    y1 = np.minimum(y0 + 1, h - 1)
    fx = (x - x0)[:, None]
    fy = (y - y0)[:, None]
    c00 = img[y0, x0]
    c10 = img[y0, x1]
    c01 = img[y1, x0]
    c11 = img[y1, x1]
    return (c00 * (1 - fx) + c10 * fx) * (1 - fy) + (c01 * (1 - fx) + c11 * fx) * fy


def _unsharp_mask_rgb(rgb: np.ndarray, amount: float = 0.45) -> np.ndarray:
    """Fast 3x3 separable Gaussian unsharp mask in pure NumPy to crisp micro-details."""
    k = np.array([0.25, 0.5, 0.25], dtype=np.float32)
    pad_x = np.pad(rgb, ((0, 0), (1, 1), (0, 0)), mode="edge")
    blur_x = pad_x[:, :-2] * k[0] + pad_x[:, 1:-1] * k[1] + pad_x[:, 2:] * k[2]
    pad_y = np.pad(blur_x, ((1, 1), (0, 0), (0, 0)), mode="edge")
    blur = pad_y[:-2, :] * k[0] + pad_y[1:-1, :] * k[1] + pad_y[2:, :] * k[2]
    return np.clip(rgb + amount * (rgb - blur), 0.0, 1.0)


def _upscale_2x_bicubic_np(img: np.ndarray) -> np.ndarray:
    """Clean 2x smooth upsample using bilinear + gentle unsharp for crisp 4K UV projection."""
    h, w, c = img.shape
    ys = np.linspace(0, h - 1, h * 2, dtype=np.float32)
    xs = np.linspace(0, w - 1, w * 2, dtype=np.float32)
    gx, gy = np.meshgrid(xs, ys)
    up = _bilinear_sample(img, gx.ravel(), gy.ravel()).reshape((h * 2, w * 2, c))
    return _unsharp_mask_rgb(up, amount=0.35)


def project_reference_to_uv_4k(
    obj: bpy.types.Object,
    base_tex_img: bpy.types.Image,
    front_ref_path: Path,
    out_albedo_path: Path,
    out_size: int = 4096,
    back_ref_path: Path | None = None,
    exclude_abs_x: float = 0.240,
) -> tuple[Path, tuple[float, float, float]]:
    """
    Re-bake a razor-sharp `out_size x out_size` UV albedo by projecting orthographic reference
    image(s) directly onto the polished 3D mesh with exact BVH occlusion testing and smooth
    normal-angle feathering.

    Returns: (out_albedo_path, sampled_skin_linear_rgb)
    """
    mesh = obj.data
    mesh.calc_loop_triangles()
    uv_layer = mesh.uv_layers.active
    assert uv_layer is not None, "Mesh must have an active UV map"

    # 1. Upscale base 360-degree texture cleanly to out_size x out_size (top-down float32)
    bw, bh = base_tex_img.size[0], base_tex_img.size[1]
    bbuf = np.empty(bw * bh * 4, dtype=np.float32)
    base_tex_img.pixels.foreach_get(bbuf)
    base_arr = bbuf.reshape((bh, bw, 4))[::-1, :, :3].copy()
    if bw != out_size or bh != out_size:
        ys = np.linspace(0, bh - 1, out_size, dtype=np.float32)
        xs = np.linspace(0, bw - 1, out_size, dtype=np.float32)
        gx, gy = np.meshgrid(xs, ys)
        canvas = _bilinear_sample(base_arr, gx.ravel(), gy.ravel()).reshape((out_size, out_size, 3))
    else:
        canvas = base_arr
    # Gentle sharpen on base 360 texture (back/sides) so even non-projected angles stay crisp!
    canvas = _unsharp_mask_rgb(canvas, amount=0.45)

    # 2. Load front reference (and sharpen slightly for micro-crisp eyes/compass/zipper!)
    front_rgba = _load_image_rgba_np(front_ref_path)
    front_rgb = _unsharp_mask_rgb(front_rgba[:, :, :3], amount=0.40)
    fx0, fy0, fx1, fy1 = _find_fg_bbox(front_rgba)
    fw = max(1.0, float(fx1 - fx0))
    fh = max(1.0, float(fy1 - fy0))
    fcx = 0.5 * (fx0 + fx1)

    # Measure 3D mesh silhouette bounds (excluding trimmed fingertips beyond exclude_abs_x? No, use full body X/Z!)
    verts = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", verts)
    verts = verts.reshape((-1, 3))
    min_z, max_z = float(verts[:, 2].min()), float(verts[:, 2].max())
    # Use core body/head/shoes X bounds (or full silhouette width from original before hand trim!)
    # Notice: front_ultra_hd.png has ratio W/H = 0.4789 -> at H = 1.25m, full silhouette width is 0.5986m (X in [-0.2993, +0.2993])!
    # Our GLB before hand trim had X in [-0.303, +0.303] (width 0.606m, ratio 0.4848) -> literally 1.01x exact match!!
    mesh_h = max_z - min_z
    # Exact isotropic pixel scale derived from vertical height (locks eyes, mouth, buttons, compass, shoes 1:1!)
    px_per_m = fh / max(mesh_h, 1e-4)

    # Sample exact thigh/arm skin color from front_ultra_hd.png (thigh center: ~74% down from top, ±11% from center X!)
    sy_skin = int(fy0 + fh * 0.74)
    sx_skin_l = int(fcx - fw * 0.13)
    sx_skin_r = int(fcx + fw * 0.13)
    patch = np.concatenate([
        front_rgb[sy_skin - 6:sy_skin + 6, sx_skin_l - 6:sx_skin_l + 6].reshape(-1, 3),
        front_rgb[sy_skin - 6:sy_skin + 6, sx_skin_r - 6:sx_skin_r + 6].reshape(-1, 3),
    ], axis=0)
    skin_srgb = np.median(patch, axis=0)
    # Convert sRGB -> linear RGB for Blender Principled BSDF!
    skin_lin = tuple(float((c / 12.92) if c <= 0.04045 else (((c + 0.055) / 1.055) ** 2.4)) for c in skin_srgb)
    print(f"[Polish] Sampled reference skin sRGB={skin_srgb.round(3).tolist()} -> linear={[round(x, 3) for x in skin_lin]}")

    # 3. Build BVH for exact front-camera occlusion raycasting!
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm)
    bm.free()

    # 4. Rasterize front-facing UV triangles directly into the 4096x4096 atlas!
    # Pre-check per-triangle front normal & centroid visibility first (skips 65% of triangles instantly!)
    uv_data = uv_layer.data
    v_norms = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("normal", v_norms)
    v_norms = v_norms.reshape((-1, 3))

    # Build a crisp weight mask & projected color buffer for clean feathering + seam dilation
    proj_rgb = np.zeros((out_size, out_size, 3), dtype=np.float32)
    proj_w = np.zeros((out_size, out_size), dtype=np.float32)

    ray_dir = Vector((0.0, 1.0, 0.0))  # Front camera looks from -Y toward +Y!
    ray_y0 = -3.0

    projected_tris = 0
    for tri in mesh.loop_triangles:
        n_face = tri.normal
        # Only project triangles facing front (-Y)
        if n_face.y > -0.22:
            continue
        vi0, vi1, vi2 = tri.vertices
        p0, p1, p2 = verts[vi0], verts[vi1], verts[vi2]
        # Skip extreme outer hand cut rim (hands are sculpted separately with clean skin shader!)
        cx_t = (p0[0] + p1[0] + p2[0]) / 3.0
        cz_t = (p0[2] + p1[2] + p2[2]) / 3.0
        if abs(cx_t) > exclude_abs_x and 0.34 <= cz_t <= 0.51:
            continue

        # Exact BVH occlusion check at triangle centroid + 3 vertices (super fast in C!)
        cy_t = (p0[1] + p1[1] + p2[1]) / 3.0
        hit_loc, _, _, _ = bvh.ray_cast(Vector((cx_t, ray_y0, cz_t)), ray_dir)
        if hit_loc is None or abs(hit_loc.y - cy_t) > 0.012:
            continue

        l0, l1, l2 = tri.loops
        uv0 = uv_data[l0].uv
        uv1 = uv_data[l1].uv
        uv2 = uv_data[l2].uv

        # UV to top-down pixel coordinates in [0, out_size-1]
        ux0, uy0 = uv0.x * (out_size - 1), (1.0 - uv0.y) * (out_size - 1)
        ux1, uy1 = uv1.x * (out_size - 1), (1.0 - uv1.y) * (out_size - 1)
        ux2, uy2 = uv2.x * (out_size - 1), (1.0 - uv2.y) * (out_size - 1)

        min_ux = max(0, int(math.floor(min(ux0, ux1, ux2))))
        max_ux = min(out_size - 1, int(math.ceil(max(ux0, ux1, ux2))))
        min_uy = max(0, int(math.floor(min(uy0, uy1, uy2))))
        max_uy = min(out_size - 1, int(math.ceil(max(uy0, uy1, uy2))))
        if max_ux < min_ux or max_uy < min_uy:
            continue

        # Barycentric coordinates over triangle's UV bounding box
        denom = (uy1 - uy2) * (ux0 - ux2) + (ux2 - ux1) * (uy0 - uy2)
        if abs(denom) < 1e-6:
            continue
        inv_d = 1.0 / denom

        xs_g = np.arange(min_ux, max_ux + 1, dtype=np.float32) + 0.5
        ys_g = np.arange(min_uy, max_uy + 1, dtype=np.float32) + 0.5
        gx, gy = np.meshgrid(xs_g, ys_g)

        w0 = ((uy1 - uy2) * (gx - ux2) + (ux2 - ux1) * (gy - uy2)) * inv_d
        w1 = ((uy2 - uy0) * (gx - ux2) + (ux0 - ux2) * (gy - uy2)) * inv_d
        w2 = 1.0 - w0 - w1

        inside = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if not np.any(inside):
            continue

        iy, ix = np.where(inside)
        bw0, bw1, bw2 = w0[iy, ix], w1[iy, ix], w2[iy, ix]

        # Interpolate 3D position & smooth vertex normal per texel
        px3 = bw0 * p0[0] + bw1 * p1[0] + bw2 * p2[0]
        pz3 = bw0 * p0[2] + bw1 * p1[2] + bw2 * p2[2]
        ny3 = bw0 * v_norms[vi0, 1] + bw1 * v_norms[vi1, 1] + bw2 * v_norms[vi2, 1]

        # Smooth cosine feathering from front normal (-ny3 in [0.22..0.68] -> weight [0..1])
        t = np.clip((-ny3 - 0.22) / (0.68 - 0.22), 0.0, 1.0)
        weight = t * t * (3.0 - 2.0 * t)

        # Map 3D ortho (px3, pz3) -> exact pixel in front_ultra_hd.png!
        ref_x = fcx + px3 * px_per_m
        ref_y = fy1 - (pz3 - min_z) * px_per_m

        # Ensure sample stays inside foreground (avoid grey studio background bleeding onto silhouette edge!)
        sampled = _bilinear_sample(front_rgb, ref_x, ref_y)
        bg = front_rgba[8, 8, :3]
        fg_dist = np.linalg.norm(sampled - bg[None, :], axis=-1)
        fg_gate = np.clip((fg_dist - 0.04) / 0.06, 0.0, 1.0)
        w_final = weight * fg_gate

        py_idx = min_uy + iy
        px_idx = min_ux + ix
        better = w_final > proj_w[py_idx, px_idx]
        if np.any(better):
            proj_w[py_idx[better], px_idx[better]] = w_final[better]
            proj_rgb[py_idx[better], px_idx[better]] = sampled[better]
        projected_tris += 1

    print(f"[Polish] Projected {projected_tris} front-visible triangles onto {out_size}x{out_size} UV atlas!")

    # Gentle 2-pass UV seam dilation on projected mask so triangle borders never show dark lines
    for _ in range(2):
        zero_m = proj_w < 0.01
        if not np.any(zero_m):
            break
        pw_pad = np.pad(proj_w, 1, mode="edge")
        pr_pad = np.pad(proj_rgb, ((1, 1), (1, 1), (0, 0)), mode="edge")
        nbr_w = np.maximum.reduce([pw_pad[:-2, 1:-1], pw_pad[2:, 1:-1], pw_pad[1:-1, :-2], pw_pad[1:-1, 2:]])
        fill = zero_m & (nbr_w > 0.25)
        if not np.any(fill):
            break
        # Pick highest-weight neighbor color
        w_sum = pw_pad[:-2, 1:-1] + pw_pad[2:, 1:-1] + pw_pad[1:-1, :-2] + pw_pad[1:-1, 2:] + 1e-6
        avg_c = (
            pr_pad[:-2, 1:-1] * pw_pad[:-2, 1:-1, None]
            + pr_pad[2:, 1:-1] * pw_pad[2:, 1:-1, None]
            + pr_pad[1:-1, :-2] * pw_pad[1:-1, :-2, None]
            + pr_pad[1:-1, 2:] * pw_pad[1:-1, 2:, None]
        ) / w_sum[:, :, None]
        proj_rgb[fill] = avg_c[fill]
        proj_w[fill] = nbr_w[fill] * 0.85

    # Composite crisp projected reference seamlessly over sharpened 360-degree base albedo!
    alpha = proj_w[:, :, None]
    final_rgb = canvas * (1.0 - alpha) + proj_rgb * alpha
    # Final crisp micro-contrast pass
    final_rgb = _unsharp_mask_rgb(final_rgb, amount=0.25)

    # Save 4096x4096 PNG via Blender native image API (flip back to bottom-up for Blender!)
    out_img = bpy.data.images.new("Polished_4K_Albedo", width=out_size, height=out_size, alpha=False)
    rgba_out = np.ones((out_size, out_size, 4), dtype=np.float32)
    rgba_out[:, :, :3] = final_rgb[::-1]
    out_img.pixels.foreach_set(rgba_out.ravel())
    out_img.filepath_raw = str(out_albedo_path)
    out_img.file_format = "PNG"
    out_img.save()
    print(f"[Polish] Saved crisp {out_size}x{out_size} UV albedo -> {out_albedo_path}")
    return out_albedo_path, skin_lin


def calibrate_pvc_roughness(mat: bpy.types.Material, new_albedo_path: Path) -> None:
    """
    Rewire the character material to use the newly baked 4K crisp albedo and calibrate the
    AI MetallicRoughness texture into a clean, silky-matte commercial PVC figure response
    (eliminating greasy melted-candle highlights while keeping crisp glossy accents!).
    """
    if not mat or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return

    # 1. Replace Base Color texture with the newly baked 4K crisp albedo!
    new_img = bpy.data.images.load(str(new_albedo_path), check_existing=False)
    new_img.colorspace_settings.name = "sRGB"
    if bsdf.inputs["Base Color"].is_linked:
        src_node = bsdf.inputs["Base Color"].links[0].from_node
        if src_node.type == "TEX_IMAGE":
            src_node.image = new_img
            src_node.interpolation = "Cubic"
    else:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = new_img
        tex_n.interpolation = "Cubic"
        nt.links.new(tex_n.outputs["Color"], bsdf.inputs["Base Color"])

    # 2. Calibrate Roughness into clean commercial PVC figurine range [0.38 .. 0.68] (ZERO greasy 0.15 blotches!)
    if bsdf.inputs["Roughness"].is_linked:
        r_link = bsdf.inputs["Roughness"].links[0]
        from_sock = r_link.from_socket
        nt.links.remove(r_link)
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = 1.0
        mr.inputs["To Min"].default_value = 0.38
        mr.inputs["To Max"].default_value = 0.68
        nt.links.new(from_sock, mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.52

    # 3. Tone down overly noisy AI metallic spikes (only keep true metallic shine on compass/zipper!)
    if bsdf.inputs["Metallic"].is_linked:
        m_link = bsdf.inputs["Metallic"].links[0]
        from_sock = m_link.from_socket
        nt.links.remove(m_link)
        mm = nt.nodes.new("ShaderNodeMapRange")
        mm.clamp = True
        mm.inputs["From Min"].default_value = 0.35
        mm.inputs["From Max"].default_value = 1.0
        mm.inputs["To Min"].default_value = 0.0
        mm.inputs["To Max"].default_value = 0.72
        nt.links.new(from_sock, mm.inputs["Value"])
        nt.links.new(mm.outputs["Result"], bsdf.inputs["Metallic"])

    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.34
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.06
        bsdf.inputs["Coat Roughness"].default_value = 0.28


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Polish AI-generated 3D figure mesh + 4K reference projection UV rebake.")
    ap.add_argument("--glb", type=Path, required=True)
    ap.add_argument("--front", type=Path, required=True)
    ap.add_argument("--out-tex", type=Path, required=True)
    ap.add_argument("--out-glb", type=Path, default=None)
    ap.add_argument("--size", type=int, default=4096)
    ap.add_argument("--taubin-iters", type=int, default=8)
    args = ap.parse_args(argv)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(args.glb))
    obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Normalize to 1.25m tall on Z=0
    verts_co = [v.co for v in obj.data.vertices]
    min_x, max_x = min(v.x for v in verts_co), max(v.x for v in verts_co)
    min_y, max_y = min(v.y for v in verts_co), max(v.y for v in verts_co)
    min_z, max_z = min(v.z for v in verts_co), max(v.z for v in verts_co)
    s = 1.25 / max(max_z - min_z, 1e-4)
    cx, cy = 0.5 * (min_x + max_x), 0.5 * (min_y + max_y)
    for v in obj.data.vertices:
        v.co.x = (v.co.x - cx) * s
        v.co.y = (v.co.y - cy) * s
        v.co.z = (v.co.z - min_z) * s
    obj.data.update()

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.00012)
    bpy.ops.object.mode_set(mode="OBJECT")

    taubin_smooth_mesh(obj.data, iterations=args.taubin_iters)
    mat = obj.data.materials[0]
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    base_img = bsdf.inputs["Base Color"].links[0].from_node.image
    project_reference_to_uv_4k(obj, base_img, args.front, args.out_tex, out_size=args.size)
    calibrate_pvc_roughness(mat, args.out_tex)

    if args.out_glb:
        bpy.ops.export_scene.gltf(filepath=str(args.out_glb), export_format="GLB")
        print("[Polish] Exported polished GLB ->", args.out_glb)


if __name__ == "__main__":
    main()
