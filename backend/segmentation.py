"""YOLO26 (Semantic & Instance) street-view segmentation engine with OpenCV fallback."""
from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Dict, Optional, Tuple

import cv2
import numpy as np

from .config import MASKS_DIR
from .models import CameraCapture

logger = logging.getLogger(__name__)

# Cityscapes 19-class semantic labels (used by Ultralytics yolo26*-sem.pt)
CITYSCAPES_CLASSES = {
    0: ("road", (128, 64, 128)),
    1: ("sidewalk", (244, 35, 232)),
    2: ("building", (70, 130, 180)),
    3: ("wall", (102, 102, 156)),
    4: ("fence", (190, 153, 153)),
    5: ("pole", (153, 153, 153)),
    6: ("traffic_light", (250, 170, 30)),
    7: ("traffic_sign", (220, 220, 0)),
    8: ("vegetation", (76, 175, 80)),
    9: ("terrain", (152, 251, 152)),
    10: ("sky", (135, 206, 235)),
    11: ("person", (220, 20, 60)),
    12: ("rider", (255, 0, 0)),
    13: ("car", (0, 0, 142)),
    14: ("truck", (0, 0, 70)),
    15: ("bus", (0, 60, 100)),
    16: ("train", (0, 80, 100)),
    17: ("motorcycle", (0, 0, 230)),
    18: ("bicycle", (119, 11, 32)),
}

CITYSCAPES_BUILDING_IDS = {2, 3}  # building, wall
COCO_OCCLUDER_NAMES = {
    "person", "bicycle", "car", "motorcycle", "bus", "train", "truck",
    "traffic light", "fire hydrant", "stop sign", "parking meter", "bench",
    "potted plant", "umbrella", "handbag",
}


class YOLO26Segmenter:
    """
    Thread-safe street-view building segmenter supporting:
    1. Ultralytics YOLO26 Semantic Segmentation (yolo26n-sem.pt, yolo26s-sem.pt, yolo26m-sem.pt)
       pretrained on Cityscapes (directly segments building vs vegetation/sky/road/cars).
    2. Ultralytics YOLO26 Instance Segmentation (yolo26n-seg.pt, yolo26s-seg.pt)
       combined with sky/vegetation removal to isolate building pixels.
    3. Fast OpenCV sky+vegetation+road heuristic fallback when Ultralytics/weights are unavailable.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._model = None
        self._model_name: Optional[str] = None
        self._backend_label: str = "Uninitialized"
        self._failed_models: Dict[str, str] = {}

    @property
    def backend_label(self) -> str:
        return self._backend_label

    def _ensure_model(self, model_name: str) -> Optional[object]:
        with self._lock:
            if self._model is not None and self._model_name == model_name:
                return self._model
            if model_name in self._failed_models:
                self._backend_label = "OpenCV Sky/Veg Heuristic (YOLO26 fallback)"
                return None

            try:
                from ultralytics import YOLO  # type: ignore

                logger.info("Loading Ultralytics YOLO26 model: %s", model_name)
                model = YOLO(model_name)
                self._model = model
                self._model_name = model_name
                mode = "Cityscapes Semantic" if "-sem" in model_name else "COCO Instance"
                self._backend_label = f"YOLO26 ({model_name} · {mode})"
                return self._model
            except Exception as exc:
                logger.warning(
                    "Could not load YOLO26 model '%s' (%s). Falling back to OpenCV heuristic.",
                    model_name,
                    exc,
                )
                self._failed_models[model_name] = str(exc)
                self._model = None
                self._model_name = None
                self._backend_label = "OpenCV Sky/Veg Heuristic (YOLO26 fallback)"
                return None

    def segment_camera(
        self,
        cam: CameraCapture,
        model_name: str = "yolo26s-sem.pt",
        force: bool = False,
    ) -> Tuple[np.ndarray, float, str]:
        """
        Segment a camera's street-view image into a binary building mask (uint8 0/255).
        Saves mask PNG and RGBA overlay PNG into MASKS_DIR.
        Returns (building_mask, building_pixel_ratio, backend_label).
        """
        mask_path = MASKS_DIR / f"{cam.id}_mask.png"
        overlay_path = MASKS_DIR / f"{cam.id}_overlay.png"

        backend_path = MASKS_DIR / f"{cam.id}_backend.txt"
        # Camera ids (e.g. 0000_osm_123) repeat across capture runs, so a cached mask is
        # only valid if it is newer than the image and was produced by the same model.
        cache_ok = (
            mask_path.exists() and overlay_path.exists() and backend_path.exists()
            and Path(cam.image_path).exists()
            and mask_path.stat().st_mtime >= Path(cam.image_path).stat().st_mtime
            and f"({model_name} " in backend_path.read_text(encoding="utf-8")
        )
        if not force and cache_ok:
            mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
            if mask is not None and mask.size > 0:
                ratio = float(np.mean(mask > 127))
                cam.segmented = True
                cam.building_pixel_ratio = round(ratio, 4)
                cam.mask_url = f"/api/cameras/{cam.id}/mask"
                cam.overlay_url = f"/api/cameras/{cam.id}/overlay"
                cam.segmentation_backend = backend_path.read_text(encoding="utf-8").strip()
                return mask, ratio, cam.segmentation_backend

        img_bgr = cv2.imread(cam.image_path, cv2.IMREAD_COLOR)
        if img_bgr is None:
            raise FileNotFoundError(f"Could not read image: {cam.image_path}")

        h, w = img_bgr.shape[:2]
        model = self._ensure_model(model_name)

        building_mask: Optional[np.ndarray] = None
        overlay_rgba: Optional[np.ndarray] = None

        if model is not None:
            try:
                if "-sem" in model_name:
                    building_mask, overlay_rgba = self._run_yolo26_semantic(model, img_bgr)
                else:
                    building_mask, overlay_rgba = self._run_yolo26_instance(model, img_bgr)
            except Exception as exc:
                logger.warning("YOLO26 inference failed on %s (%s), using fallback.", cam.id, exc)
                building_mask = None

        if building_mask is None or overlay_rgba is None:
            building_mask, overlay_rgba = self._run_heuristic_segmentation(img_bgr)
            backend_used = "OpenCV Sky/Veg Heuristic (YOLO26 fallback)"
        else:
            backend_used = self._backend_label

        # Clean small noise specks while preserving sharp rooflines
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        building_mask = cv2.morphologyEx(building_mask, cv2.MORPH_OPEN, kernel)
        building_mask = cv2.morphologyEx(building_mask, cv2.MORPH_CLOSE, kernel)

        cv2.imwrite(str(mask_path), building_mask)
        backend_path.write_text(backend_used, encoding="utf-8")
        # OpenCV writes BGRA; convert RGBA -> BGRA for PNG output
        overlay_bgra = cv2.cvtColor(overlay_rgba, cv2.COLOR_RGBA2BGRA)
        cv2.imwrite(str(overlay_path), overlay_bgra)

        ratio = float(np.mean(building_mask > 127))
        cam.segmented = True
        cam.segmentation_backend = backend_used
        cam.building_pixel_ratio = round(ratio, 4)
        cam.mask_url = f"/api/cameras/{cam.id}/mask"
        cam.overlay_url = f"/api/cameras/{cam.id}/overlay"
        cam.width = w
        cam.height = h
        return building_mask, ratio, backend_used

    def _run_yolo26_semantic(
        self, model: object, img_bgr: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Run Ultralytics YOLO26 semantic segmentation (Cityscapes) and extract building mask."""
        h, w = img_bgr.shape[:2]
        results = model.predict(img_bgr, verbose=False)  # type: ignore[attr-defined]
        res = results[0]

        class_map: Optional[np.ndarray] = None
        # Ultralytics semantic segmentation result exposes dense class map via .sem or .masks
        if getattr(res, "semantic_mask", None) is not None:
            sem_data = res.semantic_mask.data
            arr = sem_data.cpu().numpy() if hasattr(sem_data, "cpu") else np.asarray(sem_data)
            if arr.ndim == 3:
                arr = arr[0]
            class_map = cv2.resize(arr.astype(np.int32), (w, h), interpolation=cv2.INTER_NEAREST)
        elif hasattr(res, "sem") and res.sem is not None:
            sem_data = res.sem.data if hasattr(res.sem, "data") else res.sem
            arr = sem_data.cpu().numpy() if hasattr(sem_data, "cpu") else np.asarray(sem_data)
            if arr.ndim == 3:
                arr = arr[0]
            class_map = cv2.resize(arr.astype(np.int32), (w, h), interpolation=cv2.INTER_NEAREST)
        elif hasattr(res, "masks") and res.masks is not None and res.boxes is not None:
            class_map = np.full((h, w), 10, dtype=np.int32)
            masks_np = res.masks.data.cpu().numpy()
            cls_np = res.boxes.cls.cpu().numpy().astype(int)
            for m, cid in zip(masks_np, cls_np):
                m_rs = cv2.resize(m, (w, h), interpolation=cv2.INTER_NEAREST) > 0.5
                class_map[m_rs] = cid

        if class_map is None:
            raise RuntimeError("YOLO26 semantic model returned no dense class map.")

        bmask = np.isin(class_map, list(CITYSCAPES_BUILDING_IDS)).astype(np.uint8) * 255
        overlay = np.zeros((h, w, 4), dtype=np.uint8)
        for cid, (_name, rgb) in CITYSCAPES_CLASSES.items():
            sel = class_map == cid
            if not np.any(sel):
                continue
            alpha = 155 if cid in CITYSCAPES_BUILDING_IDS else 120
            overlay[sel] = (rgb[0], rgb[1], rgb[2], alpha)
        return bmask, overlay

    def _run_yolo26_instance(
        self, model: object, img_bgr: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Run YOLO26 COCO instance segmentation to mask dynamic occluders + sky/veg heuristic."""
        h, w = img_bgr.shape[:2]
        base_bmask, overlay = self._run_heuristic_segmentation(img_bgr)
        results = model.predict(img_bgr, verbose=False)  # type: ignore[attr-defined]
        res = results[0]
        if res.masks is not None and res.boxes is not None:
            names = res.names or {}
            masks_np = res.masks.data.cpu().numpy()
            cls_np = res.boxes.cls.cpu().numpy().astype(int)
            for m, cid in zip(masks_np, cls_np):
                cname = str(names.get(cid, "")).lower()
                if cname in COCO_OCCLUDER_NAMES:
                    m_rs = cv2.resize(m, (w, h), interpolation=cv2.INTER_NEAREST) > 0.5
                    base_bmask[m_rs] = 0
                    overlay[m_rs] = (220, 50, 70, 150)
        return base_bmask, overlay

    def _run_heuristic_segmentation(
        self, img_bgr: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Fast, deterministic street-view segmentation separating:
        - Sky (bright blue/cyan/overcast connected to top border)
        - Vegetation (excess green + HSV foliage)
        - Road / Ground (lower dark neutral region)
        - Building (remaining architectural facade pixels)
        """
        h, w = img_bgr.shape[:2]
        b, g, r = cv2.split(img_bgr.astype(np.float32))
        hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
        hue, sat, val = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]

        # 1. Vegetation: excess green & HSV green foliage
        exg = 2.0 * g - r - b
        veg = ((exg > 22.0) & (g > 45.0)) | (
            (hue >= 32) & (hue <= 92) & (sat >= 42) & (val >= 35)
        )
        # Also include dark tree trunks directly beneath foliage
        veg_u8 = veg.astype(np.uint8) * 255
        veg_u8 = cv2.dilate(veg_u8, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
        veg = veg_u8 > 0

        # 2. Sky: high brightness & blue dominance or low saturation in upper portion
        blue_sky = (b > r + 14.0) & (b > 130.0) & (val > 140)
        bright_overcast = (sat < 38) & (val > 218)
        sky_cand = (blue_sky | bright_overcast).astype(np.uint8)
        # Keep sky components connected to the top 15% of the image
        num_labels, labels = cv2.connectedComponents(sky_cand)
        top_labels = set(np.unique(labels[: max(1, int(h * 0.12)), :])) - {0}
        sky = np.isin(labels, list(top_labels))

        # 3. Road / Ground: bottom neutral low-saturation region connected to bottom border
        y_grid = np.linspace(0.0, 1.0, h)[:, None]
        road_cand = (
            (y_grid > 0.54)
            & (sat < 48)
            & (val < 138)
            & (~veg)
            & (~sky)
        ).astype(np.uint8)
        _, r_labels = cv2.connectedComponents(road_cand)
        bot_labels = set(np.unique(r_labels[int(h * 0.90) :, :])) - {0}
        road = np.isin(r_labels, list(bot_labels))

        # 4. Building = everything else
        building = (~sky) & (~veg) & (~road)
        bmask = building.astype(np.uint8) * 255

        # Build crisp RGBA semantic overlay
        overlay = np.zeros((h, w, 4), dtype=np.uint8)
        overlay[building] = (56, 148, 224, 130)    # architectural cyan-blue
        overlay[veg] = (62, 184, 88, 165)          # vegetation green (excluded)
        overlay[sky] = (145, 205, 240, 85)         # sky light blue (excluded)
        overlay[road] = (128, 86, 136, 115)        # road muted plum (excluded)
        return bmask, overlay


def load_cached_mask(cam_id: str) -> Optional[np.ndarray]:
    p = MASKS_DIR / f"{cam_id}_mask.png"
    if not p.exists():
        return None
    return cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)


def has_yolo_building_mask(cam: CameraCapture) -> bool:
    """Only trust YOLO Cityscapes building-class masks for fitting geometry and appearance."""
    return bool(
        cam.segmentation_backend
        and cam.segmentation_backend.startswith("YOLO26 (")
        and "Cityscapes Semantic" in cam.segmentation_backend
    )


segmenter = YOLO26Segmenter()
