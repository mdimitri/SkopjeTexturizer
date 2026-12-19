// Local +Z points into the court from the north wall. Build inward from
// each reveal. Corner setbacks keep adjacent decks apart.
export function lining({size:[w,d],eave,levels,bay,colors,clear}){
  const rows=[],pitch=eave/levels;
  const palette=Object.fromEntries(Object.entries(colors).map(([k,[r,g,b]])=>[k,(r<<16)|(g<<8)|b]));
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
      const terrace=decks && i>0 && i<count-1 && i%3===1;
      if(terrace)box(x,eave/2,.016,step*.94,eave,.045,"accent");
      for(let f=0;f<levels;f++){
        const y=f*pitch,entry=!f && side%2===0 && i===Math.floor(count/2);
        const door=entry || (terrace && f>0);
        const bottom=y+(door?.11:.83),top=y+Math.min(2.38,pitch-.25);
        const width=Math.min(step*.75,door?2.16:1.75),h=top-bottom;
        box(x,bottom+h/2,.07,width+.16,h+.16,.11,"frame");
        box(x,bottom+h/2,.14,width,h,.05,"glass","pane");
        box(x,bottom+h/2,.18,.065,h,.06,"frame");
        box(x,bottom-.04,.155,width+.22,.085,.26,"parapet");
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
