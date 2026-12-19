import { needsMount } from "./novo_mount.js";
import { bake, unpack } from "./mesh_batches.js?v=27";

// Split even a single tower into independent work. The shell carries the panels,
// roof deck and lines. Subsequent packets only contribute fixtures.
// Group inset panes with their enclosing window before dividing a façade into jobs.
// A single repeatable byte per glass vertex controls when the room lights up.
function windowElements(b) {
  const elements=b.facade_elements.slice();
  const lengths=new Map((b.facades || []).map(f=>[f.index,f.length]));
  for(let i=0;i<elements.length;i++){
    const frame=elements[i];
    if(frame.family!=="window")continue;
    let hash=2166136261;
    for(const c of b.id+"/"+frame.id)hash=Math.imul(hash^c.charCodeAt(0),16777619);
    const room=1+((hash^(hash>>>16))>>>0)%255;
    let panes=0;
    // Fitted assets may list panes before their frame, generated ones after.
    if(frame.rectangular)for(const step of [-1,1]){
      for(let j=i+step;elements[j] && Math.abs(j-i)<=16;j+=step){
        const pane=elements[j];
        if(pane.facade_index!==frame.facade_index)break;
        if(pane.family!=="trim")continue;
        const x=Math.abs(pane.u-frame.u)*lengths.get(frame.facade_index);
        const y=Math.abs(pane.v-frame.v)*b.height;
        if(x>frame.width/2 || y>frame.height/2)continue;
        if(pane.width>.12 && pane.height>frame.height*.2 && pane.width<frame.width && pane.height<frame.height){
          elements[j]={...pane,room};
          panes++;
        }
      }
    }
    if(!panes)elements[i]={...frame,room};
  }
  return elements;
}

function jobsFor(buildings) {
  const shells=[], details=[];
  const total=buildings.reduce((n,b)=>n+b.facade_elements.length,0);
  const size=Math.max(32,Math.min(640,Math.ceil(total/10)));
  for (const b of buildings) {
    const {facade_elements,...body}=b;
    const all=windowElements(b);
    const mounts=b.novo||b.surveyWings?all.filter(needsMount):[];
    const elements=mounts.length?all.filter(e=>!needsMount(e)):all;
    shells.push({shell:true,building:{...body,facade_elements:mounts}});
    if(!elements.length)continue;
    // The full panel grid is already baked into the shell. Only fixtures with
    // implicit offsets need it again on the worker side.
    const lean={...body,novo:undefined,novoRoof:undefined,surveyWings:undefined,facades:body.facades.map(({pieces,...face})=>face)};
    for(let i=0;i<elements.length;i+=size){
      const chunk=elements.slice(i,i+size);
      const source=chunk.some(e=>e.surface_offset_m==null && e.mount!=="roof") ? {...body,novo:undefined,novoRoof:undefined,surveyWings:undefined} : lean;
      details.push({shell:false,building:{...source,facade_elements:chunk}});
    }
  }
  return shells.concat(details);
}

export class PreviewQueue {
  constructor() {
    this.pool=[];
    this.limit=Math.max(1,Math.min(12,(navigator.hardwareConcurrency || 4)-2));
    this.parallel=typeof Worker!=="undefined";
  }

  warm(count=this.limit) {
    if(!this.parallel) return;
    try {
      while(this.pool.length<Math.min(this.limit,count)) {
        const worker=new Worker(new URL("./mesh_worker.js?v=27",import.meta.url),{type:"module"});
        const slot={worker,job:null};
        worker.onerror=event=>{
          event.preventDefault();
          worker.terminate();
          this.pool=this.pool.filter(s=>s!==slot);
          this.parallel=false;
        };
        this.pool.push(slot);
      }
    } catch { this.parallel=false; }
  }

  cancel() {
    cancelAnimationFrame(this.frame);
    for(const slot of this.pool) {
      if(slot.job) slot.worker.terminate();
      else slot.worker.onmessage=null;
    }
    this.pool=this.pool.filter(slot=>!slot.job);
  }

  run(buildings, callbacks) {
    this.cancel();
    const jobs=jobsFor(buildings);
    const results=new Map();
    const total=jobs.length;
    let sent=0, shown=0, tick=0;
    const schedule=()=>{
      if (!this.frame) this.frame=requestAnimationFrame(flush);
    };
    const fallback=error=>{
      console.warn("Preview worker unavailable, continuing in frame-sized batches",error);
      this.parallel=false;
      this.cancel();
      this.frame=null;
      results.clear();
      sent=shown;
      schedule();
    };
    const pump=()=>{
      if(!this.parallel) return;
      try {
        this.warm(total);
        if(!this.parallel) {schedule();return;}
        for(const slot of this.pool) {
          if(slot.job || sent>=total || sent-shown>=this.limit*3) continue;
          const index=sent++;
          slot.job=jobs[index];
          slot.worker.onmessage=({data})=>{
            slot.job=null;
            results.set(index,data);
            schedule();
            pump();
          };
          slot.worker.onerror=event=>{event.preventDefault();fallback(event.message);};
          slot.worker.postMessage(slot.job);
        }
      } catch(error) { fallback(error); }
    };
    const flush=()=>{
      this.frame=null;
      const until=performance.now()+7;
      const target=Math.ceil(total*(tick+1)/10);
      try {
        while(shown<target && (!this.parallel || results.has(shown))) {
          const job=jobs[shown];
          let packets=this.parallel ? results.get(shown) : bake(job);
          // An old worker may only know how to bake the plot envelope.
          if((job.building.novo || job.building.surveyWings) && job.shell && !packets.some(p=>p.surveyMesh)){
            packets=bake(job);
            if(!packets.some(p=>p.surveyMesh))throw Error("Survey renderer unavailable. Restart the library.");
          }
          results.delete(shown);
          callbacks.add(unpack(packets,job.building.id),job);
          shown++;
          if(performance.now()>=until) break;
        }
        if(shown>=target) {
          tick=Math.min(10, Math.floor(shown*10/Math.max(1,total)));
          callbacks.progress({step:tick,built:shown,total});
        }
        if(shown>=total) {
          for(const slot of this.pool) slot.worker.onmessage=slot.worker.onerror=null;
          callbacks.done();
          return;
        }
        pump();
        if(!this.parallel || results.has(shown)) schedule();
      } catch(error) {
        this.cancel();
        callbacks.error(error);
      }
    };
    this.frame=null;
    pump();
    if(!this.parallel || !total) schedule();
  }
}
