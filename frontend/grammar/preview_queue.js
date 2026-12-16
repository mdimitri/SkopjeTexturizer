import { bake, unpack } from "./mesh_batches.js";

// Split even a single tower into independent work. The shell carries the panels,
// roof deck and lines. Subsequent packets only contribute fixtures.
function jobsFor(buildings) {
  const shells=[], details=[];
  const total=buildings.reduce((n,b)=>n+b.facade_elements.length,0);
  const size=Math.max(32,Math.min(640,Math.ceil(total/10)));
  for (const b of buildings) {
    const {facade_elements:elements,...body}=b;
    shells.push({shell:true,building:{...body,facade_elements:[]}});
    for(let i=0;i<elements.length;i+=size)
      details.push({shell:false,building:{...body,facade_elements:elements.slice(i,i+size)}});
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
        const worker=new Worker(new URL("./mesh_worker.js",import.meta.url),{type:"module"});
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
          const packets=this.parallel ? results.get(shown) : bake(job);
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
