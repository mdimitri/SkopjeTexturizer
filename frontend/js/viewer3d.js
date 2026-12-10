/**
 * Interactive Three.js 3D Viewer for OSM building prisms, reconstructed facade textures,
 * street-view camera frustums, sightlines, and full Scroll/Pan/Rotate/Select controls.
 */
import * as THREE from "three";
import { OrbitControls } from "three/addons/OrbitControls.js";
import { createFacadeAssetMesh } from "./facade_assets.js";

const STATUS_COLORS = {
  pending: 0x64748b,
  segmented: 0x3b82f6,
  calibrated: 0x0d9488,
  reconstructed: 0xe2e8f0,
};

export class Viewer3D {
  constructor(canvas, state, callbacks) {
    this.canvas = canvas;
    this.state = state;
    this.callbacks = callbacks || {};
    this.toolMode = "orbit"; // 'orbit' | 'pan' | 'select'
    this.showTextures = false;
    this.showWireframe = false;
    this.showCameras = true;
    this.showSightlines = true;

    this.buildingGroups = new Map();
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
    this.controls.maxPolarAngle = Math.PI * 0.495;
    this.controls.minDistance = 2.0;
    this.controls.maxDistance = 650.0;
    this.controls.target.set(0, 4, 0);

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

  setDisplayOptions({ showTextures, showWireframe, showCameras, showSightlines }) {
    if (showTextures !== undefined) this.showTextures = showTextures;
    if (showWireframe !== undefined) this.showWireframe = showWireframe;
    if (showCameras !== undefined) {
      this.showCameras = showCameras;
      this.camerasRoot.visible = showCameras;
    }
    if (showSightlines !== undefined) {
      this.showSightlines = showSightlines;
      this.sightlinesRoot.visible = showSightlines;
    }
    this.rebuildAllBuildings();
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
      const bid = this._findUserData(hit.object, "buildingId");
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
    for (const b of this.state.buildings.values()) {
      const grp = this._createBuildingMesh(b);
      this.buildingsRoot.add(grp);
      this.buildingGroups.set(b.id, grp);
    }
  }

  updateSingleBuilding(b) {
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

  _createBuildingMesh(b) {
    const group = new THREE.Group();
    group.userData.buildingId = b.id;
    const isSelected = this.state.selectedBuildingIds.has(b.id);
    const h = Math.max(2.0, Number(b.height) || 12.0);
    const baseColor = isSelected ? 0x38bdf8 : (STATUS_COLORS[b.status] || 0x64748b);

    // 1. Build each facade wall as its own UV-mapped quad so street-view textures map 1:1
    for (const fac of b.facades || []) {
      const x0 = fac.p0[0], z0 = -fac.p0[1];
      const x1 = fac.p1[0], z1 = -fac.p1[1];

      const positions = new Float32Array([
        x0, 0, z0,
        x1, 0, z1,
        x1, h, z1,
        x0, h, z0,
      ]);
      const uvs = new Float32Array([
        0, 0,
        1, 0,
        1, 1,
        0, 1,
      ]);
      const indices = [0, 1, 2, 0, 2, 3];

      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
      geo.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
      geo.setIndex(indices);
      geo.computeVertexNormals();

      const hasTex = this.showTextures && fac.texture_url && b.status === "reconstructed";
      const facadeColor = fac.main_color_rgb
        ? ((fac.main_color_rgb[0] << 16) | (fac.main_color_rgb[1] << 8) | fac.main_color_rgb[2])
        : baseColor;
      const mat = new THREE.MeshStandardMaterial({
        color: hasTex ? 0xffffff : facadeColor,
        roughness: hasTex ? 0.85 : 0.72,
        metalness: 0.05,
        wireframe: this.showWireframe,
        emissive: isSelected ? new THREE.Color(0x0284c7) : new THREE.Color(0x000000),
        emissiveIntensity: isSelected ? (hasTex ? 0.22 : 0.35) : 0.0,
        side: THREE.DoubleSide,
      });

      if (hasTex) {
        const url = `${fac.texture_url}?v=${this.state.textureVersion}`;
        this.textureLoader.load(url, (tex) => {
          tex.colorSpace = THREE.SRGBColorSpace;
          tex.anisotropy = 4;
          mat.map = tex;
          mat.needsUpdate = true;
        });
      }

      const wallMesh = new THREE.Mesh(geo, mat);
      wallMesh.userData.buildingId = b.id;
      group.add(wallMesh);
    }

    // 2. Roof polygon cap
    if (b.footprint_local && b.footprint_local.length >= 3) {
      const shape = new THREE.Shape();
      b.footprint_local.forEach((p, idx) => {
        // Shape is in XY; rotateX(-PI/2) maps (x, y) -> (x, 0, -y) which matches ENU (X, Z) -> Three (X, -Z)!
        if (idx === 0) shape.moveTo(p[0], p[1]);
        else shape.lineTo(p[0], p[1]);
      });
      shape.closePath();

      const roofGeo = new THREE.ShapeGeometry(shape);
      roofGeo.rotateX(-Math.PI / 2);
      const roofMat = new THREE.MeshStandardMaterial({
        color: isSelected ? 0x38bdf8 : (b.status === "reconstructed" ? 0x475569 : baseColor),
        roughness: 0.88,
        metalness: 0.05,
        wireframe: this.showWireframe,
        emissive: isSelected ? new THREE.Color(0x0284c7) : new THREE.Color(0x000000),
        emissiveIntensity: isSelected ? 0.3 : 0.0,
        side: THREE.DoubleSide,
      });
      const roofMesh = new THREE.Mesh(roofGeo, roofMat);
      roofMesh.position.y = h + 0.02;
      roofMesh.userData.buildingId = b.id;
      group.add(roofMesh);

      // 3. Crisp architectural roofline + vertical corner edges
      const edgePts = [];
      const fp = b.footprint_local;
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

    const catalogById = this.state.elementCatalogById || new Map();
    for (const placement of b.facade_elements || []) {
      const asset = catalogById.get(placement.model_id);
      if (!asset) continue;
      const element = createFacadeAssetMesh(THREE, asset, placement, b.id);
      if (placement.mount === "roof") {
        const fp = b.footprint_local || [];
        if (fp.length < 3) continue;
        const xs = fp.map((p) => p[0]);
        const zs = fp.map((p) => p[1]);
        const cx = (Math.min(...xs) + Math.max(...xs)) * 0.5;
        const cz = (Math.min(...zs) + Math.max(...zs)) * 0.5;
        const roofScale = Math.max(0.05, Number(placement.height) || asset.height) / asset.height;
        element.position.set(cx, h + asset.height * roofScale * 0.5, -cz);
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
        const y = h * placement.v;
        element.position.set(wx + normal.x * 0.035, y, -wz + normal.z * 0.035);
        element.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(tangent, up, normal));
      }
      group.add(element);
    }

    return group;
  }

  rebuildAllCameras() {
    this._clearGroup(this.camerasRoot);
    this.cameraGroups.clear();
    for (const c of this.state.cameras.values()) {
      const grp = this._createCameraGizmo(c);
      this.camerasRoot.add(grp);
      this.cameraGroups.set(c.id, grp);
    }
    this.camerasRoot.visible = this.showCameras;
  }

  updateSingleCamera(c) {
    const old = this.cameraGroups.get(c.id);
    if (old) {
      this._disposeObject(old);
      this.camerasRoot.remove(old);
    }
    const grp = this._createCameraGizmo(c);
    this.camerasRoot.add(grp);
    this.cameraGroups.set(c.id, grp);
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
      fov: Math.max(25, Math.min(145, c.fov + a.d_fov)),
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

    // Camera body sphere
    const bodyGeo = new THREE.SphereGeometry(isActive ? 0.72 : 0.48, 12, 10);
    const bodyMat = new THREE.MeshStandardMaterial({
      color: isActive ? 0xf59e0b : (c.calibrated ? 0x14b8a6 : 0x38bdf8),
      emissive: isActive ? 0xd97706 : 0x000000,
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
      color: isActive ? 0xfbbf24 : (c.segmented ? 0x38bdf8 : 0x94a3b8),
      transparent: true,
      opacity: isActive ? 0.95 : 0.48,
    });
    const fLines = new THREE.LineSegments(fGeo, fMat);
    fLines.userData.cameraId = c.id;
    group.add(fLines);

    return group;
  }

  rebuildSightlines() {
    this._clearGroup(this.sightlinesRoot);
    if (!this.showSightlines) return;

    const pts = [];
    for (const bid of this.state.selectedBuildingIds) {
      const b = this.state.buildings.get(bid);
      if (!b) continue;
      const bx = b.centroid_local[0];
      const by = (b.height || 12) * 0.45;
      const bz = -b.centroid_local[1];
      for (const cid of b.observing_camera_ids || []) {
        const c = this.state.cameras.get(cid);
        if (!c) continue;
        const p = this._effectiveCam(c);
        pts.push(p.x, p.y, -p.z, bx, by, bz);
      }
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
    if (this.buildingsRoot.children.length > 0) {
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

    this.controls.target.copy(center);
    if (preset === "top") {
      this.camera.position.set(center.x, center.y + radius * 1.45, center.z + 0.01);
    } else {
      this.camera.position.set(
        center.x + radius * 0.85,
        center.y + radius * 0.78,
        center.z + radius * 0.95
      );
    }
    this.camera.fov = 48;
    this.camera.updateProjectionMatrix();
    this.controls.update();
  }

  jumpToActiveStreetCamera() {
    const cam = this.state.cameras.get(this.state.activeCameraId);
    if (!cam) return;
    const p = this._effectiveCam(cam);
    const pos = new THREE.Vector3(p.x, p.y, -p.z);
    const { forward } = this._cameraBasisThree(p.yaw, p.pitch, p.roll);

    // Match vertical FOV from horizontal FOV
    const hfovRad = THREE.MathUtils.degToRad(p.fov);
    const vfovRad = 2 * Math.atan(Math.tan(hfovRad / 2) / this.camera.aspect);
    this.camera.fov = THREE.MathUtils.clamp(THREE.MathUtils.radToDeg(vfovRad), 25, 110);
    this.camera.updateProjectionMatrix();

    this.camera.position.copy(pos);
    this.controls.target.copy(pos).addScaledVector(forward, 18.0);
    this.controls.update();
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
        if (Array.isArray(node.material)) node.material.forEach((m) => m.dispose());
        else node.material.dispose();
      }
    });
  }

  _animate() {
    requestAnimationFrame(() => this._animate());
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  }
}
