import {optionLabels,optionQuery,optionCamera} from "./option_views.js";

export async function familyRenderer() {
  const {Stage} = await import('/static/grammar/stage.js');
  const T = await import('three');
  const host = document.createElement("div");
  host.className = "reference-studio";
  const canvas = document.createElement("canvas");
  host.append(canvas);
  document.body.append(host);
  const stage = new Stage(canvas, null);
  stage.queue.limit=2;
  const v = stage.viewer;
  cancelAnimationFrame(v.animationFrame);
  stage.resizeObserver.disconnect();
  v.renderer.setSize(256,256);
  const camera = new T.OrthographicCamera(-1,1,1,-1,.1,5000);
  return async (id,kind="types") => {
    const option=Object.hasOwn(optionLabels,kind);
    const plan = !option && kind !== "types";
    const query = option ? optionQuery(kind,id) : new URLSearchParams({type:plan?"plaza_attic_tower_axial":id, seed:1, amenity:'off'});
    if (plan) {
      query.set(kind==="plans"?"district":"pattern",id);
      query.set("simplified","true");
      query.set("street_detail","0");
      query.set("levels","6");
    }
    const response = await fetch('/api/grammar/preview?'+query);
    if (!response.ok) throw Error(response.statusText);
    const {buildings,summary} = await response.json();
    await new Promise((onComplete,onError) =>
      stage.show(buildings,plan || kind==="access"?summary.site:null,{on:false},{onComplete,onError}));
    stage.environment.visible = false;
    v.scene.background = new T.Color(0xf0f4f5);
    v.scene.fog = null;
    const bounds = new T.Box3().setFromObject(v.buildingsRoot,true);
    if(plan && stage.site)bounds.expandByObject(stage.site,true);
    const center = bounds.getCenter(new T.Vector3());
    camera.position.copy(center).add(plan ? new T.Vector3(-480,1050,600) : new T.Vector3(-540,440,850));
    camera.lookAt(center);
    camera.updateMatrixWorld();
    const box = bounds.applyMatrix4(camera.matrixWorldInverse);
    const span = Math.max(box.max.x-box.min.x,box.max.y-box.min.y)*.54;
    camera.left = camera.bottom = -span;
    camera.right = camera.top = span;
    camera.updateProjectionMatrix();
    v.renderer.render(v.scene,option ? optionCamera(stage,buildings,kind,query) : camera);
    const small = document.createElement('canvas');
    small.width = small.height = 144;
    const ctx = small.getContext('2d');
    ctx.imageSmoothingQuality='high';
    ctx.drawImage(canvas,0,0,144,144);
    return small.toDataURL('image/webp',.94);
  };
}

async function reviewRenderer() {
  const {WebGLRenderer} = await import("three");
  const {fitScene} = await import("./fit_scene.js?v=15");
  const renderer = new WebGLRenderer({antialias:true});
  renderer.setSize(144,144);
  renderer.setClearColor(0xf0f4f5);
  return async id => {
    const response = await fetch("/atlas/fit-library/" + encodeURIComponent(id));
    if (!response.ok) throw Error(response.statusText);
    const {geometry, parts} = await response.json();
    const camera = {...geometry.camera, width:144, height:144};
    const view = fitScene(renderer.domElement, {...geometry, camera}, () => {}, renderer);
    try {
      view.build(parts);
      view.focus();
      return renderer.domElement.toDataURL("image/webp",.94);
    } finally {
      view.dispose();
    }
  };
}

// A single queue limits GPU work to visible rows. Each renderer is shared across its catalog.
export function portraits(list,selector="[data-portrait]") {
  const pending = new Set();
  const cache = new Map();
  let active = false, family, review;
  const observer = new IntersectionObserver(entries => {
    for (const {target, isIntersecting} of entries) {
      if (isIntersecting) pending.add(target);
      else pending.delete(target);
    }
    drain();
  }, {root:list, rootMargin:"80px"});

  async function drain() {
    if (active) return;
    active = true;
    while (pending.size) {
      const row = pending.values().next().value;
      pending.delete(row);
      if (!row.isConnected || !row.offsetHeight) continue;
      const [kind,id] = (row.dataset.reference || row.dataset.go).split("/");
      const key = row.dataset.portrait;
      try {
        let url = cache.get(key);
        if (!url) {
          const render = kind !== "reviewed"
            ? (family ??= await familyRenderer())
            : (review ??= await reviewRenderer());
          url = await render(id,kind);
          if (cache.size >= 300) cache.delete(cache.keys().next().value);
          cache.set(key,url);
        }
        if(!row.isConnected || row.dataset.portrait!==key)continue;
        const img = new Image(56,56);
        img.alt = "";
        img.className = "portrait";
        img.src = url;
        row.firstElementChild.replaceWith(img);
        observer.unobserve(row);
      } catch (error) {
        // Keep the generic icon usable if a model is temporarily unavailable.
        console.warn("Could not draw library portrait", key, error);
      }
    }
    active = false;
  }

  list.addEventListener("error", event => {
    const img = event.target;
    if (!img.matches("img[data-static]") || !img.parentElement?.matches(selector)) return;
    const row = img.parentElement;
    img.remove();
    observer.observe(row);
  }, true);

  return function observeRows() {
    pending.clear();
    observer.disconnect();
    for (const row of list.querySelectorAll(selector)) {
      if (!row.querySelector("img")) observer.observe(row);
    }
  };
}
