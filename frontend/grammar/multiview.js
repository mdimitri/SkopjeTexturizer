import * as T from "three";

export function buildingMesh(model,mode="materials"){
  const {center,angle}=model;
  const surfaces=model.boxes.filter(b=>b[7]==="roofMesh");
  const boxes=surfaces.length?model.boxes.filter(b=>b[7]!=="roofMesh"):model.boxes;
  const mesh=new T.InstancedMesh(new T.BoxGeometry(),new T.MeshLambertMaterial(),boxes.length);
  const t=new T.Object3D();
  const colors={corroborated:"#26916c",single:"#4085bc",neighbor:"#da812f",opposite:"#9551ba",unknown:"#888888"};
  boxes.forEach(([x,y,z,w,h,d,c,tag,face,tilt=0,yaw=0],i)=>{
    t.rotation.set(0,yaw,tilt);t.position.set(x,y,z);t.scale.set(w,h,d);t.updateMatrix();
    mesh.setMatrixAt(i,t.matrix);
    if(mode==="evidence"){
      const inferred=["shop","entry","canopy","column","roof"].includes(tag);
      c=model.family==="wall-runs"?(inferred?"#888888":colors[model.faces[face]?.source]||"#888888"):model.inferred?colors.neighbor:inferred?"#888888":colors[model.faces[face]?.source]||"#aaa9a1";
    }
    mesh.setColorAt(i,new T.Color(c));
  });
  mesh.position.set(center[0],0,-center[1]);mesh.rotation.y=angle;
  for(const row of surfaces){
    const {xyz,colors}=row[11],g=new T.BufferGeometry(),rgb=[];
    for(const c of colors){
      const color=new T.Color(mode==="evidence"?"#99968f":c);
      for(let j=0;j<3;j++)rgb.push(color.r,color.g,color.b);
    }
    g.setAttribute("position",new T.Float32BufferAttribute(xyz,3));
    g.setAttribute("color",new T.Float32BufferAttribute(rgb,3));
    g.computeVertexNormals();
    const roof=new T.Mesh(g,new T.MeshLambertMaterial({vertexColors:true}));
    roof.castShadow=roof.receiveShadow=true;
    mesh.add(roof);
    mesh.addEventListener("dispose",()=>{g.dispose();roof.material.dispose();});
  }
  return mesh;
}
