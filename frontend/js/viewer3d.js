/**
 * Interactive Three.js 3D Viewer for OSM building prisms and fitted facade geometry,
 * street-view camera frustums, sightlines, and full Scroll/Pan/Rotate/Select controls.
 */
import * as THREE from "three";
import { OrbitControls } from "three/addons/OrbitControls.js";
import { createFacadeAssetMesh } from "./facade_assets.mjs";

const PRISM_COLOR = 0x64748b;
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

export class Viewer3D {
  constructor(canvas, state, callbacks) {
    this.canvas = canvas;
    this.state = state;
    this.callbacks = callbacks || {};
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
      powerPreference: "high-performance",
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

  rebuildAllBuildings() {
    this._clearGroup(this.buildingsRoot);
    this.buildingGroups.clear();
    const isLarge = this._isLargeRegionLOD();
    let buildings;
    if (isLarge) {
      this._rebuildLargeBuildingIndex();
      buildings = this._largeRegionBuildingsForView();
    } else buildings = this.state.buildings.values();
    this.buildingDrawQueue = [...buildings];
    this.buildingDrawIndex = 0;
    this.buildingDrawTotal = this.buildingDrawQueue.length;
    if (this.buildingDrawFrame !== null) cancelAnimationFrame(this.buildingDrawFrame);
    this.buildingDrawFrame = null;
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
      while (this.buildingDrawIndex < this.buildingDrawQueue.length && performance.now() < deadline) {
        const b = this.buildingDrawQueue[this.buildingDrawIndex++];
        const old = this.buildingGroups.get(b.id);
        if (old) {
          this._disposeObject(old);
          this.buildingsRoot.remove(old);
        }
        const group = this._createBuildingMesh(b);
        this.buildingsRoot.add(group);
        this.buildingGroups.set(b.id, group);
      }
      this._updateDrawProgress();
      if (this.buildingDrawIndex < this.buildingDrawQueue.length) this.buildingDrawFrame = requestAnimationFrame(draw);
      else {
        this.buildingDrawQueue = [];
        this.buildingDrawIndex = 0;
        this.buildingDrawTotal = 0;
      }
    };
    this.buildingDrawFrame = requestAnimationFrame(draw);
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

  _createBuildingMesh(b) {
    const group = new THREE.Group();
    group.userData.buildingId = b.id;
    const isSelected = this.state.selectedBuildingIds.has(b.id);
    const showFit = this.buildingView === "fitted";
    if (showFit && Object.keys(b.fitted_axes || {}).length) {
      b = { ...b, facades: b.facades.filter(f => b.fitted_axes[f.index])
        .map(f => ({ ...f, ...b.fitted_axes[f.index] })) };
    }
    const footprint = showFit && b.fitted_footprint_local?.length ? b.fitted_footprint_local : b.footprint_local;
    const height = Math.max(2.0, Number(showFit ? b.height : b.osm_height) || 12.0);
    const regionArea = Number(this.state.meta?.region_width_m) * Number(this.state.meta?.region_height_m);
    if ((this.state.meta?.large_region_lod || regionArea > 2_000_000) && footprint?.length >= 3) {
      return this._createOverviewBuildingMesh(b, footprint, height, isSelected);
    }
    const spans = showFit ? (b.facades || []).flatMap(f => f.roof_spans || []) : [];
    const h = Math.min(height, ...spans.map(s => Math.min(s.left_m, s.right_m) - 0.4));

    for (const facade of b.facades || []) {
      group.add(this._createFacadeWall(b.id, facade, h, showFit));
      if (showFit && facade.roof_spans?.length && facade.depth_donor_face == null) {
        const rear = b.facades.find(f => f.depth_donor_face === facade.index && f.roof_spans?.length);
        group.add(this._createRoofWings(b.id, facade, h, rear, b.facades));
      }
    }

    // 2. Roof polygon cap
    if (footprint?.length >= 3) {
      const shape = new THREE.Shape();
      footprint.forEach((p, idx) => {
        // Shape is in XY; rotateX(-PI/2) maps (x, y) -> (x, 0, -y) which matches ENU (X, Z) -> Three (X, -Z)!
        if (idx === 0) shape.moveTo(p[0], p[1]);
        else shape.lineTo(p[0], p[1]);
      });
      shape.closePath();

      const roofGeo = new THREE.ShapeGeometry(shape);
      roofGeo.rotateX(-Math.PI / 2);
      const roofMat = new THREE.MeshStandardMaterial({
        color: showFit && b.status === "reconstructed" ? 0x475569 : PRISM_COLOR,
        roughness: 0.88,
        metalness: 0.05,
        wireframe: this.showWireframe,
        side: THREE.DoubleSide,
      });
      const roofMesh = new THREE.Mesh(roofGeo, roofMat);
      roofMesh.position.y = h + 0.02;
      roofMesh.userData.buildingId = b.id;
      group.add(roofMesh);

      // 3. Crisp architectural roofline + vertical corner edges
      const edgePts = [];
      const fp = footprint;
      for (let i = 0; i < fp.length; i++) {
        const a = fp[i];
        const c = fp[(i + 1) % fp.length];
        // Roof edge
        edgePts.push(a[0], h + 0.05, -a[1], c[0], h + 0.05, -c[1]);
        // Vertical corner edge
        edgePts.push(a[0], 0.02, -a[1], a[0], h + 0.05, -a[1]);
      }
      const lineGeo = new THREE.BufferGeometry();
      lineGeo.setAttribute("position", new THREE.Float32BufferAttribute(edgePts, 3));
      const lineMat = new THREE.LineBasicMaterial({
        color: isSelected ? 0x7dd3fc : 0x0f172a,
        transparent: true,
        opacity: isSelected ? 1.0 : 0.55,
      });
      group.add(new THREE.LineSegments(lineGeo, lineMat));
    }

    if (!showFit) return group;

    for (const placement of b.facade_elements || []) {
      if (placement.source === "inferred" && !this.showInferred) continue;
      const facade = (b.facades || []).find((item) => item.index === placement.facade_index);
      const element = placement.outline_uv?.length >= 3 && facade
        ? this._createObservedElement(placement, facade, h, b.id)
        : placement.rectangular
          ? this._createRectangle(placement, b.id)
          : createFacadeAssetMesh(THREE, placement, b.id);
      if (placement.mount === "roof") {
        const fp = b.footprint_local?.length >= 3 ? b.footprint_local : (footprint || []);
        if (fp.length < 3) continue;
        const primary = (b.facades || []).reduce(
          (best, f) => (!best || (f.length || 0) > (best.length || 0) ? f : best),
          null,
        );
        const dx = primary ? primary.p1[0] - primary.p0[0] : 1;
        const dz = primary ? primary.p1[1] - primary.p0[1] : 0;
        const flen = Math.max(0.01, Math.hypot(dx, dz));
        const axU = [dx / flen, dz / flen];
        const axV = [-axU[1], axU[0]];
        const us = fp.map((p) => p[0] * axU[0] + p[1] * axU[1]);
        const vs = fp.map((p) => p[0] * axV[0] + p[1] * axV[1]);
        const uMin = Math.min(...us), uMax = Math.max(...us);
        const vMin = Math.min(...vs), vMax = Math.max(...vs);
        const pu = uMin + (placement.u ?? 0.5) * (uMax - uMin);
        const pv = vMin + (placement.v ?? 0.5) * (vMax - vMin);
        const rx = pu * axU[0] + pv * axV[0];
        const rz = pu * axU[1] + pv * axV[1];
        const lift = Number(placement.surface_offset_m) || 0;
        const roofH = Math.max(0.05, Number(placement.height) || 0.5);
        element.position.set(rx, h + lift + roofH * 0.5, -rz);
        const tangent = new THREE.Vector3(axU[0], 0, -axU[1]);
        const up = new THREE.Vector3(0, 1, 0);
        const normal = new THREE.Vector3(axV[0], 0, -axV[1]);
        element.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(tangent, up, normal));
      } else {
        const fac = (b.facades || []).find((item) => item.index === placement.facade_index);
        if (!fac) continue;
        const dx = fac.p1[0] - fac.p0[0];
        const dz = fac.p1[1] - fac.p0[1];
        const length = Math.max(0.01, Math.hypot(dx, dz));
        const tangent = new THREE.Vector3(dx / length, 0, -dz / length);
        const normal = new THREE.Vector3(fac.normal[0], 0, -fac.normal[1]);
        const up = new THREE.Vector3(0, 1, 0);
        const wx = fac.p0[0] + dx * placement.u;
        const wz = fac.p0[1] + dz * placement.u;
        const y = (fac.roof_spans?.length || fac.cross_roof_camera ? height : h) * placement.v;
        const piece = fac.pieces?.find((part) =>
          placement.u >= part.u0 && placement.u <= part.u1 &&
          placement.v >= part.v0 && placement.v <= part.v1);
        const offset = placement.surface_offset_m != null
          ? placement.surface_offset_m + 0.008 : (piece?.offset_m || 0) + 0.035;
        element.position.set(wx + normal.x * offset, y, -wz + normal.z * offset);
        element.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(tangent, up, normal));
      }
      group.add(element);
    }

    return group;
  }

  _createOverviewBuildingMesh(building, footprint, height, isSelected) {
    const group = new THREE.Group();
    group.userData.buildingId = building.id;
    const shape = new THREE.Shape();
    footprint.forEach(([x, z], index) => {
      if (index === 0) shape.moveTo(x, z);
      else shape.lineTo(x, z);
    });
    shape.closePath();
    const geometry = new THREE.ExtrudeGeometry(shape, { depth: height, bevelEnabled: false });
    geometry.rotateX(-Math.PI / 2);
    const mesh = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({
      color: isSelected ? 0x7dd3fc : PRISM_COLOR,
      roughness: 0.9,
      wireframe: this.showWireframe,
    }));
    mesh.position.y = 0.02;
    mesh.userData.buildingId = building.id;
    group.add(mesh);
    return group;
  }

  _createRoofWings(buildingId, facade, deck, rear, faces) {
    // Mirrored eaves share one continuous slab even on a tapered footprint.
    // An unpaired eave still terminates on the flat inner roof.
    const vertices = [], colors = [];
    const point = (u, y, d, opposite = false) => {
      const { p0, p1, normal } = opposite ? rear : facade;
      const t = opposite ? 1 - u : u;
      return [
        p0[0] + (p1[0] - p0[0]) * t + normal[0] * d, y,
        -(p0[1] + (p1[1] - p0[1]) * t + normal[1] * d),
      ];
    };
    const tint = new THREE.Color();
    const section = facade.cross_roof;
    const corner = facade.cross_roof_corner;
    const ends = faces.filter(f => f !== facade && f.cross_roof_camera);
    const roofTop = (a,b,c,d,slab,fascia) => {
      const saved = tint.clone();
      if (slab) tint.setHex(fascia ? (fascia[0]<<16)|(fascia[1]<<8)|fascia[2] : 0x59606a);
      quad(a,b,c,d,1.12);
      tint.copy(saved);
    };
    const quad = (a, b, c, d, shade) => {
      for (const v of [a, b, c, a, c, d]) {
        vertices.push(...v);
        colors.push(tint.r * shade, tint.g * shade, tint.b * shade);
      }
    };
    for (const s of facade.roof_spans) {
      const { u0, u1, left_m: l, right_m: r, offset_m: depth, color_rgb: rgb } = s;
      const block = (front, back, y0, y1, top0, top1, far = false) => {
        const join = rear && back == null;
        if (join && section?.length) {
          // Sweep the measured short-side profile from eave to eave.
          // Keep the bottom of the supporting walls at the common deck.
          const slab = y0 !== deck;
          const sample = (u, y, t) => {
            const start = point(u, y, front), end = point(u, y, front, true);
            const p = start.map((x, i) => x + (end[i] - x) * t);
            if (corner) {
              const [atEnd, split, x, z] = corner;
              const weight = (atEnd ? u : 1 - u) * Math.min(t / split, (1-t)/(1-split));
              const first = point(atEnd, y, 0), last = point(atEnd, y, 0, true);
              p[0] += weight * (x - first[0] - split * (last[0] - first[0]));
              p[2] += weight * (-z - first[2] - split * (last[2] - first[2]));
            }
            return p;
          };
          let previous;
          for (const [t, rise] of section) {
            const a = sample(u0, y0+(slab ? rise : 0), t), b = sample(u1, y1+(slab ? rise : 0), t);
            const c = sample(u1, top1+rise, t), d = sample(u0, top0+rise, t);
            if (t === 0 || t === 1) quad(a,b,c,d,1);
            if (previous) {
              const [e,f,g,j] = previous;
              roofTop(d,c,g,j,back == null && y0 !== deck, s.fascia_rgb); quad(a,b,f,e,.56);
              const edge = (u, p, q, r, s) => {
                if (!slab && (u === 0 || u === 1)) {
                  const ref = u === 0 ? facade.p0 : facade.p1;
                  const distance = f => Math.min(...[f.p0,f.p1].map(v => Math.hypot(v[0]-ref[0],v[1]-ref[1])));
                  const side = ends.find(f => distance(f) < facade.length * .35);
                  if (!side) return quad(p,q,r,s,.72);
                  const dx = side.p1[0]-side.p0[0], dz = side.p1[1]-side.p0[1];
                  const v = (((p[0]+q[0])/2-side.p0[0])*dx + (-(p[2]+q[2])/2-side.p0[1])*dz) / (dx*dx+dz*dz);
                  const rgb = side.pieces.find(k => k.v1 === 1 && k.u0<=v && v<=k.u1)?.color_rgb;
                  if (rgb) {
                    const saved = tint.clone();
                    tint.setHex((rgb[0]<<16)|(rgb[1]<<8)|rgb[2]);
                    quad(p,q,r,s,1);
                    tint.copy(saved);
                    return;
                  }
                }
                quad(p,q,r,s,.72);
              };
              edge(u0,a,e,j,d); edge(u1,b,f,g,c);
            }
            previous = [a,b,c,d];
          }
          return;
        }
        const depthAtBack = back ?? (join ? front : -4.5);
        const a = point(u0, y0, front, far), b = point(u1, y1, front, far);
        const c = point(u1, top1, front, far), d = point(u0, top0, front, far);
        const e = point(u0, y0, depthAtBack, far || join), f = point(u1, y1, depthAtBack, far || join);
        const g = point(u1, top1, depthAtBack, far || join), j = point(u0, top0, depthAtBack, far || join);
        quad(a,b,c,d,1); quad(e,f,g,j,join ? 1 : .8);
        quad(a,e,j,d,.72); quad(b,f,g,c,.72);
        roofTop(d,c,g,j,back == null && y0 !== deck, s.fascia_rgb); quad(a,b,f,e,.56);
      };
      tint.setHex((rgb[0] << 16) | (rgb[1] << 8) | rgb[2]);
      if (s.overhang_m) {
        block(depth+s.overhang_m, depth, s.soffit_m, s.soffit_m, l-.32, r-.32);
        if (rear) block(depth+s.overhang_m, depth, s.soffit_m, s.soffit_m, l-.32, r-.32, true);
        const base = facade.main_color_rgb;
        tint.setHex((base[0] << 16) | (base[1] << 8) | base[2]);
      }
      block(depth, null, deck, deck, l-.32, r-.32);
      const fascia = s.fascia_rgb;
      tint.setHex(fascia ? (fascia[0]<<16)|(fascia[1]<<8)|fascia[2] : 0x59606a);
      block(s.canopy_m, null, l-.32, r-.32, l, r);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(vertices, 3));
    geo.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
    const mesh = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({
      vertexColors: true, side: THREE.DoubleSide, wireframe: this.showWireframe, toneMapped: false,
    }));
    mesh.userData.buildingId = buildingId;
    return mesh;
  }

  _createFacadeWall(buildingId, facade, height, showFit) {
    const dx = facade.p1[0] - facade.p0[0];
    const dz = facade.p1[1] - facade.p0[1];
    const pieces = showFit && facade.pieces?.length ? facade.pieces : [{
      u0: 0, u1: 1, v0: 0, v1: 1, offset_m: 0, color_rgb: showFit ? facade.main_color_rgb : null,
    }];

    const grid = new Map(pieces.map((piece) => [`${piece.u0},${piece.v0}`, piece]));
    const vertices = [], colors = [];
    const vertex = (u, v, offset) => [
      facade.p0[0] + dx * u + facade.normal[0] * offset, v * height,
      -(facade.p0[1] + dz * u + facade.normal[1] * offset),
    ];
    const vertexColor = new THREE.Color();
    const addQuad = (corners, shade = 1) => {
      for (const index of [0, 1, 2, 0, 2, 3]) {
        const [u, v, depth] = corners[index];
        vertices.push(...vertex(u, v, depth));
        colors.push(vertexColor.r * shade, vertexColor.g * shade, vertexColor.b * shade);
      }
    };
    for (const piece of pieces) {
      const { u0, v0, u1, v1, offset_m: depth, color_rgb: rgb } = piece;
      vertexColor.setHex(rgb ? (rgb[0] << 16) | (rgb[1] << 8) | rgb[2] : PRISM_COLOR);
      addQuad([[u0, v0, depth], [u1, v0, depth], [u1, v1, depth], [u0, v1, depth]]);
      // Close displacements at neighboring panels and the original facade outline.
      const closeEdge = (u, v, endU, endV, neighborDepth) => {
        if (depth !== neighborDepth) {
          addQuad([[u, v, depth], [endU, endV, depth],
            [endU, endV, neighborDepth], [u, v, neighborDepth]], u === endU ? 0.79 : 0.88);
        }
      };
      const next = grid.get(`${u1},${v0}`);
      // Inset wings already meet the neighboring wall at their intersection.
      if (next || !showFit || !facade.joined_corners) {
        closeEdge(u1, v0, u1, v1, next?.offset_m || 0);
      }
      if (v1 !== 1 || !facade.joined_corners) {
        closeEdge(u0, v1, u1, v1, grid.get(`${u0},${v1}`)?.offset_m || 0);
      }
      if (u0 === 0 && !facade.joined_corners) closeEdge(u0, v0, u0, v1, 0);
      if (v0 === 0 && !facade.joined_corners) closeEdge(u0, v0, u1, v0, 0);
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(vertices, 3));
    geometry.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
    geometry.computeVertexNormals();
    const options = { vertexColors: true, side: THREE.DoubleSide, wireframe: this.showWireframe };
    const material = showFit && facade.pieces?.length
      ? new THREE.MeshBasicMaterial({ ...options, toneMapped: false })
      : new THREE.MeshStandardMaterial({ ...options, roughness: 0.8 });
    const wall = new THREE.Mesh(geometry, material);
    wall.userData.buildingId = buildingId;
    return wall;
  }

  _createRectangle(placement, buildingId) {
    const [r, g, b] = placement.color_rgb;
    const material = new THREE.MeshBasicMaterial({ color: (r << 16) | (g << 8) | b, toneMapped: false });
    const geometry = new THREE.BoxGeometry(placement.width, placement.height, placement.depth);
    if (placement.mount !== "roof") {
      geometry.translate(0, 0, placement.depth / 2);
    }
    const mesh = new THREE.Mesh(geometry, material);
    mesh.userData.buildingId = buildingId;
    mesh.userData.elementId = placement.id;
    return mesh;
  }

  _createObservedElement(placement, facade, height, buildingId) {
    const points = placement.outline_uv.map(([u, v]) =>
      new THREE.Vector2((u - placement.u) * facade.length, (v - placement.v) * height));
    const outline = new THREE.Shape(points);
    const geometry = new THREE.ExtrudeGeometry(outline, { depth: placement.depth, bevelEnabled: false });
    const [r, g, b] = placement.color_rgb;
    const color = (r << 16) | (g << 8) | b;
    const front = new THREE.MeshBasicMaterial({ color, toneMapped: false });
    const sides = new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(0.7), toneMapped: false });
    const mesh = new THREE.Mesh(geometry, [front, sides]);
    mesh.userData.buildingId = buildingId;
    mesh.userData.elementId = placement.id;
    if (placement.trim_color_rgb && points.length === 4) {
      const [red, green, blue] = placement.trim_color_rgb;
      const center = points.reduce((sum, p) => sum.add(p), new THREE.Vector2()).multiplyScalar(0.25);
      const insetX = Math.min(0.30, 0.10 / placement.width);
      const insetY = Math.min(0.30, 0.10 / placement.height);
      const hole = points.map((p) => new THREE.Vector2(
        p.x + (center.x - p.x) * insetX, p.y + (center.y - p.y) * insetY));
      const frame = new THREE.Shape(points);
      frame.holes.push(new THREE.Path(hole.reverse()));
      const trim = new THREE.Mesh(new THREE.ShapeGeometry(frame), new THREE.MeshBasicMaterial({
        color: (red << 16) | (green << 8) | blue, toneMapped: false, side: THREE.DoubleSide,
      }));
      trim.position.z = placement.depth + 0.009;
      mesh.add(trim);
    }
    return mesh;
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
    requestAnimationFrame(() => this._animate());
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  }
}
