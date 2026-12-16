/**
 * REST API + WebSocket client for SkopjeTexturizer backend.
 */

async function request(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch (_) {}
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  getState: () => request("/api/state"),
  getRoads: () => request("/api/roads"),
  getGround: (maxPx) => request(`/api/ground?max_px=${maxPx}`),
  getElementCatalog: () => request("/api/elements/catalog"),
  getElementVariants: (categoryId) => request(`/api/elements/catalog/${encodeURIComponent(categoryId)}`),
  getSavedRegionBoxes: () => request("/api/regions/saved"),
  saveRegionBox: (name, bounds, overwrite = false) =>
    request("/api/regions/saved", {
      method: "POST",
      body: JSON.stringify({ name, bounds, overwrite }),
    }),
  deleteRegionBox: (regionId) =>
    request(`/api/regions/saved/${encodeURIComponent(regionId)}`, { method: "DELETE" }),

  loadDataset: (dataDir, manifestPath = null, maxImages = null) =>
    request("/api/dataset/load", {
      method: "POST",
      body: JSON.stringify({ data_dir: dataDir, manifest_path: manifestPath, max_images: maxImages }),
    }),

  loadDemo: () => request("/api/dataset/demo", { method: "POST" }),

  loadRegion: (bounds) => request("/api/region/osm", {
    method: "POST",
    body: JSON.stringify(bounds),
  }),

  createCapturePlan: (viewsPerBuilding = 4, sampling = {}) => request("/api/region/capture-plan", {
    method: "POST",
    body: JSON.stringify({ views_per_building: viewsPerBuilding, ...sampling }),
  }),

  previewExtraViews: (payload) => request("/api/region/extra-views", {
    method: "POST",
    body: JSON.stringify(payload),
  }),

  proceedPipeline: (payload) =>
    request("/api/pipeline/proceed", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  pausePipeline: () => request("/api/pipeline/pause", { method: "POST" }),
  stopPipeline: () => request("/api/pipeline/stop", { method: "POST" }),

  getCameraProjection: (camId, buildingIds = null) => {
    const qs = buildingIds && buildingIds.length ? `?building_ids=${encodeURIComponent(buildingIds.join(","))}` : "";
    return request(`/api/cameras/${encodeURIComponent(camId)}/projection${qs}`);
  },

  updateCamera: (camId, adjustments) =>
    request(`/api/cameras/${encodeURIComponent(camId)}`, {
      method: "PATCH",
      body: JSON.stringify({ adjustments }),
    }),
  setCameraEnabled: (camId, enabled) =>
    request(`/api/cameras/${encodeURIComponent(camId)}`, {
      method: "PATCH",
      body: JSON.stringify({ enabled }),
    }),

  updateBuilding: (buildingId, patch) =>
    request(`/api/buildings/${encodeURIComponent(buildingId)}`, {
      method: "PATCH",
      body: JSON.stringify(patch),
    }),

  addBuildingElement: (buildingId, placement) =>
    request(`/api/buildings/${encodeURIComponent(buildingId)}/elements`, {
      method: "POST",
      body: JSON.stringify(placement),
    }),

  deleteBuildingElement: (buildingId, elementId) =>
    request(`/api/buildings/${encodeURIComponent(buildingId)}/elements/${encodeURIComponent(elementId)}`, {
      method: "DELETE",
    }),

  saveSession: (name, selectedBuildingIds, activeCameraId, uiState = {}) =>
    request("/api/session/save", {
      method: "POST",
      body: JSON.stringify({
        name,
        selected_building_ids: selectedBuildingIds,
        active_camera_id: activeCameraId,
        ui_state: uiState,
      }),
    }),

  restoreSession: (name) =>
    request(`/api/session/restore?name=${encodeURIComponent(name)}`, { method: "POST" }),

  listSessions: () => request("/api/session/list"),

  clearCameras: (deleteCaptures = false) => request("/api/cameras/clear", {
    method: "POST",
    body: JSON.stringify({ delete_captures: deleteCaptures }),
  }),

  clearWorkspace: (deleteCaptures = false) => request("/api/workspace/clear", {
    method: "POST",
    body: JSON.stringify({ delete_captures: deleteCaptures }),
  }),

  applySnapshot: (snap) =>
    request("/api/workspace/snapshot", {
      method: "POST",
      body: JSON.stringify(snap),
    }),
};

export function connectEvents(onEvent) {
  let ws = null;
  let closed = false;

  function connect() {
    if (closed) return;
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    ws = new WebSocket(`${proto}//${location.host}/ws/events`);
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        onEvent(msg);
      } catch (err) {
        console.error("WS parse error:", err);
      }
    };
    ws.onclose = () => {
      if (!closed) {
        setTimeout(connect, 1500);
      }
    };
    ws.onerror = () => {
      try { ws.close(); } catch (_) {}
    };
  }

  connect();
  return () => {
    closed = true;
    if (ws) ws.close();
  };
}
