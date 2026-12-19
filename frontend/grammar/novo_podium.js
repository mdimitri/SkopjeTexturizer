// The polygon is counterclockwise in the plot's east/north axes.
// Each occupied edge gets full bays and the corners stay solid.
export function podium({bands,pitch,colors,fixtures,base},rules){
  const palette=Object.fromEntries(Object.entries(colors).map(([k,[r,g,b]])=>[k,(r<<16)|(g<<8)|b]));
  const rows=[];
  const bay=Math.max(2.6,Math.min(4.5,rules.balcony.nominalWidth));
  for(const {start,stop,outline,top} of bands){
    const lower=start*pitch,upper=stop*pitch;
    const mesh={xyz:[],colors:[]};
    for(const tri of top){
      for(const [x,y] of tri)mesh.xyz.push(x,upper,-y);
      mesh.colors.push(palette.roof);
    }
    rows.push([0,0,0,0,0,0,0,"roofMesh",0,0,0,mesh]);
    for(let i=1;i<outline.length;i++){
      const [x,y]=outline[i-1],[u,v]=outline[i],dx=u-x,dy=v-y;
      const len=Math.hypot(dx,dy),angle=Math.atan2(dy,dx);
      function box(t,h,z,a,b,c,k,tag="wall"){
        rows.push([x+(dx*t+dy*z)/len,h,-y+(dx*z-dy*t)/len,
          a,b,c,palette[k],tag,i,0,angle]);
      }
      box(len/2,(lower+upper)/2,-.12,len+.02,upper-lower,.24,"wall");
      box(len/2,upper-.08,.025,len+.12,.18,.27,"metal","coping");
      // Setback terrace parapet and handrail.
      box(len/2,upper+.32,-.1,len,.65,.16,"parapet","parapet");
      box(len/2,upper+1.04,-.1,len,.06,.065,"rail","rail");
      const posts=Math.ceil(len/1.35);
      for(let j=0;j<=posts;j++)box(j*len/posts,upper+.83,-.1,.05,.44,.05,"rail","rail");
      if(len<2.8)continue;
      const n=Math.max(1,Math.round((len-1.6)/bay)),s=(len-1.6)/n;
      const rhythm=3+(i%3);
      for(let j=0;j<n;j++){
        const t=.8+(j+.5)*s;
        const core=(j+i)%rhythm===0;
        if(core)box(t,(lower+upper)/2,.01,s*.96,upper-lower,.075,"accent");
        for(let f=start;f<stop;f++){
          const entry=f===start && (j===Math.floor(n/2)||n>9&&j%8===2);
          const shop=f===0;
          const a=Math.min(s*.82,shop?3.5:core?1.32:2.14);
          const h=pitch*(entry?.82:shop?.73:.51),cy=f*pitch+h/2+(entry?.06:shop?.38:.86);
          box(t,cy,.076,a+.16,h+.16,.12,"frame","frame");
          box(t,cy,.15,a,h,.05,"glass","pane");
          box(t,cy,.19,.06,h,.045,"frame","mullion");
          box(t,cy-h/2-.055,.14,a+.22,.10,.26,"parapet","sill");
          if(entry && shop)box(t,cy+h/2+.24,.66,a+.52,.16,1.42,"metal","canopy");
          if(!core && !shop && (j+i)%rhythm===1){
            box(t,cy+.05,.32,a+.3,.055,.06,"rail","rail");
            for(const sign of [-1,1])box(t+sign*a/2,cy-h*.24,.32,.045,h*.56,.045,"rail","rail");
          }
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
