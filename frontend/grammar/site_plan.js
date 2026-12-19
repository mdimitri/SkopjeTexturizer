// North-up inspection of the same rings sent to the RTX scene.
export function sitePlan(){
  const dialog=document.createElement("dialog");
  dialog.id="district-map";
  dialog.innerHTML=`<header><strong>Street and parking plan</strong><span>North ↑</span><button type="button">Close</button></header>
    <div class="map-key"></div><canvas aria-label="Site plan with marked parking spaces and pedestrian areas"></canvas>
    <footer></footer>`;
  document.body.append(dialog);
  const canvas=dialog.querySelector("canvas"),ctx=canvas.getContext("2d");
  const colors={grass:"#dae7d2",road:"#83939b",walk:"#fffcf0",plazas:"#e6a14e",parking:"#1c73a8",buildings:"#334a5a"};
  const labels={grass:"Open land",road:"Roads",walk:"Pavements",plazas:"Plazas",parking:"Parking",buildings:"Buildings"};
  let data;
  for(const [key,color] of Object.entries(colors)){
    dialog.querySelector(".map-key").insertAdjacentHTML("beforeend",`<label><input type="checkbox" checked value="${key}" style="accent-color:${color}">${labels[key]}</label>`);
  }
  dialog.querySelector("button").onclick=()=>dialog.close();
  function draw(){
    if(!dialog.open || !data)return;
    const {site,buildings}=data;
    const visible=new Set([...dialog.querySelectorAll("input:checked")].map(e=>e.value));
    const pixels=Math.min(2,window.devicePixelRatio||1);
    canvas.width=Math.round(canvas.clientWidth*pixels);
    canvas.height=Math.round(canvas.clientHeight*pixels);
    let left=Infinity,right=-Infinity,bottom=Infinity,top=-Infinity;
    for(const [outer] of site.grass)for(const [x,y] of outer){
      left=Math.min(x,left);right=Math.max(x,right);bottom=Math.min(y,bottom);top=Math.max(y,top);
    }
    const scale=.94*Math.min(canvas.width/(right-left),canvas.height/(top-bottom));
    ctx.translate(canvas.width/2,canvas.height/2);
    ctx.scale(scale,-scale);
    ctx.translate(-(left+right)/2,-(top+bottom)/2);
    function polygon(rings){
      ctx.beginPath();
      for(const path of rings){
        for(const [i,[x,y]] of path.entries())i?ctx.lineTo(x,y):ctx.moveTo(x,y);
        ctx.closePath();
      }
      ctx.fill("evenodd");
    }
    for(const [layer,color] of Object.entries(colors)){
      if(!visible.has(layer))continue;
      ctx.fillStyle=color;
      if(layer==="buildings"){
        for(const building of buildings){
          polygon([building.footprint_local]);
          ctx.lineWidth=.2;ctx.strokeStyle="#dde6ec";ctx.stroke();
        }
      } else for(const rings of site[layer]||[])polygon(rings);
    }
    for(const [i,[x,y,angle,w,d]] of site.furniture.entries()){
      const key=site.parts[i][0];
      if(!(visible.has("parking")&&["parking edge","bay stripe"].includes(key))&&
         !(visible.has("walk")&&key==="crossing"))continue;
      ctx.save();ctx.translate(x,y);ctx.rotate(angle);ctx.fillStyle="#fff";
      ctx.fillRect(-w/2,-d/2,Math.max(w,.8/scale),Math.max(d,.8/scale));ctx.restore();
    }
    ctx.resetTransform();
    const length=[100,50,20,10,5,1].find(m=>m*scale<canvas.width*.18)||1;
    ctx.fillStyle="#143346";ctx.font="12px system-ui";
    ctx.fillRect(12,canvas.height-14,scale*length,3);
    ctx.fillText(length+" m",12,canvas.height-20);
    const p=site.parking_summary;
    dialog.querySelector("footer").textContent=`${p.residents.toLocaleString()} estimated residents · ${p.provided} of ${p.requested} spaces · ${p.lots} lots · ${p.diagonal} angled rows · ${p.central} median rows · ${p.lanes-p.central-p.diagonal} parallel rows · ${site.plazas?.length||0} plazas · ${site.crossings?.length||0} crossings`;
  }
  dialog.onchange=draw;
  new ResizeObserver(draw).observe(canvas);
  const button=document.querySelector("#show-site-plan");
  button.onclick=()=>{dialog.showModal();draw();};
  return (site,buildings)=>{
    button.hidden=!site?.parking_summary;
    data=button.hidden?null:{site,buildings};
    if(dialog.open)draw();
  };
}
