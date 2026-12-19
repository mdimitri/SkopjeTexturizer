// Vertical drag on the whole tile. The original range remains responsible for
// clamping, step rounding, workspace storage and the debounced preview.
export function verticalControl(source, title, unit, copies) {
  const tile = document.createElement("div");
  tile.className = "vertical-control";
  tile.setAttribute("role","slider");
  tile.tabIndex = 0;
  tile.dataset.field = source.name;
  const row = source.closest(".control-row");
  row.hidden = true;
  const name = row.querySelector("span").textContent;
  tile.title = name + " · Drag up or down. Shift for finer changes. Arrow keys for one step.";
  tile.setAttribute("aria-label", name);
  tile.setAttribute("aria-orientation","vertical");
  tile.setAttribute("aria-valuemin",source.min);
  tile.setAttribute("aria-valuemax",source.max);
  const caption = document.createElement("span");
  caption.textContent = title;
  const readout = document.createElement("strong");
  const rail = document.createElement("i");
  tile.append(row.querySelector(".menu-icon").cloneNode(true),caption,readout,rail);
  let min, max;
  const step = +source.step;
  copies.push(() => {
    min=+source.min;
    max=+source.max;
    tile.setAttribute("aria-valuemin",min);
    tile.setAttribute("aria-valuemax",max);
    const value = source.value;
    readout.textContent = value + unit;
    tile.setAttribute("aria-valuenow",value);
    tile.setAttribute("aria-valuetext",readout.textContent);
    tile.setAttribute("aria-disabled",String(source.disabled));
    rail.style.setProperty("--amount", ((+value-min)/Math.max(step,max-min)*100)+"%");
  });
  function set(value) {
    const previous = source.value;
    source.value = String(value);
    if (source.value !== previous) source.dispatchEvent(new Event("input",{bubbles:true}));
  }
  let drag;
  tile.onpointerdown = e => {
    if (e.button !== 0 || drag || source.disabled) return;
    tile.setPointerCapture(e.pointerId);
    tile.focus({preventScroll:true});
    drag = {id:e.pointerId, y:e.clientY, start:+source.value, value:+source.value};
    tile.classList.add("dragging");
  };
  tile.onpointermove = e => {
    if (e.pointerId !== drag?.id) return;
    const rate = Math.max(step/12,(max-min)/160) / (e.shiftKey ? 5 : 1);
    drag.value = Math.max(min, Math.min(max,drag.value + (drag.y-e.clientY)*rate));
    drag.y = e.clientY;
    set(drag.value);
  };
  tile.onlostpointercapture = () => {
    drag = null;
    tile.classList.remove("dragging");
  };
  tile.onkeydown = e => {
    if (source.disabled) return;
    if (drag && e.key === "Escape") {
      e.preventDefault();
      tile.releasePointerCapture(drag.id);
      set(drag.start);
      return;
    }
    const keys = {ArrowUp:1,ArrowRight:1,ArrowLeft:-1,ArrowDown:-1,PageUp:10,PageDown:-10};
    if (e.key === "Home") set(min);
    else if (e.key === "End") set(max);
    else if (Object.hasOwn(keys,e.key)) set(+source.value + step*keys[e.key]);
    else return;
    e.preventDefault();
  };
  return tile;
}
