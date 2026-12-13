/** Work in Leaflet's projected plane so rotating a rectangle preserves right angles. */
export function areaEditor(map, drawn, changed) {
  const handles = L.layerGroup().addTo(map);
  const style = {color: "#1675d1", weight: 2, fillOpacity: .12};
  let layer, kind;
  const points = () => layer.getLatLngs()[0].map(ll => map.project(ll));
  const center = pts => pts.reduce((sum,p) => sum.add(p), L.point(0,0)).divideBy(pts.length);
  const dot = (a,b) => a.x*b.x + a.y*b.y;

  function update(pts) {
    layer.setLatLngs(pts.map(p => map.unproject(p)));
    const b = layer.getBounds();
    const area = {south:b.getSouth(), west:b.getWest(), north:b.getNorth(), east:b.getEast()};
    const ring = layer.getLatLngs()[0];
    const aligned = kind === "rectangle" && ring.every(({lat,lng}) =>
      (lat === area.south || lat === area.north) && (lng === area.west || lng === area.east));
    if (!aligned) {
      area.shape = kind;
      area.polygon = ring.map(({lat,lng}) => [lat,lng]);
    }
    changed(area, kind);
  }

  function handle(pos, role, symbol, title, transform) {
    const size = role === "point" ? 14 : 26;
    const icon = L.divIcon({className:"area-handle area-"+role, html:symbol, iconSize:[size,size]});
    const marker = L.marker(map.unproject(pos), {icon, draggable:true, title, autoPan:true}).addTo(handles);
    let initial;
    marker.on("dragstart", () => { initial = points(); });
    marker.on("drag", () => {
      const next = transform(initial, map.project(marker.getLatLng()));
      if (!next) return;
      update(next);
      refresh(marker);
    });
    marker.on("dragend", () => refresh());
    return marker;
  }

  let markers = [];
  function refresh(active) {
    if (!layer) return;
    const pts = points();
    const c = center(pts);
    const locations = [...pts, c];
    if (kind === "rectangle") {
      const side = pts[0].add(pts[1]).divideBy(2);
      const dir = side.subtract(c);
      locations.push(side.add(dir.multiplyBy(35 / Math.max(1, dir.distanceTo(L.point(0,0))))));
    }
    if (active) {
      markers.forEach((m,i) => { if (m !== active) m.setLatLng(map.unproject(locations[i])); });
      return;
    }
    handles.clearLayers();
    markers = pts.map((p,i) => {
      const m = handle(p,"point","","Drag corner", (original,q) => {
        const next = original.slice();
        next[i] = q;
        if (kind === "rectangle") {
          const fixed = original[(i+2)%4];
          for (const j of [(i+1)%4,(i+3)%4]) {
            const axis = original[j].subtract(fixed);
            const ratio = dot(q.subtract(fixed),axis) / dot(axis,axis);
            if (!Number.isFinite(ratio) || ratio*fixed.distanceTo(original[j]) < 4) return;
            next[j] = fixed.add(axis.multiplyBy(ratio));
          }
        }
        return next;
      });
      if (kind === "polygon") m.on("contextmenu", () => {
        const next = points();
        if (next.length > 3) { next.splice(i,1); update(next); refresh(); }
      });
      return m;
    });
    markers.push(handle(c,"move","&#10021;","Move area", (original,q) => {
      const delta = q.subtract(center(original));
      return original.map(p => p.add(delta));
    }));
    if (kind === "rectangle") {
      markers.push(handle(locations.at(-1),"rotate","&#8635;","Rotate rectangle", (original,q) => {
        const pivot = center(original);
        const dir = original[0].add(original[1]).divideBy(2).subtract(pivot);
        const angle = Math.atan2(q.y-pivot.y,q.x-pivot.x) - Math.atan2(dir.y,dir.x);
        const cos = Math.cos(angle), sin = Math.sin(angle);
        return original.map(p => {
          const v = p.subtract(pivot);
          return pivot.add(L.point(v.x*cos-v.y*sin,v.x*sin+v.y*cos));
        });
      }));
    }
  }

  function select(bounds, zoom = true) {
    drawn.clearLayers();
    handles.clearLayers();
    layer = null;
    if (!bounds) { changed(null); return; }
    kind = bounds.shape || (bounds.polygon ? "polygon" : "rectangle");
    const {south:s,west:w,north:n,east:e} = bounds;
    layer = L.polygon(bounds.polygon || [[n,w],[n,e],[s,e],[s,w]],style).addTo(drawn);
    if (kind === "polygon") layer.on("click", ev => {
      const pts = points();
      const p = map.project(ev.latlng);
      const distances = pts.map((a,i) => L.LineUtil.pointToSegmentDistance(p,a,pts[(i+1)%pts.length]));
      const distance = Math.min(...distances);
      if (distance > 10 || pts.length >= 1000) return;
      pts.splice(distances.indexOf(distance)+1,0,p);
      update(pts);
      refresh();
    });
    if (zoom) map.fitBounds(layer.getBounds(), {padding:[52,52]});
    changed(bounds, kind);
    refresh();
  }

  map.on("zoomend", () => refresh());
  map.on(L.Draw.Event.DRAWSTART, () => { handles.clearLayers(); });
  map.on(L.Draw.Event.DRAWSTOP, () => refresh());
  map.on(L.Draw.Event.CREATED, ev => {
    const b = ev.layer.getBounds();
    const area = {south:b.getSouth(),west:b.getWest(),north:b.getNorth(),east:b.getEast()};
    if (ev.layerType === "polygon") {
      area.polygon = ev.layer.getLatLngs()[0].map(p => [p.lat,p.lng]);
      area.shape = "polygon";
    }
    select(area,false);
  });
  return select;
}
