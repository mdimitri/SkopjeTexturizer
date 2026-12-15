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
    enabled: bool = True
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
    capture_status: Optional[Literal["loaded", "black", "pending_pose"]] = None
    calibrated: bool = False
    alignment_score: float = 0.0
    visible_building_ids: List[str] = Field(default_factory=list)
    extra: Dict[str, Any] = Field(default_factory=dict)


class FacadePiece(BaseModel):
    u0: float
    u1: float
    v0: float
    v1: float
    offset_m: float = 0.0
    color_rgb: List[int]
    coverage: float = 0.0


class FacadeFitQuality(BaseModel):
    baseline_psnr: float
    psnr: float
    samples: int
    baseline: Literal["flat_texture", "flat_color"] = "flat_texture"
    previous_psnr: Optional[float] = None
    assisted_psnr: Optional[float] = None
    source_disagreement_rmse: Optional[float] = None
    atlas_ssim: Optional[float] = None
    previous_completion_ssim: Optional[float] = None
    completion_ssim: Optional[float] = None
    ssim_windows: int = 0
    previous_unseen_ssim: Optional[float] = None
    unseen_ssim: Optional[float] = None
    unseen_ssim_windows: int = 0


class RoofSpan(BaseModel):
    fascia_rgb: Optional[List[int]] = None
    overhang_m: float = 0.0
    soffit_m: float = 0.0
    canopy_m: float
    u0: float
    u1: float
    left_m: float
    right_m: float
    offset_m: float
    color_rgb: List[int]
    source_camera_id: str


class FacadeInfo(BaseModel):
    # Ordered (fraction from front to rear, rise above front eave in metres).
    cross_roof: List[List[float]] = Field(default_factory=list)
    cross_roof_camera: Optional[str] = None
    cross_roof_corner: Optional[List[float]] = None
    roof_spans: List[RoofSpan] = Field(default_factory=list)
    index: int
    p0: List[float]          # [x, z] local meters
    p1: List[float]          # [x, z] local meters
    length: float
    normal: List[float]      # [nx, nz] outward unit normal
    texture_url: Optional[str] = None
    completion_texture_url: Optional[str] = None
    evidence_texture_url: Optional[str] = None
    return_texture_url: Optional[str] = None
    return_texture_grid: List[int] = Field(default_factory=list)
    reference_fill: Dict[str, int] = Field(default_factory=dict)
    relief_sections: List["FacadeReliefSection"] = Field(default_factory=list)
    coverage: float = 0.0    # 0..1 fraction of facade covered by unoccluded building pixels
    source_camera_ids: List[str] = Field(default_factory=list)
    main_color_rgb: Optional[List[int]] = None
    color_vote_confidence: float = 0.0
    pieces: List[FacadePiece] = Field(default_factory=list)
    floor_edges_v: List[float] = Field(default_factory=list)  # ascending, before depth subdivisions
    wing_offset_m: float = 0.
    depth_inliers: int = 0
    depth_donor_face: Optional[int] = None
    joined_corners: bool = False


class FacadeReliefSection(BaseModel):
    u0: float = Field(ge=0, le=1)
    u1: float = Field(ge=0, le=1)
    v0: float = Field(ge=0, le=1)
    v1: float = Field(ge=0, le=1)
    offset_m: float = Field(ge=-10, le=6)
    source_camera_ids: List[str] = Field(default_factory=list)


class FacadeElementPlacement(BaseModel):
    id: str
    model_id: str
    category: str
    family: str = "fixture"
    variant: int = 1
    shape_code: int = 0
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
    source: Literal["fitted", "manual", "inferred"] = "fitted"
    rectangular: bool = False
    outline_uv: List[List[float]] = Field(default_factory=list)
    trim_color_rgb: Optional[List[int]] = None
    surface_offset_m: Optional[float] = None
    source_observation_id: Optional[str] = None


class FacadeCompletion(BaseModel):
    bays: int
    observed_elements: int
    observed_blank: int
    inferred_elements: int
    unresolved: int = 0


class FittedAxis(BaseModel):
    p0: List[float]
    p1: List[float]
    normal: List[float]
    length: float


class BuildingVolume(BaseModel):
    """A 3D sub-volume (wing, tower, stepped terrace tier) within a single OSM footprint."""
    footprint_local: List[List[float]] = Field(default_factory=list)
    bottom_m: float = 0.0
    top_m: float = 0.0
    confidence: float = 0.75
    source_camera_ids: List[str] = Field(default_factory=list)


class Terrace(BaseModel):
    """Independent 3D terrace/balcony assembly with projecting slab, parapet, and recessed glazing."""
    facade_index: int
    u0: float
    u1: float
    floor_m: float
    ceiling_m: float
    front_depth_m: float = 0.90
    back_depth_m: float = -0.55
    slab_thickness_m: float = 0.18
    soffit_m: Optional[float] = None  # height of slab underside above ground (floor_m - slab_thickness_m)
    parapet_height_m: float = 1.05
    parapet_thickness_m: float = 0.14
    parapet_rgb: List[int] = Field(default_factory=lambda: [186, 182, 174])
    enclosed: bool = False
    confidence: float = 0.75


class ArchitecturalVoid(BaseModel):
    """A genuine wall cutout (arched portal, recessed loggia, or through-opening)."""
    facade_index: int
    boundary_uv: List[List[float]] = Field(default_factory=list)
    recess_m: float = 1.2
    through: bool = False
    confidence: float = 0.75


class BuildingPrism(BaseModel):
    id: str
    osm_id: Optional[str] = None
    name: Optional[str] = None
    address: Optional[str] = None
    footprint_latlon: List[List[float]]       # [[lat, lon], ...]
    footprint_local: List[List[float]]        # [[x, z], ...] CCW in East-North plane
    osm_footprint_local: List[List[float]] = Field(default_factory=list)  # Original OSM base before alignment
    v2_volumes: List[BuildingVolume] = Field(default_factory=list)
    v2_terraces: List[Terrace] = Field(default_factory=list)
    v2_voids: List[ArchitecturalVoid] = Field(default_factory=list)
    v2_materials: Dict[str, List[int]] = Field(default_factory=dict)
    v2_shell: List[Dict[str, Any]] = Field(default_factory=list)
    fitted_axes: Dict[int, FittedAxis] = Field(default_factory=dict)
    fitted_footprint_local: List[List[float]] = Field(default_factory=list)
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
    facade_fit_quality: Optional[FacadeFitQuality] = None
    facade_completion: Optional[FacadeCompletion] = None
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
    polygon: Optional[List[tuple[float, float]]] = Field(default=None, min_length=3, max_length=1000)
    shape: Optional[Literal["rectangle", "polygon"]] = None
    south: float
    west: float
    north: float
    east: float


class CapturePlanRequest(BaseModel):
    views_per_building: int = Field(default=4, ge=1, le=40)


class ClearWorkspaceRequest(BaseModel):
    delete_captures: bool = False


class PipelineRunRequest(BaseModel):
    extra_views_per_facade: Optional[int] = Field(default=None, ge=1, le=12)
    building_ids: Optional[List[str]] = None
    capture_plan_path: Optional[str] = None
    views_per_building: Optional[int] = Field(default=None, ge=1, le=40)
    capture_workers: int = Field(default=1, ge=1, le=12, strict=True)
    capture_wait_seconds: float = Field(default=6.0, ge=0.0, le=60.0)
    capture_pause_min_seconds: float = Field(default=3.0, ge=0.0, le=300.0)
    capture_pause_max_seconds: float = Field(default=5.0, ge=0.0, le=300.0)
    recapture_saved: bool = False
    facade_max_distance_m: float = Field(default=100.0, ge=5.0, le=100.0)
    fitter_version: Literal["v1", "v2"] = "v1"
    stages: List[str] = Field(
        default_factory=lambda: ["osm", "segment", "calibrate", "reconstruct"]
    )
    yolo_model: str = "yolo26s-sem.pt"
    osm_padding_m: float = 80.0
    optimize_camera: bool = True
    match_height: bool = True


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
    adjustments: Optional[CameraAdjustments] = None
    enabled: Optional[bool] = None


class SaveSessionRequest(BaseModel):
    name: str = "default"
    selected_building_ids: List[str] = Field(default_factory=list)
    active_camera_id: Optional[str] = None
    ui_state: Dict[str, Any] = Field(default_factory=dict)
