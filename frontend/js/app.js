import { areaEditor } from "./area_editor.mjs";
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
import { rgbToHex } from "./facade_assets.mjs";
import { buildingExport } from "./building_export.mjs";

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
    viewer3d.sightlineFocus = "camera";
    state.setActiveCamera(cid);
    syncCameraUI();
    viewer3d.rebuildAllCameras();
    viewer3d.rebuildSightlines();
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
    window.regionPickerDrawnLayer = null;
  }
  document.getElementById("modal-backdrop").classList.add("hidden");
}

let pickedRegionBounds = null;

async function openRegionPicker(initialBounds = null) {
  let savedRegions = [];
  try {
    savedRegions = (await api.getSavedRegionBoxes()).regions || [];
  } catch (err) {
    toast(`Could not load saved work areas: ${err.message}`, "error");
  }
  pickedRegionBounds = initialBounds || state.meta?.region_bounds || null;
  openModal("Choose a Skopje region", `
    <p class="region-hint">Draw a rectangle or polygon with the map tools. Click the first polygon point to finish. Drag corners to resize, the center to move, or the orange handle to rotate a rectangle. Click a polygon edge to add a point. Right-click a point to remove it.</p>
    <div class="region-saved-row">
      <label class="field"><span>Saved work areas</span><select id="select-saved-region-box" aria-label="Saved work areas"></select></label>
      <button id="btn-load-saved-region-box" class="btn btn-secondary" type="button">Load Area</button>
      <button id="btn-delete-saved-region-box" class="btn btn-ghost-danger" type="button">Delete Saved Area</button>
    </div>
    <div id="region-map" class="region-map"></div>
    <div class="region-map-note"><span id="region-selection-note" class="muted">Draw a rectangle or polygon to continue.</span><div class="region-actions"><button type="button" class="btn btn-secondary hidden" id="allow-large-region">Allow large area</button><button type="button" class="btn btn-secondary" id="clear-region-shape">Clear shape</button></div></div>
    <div class="region-save-row">
      <input id="input-region-box-name" type="text" maxlength="80" placeholder="Name this work area" aria-label="Name this work area" />
      <button id="btn-save-region-box" class="btn btn-secondary" type="button">Save Area</button>
    </div>
    <p class="muted">Loading OSM buildings replaces the current workspace.</p>`, [
      { label: "Load OSM Buildings", cls: "btn-primary", onClick: async (close) => {
        if (!pickedRegionBounds) { toast("Draw or load a work area first.", "error"); return; }
        const bounds = { ...pickedRegionBounds };
        if (!window.confirm("Download OSM buildings for this area and replace the current workspace?")) return;
        try {
          const next = await api.loadRegion(bounds);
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
    const map = L.map("region-map", { scrollWheelZoom: true }).setView([41.9959, 21.4314], 15);
    window.regionPickerMap = map;
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);
    const drawn = new L.FeatureGroup();
    window.regionPickerDrawnLayer = drawn;
    map.addLayer(drawn);
    L.control.scale({ metric: true, imperial: false }).addTo(map);
    map.addControl(new L.Control.Draw({
      draw: { polygon: { allowIntersection: false }, polyline: false, circle: false, circlemarker: false, marker: false, rectangle: true },
      edit: false,
    }));
    const note = document.getElementById("region-selection-note");
    const nameInput = document.getElementById("input-region-box-name");
    const savedSelect = document.getElementById("select-saved-region-box");
    const loadSavedButton = document.getElementById("btn-load-saved-region-box");
    const deleteSavedButton = document.getElementById("btn-delete-saved-region-box");
    const allowLargeButton = document.getElementById("allow-large-region");
    let largeAreaOverride = false;

    const selectArea = areaEditor(map, drawn, (bounds, kind) => {
      pickedRegionBounds = bounds;
      if (!bounds) {
        largeAreaOverride = false;
        allowLargeButton.classList.add("hidden");
        note.textContent = "Draw a rectangle or polygon to continue.";
        return;
      }
      const widthM = (bounds.east-bounds.west)*111320*Math.cos((bounds.south+bounds.north)*Math.PI/360);
      const heightM = (bounds.north-bounds.south)*111320;
      const oversized = widthM > 2000 || heightM > 2000;
      const needsViewportLimit = widthM * heightM > 2_000_000 || oversized;
      if (!oversized) largeAreaOverride = false;
      bounds.allow_large_area = oversized && largeAreaOverride;
      allowLargeButton.classList.toggle("hidden", !oversized || bounds.allow_large_area);
      const label = kind === "rectangle" ? "Rectangle" : "Polygon (" + bounds.polygon.length + " points)";
      note.textContent = label + " / " + Math.round(widthM) + " m wide by " + Math.round(heightM) +
        " m tall." + (oversized ? (bounds.allow_large_area
          ? (needsViewportLimit ? " Override enabled; all buildings will load, while the 3D view shows the nearest 2,000 with simplified geometry." : " Large area override enabled.")
          : " Areas over 2 km per side need an override." + (needsViewportLimit ? " All buildings load; the 3D view shows the nearest 2,000 with simplified geometry." : ""))
          : (needsViewportLimit ? " Large region: all buildings load; the 3D view shows the nearest 2,000 with simplified geometry." : ""));
    });
    function setSelection(bounds, name = "") {
      nameInput.value = name;
      largeAreaOverride = Boolean(bounds?.allow_large_area);
      selectArea(bounds);
    }
    document.getElementById("clear-region-shape").onclick = () => setSelection(null);
    allowLargeButton.onclick = () => {
      if (!pickedRegionBounds) return;
      largeAreaOverride = true;
      pickedRegionBounds.allow_large_area = true;
      const widthM = (pickedRegionBounds.east-pickedRegionBounds.west)*111320*Math.cos((pickedRegionBounds.south+pickedRegionBounds.north)*Math.PI/360);
      const heightM = (pickedRegionBounds.north-pickedRegionBounds.south)*111320;
      const largeArea = widthM * heightM > 2_000_000 || widthM > 2000 || heightM > 2000;
      note.textContent = `Large area / ${Math.round(widthM)} m wide by ${Math.round(heightM)} m tall. Override enabled.${largeArea ? " All buildings will load; the 3D view shows the nearest 2,000 with simplified geometry." : ""}`;
      allowLargeButton.classList.add("hidden");
    };

    function fillSavedOptions(selectedId = "") {
      savedSelect.replaceChildren();
      if (!savedRegions.length) {
        const option = document.createElement("option");
        option.value = "";
        option.textContent = "No saved areas yet";
        savedSelect.appendChild(option);
      }
      for (const region of savedRegions) {
        const option = document.createElement("option");
        option.value = region.id;
        option.textContent = region.name;
        savedSelect.appendChild(option);
      }
      if (selectedId) savedSelect.value = selectedId;
      loadSavedButton.disabled = !savedRegions.length;
      deleteSavedButton.disabled = !savedRegions.length;
    }

    fillSavedOptions();
    if (pickedRegionBounds) setSelection(pickedRegionBounds);
    loadSavedButton.onclick = () => {
      const region = savedRegions.find((item) => item.id === savedSelect.value);
      if (!region) return;
      if (!window.confirm(`Load saved work area “${region.name}” into the map?`)) return;
      setSelection(region.bounds, region.name);
    };
    deleteSavedButton.onclick = async () => {
      const region = savedRegions.find((item) => item.id === savedSelect.value);
      if (!region || !window.confirm(`Delete saved work area “${region.name}” from work/regions/?`)) return;
      try {
        await api.deleteRegionBox(region.id);
        savedRegions = (await api.getSavedRegionBoxes()).regions || [];
        fillSavedOptions();
        toast(`Deleted saved work area “${region.name}”.`, "info");
      } catch (err) { toast(err.message, "error"); }
    };
    document.getElementById("btn-save-region-box").onclick = async () => {
      if (!pickedRegionBounds) { toast("Draw or load an area before saving it.", "error"); return; }
      const name = nameInput.value.trim();
      if (!name) { toast("Enter a name for this work area.", "error"); return; }
      const existing = savedRegions.find((item) => item.name.toLowerCase() === name.toLowerCase());
      const prompt = existing
        ? `Replace the saved work area “${existing.name}” with the current area?`
        : `Save this area as “${name}” in work/regions/?`;
      if (!window.confirm(prompt)) return;
      try {
        const result = await api.saveRegionBox(name, pickedRegionBounds, Boolean(existing));
        savedRegions = (await api.getSavedRegionBoxes()).regions || [];
        fillSavedOptions(result.region.id);
        toast(`Saved work area “${name}”.`, "success");
      } catch (err) { toast(err.message, "error"); }
    };
    setTimeout(() => map.invalidateSize(), 50);
  });
}

async function refreshOsmForActiveRegion() {
  const activeBounds = state.meta?.region_bounds;
  if (!activeBounds) return;
  if (!window.confirm("Refresh the active area from OpenStreetMap? The area stays the same; matching saved capture images can be reused. After refresh, use Plan Cameras or Capture & Load to create positions for any new buildings.")) return;
  try {
    const next = await api.loadRegion({ ...activeBounds, refresh_osm: true });
    state.hydrateFromServer(next);
    onFullHydrate(false);
    toast("Refreshing OSM tiles for the active area. Available buildings will appear as tiles finish.", "info");
  } catch (err) { toast(err.message, "error"); }
}

const captureCountInput = document.getElementById("input-captures-per-building");
const buildingSampleProbabilityInput = document.getElementById("input-building-sample-probability");
const densityByFootprintInput = document.getElementById("chk-density-by-footprint");
const coverAllSidesInput = document.getElementById("chk-cover-all-sides");
const captureResolutionSelect = document.getElementById("select-capture-resolution");
buildingSampleProbabilityInput.value = localStorage.getItem("skopje.buildingSampleProbability") || "1";
densityByFootprintInput.checked = localStorage.getItem("skopje.densityByFootprintArea") === "true";
captureResolutionSelect.value = localStorage.getItem("skopje.captureResolution") || "720x1280";
if (!captureResolutionSelect.validity.valid) captureResolutionSelect.value = "720x1280";
buildingSampleProbabilityInput.addEventListener("change", () => {
  if (buildingSampleProbabilityInput.validity.valid) {
    localStorage.setItem("skopje.buildingSampleProbability", buildingSampleProbabilityInput.value);
  }
});
coverAllSidesInput.checked = localStorage.getItem("skopje.coverAllSides") === "true";
coverAllSidesInput.addEventListener("change", () => {
  localStorage.setItem("skopje.coverAllSides", String(coverAllSidesInput.checked));
});
densityByFootprintInput.addEventListener("change", () => {
  localStorage.setItem("skopje.densityByFootprintArea", String(densityByFootprintInput.checked));
});
captureResolutionSelect.addEventListener("change", () => {
  localStorage.setItem("skopje.captureResolution", captureResolutionSelect.value);
});
const captureWorkers = document.getElementById("input-capture-workers");
captureWorkers.value = localStorage.getItem("skopje.captureWorkers") || "1";
if (!captureWorkers.validity.valid) captureWorkers.value = "1";
captureWorkers.addEventListener("change", () => {
  if (captureWorkers.validity.valid) localStorage.setItem("skopje.captureWorkers", captureWorkers.value);
});
const captureRandomOrder = document.getElementById("chk-capture-random-order");
captureRandomOrder.checked = localStorage.getItem("skopje.captureRandomOrder") !== "false";
captureRandomOrder.addEventListener("change", () => {
  localStorage.setItem("skopje.captureRandomOrder", String(captureRandomOrder.checked));
});
const captureWaitInput = document.getElementById("input-capture-wait");
const capturePauseMinInput = document.getElementById("input-capture-pause-min");
const capturePauseMaxInput = document.getElementById("input-capture-pause-max");
const facadeMaxDistance = document.getElementById("facade-max-distance");
const facadeDistanceValue = document.getElementById("facade-max-distance-value");
facadeMaxDistance.addEventListener("input", () => {
  facadeDistanceValue.textContent = `${facadeMaxDistance.value} m`;
});
let captureRegion = "";

function captureCount() {
  if (!captureCountInput.reportValidity()) throw new Error("Enter 1 to 40 captures per building.");
  return captureCountInput.valueAsNumber;
}

function captureSamplingConfig() {
  if (!buildingSampleProbabilityInput.reportValidity()) {
    throw new Error("Enter a building sampling probability from 0.01 to 1.00.");
  }
  return {
    building_sample_probability: buildingSampleProbabilityInput.valueAsNumber,
    density_by_footprint_area: densityByFootprintInput.checked,
    cover_all_sides: coverAllSidesInput.checked,
    capture_resolution: captureResolutionSelect.value,
  };
}

function captureTimingConfig() {
  if (!captureWorkers.reportValidity()) throw new Error("Enter 1 to 12 Chrome processes.");
  for (const input of [captureWaitInput, capturePauseMinInput, capturePauseMaxInput]) {
    if (!input.reportValidity()) throw new Error("Enter valid capture timing values.");
  }
  if (capturePauseMaxInput.valueAsNumber < capturePauseMinInput.valueAsNumber) {
    capturePauseMaxInput.setCustomValidity("Pause max must be at least Pause min.");
    capturePauseMaxInput.reportValidity();
    capturePauseMaxInput.setCustomValidity("");
    throw new Error("Pause max must be at least Pause min.");
  }
  return {
    capture_workers: captureWorkers.valueAsNumber,
    capture_random_order: captureRandomOrder.checked,
    capture_wait_seconds: captureWaitInput.valueAsNumber,
    capture_pause_min_seconds: capturePauseMinInput.valueAsNumber,
    capture_pause_max_seconds: capturePauseMaxInput.valueAsNumber,
    capture_resolution: captureResolutionSelect.value,
  };
}

// One refresh at a time. A request made during a refresh runs once more afterwards.
let refreshing = null;
let refreshAgain = false;
let refreshFit = false;
function refreshWorkspace(fitCamera = false) {
  refreshFit = refreshFit || fitCamera;
  if (refreshing) {
    refreshAgain = true;
    return refreshing;
  }
  refreshing = (async () => {
    try {
      do {
        refreshAgain = false;
        state.hydrateFromServer(await api.getState());
      } while (refreshAgain);
      const fit = refreshFit;
      refreshFit = false;
      onFullHydrate(fit);
    } finally {
      refreshing = null;
    }
  })();
  return refreshing;
}

// Set while this tab waits for its own plan, so the broadcast does not load it a second time.
let planningHere = false;

async function requestCapturePlan() {
  planningHere = true;
  for (const id of ["btn-plan-cameras", "btn-capture-plan"]) document.getElementById(id).disabled = true;
  try {
    return await api.createCapturePlan(captureCount(), captureSamplingConfig());
  } finally {
    planningHere = false;
    renderJobStatus(state.job);
  }
}

async function prepareCapturePlan() {
  const progress = document.getElementById("osm-render-progress");
  const bar = document.getElementById("osm-render-progress-bar");
  const label = document.getElementById("osm-render-progress-label");
  progress.hidden = false;
  bar.removeAttribute("value");
  label.textContent = "Planning camera requests…";
  try {
    const result = await requestCapturePlan();
    label.textContent = `Loading ${result.point_count.toLocaleString()} camera requests…`;
    document.getElementById("toggle-3d-cameras").checked = true;
    viewer3d.setDisplayOptions({ showCameras: true });
    await refreshWorkspace(true);
    toast(`Planned ${result.point_count} cameras for ${result.buildings_sampled} of ${result.building_count} buildings.`, "success");
  } catch (err) {
    progress.hidden = true;
    toast(err.message, "error");
  }
}

function downloadBuildings(buildings) {
  const { filename, data } = buildingExport(state, buildings);
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const link = document.createElement("a");
  link.download = filename;
  link.href = URL.createObjectURL(blob);
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60000);
}

document.getElementById("btn-export-building").onclick = () => {
  const building = state.getPrimarySelectedBuilding();
  if (building) downloadBuildings([building]);
};

document.getElementById("btn-export-json").onclick = () => {
  const all = [...state.buildings.values()];
  const selected = all.filter(b => state.selectedBuildingIds.has(b.id));
  openModal("Export building JSON", `
    <label class="field">Buildings to download<select id="export-scope"></select></label>
    <p class="region-hint">Each record includes the OSM ID and link when available, name, address, tags,
      footprints, heights, facade geometry, element sources and camera references.</p>
    <p class="muted">Downloads one JSON file. Photos and local image paths are excluded.</p>`, [
    {label: "Download JSON", cls: "btn-primary", onClick: close => {
      const choice = scope.value;
      const buildings = choice === "all" ? all : choice === "selected" ? selected : [all[Number(choice)]];
      downloadBuildings(buildings);
      close();
    }},
    {label: "Cancel", onClick: close => close()},
  ]);
  const scope = document.getElementById("export-scope");
  if (selected.length) scope.add(new Option(`Selected buildings (${selected.length})`, "selected"));
  scope.add(new Option(`All buildings (${all.length})`, "all"));
  all.forEach((b, i) => scope.add(new Option([b.osm_id || b.id, b.name || b.address].filter(Boolean).join(" · "), String(i))));
};

function updateExtraViewsButton(canCapture) {
  const btn = document.getElementById("btn-extra-views");
  const photos = [...state.cameras.values()].filter(c => c.enabled && c.capture_status === "loaded");
  const ready = photos.some(c => c.segmented && c.segmentation_backend?.startsWith("YOLO26 (")
    && c.segmentation_backend.includes("Cityscapes Semantic"));
  btn.disabled = !canCapture || !ready;
  btn.title = ready ? "Find obscured facades using segmented photos" : "Run YOLO26 semantic segmentation first";
}

function getExtraViews() {
  const cfg = getPipelineConfig(null, ["capture", "segment"]);
  cfg.views_per_building = null;
  openModal("Get extra views", `
    <p class="region-hint">Check ${cfg.building_ids?.length ? cfg.building_ids.length + " selected buildings" : "all buildings"} within ${cfg.facade_max_distance_m} m.
    Request new angles where at least 10% of a facade was in frame but YOLO26 found less than 10% visible across all photos.</p>
    <label class="field">Extra views per facade
      <input id="extra-count" type="number" min="1" max="12" value="2" step="1" required />
    </label>
    <p id="extra-summary" aria-live="polite"></p>
    <div id="extra-list" class="muted" style="max-height: 28vh; overflow-y: auto"></div>
    <p class="muted">Chrome will capture only the extra views. Saved images are kept. YOLO26 runs again after capture.</p>`, [
    {label: "Capture & segment", cls: "btn-primary", onClick: async close => {
      close();
      await startPipeline(cfg);
    }},
    {label: "Cancel", onClick: close => close()},
  ]);
  const input = document.getElementById("extra-count");
  const summary = document.getElementById("extra-summary");
  const list = document.getElementById("extra-list");
  const start = document.querySelector("#modal-footer .btn-primary");
  let version = 0;
  let timer;
  input.oninput = () => {
    clearTimeout(timer);
    const current = ++version;
    start.disabled = true;
    list.replaceChildren();
    if (!input.validity.valid) {
      summary.textContent = "Enter a whole number from 1 to 12.";
      return;
    }
    cfg.extra_views_per_facade = input.valueAsNumber;
    summary.textContent = "Checking segmented facades…";
    timer = setTimeout(async () => {
      try {
        const result = await api.previewExtraViews(cfg);
        if (version !== current) return;
        summary.textContent = `${result.facades.length} facades below 10% · ${result.count} extra views available`;
        for (const f of result.facades) {
          const row = document.createElement("div");
          row.textContent = `${f.building} · face ${f.face} · ${f.coverage}% visible · ${f.count} ${f.count === 1 ? "view" : "views"}`;
          list.appendChild(row);
        }
        start.disabled = !result.count;
      } catch (err) {
        if (version === current) summary.textContent = err.message;
      }
    }, 250);
  };
  input.oninput();
}

async function capturePlannedCameras() {
  try {
    const count = captureCount();
    captureTimingConfig();
    const result = await requestCapturePlan();
    await refreshWorkspace();
    if (!result.remaining_count && !result.recapture_count) {
      toast("There are no included views to capture.", "info");
      return;
    }
    openModal("Capture Street View", `
      <p class="region-hint">${result.buildings_sampled} of ${result.building_count} buildings selected (${Math.round(result.building_sample_probability * 100)}% sampling probability). ${result.density_by_footprint_area ? "Larger OSM footprints receive extra viewpoints. " : ""}${result.point_count} target views at ${result.capture_resolution}; ${result.remaining_count} missing, black or unconfirmed and ${result.recapture_count} saved views.</p>
      <label class="field"><span><input id="chk-recapture-saved" type="checkbox" ${result.recapture_count ? "" : "disabled"} /> Recapture saved views too</span></label>
      <p class="muted">Up to ${captureWorkers.valueAsNumber} Chrome processes will open. Failed recaptures keep their saved images.</p>`, [
      { label: "Start Capture & Load", cls: "btn-primary", onClick: async (close) => {
        const recapture = document.getElementById("chk-recapture-saved").checked;
        if (!result.remaining_count && !recapture) {
          toast("Select Recapture saved views to capture this completed plan again.", "info");
          return;
        }
        const cfg = getPipelineConfig(null, ["capture"]);
        cfg.capture_plan_path = result.plan_path;
        cfg.views_per_building = count;
        cfg.recapture_saved = recapture;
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
  viewer3d.sightlineFocus = "building";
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
function cameraCountLabel(count) {
  const limit = viewer3d.cameraDrawLimit();
  return count > limit
    ? `nearest ${limit.toLocaleString()} of ${count.toLocaleString()} cameras drawn`
    : `${count} cameras`;
}

function updateHudStats() {
  const bCount = state.buildings.size;
  const sCount = state.selectedBuildingIds.size;
  const cCount = state.cameras.size;
  document.getElementById("hud-3d-stats").textContent =
    `${bCount} buildings · ${sCount} selected · ${cameraCountLabel(cCount)}`;

  let colors = 0;
  let sections = 0;
  let elements = 0;
  for (const building of state.buildings.values()) {
    colors += (building.facades || []).filter((facade) => facade.main_color_rgb).length;
    sections += (building.facades || []).reduce((count, facade) => count + (facade.pieces?.length || 0), 0);
    elements += (building.facade_elements || []).filter((element) => element.source === "fitted").length;
  }
  const fitted = viewer3d.buildingView === "fitted";
  const fitStats = document.getElementById("hud-facade-stats");
  fitStats.classList.toggle("hidden", !bCount || !fitted);
  fitStats.textContent = colors || elements
    ? `${colors} colored walls · ${sections ? `${sections} floor bands · ` : ""}${elements} fitted elements`
    : "No facade fits yet";

  const emptyEl = document.getElementById("empty-3d-overlay");
  if (bCount === 0 && cCount === 0) emptyEl.classList.remove("hidden");
  else emptyEl.classList.add("hidden");

  const segBadge = document.getElementById("badge-seg-backend");
  if (segBadge && state.segmentationBackend) {
    segBadge.textContent = state.segmentationBackend.replace(" (YOLO26 fallback)", " (Fallback)");
  }
}

// Listing every camera of a large area freezes the browser, so list those around the active one.
const CAMERA_LIST_SIZE = 200;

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
  const note = (count, where) => {
    if (count <= 0) return;
    const opt = document.createElement("option");
    opt.disabled = true;
    opt.textContent = `${count.toLocaleString()} more cameras ${where} (use the arrows or click one in 3D)`;
    sel.appendChild(opt);
  };
  const active = Math.max(0, cams.findIndex((c) => c.id === state.activeCameraId));
  const first = Math.max(0, Math.min(active - CAMERA_LIST_SIZE / 2, cams.length - CAMERA_LIST_SIZE));
  const last = Math.min(cams.length, first + CAMERA_LIST_SIZE);
  note(first, "before");
  for (const c of cams.slice(first, last)) {
    const opt = document.createElement("option");
    opt.value = c.id;
    const tag = c.calibrated ? "✓" : (c.segmented ? "•" : "");
    const status = c.capture_status === "black" ? " (black capture)" : c.capture_status === "pending_pose" ? " (preview only, missing pose)" : "";
    opt.textContent = `${tag} ${c.filename}${status}`;
    sel.appendChild(opt);
  }
  note(cams.length - last, "after");
  if (state.activeCameraId) sel.value = state.activeCameraId;
}

let elementVariants = [];

function populateElementCategories() {
  const select = document.getElementById("element-category");
  select.replaceChildren();
  const groups = new Map();
  for (const item of state.elementCatalog) {
    if (!groups.has(item.group)) {
      const optgroup = document.createElement("optgroup");
      optgroup.label = item.group;
      groups.set(item.group, optgroup);
      select.appendChild(optgroup);
    }
    const option = document.createElement("option");
    option.value = item.id;
    option.textContent = item.label;
    groups.get(item.group).appendChild(option);
  }
}

async function loadElementVariants(categoryId) {
  if (!categoryId) return;
  try {
    const response = await api.getElementVariants(categoryId);
    elementVariants = response.variants || [];
    const select = document.getElementById("element-model");
    select.replaceChildren();
    for (const model of elementVariants) {
      const option = document.createElement("option");
      option.value = model.id;
      option.textContent = `Variant ${String(model.variant).padStart(2, "0")} · ${model.width}×${model.height}×${model.depth} m`;
      select.appendChild(option);
    }
  } catch (err) {
    toast(`Could not load element variants: ${err.message}`, "error");
  }
}

function syncElementEditor(building) {
  const facSelect = document.getElementById("element-facade");
  facSelect.replaceChildren();
  for (const facade of building.facades || []) {
    const option = document.createElement("option");
    option.value = facade.index;
    option.textContent = `Facade ${facade.index + 1}`;
    facSelect.appendChild(option);
  }
  facSelect.disabled = !facSelect.options.length;
  const firstColor = (building.facades || []).find((f) => f.main_color_rgb)?.main_color_rgb;
  if (firstColor) document.getElementById("element-color").value = rgbToHex(firstColor);
  const wallCount = (building.facades || []).filter((facade) => facade.main_color_rgb).length;
  document.getElementById("bldg-fit-walls").textContent = `${wallCount} / ${building.facades?.length || 0}`;
  const completion = building.facade_completion;
  document.getElementById("bldg-facade-completion").textContent = completion
    ? `${completion.inferred_elements} inferred · ${completion.unresolved || 0} unresolved of ${completion.bays}` : "—";
  const sourceIds = new Set((building.facades || []).flatMap((facade) => facade.source_camera_ids || []));
  const fitViews = document.getElementById("bldg-fit-view-count");
  fitViews.textContent = String(sourceIds.size);
  fitViews.title = [...sourceIds].map((id) => state.cameras.get(id)?.filename || id).join("\n");
  const sections = (building.facades || []).reduce((count, facade) => count + (facade.pieces?.length || 0), 0);
  document.getElementById("bldg-wall-sections").textContent = sections ? String(sections) : "—";
  const quality = building.facade_fit_quality;
  const psnr = document.getElementById("bldg-photo-psnr");
  const ssim = quality?.completion_ssim != null;
  document.getElementById("bldg-fit-metric-label").textContent = ssim ? "Held-out completion SSIM" : "Held-out PSNR";
  if (ssim) {
    psnr.title = `Fit before and after pattern completion on ${quality.ssim_windows} shared wall windows`;
    if (quality.unseen_ssim_windows) {
      psnr.title += `\nOn ${quality.unseen_ssim_windows} windows visible only in the held-out photo, SSIM went from ${quality.previous_unseen_ssim.toFixed(4)} to ${quality.unseen_ssim.toFixed(4)}`;
    }
    psnr.textContent = `${quality.previous_completion_ssim.toFixed(4)} → ${quality.completion_ssim.toFixed(4)}`;
  } else {
    psnr.title = "Original and registered fit on shared visible wall samples";
    psnr.textContent = quality
      ? `${(quality.previous_psnr ?? quality.baseline_psnr).toFixed(2)} → ${quality.psnr.toFixed(2)} dB` : "—";
  }
  document.getElementById("bldg-photo-disagreement").textContent = quality?.source_disagreement_rmse != null
    ? `${quality.source_disagreement_rmse.toFixed(1)} / 255 RGB` : "—";

  const placements = building.facade_elements || [];
  const fittedCount = placements.filter((e) => e.source === "fitted").length;
  const inferredCount = placements.filter((e) => e.source === "inferred").length;
  document.getElementById("bldg-element-count").textContent = `${fittedCount} fitted · ${inferredCount} inferred`;
  const list = document.getElementById("facade-element-list");
  list.replaceChildren();
  for (const placement of placements) {
    const row = document.createElement("div");
    row.className = "facade-element-row";
    const swatch = document.createElement("i");
    swatch.className = "element-color-swatch";
    swatch.style.backgroundColor = rgbToHex(placement.color_rgb || [190, 185, 176]);
    const name = document.createElement("span");
    name.textContent = `${placement.category} · v${String(placement.variant || 1).padStart(2, "0")}`;
    name.title = placement.source === "inferred"
      ? placement.fit_confidence >= 0.25 ? "Inferred from observed details on this building" : "Inferred from building type"
      : `${placement.source === "fitted" ? "Fitted" : "Manual"} · ${placement.vote_count || 0} view votes · ${Math.round((placement.fit_confidence || 0) * 100)}% fit`;
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "link-btn element-remove";
    remove.textContent = "Remove";
    remove.onclick = async () => {
      try {
        const updated = await api.deleteBuildingElement(building.id, placement.id);
        state.upsertBuilding(updated);
        viewer3d.updateSingleBuilding(updated);
        syncBuildingInspector();
      } catch (err) { toast(err.message, "error"); }
    };
    row.append(swatch, name, remove);
    list.appendChild(row);
  }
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
  syncElementEditor(b);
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
  const include = document.getElementById("camera-enabled");
  include.checked = cam.enabled !== false;
  include.disabled = ["black", "pending_pose"].includes(cam.capture_status);
  include.title = include.disabled ? "Retry this capture with a confirmed panorama pose before including it." : "";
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
  const canClearCameras = (state.cameras.size > 0 || Boolean(state.meta?.capture_plan_path)) && !["running", "paused", "stopping"].includes(job.state);
  document.getElementById("btn-plan-cameras").disabled = !canCapture;
  document.getElementById("btn-refresh-osm").disabled = !state.meta?.region_bounds || ["running", "paused", "stopping"].includes(job.state);
  document.getElementById("btn-clear-cameras").disabled = !canClearCameras;
  document.getElementById("btn-capture-plan").disabled = !canCapture;
  captureCountInput.disabled = !canCapture;
  buildingSampleProbabilityInput.disabled = !canCapture;
  densityByFootprintInput.disabled = !canCapture;
  coverAllSidesInput.disabled = !canCapture;
  captureResolutionSelect.disabled = !canCapture;
  captureWorkers.disabled = !canCapture;
  captureRandomOrder.disabled = !canCapture;
  updateExtraViewsButton(canCapture);
  document.getElementById("chk-stage-capture").disabled = !canCapture;

  if (job.active_stage === "plan" && (isRunning || isPaused || isStopping)) {
    document.getElementById("osm-render-progress").hidden = false;
    document.getElementById("osm-render-progress-bar").value = job.overall_percent || 0;
    document.getElementById("osm-render-progress-label").textContent = job.message;
  } else if (state.job.active_stage === "plan" && !planningHere && ["stopped", "error"].includes(job.state)) {
    document.getElementById("osm-render-progress").hidden = true;
  }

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
// Region & Pipeline Actions
// ---------------------------------------------------------------------------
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
    facade_max_distance_m: facadeMaxDistance.valueAsNumber,
    optimize_camera: true,
    match_height: true,
    views_per_building: stages.includes("capture") ? captureCountInput.valueAsNumber : null,
    building_sample_probability: stages.includes("capture") ? buildingSampleProbabilityInput.valueAsNumber : null,
    density_by_footprint_area: stages.includes("capture") ? densityByFootprintInput.checked : null,
    cover_all_sides: stages.includes("capture") ? coverAllSidesInput.checked : null,
    ...(stages.includes("capture") ? captureTimingConfig() : {}),
  };
}

async function proceedPipeline(overrideBuildingIds = null, overrideStages = null) {
  const cfg = getPipelineConfig(overrideBuildingIds, overrideStages);
  if (!cfg.stages.length) {
    toast("Select at least one pipeline stage.", "error");
    return;
  }
  const isPaused = state.job.state === "paused";
  if (!isPaused && cfg.stages.includes("capture") &&
      (!captureCountInput.reportValidity() || !buildingSampleProbabilityInput.reportValidity())) return;
  openModal(isPaused ? "Resume workflow?" : "Confirm workflow", `
    <p>${isPaused ? "Resume the paused workflow" : "Run the selected workflow stages"}?</p>
    <p class="region-hint"><strong>${cfg.stages.map((s) => ({ osm: "OSM download", capture: "Street View capture", segment: "Segmentation", calibrate: "Calibration", reconstruct: "Facade reconstruction" }[s] || s)).join(" → ")}</strong></p>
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
  if (viewer3d.buildingView === "osm") setBuildingView("fitted");
  else viewer3d.updateSingleBuilding(b);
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
      } catch (err) {
        toast(err.message, "error");
        const fresh = await api.getState();
        state.hydrateFromServer(fresh);
        onFullHydrate(false);
      }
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

async function clearCamerasWithHistory() {
  if ((state.cameras.size === 0 && !state.meta?.capture_plan_path) || ["running", "paused", "stopping"].includes(state.job.state)) return;
  const hasPlan = Boolean(state.meta?.capture_plan_path);
  openModal("Clear all cameras?", `
    <p>Remove all cameras from the workspace and detach the current capture plan so you can replan for these buildings?</p>
    ${hasPlan ? `<label class="field"><span><input id="chk-delete-plan-captures" type="checkbox" /> Also delete this plan's JSON and saved capture images on disk</span></label>` : ""}`, [
    { label: "Clear Cameras", cls: "btn-ghost-danger", onClick: async (close) => {
      const checkbox = document.getElementById("chk-delete-plan-captures");
      const deleteCaptures = Boolean(checkbox && checkbox.checked);
      close();
      await doClearCameras(deleteCaptures);
    }},
    { label: "Cancel", onClick: (close) => close() },
  ]);
}

async function doClearCameras(deleteCaptures = false) {
  const prevSnap = state.createLocalSnapshot();
  try {
    const data = await api.clearCameras(deleteCaptures);
    state.hydrateFromServer(data);
    onFullHydrate(false);
    if (!deleteCaptures) history.push({
      label: "Clear cameras",
      undo: async () => {
        const d = await api.applySnapshot(prevSnap);
        state.hydrateFromServer(d);
        onFullHydrate(false);
      },
      redo: async () => {
        const d = await api.clearCameras(false);
        state.hydrateFromServer(d);
        onFullHydrate(false);
      },
    });
    toast(
      deleteCaptures
        ? "Cameras and capture plan files cleared. Click Plan Cameras to replan."
        : "Cameras cleared. Click Plan Cameras to replan (Undo to restore).",
      "info",
    );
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

document.getElementById("element-category").addEventListener("change", (event) => loadElementVariants(event.target.value));
document.getElementById("btn-add-element").onclick = async () => {
  const building = state.getPrimarySelectedBuilding();
  const model = elementVariants.find((item) => item.id === document.getElementById("element-model").value);
  if (!building || !model) return;
  const hex = document.getElementById("element-color").value || "#beb9b0";
  const color = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const payload = {
    model_id: model.id,
    facade_index: Number(document.getElementById("element-facade").value || 0),
    u: Math.max(0, Math.min(1, Number(document.getElementById("element-u").value) || 0)),
    v: Math.max(0, Math.min(1, Number(document.getElementById("element-v").value) || 0)),
    color_rgb: color,
  };
  try {
    const updated = await api.addBuildingElement(building.id, payload);
    state.upsertBuilding(updated);
    if (viewer3d.buildingView === "osm") setBuildingView("fitted");
    else viewer3d.updateSingleBuilding(updated);
    syncBuildingInspector();
  } catch (err) { toast(err.message, "error"); }
};

document.getElementById("cam-preset-iso").onclick = () => viewer3d.fitScene("iso");
document.getElementById("cam-preset-top").onclick = () => viewer3d.fitScene("top");
document.getElementById("cam-preset-street").onclick = () => viewer3d.jumpToActiveStreetCamera();

function setBuildingView(mode) {
  viewer3d.setDisplayOptions({ buildingView: mode });
  for (const [view, id] of [["osm", "view-osm-prisms"], ["fitted", "view-fitted-facades"]]) {
    const button = document.getElementById(id);
    button.classList.toggle("active", mode === view);
    button.setAttribute("aria-pressed", String(mode === view));
  }
  updateHudStats();
}

document.getElementById("view-osm-prisms").onclick = () => setBuildingView("osm");
document.getElementById("view-fitted-facades").onclick = () => setBuildingView("fitted");
document.getElementById("toggle-3d-inferred").onchange = (e) =>
  viewer3d.setDisplayOptions({ showInferred: e.target.checked });
document.getElementById("toggle-3d-wireframe").onchange = (e) =>
  viewer3d.setDisplayOptions({ showWireframe: e.target.checked });
document.getElementById("toggle-3d-cameras").onchange = (e) =>
  viewer3d.setDisplayOptions({ showCameras: e.target.checked });
document.getElementById("toggle-3d-sightlines").onchange = (e) =>
  viewer3d.setDisplayOptions({ showSightlines: e.target.checked });
document.getElementById("toggle-3d-satellite").onchange = (e) =>
  viewer3d.setDisplayOptions({ showSatellite: e.target.checked });

document.getElementById("toggle-3d-roads").onchange = (e) =>
  viewer3d.setDisplayOptions({ showRoads: e.target.checked });

let roadsRequest = 0;
let roadsError = null;
async function refreshRoads() {
  const id = ++roadsRequest;
  let roads = [], error = null;
  try {
    ({ roads } = await api.getRoads());
  } catch (err) {
    error = err.message;
  }
  if (id !== roadsRequest) return; // A newer workspace is already loading
  viewer3d.setRoads(roads);
  if (error && error !== roadsError) toast(error, "error");
  roadsError = error;
}

let groundRequest = 0;
let groundReason = null;
async function refreshGround() {
  const id = ++groundRequest;
  try {
    const { ground, reason } = await api.getGround(viewer3d.renderer.capabilities.maxTextureSize);
    if (id !== groundRequest) return; // A newer workspace is already loading
    await viewer3d.setGround(ground);
    if (id === groundRequest && reason && reason !== groundReason) toast(reason);
    if (id === groundRequest) groundReason = reason;
  } catch (err) {
    if (id === groundRequest) toast(`Satellite ground: ${err.message}`, "error");
  }
}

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
  viewer3d.sightlineFocus = "camera";
  state.setActiveCamera(e.target.value);
  syncCameraUI();
  viewer3d.rebuildAllCameras();
  viewer3d.rebuildSightlines();
  viewer2d.loadActiveCamera();
};

function stepCamera(delta) {
  viewer3d.sightlineFocus = "camera";
  const ids = [...state.cameras.keys()];
  if (!ids.length) return;
  const idx = ids.indexOf(state.activeCameraId);
  const next = ids[(idx + delta + ids.length) % ids.length];
  state.setActiveCamera(next);
  syncCameraUI();
  viewer3d.rebuildAllCameras();
  viewer3d.rebuildSightlines();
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
document.getElementById("toggle-2d-elements").onchange = (e) => {
  viewer2d.showElements = e.target.checked;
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
  document.getElementById("btn-export-json").disabled = !state.buildings.size;
  const region = JSON.stringify(state.meta?.region_bounds || null);
  if (state.buildings.size && captureRegion !== region) {
    captureRegion = region;
    captureCountInput.value = state.meta?.views_per_building ?? 4;
    facadeMaxDistance.value = state.meta?.facade_max_distance_m ?? 100;
    facadeDistanceValue.textContent = `${facadeMaxDistance.value} m`;
  } else if (!state.buildings.size) {
    captureRegion = "";
  }
  const canCapture = Boolean(state.meta?.region_bounds) && state.buildings.size > 0 && !["running", "paused", "stopping"].includes(state.job.state);
  document.getElementById("btn-refresh-osm").disabled = !state.meta?.region_bounds || ["running", "paused", "stopping"].includes(state.job.state);
  const canClearCameras = (state.cameras.size > 0 || Boolean(state.meta?.capture_plan_path)) && !["running", "paused", "stopping"].includes(state.job.state);
  updateExtraViewsButton(canCapture);
  document.getElementById("btn-clear-cameras").disabled = !canClearCameras;
  document.getElementById("btn-capture-plan").disabled = !canCapture;
  captureCountInput.disabled = !canCapture;
  buildingSampleProbabilityInput.disabled = !canCapture;
  densityByFootprintInput.disabled = !canCapture;
  coverAllSidesInput.disabled = !canCapture;
  captureResolutionSelect.disabled = !canCapture;
  document.getElementById("chk-stage-capture").disabled = !canCapture;
  if (state.meta?.building_sample_probability != null) {
    buildingSampleProbabilityInput.value = state.meta.building_sample_probability;
  }
  if (state.meta?.density_by_footprint_area != null) {
    densityByFootprintInput.checked = state.meta.density_by_footprint_area;
  }
  if (state.meta?.cover_all_sides != null) coverAllSidesInput.checked = state.meta.cover_all_sides;
  if (state.meta?.capture_resolution) captureResolutionSelect.value = state.meta.capture_resolution;
  viewer3d.rebuildAll();
  refreshGround();
  refreshRoads();
  if (fitCamera) viewer3d.fitScene("iso");
  syncBuildingInspector();
  syncCameraUI();
  updateHudStats();
  renderJobStatus(state.job);
  if (viewer2d.mode === "atlas") viewer2d.loadAtlasForSelected();
  else viewer2d.loadActiveCamera();
}

document.getElementById("btn-region").onclick = () => openRegionPicker();
document.getElementById("btn-refresh-osm").onclick = refreshOsmForActiveRegion;
document.getElementById("btn-empty-region").onclick = () => openRegionPicker();
document.getElementById("btn-plan-cameras").onclick = prepareCapturePlan;
document.getElementById("btn-clear-cameras").onclick = clearCamerasWithHistory;
document.getElementById("btn-capture-plan").onclick = capturePlannedCameras;
document.getElementById("btn-extra-views").onclick = getExtraViews;
document.getElementById("camera-enabled").onchange = async (event) => {
  const cam = state.cameras.get(state.activeCameraId);
  if (!cam) return;
  if (!window.confirm(event.target.checked ? "Include this camera?" : "Exclude this camera from processing?")) { event.target.checked = cam.enabled !== false; return; }
  try {
    const updated = await api.setCameraEnabled(cam.id, event.target.checked);
    state.upsertCamera(updated);
    viewer3d.updateSingleCamera(updated);
    syncCameraUI();
  } catch (err) { event.target.checked = cam.enabled !== false; toast(err.message, "error"); }
};

connectEvents(async (msg) => {
  if (msg.type === "job_status") {
    renderJobStatus(msg.data);
  } else if (msg.type === "log") {
    appendLog(msg.data);
  } else if (msg.type === "logs_init") {
    for (const e of msg.data || []) appendLog(e);
  } else if (msg.type === "camera_updated") {
    // Keep the old links until camera_links arrives, so buildings drop this camera correctly.
    const known = state.cameras.get(msg.data.id);
    const relinked = known ? { ...msg.data, visible_building_ids: known.visible_building_ids } : msg.data;
    state.upsertCamera(relinked);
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
  } else if (msg.type === "buildings_updated") {
    state.upsertBuildings(msg.data || []);
    viewer3d.addBuildingsBatch(msg.data || []);
    updateHudStats();
  } else if (msg.type === "camera_links") {
    state.setCameraLinks(msg.data.camera_id, msg.data.building_ids);
    viewer3d.rebuildSightlines();
    if (msg.data.camera_id === state.activeCameraId) viewer2d.refreshProjection();
    const selected = state.getPrimarySelectedBuilding();
    if (selected) document.getElementById("bldg-cam-count").textContent = String(selected.observing_camera_ids.length);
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
    if (msg.data?.reason === "osm_tiles_complete") {
      state.meta = { ...state.meta, ...(msg.data.meta || {}) };
      // Finalizing streamed tiles must not snap the camera or orbit pivot away from the user's view.
      onFullHydrate(false);
      return;
    }
    if (msg.data?.reason === "capture_planned" && planningHere) return;
    await refreshWorkspace(msg.data?.reason === "osm");
  }
});

// Boot
(async () => {
  try {
    const [initial, catalog] = await Promise.all([api.getState(), api.getElementCatalog()]);
    state.setElementCatalog(catalog.categories || []);
    populateElementCategories();
    const firstCategory = state.elementCatalog[0]?.id;
    if (firstCategory) await loadElementVariants(firstCategory);
    state.hydrateFromServer(initial);
    onFullHydrate(state.buildings.size > 0 || state.cameras.size > 0);
    if (!state.buildings.size && !state.cameras.size && !state.meta?.region_bounds) {
      await openRegionPicker();
    }
  } catch (err) {
    toast(`Backend unreachable: ${err.message}`, "error");
  }
})();
