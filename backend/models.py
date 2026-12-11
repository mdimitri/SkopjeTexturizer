"""Pydantic data models for SkopjeTexturizer."""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class CameraAdjustments(BaseModel):
    """Corrections applied on top of raw street-view metadata to align with OSM."""
    dx: float = 0.0          # meters East
    dy: float = 0.0          # meters Up
    dz: float = 0.0          # meters North
    d_yaw: float = 0.0       # degrees clockwise from North
    d_pitch: float = 0.0     # degrees up
    d_roll: float = 0.0      # degrees clockwise around view axis
    d_fov: float = 0.0       # degrees horizontal FOV delta


class CameraCapture(BaseModel):
    id: str
    filename: str
    image_path: str
    lat: float
    lon: float
    x: float = 0.0           # Local ENU East (meters)
    y: float = 2.4           # Camera height above ground (meters)
    z: float = 0.0           # Local ENU North (meters)
    yaw: float = 0.0         # Heading degrees clockwise from North (0=N, 90=E)
    pitch: float = 0.0       # Pitch degrees (+up, -down)
    roll: float = 0.0        # Roll degrees
    fov: float = 90.0        # Horizontal FOV in degrees
    width: int = 1024
    height: int = 768
    pano_id: Optional[str] = None
    adjustments: CameraAdjustments = Field(default_factory=CameraAdjustments)
    segmented: bool = False
    segmentation_backend: Optional[str] = None
    building_pixel_ratio: float = 0.0
    mask_url: Optional[str] = None
    overlay_url: Optional[str] = None
    image_url: Optional[str] = None
    calibrated: bool = False
    alignment_score: float = 0.0
    visible_building_ids: List[str] = Field(default_factory=list)
    extra: Dict[str, Any] = Field(default_factory=dict)


class FacadeInfo(BaseModel):
    index: int
    p0: List[float]          # [x, z] local meters
    p1: List[float]          # [x, z] local meters
    length: float
    normal: List[float]      # [nx, nz] outward unit normal
    texture_url: Optional[str] = None
    coverage: float = 0.0    # 0..1 fraction of facade covered by unoccluded building pixels
    source_camera_ids: List[str] = Field(default_factory=list)
    main_color_rgb: Optional[List[int]] = None
    color_vote_confidence: float = 0.0


class FacadeElementPlacement(BaseModel):
    id: str
    model_id: str
    category: str
    family: str = "fixture"
    variant: int = 1
    facade_index: int = 0
    mount: Literal["facade", "roof"] = "facade"
    u: float = 0.5             # Normalized facade position from p0 to p1
    v: float = 0.5             # Normalized facade height from ground to roof
    width: float = 1.0
    height: float = 1.0
    depth: float = 0.2
    color_rgb: List[int] = Field(default_factory=lambda: [190, 185, 176])
    fit_confidence: float = 0.0
    vote_count: int = 0
    source_camera_ids: List[str] = Field(default_factory=list)
    source: Literal["fitted", "manual"] = "fitted"


class BuildingPrism(BaseModel):
    id: str
    osm_id: Optional[str] = None
    name: Optional[str] = None
    address: Optional[str] = None
    footprint_latlon: List[List[float]]       # [[lat, lon], ...]
    footprint_local: List[List[float]]        # [[x, z], ...] CCW in East-North plane
    centroid_local: List[float]               # [x, z]
    osm_height: float = 12.0                  # Initial height from OSM tags or default
    estimated_height: Optional[float] = None  # Height matched from street view
    height: float = 12.0                      # Active height used for 3D prism
    levels: Optional[float] = None
    roof_shape: str = "flat"
    status: Literal["pending", "segmented", "calibrated", "reconstructed"] = "pending"
    observing_camera_ids: List[str] = Field(default_factory=list)
    facades: List[FacadeInfo] = Field(default_factory=list)
    facade_elements: List[FacadeElementPlacement] = Field(default_factory=list)
    element_fit_score: float = 0.0
    atlas_url: Optional[str] = None
    height_confidence: float = 0.0
    alignment_score: float = 0.0
    tags: Dict[str, Any] = Field(default_factory=dict)


class PipelineStageProgress(BaseModel):
    name: str
    label: str
    status: Literal["idle", "running", "paused", "completed", "stopped", "error"] = "idle"
    current: int = 0
    total: int = 0
    percent: float = 0.0
    message: str = ""


class JobStatus(BaseModel):
    state: Literal["idle", "running", "paused", "stopping", "stopped", "completed", "error"] = "idle"
    active_stage: Optional[str] = None
    overall_percent: float = 0.0
    message: str = "Ready"
    started_at: Optional[float] = None
    elapsed_sec: float = 0.0
    eta_sec: Optional[float] = None
    stages: List[PipelineStageProgress] = Field(default_factory=list)


class DatasetConfigRequest(BaseModel):
    data_dir: str
    manifest_path: Optional[str] = None
    max_images: Optional[int] = None


class RegionBoundsRequest(BaseModel):
    south: float
    west: float
    north: float
    east: float


class CapturePlanRequest(BaseModel):
    views_per_building: int = Field(default=3, ge=1, le=4)
    building_ids: Optional[List[str]] = None


class ClearWorkspaceRequest(BaseModel):
    delete_captures: bool = False


class PipelineRunRequest(BaseModel):
    building_ids: Optional[List[str]] = None
    capture_plan_path: Optional[str] = None
    stages: List[str] = Field(
        default_factory=lambda: ["osm", "segment", "calibrate", "reconstruct"]
    )
    yolo_model: str = "yolo26s-sem.pt"
    osm_padding_m: float = 80.0
    optimize_camera: bool = True
    match_height: bool = True
    texture_resolution: int = 512
    bake_textures: bool = False


class BuildingUpdateRequest(BaseModel):
    height: Optional[float] = None
    roof_shape: Optional[str] = None


class AddFacadeElementRequest(BaseModel):
    model_id: str
    facade_index: int = 0
    u: float = Field(default=0.5, ge=0.0, le=1.0)
    v: float = Field(default=0.5, ge=0.0, le=1.0)
    color_rgb: Optional[List[int]] = None


class CameraUpdateRequest(BaseModel):
    adjustments: CameraAdjustments


class SaveSessionRequest(BaseModel):
    name: str = "default"
    selected_building_ids: List[str] = Field(default_factory=list)
    active_camera_id: Optional[str] = None
    ui_state: Dict[str, Any] = Field(default_factory=dict)
