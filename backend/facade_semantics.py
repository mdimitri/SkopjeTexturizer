"""Tiled semantic facade parsing via SegFormer fine-tuned on CMP Facades.

Provides dense per-pixel probability maps for architectural elements
(window, balcony, door, shop, wall/facade, background) on rectified wall
canvases. Uses overlapping physical-scale tiles on wide/tall facades so small
openings remain sharp instead of being squashed into a single 128x128 grid.
"""

from __future__ import annotations

from dataclasses import dataclass
import logging
import math
import threading

import cv2
import numpy as np

logger = logging.getLogger(__name__)

DEFAULT_MODEL_ID = "Xpitfire/segformer-finetuned-segments-cmp-facade"

# Label indices for Xpitfire/segformer-finetuned-segments-cmp-facade:
# 0:unknown, 1:background, 2:facade, 3:window, 4:door, 5:cornice, 6:sill,
# 7:balcony, 8:blind, 9:molding, 10:deco, 11:pillar, 12:shop
_BG_IDS = (0, 1)
_WALL_IDS = (2, 5, 9, 10, 11)
_PILLAR_IDS = (11,)
_CORNICE_IDS = (5, 9)
_WINDOW_IDS = (3, 6, 8)
_DOOR_IDS = (4,)
_BALCONY_IDS = (7,)
_SHOP_IDS = (12,)


@dataclass
class SemanticFacadeMap:
    """Per-pixel semantic class probabilities in [0, 1] aligned to the rectified wall."""

    window_prob: np.ndarray
    balcony_prob: np.ndarray
    door_prob: np.ndarray
    shop_prob: np.ndarray
    wall_prob: np.ndarray
    bg_prob: np.ndarray
    pillar_prob: np.ndarray | None = None
    cornice_prob: np.ndarray | None = None

    @property
    def opening_prob(self) -> np.ndarray:
        return np.clip(
            self.window_prob + self.balcony_prob + self.door_prob + self.shop_prob,
            0.0, 1.0,
        )


class _SegFormerFacadeParser:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._processor = None
        self._model = None
        self._device = "cpu"
        self._failed = False

    def _ensure_loaded(self, model_id: str = DEFAULT_MODEL_ID) -> bool:
        if self._model is not None:
            return True
        if self._failed:
            return False
        with self._lock:
            if self._model is not None:
                return True
            if self._failed:
                return False
            try:
                import torch
                from transformers import AutoImageProcessor, SegformerForSemanticSegmentation

                self._device = "cuda" if torch.cuda.is_available() else "cpu"
                # Prefer local cache when offline, otherwise download once cleanly.
                try:
                    proc = AutoImageProcessor.from_pretrained(model_id, local_files_only=True)
                    mod = SegformerForSemanticSegmentation.from_pretrained(model_id, local_files_only=True)
                except Exception:
                    proc = AutoImageProcessor.from_pretrained(model_id)
                    mod = SegformerForSemanticSegmentation.from_pretrained(model_id)
                self._processor = proc
                self._model = mod.to(self._device).eval()
                logger.info("Loaded semantic facade parser %s on %s", model_id, self._device)
                return True
            except Exception as exc:
                logger.warning("Semantic facade parser unavailable (%s); v2 will use classical cues.", exc)
                self._failed = True
                return False

    def _infer_tile(self, rgb_u8: np.ndarray) -> np.ndarray:
        """Run one SegFormer forward pass; returns (13, H, W) float32 probabilities."""
        import torch
        import torch.nn.functional as F
        from PIL import Image

        h, w = rgb_u8.shape[:2]
        pil = Image.fromarray(rgb_u8)
        with self._lock, torch.no_grad():
            inputs = self._processor(images=pil, return_tensors="pt").to(self._device)
            logits = self._model(**inputs).logits
            up = F.interpolate(logits, size=(h, w), mode="bilinear", align_corners=False)
            probs = torch.softmax(up, dim=1)[0].detach().cpu().numpy().astype(np.float32)
        return probs

    def parse(
        self,
        rgb: np.ndarray,
        visible_mask: np.ndarray,
        wall_width_m: float,
        wall_height_m: float,
    ) -> SemanticFacadeMap | None:
        """Run aspect-aware tiled SegFormer-CMP inference over a rectified wall image."""
        if not self._ensure_loaded():
            return None

        h, w = visible_mask.shape
        if h < 16 or w < 16 or not visible_mask.any():
            return None

        # Smoothly inpaint unobserved holes (trees/cars/poles) before SegFormer so sharp
        # mask edges don't create false window detections or cut real openings in half.
        rgb_u8 = np.clip(np.rint(rgb), 0, 255).astype(np.uint8)
        if not visible_mask.all():
            hole_mask = (~visible_mask).astype(np.uint8) * 255
            # For small/medium gaps (<55% missing), Telea inpainting preserves horizontal/vertical
            # wall continuity; for huge occluded areas, blend with median wall color.
            if float(visible_mask.mean()) >= 0.30:
                rgb_u8 = cv2.inpaint(rgb_u8, hole_mask, inpaintRadius=5, flags=cv2.INPAINT_TELEA)
            else:
                fill = np.median(rgb_u8[visible_mask], axis=0).astype(np.uint8)
                rgb_u8 = rgb_u8.copy()
                rgb_u8[~visible_mask] = fill

        # Multi-scale inference: always run 1 global full-facade pass (preserves ground-to-roof
        # architectural context), and on wide/tall facades (>22m) fuse with overlapping high-res
        # horizontal/vertical tiles so small openings remain crisp.
        global_probs = self._infer_tile(rgb_u8)
        nx = max(1, min(8, int(math.ceil(wall_width_m / 20.0))))
        ny = max(1, min(3, int(math.ceil(wall_height_m / 26.0))))

        if nx == 1 and ny == 1:
            probs = global_probs
        else:
            probs_acc = np.zeros((13, h, w), dtype=np.float32)
            weight_acc = np.zeros((h, w), dtype=np.float32)

            def tile_spans(total: int, count: int) -> list[tuple[int, int]]:
                if count <= 1:
                    return [(0, total)]
                step = total / float(count)
                ov = int(round(0.24 * step))
                spans = []
                for i in range(count):
                    a = max(0, int(round(i * step)) - (ov if i > 0 else 0))
                    b = min(total, int(round((i + 1) * step)) + (ov if i < count - 1 else 0))
                    spans.append((a, b))
                return spans

            xs = tile_spans(w, nx)
            ys = tile_spans(h, ny)
            for y0, y1 in ys:
                th = y1 - y0
                wy = np.hanning(th + 2)[1:-1].astype(np.float32) if ny > 1 else np.ones(th, dtype=np.float32)
                wy = np.maximum(wy, 0.15)
                for x0, x1 in xs:
                    tw = x1 - x0
                    if th < 16 or tw < 16:
                        continue
                    if float(visible_mask[y0:y1, x0:x1].mean()) < 0.04:
                        continue
                    wx = np.hanning(tw + 2)[1:-1].astype(np.float32) if nx > 1 else np.ones(tw, dtype=np.float32)
                    wx = np.maximum(wx, 0.15)
                    w2d = wy[:, None] * wx[None, :]
                    tile_probs = self._infer_tile(rgb_u8[y0:y1, x0:x1])
                    probs_acc[:, y0:y1, x0:x1] += tile_probs * w2d[None, :, :]
                    weight_acc[y0:y1, x0:x1] += w2d

            valid = weight_acc > 1e-6
            tiled_probs = np.zeros((13, h, w), dtype=np.float32)
            tiled_probs[:, valid] = probs_acc[:, valid] / weight_acc[None, valid]
            # Fuse global architectural context (45%) + fine tiled detail (55%).
            probs = np.where(valid[None, :, :], 0.45 * global_probs + 0.55 * tiled_probs, global_probs)

        def sum_classes(ids: tuple[int, ...]) -> np.ndarray:
            out = np.zeros((h, w), dtype=np.float32)
            for cid in ids:
                if cid < probs.shape[0]:
                    out += probs[cid]
            return np.where(visible_mask, out, 0.0)

        return SemanticFacadeMap(
            window_prob=sum_classes(_WINDOW_IDS),
            balcony_prob=sum_classes(_BALCONY_IDS),
            door_prob=sum_classes(_DOOR_IDS),
            shop_prob=sum_classes(_SHOP_IDS),
            wall_prob=sum_classes(_WALL_IDS),
            bg_prob=sum_classes(_BG_IDS),
            pillar_prob=sum_classes(_PILLAR_IDS),
            cornice_prob=sum_classes(_CORNICE_IDS),
        )


_parser = _SegFormerFacadeParser()


class _SAM2Refiner:
    """Lazy-loaded Ultralytics SAM 2.1 refiner for pixel-exact irregular opening masks."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._model = None
        self._failed = False

    def _ensure_loaded(self) -> bool:
        if self._model is not None:
            return True
        if self._failed:
            return False
        with self._lock:
            if self._model is not None:
                return True
            if self._failed:
                return False
            try:
                from ultralytics import SAM

                self._model = SAM("sam2.1_b.pt")
                logger.info("Loaded SAM 2.1 base refiner for irregular facade openings.")
                return True
            except Exception as exc:
                logger.warning("SAM 2.1 refiner unavailable (%s); using gradient snapping.", exc)
                self._failed = True
                return False

    def refine_boxes(
        self,
        rgb: np.ndarray,
        boxes_xyxy: list[tuple[int, int, int, int]],
    ) -> list[tuple[int, int, int, int]]:
        """Refine coarse semantic bounding boxes into tight SAM 2.1 mask boxes."""
        if not boxes_xyxy or not self._ensure_loaded():
            return boxes_xyxy
        h, w = rgb.shape[:2]
        bgr = cv2.cvtColor(np.clip(np.rint(rgb), 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
        try:
            with self._lock:
                res = self._model.predict(bgr, bboxes=boxes_xyxy, verbose=False)[0]
            if res.masks is None or res.masks.data is None:
                return boxes_xyxy
            masks = res.masks.data.cpu().numpy()
            refined = []
            for box, mask in zip(boxes_xyxy, masks):
                m = cv2.resize(mask.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST) > 0
                ys, xs = np.nonzero(m)
                if ys.size >= 16:
                    nx0, ny0, nx1, ny1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
                    # Guard against SAM expanding into the whole wall; keep within 1.45x of prompt box.
                    bw, bh = max(1, box[2] - box[0]), max(1, box[3] - box[1])
                    if (nx1 - nx0) <= 1.45 * bw and (ny1 - ny0) <= 1.45 * bh:
                        refined.append((nx0, ny0, nx1, ny1))
                        continue
                refined.append(box)
            return refined
        except Exception as exc:
            logger.warning("SAM 2.1 refinement failed (%s); keeping original boxes.", exc)
            return boxes_xyxy


_sam_refiner = _SAM2Refiner()


def parse_facade_semantics(
    rgb: np.ndarray,
    visible_mask: np.ndarray,
    wall_width_m: float,
    wall_height_m: float,
) -> SemanticFacadeMap | None:
    """Return dense tiled semantic facade probabilities, or None if unavailable."""
    return _parser.parse(rgb, visible_mask, wall_width_m, wall_height_m)


def refine_opening_boxes_sam2(
    rgb: np.ndarray,
    boxes_xyxy: list[tuple[int, int, int, int]],
) -> list[tuple[int, int, int, int]]:
    """Snap coarse semantic boxes to exact SAM 2.1 object boundaries."""
    return _sam_refiner.refine_boxes(rgb, boxes_xyxy)


def foliage_mask(rgb, sem=None):
    """Separate green paint from textured leaves on a rectified image."""
    r, g, b = np.moveaxis(rgb.astype(np.float32), -1, 0)
    y = (r + 2*g + b) / 4
    residual = y - cv2.GaussianBlur(y, (5, 5), 1.2)
    rough = cv2.blur(residual**2, (7, 7)) - cv2.blur(residual, (7, 7))**2 >= 18**2
    reject = rough | ((g-r >= 24) & (g-b >= 30))
    if sem is not None:
        reject |= sem.bg_prob >= .35
        reject &= rough | (sem.wall_prob < .35)
    return (2*g-r-b >= 16) & reject
