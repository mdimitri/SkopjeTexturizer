import * as T from "../vendor/three.module.js";

// Local Y-up metres, with the front at +Z. Plot coordinates are east/north.
import {yard,passage} from "./novo_ground.js";
import { podium } from "./novo_podium.js";
import { lining } from "./novo_court.js?v=26";
import { cutMesh } from "./novo_cut.js?v=25";
import { reflow, dress } from "./novo_layout.js?v=23";
const cube = new T.BoxGeometry();
const glazing = new Set(["pane","window","end window","side window","end glazing","stair glazing","glazing","glass","light"]);
export function bakeNovo({novo,footprint_local,height}) {
  if(novo.mass){
    const m=novo.mass;
    const base={size:m.size,centre:[m.size[0]/2,-m.size[1]/2],boxes:podium(m,novo.rules)};
    const packets=bakeNovo({novo:base,footprint_local:m.frame,height:m.pitch*m.base});
    for(const garden of m.gardens||[]){
      const inner={size:garden.size,centre:[0,0],boxes:yard(...garden.size,novo.residents)};
      packets.push(...bakeNovo({novo:inner,footprint_local:garden.frame,height:0}));
    }
    for(const upper of m.upper){
      const block={...m.models[upper.source],rules:novo.rules};
      const [packet]=bakeNovo({novo:block,footprint_local:upper.frame,height});
      for(let i=1;i<packet.positions.length;i+=3)packet.positions[i]+=m.pitch*m.base;
      packets.push(packet);
    }
    return packets;
  }
  const {size,centre,splice} = novo;
  const ring=splice?.frame||footprint_local;
  const [x,y]=ring[0], [a,b]=ring[1], [c,d]=ring[3];
  let boxes=reflow(novo.boxes,Math.hypot(a-x,b-y)/size[0],Math.hypot(c-x,d-y)/size[1],{...novo.rules,centre});
  boxes=dress(boxes,splice,novo.rules);
  if(splice?.replaceRoof)boxes=boxes.filter(r=>r[7]!=="roofMesh" && !novo.rules.roofParts.includes(r[7]) && r[1]<height);
  const plot = new T.Matrix4().set(
    (a-x)/size[0],0,(x-c)/size[1],(a+c)/2,
    0,1,0,0,
    (y-b)/size[0],0,(d-y)/size[1],-(b+d)/2,
    0,0,0,1
  ).multiply(new T.Matrix4().makeTranslation(-centre[0],0,-centre[1]));
  let count=0, length=0;
  for(const row of boxes) {
    if(row[7]==="roofMesh") {
      const n=row[11].xyz.length/3;
      count+=n; length+=n;
    } else {count+=24; length+=36;}
  }
  const positions=new Float32Array(count*3), colors=new Float32Array(count*3),
    normals=new Float32Array(count*3), rooms=new Uint8Array(count), indices=new Uint32Array(length);
  const matrix=new T.Matrix4(), normal=new T.Matrix3(), rot=new T.Euler(),
    p=new T.Vector3(), n=new T.Vector3(), scale=new T.Vector3(), palette=new Map();
  function color(hex) {
    if(!palette.has(hex))palette.set(hex,new T.Color(hex));
    return palette.get(hex);
  }
  let v=0, k=0;
  for(const [i,row] of boxes.entries()){
    if(row[7]==="roofMesh"){
      const roof=row[11];
      for(let j=0;j<roof.xyz.length;j+=9){
        const tri=[0,3,6].map(offset=>new T.Vector3().fromArray(roof.xyz,j+offset).applyMatrix4(plot));
        T.Triangle.getNormal(...tri,n);
        for(const point of tri){
          point.toArray(positions,v*3);
          n.toArray(normals,v*3);
          color(roof.colors[j/9]).toArray(colors,v*3);
          indices[k++]=v++;
        }
      }
      continue;
    }
    const rgb=color(row[6]);
    matrix.makeRotationFromEuler(rot.set(0,row[10]||0,row[9]||0,"YXZ"))
      .scale(scale.fromArray(row,3)).setPosition(row[0],row[1],row[2]).premultiply(plot);
    normal.getNormalMatrix(matrix);
    if(glazing.has(row[7])) rooms.fill(1+((Math.imul(i+1,2654435761)>>>0)%240),v,v+24);
    for(const index of cube.index.array) indices[k++]=v+index;
    for(let j=0;j<24;j++,v++){
      p.fromBufferAttribute(cube.attributes.position,j).applyMatrix4(matrix).toArray(positions,v*3);
      n.fromBufferAttribute(cube.attributes.normal,j).applyNormalMatrix(normal).toArray(normals,v*3);
      rgb.toArray(colors,v*3);
    }
  }
  const packet={surveyMesh:true,positions,normals,colors,rooms,indices,kind:"standard",side:T.FrontSide,
    roughness:.85,metalness:0,toneMapped:true};
  const host=splice?cutMesh(packet,splice,height):packet;
  const court=novo.court;
  if(!court)return [host];
  const packets=[host];
  for(const opening of [court,...(court.others||[])]){
    packets.push(bakeOpening(host,{...opening,residents:novo.residents}));
  }
  if(court.links?.length){
    for(const mesh of packets)cutMesh(mesh,{cut:[],masks:[],contacts:court.links},height);
    for(const link of court.links){
      const inner={size:link.size,centre:[0,0],boxes:passage(link.size,link.height)};
      packets.push(...bakeNovo({novo:inner,footprint_local:link.frame,height:link.height}));
    }
  }
  return packets;
}

function bakeOpening(host,court){
  const loop=court.frame.slice();
  const area=loop.reduce((a,[x,y],i)=>a+x*loop[(i+1)%4][1]-y*loop[(i+1)%4][0],0);
  if(area<0)loop.reverse();
  const edges=loop.map((p,i)=>[p,loop[(i+1)%4]]);
  cutMesh(host,{cut:court.cut,masks:[],edges},court.eave);
  const delta=2*(court.step||0);
  const ground=yard(court.size[0]-delta,court.size[1]-delta,court.residents,court.phase);
  const inner={size:court.size,centre:[0,0],boxes:lining(court).concat(ground)};
  return bakeNovo({novo:inner,footprint_local:court.frame,height:court.eave})[0];
}
