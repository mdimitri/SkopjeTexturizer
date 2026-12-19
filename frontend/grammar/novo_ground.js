// All dimensions are local metres. Reserve both central axes for circulation.
export function yard(w,d,{level=0,seed=0}={},phase=0){
  const rows=[];
  const box=(x,y,z,a,b,c,k,tag="paving")=>rows.push([x,y,z,a,b,c,k,tag,0]);
  const stone=0xbcb2a2,edge=0x938a7f,wood=0xa1734b,iron=0x484742;
  box(0,-.055,0,w,.13,d,stone);
  for(let x=0;x<w/2;x+=1.25)for(const t of x?[x,-x]:[0])box(t,.012,0,.024,.004,d,edge);
  for(let z=0;z<d/2;z+=1.25)for(const t of z?[z,-z]:[0])box(0,.013,t,w,.004,.024,edge);
  for(const s of [-1,1]){
    box(0,.017,s*1.95,w,.01,.16,edge);
    box(s*1.7,.018,0,.14,.01,d,edge);
  }
  if(Math.min(w,d)<12)return rows;
  for(const sx of [-1,1])for(const sz of [-1,1]){
    const x=sx*(w/4+.28),z=sz*(d/4+.3);
    const a=Math.min(8,w/2-5.3),b=Math.min(5,d/2-5.5);
    if(Math.min(a,b)<.8)continue;
    box(x,.15,z,a,.27,b,edge,"kerb");
    box(x,.31,z,a-.22,.13,b-.22,0x718657,"garden");
    const j=(seed+phase*7+(sx+1)*3+(sz+1)*5)%11;
    if(a>2){
      const zz=z-sz*(b/2+.4);
      for(const q of [-1,1])box(x+q*.76,.24,zz,.09,.46,.44,iron,"bench");
      for(let t=-1;t<=1;t++)box(x,.49,zz+t*.17,1.94,.075,.15,wood,"bench");
      box(x,.76,zz+sz*.21,1.94,.29,.07,wood,"bench");
    }
    if(level>j/4){
      const n=Math.min(7,Math.floor(a/.62));
      for(let t=0;t<n;t++){
        const xx=x+(t-(n-1)/2)*.58;
        box(xx,.52,z,.47,.3,.45,0x9b6244,"pot");
        box(xx,.77,z,.42,.25,.4,0x435f32,"plant");
        box(xx,.93,z,.31,.095,.31,[0xc87c60,0xe3c583,0xa04d45][(j+t)%3],"flowers");
      }
    }
    if(level>2+j/6 && b>=2.4 && a>=3 && sx*sz===(phase%2?-1:1)){
      for(const u of [-1,1])for(const v of [-1,1])box(x+u*1.2,1.52,z+v*.93,.085,2.4,.085,wood,"trellis");
      for(let t=-4;t<=4;t++)box(x+t*.33,2.76,z,.15,.13,2.28,wood,"trellis");
      for(const v of [-1,1])box(x,2.65,z+v*.93,2.86,.13,.14,wood,"trellis");
    }
  }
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
