// The library's Three.js preview. Geometry and site details are added over animation frames
// so the previous drawing remains usable while a new one is assembled.
import * as THREE from "three";
import { PreviewQueue } from "./preview_queue.js";
import { Viewer3D } from "/static/js/viewer3d.js?v=library-ui-4";

const PLAIN = {
  facade_elements: [], facades: [], fitted_axes: {}, fitted_footprint_local: [], observing_camera_ids: [], status: "reconstructed",
};
const TREE_COLORS = [0x668552, 0x829c60, 0x567957, 0x728849];

function disposeObject(root) {
  if (!root) return;
  const geometries = new Set(), materials = new Set();
  root.traverse((node) => {
    if (node.isInstancedMesh) node.dispose();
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
}

function temperatureColor(kelvin) {
  const t = Math.max(20, Math.min(65, kelvin / 100));
  const red = t <= 66 ? 255 : 329.698727446 * ((t - 60) ** -0.1332047592);
  const green = t <= 66
    ? 99.4708025861 * Math.log(t) - 161.1195681661
    : 288.1221695283 * ((t - 60) ** -0.0755148492);
  const blue = t >= 66 ? 255 : t <= 19 ? 0 : 138.5177312231 * Math.log(t - 10) - 305.0447927307;
  return new THREE.Color().setRGB(
    Math.max(0, Math.min(255, red)) / 255,
    Math.max(0, Math.min(255, green)) / 255,
    Math.max(0, Math.min(255, blue)) / 255,
    THREE.SRGBColorSpace,
  );
}

export class Stage {
  constructor(canvas, onPick, powerPreference = "high-performance") {
    this.state = { buildings: new Map(), cameras: new Map(), selectedBuildingIds: new Set(), activeCameraId: null };
    this.onPick = onPick;
    this.powerPreference = powerPreference;
    this.renderGeneration = 0;
    this.queue = new PreviewQueue();
    this.siteBuildFrame = null;
    this.siteWork = null;
    this.site = null;
    this.lastShow = null;
    this.lastLook = null;
    this.lighting = null;
    this.lightingWasOn = false;
    this._createViewer(canvas);
    this.resizeObserver = new ResizeObserver(() => this.viewer.resize());
    this.resizeObserver.observe(canvas.parentElement);
  }

  _createViewer(canvas) {
    this.canvas = canvas;
    this.viewer = new Viewer3D(canvas, this.state, { onPickBuilding: this.onPick }, { powerPreference: this.powerPreference });
    this.interactions=0;
    this.viewer.controls.addEventListener("start",()=>this.interactions++);
    this.viewer.setDisplayOptions({ showCameras: false, showSightlines: false });
    this.viewer.scene.background = new THREE.Color(0xdfe6ec);
    this.viewer.scene.fog = null;
    (this.viewer.plainGround || []).forEach((object) => { object.visible = false; });
    this.lawn = new THREE.Mesh(new THREE.CircleGeometry(400, 48), new THREE.MeshLambertMaterial({ color: 0xc9cdc8, toneMapped: false }));
    this.lawn.rotation.x = -Math.PI / 2;
    this.lawn.position.y = -0.25;
    this.viewer.scene.add(this.lawn);
    this.sun = this.viewer.scene.children.find((object) => object.isDirectionalLight);
    this.viewer.scene.add(this.sun.target);
  }

  stop() {
    ++this.renderGeneration;
    this.queue.cancel();
    cancelAnimationFrame(this.siteBuildFrame);
    this.siteBuildFrame=null;
    const prev=this.pending;
    if (!prev) return;
    this.pending=null;
    const v=this.viewer;
    for(const obj of new Set([this.siteWork,this.site,v.buildingsRoot])) {
      if(obj) { v.scene.remove(obj); disposeObject(obj); }
    }
    this.siteWork=null;
    this.site=prev.site;
    if(this.site) v.scene.add(this.site);
    v.buildingsRoot=prev.root;
    v.buildingGroups=prev.groups;
    v.scene.add(prev.root);
    this.state.buildings=prev.buildings;
    this.lastShow=prev.show;
    this.lightCentre=prev.centre;
    this.lightRadius=prev.radius;
    v.camera.copy(prev.camera);
    v.controls.target.copy(prev.target);
    v.controls.maxDistance=prev.maxDistance;
    v.controls.update();
    if(prev.show) this.daylight(prev.show.lighting);
    else this._setLightingBounds([]);
  }

  show(buildings, site, lighting, callbacks = {}) {
    this.stop();
    const generation = this.renderGeneration;
    const viewer=this.viewer;
    // Keep ownership of the complete scene until BOTH the site and the mesh queue finish.
    this.pending={site:this.site,root:viewer.buildingsRoot,groups:viewer.buildingGroups,
      buildings:this.state.buildings,show:this.lastShow,centre:this.lightCentre,radius:this.lightRadius,
      camera:viewer.camera.clone(),target:viewer.controls.target.clone(),maxDistance:viewer.controls.maxDistance};
    viewer.scene.remove(viewer.buildingsRoot);
    viewer.buildingsRoot=new THREE.Group();
    viewer.buildingGroups=new Map();
    viewer.scene.add(viewer.buildingsRoot);
    if(this.site) viewer.scene.remove(this.site);
    this.site=null;
    this.lastShow = { buildings, site, lighting };
    const normalized = buildings.map((building) => ({ ...PLAIN, ...building }));
    this.state.buildings = new Map(normalized.map((building) => [building.id, building]));
    this._setLightingBounds(normalized);
    for(const layer of ["road","grass","walk"]) {
      for(const [outline] of site?.[layer] || [])
        for(const [x,y] of outline) this.previewBounds.expandByPoint(new THREE.Vector3(x,0,-y));
    }
    for(const [x,y,,w,d,h,z] of site?.furniture || []) {
      this.previewBounds.expandByPoint(new THREE.Vector3(x-w/2,z,-y-d/2));
      this.previewBounds.expandByPoint(new THREE.Vector3(x+w/2,z+h,-y+d/2));
    }

    let siteDone = false, buildingsDone = false, siteStep = 0, buildingStep = 0;
    const report = (source, progress) => {
      if (generation !== this.renderGeneration) return;
      if (source === "site") siteStep = Math.max(siteStep, progress.step || 0);
      else buildingStep = Math.max(buildingStep, progress.step || 0);
      const step = site ? Math.floor((siteStep + buildingStep*9) / 10) : buildingStep;
      callbacks.onProgress?.({ ...progress, step });
    };
    const finish = () => {
      if (generation !== this.renderGeneration || !siteDone || !buildingsDone) return;
      disposeObject(this.pending.root);
      disposeObject(this.pending.site);
      this.pending=null;
      this.daylight(lighting);
      callbacks.onComplete?.();
    };

    this._buildSite(site, generation, progress => report("site", progress), () => {
      siteDone = true;
      report("site", { step: 10 });
      finish();
    });
    this.queue.run(normalized,{
      progress: progress => report("buildings",progress),
      add: (packet,{building,shell}) => {
        if(generation!==this.renderGeneration) return;
        if(this.lighting?.on) this._lightMaterials(packet);
        if(!shell) {
          viewer.buildingGroups.get(building.id).add(packet);
          return;
        }

        const group=new THREE.Group();
        group.userData.buildingId=building.id;
        viewer.buildingGroups.set(building.id,group);
        viewer.buildingsRoot.add(group);
        group.add(packet);
        if (site?.base_m) {
          group.position.y = site.base_m;
          const shape = new THREE.Shape(building.footprint_local.map(([x,y])=>new THREE.Vector2(x,y)));
          const depth = site.soffit_m || .18;
          const soffit = new THREE.ExtrudeGeometry(shape,{depth,bevelEnabled:false});
          soffit.rotateX(-Math.PI/2);
          const floor = new THREE.Mesh(soffit,new THREE.MeshStandardMaterial({color:0xb6b2a7}));
          floor.position.y=-depth;
          if(this.lighting?.on) this._lightMaterials(floor);
          group.add(floor);
        }
      },
      error: error=>{
        if(generation!==this.renderGeneration) return;
        this.stop();
        if (callbacks.onError) callbacks.onError(error);
        else console.error("Could not assemble preview",error);
      },
      done: () => {

        buildingsDone = true;
        report("buildings", { step: 10 });
        finish();
      },
    });
    this.daylight(lighting);
  }

  _buildSite(site, generation, report, done) {
    const group = new THREE.Group();
    if (!site) {
      const previous = this.site;
      if (previous) {
        this.viewer.scene.remove(previous);
        disposeObject(previous);
      }
      this.site = null;
      done();
      return;
    }
    this.siteWork = group;
    this.viewer.scene.add(group);
    const tasks = [];
    for (const [key, color, y] of [["grass", 0xabb998, -0.042], ["road", 0x747b80, -0.032], ["walk", 0xcac6ba, -0.016]]) {
      for (const [outer, ...holes] of site[key] || []) {
        tasks.push(() => {
          const path = ring => ring.map(([x, z]) => new THREE.Vector2(x, z));
          const shape = new THREE.Shape(path(outer));
          shape.holes = holes.map(hole => new THREE.Path(path(hole)));
          const mesh = new THREE.Mesh(new THREE.ShapeGeometry(shape), new THREE.MeshLambertMaterial({ color, toneMapped: false }));
          mesh.rotation.x = -Math.PI / 2;
          mesh.position.y = y;
          mesh.receiveShadow = true;
          group.add(mesh);
        });
      }
    }
    if (site.furniture?.length) tasks.push(() => {
      const mesh = new THREE.InstancedMesh(new THREE.BoxGeometry(), new THREE.MeshStandardMaterial(), site.furniture.length);
      const dummy = new THREE.Object3D();
      site.furniture.forEach(([x, z, angle, length, width, height, y, color], index) => {
        dummy.position.set(x, y + height / 2, -z);
        dummy.scale.set(length, height, width);
        dummy.rotation.y = angle;
        dummy.updateMatrix();
        mesh.setMatrixAt(index, dummy.matrix);
        mesh.setColorAt(index, new THREE.Color(color));
      });
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      group.add(mesh);
    });
    if(site.trees?.length) tasks.push(()=>{
      const trunk=new THREE.InstancedMesh(new THREE.CylinderGeometry(.09,.16,.65,7),
        new THREE.MeshStandardMaterial({color:0x62584b}),site.trees.length);
      const canopy=new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1,1),
        new THREE.MeshStandardMaterial(),site.trees.length);
      const transform=new THREE.Matrix4();
      site.trees.forEach(([x,z,h,kind],i)=>{
        trunk.setMatrixAt(i,transform.makeScale(1,h,1).setPosition(x,h*.32,-z));
        canopy.setMatrixAt(i,transform.makeScale(h*.26,h*.35,h*.26).setPosition(x,h*.65,-z));
        canopy.setColorAt(i,new THREE.Color(TREE_COLORS[kind]));
      });
      trunk.castShadow=canopy.castShadow=trunk.receiveShadow=canopy.receiveShadow=true;
      group.add(trunk,canopy);
    });

    const previous = this.site;
    if (!tasks.length) {
      this.site = group;
      if (previous) { this.viewer.scene.remove(previous); disposeObject(previous); }
      this.siteWork = null;
      done();
      return;
    }
    let index = 0;
    const stepSize = Math.max(1, Math.ceil(tasks.length / 10));
    const step = () => {
      this.siteBuildFrame = null;
      if (generation !== this.renderGeneration) return;
      const end = Math.min(tasks.length, index + stepSize);
      const deadline = performance.now() + 8;
      while (index < end && performance.now() < deadline) tasks[index++]();
      report({ step: Math.min(10, Math.ceil(index / tasks.length * 10)), built: index, total: tasks.length });
      if (index < tasks.length) {
        this.siteBuildFrame = requestAnimationFrame(step);
        return;
      }
      this.site = group;
      this.siteWork = null;
      if (previous && previous !== group) { this.viewer.scene.remove(previous); disposeObject(previous); }
      done();
    };
    this.siteBuildFrame = requestAnimationFrame(step);
  }

  _setLightingBounds(buildings) {
    let minX = Infinity, minZ = Infinity, maxX = -Infinity, maxZ = -Infinity, maxY = 0;
    for (const building of buildings) {
      const footprint = building.footprint_local?.length ? building.footprint_local : (building.footprint || []);
      for (const point of footprint) {
        minX = Math.min(minX, point[0]); maxX = Math.max(maxX, point[0]);
        minZ = Math.min(minZ, point[1]); maxZ = Math.max(maxZ, point[1]);
      }
      maxY = Math.max(maxY, Number(building.height) || Number(building.osm_height) || 0);
    }
    if (!Number.isFinite(minX)) { minX = minZ = -20; maxX = maxZ = 20; }
    this.previewBounds=new THREE.Box3(new THREE.Vector3(minX,0,-maxZ),new THREE.Vector3(maxX,maxY+4,-minZ));
    this.lightCentre = new THREE.Vector3((minX + maxX) / 2, maxY * .48, -(minZ + maxZ) / 2);
    this.lightRadius = Math.max(12, Math.hypot(maxX - minX, maxZ - minZ, maxY) * .65);
  }

  _lightMaterials(root) {
    root?.traverse((object) => {
      if (!object.isMesh) return;
      object.castShadow = object !== this.lawn;
      object.receiveShadow = true;
      const convert = material => {
        if (!material?.isMeshBasicMaterial || material.map) return material;
        const lit = new THREE.MeshLambertMaterial({
          color: material.color, side: material.side, vertexColors: material.vertexColors,
          transparent: material.transparent, opacity: material.opacity, toneMapped: false,
        });
        material.dispose();
        return lit;
      };
      object.material = Array.isArray(object.material) ? object.material.map(convert) : convert(object.material);
    });
  }

  daylight(lighting) {
    if (!lighting || !this.lightCentre) return;
    this.lighting = { ...lighting };
    const { scene, renderer } = this.viewer;
    const sky = scene.children.find(object => object.isHemisphereLight);
    const sun = this.sun;
    const time = Math.max(5, Math.min(21, Number(lighting.time ?? 12)));
    const day = Math.max(0, Math.min(1, (time - 6) / 12));
    const altitude = Math.max(0, Math.min(85, Number(lighting.alt ?? 55)));
    const kelvin = Math.round(2400 + 3300 * Math.pow(Math.max(0, Math.sin(Math.PI * day)), .65));
    const sunColor = temperatureColor(kelvin);
    const altitudeRatio = Math.max(0, Math.min(1, altitude / 72));
    const warmAmount = 1 - altitudeRatio;
    const ambientColor = new THREE.Color(0xdfe6ec).lerp(new THREE.Color(0xf1c49b), warmAmount * .38);
    scene.background.copy(ambientColor);
    const enabled = Boolean(lighting.on);
    renderer.shadowMap.enabled = enabled;
    renderer.shadowMap.autoUpdate = false;
    renderer.shadowMap.needsUpdate = enabled;
    sun.castShadow = enabled;
    sun.color.copy(sunColor);
    sun.intensity = .55 + altitudeRatio * 1.7;
    sky.intensity = .7 + altitudeRatio * 1.0;
    sky.color.copy(new THREE.Color(0xc8dafa).lerp(sunColor, warmAmount * .22));
    sky.groundColor.set(0xa9a198);
    scene.fog = lighting.fogEnabled
      ? new THREE.FogExp2(ambientColor, Math.max(0, Number(lighting.fogDensity) || 0))
      : null;

    const azimuth = Number(lighting.az ?? 180) * Math.PI / 180;
    const elevation = altitude * Math.PI / 180;
    sun.position.copy(this.lightCentre).addScaledVector(
      new THREE.Vector3(Math.sin(azimuth) * Math.cos(elevation), Math.sin(elevation), -Math.cos(azimuth) * Math.cos(elevation)),
      this.lightRadius * 3,
    );
    sun.target.position.copy(this.lightCentre);
    Object.assign(sun.shadow.camera, { left: -this.lightRadius, right: this.lightRadius, top: this.lightRadius, bottom: -this.lightRadius, near: .1, far: this.lightRadius * 6 });
    sun.shadow.camera.updateProjectionMatrix();
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.normalBias = .035;
    sun.shadow.bias = -.00015;
    if (enabled && !this.lightingWasOn) this._lightMaterials(this.viewer.buildingsRoot);
    this.lightingWasOn = enabled;
  }

  getGpuName() {
    try {
      const gl = this.viewer.renderer.getContext();
      const info=gl.getExtension("WEBGL_debug_renderer_info");
      return gl.getParameter(info?.UNMASKED_RENDERER_WEBGL ?? gl.RENDERER);
    } catch { return ""; }
  }

  setGpuPreference(preference, { onReady } = {}) {
    this.stop();
    this.powerPreference = preference;
    const oldCanvas = this.canvas;
    const canvas = oldCanvas.cloneNode(false);
    const cameraState = {
      position: this.viewer.camera.position.clone(),
      target: this.viewer.controls.target.clone(),
      up: this.viewer.camera.up.clone(),
      fov: this.viewer.camera.fov,
      near: this.viewer.camera.near,
      far: this.viewer.camera.far,
      maxDistance: this.viewer.controls.maxDistance,
    };
    if (this.siteBuildFrame !== null) cancelAnimationFrame(this.siteBuildFrame);
    this.viewer.dispose();
    oldCanvas.replaceWith(canvas);
    this.site = null;
    this.siteWork = null;
    this.lightingWasOn = false;
    this._createViewer(canvas);
    const last = this.lastShow;
    if (!last) { onReady?.(this.getGpuName()); return; }
    this.show(last.buildings, last.site, last.lighting, {
      onComplete: () => {
        this.viewer.camera.position.copy(cameraState.position);
        this.viewer.camera.up.copy(cameraState.up);
        this.viewer.camera.fov = cameraState.fov;
        this.viewer.camera.near = cameraState.near;
        this.viewer.camera.far = cameraState.far;
        this.viewer.camera.updateProjectionMatrix();
        this.viewer.controls.target.copy(cameraState.target);
        this.viewer.controls.maxDistance = cameraState.maxDistance;
        this.viewer.controls.update();
        onReady?.(this.getGpuName());
      },
    });
  }

  /** Look at everything from a compass direction (degrees, 0 = from the north) and height angle. */
  look(azimuth = 215, elevation = 24, zoom = 1, estimate = null) {
    const box = estimate || new THREE.Box3().setFromObject(this.viewer.buildingsRoot);
    if (!estimate && this.site) box.expandByObject(this.site);
    if (box.isEmpty()) return;
    const centre = box.getCenter(new THREE.Vector3());
    const radius = box.getSize(new THREE.Vector3()).length() / 2;
    const camera = this.viewer.camera;
    camera.fov = 32;
    const half = Math.atan(Math.tan((camera.fov * Math.PI) / 360) * Math.min(1, camera.aspect));
    const distance = radius / Math.sin(half) / zoom;
    this.viewer.controls.maxDistance = Math.max(650, distance * 2);
    camera.near = Math.max(.05, distance / 350);
    camera.far = Math.max(3000, distance * 4);
    const a = (azimuth * Math.PI) / 180, e = (elevation * Math.PI) / 180;
    camera.position.set(centre.x + distance * Math.cos(e) * Math.sin(a), centre.y + distance * Math.sin(e), centre.z - distance * Math.cos(e) * Math.cos(a));
    camera.up.set(0, 1, 0);
    camera.updateProjectionMatrix();
    this.viewer.controls.target.copy(centre);
    this.viewer.controls.update();
    this.lastLook = { azimuth, elevation, zoom };
  }
}
