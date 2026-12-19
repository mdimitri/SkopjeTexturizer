// The highest roof plane can change inside an interval, even if neither
// triangle ends there. Split exactly at those crossings before closing it.
export function roofSection(lines,span){
  const events=new Set([0,span]);
  const sorted=lines.slice().sort((a,b)=>a.lo-b.lo);
  for(let i=0;i<sorted.length;i++){
    const a=sorted[i];
    events.add(Math.max(0,a.lo));events.add(Math.min(span,a.hi));
    for(let j=i+1;j<sorted.length && sorted[j].lo<a.hi;j++){
      const b=sorted[j],l=Math.max(0,b.lo),r=Math.min(span,a.hi,b.hi);
      if(r<=l)continue;
      const p=a.y(l)-b.y(l),q=a.y(r)-b.y(r);
      if(p*q<0)events.add(l+(r-l)*p/(p-q));
    }
  }
  const knots=[...events].sort((a,b)=>a-b);
  const runs=[];
  let active=[],cursor=0;
  for(let i=1;i<knots.length;i++){
    const l=knots[i-1],r=knots[i],mid=(l+r)/2;
    if(l<0||r>span||r-l<1e-6)continue;
    while(cursor<sorted.length && sorted[cursor].lo<=mid)active.push(sorted[cursor++]);
    active=active.filter(line=>line.hi>=mid);
    if(!active.length)continue;
    const top=active.reduce((a,b)=>a.y(mid)>=b.y(mid)?a:b);
    const prev=runs.at(-1);
    if(prev?.top===top && prev.r===l)prev.r=r;
    else runs.push({l,r,top});
  }
  return runs;
}
