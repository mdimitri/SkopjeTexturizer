// Resolve semantic assemblies only at draw time. A pane, jamb or rail picks its parent.
const clamp=(x,a,b)=>Math.max(a,Math.min(x,b));
export function solids(parts){
  const boxes=[],slabs=[];
  const holes=parts.filter(p=>p.role==="opening");
  function box(i,x,y,z,w,h,d,color,angle=0){
    if(w>.0001&&h>.0001&&d>.0001)boxes.push([i,x+w/2,y+h/2,z+d/2+(parts[i].plane||0),w,h,d,angle,color]);
  }
  function wall(i,p){
    if(p.relief){
      const {strips}=p.relief;
      // The podium is masonry too. A separate solid would seal its doors.
      const plinth=p.relief.details?.find(q=>q.kind==="plinth"&&q.y<=.01);
      const base=plinth?.h??p.relief.base,baseColor=plinth?.color??p.relief.baseColor;
      const podium=p.relief.podium?.depth??0;
      if(base>0)wall(i,{...p,relief:null,h:base,z:p.z+podium,d:p.d+podium-(p.relief.podium?.back??0),color:baseColor});
      const back=Math.min(0,...strips.map(s=>s.projection));
      for(const s of strips){
        const top=s.roof?.top??p.h;
        const over=p.relief.overhang;
        const raised=over&&s.x+s.w/2>=over.l&&s.x+s.w/2<over.r&&over.base>base&&over.base<top;
        const boundary=raised?over.base:top;
        wall(i,{...p,relief:null,x:s.x,w:s.w,y:base,h:boundary-base,z:s.projection,
          d:p.d+s.projection-back,color:s.color,joint:p.relief.joint});
        if(raised)wall(i,{...p,relief:null,x:s.x,w:s.w,y:boundary,h:top-boundary,z:over.depth,
          d:p.d+over.depth-back,color:s.color});
        if(s.roof&&!s.roof.cover){
          const {lip,band,color}=s.roof;
          box(i,s.x,top-band,s.projection-.025,s.w,band,lip+.025,color);
          box(i,s.x,top-.085,s.projection-.065,s.w,.085,lip+.135,color);
          box(i,s.x,top-band-.05,s.projection-.025,s.w,.05,lip+.085,"#575d62");
        }
      }
      return;
    }
    function masonry(a,b,y,h){
      const joint=p.joint;
      if(!joint){box(i,a,y,p.z-p.d,b-a,h,p.d,p.color);return;}
      box(i,a,y,p.z-p.d,b-a,h,p.d,"#42474b");
      const size=clamp(joint,.35,2.4);
      for(let k=Math.floor(a/size);k*size<b;k++){
        const l=Math.max(a,k*size+.012),r=Math.min(b,(k+1)*size-.012);
        for(let j=Math.floor(y/size);j*size<y+h;j++){
          const bottom=Math.max(y,j*size+.012),top=Math.min(y+h,(j+1)*size-.012);
          box(i,l,bottom,p.z,r-l,top-bottom,.03,p.color);
        }
      }
    }
    // Sweep each wall interval, subtracting the union of through-openings.
    const left=p.x,right=p.x+p.w,top=p.y+p.h;
    const cuts=[...new Set([left,right,...holes.flatMap(q=>[q.x,q.x+q.w]).filter(x=>x>left&&x<right)])].sort((a,b)=>a-b);
    const sorted=holes.slice().sort((a,b)=>a.y-b.y);
    for(let k=1;k<cuts.length;k++){
      const a=cuts[k-1],b=cuts[k];
      let y=p.y;
      for(const q of sorted){
        if(q.x>=b||q.x+q.w<=a||q.y>=top||q.y+q.h<=y)continue;
        masonry(a,b,y,Math.min(top,q.y)-y);
        y=Math.max(y,q.y+q.h);
      }
      masonry(a,b,y,top-y);
    }
  }
  function opening(i,p){
    const {x,y,w,h,color}=p, frame=p.frame||"#e2e0d9";
    const balcony=p.type.startsWith("balcony.");
    const z=clamp(p.z,-3,-.065),border=Math.min(p.border||.085,w*.1,h*.1);
    const shade=balcony?"#9d9688":"#b9b8b2";
    // Reveal, soffit, sill, rear glazing and perimeter frame.
    box(i,x,y,z,border,h,-z,shade);
    box(i,x+w-border,y,z,border,h,-z,shade);
    box(i,x,y+h-border,z,w,border,-z,"#908879");
    box(i,x,y,z,w,border,-z+(balcony?0:.095),frame);
    box(i,x,y,z-.055,w,h,.055,color);
    const panes=clamp(Math.round(p.panes||2),1,10);
    const divisions=p.bars?[0,...p.bars,1]:Array.from({length:panes+1},(_,j)=>j/panes);
    for(let j=0;j<=panes;j++){
      const size=j===0||j===panes?border:.053;
      box(i,x+border+(w-2*border)*divisions[j]-size/2,y,z,size,h,.058,frame);
    }
    for(const level of [0,h-border])box(i,x,y+level,z,w,border,.064,frame);
    for(const level of p.transoms||[])box(i,x,y+h*level-.025,z,w,.05,.058,frame);
    if(p.fascia){
      const high=Math.min(.52,h*.19);
      box(i,x,y+h-high,0,w,high,.11,p.fascia);
      box(i,x,y+h-high-.045,0,w,.045,.17,frame);
    }
    if(p.type==="ground.entry"){
      // Recessed paired leaves, handles, threshold and a small lintel.
      const door=Math.min(2.28,h-.08);
      for(const mid of [x+w*.5-.09,x+w*.5+.09]){
        box(i,mid-.016,y+.76,z+.06,.032,.47,.045,"#394250");
      }
      box(i,x,y+door-.055,z,w,.055,.08,frame);
      box(i,x,y,0,w,.06,.22,shade);
      box(i,x-.12,y+h-.04,.01,w+.24,.105,.52,frame);
    }
    if(!balcony)return;
    const depth=clamp(p.d,.08,4);
    const delta=clamp(Math.tan((p.angle||0)*Math.PI/180)*w/2,-depth+.04,depth-.04);
    const plane=p.plane||0,l=depth+delta,r=depth-delta;
    if(p.rail&&p.style==="bow"){
      const high=clamp(p.railHeight||1,.3,1.8);
      const n=18;
      function at(j){
        const angle=Math.PI*j/n;
        return [x+w*.5*(1-Math.cos(angle)),depth*(.18+.82*Math.sin(angle))];
      }
      for(let j=0;j<n;j++){
        const [u,a]=at(j),[v,b]=at(j+1);
        slabs.push({i,x:u,y:y-.2,w:v-u,h:.26,l:a+plane,r:b+plane,back:z+plane,color:frame});
        const dx=v-u,dz=b-a,turn=-Math.atan2(dz,dx)*180/Math.PI;
        boxes.push([i,(u+v)/2,y+.06+high/2,plane+(a+b)/2,Math.hypot(dx,dz)+.018,high,.095,turn,p.infill||frame,true]);
      }
      for(const end of [x,x+w])box(i,end-.045,y+.06,0,.09,high,depth*.18,p.infill||frame);
      return;
    }
    // The front corners have independent depths. The back stays flush with the reveal.
    slabs.push({i,x,y:y-.2,w,h:.26,l:l+plane,r:r+plane,back:z+plane,color:frame});
    if(!p.rail)return;
    const high=clamp(p.railHeight||1,.3,1.8);
    const metal="#394250";
    const start=boxes.length;
    function rail(x0,z0,x1,z1){
      const dx=x1-x0,dz=z1-z0,len=Math.hypot(dx,dz);
      const angle=-Math.atan2(dz,dx)*180/Math.PI;
      const count=Math.max(1,Math.ceil(len/(p.style==="pickets"?.14:1.04)));
      const bar=(level,height,thickness,color)=>boxes.push([i,x0+dx/2,y+.06+level+height/2,plane+z0+dz/2,len,height,thickness,angle,color]);
      const size=p.railSize||.055;
      bar(high-size,size,size+.01,metal);
      bar(.055,.042,.04,metal);
      if(p.style==="horizontal"){
        bar(.035,high*.48,.085,p.infill||"#a66a56");
        for(const t of [.6,.76])bar(t*high,.035,.038,metal);
      }else if(p.style!=="pickets")bar(.095,high-.19,.028,p.infill||"#576577");
      for(let j=0;j<=count;j++)box(i,x0+dx*j/count-.019,y+.06,z0+dz*j/count-.019,.038,high,.038,metal);
    }
    rail(x,l,x+w,r);rail(x,0,x,l);rail(x+w,0,x+w,r);
    for(let k=start;k<boxes.length;k++)boxes[k].push(true);
  }
  parts.forEach((p,i)=>{
    if(p.role==="masonry")wall(i,p);
    if(p.role==="opening")opening(i,p);
  });
  return {boxes,slabs};
}

export function slabMesh(T,slabs,material){
  const positions=[],colors=[],owners=[];
  for(const {i,x,y,w,h,l,r,back,color} of slabs){
    const vertices=[y,y+h].flatMap(v=>[[x,v,back],[x+w,v,back],[x+w,v,r],[x,v,l]]);
    const tint=new T.Color(color);
    for(const [a,b,c,d] of [[0,1,2,3],[4,7,6,5],[0,4,5,1],[3,2,6,7],[0,3,7,4],[1,5,6,2]]){
      for(const j of [a,b,c,a,c,d]){
        positions.push(...vertices[j]);colors.push(tint.r,tint.g,tint.b);
      }
      owners.push(i,i);
    }
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute("position",new T.Float32BufferAttribute(positions,3));
  geo.setAttribute("color",new T.Float32BufferAttribute(colors,3));
  geo.computeVertexNormals();
  const mesh=new T.Mesh(geo,material);
  mesh.userData.owners=owners;
  return mesh;
}


// Subassemblies measured outside the main floor repeat. Tessellate only
// when the envelope changes. Dimensions are local to the selected wall.
function assemblies(relief,face){
  const dark="#465154",metal="#838c8e",glass="#738f9e";
  function solid(x,y,z,w,h,d,c){
    const a=[x,y,z],b=[x+w,y,z],e=[x,y,z+d],f=[x+w,y,z+d];
    const above=v=>[v[0],v[1]+h,v[2]];
    const [A,B,E,F]=[a,b,e,f].map(above);
    face(e,f,F,E,c);face(b,a,A,B,c);face(E,F,B,A,c);face(a,b,f,e,c);
    face(a,e,E,A,c);face(f,b,B,F,c);
  }
  for(const item of relief.details||[]){
    const {x,y,z,w,h,d,kind,color}=item,t=y+h,r=x+w,front=z+d;
    if(kind==="plinth"&&y<=.01)continue;
    if(kind==="terrace"){
      solid(x-.035,y,z,w+.07,.16,d,color);
      solid(x,t-.04,z,w,.04,.05,dark);
      for(const u of [x,r-.04])solid(u,t-.04,z,.04,.04,d,dark);
      for(let u=x;u<=r;u+=.65)solid(u,y,z,.035,h,.035,dark);
      solid(x,y+.13,front-.05,w,.045,.05,dark);
      solid(x,t-.04,front-.05,w,.04,.05,dark);
      for(let u=x;u<=r;u+=.66)solid(u,y,front-.05,.035,h,.035,dark);
    }else if(kind==="pergola"){
      solid(x+.06*w,y,-1.15,.88*w,h*.83,.14,dark);
      solid(x,y-.05,-1.26,w,.12,1.43,dark);
      for(let u=x+w*.08;u<r-w*.07;u+=1.36)solid(u,y,-1.01,1.28,h*.53,.04,"#4f606e");
      for(const v of [z-1.6,z-.55,front-.95])solid(x,t-.08,v,w,.07,.07,dark);
      for(let u=x;u<=r;u+=.91){
        solid(u,t-.06,z-1.62,.05,.06,d+.7,dark);
        solid(u,y,z-.4,.04,h,.04,dark);
      }
      for(let u=x;u<r-.91;u+=.91)solid(u,t-.08,z-1.6,.88,.018,d+.65,glass);
    }else if(kind==="canopy"){
      solid(x,y,z,w,h*.4,d,color);
      for(let u=x;u<r;u+=1.22)solid(u,y-.04,z,.065,h+.06,d+.05,dark);
      solid(x,y,front,w,h,.06,metal);
    }else if(kind==="dormer"){
      solid(x,y,z,w,h,d,color);
      solid(x+.08,y+.09,front,w-.16,h-.18,.05,dark);
      for(let u=x+.15;u<r-.4;u+=.84)solid(u,y+.19,front+.05,Math.min(.78,r-.12-u),h-.36,.02,glass);
      solid(x-.05,t,z,w+.1,.085,d+.08,"#ab6c57");
    }else if(["hip","mansard","hood","awning"].includes(kind)){
      const trim=kind==="hip" ? .28*w : kind==="hood" ? .42*w : 0;
      const start=kind==="mansard"?z+.08:z+.12;
      const a=[x+trim,t,start],b=[r-trim,t,start],c=[r,y,front],e=[x,y,front];
      face(a,b,c,e,color);
      face(a,e,[x,y,z],[x,t,z],color);
      face(c,b,[r,t,z],[r,y,z],color);
      solid(x-.04,y-.08,z,w+.08,.1,d+.08,color);
      const n=Math.max(2,Math.round(w/(kind==="awning" ? .23 : .42)));
      for(let k=1;k<n;k++){
        const l=x+k*w/n,u=x+trim+k*(w-2*trim)/n;
        const width=kind==="awning" ? .09 : .022;
        face([u,t,start+.02],[u+width,t,start+.02],[l+width,y,front+.02],[l,y,front+.02],
          kind==="awning"?"#d0b680":dark);
      }
    }else solid(x,y,z,w,h,d,color);
  }
}

// Slice the original (possibly concave) plan at every front volume and plan
// corner. Only the surveyed edge changes. Unseen roof surfaces are continuations.
export function volumeGeometry(T,ring,wall,relief){
  const pos=[],colors=[];
  const strips=relief.strips;
  const cuts=[...new Set([...ring.map(v=>v.x),...(relief.rearEaves||[]).map(p=>p.x),...strips.flatMap(s=>[s.x,s.x+s.w])])].sort((a,b)=>a-b);
  function face(a,b,c,d,tone){
    const color=new T.Color(tone);
    for(const v of [a,b,c,a,c,d]){
      pos.push(...v);colors.push(color.r,color.g,color.b);
    }
  }
  // A continuous rear elevation at every cut avoids cracks between
  // neighbours, even where an extra footprint vertex subdivides a strip.
  const shellHeight=relief.proxyHeight??wall.height;
  const rearAt=x=>{
    const line=relief.rearEaves;
    if(!line?.length)return shellHeight;
    const i=line.findIndex(p=>p.x>=x);
    if(i===-1)return line[line.length-1].h;
    if(!i)return line[0].h;
    const a=line[i-1],b=line[i];
    return a.h+(b.h-a.h)*(x-a.x)/Math.max(.000001,b.x-a.x);
  };
  const bands=roofCover(relief,face);
  roofSkins(relief,face,bands);
  assemblies(relief,face);
  const side="#84929b",cap="#747e87";
  for(let i=1;i<cuts.length;i++){
    const l=cuts[i-1],r=cuts[i],mid=(l+r)/2;
    if(r-l<.0001)continue;
    const s=strips.find(t=>mid>=t.x&&mid<t.x+t.w);
    const lines=[];
    ring.forEach((v,j)=>{
      const u=ring[(j+1)%ring.length];
      if((u.x>mid)===(v.x>mid))return;
      const at=x=>-v.y-(u.y-v.y)*(x-v.x)/(u.x-v.x);
      lines.push({l:at(l),r:at(r),mid:at(mid)});
    });
    lines.sort((a,b)=>b.mid-a.mid);
    for(let n=0;n+1<lines.length;n+=2){
      const f=lines[n],b=lines[n+1];
      const front=!!s&&Math.abs(f.mid)<.002;
      const top=front&&s.roof?s.roof.top:shellHeight;
      const left=front?Math.max(b.l,s.projection):f.l,right=front?Math.max(b.r,s.projection):f.r;
      const A=[l,top,left],B=[r,top,right],C=[r,top,b.r],D=[l,top,b.l];
      // Projecting frontage and setbacks need not continue to the unseen rear.
      // Transition the inferred top planes into a common roof over the back.
      C[1]=front?rearAt(r):top;
      D[1]=front?rearAt(l):top;
      const rearL=Math.max(b.l,left-Math.min(2.4,(left-b.l)*.45));
      const rearR=Math.max(b.r,right-Math.min(2.4,(right-b.r)*.45));
      const rise=front?(relief.pitchRise||0):0;
      const E=[l,top+Math.min(rise,(left-rearL)*.7),rearL],F=[r,top+Math.min(rise,(right-rearR)*.7),rearR];
      face(A,B,F,E,front&&s.roof?s.roof.color:cap);
      face(E,F,C,D,front&&relief.pitchRise?s.roof?.color??cap:cap);
      face([l,0,f.l],[r,0,f.r],[r,0,b.r],[l,0,b.l],side);
      face(C,D,[l,0,b.l],[r,0,b.r],side);
      if(!front)face(A,B,[r,0,f.r],[l,0,f.l],side);
      // Close returns down to the shared roof and expose side faces at true
      // contour boundaries. Keep the centre of openings free of interior partitions.
      for(const [x,p,q,dir] of [[l,A,D,-1],[r,B,C,1]]){
        const probe=x+.00002*dir;
        const other=strips.find(t=>probe>=t.x&&probe<t.x+t.w);
        const adjacent=front&&other?other.roof?.top??shellHeight:0;
        if(top>adjacent){
          const z=front&&other?Math.min(p[2],other.projection):p[2];
          const hinge=x===l?E:F;
          face([x,top,z],hinge,[x,adjacent,hinge[2]],[x,adjacent,z],side);
          face(hinge,q,[x,adjacent===0?0:q[1],q[2]],[x,adjacent,hinge[2]],side);
        }
      }
    }
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute("position",new T.Float32BufferAttribute(pos,3));
  geo.setAttribute("color",new T.Float32BufferAttribute(colors,3));
  geo.computeVertexNormals();
  return geo;
}


// Follow the facade in plan. A terrace interrupts a long window surround,
// but the shallow eave continues above it and turns into the recess.
function roofCover(relief,face){
  const bands=[];
  for(const s of [...relief.strips].sort((a,b)=>a.x-b.x)){
    const cover=s.roof?.cover;
    if(!cover)continue;
    const finish=relief.finishes?.[cover.finish];
    const c=finish?{...cover,color:finish.color,outset:cover.drop*finish.runPerDrop,spacing:finish.spacing}:cover;
    const {top,lip}=s.roof,z=s.projection+lip+.04,last=bands.at(-1);
    // Bridge minor pier offsets on a common eave, preserving stepped heights.
    if(last&&Math.abs(last.r-s.x)<.001&&last.top===top&&Math.abs(z-last.z)<.4&&
       Math.abs(last.drop-c.drop)<.1&&last.finish===c.finish&&Math.abs(last.outset-c.outset)<.03){
      last.z=Math.max(last.z,z);last.r=s.x+s.w;
      last.back=Math.min(last.back,s.projection-.06);
      if(c.wrap)last.wrap=c.wrap;
    }else{
      bands.push({...c,l:s.x,r:s.x+s.w,z,top,back:s.projection-.06});
    }
  }
  // A short terminal pier can extend past the last sampled roof panel.
  // Fold at the outside corner so the wall cannot cut through the sheet.
  for(const band of bands){
    if(!band.wrap)continue;
    const side=band.wrap.side;
    const edge=side<0?"l":"r";
    const bound=side<0?Math.min(...relief.strips.map(s=>s.x)):
      Math.max(...relief.strips.map(s=>s.x+s.w));
    const gap=side*(bound-band[edge]);
    if(gap>0&&gap<Math.min(.8,.65*band.wrap.flare)&&
       (side<0?band===bands[0]:band===bands.at(-1))){
      band[edge]=bound;
      band.wrap={...band.wrap,flare:Math.max(.5*band.wrap.flare,band.wrap.flare-gap*.72)};
    }
  }
  const dark="#454a50",trim="#a69f91";
  // A pair of cross sections defines a folded sheet. Interpolate the top
  // and hem separately so the seams follow a sloped or stepped side return.
  function sheet(a,b,color,spacing=.205,dx=0,dz=1){
    const len=Math.hypot(b[0][0]-a[0][0],b[0][2]-a[0][2]);
    const point=(u,t,h=0)=>a[0].map((v,i)=>
      ((1-u)*v+u*b[0][i])*(1-t)+((1-u)*a[1][i]+u*b[1][i])*t+h*[dx,0,dz][i]);
    face(a[0],b[0],b[1],a[1],color);
    face(a[1],b[1],b[2],a[2],trim);
    face(a[3],b[3],b[0],a[0],color);
    face(point(0,.955,.018),point(1,.955,.018),point(1,1,.018),point(0,1,.018),dark);
    const pitch=clamp(spacing,.08,.8);
    const start=dx ? .06 : Math.ceil((a[0][0]-.06)/pitch)*pitch+.06-a[0][0];
    for(let d=start;d+.023<len;d+=pitch){
      const u=d/len,v=(d+.023)/len;
      face(point(u,0,.028),point(v,0,.028),point(v,1,.028),point(u,1,.028),dark);
      face(point(u,0),point(u,0,.028),point(u,1,.028),point(u,1),color);
    }
  }
  const section=(b,x)=>{
    const y=b.top-b.drop-.8*b.outset;
    return [[x,b.top,b.z],[x,y,b.z+b.outset],[x,y,b.back],[x,b.top,b.back]];
  };
  const end=(b,x)=>face(...section(b,x),dark);
  function wrapEnd(b,side){
    const x=side<0?b.l:b.r;
    const turn=b.wrap;
    if(!turn||turn.side!==side){end(b,x);return;}
    // Behind the open terrace the raked side drops to a second, lower hem.
    // The projected silhouette supports its flare. Return length is a prior.
    const bottom=b.top-turn.drop;
    const rim=x+side*turn.flare*.82,back=x-side*.14;
    const cross=z=>[[x,b.top,z],[rim,bottom,z],[back,bottom,z],[back,b.top,z]];
    const start=b.z-.16,far=start-turn.length;
    const a=section(b,x),c=cross(start),d=cross(far);
    sheet(c,d,b.color,b.spacing,side,0);
    // Miter the return into the front hem, keeping the terrace aperture free.
    const knee=[x,b.top-b.drop-.8*b.outset,start];
    face(a[0],c[0],knee,a[1],b.color);
    face(knee,c[0],c[1],knee,b.color);
    // The triangular closure also faces the street. Continue the metal
    // seams down that rake instead of exposing a flat soffit.
    const tip=[rim,bottom,start+.028],heel=[back,bottom,start+.028];
    const peak=[x,knee[1],start+.028];
    face(peak,tip,heel,[back,knee[1],start+.028],b.color);
    for(let i=.06;i<turn.flare*.82;i+=clamp(b.spacing??.205,.08,.8)){
      const u=x+side*i,hi=knee[1]-(knee[1]-bottom)*i/(turn.flare*.82);
      face([u,hi,start+.045],[u+.023,hi,start+.045],
           [u+.023,bottom,start+.045],[u,bottom,start+.045],dark);
    }
    face(...d,dark);
    face([back,bottom,start],[back,bottom,far],[back,b.top,far],[back,b.top,start],dark);
  }
  function returnEnd(b,x,dir){
    const q=section(b,x);
    const panel=(relief.skins||[]).find(s=>Math.abs((dir>0?s.x+s.w:s.x)-x)<1.2);
    if(!panel)return q;
    const slope=relief.finishes?.[panel.finish]?.runPerDrop??.17;
    const low=b.top-panel.drop*(1+.8*slope),out=b.z+panel.drop*slope;
    const edge=dir>0?panel.x+panel.w:panel.x;
    const width=Math.abs(edge-x);
    if(width>.01&&dir*(x-edge)>0){
      const cross=u=>[[u,q[1][1],q[1][2]],[u,low,out],[u,low,b.back],[u,q[1][1],b.back]];
      sheet(cross(edge),cross(x),b.color,b.spacing);
    }
    return [q[0],[x+dir*.22,low,out],[x,low,b.back],q[3]];
  }
  for(const [i,b] of bands.entries()){
    let spans=[[b.l,b.r]];
    for(const s of relief.skins||[]){
      spans=spans.flatMap(([l,r])=>[[l,Math.min(r,s.x)],[Math.max(l,s.x+s.w),r]])
        .filter(([l,r])=>r-l>.0001);
    }
    for(const [l,r] of spans){
      sheet(section(b,l),section(b,r),b.color,b.spacing);
      if(l>b.l+.001)end(b,l);
      if(r<b.r-.001)end(b,r);
    }
    const prev=bands[i-1],next=bands[i+1];
    if(!prev||Math.abs(prev.r-b.l)>.001)wrapEnd(b,-1);
    if(!next||Math.abs(next.l-b.r)>.001){wrapEnd(b,1);continue;}
    const dir=b.z>next.z?1:-1;
    // Keep the side sheet just outside the supporting wall.
    const x=b.r+dir*.018;
    const step=Math.abs(next.z-b.z)>.65;
    const a=step&&dir>0?returnEnd(b,x,dir):section(b,x);
    const c=step&&dir<0?returnEnd(next,x,dir):section(next,x);
    sheet(a,c,b.color,b.spacing,dir,0);
    // Close the wedge between the soffit and the lower of two wall tops.
    const bottom=Math.min(a[2][1],c[2][1],b.top,next.top)-.03;
    face(a[2],c[2],[x,bottom,c[2][2]],[x,bottom,a[2][2]],"#888987");
    for(const [band,p] of [[b,a],[next,c]]){
      const q=section(band,b.r);
      for(let j=0;j<3;j++)face(q[j],p[j],p[j+1],q[j+1],band.color);
    }
  }
  return bands;
}

// Bent roof cladding with physical cutouts. A punched light has a vertical
// back, two cheeks, head and sill. Ribs stop at its perimeter.
function roofSkins(relief,face,bands){
  for(const s of relief.skins||[]){
    const {x,w,drop,start,end}=s;
    const finish=relief.finishes?.[s.finish];
    const slope=finish?drop*finish.runPerDrop:s.slope,color=finish?.color??s.color;
    const spacing=clamp(finish?.spacing??.205,.08,.8);
    const band=bands.find(b=>b.l<=x+.001&&b.r>=x+w-.001);
    const sections=relief.strips.filter(q=>q.roof&&q.x<x+w&&q.x+q.w>x);
    if(!sections.length)continue;
    const top=Math.max(...sections.map(q=>q.roof.top));
    const z=band?.z??Math.max(...sections.map(q=>q.projection+q.roof.lip))+.04;
    const base=Math.min(...sections.map(q=>q.projection))-.06;
    face([x,top,base],[x+w,top,base],[x+w,top,z],[x,top,z],color);
    const extent=drop+.8*slope,run=(d)=>z+slope*d/extent;
    const surface=(l,r,a,b,d,tone)=>{
      if(r<=l||b<=a)return;
      face([l,top-a,run(a)+d],[r,top-a,run(a)+d],
           [r,top-b,run(b)+d],[l,top-b,run(b)+d],tone);
    };
    const dark="#454a50",trim="#9e9d91";
    const count=Math.max(1,Math.min(20,Math.round(s.count))),pitch=w/count;
    const a=start*extent/drop,b=end*extent/drop;
    for(let i=0;i<count;i++){
      const left=x+i*pitch,right=left+pitch;
      const jamb=Math.max(.10,pitch*.105),l=left+jamb,r=right-jamb;
      surface(left,right,0,a,0,color);surface(left,right,b,extent,0,color);
      surface(left,l,a,b,0,color);surface(r,right,a,b,0,color);
      const back=z-.055;
      for(const u of [l,r]){
        face([u,top-a,run(a)],[u,top-b,run(b)],[u,top-b,back],[u,top-a,back],dark);
      }
      for(const y of [a,b]){
        face([l,top-y,run(y)],[r,top-y,run(y)],[r,top-y,back],[l,top-y,back],y===a?dark:trim);
      }
      const pane=(u,v,c,d,tone,offset)=>face([u,top-c,back+offset],[v,top-c,back+offset],
                                           [v,top-d,back+offset],[u,top-d,back+offset],tone);
      pane(l,r,a,b,trim,0);
      pane(l+.05,r-.05,a+.06,b-.06,"#56677b",.025);
      pane(l+.04,r-.04,a+.08,a+.19,"#bbb7a9",.04);
      surface(l-.03,r+.03,a-.04,a,.02,dark);
    }
    for(let u=Math.ceil((x-.06)/spacing)*spacing+.06;u<x+w-.015;u+=spacing){
      const offset=(u-x)%pitch;
      const gap=Math.min(offset,pitch-offset)<Math.max(.10,pitch*.105);
      for(const [t,h] of gap?[[0,extent]]:[[0,a],[b,extent]]){
        surface(u,u+.023,t,h,.028,dark);
        face([u,top-t,run(t)],[u,top-t,run(t)+.028],[u,top-h,run(h)+.028],[u,top-h,run(h)],color);
      }
    }
    const join=band?Math.min(extent,band.drop+.8*band.outset):0;
    for(const v of [x,x+w]){
      face([v,top-join,run(join)],[v,top-extent,run(extent)],[v,top-extent,base],[v,top-join,base],color);
      // Fold the same cladding around the exposed end of the deeper skirt.
      const offset=v+(v===x?-.014:.014);
      for(let d=spacing;d<run(join)-base;d+=spacing){
        const a=run(join)-d,b=run(extent)-d;
        face([offset,top-join,a],[offset,top-join,a+.023],
             [offset,top-extent,b+.023],[offset,top-extent,b],dark);
      }
    }
    face([x,top-extent,run(extent)],[x+w,top-extent,run(extent)],
         [x+w,top-extent,base],[x,top-extent,base],trim);
    surface(x,x+w,extent-.065,extent,.025,dark);
  }
}
