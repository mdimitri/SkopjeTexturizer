// Coordinates are plot metres, with +north mapped to -Z in the renderer.
const rgb=([r,g,b])=>(r<<16)|(g<<8)|b;
function mix(a,b,t){return rgb(a.map((x,i)=>Math.round(x*(1-t)+b[i]*t)));}

export function yard(plan,{level=0,seed=0}={},height=0){
  const {paving,paths,beds,colors,bay,phase,deck,spacing}=plan;
  const rows=[],mesh={xyz:[],colors:[]};
  const stone=mix(colors.wall,[176,167,151],.64);
  const border=mix(colors.accent,[113,107,99],.53);
  const iron=rgb(colors.rail),wood=mix(colors.parapet,[147,94,58],.8);
  const box=(x,y,z,a,b,c,k,tag,angle=0)=>rows.push([x,y+height,-z,a,b,c,k,tag,0,0,angle]);
  function surface(tris,h,k){
    for(const tri of tris){
      for(const [x,z] of tri)mesh.xyz.push(x,h+height,-z);
      mesh.colors.push(k);
    }
  }
  function edge([x,z],[u,v],y,b,c,k,tag){
    const len=Math.hypot(u-x,v-z);
    if(len>.005)box((x+u)/2,y,(z+v)/2,len+.03,b,c,k,tag,Math.atan2(v-z,u-x));
  }
  // Faceted crowns share one mesh with the garden. Vary their size and
  // silhouette with the available root space and planting position.
  function crown(x,y,z,r,h,k,j){
    const p=(n,t,s)=>{
      const a=n*Math.PI/4+t*.32;
      const radius=r*s*(.91+.08*Math.sin(3*a+j));
      return [x+radius*Math.cos(a),height+y+t*h,-z-radius*Math.sin(a)];
    };
    for(let n=0;n<8;n++){
      const a=p(n,.34,1),b=p(n+1,.34,1),c=p(n,.76,.78),d=p(n+1,.76,.78);
      mesh.xyz.push(...p(n,0,0),...b,...a,...a,...b,...c,...b,...d,...c,...c,...d,...p(n,1,0));
      mesh.colors.push(k,k,k,k);
    }
  }
  surface(paving,.021,stone);
  surface(paths,.029,mix(colors.wall,[201,190,170],.72));
  for(const [i,bed] of beds.entries()){
    const {ring,top,seat,trees,centre:[x,z],radius}=bed;
    const j=(seed+phase*13+i*7+spacing)%23;
    const rim=deck?.54:.27;
    surface(top,rim-.02,deck?0x586938:0x84965f);
    for(let t=1;t<ring.length;t++){
      const a=ring[t-1],b=ring[t];
      edge(a,b,rim/2,rim,.14,border,"kerb");
      edge(a,b,rim,.07,.19,stone,"coping");
      if(deck && Math.hypot(a[0]-b[0],a[1]-b[1])>1.3){
        const len=Math.hypot(a[0]-b[0],a[1]-b[1]);
        for(let l=.52;l<len-.4;l+=.85){
          const u=a[0]+((b[0]-a[0])*l-(b[1]-a[1])*.34)/len;
          const v=a[1]+((b[1]-a[1])*l+(b[0]-a[0])*.34)/len;
          crown(u,rim-.05,v,.39,.61,0x596f41,j+l);
        }
      }
    }
    if(seat){
      const [u,v,dx,dy]=seat,angle=Math.atan2(dy,dx);
      for(const q of [-1,1]){
        const x=u+q*.76*dx,z=v+q*.76*dy;
        box(x,.24,z,.09,.50,.44,iron,"bench",angle);
        box(x-dy*.21,.65,z+dx*.21,.08,.51,.08,iron,"bench",angle);
      }
      for(let t=-1;t<=1;t++)box(u+t*dy*.17,.49,v-t*dx*.17,1.94,.075,.15,wood,"bench",angle);
      box(u-dy*.21,.76,v+dx*.21,1.94,.29,.07,wood,"bench",angle);
    }
    const trellis=!deck && level>2+j/10 && radius>2.25 && i%2===0;
    for(const [index,[u,v,r]] of trees.entries()){
      if(trellis && !index)continue;
      const h=1.6+r*.57;
      box(u,h/2+.24,v,.18,h,.18,0x715741,"trunk");
      crown(u,h-.4,v,r,r*1.65,[0x556e37,0x748842,0x526e4a,0x829849][(j+index)%4],j);
    }
    if(trellis){
      for(const u of [-1,1])for(const v of [-1,1])box(x+u*1.2,1.47,z+v*.93,.085,2.54,.085,wood,"trellis");
      const slats=Math.min(14,Math.max(7,spacing));
      for(let t=0;t<=slats;t++)box(x+(t/slats-.5)*2.65,2.76,z,.13,.13,2.28,wood,"trellis");
      for(const v of [-1,1])box(x,2.65,z+v*.93,2.86,.13,.14,wood,"trellis");
    }
    if(!deck && level>j/6 && radius>.85){
      const n=Math.max(3,Math.floor(Math.min(radius,bay)*2));
      for(let t=0;t<n;t++){
        const a=t*2*Math.PI/n,u=x+Math.cos(a)*radius*.56,v=z+Math.sin(a)*radius*.56;
        box(u,.44,v,.41,.41,.41,0x9b6244,"pot");
        crown(u,.62,v,.25,.36,0x506736,t);
        box(u,.97,v,.26,.09,.23,[0xc87c60,0xe3c583,0xa04d45][(j+t)%3],"flowers");
      }
    }
  }
  if(mesh.xyz.length)rows.push([0,0,0,0,0,0,0,"roofMesh",0,0,0,mesh]);
  return rows;
}

export function passage([w,d],h){
  const rows=[];
  const box=(x,y,z,a,b,c,k,tag="passage")=>rows.push([x,y,z,a,b,c,k,tag,0]);
  box(0,-.04,0,w+1.01,.11,d,0xbcb2a2);
  box(0,h,0,w,.12,d,0xd3cabc);
  for(const s of [-1,1]){
    box(0,h/2,s*d/2,w,h,.14,0xcac0ad);
    box(0,.24,s*(d/2-.075),w,.48,.06,0x857867);
    box(0,.018,s*(d/2-.24),w,.009,.1,0x857867);
    for(const q of [-1,1])box(s*w/2,h/2,q*d/2,.32,h,.28,0x79736e);
    box(s*w/2,h-.04,0,.35,.17,d+.32,0x79736e);
  }
  const n=Math.ceil(w/3.5);
  for(let i=0;i<n;i++)box(w*((i+.5)/n-.5),h-.09,0,.22,.07,1.34,0xffefc6,"light");
  return rows;
}
