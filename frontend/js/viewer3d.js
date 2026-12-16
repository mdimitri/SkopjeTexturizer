/**
 * Interactive Three.js 3D Viewer for OSM building prisms and fitted facade geometry,
 * street-view camera frustums, sightlines, and full Scroll/Pan/Rotate/Select controls.
 */
import * as THREE from "three";
import { OrbitControls } from "three/addons/OrbitControls.js";
import { BuildingMeshBuilder } from "./building_mesh.js";

const LARGE_REGION_RENDER_LIMIT = 2000;
const LARGE_REGION_CAMERA_LIMIT = 2000;
const LARGE_REGION_CELL_SIZE_M = 500;
// Reference centrelines, thinner than the real road so the satellite image stays visible.
const ROAD_STYLES = {
  path: { color: 0x4ade80, width: 0.5 },
  service: { color: 0xa8b3c4, width: 0.8 },
  street: { color: 0xf8fafc, width: 1.2 },
  major: { color: 0xfacc15, width: 2.0 },
};

export class Viewer3D extends BuildingMeshBuilder {
  constructor(canvas, state, callbacks, options = {}) {
    super();
    this.canvas = canvas;
    this.state = state;
    this.callbacks = callbacks || {};
    this.powerPreference = options.powerPreference || "high-performance";
    this.toolMode = "orbit"; // 'orbit' | 'pan' | 'select'
    this.buildingView = "fitted";
    this.showInferred = true;
    this.showWireframe = false;
    this.showCameras = true;
    this.showSightlines = true;
    this.showSatellite = true;
    this.satelliteGround = null;
    this.satelliteKey = null;
    this.showRoads = true;
    this.roadsKey = null;
    this.sightlineFocus = null;

    this.buildingGroups = new Map();
    this.largeBuildingIndex = new Map();
    this.largeWindowRefreshTimer = null;
    this.largeWindowCenter = null;
    this.buildingDrawQueue = [];
    this.buildingDrawIndex = 0;
    this.buildingDrawTotal = 0;
    this.buildingDrawFrame = null;
    this.buildingDrawOnProgress = null;
    this.buildingDrawOnComplete = null;
    this.buildingDrawOnBuilding = null;
    this.buildingDrawStaleIds = new Set();
    this.animationFrame = null;
    this.sightlineRefreshTimer = null;
    this.hasFitScene = false;
    this.cameraDrawFrame = null;
    this.cameraGroups = new Map();
    this.textureCache = new Map();
    this.textureLoader = new THREE.TextureLoader();

    this._initScene();
    this._bindEvents();
    this._animate();
  }

  _initScene() {
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x11161f);
    this.scene.fog = new THREE.FogExp2(0x11161f, 0.0022);

    this.camera = new THREE.PerspectiveCamera(48, 1, 0.2, 1800);
    this.camera.position.set(55, 58, 72);

    this.renderer = new THREE.WebGLRenderer({
      canvas: this.canvas,
      antialias: true,
      powerPreference: this.powerPreference,
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.08;

    this.controls = new OrbitControls(this.camera, this.canvas);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.07;
    // Keep OrbitControls' target at the screen center; cursor zoom can shift the orbit pivot.
    this.controls.zoomToCursor = false;
    this.controls.maxPolarAngle = Math.PI * 0.495;
    this.controls.minDistance = 2.0;
    this.controls.maxDistance = 650.0;
    this.controls.target.set(0, 4, 0);
    this.controls.addEventListener("change", () => this._scheduleLargeRegionRefresh());

    // Architectural studio lighting
    const hemi = new THREE.HemisphereLight(0xdbeafe, 0x1e293b, 0.95);
    this.scene.add(hemi);

    const sun = new THREE.DirectionalLight(0xfff7ed, 1.15);
    sun.position.set(85, 130, 65);
    this.scene.add(sun);

    const fill = new THREE.DirectionalLight(0x93c5fd, 0.35);
    fill.position.set(-70, 50, -60);
    this.scene.add(fill);

    // Subtle ground plane & metric reference grid
    const groundGeo = new THREE.PlaneGeometry(1400, 1400);
    const groundMat = new THREE.MeshStandardMaterial({
      color: 0x161d29,
      roughness: 0.95,
      metalness: 0.05,
    });
    const ground = new THREE.Mesh(groundGeo, groundMat);
    ground.rotation.x = -Math.PI / 2;
    ground.position.y = -0.05;
    this.scene.add(ground);

    const grid = new THREE.GridHelper(320, 64, 0x334155, 0x1e293b);
    grid.position.y = 0.01;
    this.scene.add(grid);
    this.plainGround = [ground, grid];
    // Ground layers lie centimetres apart, too close for the depth buffer from far away.
    // Draw them first, in order and without depth, so buildings always cover them.
    [ground, grid].forEach((object, i) => {
      object.renderOrder = -10 + i;
      object.material.depthWrite = false;
    });
    this.roadsRoot = new THREE.Group();
    this.scene.add(this.roadsRoot);

    // Root containers
    this.buildingsRoot = new THREE.Group();
    this.camerasRoot = new THREE.Group();
    this.sightlinesRoot = new THREE.Group();
    this.scene.add(this.buildingsRoot);
    this.scene.add(this.camerasRoot);
    this.scene.add(this.sightlinesRoot);

    this.raycaster = new THREE.Raycaster();
    this.pointerDownPos = null;

    this._resizeObserver = new ResizeObserver(() => this.resize());
    this._resizeObserver.observe(this.canvas.parentElement);
    this.resize();
  }

  resize() {
    const host = this.canvas.parentElement;
    if (!host) return;
    const w = Math.max(1, host.clientWidth);
    const h = Math.max(1, host.clientHeight);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h, false);
  }

  setToolMode(mode) {
    this.toolMode = mode;
    if (mode === "pan") {
      this.controls.mouseButtons = {
        LEFT: THREE.MOUSE.PAN,
        MIDDLE: THREE.MOUSE.DOLLY,
        RIGHT: THREE.MOUSE.ROTATE,
      };
      this.canvas.style.cursor = "grab";
    } else if (mode === "select") {
      this.controls.mouseButtons = {
        LEFT: THREE.MOUSE.ROTATE,
        MIDDLE: THREE.MOUSE.DOLLY,
        RIGHT: THREE.MOUSE.PAN,
      };
      this.canvas.style.cursor = "crosshair";
    } else {
      this.controls.mouseButtons = {
        LEFT: THREE.MOUSE.ROTATE,
        MIDDLE: THREE.MOUSE.DOLLY,
        RIGHT: THREE.MOUSE.PAN,
      };
      this.canvas.style.cursor = "default";
    }
  }

  setDisplayOptions({ buildingView, showInferred, showWireframe, showCameras, showSightlines, showSatellite, showRoads }) {
    if (buildingView !== undefined) this.buildingView = buildingView;
    if (showInferred !== undefined) this.showInferred = showInferred;
    if (showWireframe !== undefined) this.showWireframe = showWireframe;
    if (showCameras !== undefined) {
      this.showCameras = showCameras;
      this.camerasRoot.visible = showCameras;
    }
    if (showSightlines !== undefined) {
      this.showSightlines = showSightlines;
      this.sightlinesRoot.visible = showSightlines;
    }
    if (showRoads !== undefined) {
      this.showRoads = showRoads;
      this.roadsRoot.visible = showRoads;
    }
    if (showSatellite !== undefined) {
      this.showSatellite = showSatellite;
      this._syncGround();
    }
    if (buildingView !== undefined || showInferred !== undefined || showWireframe !== undefined) {
      this.rebuildAllBuildings();
    }
  }

  /** Show a satellite cut from /api/ground, or the plain grid when there is none. */
  async setGround(ground) {
    const key = ground ? JSON.stringify(ground) : null;
    if (key === this.satelliteKey) return;
    this.satelliteKey = key;
    if (this.satelliteGround) {
      this.scene.remove(this.satelliteGround);
      this._disposeObject(this.satelliteGround);
      this.satelliteGround = null;
    }
    this._syncGround();
    if (!ground) return;

    let texture;
    try {
      texture = await this.textureLoader.loadAsync(ground.url);
    } catch (_) {
      if (this.satelliteKey === key) this.satelliteKey = null; // Let the next refresh retry
      throw new Error("the image could not be loaded");
    }
    if (this.satelliteKey !== key) {
      texture.dispose();
      return;
    }
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.anisotropy = this.renderer.capabilities.getMaxAnisotropy();

    // One strip per entry in row_z (north to south); local north is -Z in the scene.
    const positions = [], uvs = [], indices = [];
    const last = ground.row_z.length - 1;
    ground.row_z.forEach((z, i) => {
      positions.push(ground.min_x, 0, -z, ground.max_x, 0, -z);
      uvs.push(0, 1 - i / last, 1, 1 - i / last);
      if (i < last) {
        const k = i * 2;
        indices.push(k, k + 2, k + 1, k + 1, k + 2, k + 3);
      }
    });
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
    geometry.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
    geometry.setIndex(indices);
    // Unlit: the photo already contains its own sunlight and shadows.
    this.satelliteGround = new THREE.Mesh(
      geometry, new THREE.MeshBasicMaterial({ map: texture, toneMapped: false, depthWrite: false })
    );
    this.satelliteGround.position.y = -0.05;
    this.satelliteGround.renderOrder = -10;
    this.scene.add(this.satelliteGround);
    this._syncGround();
  }

  /** Draw OSM roads from /api/roads as flat strips. Reference only: not pickable. */
  setRoads(roads) {
    const key = JSON.stringify(roads);
    if (key === this.roadsKey) return;
    this.roadsKey = key;
    this._clearGroup(this.roadsRoot);
    Object.entries(ROAD_STYLES).forEach(([name, style], order) => {
      const positions = [];
      for (const road of roads) {
        if (road.class !== name || road.tunnel) continue;
        for (const line of road.lines) this._addStrip(positions, line, style.width / 2);
      }
      if (!positions.length) return;
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
      const mesh = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({
        color: style.color, toneMapped: false, depthWrite: false, side: THREE.DoubleSide,
      }));
      mesh.renderOrder = -8 + order;
      this.roadsRoot.add(mesh);
    });
  }

  /** Append a mitred strip along [[x, z], ...] as triangles; local north is -Z in the scene. */
  _addStrip(positions, line, half) {
    const points = line.filter((p, i) => !i || Math.hypot(p[0] - line[i - 1][0], p[1] - line[i - 1][1]) > 0.01);
    if (points.length < 2) return;
    const normals = points.slice(1).map((p, i) => {
      const dx = p[0] - points[i][0], dz = p[1] - points[i][1], d = Math.hypot(dx, dz);
      return [-dz / d, dx / d];
    });
    const edges = points.map(([x, z], i) => {
      const a = normals[Math.max(0, i - 1)], b = normals[Math.min(normals.length - 1, i)];
      // Cap the mitre so a hairpin does not grow a spike.
      const scale = half / Math.max(0.5, 1 + a[0] * b[0] + a[1] * b[1]);
      const nx = (a[0] + b[0]) * scale, nz = (a[1] + b[1]) * scale;
      return [[x + nx, 0, -(z + nz)], [x - nx, 0, -(z - nz)]];
    });
    for (let i = 1; i < edges.length; i++) {
      const [a, b] = edges[i - 1], [c, d] = edges[i];
      positions.push(...a, ...b, ...c, ...c, ...b, ...d);
    }
  }

  _syncGround() {
    const visible = Boolean(this.satelliteGround) && this.showSatellite;
    if (this.satelliteGround) this.satelliteGround.visible = visible;
    for (const object of this.plainGround) object.visible = !visible;
    // The default fog and zoom limit would hide ground 500 m away.
    this.scene.fog.density = visible ? 0.0003 : 0.0022;
    const regionWidth = Number(this.state.meta?.region_width_m) || 0;
    const regionHeight = Number(this.state.meta?.region_height_m) || 0;
    const regionSpan = Math.hypot(regionWidth, regionHeight);
    this.controls.maxDistance = Math.max(visible ? 2000 : 650, regionSpan * 2.2);
    this.camera.far = Math.max(visible ? 5000 : 1800, regionSpan * 5);
    this.scene.fog.density = regionSpan > 2000
      ? Math.min(visible ? 0.0003 : 0.0022, 1 / (regionSpan * 5))
      : (visible ? 0.0003 : 0.0022);
    this.camera.updateProjectionMatrix();
  }

  _bindEvents() {
    this.canvas.addEventListener("pointerdown", (ev) => {
      if (ev.button === 0) {
        this.pointerDownPos = { x: ev.clientX, y: ev.clientY };
      }
    });

    this.canvas.addEventListener("pointerup", (ev) => {
      if (ev.button !== 0 || !this.pointerDownPos) return;
      const dist = Math.hypot(ev.clientX - this.pointerDownPos.x, ev.clientY - this.pointerDownPos.y);
      this.pointerDownPos = null;
      if (dist > 5) return; // Was a drag (orbit/pan), not a click

      this._handlePick(ev);
    });
  }

  _handlePick(ev) {
    const rect = this.canvas.getBoundingClientRect();
    const ndc = new THREE.Vector2(
      ((ev.clientX - rect.left) / rect.width) * 2 - 1,
      -((ev.clientY - rect.top) / rect.height) * 2 + 1
    );
    this.raycaster.setFromCamera(ndc, this.camera);

    // Check camera frustum picks first
    if (this.showCameras) {
      const camHits = this.raycaster.intersectObjects(this.camerasRoot.children, true);
      for (const hit of camHits) {
        const cid = this._findUserData(hit.object, "cameraId");
        if (cid) {
          if (this.callbacks.onSelectCamera) this.callbacks.onSelectCamera(cid);
          return;
        }
      }
    }

    // Check building prism picks
    const bldgHits = this.raycaster.intersectObjects(this.buildingsRoot.children, true);
    for (const hit of bldgHits) {
      const bid = this._findUserData(hit.object, "buildingId") ||
        (hit.faceIndex == null ? null : hit.object.userData?.buildingIdByFace?.[hit.faceIndex]);
      if (bid) {
        if (this.callbacks.onPickBuilding) {
          this.callbacks.onPickBuilding(bid, ev.shiftKey || ev.ctrlKey || ev.metaKey);
        }
        return;
      }
    }

    // Clicking empty ground deselects unless Shift is held
    if (!ev.shiftKey && this.callbacks.onPickEmpty) {
      this.callbacks.onPickEmpty();
    }
  }

  _findUserData(obj, key) {
    let cur = obj;
    while (cur) {
      if (cur.userData && cur.userData[key]) return cur.userData[key];
      cur = cur.parent;
    }
    return null;
  }

  rebuildAll() {
    this.rebuildAllBuildings();
    this.rebuildAllCameras();
    this.rebuildSightlines();
  }

  rebuildAllBuildings({ preserveCurrent = false, onProgress = null, onBuilding = null, onComplete = null } = {}) {
    if (!preserveCurrent) {
      this._clearGroup(this.buildingsRoot);
      this.buildingGroups.clear();
    }
    const isLarge = this._isLargeRegionLOD();
    let buildings;
    if (isLarge) {
      this._rebuildLargeBuildingIndex();
      buildings = this._largeRegionBuildingsForView();
    } else buildings = this.state.buildings.values();
    this.buildingDrawQueue = [...buildings];
    this.buildingDrawIndex = 0;
    this.buildingDrawTotal = this.buildingDrawQueue.length;
    this.buildingDrawOnProgress = onProgress;
    this.buildingDrawOnBuilding = onBuilding;
    this.buildingDrawOnComplete = onComplete;
    this.buildingDrawStaleIds = preserveCurrent ? new Set(this.buildingGroups.keys()) : new Set();
    if (this.buildingDrawFrame !== null) cancelAnimationFrame(this.buildingDrawFrame);
    this.buildingDrawFrame = null;
    if (!this.buildingDrawTotal) {
      this._finishBuildingDraw();
      return;
    }
    this._drawBuildingQueue();
    if (isLarge) this._rememberLargeWindowCenter();
  }

  updateSingleBuilding(b) {
    if (this._isLargeRegionLOD()) {
      this.rebuildAllBuildings();
      this.rebuildSightlines();
      return;
    }
    const old = this.buildingGroups.get(b.id);
    if (old) {
      this._disposeObject(old);
      this.buildingsRoot.remove(old);
    }
    const grp = this._createBuildingMesh(b);
    this.buildingsRoot.add(grp);
    this.buildingGroups.set(b.id, grp);
    this.rebuildSightlines();
  }

  addBuildingsBatch(buildings) {
    if (this._isLargeRegionLOD()) {
      this._addBuildingsToLargeIndex(buildings);
      this._scheduleLargeRegionRefresh(true);
      return;
    }
    if (this.buildingDrawIndex >= this.buildingDrawQueue.length) {
      this.buildingDrawQueue = [];
      this.buildingDrawIndex = 0;
      this.buildingDrawTotal = 0;
    }
    this.buildingDrawQueue.push(...buildings);
    this.buildingDrawTotal = this.buildingDrawQueue.length;
    this._drawBuildingQueue();
    this._scheduleSightlineRefresh();
  }

  _drawBuildingQueue() {
    if (this.buildingDrawFrame !== null) return;
    if (!this.buildingDrawTotal) this.buildingDrawTotal = this.buildingDrawQueue.length;
    const draw = () => {
      this.buildingDrawFrame = null;
      const deadline = performance.now() + 8;
      const stepSize = Math.max(1, Math.ceil(this.buildingDrawTotal / 10));
      const stepEnd = Math.min(this.buildingDrawQueue.length, this.buildingDrawIndex + stepSize);
      while (this.buildingDrawIndex < stepEnd && performance.now() < deadline) {
        const b = this.buildingDrawQueue[this.buildingDrawIndex++];
        const old = this.buildingGroups.get(b.id);
        if (old) {
          this._disposeObject(old);
          this.buildingsRoot.remove(old);
        }
        const group = this._createBuildingMesh(b);
        this.buildingDrawOnBuilding?.(group, b);
        this.buildingsRoot.add(group);
        this.buildingGroups.set(b.id, group);
        this.buildingDrawStaleIds.delete(b.id);
      }
      this._updateDrawProgress();
      this.buildingDrawOnProgress?.({
        built: this.buildingDrawIndex,
        total: this.buildingDrawTotal,
        step: Math.min(10, Math.ceil((this.buildingDrawIndex / Math.max(1, this.buildingDrawTotal)) * 10)),
      });
      if (this.buildingDrawIndex < this.buildingDrawQueue.length) this.buildingDrawFrame = requestAnimationFrame(draw);
      else this._finishBuildingDraw();
    };
    this.buildingDrawFrame = requestAnimationFrame(draw);
  }

  _finishBuildingDraw() {
    for (const id of this.buildingDrawStaleIds) {
      const old = this.buildingGroups.get(id);
      if (old) {
        this._disposeObject(old);
        this.buildingsRoot.remove(old);
        this.buildingGroups.delete(id);
      }
    }
    this.buildingDrawQueue = [];
    this.buildingDrawIndex = 0;
    this.buildingDrawTotal = 0;
    this.buildingDrawStaleIds.clear();
    const done = this.buildingDrawOnComplete;
    this.buildingDrawOnProgress = null;
    this.buildingDrawOnBuilding = null;
    this.buildingDrawOnComplete = null;
    done?.();
  }

  _scheduleSightlineRefresh() {
    if (this.sightlineRefreshTimer) return;
    this.sightlineRefreshTimer = setTimeout(() => {
      this.sightlineRefreshTimer = null;
      this.rebuildSightlines();
    }, 250);
  }

  _updateDrawProgress() {
    const el = document.getElementById("osm-render-progress");
    if (!el) return;
    const pending = this.buildingDrawQueue.length - this.buildingDrawIndex;
    el.hidden = pending === 0;
    if (pending) {
      const bar = document.getElementById("osm-render-progress-bar");
      const label = document.getElementById("osm-render-progress-label");
      if (bar) bar.value = this.buildingDrawTotal ? 100 * (1 - pending / this.buildingDrawTotal) : 0;
      if (label) label.textContent = `Rendering buildings · ${this.buildingGroups.size.toLocaleString()} visible · ${pending.toLocaleString()} queued`;
    }
  }

  _isLargeRegionLOD() {
    const area = Number(this.state.meta?.region_width_m) * Number(this.state.meta?.region_height_m);
    return Boolean(this.state.meta?.large_region_lod || area > 2_000_000);
  }

  _largeRegionCell(building) {
    const x = Math.floor(building.centroid_local[0] / LARGE_REGION_CELL_SIZE_M);
    const z = Math.floor(building.centroid_local[1] / LARGE_REGION_CELL_SIZE_M);
    return `${x}:${z}`;
  }

  _rebuildLargeBuildingIndex() {
    this.largeBuildingIndex.clear();
    this._addBuildingsToLargeIndex(this.state.buildings.values());
  }

  _addBuildingsToLargeIndex(buildings) {
    for (const building of buildings) {
      const cell = this._largeRegionCell(building);
      if (!this.largeBuildingIndex.has(cell)) this.largeBuildingIndex.set(cell, new Set());
      this.largeBuildingIndex.get(cell).add(building.id);
    }
  }

  _largeRegionViewRadius() {
    const width = Number(this.state.meta?.region_width_m) || 2000;
    const height = Number(this.state.meta?.region_height_m) || 2000;
    const regionRadius = Math.hypot(width, height) * 0.5 + 500;
    const cameraDistance = this.camera.position.distanceTo(this.controls.target);
    return Math.min(regionRadius, Math.max(2000, cameraDistance * 0.7));
  }

  _largeRegionBuildingsForView() {
    if (!this.largeBuildingIndex.size) this._rebuildLargeBuildingIndex();
    const centerX = this.controls.target.x;
    const centerZ = -this.controls.target.z;
    const radius = this._largeRegionViewRadius();
    const radiusSq = radius * radius;
    const minX = Math.floor((centerX - radius) / LARGE_REGION_CELL_SIZE_M);
    const maxX = Math.floor((centerX + radius) / LARGE_REGION_CELL_SIZE_M);
    const minZ = Math.floor((centerZ - radius) / LARGE_REGION_CELL_SIZE_M);
    const maxZ = Math.floor((centerZ + radius) / LARGE_REGION_CELL_SIZE_M);
    const candidates = new Map();
    for (let x = minX; x <= maxX; x++) {
      for (let z = minZ; z <= maxZ; z++) {
        for (const id of this.largeBuildingIndex.get(`${x}:${z}`) || []) {
          const building = this.state.buildings.get(id);
          if (!building) continue;
          const dx = building.centroid_local[0] - centerX;
          const dz = building.centroid_local[1] - centerZ;
          const distanceSq = dx * dx + dz * dz;
          if (distanceSq <= radiusSq) candidates.set(id, { building, distanceSq });
        }
      }
    }
    const selected = [];
    for (const id of this.state.selectedBuildingIds) {
      const building = this.state.buildings.get(id);
      if (building && !candidates.has(id)) {
        const dx = building.centroid_local[0] - centerX;
        const dz = building.centroid_local[1] - centerZ;
        candidates.set(id, { building, distanceSq: dx * dx + dz * dz, selected: true });
      } else if (candidates.has(id)) candidates.get(id).selected = true;
      if (building) selected.push(id);
    }
    const ordered = [...candidates.values()].sort((a, b) =>
      Number(Boolean(b.selected)) - Number(Boolean(a.selected)) ||
      a.distanceSq - b.distanceSq || a.building.id.localeCompare(b.building.id));
    const selectedIds = new Set(selected);
    const visible = ordered.slice(0, Math.max(LARGE_REGION_RENDER_LIMIT, Math.min(selectedIds.size, 4000)));
    return visible.map((item) => item.building);
  }

  _refreshLargeWindowIncrementally(buildings) {
    const centerX = this.controls.target.x;
    const centerZ = -this.controls.target.z;
    const radiusSq = this._largeRegionViewRadius() ** 2;
    const candidates = new Map();
    const addCandidate = (building) => {
      const dx = building.centroid_local[0] - centerX;
      const dz = building.centroid_local[1] - centerZ;
      const distanceSq = dx * dx + dz * dz;
      if (distanceSq <= radiusSq || this.state.selectedBuildingIds.has(building.id)) {
        candidates.set(building.id, { building, distanceSq, selected: this.state.selectedBuildingIds.has(building.id) });
      }
    };
    for (const id of this.buildingGroups.keys()) {
      const building = this.state.buildings.get(id);
      if (building) addCandidate(building);
    }
    for (const building of buildings) addCandidate(building);
    const ordered = [...candidates.values()].sort((a, b) =>
      Number(Boolean(b.selected)) - Number(Boolean(a.selected)) ||
      a.distanceSq - b.distanceSq || a.building.id.localeCompare(b.building.id));
    const limit = Math.max(LARGE_REGION_RENDER_LIMIT,
      Math.min(this.state.selectedBuildingIds.size, 4000));
    const keep = new Set(ordered.slice(0, limit).map((item) => item.building.id));
    for (const [id, group] of this.buildingGroups) {
      if (keep.has(id)) continue;
      this._disposeObject(group);
      this.buildingsRoot.remove(group);
      this.buildingGroups.delete(id);
    }
    for (const item of ordered.slice(0, limit)) {
      const building = item.building;
      if (this.buildingGroups.has(building.id)) continue;
      const group = this._createBuildingMesh(building);
      this.buildingsRoot.add(group);
      this.buildingGroups.set(building.id, group);
    }
    this._rememberLargeWindowCenter();
  }

  _rememberLargeWindowCenter() {
    this.largeWindowCenter = {
      x: this.controls.target.x,
      z: this.controls.target.z,
      distance: this.camera.position.distanceTo(this.controls.target),
    };
  }

  _scheduleLargeRegionRefresh(force = false) {
    if (!this._isLargeRegionLOD() || !this.state.buildings.size || this.largeWindowRefreshTimer) return;
    const distance = this.camera.position.distanceTo(this.controls.target);
    const previous = this.largeWindowCenter;
    if (previous && !force) {
      const pan = Math.hypot(this.controls.target.x - previous.x, this.controls.target.z - previous.z);
      const zoom = Math.abs(Math.log(Math.max(1, distance) / Math.max(1, previous.distance)));
      if (pan < 350 && zoom < 0.25) return;
    }
    this.largeWindowRefreshTimer = setTimeout(() => {
      this.largeWindowRefreshTimer = null;
      this.rebuildAllBuildings();
      this.rebuildAllCameras();
      this.rebuildSightlines();
    }, 180);
  }

  cameraDrawLimit() {
    return this._isLargeRegionLOD() ? LARGE_REGION_CAMERA_LIMIT : Number.POSITIVE_INFINITY;
  }

  rebuildAllCameras() {
    this._clearGroup(this.camerasRoot);
    this.cameraGroups.clear();
    if (this.cameraDrawFrame !== null) cancelAnimationFrame(this.cameraDrawFrame);
    const center = this.controls.target;
    const queue = [...this.state.cameras.values()].map((camera) => ({
      camera,
      distance: Math.hypot(camera.x - center.x, camera.z + center.z),
    })).sort((a, b) => a.distance - b.distance)
      .slice(0, this.cameraDrawLimit());
    let index = 0;
    const draw = () => {
      const deadline = performance.now() + 8;
      while (index < queue.length && performance.now() < deadline) {
        const c = queue[index++].camera;
        const grp = this._createCameraGizmo(c);
        this.camerasRoot.add(grp);
        this.cameraGroups.set(c.id, grp);
      }
      this._updateCameraDrawProgress(index, queue.length);
      if (index < queue.length) this.cameraDrawFrame = requestAnimationFrame(draw);
      else this.cameraDrawFrame = null;
    };
    if (queue.length) this.cameraDrawFrame = requestAnimationFrame(draw);
    else this._updateCameraDrawProgress(0, 0);
    this.camerasRoot.visible = this.showCameras;
  }

  _updateCameraDrawProgress(done, total) {
    const el = document.getElementById("osm-render-progress");
    if (!el) return;
    if (done < total) {
      el.hidden = false;
      const bar = document.getElementById("osm-render-progress-bar");
      const label = document.getElementById("osm-render-progress-label");
      if (bar) bar.value = total ? 100 * done / total : 100;
      if (label) label.textContent = `Placing camera requests · ${done.toLocaleString()} / ${total.toLocaleString()}`;
    } else if (!this.buildingDrawQueue.length) {
      el.hidden = true;
    }
  }

  updateSingleCamera(c) {
    const old = this.cameraGroups.get(c.id);
    if (old) {
      this._disposeObject(old);
      this.camerasRoot.remove(old);
    }
    // Outside the drawn window of a large region the camera appears once the view moves there.
    if (old || c.id === this.state.activeCameraId || this.cameraGroups.size < this.cameraDrawLimit()) {
      const grp = this._createCameraGizmo(c);
      this.camerasRoot.add(grp);
      this.cameraGroups.set(c.id, grp);
    }
    this.rebuildSightlines();
  }

  _effectiveCam(c) {
    const a = c.adjustments || { dx: 0, dy: 0, dz: 0, d_yaw: 0, d_pitch: 0, d_roll: 0, d_fov: 0 };
    return {
      x: c.x + a.dx,
      y: c.y + a.dy,
      z: c.z + a.dz,
      yaw: c.yaw + a.d_yaw,
      pitch: c.pitch + a.d_pitch,
      roll: c.roll + a.d_roll,
      fov: Math.max(20, Math.min(150, c.fov + a.d_fov)),
      aspect: (c.width || 1024) / Math.max(1, c.height || 768),
    };
  }

  _cameraBasisThree(yawDeg, pitchDeg, rollDeg) {
    const yaw = THREE.MathUtils.degToRad(yawDeg);
    const pitch = THREE.MathUtils.degToRad(pitchDeg);
    const roll = THREE.MathUtils.degToRad(rollDeg);

    const sy = Math.sin(yaw), cy = Math.cos(yaw);
    const sp = Math.sin(pitch), cp = Math.cos(pitch);

    // ENU (X, Y, Z) -> Three (X, Y, -Z)
    const forward = new THREE.Vector3(sy * cp, sp, -cy * cp).normalize();
    const right0 = new THREE.Vector3(cy, 0, sy).normalize();
    const up0 = new THREE.Vector3().crossVectors(right0, forward).normalize();

    const sr = Math.sin(roll), cr = Math.cos(roll);
    const right = right0.clone().multiplyScalar(cr).addScaledVector(up0, -sr);
    const up = right0.clone().multiplyScalar(sr).addScaledVector(up0, cr);
    return { forward, right, up };
  }

  _createCameraGizmo(c) {
    const group = new THREE.Group();
    group.userData.cameraId = c.id;
    const isActive = this.state.activeCameraId === c.id;
    const p = this._effectiveCam(c);
    const pos = new THREE.Vector3(p.x, p.y, -p.z);
    const color = c.capture_status === "black" ? 0xf04444
      : c.capture_status === "pending_pose" ? 0xffaa22
      : c.image_url ? 0x22c55e
      : c.enabled ? 0x38bdf8 : 0x707070;

    // Camera body sphere
    const bodyGeo = new THREE.SphereGeometry(isActive ? 1.2 : 0.85, 12, 10);
    const bodyMat = new THREE.MeshStandardMaterial({
      color,
      emissive: isActive ? color : 0x000000,
      emissiveIntensity: isActive ? 0.55 : 0.0,
      roughness: 0.4,
    });
    const body = new THREE.Mesh(bodyGeo, bodyMat);
    body.position.copy(pos);
    body.userData.cameraId = c.id;
    group.add(body);

    // Ground tripod stem
    const stemGeo = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(pos.x, 0, pos.z),
      pos,
    ]);
    group.add(new THREE.Line(stemGeo, new THREE.LineBasicMaterial({ color: 0x64748b, transparent: true, opacity: 0.5 })));

    // FOV Frustum pyramid
    const { forward, right, up } = this._cameraBasisThree(p.yaw, p.pitch, p.roll);
    const len = isActive ? 7.5 : 4.2;
    const halfW = len * Math.tan(THREE.MathUtils.degToRad(p.fov * 0.5));
    const halfH = halfW / p.aspect;

    const centerFar = pos.clone().addScaledVector(forward, len);
    const cTL = centerFar.clone().addScaledVector(right, -halfW).addScaledVector(up, halfH);
    const cTR = centerFar.clone().addScaledVector(right, halfW).addScaledVector(up, halfH);
    const cBR = centerFar.clone().addScaledVector(right, halfW).addScaledVector(up, -halfH);
    const cBL = centerFar.clone().addScaledVector(right, -halfW).addScaledVector(up, -halfH);

    const frustumPts = [
      pos, cTL, pos, cTR, pos, cBR, pos, cBL,
      cTL, cTR, cTR, cBR, cBR, cBL, cBL, cTL,
    ];
    const fGeo = new THREE.BufferGeometry().setFromPoints(frustumPts);
    const fMat = new THREE.LineBasicMaterial({
      color,
      transparent: true,
      opacity: isActive ? 1.0 : (c.enabled || c.capture_status === "black" ? 0.85 : 0.55),
    });
    const fLines = new THREE.LineSegments(fGeo, fMat);
    fLines.userData.cameraId = c.id;
    group.add(fLines);

    if (c.image_url && c.capture_status !== "black") {
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.Float32BufferAttribute([
        ...cTL.toArray(), ...cBL.toArray(), ...cTR.toArray(),
        ...cTR.toArray(), ...cBL.toArray(), ...cBR.toArray(),
      ], 3));
      geo.setAttribute("uv", new THREE.Float32BufferAttribute([0,1, 0,0, 1,1, 1,1, 0,0, 1,0], 2));
      const texture = new THREE.TextureLoader().load(`${c.image_url}?v=${this.state.textureVersion}`);
      texture.colorSpace = THREE.SRGBColorSpace;
      const plane = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: texture, side: THREE.DoubleSide, color: c.enabled ? 0xffffff : 0x777777, transparent: true, opacity: c.enabled ? 0.9 : 0.45 }));
      plane.userData.cameraId = c.id;
      group.add(plane);
    }

    return group;
  }

  rebuildSightlines() {
    this._clearGroup(this.sightlinesRoot);
    if (!this.showSightlines) return;

    const pts = [];
    const pairs = new Set();
    const buildingIds = this.sightlineFocus === "building" ? this.state.selectedBuildingIds : [];
    if (this.sightlineFocus === "camera") {
      const camera = this.state.cameras.get(this.state.activeCameraId);
      if (camera && camera.enabled !== false) {
        for (const bid of camera.visible_building_ids || []) pairs.add(`${camera.id}\t${bid}`);
      }
    }
    for (const bid of buildingIds) {
      const b = this.state.buildings.get(bid);
      if (!b) continue;
      for (const cid of b.observing_camera_ids || []) pairs.add(`${cid}\t${bid}`);
    }
    for (const pair of pairs) {
      const [cid, bid] = pair.split("\t");
      const c = this.state.cameras.get(cid);
      const b = this.state.buildings.get(bid);
      if (!c || !b || c.enabled === false) continue;
      const p = this._effectiveCam(c);
      pts.push(p.x, p.y, -p.z, b.centroid_local[0], (b.height || 12) * 0.45, -b.centroid_local[1]);
    }
    if (!pts.length) return;
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
    const mat = new THREE.LineBasicMaterial({
      color: 0xf59e0b,
      transparent: true,
      opacity: 0.55,
    });
    this.sightlinesRoot.add(new THREE.LineSegments(geo, mat));
  }

  fitScene(preset = "iso") {
    const box = new THREE.Box3();
    const largeRegion = this._isLargeRegionLOD();
    if (largeRegion) {
      const width = Number(this.state.meta?.region_width_m) || 2000;
      const height = Number(this.state.meta?.region_height_m) || 2000;
      box.setFromCenterAndSize(new THREE.Vector3(0, 8, 0), new THREE.Vector3(width, 24, height));
    } else if (this.buildingsRoot.children.length > 0) {
      box.setFromObject(this.buildingsRoot);
    } else if (this.camerasRoot.children.length > 0) {
      box.setFromObject(this.camerasRoot);
    } else {
      return;
    }
    const center = new THREE.Vector3();
    const size = new THREE.Vector3();
    box.getCenter(center);
    box.getSize(size);
    const radius = Math.max(25, size.length() * 0.6);
    // Keep the user's orbit pivot when OSM batches finish or a large scene is refreshed.
    const viewCenter = largeRegion && this.hasFitScene ? this.controls.target.clone() : center;
    this.controls.target.copy(viewCenter);
    if (preset === "top") {
      this.camera.position.set(viewCenter.x, viewCenter.y + radius * 1.45, viewCenter.z + 0.01);
    } else {
      this.camera.position.set(
        viewCenter.x + radius * 0.85,
        viewCenter.y + radius * 0.78,
        viewCenter.z + radius * 0.95
      );
    }
    const regionSpan = Math.hypot(size.x, size.z);
    this.controls.maxDistance = Math.max(this.controls.maxDistance, regionSpan * 2.2);
    this.camera.far = Math.max(this.camera.far, regionSpan * 5);
    this.controls.maxPolarAngle = Math.PI * 0.495;
    this.camera.up.set(0, 1, 0);
    this.camera.fov = 48;
    this.camera.updateProjectionMatrix();
    this.controls.update();
    this.hasFitScene = true;
    if (largeRegion) {
      this.rebuildAllBuildings();
      this.rebuildSightlines();
    }
  }

  jumpToActiveStreetCamera() {
    const cam = this.state.cameras.get(this.state.activeCameraId);
    if (!cam) return;
    const p = this._effectiveCam(cam);
    const pos = new THREE.Vector3(p.x, p.y, -p.z);
    const { forward, up } = this._cameraBasisThree(p.yaw, p.pitch, p.roll);

    // Fit the capture's full field of view inside the current viewport.
    const hfovRad = THREE.MathUtils.degToRad(p.fov);
    const vfovRad = 2 * Math.atan(Math.tan(hfovRad / 2) / Math.min(p.aspect, this.camera.aspect));
    this.camera.fov = THREE.MathUtils.radToDeg(vfovRad);
    this.camera.updateProjectionMatrix();

    // The orbit view's limit would move the camera above any upward-looking target.
    this.controls.maxPolarAngle = Math.PI;
    this.controls.enableDamping = false;
    this.controls.update();
    this.camera.position.copy(pos);
    this.camera.up.copy(up);
    this.controls.target.copy(pos).addScaledVector(forward, 18.0);
    this.controls.update();
    this.controls.enableDamping = true;
  }

  _clearGroup(grp) {
    while (grp.children.length) {
      const child = grp.children.pop();
      this._disposeObject(child);
    }
  }

  _disposeObject(obj) {
    obj.traverse((node) => {
      if (node.geometry) node.geometry.dispose();
      if (node.material) {
        const materials = Array.isArray(node.material) ? node.material : [node.material];
        for (const material of materials) {
          material.map?.dispose();
          material.dispose();
        }
      }
    });
  }

  _animate() {
    if (this.disposed) return;
    this.animationFrame = requestAnimationFrame(() => this._animate());
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  }

  dispose() {
    this.disposed = true;
    if (this.animationFrame !== null) cancelAnimationFrame(this.animationFrame);
    if (this.buildingDrawFrame !== null) cancelAnimationFrame(this.buildingDrawFrame);
    if (this.cameraDrawFrame !== null) cancelAnimationFrame(this.cameraDrawFrame);
    if (this.largeWindowRefreshTimer) clearTimeout(this.largeWindowRefreshTimer);
    if (this.sightlineRefreshTimer) clearTimeout(this.sightlineRefreshTimer);
    this._resizeObserver?.disconnect();
    this.controls?.dispose();
    const geometries = new Set(), materials = new Set();
    this.scene?.traverse((node) => {
      if (node.geometry) geometries.add(node.geometry);
      for (const material of (Array.isArray(node.material) ? node.material : [node.material])) {
        if (material) materials.add(material);
      }
    });
    for (const geometry of geometries) geometry.dispose();
    for (const material of materials) {
      material.map?.dispose();
      material.dispose();
    }
    this.renderer?.dispose();
  }
}
