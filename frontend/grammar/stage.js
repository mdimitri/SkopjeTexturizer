// The app's own 3D viewer on a bare canvas, for the library explorer and for review pictures.
import * as THREE from "three";
import { Viewer3D } from "/static/js/viewer3d.js";

const PLAIN = {
  facade_elements: [], facades: [], fitted_axes: {}, fitted_footprint_local: [], observing_camera_ids: [], status: "reconstructed",
};

export class Stage {
  constructor(canvas, onPick) {
    this.state = { buildings: new Map(), cameras: new Map(), selectedBuildingIds: new Set(), activeCameraId: null };
    this.viewer = new Viewer3D(canvas, this.state, { onPickBuilding: onPick });
    this.viewer.setDisplayOptions({ showCameras: false, showSightlines: false });
    this.viewer.scene.background = new THREE.Color(0xdfe6ec);
    this.viewer.scene.fog.density = 0;
    (this.viewer.plainGround || []).forEach((object) => { object.visible = false; });
    const lawn = new THREE.Mesh(new THREE.CircleGeometry(400, 48), new THREE.MeshBasicMaterial({ color: 0xc9cdc8, toneMapped: false }));
    lawn.rotation.x = -Math.PI / 2;
    lawn.position.y = -0.06;
    this.viewer.scene.add(lawn);
    new ResizeObserver(() => this.viewer.resize()).observe(canvas.parentElement);
    this.viewer.resize();
  }

  show(buildings) {
    this.state.buildings = new Map(buildings.map((b) => [b.id, { ...PLAIN, ...b }]));
    this.viewer.rebuildAllBuildings();
  }

  /** Look at everything from a compass direction (degrees, 0 = from the north) and height angle. */
  look(azimuth = 215, elevation = 24, zoom = 1) {
    const box = new THREE.Box3().setFromObject(this.viewer.buildingsRoot);
    if (box.isEmpty()) return;
    const centre = box.getCenter(new THREE.Vector3());
    const radius = box.getSize(new THREE.Vector3()).length() / 2;
    const camera = this.viewer.camera;
    camera.fov = 32;
    const half = Math.atan(Math.tan((camera.fov * Math.PI) / 360) * Math.min(1, camera.aspect));
    const distance = radius / Math.sin(half) / zoom;
    const a = (azimuth * Math.PI) / 180, e = (elevation * Math.PI) / 180;
    camera.position.set(centre.x + distance * Math.cos(e) * Math.sin(a), centre.y + distance * Math.sin(e), centre.z - distance * Math.cos(e) * Math.cos(a));
    camera.up.set(0, 1, 0);
    camera.updateProjectionMatrix();
    this.viewer.controls.target.copy(centre);
    this.viewer.controls.update();
  }
}
