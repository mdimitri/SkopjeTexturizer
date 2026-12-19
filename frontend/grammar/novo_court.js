// Local +Z points into the court from the north wall. Build inward from
// each reveal. Corner setbacks keep adjacent decks apart.
export function lining(spec){
  const {size:[w,d],eave,levels,bay,colors,clear,step:inset=0,phase=0,upper=false}=spec;
  const rows=[],pitch=eave/levels;
  const palette=Object.fromEntries(Object.entries(colors).map(([k,[r,g,b]])=>[k,(r<<16)|(g<<8)|b]));
  palette.foliage=0x5d763f;
  if(inset){
    const lower=Math.ceil(levels*.57),h=lower*pitch;
    const floor=lining({...spec,size:[w-2*inset,d-2*inset],step:0,eave:h,levels:lower});
    const crown=lining({...spec,upper:true,step:0,eave:eave-h,levels:levels-lower,phase:phase+1});
    for(const r of crown)r[1]+=h;
    for(const sign of [-1,1]){
      rows.push([0,h-.1,sign*(d-inset)/2,w,.2,inset,palette.roof,"deck",0]);
      rows.push([sign*(w-inset)/2,h-.1,0,inset,.2,d-2*inset,palette.roof,"deck",0]);
      for(const [a,y] of [[.62,h+.31],[.08,h+1.04]]){
        const c=a>.5?palette.parapet:palette.rail;
        rows.push([0,y,sign*(d/2-inset+.10),w-2*inset+.3,a,.16,c,"rail",0]);
        rows.push([sign*(w/2-inset+.10),y,0,.16,a,d-2*inset,c,"rail",0]);
      }
      for(const axis of [0,2]){
        const span=(axis?w:d)-2*inset;
        const n=Math.ceil(span/1.3);
        for(let j=0;j<=n;j++){
          const t=span*(j/n-.5),u=sign*((axis?d:w)/2-inset+.1);
          rows.push([axis?t:u,h+.82,axis?u:t,.05,.43,.05,palette.rail,"rail",0]);
        }
      }
    }
    return rows.concat(floor,crown);
  }
  for(let side=0;side<4;side++){
    const length=side%2?d:w,gap=side%2?w:d;
    const decks=gap>=clear+2.6;
    const count=Math.max(2,Math.round((length-2)/bay)),step=(length-2)/count;
    function box(x,y,z,a,b,c,color,tag="wall"){
      const t=z-gap/2;
      const [X,Z]=[[x,t],[t,-x],[-x,-t],[-t,x]][side];
      rows.push([X,y,Z,side%2?c:a,b,side%2?a:c,palette[color],tag,side]);
    }
    box(0,eave/2,-.12,length+.24,eave,.24,"wall");
    box(0,eave,.025,length+.15,.23,.36,"metal");
    for(let i=0;i<count;i++){
      const x=(i-(count-1)/2)*step;
      const terrace=decks && i>0 && i<count-1 && (i+phase+side)%(3+(phase%2))===1;
      if(terrace)box(x,eave/2,.016,step*.94,eave,.045,"accent");
      for(let f=0;f<levels;f++){
        const y=f*pitch,entry=!f && (upper||side%2===0) && i===Math.floor(count/2);
        if(!upper && !f && spec.doors?.[side] && Math.abs(x)<spec.doors[side]/2+step*.5)continue;
        const door=entry || (terrace && f>0);
        const bottom=y+(door?.11:.83),top=y+Math.min(2.38,pitch-.25);
        const width=Math.min(step*.75,door?2.16:1.75),h=top-bottom;
        box(x,bottom+h/2,.07,width+.16,h+.16,.11,"frame");
        box(x,bottom+h/2,.14,width,h,.05,"glass","pane");
        box(x,bottom+h/2,.18,.065,h,.06,"frame");
        box(x,bottom-.04,.155,width+.22,.085,.26,"parapet");
        const {level=0,seed=0}=spec.residents||{};
        const choice=(seed+i*17+side*11+phase*5+f*7)%23;
        if(!upper && !f && !door && level>choice/5.5){
          box(x,top+.15,.44,width+.31,.09,.96,"accent","awning");
          box(x,top+.05,.91,width+.31,.21,.05,"parapet","valance");
          box(x,bottom-.03,.27,width*.91,.095,.46,"rail","bracket");
          box(x,bottom+.06,.32,width*.86,.23,.27,"accent","planter");
          box(x,bottom+.24,.32,width*.81,.18,.22,"foliage","leaves");
        }
        if(!terrace || !f)continue;
        const span=step*.88;
        box(x,y,.59,span,.17,1.22,"parapet");
        box(x,y+1.09,1.16,span,.07,.07,"rail");
        const n=Math.ceil(span/.16);
        for(let j=0;j<=n;j++)box(x+span*(j/n-.5),y+.56,1.16,.035,1.04,.04,"rail");
        for(const sign of [-1,1]){
          box(x+sign*span/2,y+1.09,.61,.06,.07,1.14,"rail");
          for(let j=1;j<8;j++)box(x+sign*span/2,y+.56,1.16-j*.14,.035,1.04,.04,"rail");
        }
      }
    }
  }
  return rows;
}
