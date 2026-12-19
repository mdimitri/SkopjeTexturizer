"""Indexed hard-edge tower assets, in local metres. UV axes use metre repeats."""
import json
import struct
import numpy as np


GLAZING = frozenset({"pane","window","end window","side window","end glazing","stair glazing",
                     "return glazing","return light","stair light","landing light"})


def light_channels(boxes, vertex_count):
    """IDs address entire glazed solids, never surrounding frames or roof triangles."""
    channels = np.zeros(vertex_count, dtype="<f4")
    targets = []
    windows = 0
    for i, row in enumerate(boxes):
        tag = row[7]
        if tag not in GLAZING and tag != "light":
            continue
        windows += int(tag in GLAZING)
        start = i * 24
        targets.append([start,tag,*[round(float(x),5) for x in row[:3]]])
        channels[start:start+24] = len(targets)
    info = dict(version=1, attribute="_WINDOW_ID" if windows else "_FIXTURE_ID",
                count=len(targets), windows=windows, fixtures=len(targets)-windows,
                defaultOn=False, emissionLinear=[1.0,0.66,0.34] if windows else [1.0,0.93,0.81],
                verticesPerTarget=24, fields=["firstVertex","tag","x","y","z"], targets=targets)
    return channels,info


def export(path,boxes):
    if not boxes:raise ValueError("Empty asset")
    surfaces=[row[11] for row in boxes if row[7]=="roofMesh"]
    boxes=[row for row in boxes if row[7]!="roofMesh"]
    dims=np.array([row[:6] for row in boxes],np.float32)
    assert np.isfinite(dims).all() and (dims[:,3:]>0).all()
    colors=np.array([list(bytes.fromhex(r[6][1:])) for r in boxes],np.float32)/255
    colors=np.where(colors<.04045,colors/12.92,((colors+.055)/1.055)**2.4)
    vertices=[]
    for axis in range(3):
        for sign in (-1,1):
            normal=np.eye(3,dtype=np.float32)[axis]*sign
            u,v=(axis+1)%3,(axis+2)%3
            if sign<0:u,v=v,u
            for i,j in [(0,0),(1,0),(1,1),(0,1)]:
                xy=normal*.5
                xy[u],xy[v]=i-.5,j-.5
                vertices.append(np.column_stack([dims[:,:3]+xy*dims[:,3:],
                    np.broadcast_to(normal,(len(boxes),3)),colors,dims[:,3+u]*i,dims[:,3+v]*j]))
    data=np.stack(vertices,1).reshape(-1,11).astype("<f4")
    for i,box in enumerate(boxes):
        if len(box)>=10 and box[9]:
            angle=box[9]
            c,s=np.cos(angle),np.sin(angle)
            rot=np.array([[c,s],[-s,c]])
            chunk=data[24*i:24*i+24]
            chunk[:,:2]=(chunk[:,:2]-dims[i,:2])@rot+dims[i,:2]
            chunk[:,3:5]=chunk[:,3:5]@rot
        if len(box)>10 and box[10]:
            c,s=np.cos(box[10]),np.sin(box[10])
            rot=np.array([[c,0,-s],[0,1,0],[s,0,c]])
            chunk=data[24*i:24*i+24]
            chunk[:,:3]=(chunk[:,:3]-dims[i,:3])@rot+dims[i,:3]
            chunk[:,3:6]=chunk[:,3:6]@rot
    indices=(np.arange(0,len(data),4)[:,None]+[0,1,2,0,2,3]).astype("<u4").ravel()
    for surface in surfaces:
        tris=np.array(surface["xyz"],np.float32).reshape(-1,3,3)
        normal=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
        length=np.linalg.norm(normal,axis=1)
        if not (np.isfinite(tris).all() and (length>0).all()):
            raise ValueError("Invalid connected roof triangle")
        normal/=length[:,None]
        rgb=np.array([list(bytes.fromhex(c[1:])) for c in surface["colors"]],np.float32)/255
        rgb=np.where(rgb<.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
        points=tris.reshape(-1,3)
        uv=points[:,[0,2]].copy()
        upright=np.repeat(np.abs(normal[:,1])<.15,3)
        uv[upright,1]=points[upright,1]
        uv[upright,0]=points[upright,0]+points[upright,2]
        indices=np.concatenate([indices,np.arange(len(points),dtype="<u4")+len(data)])
        data=np.vstack([data,np.column_stack([points,np.repeat(normal,3,0),np.repeat(rgb,3,0),uv])]).astype("<f4")
    # Opt in per solid. Keep vertex offsets and night-light IDs stable across
    # materials. The contiguous index buffer is also readable as one draw.
    finish=[r[11].get("finish") if len(r)>11 and isinstance(r[11],dict) else None for r in boxes]
    groups=[]
    if any(finish):
        refs=np.zeros(len(data),dtype=np.int32)
        kinds=list(dict.fromkeys([None]+finish))
        refs[:len(boxes)*24]=np.repeat([kinds.index(c) for c in finish],24)
        tris=indices.reshape(-1,3)
        labels=refs[tris[:,0]]
        indices=tris[np.argsort(labels,kind="stable")].reshape(-1)
        groups=[(key,int(np.count_nonzero(labels==i))*3) for i,key in enumerate(kinds) if i in labels]
    buf=bytearray()
    access=[]
    views=[]
    for a,kind in [(data[:,:3],"VEC3"),(data[:,3:6],"VEC3"),(data[:,6:9],"VEC3"),(data[:,9:],"VEC2"),(indices,"SCALAR")]:
        views.append(dict(buffer=0,byteOffset=len(buf),byteLength=a.nbytes,target=34963 if a is indices else 34962))
        access.append(dict(bufferView=len(access),componentType=5125 if a is indices else 5126,count=len(a),type=kind))
        buf.extend(a.tobytes())
    access[0].update(min=data[:,:3].min(0).tolist(),max=data[:,:3].max(0).tolist())
    doc=dict(asset=dict(version="2.0",generator="Skopje Atlas multi-view"),
       scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name=path.stem)],
       meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,COLOR_0=2,TEXCOORD_0=3),
                                    indices=4,material=0)])],
       materials=[dict(pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.85))],
       buffers=[dict(byteLength=len(buf))],bufferViews=views,accessors=access)
    channels,info=light_channels(boxes,len(data))
    if info["count"]:
        mesh=doc["meshes"][0]
        mesh["extras"]={"nightLighting":info}
        mesh["primitives"][0]["attributes"][info["attribute"]]=len(access)
        access.append(dict(bufferView=len(views),componentType=5126,count=len(data),type="SCALAR"))
        views.append(dict(buffer=0,byteOffset=len(buf),byteLength=channels.nbytes,target=34962))
        buf.extend(channels.tobytes())
        doc["buffers"][0]["byteLength"]=len(buf)
    if groups:
        params={None:("Masonry",0,.85),"bronze":("Bronze solar glass",.38,.19),
                "cobalt":("Blue solar glass",.34,.16),"clear":("Office glazing",.18,.27),
                "alloy":("Painted aluminium",.52,.38)}
        primitives=doc["meshes"][0]["primitives"]
        template=primitives.pop()
        doc["materials"]=[]
        offset=0
        for i,(key,count) in enumerate(groups):
            name,metal,rough=params[key]
            doc["materials"].append(dict(name=name,pbrMetallicRoughness=dict(
                metallicFactor=metal,roughnessFactor=rough)))
            index=4 if i==0 else len(access)
            if i:access.append(access[4].copy())
            access[index].update(byteOffset=offset*4,count=count)
            primitives.append(dict(template,indices=index,material=i))
            offset+=count
    meta=json.dumps(doc,allow_nan=False).encode()
    meta+=b" "*(-len(meta)%4)
    tmp=path.with_suffix(".tmp")
    tmp.write_bytes(struct.pack("<4sIII4s",b"glTF",2,28+len(buf)+len(meta),len(meta),b"JSON")+
                    meta+struct.pack("<I4s",len(buf),b"BIN\0")+buf)
    tmp.replace(path)
    return dict(name=path.name,triangles=len(indices)//3,bytes=path.stat().st_size)
