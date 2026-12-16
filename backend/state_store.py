"""Workspace state container and Save / Restore / Clear persistence."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import SESSIONS_DIR, default_data_dir
from .geometry import LocalProjection, apply_visibility_links, compute_visibility_links
from .models import BuildingPrism, CameraCapture


class WorkspaceState:
    """Holds live cameras, OSM buildings, local projection, and dataset metadata."""

    def __init__(self) -> None:
        self.data_dir: str = default_data_dir()
        self.manifest_path: Optional[str] = None
        self.origin_lat: float = 41.9959
        self.origin_lon: float = 21.4314
        self.projection: LocalProjection = LocalProjection(self.origin_lat, self.origin_lon)
        self.cameras: Dict[str, CameraCapture] = {}
        self.buildings: Dict[str, BuildingPrism] = {}
        self.is_demo: bool = False
        self.meta: Dict[str, Any] = {}
        self.revision: int = 0

    def bump(self) -> int:
        self.revision += 1
        return self.revision

    def set_cameras(
        self,
        cameras: List[CameraCapture],
        proj: LocalProjection,
        meta: Dict[str, Any],
        is_demo: bool = False,
        links: Optional[Dict[str, List[str]]] = None,
    ) -> None:
        """Pass links from find_visibility_links to avoid calculating them on the calling thread."""
        self.cameras = {c.id: c for c in cameras}
        self.projection = proj
        self.origin_lat = proj.origin_lat
        self.origin_lon = proj.origin_lon
        self.data_dir = meta.get("data_dir", self.data_dir)
        self.manifest_path = meta.get("manifest_path")
        self.meta = meta
        self.is_demo = is_demo
        if self.buildings:
            self._link(links)
        self.bump()

    def _link(self, links: Optional[Dict[str, List[str]]]) -> None:
        buildings, cameras = list(self.buildings.values()), list(self.cameras.values())
        if links is None:
            compute_visibility_links(buildings, cameras)
        else:
            apply_visibility_links(buildings, cameras, links)

    def set_buildings(self, buildings: List[BuildingPrism], links: Optional[Dict[str, List[str]]] = None) -> None:
        self.buildings = {b.id: b for b in buildings}
        if self.cameras:
            self._link(links)
        self.bump()

    def clear(self) -> None:
        self.cameras = {}
        self.buildings = {}
        self.meta = {}
        self.is_demo = False
        self.bump()

    def to_snapshot(
        self,
        selected_building_ids: Optional[List[str]] = None,
        active_camera_id: Optional[str] = None,
        ui_state: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return {
            "version": 1,
            "saved_at": time.time(),
            "data_dir": self.data_dir,
            "manifest_path": self.manifest_path,
            "origin_lat": self.origin_lat,
            "origin_lon": self.origin_lon,
            "is_demo": self.is_demo,
            "meta": self.meta,
            "cameras": [c.model_dump() for c in self.cameras.values()],
            "buildings": [b.model_dump() for b in self.buildings.values()],
            "selected_building_ids": selected_building_ids or [],
            "active_camera_id": active_camera_id,
            "ui_state": ui_state or {},
        }

    def load_snapshot(self, snap: Dict[str, Any]) -> Dict[str, Any]:
        self.data_dir = snap.get("data_dir", self.data_dir)
        self.manifest_path = snap.get("manifest_path")
        self.origin_lat = float(snap.get("origin_lat", 41.9959))
        self.origin_lon = float(snap.get("origin_lon", 21.4314))
        self.projection = LocalProjection(self.origin_lat, self.origin_lon)
        self.is_demo = bool(snap.get("is_demo", False))
        self.meta = snap.get("meta", {})
        self.cameras = {
            c["id"]: CameraCapture(**c) for c in snap.get("cameras", [])
        }
        for cam in self.cameras.values():
            if cam.extra.get("pose_source") == "requested":
                cam.capture_status = "pending_pose"
                cam.enabled = False
                cam.extra.setdefault("retry_capture", True)
        self.buildings = {
            b["id"]: BuildingPrism(**b) for b in snap.get("buildings", [])
        }
        self.bump()
        return {
            "selected_building_ids": snap.get("selected_building_ids", []),
            "active_camera_id": snap.get("active_camera_id"),
            "ui_state": snap.get("ui_state", {}),
        }

    def save_session(
        self,
        name: str = "default",
        selected_building_ids: Optional[List[str]] = None,
        active_camera_id: Optional[str] = None,
        ui_state: Optional[Dict[str, Any]] = None,
    ) -> Path:
        safe = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in name).strip("_") or "default"
        path = SESSIONS_DIR / f"{safe}.json"
        snap = self.to_snapshot(selected_building_ids, active_camera_id, ui_state)
        path.write_text(json.dumps(snap, indent=2), encoding="utf-8")
        return path

    def restore_session(self, name: str = "default") -> Dict[str, Any]:
        safe = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in name).strip("_") or "default"
        path = SESSIONS_DIR / f"{safe}.json"
        if not path.exists():
            raise FileNotFoundError(f"Saved session '{safe}' not found.")
        snap = json.loads(path.read_text(encoding="utf-8"))
        return self.load_snapshot(snap)

    def list_sessions(self) -> List[Dict[str, Any]]:
        out = []
        for p in sorted(SESSIONS_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
            out.append(
                {
                    "name": p.stem,
                    "modified": p.stat().st_mtime,
                    "size_kb": round(p.stat().st_size / 1024.0, 1),
                }
            )
        return out


workspace = WorkspaceState()
