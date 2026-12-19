// Work in the survey's local coordinates. The final plot matrix supplies the
// metric conversion, so compensate rigid parts here, before baking the mesh.
const glass = new Set(["pane","window","side window","end window","end glazing","stair glazing"]);
const joinery = new Set(["mullion","frame","sill","lintel","reveal","drip","shutter","blind"]);
const axisOf = r => {
  const angle=r[10]||0, angleIndex=Math.round(angle/(Math.PI/2));
  if(Math.abs(angle-angleIndex*Math.PI/2)>.045)return -1;
  return ((r[3]>=r[5]) !== !!(angleIndex&1)) ? 0 : 2;
};
function dimension(row,axis){
  return (Math.round((row[10]||0)/(Math.PI/2))&1) ? 5-axis : 3+axis;
}
function add(groups,key,value){
  let group=groups.get(key);
  if(!group)groups.set(key,group=[]);
  group.push(value);
}
function runs(items,axis,gap,visit){
  items.sort((a,b)=>a.row[axis]-b.row[axis]);
  let start=0;
  for(let i=1;i<=items.length;i++){
    if(i===items.length || items[i].row[axis]-items[i-1].row[axis]>gap)
      {visit(items.slice(start,i));start=i;}
  }
}

// Attach the chosen hardware to the actual post-layout panes. Never
// project a second, independent window grid onto the parent building.
export function dress(boxes,edit,rules){
  if(!edit || !(edit.trim || edit.metal || edit.hardware))return boxes;
  const hex=rgb=>"#"+rgb.map(v=>Math.round(v).toString(16).padStart(2,"0")).join("");
  const out=[],trim=hex(edit.trim||rules.frame||[220,219,206]);
  for(const row of boxes){
    const tag=row[7];
    if(edit.metal && tag==="roofMesh"){
      const copy=row.slice();
      copy[11]={...row[11],colors:row[11].colors.map(()=>hex(edit.metal))};
      out.push(copy);
    }else if((edit.trim && joinery.has(tag)) || (edit.metal && rules.roofParts.includes(tag))){
      const copy=row.slice();
      copy[6]=edit.trim && joinery.has(tag)?trim:hex(edit.metal);
      out.push(copy);
    }else out.push(row);
    if(!edit.hardware || !glass.has(tag) || row[9])continue;
    const dim=row[3]>row[5]?3:5,w=row[dim],h=row[4],angle=row[10]||0;
    if(Math.min(w,h)<.45)continue;
    function fit(x,y,width,height){
      const copy=row.slice();
      copy[0]+=x*(dim===3?Math.cos(angle):Math.sin(angle));
      copy[2]+=x*(dim===3?-Math.sin(angle):Math.cos(angle));
      copy[1]+=y;
      copy[dim]=width;copy[8-dim]+=.036;copy[4]=height;
      copy[6]=trim;copy[7]="hardware";
      out.push(copy);
    }
    fit(0,h*.22,w,.035);
    fit(0,-h*.46,w,.035);
    if(edit.hardware>=2){fit(0,0,.036,h);fit(-.06,-.07,.04,.15);}
    if(edit.hardware>=3){fit(-w*.46,0,.026,h);fit(0,h*.46,w,.05);}
    if(edit.hardware>=4){fit(w*.46,0,.026,h);fit(.13*w,-.05,.08,.04);}
  }
  return out;
}

// Repartition complete rows. Keep pane, sash, sill, hood and reveal together.
// Never repeat the entire building or duplicate end walls or entrances.
export function reflow(boxes,sx,sz,rules){
  if(Math.abs(sx-1)<1e-6 && Math.abs(sz-1)<1e-6)return boxes;
  // Protect landmarks and service hardware from the plot's affine transform.
  if(rules?.segments?.special==="dome"){
    boxes=boxes.map(row=>{
      const copy=row.slice();
      if(["drum","cross"].includes(row[7])){
        copy[3]/=sx;copy[5]/=sz;
      }else if(row[7]==="roofMesh"){
        const xyz=row[11].xyz.slice();
        for(let i=0;i<xyz.length;i+=9)if(Math.min(xyz[i+1],xyz[i+4],xyz[i+7])>7){
          for(let j=i;j<i+9;j+=3){xyz[j]/=sx;xyz[j+2]/=sz;}
        }
        copy[11]={...row[11],xyz};
      }
      return copy;
    });
  }
  if(rules?.segments?.special==="canopy"){
    const columns=boxes.filter(r=>r[7]==="column");
    boxes=boxes.map(row=>{
      if(!columns.length || !["foot","pump","column","display","light"].includes(row[7]))return row;
      const dist=r=>Math.hypot(row[0]-r[0],row[2]-r[2]);
      const host=columns.reduce((a,b)=>dist(a)<dist(b)?a:b);
      const copy=row.slice();
      for(const a of [0,2]){
        const scale=a===0?sx:sz;
        copy[dimension(row,a)]/=scale;
        if(row[7]!=="light")copy[a]=host[a]+(row[a]-host[a])/scale;
      }
      return copy;
    });
  }
  const scales=[sx,1,sz], rows=new Map(), buckets=new Map(), bars=new Map();
  const taken=new Set(), output=[], decks=new Map(), stacks=new Map(), slots=new Map();
  // Determine the back bearing of each slab on the parent wall. Keep its
  // projection in metres when the rooms behind it grow or shrink.
  const bearings=new Map(),solids=boxes.filter(r=>["wall","structure","wing","corner mass","upper mass"].includes(r[7]) && r[4]>2 && r[3]>.3 && r[5]>.3);
  // A narrower existing light court may not involve a footprint edit at all.
  // Check in local metres before copying any window or balcony hardware.
  function blocked(part,a,limit,offset=0){
    const d=2-a,scale=scales[d];
    if(!limit || scale>=.9999)return false;
    let nearest=Infinity,outward=0,base=0;
    const spans=wall=>Math.abs(wall[a]-part[a])<wall[dimension(wall,a)]/2 &&
      Math.abs(wall[1]-part[1])<wall[4]/2;
    for(const wall of solids){
      if(!spans(wall))continue;
      const sign=Math.sign(part[d]-wall[d]),edge=wall[d]+sign*wall[dimension(wall,d)]/2;
      const distance=Math.abs((part[d]-edge)*sign-offset);
      if(distance<nearest){nearest=distance;outward=sign;base=edge;}
    }
    if(nearest>.42 || !outward)return false;
    return solids.some(wall=>{
      if(!spans(wall))return false;
      const gap=(wall[d]-base)*outward-wall[dimension(wall,d)]/2;
      return gap>.35 && gap*scale<limit;
    });
  }
  for(const slab of boxes)if(["deck","balcony","slab"].includes(slab[7]) && slab[4]<.5){
    const a=axisOf(slab);
    if(a<0)continue;
    const width=slab[dimension(slab,a)];
    if(width<1.6 || width>8)continue;
    const d=2-a,depth=slab[dimension(slab,d)];
    let distance=Infinity,anchor;
    for(const wall of solids){
      if(Math.abs(wall[a]-slab[a])>wall[dimension(wall,a)]/2+.1 || Math.abs(wall[1]-slab[1])>wall[4]/2+.45)continue;
      const sign=Math.sign(slab[d]-wall[d]),edge=wall[d]+sign*wall[dimension(wall,d)]/2;
      const delta=Math.abs(slab[d]-sign*depth/2-edge);
      if(delta<distance){anchor=edge;distance=delta;}
    }
    if(distance>.72)anchor=slab[d]-Math.sign(slab[d]-(rules?.centre?.[d/2]||0))*depth/2;
    const target=Math.min(rules?.segments?.maxProjection??2.6,Math.max(depth*.84,Math.min(depth*1.1,depth*scales[d])));
    bearings.set(slab,{anchor,multiplier:target/depth/scales[d]});
    const key=[a,slab[8],slab[1],Math.round(slab[2-a]*10),Math.round(width*5)].join("/");
    add(stacks,key,{row:slab,axis:a,width});
    for(let i=Math.floor(slab[a]-width/2);i<=Math.floor(slab[a]+width/2);i++)
      add(decks,[a,slab[8],i].join("/"),slab);
  }
  // Lay out adjacent loggias as one run. Each slot carries the complete
  // assembly, including its side returns, supports and openings.
  for(const group of stacks.values()){
    const {axis,width}=group[0],scale=scales[axis];
    const bay=rules?.balcony?.nominalWidth||width;
    runs(group,axis,width+Math.min(.55,bay*.15),band=>{
      const n=band.length, count=Math.max(1,Math.round(n*scale));
      const first=band[0].row[axis], span=band.at(-1).row[axis]-first+width;
      for(const {row} of band)slots.set(row,[]);
      for(let j=0;j<count;j++){
        const slab=band[Math.floor((j+.5)*n/count)].row;
        slots.get(slab).push({centre:n===count?slab[axis]:first-width/2+(j+.5)*span/count,ratio:n/count});
      }
    });
  }
  for(const slab of slots.keys()){
    const a=axisOf(slab);
    if(blocked(slab,a,rules?.segments?.terraceClearance,slab[dimension(slab,2-a)]/2))slots.set(slab,[]);
  }
  const fittings=new Set(["picket","rail","return","corbel","planter","planter return","side rail","lip","balcony soffit","soffit rebate","edge flashing","inner rail","enclosure","plant","buttress","support","panel seam","infill","AC","awning","bracket","panel joint","buttress cap","vent","fascia","spandrel"]);
  for(const row of boxes){
    if(!slots.has(row) && !fittings.has(row[7]))continue;
    let host=slots.has(row)?row:null, best=Infinity;
    if(!host)for(const a of [0,2]){
      for(const slab of decks.get([a,row[8],Math.floor(row[a])].join("/"))||[]){
        const y=row[1]-slab[1],u=Math.abs(row[a]-slab[a]),v=Math.abs(row[2-a]-slab[2-a]);
        if(y<-.62 || y>(row[7]==="balcony soffit"?4.8:2.65) || v>slab[dimension(slab,2-a)]/2+.24 ||
          u+row[dimension(row,a)]/2>slab[dimension(slab,a)]/2+.16)continue;
        const cost=u+v+Math.abs(y-(row[7]==="balcony soffit"?3:.65));
        if(cost<best){host=slab;best=cost;}
      }
    }
    if(!host)continue;
    const a=axisOf(host),dim=dimension(row,a);
    taken.add(row);
    for(const {centre,ratio} of slots.get(host)){
      const copy=row.slice();
      copy[a]=centre+(row[a]-host[a])*ratio;
      copy[dim]*=row[dim]<.2?1/scales[a]:ratio;
      const d=2-a,normal=dimension(row,d),{anchor,multiplier}=bearings.get(host);
      copy[d]=anchor+(row[d]-anchor)*multiplier;
      copy[normal]*=row[normal]<.2?1/scales[d]:multiplier;
      if(row[7]==="picket"){
        copy[dim]=row[dim];
        copy[dimension(row,2-a)]=row[dimension(row,2-a)];
        add(bars,[copy[8],copy[1],copy[4],copy[6],centre].join("/"),{row:copy,attached:true});
      }
      else output.push(copy);
    }
  }
  for(const row of boxes){
    if(taken.has(row))continue;
    const tag=row[7];
    if(tag==="picket"){
      add(bars,[row[8],row[1],row[4],row[6]].join("/"),{row});
      continue;
    }
    if(!glass.has(tag))continue;
    const axis=axisOf(row);
    if(axis<0)continue;
    const width=row[dimension(row,axis)];
    if(width<.28 || width>5)continue;
    const slab=decks.get([axis,row[8],Math.floor(row[axis])].join("/"))?.find(r=>
      row[1]>r[1] && row[1]-r[1]<2.6 &&
      Math.abs(r[2-axis]-row[2-axis])<r[dimension(r,2-axis)]/2+.24 &&
      Math.abs(r[axis]-row[axis])+width/2<r[dimension(r,axis)]/2+.09);
    const blank=!slab && blocked(row,axis,rules?.segments?.windowClearance);
    if(!slab && !blank && Math.abs(scales[axis]-1)<1e-6)continue;
    const unit={row,width,axis,slab,parts:[row]};
    const key=[axis,row[8],Math.round(row[2-axis]*12),Math.round(row[1]*10),Math.round(row[4]*10)].join("/");
    // Keep a blanked bay in the matching buckets so its joinery is consumed too.
    if(!blank)add(rows,slab?key+"/"+slab[axis]:key,unit);
    for(let i=Math.floor(row[axis]-width/2-.16);i<=Math.floor(row[axis]+width/2+.16);i++)
      add(buckets,[axis,row[8],i].join("/"),unit);
    taken.add(row);
  }
  for(const part of boxes){
    if(!joinery.has(part[7]))continue;
    let best,score=Infinity;
    for(const axis of [0,2]){
      const matches=buckets.get([axis,part[8],Math.floor(part[axis])].join("/"));
      if(!matches)continue;
      for(const unit of matches){
        const {row,width}=unit;
        const u=Math.abs(part[axis]-row[axis]),v=Math.abs(part[1]-row[1]),d=Math.abs(part[2-axis]-row[2-axis]);
        if(d>.32 || u>width/2+.14 || v>row[4]/2+.19 ||
           part[dimension(part,axis)]>width+.44 || part[4]>row[4]+.36)continue;
        const cost=u/width+v/row[4]+d*3;
        if(cost<score){score=cost;best=unit;}
      }
    }
    if(best){best.parts.push(part);taken.add(part);}
  }
  for(const group of rows.values()){
    const axis=group[0].axis, scale=scales[axis];
    const rhythm=axis===0?rules?.width:rules?.depth;
    runs(group,axis,rhythm?.maxGap??5.1,band=>{
      const first=band[0],last=band.at(-1),n=band.length;
      const span=last.row[axis]-first.row[axis];
      const pitch=n>1?span/(n-1):Math.min(rhythm?.pitch||Infinity,first.width+.24);
      // Preserve margins at piers. Small isolated lights stay single.
      const edge=Math.min(pitch/2,Math.max(first.width,last.width)/2+.24);
      const slab=first.slab;
      const length=(span+2*edge)*scale;
      const count=slab ? n*slots.get(slab).length : Math.max(1,Math.round(n*scale));
      const lo=first.row[axis]-edge;
      for(let j=0;j<count;j++){
        const unit=band[slab?j%n:Math.min(n-1,Math.floor((j+.5)*n/count))];
        const slot=slab && slots.get(slab)[Math.floor(j/n)];
        const repeats=slot?1/slot.ratio:count/n;
        const centre=slab
          ? slot.centre+(unit.row[axis]-slab[axis])*slot.ratio
          : n===count ? unit.row[axis] : lo+(j+.5)*length/count/scale;
        const fit=slab || n===count ? Math.min(1,scale/repeats) : Math.min(1,Math.max(.05,length/count-.15)/unit.width);
        for(const part of unit.parts){
          const copy=part.slice(),dim=dimension(part,axis);
          copy[axis]=centre+(part[axis]-unit.row[axis])*fit/scale;
          if(slab){
            const d=2-axis,{anchor,multiplier}=bearings.get(slab);
            // Enclosed balcony glazing belongs on the outer edge. The door
            // stays fixed against the bearing at the rear of the same slab.
            const inset=unit.row[d]-anchor;
            copy[d]=anchor+inset*multiplier+(part[d]-unit.row[d])/scales[d];
            copy[dimension(part,d)]/=scales[d];
          }
          copy[dim]*=(part[dim]<.12?Math.min(1,fit*2):fit)/scale;
          output.push(copy);
        }
      }
    });
  }
  // The number of upright bars follows rail length, while each bar keeps
  // its cross section. Split at real gaps and changes of direction.
  for(const group of bars.values()){
    for(const axis of [0,2]){
      const byPlane=new Map();
      for(const item of group)if(!taken.has(item.row))add(byPlane,Math.round(item.row[2-axis]*1000),item);
      for(const line of byPlane.values())runs(line,axis,.85,band=>{
        if(band.length<3)return;
        const start=band[0].row,end=band.at(-1).row,span=end[axis]-start[axis];
        if(span<.1)return;
        const interval=span/(band.length-1);
        const pitch=rules?.balcony?.barPitch;
        const step=pitch && Math.abs(pitch-interval)<.045 ? pitch : interval;
        const n=Math.max(2,Math.round(span*scales[axis]/step)+1);
        for(const item of band)taken.add(item.row);
        for(let i=0;i<n;i++){
          const copy=start.slice();
          copy[axis]+=span*i/(n-1);
          for(const a of [0,2])copy[dimension(copy,a)]/=scales[a];
          output.push(copy);
        }
      });
    }
  }
  for(const group of bars.values())for(const {row,attached} of group)
    if(attached && !taken.has(row))output.push(row);
  for(const row of boxes)if(!taken.has(row))output.push(row);
  return output;
}
