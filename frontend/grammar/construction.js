import * as THREE from "three";

// One animation clock for all newly arrived buildings. Keep the footprint fixed.
export class Construction {
  constructor(stage) {
    this.stage=stage;
    this.reduced=matchMedia("(prefers-reduced-motion: reduce)");
    this.rising=new Map();
    this.shells=new Map();
    this.groups=new Map();
    this.root=new THREE.Group();
    this.material=new THREE.MeshLambertMaterial({color:0xb6c5cc});
    this.park=new THREE.MeshLambertMaterial({color:0x91ab7e});
  }

  rise(object, delay=0) {
    if(this.reduced.matches)return;
    object.scale.y=.015;
    this.rising.set(object,performance.now()+delay);
    this.stage.invalidate();
  }

  animate(now) {
    for(const [object,start] of this.rising){
      const t=Math.max(0,Math.min(1,(now-start)/280));
      object.scale.y=.015+.985*(1+(t-1)**2*(2.5*(t-1)+1.5));
      if(t===1)this.rising.delete(object);
    }
    return this.rising.size>0;
  }

  remove(id) {
    const mesh=this.shells.get(id);
    if(!mesh)return false;
    this.rising.delete(mesh);
    mesh.removeFromParent();
    mesh.geometry.dispose();
    this.shells.delete(id);
    return true;
  }

  // Show the requested plots before the first server response. Their dimensions
  // are provisional until the fitter publishes each real footprint.
  district(lib,query,fit){
    const plan=query.get("district");
    const rows=(query.get("zones") || lib.districts[plan]).split("/");
    const codes=rows.join("");
    const points=lib.outlines[plan] || rows.flatMap((row,j)=>[...row].map((_,i)=>
      [i-(row.length-1)/2,j-(rows.length-1)/2,0]));
    const groups=[];
    const width=+query.get("width")||24, depth=+query.get("depth")||15;
    const levels=+query.get("levels")||6;
    const skyline=query.get("skyline"),placement=query.get("district_fit");
    const regular=!lib.outlines[plan],cols=rows[0].length;
    const axis=(+query.get("spine")?Math.min(rows.length,+query.get("spine")-1):Math.floor(rows.length/2))-rows.length/2;
    const centres=points.map(([x,y])=>[x+.24*Number(query.get("bend"))*y*y,y]);
    const housing=centres.filter((_,i)=>/[A-Z]/.test(codes[i]));
    const north= housing.map(p=>p[1]),radii=housing.map(p=>Math.hypot(...p));
    const radius=Math.max(1,...centres.map(p=>Math.hypot(...p)));
    // Match boulevard_offsets in urban_fit.py, including shallow profiles.
    const offsets=centres.map(([x,y],i)=>{
      const weight={T:1.34,P:1,S:.84,R:.86,E:.93}[codes[i]];
      const band=regular?Math.abs(y-axis):Math.abs(Math.hypot(x,y)-radius*.7);
      return weight ? (.84+.26/(.5+band))*weight-1 : 0;
    });
    const peak=Math.max(...offsets.map(Math.abs));
    const gain=peak>0 ? Math.max(1,.125/peak) : 1;
    const reach=Math.max(1,...centres.map(p=>Math.abs(p[1])));
    const fraction=(v,values)=>{
      const lo=Math.min(...values),hi=Math.max(...values);
      return hi-lo>1e-6?(v-lo)/(hi-lo):.5;
    };
    const bands=+query.get("district_rows")||1,repeat=+query.get("repeat")||1;
    const pitch=Math.max(95,repeat*(width+6)*3,bands*(depth+8)*2);
    const bounds=new THREE.Box3();
    const rectangle=(x,y,w,d,angle=0)=>{
      const c=Math.cos(angle),s=Math.sin(angle);
      return [[-1,-1],[1,-1],[1,1],[-1,1]].map(([u,v])=>
        [x+(u*w*c-v*d*s)/2,y+(u*w*s+v*d*c)/2]);
    };
    points.forEach(([x,y,turn],key)=>{
      const zone=codes[key], housing=/[A-Z]/.test(zone);
      const [east]=centres[key];
      const cx=east*pitch*(+query.get("stretch")||1), cy=y*pitch;
      const mirror=placement==="paired"?east>0:placement==="adaptive" && (key%cols+Math.floor(key/cols))%2===1;
      const r=Math.hypot(east,y);
      const factor={original:1,terraces:.58+.84*fraction(y,north),
        crest:1.42-.72*fraction(r,radii),
        avenue:1+offsets[key]*gain}[skyline]||1;
      bounds.expandByPoint(new THREE.Vector3(cx,0,-cy));
      const shapes=[];
      const angle=query.has("front_angle")?0:turn*Math.PI/2;
      if("gopbfxy".includes(zone)){
        shapes.push(["park-"+key,.36,rectangle(cx,cy,52,32,angle)]);
      }else{
        const pattern=housing && lib.patterns[query.get("pattern") || lib.zones[zone]];
        const base=pattern?lib.plotLayouts[pattern.layout]:[[0,0,0,1]];
        const xs=base.map(p=>p[0]),ys=base.map(p=>p[1]);
        const stride=Math.max(...xs)-Math.min(...xs)+1.2;
        const lo=Math.min(...ys),hi=Math.max(...ys);
        const plots=[];
        for(let j=0;j<(housing?bands:1);j++)for(let k=0;k<(housing?repeat:1);k++){
          for(const [a,b,t,h] of base)plots.push([(a+k*stride)*(mirror?-1:1),
            (j%2?lo+hi-b:b)+j*(hi-lo+1.15),(j%2?2-t:t)*(mirror?-1:1),h*(j%2 ? .78 : 1)]);
        }
        const range=axis=>{
          const values=plots.map(p=>p[axis]);
          return [Math.min(...values),Math.max(...values)];
        };
        const [left,right]=range(0),[bottom,top]=range(1);
        const scale=Math.min(1,.83*pitch/((right-left+1)*(width+8)),.83*pitch/((top-bottom+1)*(depth+8)));
        plots.forEach(([a,b,t,h],i)=>{
          const u=(a-(left+right)/2)*(width+8)*scale;
          const v=(b-(bottom+top)/2)*(depth+8)*scale;
          const px=cx+u*Math.cos(angle)-v*Math.sin(angle);
          const py=cy+u*Math.sin(angle)+v*Math.cos(angle);
          const floors=Math.max(1,Math.round(levels*(1+(+query.get("height_mix"))*(h-1))*factor*(1+Number(query.get("grade"))*y/reach)));
          shapes.push(["draft-"+key+"-"+i,housing?floors*3:12,
            rectangle(px,py,housing?width*scale:34,housing?depth*scale:22,angle+t*Math.PI/2)]);
        });
      }
      groups.push({key,shapes});
    });
    bounds.expandByVector(new THREE.Vector3(pitch*.56,0,pitch*.56));
    bounds.max.y=Math.max(16,levels*3);
    this.update(groups,fit?bounds:null);
  }

  // A fast response can beat the next progress poll. Fill in missing volumes
  // immediately so the viewport never clears while the mesh workers start.
  prepareFinal(buildings){
    const ids=new Set(buildings.map(b=>b.id));
    for(const id of this.shells.keys())if(!ids.has(id))this.remove(id);
    // A provisional group can share IDs with the fitted buildings when
    // the last progress poll loses the race with the final response.
    const missing=buildings.filter(b=>{
      const prior=this.shells.get(b.id)?.userData.footprint;
      if(!prior)return true;
      const ring=b.footprint_local;
      if(prior.length===ring.length && prior.every(([x,y],i)=>
          Math.abs(x-ring[i][0])<.001 && Math.abs(y-ring[i][1])<.001))return false;
      this.remove(b.id);
      return true;
    });
    if(missing.length){
      this.groups.set("final",[]);
      this.update([{key:"final",shapes:missing.map(b=>[b.id,b.height,b.footprint_local])}]);
    }
  }

  update(groups,bounds=null) {
    const {viewer,site}=this.stage;
    if(!this.saved){
      this.saved={camera:viewer.camera.clone(),target:viewer.controls.target.clone(),
        max:viewer.controls.maxDistance};
      viewer.buildingsRoot.visible=false;
      if(site)site.visible=false;
      viewer.scene.add(this.root);
    }
    let index=0;
    // A poll may already include both the provisional and fitted pose.
    for(const {key,shapes} of new Map(groups.map(g=>[g.key,g])).values()){
      const prior=this.groups.get(key);
      for(const id of prior || [])this.remove(id);
      this.groups.set(key,shapes.map(([id])=>id));
      for(const [id,height,ring] of shapes){
        if(ring.length<3)continue;
        const shape=new THREE.Shape(ring.map(([x,y])=>new THREE.Vector2(x,y)));
        const geometry=new THREE.ExtrudeGeometry(shape,{depth:height,bevelEnabled:false});
        geometry.rotateX(-Math.PI/2);
        const mesh=new THREE.Mesh(geometry,String(id).startsWith("park-")?this.park:this.material);
        mesh.userData.footprint=ring;
        this.shells.set(id,mesh);
        this.root.add(mesh);
        if(!prior)this.rise(mesh,Math.min(500,index++*30));
      }
    }
    if(bounds)this.stage.look(215,43,.98,bounds);
    this.stage.invalidate();
  }

  // Restore the last complete scene for cancellation, or keep the shells
  // until each matching detailed mesh is ready to replace it.
  release(keep=false) {
    const {viewer,site}=this.stage;
    if(this.saved){
      viewer.buildingsRoot.visible=true;
      if(site)site.visible=true;
      if(!keep){
        viewer.camera.copy(this.saved.camera);
        viewer.controls.target.copy(this.saved.target);
        viewer.controls.maxDistance=this.saved.max;
        viewer.controls.update();
      }
      this.saved=null;
    }
    if(keep)return;
    for(const id of this.shells.keys())this.remove(id);
    this.root.removeFromParent();
    this.groups.clear();
    for(const object of this.rising.keys())object.scale.y=1;
    this.rising.clear();
    this.stage.invalidate();
  }
}
