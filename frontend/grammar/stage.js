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
    this.lawn=lawn;
    this.sun=this.viewer.scene.children.find(o=>o.isDirectionalLight);
    this.viewer.scene.add(this.sun.target);
    new ResizeObserver(() => this.viewer.resize()).observe(canvas.parentElement);
    this.viewer.resize();
  }

  show(buildings,site,lighting) {
    if (this.site) {
      this.viewer.scene.remove(this.site);
      this.site.traverse(o=>{o.geometry?.dispose(); o.material?.dispose(); if(o.isInstancedMesh) o.dispose();});
      this.site=null;
    }
    if (site) {
      const group = this.site = new THREE.Group();
      this.viewer.scene.add(group);
      for(const [key,color,y] of [["grass",0xabb998,-.042],["road",0x747b80,-.032],["walk",0xcac6ba,-.016]]){
        for(const [outer,...holes] of site[key]){
          const path = ring=>ring.map(([a,b])=>new THREE.Vector2(a,b));
          const shape=new THREE.Shape(path(outer));
          shape.holes=holes.map(h=>new THREE.Path(path(h)));
          const mesh=new THREE.Mesh(new THREE.ShapeGeometry(shape),new THREE.MeshBasicMaterial({color,toneMapped:false}));
          mesh.rotation.x=-Math.PI/2;
          mesh.position.y=y;
          group.add(mesh);
        }
      }
      if(site.furniture?.length){
        const mesh=new THREE.InstancedMesh(new THREE.BoxGeometry(),new THREE.MeshStandardMaterial(),site.furniture.length);
        const dummy=new THREE.Object3D();
        site.furniture.forEach(([x,z,angle,l,w,h,y,color],i)=>{
          dummy.position.set(x,y+h/2,-z);
          dummy.scale.set(l,h,w);
          dummy.rotation.y=angle;
          dummy.updateMatrix();
          mesh.setMatrixAt(i,dummy.matrix);
          mesh.setColorAt(i,new THREE.Color(color));
        });
        group.add(mesh);
      }
      for(const [x,z,h,k] of site.trees){
        const trunk=new THREE.Mesh(new THREE.CylinderGeometry(.09,.16,h*.65,7),new THREE.MeshStandardMaterial({color:0x62584b}));
        trunk.position.set(x,h*.32,-z);
        const canopy=new THREE.Mesh(new THREE.IcosahedronGeometry(1,1),new THREE.MeshStandardMaterial({color:[0x668552,0x829c60,0x567957,0x728849][k],flatShading:true}));
        canopy.scale.set(h*.26,h*.35,h*.26);
        canopy.position.set(x,h*.65,-z);
        group.add(trunk,canopy);
      }
    }
    this.state.buildings = new Map(buildings.map((b) => [b.id, { ...PLAIN, ...b }]));
    this.viewer.rebuildAllBuildings();
    this.daylight(lighting);
  }

  daylight(lighting) {
    const {scene,renderer,buildingsRoot}=this.viewer;
    const sun=this.sun, sky=scene.children.find(o=>o.isHemisphereLight);
    const enabled=Boolean(lighting?.on);
    renderer.shadowMap.enabled=enabled;
    renderer.shadowMap.autoUpdate=false;
    renderer.shadowMap.needsUpdate=enabled;
    sun.castShadow=enabled;
    sky.intensity=enabled?2.45:.95;
    sky.groundColor.set(enabled?0xa9a198:0x1e293b);
    sun.intensity=enabled?2.18:1.15;
    if(!enabled){
      this.lawn.material.dispose();
      this.lawn.material=new THREE.MeshBasicMaterial({color:0xc9cdc8,toneMapped:false});
      return;
    }
    const bounds=new THREE.Box3().setFromObject(buildingsRoot);
    if(this.site) bounds.expandByObject(this.site);
    const centre=bounds.getCenter(new THREE.Vector3());
    const radius=Math.max(12,bounds.getSize(new THREE.Vector3()).length()*.65);
    const az=lighting.az*Math.PI/180,alt=lighting.alt*Math.PI/180;
    sun.position.copy(centre).addScaledVector(new THREE.Vector3(Math.sin(az)*Math.cos(alt),Math.sin(alt),-Math.cos(az)*Math.cos(alt)),radius*3);
    sun.target.position.copy(centre);
    Object.assign(sun.shadow.camera,{left:-radius,right:radius,top:radius,bottom:-radius,near:.1,far:radius*6});
    sun.shadow.camera.updateProjectionMatrix();
    sun.shadow.mapSize.set(2048,2048);
    sun.shadow.normalBias=.035;
    sun.shadow.bias=-.00015;
    const convert=m=>{
      if(!m.isMeshBasicMaterial || m.map) return m;
      const lit=new THREE.MeshLambertMaterial({color:m.color,side:m.side,vertexColors:m.vertexColors,
        transparent:m.transparent,opacity:m.opacity,toneMapped:false});
      m.dispose();
      return lit;
    };
    for(const root of [this.lawn,buildingsRoot,this.site]){
      root?.traverse(o=>{
        if(!o.isMesh) return;
        o.castShadow=o!==this.lawn;
        o.receiveShadow=true;
        o.material=Array.isArray(o.material)?o.material.map(convert):convert(o.material);
      });
    }
  }

  /** Look at everything from a compass direction (degrees, 0 = from the north) and height angle. */
  look(azimuth = 215, elevation = 24, zoom = 1) {
    const box = new THREE.Box3().setFromObject(this.viewer.buildingsRoot);
    if (this.site) box.expandByObject(this.site);
    if (box.isEmpty()) return;
    const centre = box.getCenter(new THREE.Vector3());
    const radius = box.getSize(new THREE.Vector3()).length() / 2;
    const camera = this.viewer.camera;
    camera.fov = 32;
    const half = Math.atan(Math.tan((camera.fov * Math.PI) / 360) * Math.min(1, camera.aspect));
    const distance = radius / Math.sin(half) / zoom;
    this.viewer.controls.maxDistance=Math.max(650,distance*2);
    camera.far=Math.max(3000,distance*4);
    const a = (azimuth * Math.PI) / 180, e = (elevation * Math.PI) / 180;
    camera.position.set(centre.x + distance * Math.cos(e) * Math.sin(a), centre.y + distance * Math.sin(e), centre.z - distance * Math.cos(e) * Math.cos(a));
    camera.up.set(0, 1, 0);
    camera.updateProjectionMatrix();
    this.viewer.controls.target.copy(centre);
    this.viewer.controls.update();
  }
}
