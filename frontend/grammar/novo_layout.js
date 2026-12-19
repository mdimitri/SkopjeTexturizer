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

// Repartition complete rows. Keep pane, sash, sill, hood and reveal together.
// Never repeat the entire building or duplicate end walls or entrances.
export function reflow(boxes,sx,sz){
  if(Math.abs(sx-1)<1e-6 && Math.abs(sz-1)<1e-6)return boxes;
  const scales=[sx,1,sz], rows=new Map(), buckets=new Map(), bars=new Map();
  const taken=new Set(), output=[], decks=new Map();
  for(const slab of boxes)if(["deck","balcony","slab"].includes(slab[7]) && slab[4]<.5){
    const a=axisOf(slab);
    if(a<0)continue;
    const width=slab[dimension(slab,a)];
    if(width<1.6 || width>8)continue;
    for(let i=Math.floor(slab[a]-width/2);i<=Math.floor(slab[a]+width/2);i++)
      add(decks,[a,slab[8],i].join("/"),slab);
  }
  for(const row of boxes){
    const tag=row[7];
    if(tag==="picket"){
      add(bars,[row[8],row[1],row[4],row[6]].join("/"),{row});
      continue;
    }
    if(!glass.has(tag))continue;
    const axis=axisOf(row);
    if(axis<0 || Math.abs(scales[axis]-1)<1e-6)continue;
    const width=row[dimension(row,axis)];
    if(width<.28 || width>5)continue;
    const slab=decks.get([axis,row[8],Math.floor(row[axis])].join("/"))?.find(r=>
      row[1]>r[1] && row[1]-r[1]<2.6 &&
      Math.abs(r[2-axis]-row[2-axis])<r[dimension(r,2-axis)]/2+.24 &&
      Math.abs(r[axis]-row[axis])+width/2<r[dimension(r,axis)]/2+.09);
    const unit={row,width,axis,slab,parts:[row]};
    const key=[axis,row[8],Math.round(row[2-axis]*12),Math.round(row[1]*10),Math.round(row[4]*10)].join("/");
    add(rows,slab?key+"/"+slab[axis]:key,unit);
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
    runs(group,axis,5.1,band=>{
      const first=band[0],last=band.at(-1),n=band.length;
      const span=last.row[axis]-first.row[axis];
      const pitch=n>1?span/(n-1):first.width+.24;
      // Preserve margins at piers. Small isolated lights stay single.
      const edge=Math.min(pitch/2,Math.max(first.width,last.width)/2+.24);
      const slab=first.slab;
      const length=(span+2*edge)*scale;
      const count=slab ? n*Math.max(1,Math.round(scale)) : Math.max(1,Math.round(n*scale));
      const lo=first.row[axis]-edge;
      for(let j=0;j<count;j++){
        const unit=band[slab?j%n:Math.min(n-1,Math.floor((j+.5)*n/count))];
        const repeats=count/n;
        const centre=slab
          ? slab[axis]+((Math.floor(j/n)+.5)/repeats-.5)*slab[dimension(slab,axis)]
            +(unit.row[axis]-slab[axis])/repeats
          : n===count ? unit.row[axis] : lo+(j+.5)*length/count/scale;
        const fit=slab || n===count ? Math.min(1,scale/repeats) : Math.min(1,Math.max(.05,length/count-.15)/unit.width);
        for(const part of unit.parts){
          const copy=part.slice(),dim=dimension(part,axis);
          copy[axis]=centre+(part[axis]-unit.row[axis])*fit/scale;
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
        const n=Math.max(2,Math.round((band.length-1)*scales[axis])+1);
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
  for(const row of boxes)if(!taken.has(row))output.push(row);
  return output;
}
