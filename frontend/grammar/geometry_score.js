// All references below are frozen in camera coordinates before the first
// candidate. The GPU supplies visible depth and part IDs in a single pass.
const clamp=x=>Math.min(1,Math.max(0,x));
const median=a=>a.sort((x,y)=>x-y)[a.length>>1];
const mean=a=>a.reduce((x,y)=>x+y,0)/a.length;

export async function geometryScore({wall,w,h,source,inside,photo,read,samples,coords}){
  const ev=wall.evidence,N=w*h;
  const windows=new Uint8Array(N),guards=new Uint8Array(N);
  let glassCount=0,railCount=0;
  if(ev?.regions){
    const labels=new Image();
    labels.src="data:image/png;base64,"+ev.regions;
    await labels.decode();
    const W=labels.naturalWidth,H=labels.naturalHeight,labelsRGB=read(labels,W,H);
    for(let i=0;i<samples.length;i++){
      const [x,y]=coords[i],p=samples[i]>>2;
      const a=Math.round((W-1)*x/wall.width),b=Math.round((H-1)*(1-y/wall.height));
      const k=labelsRGB[(b*W+a)*4];
      if(k===3||k===4||k===12){windows[p]=1;glassCount++;}
      if(k===7){guards[p]=1;railCount++;}
    }
  }
  // Score coherent horizontal edges, including sloping lines in perspective.
  // Single high-contrast pixels (trees, signs, window corners) are unreliable.
  const row=new Float32Array(N),ledge=new Float32Array(N);
  const Y=j=>.25*photo[j*4]+.6*photo[j*4+1]+.15*photo[j*4+2];
  for(const i of samples){
    const j=i>>2;
    if(inside[j-w]&&inside[j+w])row[j]=clamp((Math.abs(Y(j-w)-Y(j+w))-9)/45);
  }
  let edgeMass=0;
  for(const i of samples){
    const j=i>>2;
    if(j%w<3||j%w>=w-3||j<3*w||j>=N-3*w)continue;
    let best=0;
    for(const slope of [-1,0,1]){
      const delta=2+slope*w;
      best=Math.max(best,(row[j-delta]+row[j-1]+2*row[j]+row[j+1]+row[j+delta])/6);
    }
    ledge[j]=clamp((best-.22)*1.5);
    edgeMass+=ledge[j];
  }
  const visibleGlass=new Uint8Array(N),visibleRail=new Uint8Array(N);
  const hasGlass=glassCount>=Math.max(14,.012*samples.length);
  const hasRails=railCount>=Math.max(14,.003*samples.length);
  const railConfidence=hasRails?clamp(railCount/Math.max(90,.035*samples.length)):0;
  const near=(a,j)=>Math.max(a[j],.82*(a[j-w]||0),.82*(a[j+w]||0),
                            .82*(a[j-1]||0),.82*(a[j+1]||0));
  function openings(buffer,penalty){
    let g=0,gHit=0,gFound=0,r=0,rHit=0,rFound=0,lines=0,hits=0;
    for(const i of samples){
      const k=buffer[i+3]>127?buffer[i+2]:0;
      visibleRail[i>>2]=+(k>166);
      visibleGlass[i>>2]=+(k>52&&k<=166);
    }
    for(const i of samples){
      const j=i>>2;
      if(hasGlass){
        if(windows[j]){
          const match=near(visibleGlass,j);
          gFound+=match;
          penalty[j]+=.36*(1-match);
        }
        if(visibleGlass[j]){
          g++;gHit+=near(windows,j);
        }
      }
      if(hasRails&&guards[j]){
        const match=near(visibleRail,j);
        rFound+=match;
        penalty[j]+=.9*(1-match);
      }
      if(!visibleRail[j])continue;
      r++;
      if(hasRails)rHit+=near(guards,j);
      if(!inside[j-w]||!inside[j+w]||(visibleRail[j-w]&&visibleRail[j+w]))continue;
      const support=near(ledge,j);
      hits+=support;lines++;
      penalty[j]+=.35*(1-support);
    }
    // Soft F1 measures both missing and spurious parts. An absent class in
    // the segmentation is unknown. Sparse rail labels constrain recall more
    // than precision. Edge support needs to beat the local clutter baseline.
    const openingError=hasGlass?100*(1-(gHit+gFound)/(g+glassCount)):null;
    const labelFit=hasRails ? .55*rFound/railCount+.45*(rFound+rHit)/(r+railCount) : 0;
    const base=edgeMass/samples.length;
    const reliability=clamp(lines/Math.max(20,.008*samples.length));
    const alignment=lines?clamp(.32+1.05*(hits/lines-base)):0;
    const edgeFit=.32*(1-reliability)+reliability*alignment;
    const balconyError=hasRails||edgeMass>25?
      100*(1-edgeFit+.62*railConfidence*(edgeFit-labelFit)):null;
    return {openingError,balconyError,railSupport:railCount,railEdges:lines,
            balconyWeight:.065+.115*railConfidence,railConfidence};
  }

  const columns=[],pairs=[],sky=[],bands=[];
  if(ev?.sky?.length){
    const [W,H]=ev.shape,n=ev.sky.length,step=wall.width/n;
    const [a,b,c]=wall.warp;
    function ray(j,metres){
      const x=(j+.5)*W/n,y=H*metres/wall.height;
      const z=c[0]*x+c[1]*y+c[2];
      const u=Math.floor((a[0]*x+a[1]*y+a[2])*w/(z*source.naturalWidth));
      const v=Math.floor((b[0]*x+b[1]*y+b[2])*h/(z*source.naturalHeight));
      return z>0&&u>=0&&u<w&&v>=0&&v<h?v*w+u:-1;
    }
    for(let j=0;j<n;j++){
      const points=new Set();
      for(let k=0;k<51;k++){
        const id=ray(j,wall.height*(.19+.54*k/50));
        if(id>=0&&inside[id])points.add(id);
      }
      columns.push([...points]);
      const top=ev.sky[j];
      if(top==null)continue;
      // Use both sides of the actual contour. Remove ambiguous pixels at
      // the crossing and do not invent a roof where the camera cropped it.
      const trace=new Map();
      for(let k=-34;k<=34;k++){
        const id=ray(j,top+k*.1);
        if(id<0)continue;
        if(!trace.has(id))trace.set(id,[k,k]);
        trace.get(id)[1]=k;
      }
      const line=[];
      for(const [id,[lo,hi]] of trace){
        if(lo<=0&&hi>=0)continue;
        line.push([id,(lo+hi)*.05]);
      }
      const sides=line.filter(t=>t[1]<0).length;
      if(sides>=2&&line.length-sides>=2)sky.push({j,line});
      const mid=(j+.5)*step;
      const segment=ev.skins?.find(s=>s.l<=mid&&s.r>=mid)||ev.cover?.find(s=>s.l<=mid&&s.r>=mid);
      if(segment){
        const row=new Set();
        for(let d=.12;d<segment.drop+.55;d+=.12){
          const pix=ray(j,top+d);
          if(pix>=0&&inside[pix])row.add(pix);
        }
        if(row.size>=5)bands.push([...row]);
      }
    }
    // Signed order is more reliable than an absolute monocular depth.
    // Quantisation, distant targets and small differences get a dead zone.
    for(const gap of new Set([1.5,3.5,6].map(m=>Math.max(1,Math.round(m/step))))){
      for(let j=gap;j<n;j++){
        const a=j-gap;
        if(columns[a].length<6||columns[j].length<6||ev.depth?.[a]==null||ev.depth?.[j]==null)continue;
        const delta=ev.depth[j]-ev.depth[a];
        if(Math.abs(delta)<=.38)pairs.push([a,j,delta]);
      }
    }
  }
  function depthScore(buffer){
    if(!ev?.distance||pairs.length<8)return {depthError:null,depthWeight:0};
    const depths=columns.map(ids=>{
      const walls=[],reveals=[],all=[];
      for(const p of ids){
        const i=p*4;
        if(buffer[i+3]<192)continue;
        const z=(buffer[i+1]-127.5)*24/255;
        all.push(z);
        if(buffer[i+2]<40)walls.push(z);
        else if(buffer[i+2]<145)reveals.push(z);
      }
      if(!ids.length||all.length<.55*ids.length)return null;
      if(walls.length>=Math.max(3,ids.length*.22))return median(walls);
      // A column wholly occupied by an opening lacks a direct measurement
      // of the support plane. Use the visible surfaces, never metadata.
      return median(reveals.length>.6*all.length?reveals:all);
    });
    let total=0,error=0,ordered=0;
    const D=ev.distance;
    for(const [a,b,delta] of pairs){
      const jump=Math.abs(delta);
      const confidence=clamp((jump-.018)/.05);
      const weight=.16+confidence;
      total+=weight;ordered+=confidence;
      if(depths[b]==null||depths[a]==null){error+=weight;continue;}
      const actual=depths[b]-depths[a];
      const expected=jump*D;
      const signed=Math.sign(delta)*actual;
      const order=clamp(.65-.65*signed/Math.max(.24,.56*expected));
      const diff=Math.abs(actual-delta*D);
      const tolerance=.21+.014*D+.33*expected;
      const scale=clamp((diff-tolerance)/(.55+.03*D+.45*expected));
      // Uncertain pairs only oppose substantial unsupported discontinuities.
      const excess=clamp((Math.abs(actual)-.53-.028*D-expected)/(.8+.04*D));
      error+=weight*(confidence*(.65*order+.35*scale)+(1-confidence)*excess);
    }
    const depthWeight=(.09+.19*clamp(ordered/(.24*pairs.length)))*clamp(pairs.length/35);
    return {depthError:100*error/total,depthWeight,depthPairs:pairs.length,depthSupport:ordered/pairs.length};
  }

  function skylineScore(model){
    if(sky.length<4)return null;
    let mismatch=0,variation=0,pairs=0,last;
    for(const {j,line} of sky){
      const misses=[];
      let signed=0;
      for(const [p,d] of line){
        const hit=model[4*p+3]/255;
        const e=d<0?hit:1-hit;
        misses.push(e/(.8+Math.abs(d)));
        signed+=d<0?e:-e;
      }
      // Integrated silhouette discrepancy measures overhangs as well as
      // missing steps. Differences between nearby rays preserve the breaks.
      mismatch+=clamp(2*mean(misses));
      const residual=signed*6.8/line.length;
      if(last&&j-last.j<=2){
        variation+=clamp(Math.abs(residual-last.residual)/1.25);
        pairs++;
      }
      last={j,residual};
    }
    return 100*(.8*mismatch/sky.length+.2*variation/Math.max(1,pairs));
  }

  function bandScore(model,buffer){
    if(bands.length<8)return null;
    const errors=[];
    for(const row of bands){
      let edge=0,shade=0;
      for(let i=0;i<row.length;i++){
        const p=row[i],q=row[i-1];
        const tone=k=>(model[4*k]+2*model[4*k+1]+model[4*k+2])*.25;
        shade+=clamp(Math.abs(Y(p)-tone(p))/85);
        if(i){
          const expected=clamp(Math.abs(Y(p)-Y(q))/42);
          const actual=clamp(Math.max(Math.abs(tone(p)-tone(q))/42,Math.abs(buffer[4*p]-buffer[4*q])/30));
          edge+=Math.abs(expected-actual);
        }
      }
      errors.push(.25*shade/row.length+.75*edge/(row.length-1));
    }
    return 100*mean(errors);
  }
  return (model,buffer,penalty)=>{
    if(!buffer)throw Error("3D scoring requires the viewer depth pass");
    return {...openings(buffer,penalty),...depthScore(buffer),skylineError:skylineScore(model),
      skyColumns:sky.length,roofError:bandScore(model,buffer)};
  };
}
