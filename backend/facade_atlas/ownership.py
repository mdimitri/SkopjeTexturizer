"""Visible OSM wall observations. Geometry labels and semantic support stay separate."""
import json
import math
import threading
from functools import lru_cache

import cv2
import numpy as np
from shapely import STRtree, box

from ..capture_metadata import matches_image_pose, resolved_capture_pose, screenshot_horizontal_fov
from ..geometry import build_facades, camera_basis, focal_length_px, project_points, clip_polygon_near_plane
from .survey import PROJ, encode
from .heights import resolve_height, align, visible_minimum
from . import envelope


class Scene:
    def __init__(self, ways, reserved, device="cuda:0"):
        self.ways = ways
        self.reserved = set(reserved)
        self.names = [name for name, way in ways.items() if len(way[0]) >= 3]
        boxes = []
        for name in self.names:
            x,z = zip(*ways[name][0])
            boxes.append(box(min(x), min(z), max(x), max(z)))
        self.index = STRtree(boxes)
        self.device = device
        self.gpu = threading.Lock()
        self.faces = lru_cache(maxsize=4096)(lambda name: build_facades(ways[name][0]))

    def nearby(self, cam, target, point, edits=None):
        edits = edits or {}
        x,z = cam["x"], cam["z"]
        nearby = {self.names[i] for i in self.index.query(box(x-125,z-125,x+125,z+125))}
        if target in self.ways:
            nearby.add(target)
        walls, roofs = [], []
        forward, right, up = camera_basis(cam["yaw"],cam["pitch"],0)
        origin = np.array([x,cam["y"],z])
        f = focal_length_px(cam["width"],cam["fov"])
        # Wall coordinates (horizontal metres from p0, metres below top, 1)
        # to homogeneous camera image coordinates. Valid even across the near plane.
        projection = np.array([right*f + forward*cam["width"]/2,
                               -up*f + forward*cam["height"]/2,forward])
        for name in sorted(nearby):
            footprint, _, height, source = self.ways[name]
            if name==target:
                height = point["building_height_m"]
                source = "plan / "+source
            edit = edits.get(name)
            if edit:
                height,source = edit["height"],edit["source"]
                footprint = edit.get("footprint",footprint)
            height = max(2.,float(height))
            if height < cam["y"]:
                top = [np.array([a,height,b]) for a,b in footprint]
                clipped = clip_polygon_near_plane(top,origin,forward,near=0.3)
                if len(clipped)>=3:
                    roofs.append((height,project_points(np.array(clipped),cam)[0]))
            faces = build_facades(footprint) if edit and "footprint" in edit else self.faces(name)
            for face in faces:
                a,b = np.array(face.p0),np.array(face.p1)
                normal = np.array(face.normal)
                distance = (np.array([x,z])-a)@normal
                if distance < 0.05:
                    continue
                dx,dz = (b-a)/face.length
                plane = projection @ np.array([[dx,0,a[0]-x],[0,-1,height-cam["y"]],[dz,0,a[1]-z]])
                corners = plane @ np.array([[0,face.length,face.length,0],[0,0,height,height],[1,1,1,1]])
                u,v,d = corners
                if (max(d)<0.3 or max(u)<0 or max(v)<0 or
                    min(u-cam["width"]*d)>0 or min(v-cam["height"]*d)>0):
                    continue
                walls.append((name,face,height,source,plane))
        return walls, roofs

    def observe(self, path, image, mask, row, point, edits=None):
        h,w = image.shape[:2]
        pose = resolved_capture_pose(row["final_url"])
        if not pose or not matches_image_pose(path,pose):
            return encode(".jpg",image),None,"Missing or inconsistent camera pose",None
        x,z = PROJ.to_local(pose["pano_lat"],pose["pano_lng"])
        cam = dict(x=x,y=2.5,z=z,yaw=pose["pano_heading"],pitch=pose["pano_pitch"],roll=0,
                   width=w,height=h,fov=screenshot_horizontal_fov(pose["pano_fov"],w,h))
        target = row["osm_building_id"]
        edits = dict(edits or {})
        lock = edits.pop("@camera",None)
        original_cam = cam.copy()
        diagnostics = dict(reason="Camera locked")
        if lock:
            cam.update({k:cam[k]+v for k,v in lock.items()})
            if not 10<cam["fov"]<170:
                raise ValueError("Camera field of view is outside its usable range")
        walls, roofs = self.nearby(cam,target,point,edits)
        with self.gpu:
            labels, depth = raster(cam,walls,roofs,self.device)
        if not lock:
            with self.gpu:
                shift,diagnostics = align(cam,mask,labels,walls,target,self.device)
            if shift:
                cam.update({k:cam[k]+v for k,v in shift.items()})
                walls, roofs = self.nearby(cam,target,point,edits)
                with self.gpu:
                    labels,depth = raster(cam,walls,roofs,self.device)
        automatic = dict(accepted=False,kind="prior",reason="No mapped target footprint")
        solution = None
        fitted = {}
        if target in edits:
            automatic = dict(accepted=False,kind="manual",reason="Manual override active")
        elif target in self.ways and target not in self.reserved:
            prior = float(point["building_height_m"])
            tagged = self.ways[target][3]=="OSM"
            automatic = resolve_height(mask,labels,depth,walls,target,prior,tagged)
            measured = automatic["metres"] if automatic["accepted"] else prior
            footprint = self.ways[target][0]
            with self.gpu:
                solution = envelope.solve(image,mask,labels,depth,walls,target,footprint,cam,
                                          measured,automatic["kind"]=="roof",bool(lock),self.device)
            source = ("visible minimum" if automatic["kind"]=="minimum" else "roof estimate") if automatic["accepted"] else "plan / "+self.ways[target][3]
            # Re-project the full neighbourhood. The outline search approximates
            # occlusion, so neither a new hidden wall nor a priority inversion
            # should win just because its sampled boundary scored well.
            if solution["accepted"]:
                trial = solution["alternatives"][0]
                trial_cam = {**cam,**trial["camera"]}
                shape = dict(height=trial["height"],footprint=trial["footprint"],source=source)
                candidate, covers = self.nearby(trial_cam,target,point,{**edits,target:shape})
                with self.gpu:
                    ids,z = raster(trial_cam,candidate,covers,self.device)
                def supported(ids,group):
                    visible = np.isin(ids,[j for j,(name,*_) in enumerate(group,1) if name==target])
                    return np.count_nonzero(visible & (cv2.resize(mask,ids.shape[::-1],interpolation=cv2.INTER_NEAREST)>0))
                if automatic.get("boundary")=="partial":
                    check, covers = self.nearby(trial_cam,target,point,
                                               {**edits,target:{**shape,"height":prior}})
                    with self.gpu:
                        probe,dist = raster(trial_cam,check,covers,self.device)
                    new_bound = visible_minimum(mask,probe,dist,check,target,allow_partial=True)
                else:
                    new_bound = visible_minimum(mask,ids,z,candidate,target)
                if (supported(ids,candidate)<.90*supported(labels,walls) or
                    (automatic.get("minimum") and not new_bound) or
                    (tagged and abs(shape["height"]-prior)>prior*.35 and automatic["kind"]=="roof")):
                    solution.update(accepted=False,confidence="limited",reason="Review visibility or scale change")
                    trial["supported"] = False
                else:
                    if new_bound:
                        automatic["minimum"] = new_bound["metres"]
                        if automatic["kind"]=="minimum" or new_bound["metres"]>shape["height"]:
                            shape["height"] = max(prior,new_bound["metres"])
                            automatic.update(new_bound,reason=("Cropped" if new_bound["boundary"]=="crop" else "Obscured")+" roof · visible minimum")
                            shape["source"] = "visible minimum" if shape["height"]>prior else source
                    if shape["height"]!=prior or automatic["accepted"]:
                        automatic.update(metres=shape["height"],accepted=shape["height"]!=prior)
                    trial["height"] = shape["height"]
                    cam = trial_cam
                    fitted[target] = shape
                    if "camera" in trial["changes"]:
                        diagnostics["reason"] = "Joint geometry alignment"
            if automatic["accepted"] and target not in fitted:
                fitted[target] = dict(height=measured,source=source)
            if fitted:
                walls, roofs = self.nearby(cam,target,point,{**edits,**fitted})
                with self.gpu:
                    labels,depth = raster(cam,walls,roofs,self.device)
            competing = automatic.get("roof_trial",{})
            if competing.get("accepted") and competing.get("face")!=automatic.get("face"):
                automatic["conflict"] = "Different faces suggest different roof heights"
        overlay,wall,note,record = describe(image,mask,cam,labels,depth,walls,target,point,self.reserved)
        buildings = {}
        for name in {target,*edits,*(m["osm"] for m,_,_ in record["observations"])}:
            if name not in self.ways or name in self.reserved:
                continue
            footprint,_,original,source = self.ways[name]
            if name==target:
                original = point["building_height_m"]
            height = automatic["metres"] if name==target and automatic["accepted"] else original
            current = edits.get(name,fitted.get(name,{}))
            buildings[name] = dict(original=original,source=source,base=footprint,
                footprint=current.get("footprint",footprint),height=current.get("height",height),
                manual=name in edits,storeys=current.get("storeys"))
        meta = json.loads(record["metadata"])
        meta.update(original_camera=original_cam,alignment=diagnostics,camera_locked=bool(lock),buildings=buildings,estimate=automatic,target=target,solution=solution)
        record["metadata"] = json.dumps(meta)
        return overlay,wall,note,record


def raster(cam,walls,roofs,device):
    """Intersect half-resolution rays with finite walls in bounded groups on CUDA."""
    import torch
    h,w = cam["height"]//2,cam["width"]//2
    with torch.inference_mode():
        y,x = torch.meshgrid(torch.arange(h,device=device,dtype=torch.float32),
                             torch.arange(w,device=device,dtype=torch.float32),indexing="ij")
        x = (x+.5)*(cam["width"]/w)-.5
        y = (y+.5)*(cam["height"]/h)-.5
        rays = torch.stack((x,y,torch.ones_like(x))).reshape(3,-1)
        depth = torch.full((h*w,),torch.inf,device=device)
        owners = torch.zeros(h*w,device=device,dtype=torch.int32)
        # Inverse plane gives (wall x/depth, wall y/depth, 1/depth).
        # Avoid TF32 rounding in boundary and near-parallel cases.
        for start in range(0,len(walls),16):
            chunk = walls[start:start+16]
            planes = np.linalg.inv(np.stack([v[4] for v in chunk]))
            mat = torch.as_tensor(planes,dtype=torch.float32,device=device)
            sizes = torch.tensor([[v[1].length,v[2]] for v in chunk],device=device)
            u,v,q = (mat @ rays).unbind(1)
            valid = ((q>0) & (q<=1/.3) & (u>=0) & (v>=0) &
                     (u<=sizes[:,0:1]*q) & (v<=sizes[:,1:2]*q))
            dist,idx = q.reciprocal().masked_fill_(~valid,torch.inf).min(0)
            owners = torch.where(dist<depth,idx.int()+start+1,owners)
            depth = torch.minimum(depth,dist)
        ids = owners.view(h,w).cpu().numpy().astype(np.uint16)
        z = depth.view(h,w).cpu().numpy()
    if roofs:
        forward,_,up = camera_basis(cam["yaw"],cam["pitch"],0)
        f = focal_length_px(cam["width"],cam["fov"])
        dy = forward[1]+up[1]*(cam["height"]/2-((np.arange(h)+.5)*cam["height"]/h-.5))/f
        for height,uv in roofs:
            inside = np.zeros((h,w),np.uint8)
            cv2.fillPoly(inside,[np.rint(uv*[w/cam["width"],h/cam["height"]]).astype(np.int32)],1)
            distance = (height-cam["y"])/np.minimum(dy,-1e-8)
            closer = (inside>0) & (dy[:,None]<0) & (distance[:,None]<z)
            ids[closer] = 0
            np.copyto(z,distance[:,None],where=closer)
    return ids,z


def extract(image, owned, plane, length, height):
    scale = min(24,1280/max(height,length))
    w,h = round(length*scale),round(height*scale)
    if min(w,h)<6:
        return None
    transform = plane @ np.diag([length/(w-1),height/(h-1),1.])
    # Explicitly mask the part of the homography behind the camera.
    depth = transform[2,0]*np.arange(w)+transform[2,1]*np.arange(h)[:,None]+transform[2,2]
    support = cv2.warpPerspective(owned,transform,(w,h),flags=cv2.WARP_INVERSE_MAP|cv2.INTER_NEAREST)
    support[depth<.3] = 0
    if np.count_nonzero(support)<16:
        return None
    crop = cv2.warpPerspective(image,transform,(w,h),flags=cv2.WARP_INVERSE_MAP|cv2.INTER_LINEAR)
    crop[support==0] = (51,42,34)
    return encode(".jpg",crop),encode(".png",support),transform.tolist(),float((support>0).mean())


def describe(image,mask,cam,labels,depth,walls,target,point,reserved):
    h,w = mask.shape
    full = cv2.resize(labels,(w,h),interpolation=cv2.INTER_NEAREST)
    counts = np.bincount(full.ravel(),minlength=len(walls)+1)
    hits = np.bincount(full[mask>0],minlength=len(walls)+1)
    observations = []
    skipped = 0
    planned = point["facade_index"]
    for label,(osm,face,height,source,plane) in enumerate(walls,1):
        if osm in reserved:
            skipped += int(counts[label]>0)
            labels[labels==label]=0
            continue
        if hits[label]<300:
            continue
        owned = cv2.bitwise_and(mask,cv2.compare(full,label,cv2.CMP_EQ))
        result = extract(image,owned,plane,face.length,height)
        if result is None:
            continue
        crop,valid,warp,coverage = result
        support = float(hits[label]/counts[label])
        offset = np.array([cam["x"],cam["z"]])-(np.array(face.p0)+face.p1)/2
        incidence = float(np.clip(offset@face.normal/max(.01,np.linalg.norm(offset)),0,1))
        expected = osm==target and face.index==planned
        score = coverage*support*incidence*min(1.,hits[label]/12000)
        # Geometry support tiers only. Neither implies a verified association.
        usable = coverage>=.08 and support>=.25 and incidence>=.15 and hits[label]>=1000
        meta = dict(label=label,osm=osm,face=face.index,role="planned" if expected else
                    ("other target wall" if osm==target else "neighbour"),
                    width=face.length,height=height,height_source=source,coverage=round(coverage,4),
                    support=round(support,4),pixels=int(hits[label]),incidence=round(incidence,4),
                    score=round(float(score),5),usable=bool(usable),warp=warp)
        observations.append((meta,crop,valid))
    observations.sort(key=lambda item:(item[0]["usable"],item[0]["osm"]==target,item[0]["score"]),reverse=True)
    choice = next((o for o in observations if o[0]["usable"] and o[0]["osm"]==target),None)
    automatic = choice[0]["label"] if choice else None
    if choice:
        meta = choice[0]
        note = f"Wall {meta['face']} · {meta['role']} · {meta['coverage']:.0%} wall coverage · provisional"
    else:
        note = "No supported target wall · inspect visible alternatives" if observations else "No supported walls"
    palette = np.zeros((len(walls)+1,3),np.uint8)
    for meta,_,_ in observations:
        n = meta["label"]
        palette[n] = (65+(n*79)%175,65+(n*43)%175,65+(n*131)%175)
    palette[0] = 0
    if automatic:
        palette[automatic] = (55,210,254)
    colours = palette[full]
    view = image.copy()
    view[mask==0] //= 3
    overlay = cv2.addWeighted(view,.60,colours,.40,0)
    if automatic:
        contours,_ = cv2.findContours((full==automatic).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(overlay,contours,-1,(0,196,255),2)
    distance = np.clip(np.nan_to_num(depth,posinf=0)*100,0,65535).astype(np.uint16)
    scene = dict(auto=automatic,metadata=json.dumps(dict(camera=cam,planned=planned,
                 reserved_surfaces=skipped,surfaces=len(walls))),labels=encode(".png",labels),
                 depth=encode(".png",distance),ownership=encode(".png",palette[labels]),
                 observations=observations)
    return encode(".jpg",overlay),choice[1] if choice else None,note,scene
