"""Indexed, vertex-coloured GLB of the fitted facade and its local envelope.
The visual meshes use metres, Y up. Collision and unseen faces remain proxies.
"""
import base64
import json
import struct
import numpy as np

EXTRACT="""async ({geometry,parts})=>{
 const T=await import('three'),{fitScene}=await import('/grammar/fit_scene.js');
 const renderer=window.assetRenderer??=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
 const draw=renderer.render;let scene;
 renderer.render=function(s,c){scene=s;draw.call(this,s,c)};
 const view=fitScene(renderer.domElement,geometry,()=>{},renderer);
 try {
   view.size(900);view.build(parts);view.focus();
   const preview=renderer.domElement.toDataURL('image/jpeg',.93);
   const blocks=[];
   for(const node of scene.children){
     if(!node.isMesh||!node.visible)continue;
     const geo=node.geometry, p=geo.attributes.position, col=geo.attributes.color;
     const n=geo.index?.count??p.count, copies=node.isInstancedMesh?node.count:1;
     if(!copies||!n)continue;
     const raw=new Float32Array(n*copies*6);
     const v=new T.Vector3(),m=new T.Matrix4(),c=new T.Color();
     let k=0;
     for(let i=0;i<copies;i++){
       if(node.isInstancedMesh){node.getMatrixAt(i,m);node.getColorAt(i,c)}
       else c.copy(node.material.color);
       for(let j=0;j<n;j++){
         const a=geo.index?geo.index.getX(j):j;
         v.fromBufferAttribute(p,a).applyMatrix4(m).applyMatrix4(node.matrixWorld);
         if(col)c.fromBufferAttribute(col,a);
         raw[k++]=v.x;raw[k++]=v.y;raw[k++]=v.z;
         raw[k++]=c.r;raw[k++]=c.g;raw[k++]=c.b;
       }
     }
     blocks.push(await new Promise(resolve=>{
       const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);
       reader.readAsDataURL(new Blob([raw]));
     }));
   }
   return {blocks,preview}
 }finally{renderer.render=draw;view.dispose()}
}"""


def asset(page,model,path):
    result=page.evaluate(EXTRACT,model)
    raw=np.frombuffer(b"".join(map(base64.b64decode,result["blocks"])),"<f4").reshape(-1,3,6)
    if not len(raw) or not np.isfinite(raw).all():raise ValueError("Invalid vertex buffer")
    pos=raw[:,:,:3]
    normal=np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0])
    length=np.linalg.norm(normal,axis=1)
    good=length>1e-8
    if not good.any():raise ValueError("Empty triangle mesh")
    normals=np.repeat(normal[good]/length[good,None],3,axis=0)
    points=raw[good].reshape(-1,6)
    vertices,index=np.unique(np.column_stack([points,normals]),axis=0,return_inverse=True)
    elements=index.reshape(-1).astype("<u4")
    assert elements.max()<len(vertices)
    views=[]
    access=[]
    buf=bytearray()
    for data,target,typ,component in [(vertices[:,:3],34962,"VEC3",5126),(vertices[:,6:],34962,"VEC3",5126),
                                     (vertices[:,3:6].clip(0,1),34962,"VEC3",5126),(elements,34963,"SCALAR",5125)]:
        views.append(dict(buffer=0,byteOffset=len(buf),byteLength=data.nbytes,target=target))
        access.append(dict(bufferView=len(views)-1,componentType=component,count=len(data),type=typ))
        buf.extend(data.tobytes())
    access[0].update(min=vertices[:,:3].min(0).tolist(),max=vertices[:,:3].max(0).tolist())
    doc=dict(asset=dict(version="2.0",generator="Skopje Facade Atlas"),
      scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name=path.stem)],
      meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,COLOR_0=2),indices=3,material=0)])],
      materials=[dict(doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.85))],
      buffers=[dict(byteLength=len(buf))],bufferViews=views,accessors=access)
    meta=json.dumps(doc,allow_nan=False).encode()
    meta+=b" "*(-len(meta)%4)
    header=struct.pack("<4sIII4s",b"glTF",2,28+len(buf)+len(meta),len(meta),b"JSON")
    tmp=path.with_suffix(".tmp")
    tmp.write_bytes(header+meta+struct.pack("<I4s",len(buf),b"BIN\0")+buf)
    assert tmp.stat().st_size==struct.unpack_from("<I",header,8)[0]
    tmp.replace(path)
    path.with_suffix(".jpg").write_bytes(base64.b64decode(result["preview"].split(",")[1]))
    return dict(name=path.name,triangles=int(good.sum()),degenerateRemoved=int((~good).sum()),
                vertices=len(vertices),draws=1,bytes=path.stat().st_size)
