"""Multi-view masked projective facade texture reconstruction & pluggable texture modeling."""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from .config import TEXTURES_DIR
from .geometry import effective_camera_params, project_points
from .models import BuildingPrism, CameraCapture, FacadeInfo
from .segmentation import has_yolo_building_mask, load_cached_mask


class FacadeTextureModel:
    """
    Base hook for pluggable facade texture modeling algorithms.
    Future algorithms (e.g., procedural window/floor symmetry synthesis, diffusion inpainting,
    neural PBR material estimation) can subclass this and override `refine_facade`.
    """

    def refine_facade(
        self,
        raw_rgb: np.ndarray,
        coverage_mask: np.ndarray,
        facade: FacadeInfo,
        building_height: float,
    ) -> np.ndarray:
        """
        Fill unmapped/occluded holes (where vegetation/cars blocked the facade) using
        architectural bilateral inpainting + median wall color fallback.
        """
        out = raw_rgb.copy()
        valid = coverage_mask > 0.05
        if not np.any(valid):
            # Default clean architectural plaster when facade had zero visible views
            out[:, :] = (205, 200, 192)
            return out

        holes = (~valid).astype(np.uint8) * 255
        if np.any(holes > 0):
            # Fill large unmapped regions with median facade tone, then Telea inpaint for smooth transitions
            med_color = np.median(out[valid], axis=0).astype(np.uint8)
            inpainted = cv2.inpaint(out, holes, inpaintRadius=7, flags=cv2.INPAINT_TELEA)
            # Blend far-from-valid holes slightly toward median color to prevent smearing artifacts
            dist_from_valid = cv2.distanceTransform(holes, cv2.DIST_L2, 3)
            alpha = np.clip(dist_from_valid / 48.0, 0.0, 0.75)[:, :, None]
            out_f = inpainted.astype(np.float32) * (1.0 - alpha) + med_color.astype(np.float32) * alpha
            out = np.where(valid[:, :, None], out, np.clip(out_f, 0, 255).astype(np.uint8))

        return out


default_texture_model = FacadeTextureModel()


def reconstruct_building_facades(
    building: BuildingPrism,
    cameras_by_id: Dict[str, CameraCapture],
    tex_height: int = 512,
    texture_model: FacadeTextureModel = default_texture_model,
) -> BuildingPrism:
    """
    Reconstruct orthographic facade textures for every wall of a 3D OSM building prism
    by back-projecting each facade texel into all observing street-view cameras,
    strictly masked by the YOLO26 building mask (excluding vegetation, cars, sky, people).
    Also composes a combined horizontal UV facade atlas PNG for the 2D & 3D viewers.
    """
    b_dir = TEXTURES_DIR / building.id
    b_dir.mkdir(parents=True, exist_ok=True)

    # Preload observing images & masks
    cam_cache: List[Tuple[CameraCapture, Dict[str, float], np.ndarray, Optional[np.ndarray]]] = []
    for cid in building.observing_camera_ids:
        cam = cameras_by_id.get(cid)
        if cam is None or not has_yolo_building_mask(cam):
            continue
        img_bgr = cv2.imread(cam.image_path, cv2.IMREAD_COLOR)
        if img_bgr is None:
            continue
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        mask = load_cached_mask(cam.id)
        params = effective_camera_params(cam)
        params["width"] = float(img_rgb.shape[1])
        params["height"] = float(img_rgb.shape[0])
        cam_cache.append((cam, params, img_rgb, mask))

    bh = max(3.0, float(building.height))
    atlas_strips: List[np.ndarray] = []

    for fac in building.facades:
        aspect = max(0.25, min(4.0, fac.length / bh))
        tex_w = max(64, min(1024, int(round(tex_height * aspect))))
        tex_h = max(64, int(tex_height))

        # Generate 3D grid of points on this facade wall
        # u_grid: 0..1 along p0 -> p1; v_grid: 0 (top y=bh) -> 1 (bottom y=0)
        us = np.linspace(0.0, 1.0, tex_w, dtype=np.float64)
        vs = np.linspace(1.0, 0.0, tex_h, dtype=np.float64)
        uu, vv = np.meshgrid(us, vs)

        wx = fac.p0[0] + uu * (fac.p1[0] - fac.p0[0])
        wy = vv * bh
        wz = fac.p0[1] + uu * (fac.p1[1] - fac.p0[1])
        pts_3d = np.stack([wx, wy, wz], axis=-1).reshape(-1, 3)

        accum_rgb = np.zeros((tex_h * tex_w, 3), dtype=np.float64)
        accum_w = np.zeros((tex_h * tex_w,), dtype=np.float64)
        contributing_cams: List[str] = []

        mx = 0.5 * (fac.p0[0] + fac.p1[0])
        mz = 0.5 * (fac.p0[1] + fac.p1[1])

        for cam, params, img_rgb, mask in cam_cache:
            # Check camera is in front of facade normal
            to_cam_x = params["x"] - mx
            to_cam_z = params["z"] - mz
            dist_2d = math.hypot(to_cam_x, to_cam_z)
            if dist_2d < 0.5:
                continue
            cos_inc = (to_cam_x * fac.normal[0] + to_cam_z * fac.normal[1]) / dist_2d
            if cos_inc <= 0.12:
                continue

            uv, depth = project_points(pts_3d, params)
            im_h, im_w = img_rgb.shape[:2]
            u_px = uv[:, 0]
            v_px = uv[:, 1]

            in_bounds = (
                (depth > 0.5)
                & (u_px >= 1.0)
                & (u_px < im_w - 2.0)
                & (v_px >= 1.0)
                & (v_px < im_h - 2.0)
            )
            if not np.any(in_bounds):
                continue

            map_x = u_px.astype(np.float32).reshape(tex_h, tex_w)
            map_y = v_px.astype(np.float32).reshape(tex_h, tex_w)

            sampled_rgb = cv2.remap(
                img_rgb,
                map_x,
                map_y,
                interpolation=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
            ).reshape(-1, 3)

            if mask is not None:
                sampled_m = cv2.remap(
                    mask,
                    map_x,
                    map_y,
                    interpolation=cv2.INTER_NEAREST,
                    borderMode=cv2.BORDER_CONSTANT,
                ).reshape(-1)
                is_building = in_bounds & (sampled_m > 127)
            else:
                is_building = in_bounds

            if not np.any(is_building):
                continue

            keep_idx = np.where(is_building)[0]
            keep_rgb = sampled_rgb[keep_idx].astype(np.float64)
            keep_depth = np.maximum(2.0, depth[keep_idx])

            # Weight strongly by viewing angle (cos_inc^2) and proximity (1/depth)
            # Also feather slightly near image borders
            w_val = (cos_inc * cos_inc) / keep_depth
            accum_rgb[keep_idx] += keep_rgb * w_val[:, None]
            accum_w[keep_idx] += w_val
            contributing_cams.append(cam.id)

        coverage_2d = (accum_w > 1e-6).astype(np.float32).reshape(tex_h, tex_w)
        safe_w = np.where(accum_w > 1e-6, accum_w, 1.0)[:, None]
        raw_rgb = np.clip(accum_rgb / safe_w, 0, 255).astype(np.uint8).reshape(tex_h, tex_w, 3)

        refined_rgb = texture_model.refine_facade(raw_rgb, coverage_2d, fac, bh)

        fac_file = b_dir / f"facade_{fac.index}.jpg"
        cv2.imwrite(
            str(fac_file),
            cv2.cvtColor(refined_rgb, cv2.COLOR_RGB2BGR),
            [int(cv2.IMWRITE_JPEG_QUALITY), 92],
        )

        fac.texture_url = f"/api/buildings/{building.id}/facade/{fac.index}.jpg"
        fac.coverage = round(float(np.mean(coverage_2d)), 4)
        fac.source_camera_ids = contributing_cams

        # Add labeled strip for combined atlas preview
        strip = cv2.resize(refined_rgb, (max(96, int(256 * aspect)), 256), interpolation=cv2.INTER_AREA)
        atlas_strips.append(strip)

    if atlas_strips:
        # Compose horizontal atlas with 4px separators
        sep = np.full((256, 4, 3), 30, dtype=np.uint8)
        parts: List[np.ndarray] = []
        for i, st in enumerate(atlas_strips):
            if i > 0:
                parts.append(sep)
            parts.append(st)
        atlas_rgb = np.concatenate(parts, axis=1)
        atlas_file = b_dir / "atlas.jpg"
        cv2.imwrite(
            str(atlas_file),
            cv2.cvtColor(atlas_rgb, cv2.COLOR_RGB2BGR),
            [int(cv2.IMWRITE_JPEG_QUALITY), 90],
        )
        building.atlas_url = f"/api/buildings/{building.id}/atlas.jpg"

    building.status = "reconstructed"
    return building
