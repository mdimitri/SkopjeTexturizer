// The polygon is counterclockwise in the plot's east/north axes.
// Each occupied edge gets full bays and the corners stay solid.
export function podium({bands,pitch,colors,fixtures,base,style},rules){
  const palette=Object.fromEntries(Object.entries(colors).map(([k,[r,g,b]])=>[k,(r<<16)|(g<<8)|b]));
  const rows=[];
  const {assembly:kit,faces}=style;
  const rgb=([r,g,b])=>(r<<16)|(g<<8)|b;
  const bay=Math.max(2.6,Math.min(4.5,kit.bay));
  const cadence=rules.width.cadence.filter(x=>x>=2.4 && x<=5.2);
  const widths=rules.segments.widths;
  for(const {start,stop,outline,top} of bands){
    const lower=start*pitch,upper=stop*pitch;
    const mesh={xyz:[],colors:[]};
    for(const tri of top){
      for(const [x,y] of tri)mesh.xyz.push(x,upper,-y);
      mesh.colors.push(rgb(kit.sill_color));
    }
    rows.push([0,0,0,0,0,0,0,"roofMesh",0,0,0,mesh]);
    for(let i=1;i<outline.length;i++){
      const [x,y]=outline[i-1],[u,v]=outline[i],dx=u-x,dy=v-y;
      const len=Math.hypot(dx,dy),angle=Math.atan2(dy,dx);
      function box(t,h,z,a,b,c,k,tag="wall"){
        rows.push([x+(dx*t+dy*z)/len,h,-y+(dx*z-dy*t)/len,
          a,b,c,palette[k]??k,tag,i,0,angle]);
      }
      if(len<2.8)box(len/2,(lower+upper)/2,-.12,len+.02,upper-lower,.24,"wall");
      else for(const t of [.4,len-.4])box(t,(lower+upper)/2,-.12,.81,upper-lower,.24,"wall");
      box(len/2,upper-.08,.025,len+.12,.18,.27,"metal","coping");
      // Setback terrace parapet and handrail.
      box(len/2,upper+.32,-.1,len,.65,.16,"parapet","parapet");
      box(len/2,upper+1.04,-.1,len,.06,.065,"rail","rail");
      const posts=Math.ceil(len/1.35);
      for(let j=0;j<=posts;j++)box(j*len/posts,upper+.83,-.1,.05,.44,.05,"rail","rail");
      if(len<2.8)continue;
      const face=faces[Math.abs(dx)>Math.abs(dy)?(dx>0?"front":"back"):(dy>0?"side":"left")];
      const {pattern,share}=face;
      const brick=pattern.includes("brick"),metal=pattern.includes("metal_clad");
      const loggia=pattern.includes("loggia"),planter=pattern.includes("planter");
      const fin=pattern.includes("divider_fin"),paired=pattern.includes("twin");
      const n=Math.max(1,Math.round((len-1.6)/bay));
      const spans=Array.from({length:n},(_,j)=>cadence[j%cadence.length]||bay);
      const scale=(len-1.6)/spans.reduce((a,b)=>a+b);
      let cursor=.8,section=0,local=0;
      let next=widths[0],entryAt=Math.min(next,len-1.6)*.5;
      for(let j=0;j<n;j++,local++){
        const s=spans[j]*scale,t=cursor+s/2;
        if(t-.8>next){
          section++;local=0;
          const part=widths[section%widths.length];
          entryAt=next+Math.min(part,len-1.6-next)*.5;
          next+=part;
        }
        const entrance=entryAt>=cursor-.8 && entryAt<cursor+s-.8 || j===Math.floor(n/2)&&widths.length===1;
        const terrace=share>0 && s>2 && !entrance &&
          Math.floor((local+1)*Math.min(.67,share)+.5)>Math.floor(local*Math.min(.67,share)+.5);
        const accent=kit.infills.length?rgb(kit.infills[section%kit.infills.length]):palette.accent;
        const offset=terrace&&loggia?-.54:0;
        const faceColor=metal?"metal":brick||terrace||entrance?accent:"wall";
        // Separate wall bays allow recessed bays to return to the actual pier.
        box(t,(lower+upper)/2,offset-.12,s+.003,upper-lower,.24,faceColor);
        if(offset)for(const h of [lower+.06,upper-.06])
          box(t,h,-.26,s,.12,.62,"parapet","soffit");
        if(offset)for(const sign of [-1,1])
          box(t+sign*(s/2-.055),(lower+upper)/2,-.25,.11,upper-lower,.64,"wall","return");
        if(fin && local%2===0 || metal && local%3===0)
          box(cursor,(lower+upper)/2,.18,.16,upper-lower,.46,metal?"metal":"wall","fin");
        cursor+=s;
        for(let f=start;f<stop;f++){
          const entry=f===start && entrance;
          const shop=f===0 && (face.ground==="storefront_row" || entrance);
          const balcony=terrace && f>start;
          const door=entry||balcony;
          const a=Math.min(s*.77,shop?3.5:door?1.95:kit.pane_width*(paired?1.18:.86));
          const h=pitch*(door?.79:shop?.73:.51),cy=f*pitch+h/2+(door?.11:shop?.38:.86);
          const z=offset+kit.reveal;
          const glass=kit.glass.length?rgb(kit.glass[(local+section+f)%kit.glass.length]):palette.glass;
          box(t,cy,offset+kit.reveal/2,a+.21,h+.18,kit.reveal+.04,rgb(kit.reveal_color),"reveal");
          box(t,cy,z,a+kit.frame*2,h+kit.frame*2,.115,"frame","frame");
          box(t,cy,z+.068,a,h,.036,glass,"pane");
          const bars=paired?Math.max(1,kit.divisions):door?1:0;
          for(let l=1;l<=bars;l++)box(t+a*(l/(bars+1)-.5),cy,z+.10,kit.frame,h,.055,"frame","mullion");
          box(t,cy-h/2-.045,z+.04,a+.22,kit.sill,.27,rgb(kit.sill_color),"sill");
          if(brick||metal)box(t,f*pitch+.09,offset+.02,s,.15,.13,brick?"wall":"rail","band");
          if(entry && f===0)box(t,cy+h/2+.24,.66,a+.52,.16,1.42,"metal","canopy");
          if(!balcony)continue;
          const width=s-.24,depth=Math.min(1.34,rules.segments.maxProjection*.51);
          const nose=offset+depth,y=f*pitch;
          box(t,y,offset+depth/2,width,.17,depth+.08,"parapet","slab");
          const solid=planter?.7:kit.bars_per_bay?.24:1.04;
          box(t,y+solid/2,nose,width,solid,planter?.28:.12,accent,"parapet");
          box(t,y+1.075,nose,width,.09,.095,"rail","rail");
          if(kit.bars_per_bay){
            const posts=Math.max(5,Math.round(kit.bars_per_bay*width/bay));
            for(let l=0;l<=posts;l++)
              box(t+width*(l/posts-.5),y+(1.08+solid)/2,nose,kit.bar||.035,1.08-solid,.04,"rail","picket");
          }
          for(const sign of [-1,1])
            box(t+sign*width/2,y+.55,offset+depth/2,.095,1.05,depth,"parapet","return");
          if(planter)box(t,y+.78,nose,width*.92,.17,.23,0x597346,"planter");
        }
      }
    }
  }
  for(const [x,y,kind] of fixtures){
    const add=(dx,h,dz,a,b,c,k,tag)=>rows.push([x+dx,base*pitch+h,-y+dz,a,b,c,palette[k]??k,tag,0]);
    if(kind==="stair"){
      add(0,1.43,0,5.2,2.86,3.8,"wall","stair head");
      add(0,2.93,0,5.52,.17,4.12,"metal","coping");
      add(-1,1.12,1.94,1.35,2.24,.12,"frame","door");
      add(1,1.56,1.94,1.4,.86,.12,"glass","pane");
      add(0,2.52,2.23,4.7,.14,1,"accent","canopy");
    }else{
      add(0,.27,0,4,.54,1.12,"parapet","planter");
      add(0,.74,0,3.84,.5,.95,0x617453,"hedge");
      add(0,.45,.75,3.98,.11,.44,0x97795c,"seat");
    }
  }
  return rows;
}
