// Compact map symbols. Layout thumbnails use the same normalized positions as the compiler.
const glyphs = {
  civic:"M2 9L12 3L22 9ZM3 21H21M5 18V11M10 18V11M14 18V11M19 18V11",
  pitch:"M2 5H22V19H2ZM12 5V19M15 12A3 3 0 1 1 9 12A3 3 0 1 1 15 12M2 9H5V15H2M22 9H19V15H22",
  trees:"M7 3L2 14H12ZM7 14V21M16 5L12 16H21ZM16 16V21M2 21H22",
  water:"M2 7Q5 3 9 7T16 7T22 7M2 13Q5 9 9 13T16 13T22 13M2 19Q5 15 9 19T16 19T22 19",
  gate:"M3 21V4H21V21M7 21V14A5 5 0 0 1 17 14V21M2 21H22",
  inset:"M2 6H8V14H16V6H22V21H2ZM8 3H16",
  saw:"M2 20V10L8 4V10L15 4V10L22 4V20Z",
  folded:"M2 11L7 5L12 11L17 5L22 11M4 10V20H20V10",
  fork:"M12 22V12L4 4M12 12L20 4M4 9V4H9M15 4H20V9",
  loop:"M12 21V16M5 16V5H19V16ZM9 9H15V12H9Z",
  depth:"M4 20L20 4M12 4H20V12M4 12V20H12",
  road:"M3 21L8 3H16L21 21M12 5V8M12 11V14M12 17V21",
  spine:"M2 12H22M7 4V20M17 7V17",
  flag:"M5 22V2M5 4H20L16 9L20 14H5",
  court:"M4 3H20V21H4ZM8 8H16V16H8Z",
  shop:"M3 10L6 4H18L21 10M5 10V21H19V10M8 21V14H12V21M2 10H22",
  lamp:"M9 21V6Q9 2 14 4M11 9L14 4L19 9ZM6 21H12M15 12V15M19 11L21 13",
  car:"M3 17V12L6 6H18L21 12V17ZM3 12H21M6 17V20M18 17V20M6 14H8M16 14H18",
  baseline:"M3 12H21",

  building:"M4 21V4H15V21M15 10H21V21H2M7 8H12M7 12H12M7 16H12",
  window:"M4 21V3H20V21ZM12 3V21M4 10H20M2 21H22",
  roof:"M2 13L12 4L22 13M5 11V20H19V11M15 6V3H18V9",
  tower:"M6 22V4H17V22M11 4V1M3 22H21M9 8H14M9 12H14M9 16H14",
  wall:"M2 5H22V19H2ZM2 10H22M2 15H22M8 5V10M16 5V10M12 10V15M8 15V19M16 15V19",
  blocks:"M3 21V9H9V21M9 21V3H15V21M15 21V13H21V21M2 21H22",
  steps:"M2 20V15H8V10H14V5H21V20Z",
  street:"M3 22L8 2M21 22L16 2M12 4V7M12 10V13M12 17V21",
  map:"M2 6L9 3L15 6L22 3V18L15 21L9 18L2 21ZM9 3V18M15 6V21",
  park:"M7 20V14C-1 14 3 3 7 3S15 14 7 14M2 21H22M14 12H21V17H14ZM15 17V20M20 17V20",
  sun:"M17 12A5 5 0 1 1 7 12A5 5 0 1 1 17 12M12 2V4M2 12H4M12 20V22M20 12H22M5 5L6 6M18 18L19 19M18 6L19 5M6 18L5 19",
  camera:"M2 7H7L9 4H15L17 7H22V20H2ZM16 13A4 4 0 1 1 8 13A4 4 0 1 1 16 13",
  save:"M3 3H17L21 7V21H3ZM7 3V10H16V3M7 21V14H17V21",
  sliders:"M3 6H8M12 6H21M3 17H14M18 17H21M8 3H12V9H8ZM14 14H18V20H14Z",
  mirror:"M12 2V22M8 6L2 18H8ZM16 6V18H22Z",
  size:"M3 4H21V20H3ZM6 12H18M9 9L6 12L9 15M15 9L18 12L15 15",
  height:"M4 3H20M4 21H20M12 6V18M9 9L12 6L15 9M9 15L12 18L15 15",
  rotate:"M4 10A8 8 0 1 1 5 17M3 4L4 10L10 9M9 10H15V16H9Z",
  parking:"M3 3H21V21H3ZM9 17V7H13A3 3 0 0 1 13 13H9",
  gear:"M4 4H20V20H4ZM8 8H16V16H8ZM8 1V4M16 1V4M8 20V23M16 20V23M1 8H4M1 16H4M20 8H23M20 16H23",
  paint:"M3 4H17V10H3ZM17 7H21V13H11V17M9 17H13V22H9Z",
  add:"M3 6H13V21H3ZM13 12H21V21H13M18 2V8M15 5H21",
  parts:"M3 3H10V10H3ZM14 3H21V10H14ZM3 14H10V21H3ZM14 14H21V21H14Z",
  play:"M6 3L20 12L6 21Z",
  undo:"M4 10L10 4M4 10L10 16M5 10H15A6 6 0 0 1 15 22",
  fog:"M3 7H15M9 12H21M3 17H15",
  path:"M3 19H8V10H16V5H21M3 16V22M21 2V8",
  dome:"M2 14H22M4 14A8 8 0 0 1 20 14V20H4ZM12 6V2",
  door:"M5 21V3H19V21M2 21H22M14 13H16",
  balcony:"M6 12V3H18V12M2 12H22V19H2ZM7 12V19M12 12V19M17 12V19M4 21H20",
};
const rules=[
 [/basketball|futsal|sport|football/,"pitch"],[/university|school|civic|library|faculty|kindergarten/,"civic"],
 [/river|water/,"water"],[/forest|orchard/,"trees"],[/gate|archway/,"gate"],[/lamp|lantern|luminaire/,"lamp"],
 [/market|shop|mall/,"shop"],[/fold|pleat/,"folded"],[/saw/,"saw"],[/recess|inset/,"inset"],[/car_|vehicle/,"car"],
 [/fork/,"fork"],[/loop/,"loop"],[/spine/,"spine"],[/court/,"court"],[/crest|skyline|high centre/,"blocks"],
 [/support|pier|column/,"civic"],[/playground|sport/,"pitch"],[/ribbon|parallel|row/,"wall"],

 [/parkings?|garage/,"parking"],[/mirror|paired/,"mirror"],[/rotat|angle|orient|bend|again/,"rotate"],
 [/restore|undo|reset|load workspace/,"undo"],[/apply|generate|simple district|full district/,"play"],
 [/save|download|export|ply|png|resolution/,"save"],[/study|photo|snapshot|studies|view/,"camera"],
 [/fog/,"fog"],[/sun|light|timeof/,"sun"],[/gpu|graphics/,"gear"],[/plaza|court|walk|path|passage|link/,"path"],
 [/park|yard|garden|tree|plant|green|ground|amenity|around|outdoor/,"park"],[/street|road|access|boulevard|median|service|lane|spine/,"street"],
 [/district|plans|region|site|edge/,"map"],[/skyline|neigh|districts|block|cluster|repeat|step.*altern/,"blocks"],
 [/width|size|depth|projection|scale|spacing|margin|breadth|stretch|dimension/,"size"],[/height|levels|lift|rise|storey|grade|tier/,"height"],
 [/terrace|stair|step/,"steps"],[/dome|vault|rotunda/,"dome"],[/roof|crown|attic/,"roof"],[/door|gate|entry|entrance/,"door"],
 [/balcon|loggia|rail/,"balcony"],[/window|glass|frame|joinery|bay|shutter/,"window"],
 [/color|colour|paint|finish|change|treat|metal|alter/,"paint"],[/tower/,"tower"],[/wall|construction|panel|facade|façade|side|rear/,"wall"],
 [/building|types|shape|house/,"building"],[/part|kit|assembly|grid|module|register/,"parts"],[/structur|annex|add/,"add"]
];
const wrap=body=>`<svg class="menu-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">${body}</svg>`;
function plan(points,zones,secondary){
  const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
  const x=Math.min(...xs),y=Math.min(...ys);
  const w=Math.max(...xs)-x,h=Math.max(...ys)-y;
  const scale=21/(Math.max(w,h)+1);
  return wrap(points.map(([a,b,t],i)=>{
    const u=12+(a-x-w/2)*scale,v=12-(b-y-h/2)*scale;
    const hue=secondary ? (secondary.includes(i) ? "#aa562d" : "#176762") : zones?(/[A-Z]/.test(zones[i])?"#356887":/[skuhmlw]/.test(zones[i])?"#bb6533":"#408261"):"currentColor";
    return `<rect transform="translate(${u.toFixed(1)} ${v.toFixed(1)}) rotate(${Math.round(-90*t)})" x="${-.4*scale}" y="${-.28*scale}" width="${.8*scale}" height="${.56*scale}" stroke="none" fill="${hue}"/>`;
  }).join(""));
}
export function menuIcon(lib,kind,id=""){
  if(kind==="districts" && lib.patterns[id])return plan(lib.plotLayouts[lib.patterns[id].layout],null,lib.suggestedSecondary?.[lib.patterns[id].layout]);
  if(kind==="plans" && lib.districts[id]){
    const rows=lib.districts[id].split("/");
    return plan(lib.outlines[id]||rows.flatMap((row,j)=>[...row].map((_,i)=>[i,j,0])),rows.join(""));
  }
  if(kind==="types"&&id){
    const type=lib.types.find(t=>t.id===id);
    if(type){
      const h=Math.min(19,5+type.levels[1]),w=Math.min(19,6+type.size[0]/3);
      let d=`M${12-w/2} 22v-${h}h${w}v${h}ZM2 22H22`;
      for(let y=25-h;y<21;y+=4)d+=`M${14-w/2} ${y}h${w-4}`;
      return wrap(`<path d="${d}"/>`);
    }
  }
  if(["stepping","skyline"].includes(kind)&&id){
    const heights={natural:[8,17,11],ascending:[6,11,17],descending:[17,11,6],alternating:[17,6,17],
      podium:[5,16,5],equal:[13,13,13],avenue:[16,7,16],crest:[9,17,9],terraces:[6,11,16],original:[10,10,10]}[id];
    if(heights)return wrap(heights.map((h,i)=>`<rect x="${2+7*i}" y="${21-h}" width="6" height="${h}" fill="#cee4ee"/>`).join(""));
  }
  const exact={depth:"depth",levels:"tower",green:"trees",tree_spacing:"trees",yard_detail:"parts",density:"blocks",
    road:"road",walk:"path",street_detail:"lamp",links:"path",bend:"rotate",rotation:"rotate",height_mix:"blocks",
    boulevard:"road",median:"spine",rise:"roof",detail:"gear",interval:"window","Streets and shared space":"road",reviewed:"camera",districts:"blocks",plans:"map",studies:"camera",types:"building",parts:"parts",around:"park",tools:"gear",
    choices:"fork",changes:"paint",district_fit:"mirror",skyline:"blocks",district_rows:"wall",intensity:"sliders",lift:"height",
    projection:"size",setback:"inset",plaza:"court",parking_ratio:"parking",garage:"car",grade:"steps",stagger:"steps"};
  const match=s=>rules.find(([re])=>re.test(s.toLowerCase()))?.[1];
  const key=(!id&&exact[kind])||exact[id]||match(id)||exact[kind]||match(kind)||"sliders";
  return wrap(`<path d="${glyphs[key]}"/>`);
}
export function decorate(lib,root){
  for(const node of root.querySelectorAll("summary,.control-row > span,.design-actions button,.design-actions a,.control-check,.gpu-picker > label")){
    if(node.querySelector(".menu-icon"))continue;
    const name=node.parentElement.querySelector("input,select")?.name;
    node.insertAdjacentHTML("afterbegin",menuIcon(lib,node.textContent,node.tagName==="SPAN"?name:""));
  }
  for(const select of root.querySelectorAll("select:not([hidden])")){
    if(select.classList.contains("illustrated"))continue;
    select.classList.add("illustrated");
    for(const option of select.options)option.insertAdjacentHTML("afterbegin",menuIcon(lib,select.name||select.dataset.axis||"options",select.closest("#landUse")?option.textContent:option.value));
  }
}
