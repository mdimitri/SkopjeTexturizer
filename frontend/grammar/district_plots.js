// Zone strings run west to east, starting with the southern row. The server
// returns fitted centres in this same order, even after moving plots apart.
export function districtPlots(form, lib, redraw) {
  const panel = form.querySelector("#landUse");
  const field = name => form.elements.namedItem(name);
  const district = field("district"), zones = field("zones");
  panel.innerHTML = `<header><strong>Plot uses</strong><small>North ↑</small></header>
    <div class="plot-map" role="group" aria-label="District plot numbers"></div>
    <label><span></span><select></select></label>
    <footer><small></small><button type="button">Restore plot uses</button></footer>`;
  const map = panel.querySelector(".plot-map");
  const use = panel.querySelector("select");
  const reset = panel.querySelector("footer button");
  const caption = panel.querySelector("label span");
  const status = panel.querySelector("footer small");
  const openSpace = code => "gopbfxy".includes(code);
  const name = code => lib.zones[code].replaceAll("_"," ").replace(/^./, c=>c.toUpperCase());
  for (const code of Object.keys(lib.zones)) use.add(new Option(name(code),code));
  let plan, selected = 0, codes = [], rows, points = [], bend;

  function select(index) {
    selected = index;
    const onlyBuilding = codes.filter(c=>!openSpace(c)).length === 1 && !openSpace(codes[index]);
    for (const option of use.options) option.disabled = onlyBuilding && openSpace(option.value);
    caption.textContent = "Plot " + (index+1);
    use.value = codes[index];
    reset.disabled = !zones.value;
    for (const [i,button] of [...map.children].entries()) {
      button.setAttribute("aria-pressed", String(i===index));
      button.dataset.kind = openSpace(codes[i]) ? "open" : /[A-Z]/.test(codes[i]) ? "housing" : "civic";
      button.title = "Plot " + (i+1) + " · " + name(codes[i]);
      button.setAttribute("aria-label",button.title);
    }
  }

  function position() {
    if (!points.length || !map.clientWidth) return;
    const xs=points.map(p=>p[0]), ys=points.map(p=>p[1]);
    const cx=(Math.min(...xs)+Math.max(...xs))/2, cy=(Math.min(...ys)+Math.max(...ys))/2;
    const scale=Math.min((map.clientWidth-38)/(Math.max(...xs)-Math.min(...xs)||1),
      (map.clientHeight-38)/(Math.max(...ys)-Math.min(...ys)||1));
    const coords=points.map(([x,y])=>[(x-cx)*scale+map.clientWidth/2,(cy-y)*scale+map.clientHeight/2]);
    // Keep dense neighbours individually clickable in the small inspector.
    for(let pass=0;pass<24;pass++) {
      for(let i=0;i<coords.length;i++) for(let j=0;j<i;j++) {
        const a=coords[i], b=coords[j], dx=a[0]-b[0], dy=a[1]-b[1];
        const distance=Math.hypot(dx,dy);
        if(distance>=32) continue;
        const push=(32-distance)/2;
        for(const [p,sign] of [[a,1],[b,-1]]) {
          p[0]=Math.max(16,Math.min(map.clientWidth-16,p[0]+sign*push*(distance?dx/distance:1)));
          p[1]=Math.max(16,Math.min(map.clientHeight-16,p[1]+sign*push*(distance?dy/distance:0)));
        }
      }
    }
    coords.forEach(([x,y],i)=>Object.assign(map.children[i].style,{left:x+"px",top:y+"px"}));
  }
  new ResizeObserver(position).observe(map);

  function sync() {
    panel.hidden = !district.value;
    if (!district.value) {
      plan = ""; zones.value = ""; points = []; map.replaceChildren();
      return;
    }
    const changed = plan !== district.value;
    plan = district.value;
    const base=lib.districts[plan];
    if (zones.value && (zones.value.replace(/[^/]/g,".") !== base.replace(/[^/]/g,".") ||
      [...zones.value].some(c=>c!=="/" && !lib.zones[c]))) zones.value="";
    rows=(zones.value||base).split("/");
    codes=[...rows.join("")];
    if (changed) {
      selected=0;
      map.replaceChildren();
      codes.forEach((_,i)=>{
        const btn=document.createElement("button");
        btn.type="button"; btn.textContent=i+1;
        btn.onclick=()=>select(i);
        map.append(btn);
      });
    }
    if (changed || bend !== field("bend").value) {
      bend=field("bend").value;
      const outline=lib.outlines[plan] || rows.flatMap((row,j)=>[...row].map((_,i)=>[i-(row.length-1)/2,j-(rows.length-1)/2]));
      points=outline.map(([x,y])=>[x+Number(bend)*.24*y*y,y]);
      status.textContent="Plan preview";
      position();
    }
    select(selected);
  }
  district.addEventListener("input",()=>{ zones.value=""; sync(); });
  use.oninput=()=>{
    const width=rows[0].length, j=Math.floor(selected/width), i=selected%width;
    rows[j]=rows[j].slice(0,i)+use.value+rows[j].slice(i+1);
    zones.value=rows.join("/")===lib.districts[plan] ? "" : rows.join("/");
    sync();
  };
  reset.onclick=()=>{ zones.value=""; sync(); redraw(); };
  function fitted(summary) {
    if (!plan || summary.district!==plan || summary.layout?.length!==codes.length ||
        summary.layout.some((p,i)=>p.zone!==codes[i])) return;
    points=summary.layout.map(p=>p.centre);
    status.textContent="Fitted layout";
    position();
  }
  return {sync,fitted};
}
