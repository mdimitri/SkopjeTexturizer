/**
 * SkopjeTexturizer Studio Controller
 * Wires 3D/2D viewers, non-blocking pipeline controls, Undo/Redo, Save/Restore/Clear,
 * and live WebSocket progress telemetry.
 */
import { api, connectEvents } from "./api.js";
import { HistoryManager } from "./history.js";
import { AppState } from "./state.js";
import { Viewer3D } from "./viewer3d.js";
import { Viewer2D } from "./viewer2d.js";

const state = new AppState();
const history = new HistoryManager(80, (canUndo, canRedo) => {
  document.getElementById("btn-undo").disabled = !canUndo;
  document.getElementById("btn-redo").disabled = !canRedo;
});

const viewer3d = new Viewer3D(document.getElementById("canvas-3d"), state, {
  onPickBuilding: (bid, additive) => pickBuilding(bid, additive),
  onPickEmpty: () => {
    if (state.selectedBuildingIds.size > 0) {
      setSelectionWithHistory([], "Deselect all");
    }
  },
  onSelectCamera: (cid) => {
    state.setActiveCamera(cid);
    syncCameraUI();
    viewer3d.rebuildAllCameras();
    viewer2d.loadActiveCamera();
  },
});

const viewer2d = new Viewer2D(document.getElementById("canvas-2d"), state, {
  onPickBuilding: (bid, additive) => pickBuilding(bid, additive),
});

// ---------------------------------------------------------------------------
// Toast & Modal Utilities
// ---------------------------------------------------------------------------
function toast(message, kind = "info") {
  const host = document.getElementById("toast-container");
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.textContent = message;
  host.appendChild(el);
  setTimeout(() => el.remove(), 3400);
}

function openModal(title, bodyHtml, footerButtons) {
  document.getElementById("modal-title").textContent = title;
  const body = document.getElementById("modal-body");
  const footer = document.getElementById("modal-footer");
  body.innerHTML = bodyHtml;
  footer.innerHTML = "";
  for (const cfg of footerButtons) {
    const btn = document.createElement("button");
    btn.className = `btn ${cfg.cls || "btn-secondary"}`;
    btn.textContent = cfg.label;
    btn.onclick = () => cfg.onClick(closeModal);
    footer.appendChild(btn);
  }
  document.getElementById("modal-backdrop").classList.remove("hidden");
}

function closeModal() {
  const card = document.querySelector(".modal-card");
  if (card) card.classList.remove("region-modal");
  if (window.regionPickerMap) {
    window.regionPickerMap.remove();
    window.regionPickerMap = null;
  }
  document.getElementById("modal-backdrop").classList.add("hidden");
}

let pickedRegionBounds = null;

function openRegionPicker() {
  pickedRegionBounds = null;
  openModal("Choose a Skopje region", `
    <p class="region-hint">Draw a small rectangle over the area to process. Buildings inside it will be loaded from OpenStreetMap.</p>
    <p class="muted">Loading a region replaces the current cameras and buildings in this workspace.</p>
    <div id="region-map" class="region-map"></div>
    <div id="region-selection-note" class="muted">Draw a rectangle to continue. Keep it under 2 km wide and tall.</div>`, [
      { label: "Load OSM Buildings", cls: "btn-primary", onClick: async (close) => {
        if (!pickedRegionBounds) { toast("Draw a rectangle on the map first.", "error"); return; }
        try {
          const next = await api.loadRegion(pickedRegionBounds);
          state.hydrateFromServer(next);
          onFullHydrate(true);
          close();
          toast("OSM download started. Progress and pause controls are in the footer.", "success");
        } catch (err) { toast(err.message, "error"); }
      }},
      { label: "Cancel", onClick: (close) => close() },
    ]);
  document.querySelector(".modal-card").classList.add("region-modal");
  requestAnimationFrame(() => {
    const map = L.map("region-map").setView([41.998, 21.425], 13);
    window.regionPickerMap = map;
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);
    const drawn = new L.FeatureGroup();
    map.addLayer(drawn);
    map.addControl(new L.Control.Draw({
      draw: { polygon: false, polyline: false, circle: false, circlemarker: false, marker: false, rectangle: true },
      edit: { featureGroup: drawn, edit: false, remove: true },
    }));
    map.on(L.Draw.Event.CREATED, (ev) => {
      drawn.clearLayers();
      drawn.addLayer(ev.layer);
      const b = ev.layer.getBounds();
      pickedRegionBounds = { south: b.getSouth(), west: b.getWest(), north: b.getNorth(), east: b.getEast() };
      document.getElementById("region-selection-note").textContent = `Selected ${b.getSouth().toFixed(5)}, ${b.getWest().toFixed(5)} to ${b.getNorth().toFixed(5)}, ${b.getEast().toFixed(5)}.`;
    });
    map.on(L.Draw.Event.DELETED, () => { pickedRegionBounds = null; });
    setTimeout(() => map.invalidateSize(), 50);
  });
}

async function prepareCapturePlan() {
  try {
    const result = await api.createCapturePlan(3);
    openModal("Confirm Street View capture", `
      <p class="region-hint">Capture <strong>${result.remaining_count ?? result.point_count} remaining views</strong> (${result.completed_count || 0} already captured) for <strong>${result.building_count} buildings</strong> using the SkopjeImagery Chrome workflow?</p>
      <p class="region-hint">A Chrome window will open. Captured Street View images will be saved locally and added to this workspace as they arrive. You can pause, resume, stop, or clear the job from the toolbar.</p>
      <div class="muted">Views are requested from the outside of each building's longest OSM façades. Allow Chrome consent or sign-in prompts if they appear.</div>`, [
      { label: "Start Capture & Load", cls: "btn-primary", onClick: async (close) => {
        const cfg = getPipelineConfig(null, ["capture"]);
        cfg.capture_plan_path = result.plan_path;
        document.getElementById("input-data-dir").value = result.capture_dir;
        close();
        await startPipeline(cfg);
      }},
      { label: "Cancel", onClick: (close) => close() },
    ]);
  } catch (err) { toast(err.message, "error"); }
}

document.getElementById("modal-close").onclick = closeModal;
document.getElementById("modal-backdrop").onclick = (ev) => {
  if (ev.target.id === "modal-backdrop") closeModal();
};

// ---------------------------------------------------------------------------
// Selection & History Helpers
// ---------------------------------------------------------------------------
function setSelectionWithHistory(nextIds, label = "Change selection") {
  const prevIds = [...state.selectedBuildingIds];
  const nextArr = [...new Set(nextIds)];
  if (prevIds.length === nextArr.length && prevIds.every((v, i) => v === nextArr[i])) {
    return;
  }
  const apply = (ids) => {
    state.setSelection(ids);
    viewer3d.rebuildAllBuildings();
    viewer3d.rebuildSightlines();
    syncBuildingInspector();
    syncCameraUI();
    updateHudStats();
    if (viewer2d.mode === "atlas") viewer2d.loadAtlasForSelected();
    else viewer2d.loadActiveCamera();
  };
  apply(nextArr);
  history.push({
    label,
    undo: async () => apply(prevIds),
    redo: async () => apply(nextArr),
  });
}

function pickBuilding(bid, additive) {
  const next = new Set(additive ? state.selectedBuildingIds : []);
  if (additive && next.has(bid)) {
    next.delete(bid);
  } else {
    next.add(bid);
  }
  setSelectionWithHistory([...next], additive ? "Toggle building selection" : "Select building");
}

// ---------------------------------------------------------------------------
// UI Synchronization
// ---------------------------------------------------------------------------
function updateHudStats() {
  const bCount = state.buildings.size;
  const sCount = state.selectedBuildingIds.size;
  const cCount = state.cameras.size;
  document.getElementById("hud-3d-stats").textContent =
    `${bCount} buildings · ${sCount} selected · ${cCount} cameras`;

  const emptyEl = document.getElementById("empty-3d-overlay");
  if (bCount === 0 && cCount === 0) emptyEl.classList.remove("hidden");
  else emptyEl.classList.add("hidden");

  const segBadge = document.getElementById("badge-seg-backend");
  if (segBadge && state.segmentationBackend) {
    segBadge.textContent = state.segmentationBackend.replace(" (YOLO26 fallback)", " (Fallback)");
  }
}

function syncCameraDropdown() {
  const sel = document.getElementById("select-camera");
  sel.innerHTML = "";
  const cams = [...state.cameras.values()];
  if (!cams.length) {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = "No cameras";
    sel.appendChild(opt);
    return;
  }
  for (const c of cams) {
    const opt = document.createElement("option");
    opt.value = c.id;
    const tag = c.calibrated ? "✓" : (c.segmented ? "•" : "");
    opt.textContent = `${tag} ${c.filename}`;
    sel.appendChild(opt);
  }
  if (state.activeCameraId) sel.value = state.activeCameraId;
}

function syncBuildingInspector() {
  const b = state.getPrimarySelectedBuilding();
  const emptyMsg = document.getElementById("bldg-empty-msg");
  const details = document.getElementById("bldg-details");
  const pill = document.getElementById("bldg-status-pill");

  if (!b) {
    emptyMsg.classList.remove("hidden");
    details.classList.add("hidden");
    pill.textContent = "None";
    pill.className = "status-pill pill-muted";
    return;
  }

  emptyMsg.classList.add("hidden");
  details.classList.remove("hidden");

  const pillMap = {
    pending: "pill-muted",
    segmented: "pill-blue",
    calibrated: "pill-teal",
    reconstructed: "pill-teal",
  };
  pill.textContent = b.status;
  pill.className = `status-pill ${pillMap[b.status] || "pill-muted"}`;

  document.getElementById("bldg-name").textContent = b.name || b.id;
  document.getElementById("bldg-osm-id").textContent = b.osm_id || b.id;
  document.getElementById("bldg-cam-count").textContent = String((b.observing_camera_ids || []).length);
  const estStr = b.estimated_height != null ? `${Number(b.estimated_height).toFixed(1)}m` : "—";
  document.getElementById("bldg-heights-info").textContent = `${Number(b.osm_height).toFixed(1)}m → ${estStr}`;
  document.getElementById("bldg-height-conf").textContent =
    b.height_confidence ? `${Math.round(b.height_confidence * 100)}%` : "—";
  document.getElementById("bldg-align-iou").textContent =
    b.alignment_score ? `${(b.alignment_score * 100).toFixed(1)}%` : "—";

  const hVal = Number(b.height || 12).toFixed(2);
  document.getElementById("slider-bldg-height").value = hVal;
  document.getElementById("num-bldg-height").value = hVal;
}

function syncCameraUI() {
  syncCameraDropdown();
  const cam = state.cameras.get(state.activeCameraId);
  const emptyMsg = document.getElementById("cam-empty-msg");
  const details = document.getElementById("cam-details");

  if (!cam) {
    emptyMsg.classList.remove("hidden");
    details.classList.add("hidden");
    return;
  }

  emptyMsg.classList.add("hidden");
  details.classList.remove("hidden");
  document.getElementById("cam-filename").textContent = cam.filename;
  document.getElementById("cam-gps").textContent = `${cam.lat.toFixed(5)}, ${cam.lon.toFixed(5)}`;
  document.getElementById("cam-bldg-ratio").textContent = cam.segmented
    ? `${(cam.building_pixel_ratio * 100).toFixed(1)}%`
    : "Not segmented";
  document.getElementById("cam-iou").textContent = cam.calibrated
    ? `${(cam.alignment_score * 100).toFixed(1)}%`
    : "—";

  const adj = cam.adjustments || { dx: 0, dy: 0, dz: 0, d_yaw: 0, d_pitch: 0, d_roll: 0, d_fov: 0 };
  const map = [
    ["dx", adj.dx],
    ["dz", adj.dz],
    ["dy", adj.dy],
    ["dyaw", adj.d_yaw],
    ["dpitch", adj.d_pitch],
    ["droll", adj.d_roll],
    ["dfov", adj.d_fov],
  ];
  for (const [k, v] of map) {
    document.getElementById(`sl-${k}`).value = v;
    document.getElementById(`val-${k}`).textContent = Number(v).toFixed(2);
  }
}

function renderJobStatus(job) {
  state.job = job;
  const isRunning = job.state === "running";
  const isPaused = job.state === "paused";
  const isStopping = job.state === "stopping";

  const proceedBtn = document.getElementById("btn-proceed");
  const pauseBtn = document.getElementById("btn-pause");
  const stopBtn = document.getElementById("btn-stop");

  proceedBtn.disabled = isRunning || isStopping;
  proceedBtn.querySelector("span").textContent = isPaused ? "Resume" : "Proceed";
  pauseBtn.disabled = !isRunning;
  stopBtn.disabled = !(isRunning || isPaused);
  const canCapture = Boolean(state.meta?.region_bounds) && state.buildings.size > 0 && !["running", "paused", "stopping"].includes(job.state);
  document.getElementById("btn-capture-plan").disabled = !canCapture;
  document.getElementById("chk-stage-capture").disabled = !canCapture;

  const dot = document.getElementById("job-state-dot");
  dot.className = `state-dot state-${job.state}`;
  document.getElementById("job-message").textContent = job.message || "Ready";

  const timing = [];
  if (job.elapsed_sec > 0) timing.push(`${job.elapsed_sec.toFixed(1)}s`);
  if (job.eta_sec != null && isRunning) timing.push(`ETA ${job.eta_sec.toFixed(1)}s`);
  document.getElementById("job-timing").textContent = timing.join(" · ");

  const pct = Math.max(0, Math.min(100, Number(job.overall_percent || 0)));
  document.getElementById("global-progress-fill").style.width = `${pct}%`;
  document.getElementById("global-progress-pct").textContent = `${Math.round(pct)}%`;

  const row = document.getElementById("stage-progress-row");
  row.innerHTML = "";
  for (const st of job.stages || []) {
    const card = document.createElement("div");
    card.className = "stage-pill-card";
    const fillCls =
      st.status === "completed" ? "done" : st.status === "paused" ? "paused" : st.status === "error" ? "err" : "";
    card.innerHTML = `
      <div class="stage-pill-top">
        <span>${st.label}</span>
        <span class="mono">${Math.round(st.percent || 0)}%</span>
      </div>
      <div class="stage-mini-bar">
        <div class="stage-mini-fill ${fillCls}" style="width:${st.percent || 0}%"></div>
      </div>
    `;
    row.appendChild(card);
  }
}

function appendLog(entry) {
  const list = document.getElementById("log-list");
  const line = document.createElement("div");
  line.className = `log-line ${entry.level || "info"}`;
  const t = new Date((entry.ts || Date.now() / 1000) * 1000).toLocaleTimeString();
  line.textContent = `[${t}] ${entry.message}`;
  list.appendChild(line);
  list.scrollTop = list.scrollHeight;
}

// ---------------------------------------------------------------------------
// Dataset & Pipeline Actions
// ---------------------------------------------------------------------------
async function loadDatasetFromInput() {
  const dir = document.getElementById("input-data-dir").value.trim();
  if (!dir) {
    toast("Enter a street-view capture directory path.", "error");
    return;
  }
  openModal("Confirm manifest load", `<p>Load the manifest from <code>${dir.replaceAll("&", "&amp;").replaceAll("<", "&lt;")}</code> into the current workspace?</p>`, [
    { label: "Load Manifest", cls: "btn-primary", onClick: async (close) => {
      close();
      try {
        const data = await api.loadDataset(dir);
        state.hydrateFromServer(data);
        onFullHydrate(true);
        toast(`Loaded ${state.cameras.size} street-view captures.`, "success");
      } catch (err) { toast(err.message, "error"); }
    }},
    { label: "Cancel", onClick: (close) => close() },
  ]);
}

async function loadDemoDataset() {
  openModal("Load Skopje Demo?", "The demo will replace the active cameras and buildings in this workspace.", [
    { label: "Load Demo", cls: "btn-primary", onClick: async (close) => {
      close();
      try {
        const data = await api.loadDemo();
        state.hydrateFromServer(data);
        onFullHydrate(true);
        toast("Skopje Demo loaded! Click Proceed to run segmentation, calibration & 3D baking.", "success");
      } catch (err) { toast(err.message, "error"); }
    }},
    { label: "Cancel", onClick: (close) => close() },
  ]);
}

function getPipelineConfig(overrideBuildingIds = null, overrideStages = null) {
  const stages = overrideStages || [];
  if (!overrideStages) {
    if (document.getElementById("chk-stage-osm").checked) stages.push("osm");
    if (document.getElementById("chk-stage-capture").checked) stages.push("capture");
    if (document.getElementById("chk-stage-segment").checked) stages.push("segment");
    if (document.getElementById("chk-stage-calibrate").checked) stages.push("calibrate");
    if (document.getElementById("chk-stage-reconstruct").checked) stages.push("reconstruct");
  }
  const scope = document.getElementById("select-scope").value;
  let buildingIds = overrideBuildingIds;
  if (!buildingIds && scope === "selected" && state.selectedBuildingIds.size > 0) {
    buildingIds = [...state.selectedBuildingIds];
  }
  return {
    building_ids: buildingIds,
    stages,
    yolo_model: document.getElementById("select-yolo-model").value,
    osm_padding_m: Number(document.getElementById("input-osm-pad").value) || 80,
    optimize_camera: true,
    match_height: true,
    texture_resolution: Number(document.getElementById("select-tex-res").value) || 512,
  };
}

async function proceedPipeline(overrideBuildingIds = null, overrideStages = null) {
  const cfg = getPipelineConfig(overrideBuildingIds, overrideStages);
  if (!cfg.stages.length) {
    toast("Select at least one pipeline stage.", "error");
    return;
  }
  const isPaused = state.job.state === "paused";
  openModal(isPaused ? "Resume workflow?" : "Confirm workflow", `
    <p>${isPaused ? "Resume the paused workflow" : "Run the selected workflow stages"}?</p>
    <p class="region-hint"><strong>${cfg.stages.map((s) => ({ osm: "OSM download", capture: "Street View capture", segment: "Segmentation", calibrate: "Calibration", reconstruct: "Facade reconstruction" }[s] || s).join(" → ")}</strong></p>
    <p class="muted">Current scope: ${cfg.building_ids?.length ? `${cfg.building_ids.length} selected buildings` : "all buildings"}.</p>`, [
    { label: isPaused ? "Resume" : "Start", cls: "btn-primary", onClick: async (close) => { close(); await startPipeline(cfg); } },
    { label: "Cancel", onClick: (close) => close() },
  ]);
}

async function startPipeline(cfg) {
  try {
    const status = await api.proceedPipeline(cfg);
    renderJobStatus(status);
  } catch (err) {
    toast(err.message, "error");
  }
}

// ---------------------------------------------------------------------------
// Interactive Building Height & Camera Calibration Sliders (with Undo/Redo)
// ---------------------------------------------------------------------------
let heightDragStartVal = null;
let heightCommitTimer = null;

function applyBuildingHeightLive(b, newH) {
  b.height = newH;
  document.getElementById("slider-bldg-height").value = newH.toFixed(2);
  document.getElementById("num-bldg-height").value = newH.toFixed(2);
  viewer3d.updateSingleBuilding(b);
  clearTimeout(heightCommitTimer);
  heightCommitTimer = setTimeout(async () => {
    try {
      await api.updateBuilding(b.id, { height: newH });
      viewer2d.refreshProjection();
    } catch (_) {}
  }, 60);
}

const slBldgH = document.getElementById("slider-bldg-height");
const numBldgH = document.getElementById("num-bldg-height");

slBldgH.addEventListener("pointerdown", () => {
  const b = state.getPrimarySelectedBuilding();
  if (b) heightDragStartVal = b.height;
});

slBldgH.addEventListener("input", () => {
  const b = state.getPrimarySelectedBuilding();
  if (!b) return;
  applyBuildingHeightLive(b, parseFloat(slBldgH.value));
});

slBldgH.addEventListener("change", () => {
  const b = state.getPrimarySelectedBuilding();
  if (!b || heightDragStartVal == null) return;
  const prevH = heightDragStartVal;
  const nextH = parseFloat(slBldgH.value);
  heightDragStartVal = null;
  if (Math.abs(prevH - nextH) < 0.01) return;
  const bid = b.id;
  history.push({
    label: `Set height (${nextH.toFixed(1)}m)`,
    undo: async () => {
      const target = state.buildings.get(bid);
      if (!target) return;
      target.height = prevH;
      await api.updateBuilding(bid, { height: prevH });
      viewer3d.updateSingleBuilding(target);
      syncBuildingInspector();
      viewer2d.refreshProjection();
    },
    redo: async () => {
      const target = state.buildings.get(bid);
      if (!target) return;
      target.height = nextH;
      await api.updateBuilding(bid, { height: nextH });
      viewer3d.updateSingleBuilding(target);
      syncBuildingInspector();
      viewer2d.refreshProjection();
    },
  });
});

numBldgH.addEventListener("change", async () => {
  const b = state.getPrimarySelectedBuilding();
  if (!b) return;
  const prevH = b.height;
  const nextH = Math.max(2, Math.min(200, parseFloat(numBldgH.value) || prevH));
  applyBuildingHeightLive(b, nextH);
  const bid = b.id;
  history.push({
    label: `Set height (${nextH.toFixed(1)}m)`,
    undo: async () => {
      const target = state.buildings.get(bid);
      if (!target) return;
      target.height = prevH;
      await api.updateBuilding(bid, { height: prevH });
      viewer3d.updateSingleBuilding(target);
      syncBuildingInspector();
      viewer2d.refreshProjection();
    },
    redo: async () => {
      const target = state.buildings.get(bid);
      if (!target) return;
      target.height = nextH;
      await api.updateBuilding(bid, { height: nextH });
      viewer3d.updateSingleBuilding(target);
      syncBuildingInspector();
      viewer2d.refreshProjection();
    },
  });
});

// Camera Pose/FOV Calibration Sliders
const calibKeys = [
  ["dx", "dx"],
  ["dz", "dz"],
  ["dy", "dy"],
  ["dyaw", "d_yaw"],
  ["dpitch", "d_pitch"],
  ["droll", "d_roll"],
  ["dfov", "d_fov"],
];

let camDragStartAdj = null;
let camSyncTimer = null;

function readSlidersAdj() {
  const adj = {};
  for (const [elKey, field] of calibKeys) {
    adj[field] = parseFloat(document.getElementById(`sl-${elKey}`).value) || 0;
  }
  return adj;
}

async function commitCameraAdj(camId, adj) {
  const cam = state.cameras.get(camId);
  if (!cam) return;
  cam.adjustments = { ...adj };
  syncCameraUI();
  viewer3d.updateSingleCamera(cam);
  await api.updateCamera(camId, cam.adjustments);
  await viewer2d.refreshProjection();
}

for (const [elKey] of calibKeys) {
  const sl = document.getElementById(`sl-${elKey}`);
  sl.addEventListener("pointerdown", () => {
    const cam = state.cameras.get(state.activeCameraId);
    if (cam) camDragStartAdj = structuredClone(cam.adjustments);
  });
  sl.addEventListener("input", () => {
    const cam = state.cameras.get(state.activeCameraId);
    if (!cam) return;
    document.getElementById(`val-${elKey}`).textContent = Number(sl.value).toFixed(2);
    cam.adjustments = readSlidersAdj();
    viewer3d.updateSingleCamera(cam);
    clearTimeout(camSyncTimer);
    camSyncTimer = setTimeout(async () => {
      try {
        await api.updateCamera(cam.id, cam.adjustments);
        await viewer2d.refreshProjection();
      } catch (_) {}
    }, 55);
  });
  sl.addEventListener("change", () => {
    const cam = state.cameras.get(state.activeCameraId);
    if (!cam || !camDragStartAdj) return;
    const prevAdj = camDragStartAdj;
    const nextAdj = readSlidersAdj();
    camDragStartAdj = null;
    const cid = cam.id;
    history.push({
      label: `Adjust camera ${elKey}`,
      undo: async () => commitCameraAdj(cid, prevAdj),
      redo: async () => commitCameraAdj(cid, nextAdj),
    });
  });
}

document.getElementById("btn-cam-reset-adj").onclick = async () => {
  const cam = state.cameras.get(state.activeCameraId);
  if (!cam) return;
  const prevAdj = structuredClone(cam.adjustments);
  const zeroAdj = { dx: 0, dy: 0, dz: 0, d_yaw: 0, d_pitch: 0, d_roll: 0, d_fov: 0 };
  const cid = cam.id;
  await commitCameraAdj(cid, zeroAdj);
  history.push({
    label: "Reset camera pose",
    undo: async () => commitCameraAdj(cid, prevAdj),
    redo: async () => commitCameraAdj(cid, zeroAdj),
  });
};

// ---------------------------------------------------------------------------
// Save, Restore, Clear (with Undo/Redo support!)
// ---------------------------------------------------------------------------
function openSaveModal() {
  openModal(
    "Save Workspace Session",
    `<label class="field">
      <span>Session Name</span>
      <input id="modal-session-name" type="text" value="skopje_session" />
    </label>
    <p class="muted-note">Saves all calibrated cameras, matched building heights, segmentation links, reconstructed texture references, and current selection.</p>`,
    [
      { label: "Cancel", cls: "btn-ghost", onClick: (close) => close() },
      {
        label: "Save Session",
        cls: "btn-primary",
        onClick: async (close) => {
          const name = document.getElementById("modal-session-name").value.trim() || "default";
          try {
            const res = await api.saveSession(name, [...state.selectedBuildingIds], state.activeCameraId);
            state.sessions = res.sessions || [];
            toast(`Saved session "${res.name}"`, "success");
            close();
          } catch (err) {
            toast(err.message, "error");
          }
        },
      },
    ]
  );
}

async function openRestoreModal() {
  try {
    const res = await api.listSessions();
    const sessions = res.sessions || [];
    if (!sessions.length) {
      toast("No saved sessions found yet. Click Save first.", "info");
      return;
    }
    const itemsHtml = sessions
      .map(
        (s) =>
          `<div class="session-item" data-session="${s.name}">
            <strong>${s.name}</strong>
            <span class="mono muted">${s.size_kb} KB</span>
          </div>`
      )
      .join("");
    openModal(
      "Restore Saved Session",
      `<div id="session-list-box">${itemsHtml}</div>`,
      [{ label: "Close", cls: "btn-ghost", onClick: (close) => close() }]
    );
    document.querySelectorAll("#session-list-box .session-item").forEach((el) => {
      el.onclick = async () => {
        const name = el.dataset.session;
        const prevSnap = state.createLocalSnapshot();
        try {
          const data = await api.restoreSession(name);
          state.hydrateFromServer(data);
          onFullHydrate(true);
          const nextSnap = state.createLocalSnapshot();
          history.push({
            label: `Restore "${name}"`,
            undo: async () => {
              const d = await api.applySnapshot(prevSnap);
              state.hydrateFromServer(d);
              onFullHydrate(false);
            },
            redo: async () => {
              const d = await api.applySnapshot(nextSnap);
              state.hydrateFromServer(d);
              onFullHydrate(false);
            },
          });
          toast(`Restored session "${name}"`, "success");
          closeModal();
        } catch (err) {
          toast(err.message, "error");
        }
      };
    });
  } catch (err) {
    toast(err.message, "error");
  }
}

async function clearWorkspaceWithHistory() {
  if (state.cameras.size === 0 && state.buildings.size === 0 && !["running", "paused", "stopping"].includes(state.job.state)) return;
  openModal("Clear workspace?", `
    <p>Stop the active job and clear the selected region, OSM buildings, cameras, and reconstruction results from the workspace?</p>
    <label class="field"><span><input id="chk-delete-captures" type="checkbox" /> Also delete all SkopjeTexturizer region capture files on disk</span></label>`, [
    { label: "Clear Workspace", cls: "btn-ghost-danger", onClick: async (close) => {
      const deleteCaptures = document.getElementById("chk-delete-captures").checked;
      close();
      await doClearWorkspace(deleteCaptures);
    }},
    { label: "Cancel", onClick: (close) => close() },
  ]);
}

async function doClearWorkspace(deleteCaptures = false) {
  const prevSnap = state.createLocalSnapshot();
  try {
    const data = await api.clearWorkspace(deleteCaptures);
    state.hydrateFromServer(data);
    onFullHydrate(false);
    if (!deleteCaptures) history.push({
      label: "Clear workspace",
      undo: async () => {
        const d = await api.applySnapshot(prevSnap);
        state.hydrateFromServer(d);
        onFullHydrate(true);
      },
      redo: async () => {
        const d = await api.clearWorkspace(false);
        state.hydrateFromServer(d);
        onFullHydrate(false);
      },
    });
    toast(deleteCaptures ? "Workspace and local capture files cleared." : "Workspace cleared (Undo to restore).", "info");
  } catch (err) {
    toast(err.message, "error");
  }
}

// ---------------------------------------------------------------------------
// Button & Keyboard Wiring
// ---------------------------------------------------------------------------
document.getElementById("btn-load-dataset").onclick = loadDatasetFromInput;
document.getElementById("btn-load-demo").onclick = loadDemoDataset;
document.getElementById("btn-empty-demo").onclick = loadDemoDataset;

document.getElementById("btn-proceed").onclick = () => proceedPipeline();
document.getElementById("btn-pause").onclick = () => openModal(
  "Pause workflow?",
  "Pause after the current OSM request, capture, or processing item completes?",
  [
    { label: "Pause", cls: "btn-amber", onClick: async (close) => { close(); renderJobStatus(await api.pausePipeline()); } },
    { label: "Keep Running", onClick: (close) => close() },
  ]
);
document.getElementById("btn-stop").onclick = () => openModal(
  "Stop workflow?",
  "Stop after the current operation finishes? Completed images and workspace results will stay available.",
  [
    { label: "Stop", cls: "btn-ghost-danger", onClick: async (close) => { close(); renderJobStatus(await api.stopPipeline()); } },
    { label: "Keep Running", onClick: (close) => close() },
  ]
);

document.getElementById("btn-undo").onclick = async () => {
  const lbl = await history.undo();
  if (lbl) toast(`Undo: ${lbl}`);
};
document.getElementById("btn-redo").onclick = async () => {
  const lbl = await history.redo();
  if (lbl) toast(`Redo: ${lbl}`);
};
document.getElementById("btn-save").onclick = openSaveModal;
document.getElementById("btn-restore").onclick = openRestoreModal;
document.getElementById("btn-clear").onclick = clearWorkspaceWithHistory;

// 3D Toolbar Controls
function setActiveToolBtn(mode) {
  ["orbit", "pan", "select"].forEach((m) => {
    document.getElementById(`tool-${m}`).classList.toggle("active", m === mode);
  });
  viewer3d.setToolMode(mode);
}
document.getElementById("tool-orbit").onclick = () => setActiveToolBtn("orbit");
document.getElementById("tool-pan").onclick = () => setActiveToolBtn("pan");
document.getElementById("tool-select").onclick = () => setActiveToolBtn("select");

document.getElementById("btn-select-all").onclick = () => {
  setSelectionWithHistory([...state.buildings.keys()], "Select all buildings");
};
document.getElementById("btn-deselect-all").onclick = () => {
  setSelectionWithHistory([], "Deselect all buildings");
};
document.getElementById("btn-bldg-deselect").onclick = () => {
  setSelectionWithHistory([], "Deselect building");
};
document.getElementById("btn-bldg-reconstruct").onclick = () => {
  const ids = [...state.selectedBuildingIds];
  if (!ids.length) return;
  proceedPipeline(ids, ["segment", "calibrate", "reconstruct"]);
};

document.getElementById("cam-preset-iso").onclick = () => viewer3d.fitScene("iso");
document.getElementById("cam-preset-top").onclick = () => viewer3d.fitScene("top");
document.getElementById("cam-preset-street").onclick = () => viewer3d.jumpToActiveStreetCamera();

document.getElementById("toggle-3d-textures").onchange = (e) =>
  viewer3d.setDisplayOptions({ showTextures: e.target.checked });
document.getElementById("toggle-3d-wireframe").onchange = (e) =>
  viewer3d.setDisplayOptions({ showWireframe: e.target.checked });
document.getElementById("toggle-3d-cameras").onchange = (e) =>
  viewer3d.setDisplayOptions({ showCameras: e.target.checked });
document.getElementById("toggle-3d-sightlines").onchange = (e) =>
  viewer3d.setDisplayOptions({ showSightlines: e.target.checked });

// 2D Toolbar Controls
document.getElementById("tab-2d-street").onclick = () => {
  document.getElementById("tab-2d-street").classList.add("active");
  document.getElementById("tab-2d-atlas").classList.remove("active");
  document.getElementById("hud-2d-layers").classList.remove("hidden");
  document.getElementById("hud-2d-legend").classList.remove("hidden");
  viewer2d.setMode("street");
};
document.getElementById("tab-2d-atlas").onclick = () => {
  document.getElementById("tab-2d-atlas").classList.add("active");
  document.getElementById("tab-2d-street").classList.remove("active");
  document.getElementById("hud-2d-layers").classList.add("hidden");
  document.getElementById("hud-2d-legend").classList.add("hidden");
  viewer2d.setMode("atlas");
};

document.getElementById("btn-2d-reset").onclick = () => viewer2d.resetView();
document.getElementById("select-camera").onchange = (e) => {
  state.setActiveCamera(e.target.value);
  syncCameraUI();
  viewer3d.rebuildAllCameras();
  viewer2d.loadActiveCamera();
};

function stepCamera(delta) {
  const ids = [...state.cameras.keys()];
  if (!ids.length) return;
  const idx = ids.indexOf(state.activeCameraId);
  const next = ids[(idx + delta + ids.length) % ids.length];
  state.setActiveCamera(next);
  syncCameraUI();
  viewer3d.rebuildAllCameras();
  viewer2d.loadActiveCamera();
}
document.getElementById("btn-cam-prev").onclick = () => stepCamera(-1);
document.getElementById("btn-cam-next").onclick = () => stepCamera(1);

document.getElementById("toggle-2d-mask").onchange = (e) => {
  viewer2d.showMask = e.target.checked;
  viewer2d.render();
};
document.getElementById("slider-mask-opacity").oninput = (e) => {
  viewer2d.maskOpacity = parseFloat(e.target.value);
  viewer2d.render();
};
document.getElementById("toggle-2d-wireframe").onchange = (e) => {
  viewer2d.showWireframe = e.target.checked;
  viewer2d.render();
};
document.getElementById("toggle-2d-labels").onchange = (e) => {
  viewer2d.showLabels = e.target.checked;
  viewer2d.render();
};

document.getElementById("btn-toggle-logs").onclick = () => {
  document.getElementById("log-drawer").classList.toggle("hidden");
};

// Keyboard shortcuts (Ctrl+Z, Ctrl+Y, Esc)
window.addEventListener("keydown", async (ev) => {
  if (ev.target.tagName === "INPUT" || ev.target.tagName === "SELECT") return;
  if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "z" && !ev.shiftKey) {
    ev.preventDefault();
    const lbl = await history.undo();
    if (lbl) toast(`Undo: ${lbl}`);
  } else if (
    ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "y") ||
    ((ev.ctrlKey || ev.metaKey) && ev.shiftKey && ev.key.toLowerCase() === "z")
  ) {
    ev.preventDefault();
    const lbl = await history.redo();
    if (lbl) toast(`Redo: ${lbl}`);
  } else if (ev.key === "Escape") {
    if (state.selectedBuildingIds.size > 0) {
      setSelectionWithHistory([], "Deselect all");
    }
  }
});

// ---------------------------------------------------------------------------
// Hydration & Live WebSocket Updates
// ---------------------------------------------------------------------------
function onFullHydrate(fitCamera = false) {
  document.getElementById("input-data-dir").value = state.dataDir || "";
  const canCapture = Boolean(state.meta?.region_bounds) && state.buildings.size > 0 && !["running", "paused", "stopping"].includes(state.job.state);
  document.getElementById("btn-capture-plan").disabled = !canCapture;
  document.getElementById("chk-stage-capture").disabled = !canCapture;
  viewer3d.rebuildAll();
  if (fitCamera) viewer3d.fitScene("iso");
  syncBuildingInspector();
  syncCameraUI();
  updateHudStats();
  renderJobStatus(state.job);
  if (viewer2d.mode === "atlas") viewer2d.loadAtlasForSelected();
  else viewer2d.loadActiveCamera();
}

document.getElementById("btn-region").onclick = openRegionPicker;
document.getElementById("btn-capture-plan").onclick = prepareCapturePlan;

connectEvents(async (msg) => {
  if (msg.type === "job_status") {
    renderJobStatus(msg.data);
  } else if (msg.type === "log") {
    appendLog(msg.data);
  } else if (msg.type === "logs_init") {
    for (const e of msg.data || []) appendLog(e);
  } else if (msg.type === "camera_updated") {
    state.upsertCamera(msg.data);
    syncCameraDropdown();
    if (!state.activeCameraId) {
      state.setActiveCamera(msg.data.id);
      syncCameraUI();
      viewer2d.loadActiveCamera();
    }
    if (msg.data.segmentation_backend) {
      state.segmentationBackend = msg.data.segmentation_backend;
    }
    viewer3d.updateSingleCamera(msg.data);
    if (msg.data.id === state.activeCameraId) {
      syncCameraUI();
      viewer2d.loadActiveCamera();
    }
    updateHudStats();
  } else if (msg.type === "building_updated") {
    state.upsertBuilding(msg.data);
    viewer3d.updateSingleBuilding(msg.data);
    if (state.selectedBuildingIds.has(msg.data.id)) {
      syncBuildingInspector();
      if (viewer2d.mode === "atlas") viewer2d.loadAtlasForSelected();
      else viewer2d.refreshProjection();
    }
    updateHudStats();
  } else if (msg.type === "workspace_updated") {
    const fresh = await api.getState();
    state.hydrateFromServer(fresh);
    onFullHydrate(msg.data && msg.data.reason === "osm");
  }
});

// Boot
(async () => {
  try {
    const initial = await api.getState();
    state.hydrateFromServer(initial);
    onFullHydrate(state.buildings.size > 0 || state.cameras.size > 0);
  } catch (err) {
    toast(`Backend unreachable: ${err.message}`, "error");
  }
})();
