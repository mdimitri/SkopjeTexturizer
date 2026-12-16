/**
 * Reactive client-side workspace store.
 */
// The server leaves out fields that equal their default. Copy so records never share an object.
function withDefaults(defaults, record) {
  const full = { ...record };
  for (const key in defaults) {
    if (key in record) continue;
    const value = defaults[key];
    full[key] = value && typeof value === "object" ? structuredClone(value) : value;
  }
  return full;
}

export class AppState {
  constructor() {
    this.dataDir = "";
    this.originLat = 41.9959;
    this.originLon = 21.4314;
    this.isDemo = false;
    this.meta = {};
    this.segmentationBackend = "YOLO26 Ready";
    this.cameras = new Map();
    this.buildings = new Map();
    this.elementCatalog = [];
    this.elementCatalogById = new Map();
    this.selectedBuildingIds = new Set();
    this.activeCameraId = null;
    this.sessions = [];
    this.job = {
      state: "idle",
      overall_percent: 0,
      message: "Ready",
      stages: [],
    };
    this.textureVersion = 1;
    this._listeners = new Map();
  }

  setElementCatalog(items) {
    this.elementCatalog = items || [];
    this.elementCatalogById = new Map(this.elementCatalog.map((item) => [item.id, item]));
    this.emit("element_catalog", this.elementCatalog);
  }

  on(event, fn) {
    if (!this._listeners.has(event)) this._listeners.set(event, new Set());
    this._listeners.get(event).add(fn);
    return () => this._listeners.get(event).delete(fn);
  }

  emit(event, payload) {
    const fns = this._listeners.get(event);
    if (fns) {
      for (const fn of fns) fn(payload);
    }
  }

  hydrateFromServer(payload) {
    this.dataDir = payload.data_dir || this.dataDir;
    this.originLat = payload.origin_lat ?? this.originLat;
    this.originLon = payload.origin_lon ?? this.originLon;
    this.isDemo = Boolean(payload.is_demo);
    this.meta = payload.meta || {};
    this.segmentationBackend = payload.segmentation_backend || this.segmentationBackend;
    this.sessions = payload.sessions || [];
    if (payload.job) this.job = payload.job;

    const defaults = payload.defaults || {};
    this.cameras.clear();
    for (const c of payload.cameras || []) {
      this.cameras.set(c.id, withDefaults(defaults.camera, c));
    }

    this.buildings.clear();
    for (const b of payload.buildings || []) {
      const building = withDefaults(defaults.building, b);
      building.facades = building.facades.map((facade) => withDefaults(defaults.facade, facade));
      this.buildings.set(b.id, building);
    }

    // Prune stale selection IDs
    for (const id of [...this.selectedBuildingIds]) {
      if (!this.buildings.has(id)) this.selectedBuildingIds.delete(id);
    }

    if (payload.restored_ui) {
      this.selectedBuildingIds = new Set(
        (payload.restored_ui.selected_building_ids || []).filter((id) => this.buildings.has(id))
      );
      if (payload.restored_ui.active_camera_id && this.cameras.has(payload.restored_ui.active_camera_id)) {
        this.activeCameraId = payload.restored_ui.active_camera_id;
      }
    }

    if (!this.activeCameraId || !this.cameras.has(this.activeCameraId)) {
      const firstCam = this.cameras.values().next().value;
      this.activeCameraId = firstCam ? firstCam.id : null;
    }

    this.textureVersion += 1;
    this.emit("hydrated", this);
  }

  upsertBuilding(b) {
    this.buildings.set(b.id, b);
    this.textureVersion += 1;
    this.emit("building", b);
  }

  upsertBuildings(buildings) {
    for (const building of buildings || []) this.buildings.set(building.id, building);
    if (buildings?.length) {
      this.textureVersion += 1;
      this.emit("buildings", buildings);
    }
  }

  upsertCamera(c) {
    this.cameras.set(c.id, c);
    if (!this.activeCameraId) this.activeCameraId = c.id;
    this.emit("camera", c);
  }

  setCameraLinks(camId, buildingIds) {
    const camera = this.cameras.get(camId);
    const next = new Set(buildingIds);
    for (const id of new Set([...(camera?.visible_building_ids || []), ...next])) {
      const building = this.buildings.get(id);
      if (!building) continue;
      const others = (building.observing_camera_ids || []).filter((cid) => cid !== camId);
      building.observing_camera_ids = next.has(id) ? [...others, camId] : others;
    }
    if (camera) camera.visible_building_ids = [...buildingIds];
  }

  setSelection(idsArray) {
    this.selectedBuildingIds = new Set(idsArray.filter((id) => this.buildings.has(id)));
    // Auto-focus first observing camera of primary selected building if current camera doesn't see it
    const primary = this.getPrimarySelectedBuilding();
    if (primary && primary.observing_camera_ids && primary.observing_camera_ids.length) {
      if (!primary.observing_camera_ids.includes(this.activeCameraId)) {
        this.activeCameraId = primary.observing_camera_ids[0];
        this.emit("active_camera", this.activeCameraId);
      }
    }
    this.emit("selection", [...this.selectedBuildingIds]);
  }

  setActiveCamera(camId) {
    if (camId && !this.cameras.has(camId)) return;
    this.activeCameraId = camId;
    this.emit("active_camera", camId);
  }

  getPrimarySelectedBuilding() {
    for (const id of this.selectedBuildingIds) {
      return this.buildings.get(id) || null;
    }
    return null;
  }

  createLocalSnapshot() {
    return {
      version: 1,
      data_dir: this.dataDir,
      origin_lat: this.originLat,
      origin_lon: this.originLon,
      is_demo: this.isDemo,
      cameras: [...this.cameras.values()].map((c) => structuredClone(c)),
      buildings: [...this.buildings.values()].map((b) => structuredClone(b)),
      selected_building_ids: [...this.selectedBuildingIds],
      active_camera_id: this.activeCameraId,
    };
  }
}
