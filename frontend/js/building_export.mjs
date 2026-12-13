/** Portable building records. Keep workspace IDs alongside typed OSM references. */
function counts(items, field) {
  const values = new Map();
  for (const item of items) {
    const key = item[field] || "unknown";
    values.set(key, (values.get(key) || 0) + 1);
  }
  return Object.fromEntries(values);
}

export function buildingRecord(b, state) {
  const { atlas_url, facades = [], facade_elements = [], ...building } = b;
  const osm = /^(way|relation|node)\/(\d+)$/.exec(b.osm_id || "");
  const sources = new Set();
  for (const face of facades) {
    for (const id of face.source_camera_ids || []) sources.add(id);
    for (const section of face.relief_sections || []) {
      for (const id of section.source_camera_ids || []) sources.add(id);
    }
    for (const span of face.roof_spans || []) sources.add(span.source_camera_id);
    if (face.cross_roof_camera) sources.add(face.cross_roof_camera);
  }
  for (const element of facade_elements) {
    for (const id of element.source_camera_ids || []) sources.add(id);
  }
  return {
    ...building,
    osm_url: osm ? "https://www.openstreetmap.org/" + b.osm_id : null,
    descriptors: {
      building_type: b.tags?.building ?? null,
      facade_count: facades.length,
      elements_by_category: counts(facade_elements, "category"),
      elements_by_source: counts(facade_elements, "source"),
    },
    source_views: [...sources].filter(Boolean).sort().map(id => ({
      id, filename: state.cameras.get(id)?.filename?.split(/[\\/]/).pop() || null,
    })),
    // Exclude temporary viewer URLs. All wall, roof and placement data stays inline.
    facades: facades.map(face => Object.fromEntries(
      Object.entries(face).filter(([key]) => !key.endsWith("_url"))
    )),
    facade_elements,
  };
}

export function buildingExport(state, buildings) {
  if (!buildings.length) throw new Error("Choose at least one building to export.");
  const single = buildings.length === 1 ? buildings[0] : null;
  const name = single ? (single.osm_id || single.id).replace(/[^a-zA-Z0-9_-]/g, "_") : "buildings";
  const data = {
    schema: "SkopjeTexturizer/buildings/v1",
    exported_at: new Date().toISOString(),
    attribution: "© OpenStreetMap contributors, https://www.openstreetmap.org/copyright",
    coordinates: {
      geographic: "WGS84 [latitude, longitude] in degrees",
      local: "Equirectangular [x east, z north] in metres, y up",
      origin_lat: state.originLat, origin_lon: state.originLon, earth_radius_m: 6378137,
      facade_uv: "u runs from p0 to p1, v runs from ground to roof",
    },
    buildings: buildings.map(b => buildingRecord(b, state)),
  };
  return { filename: name + ".json", data };
}
