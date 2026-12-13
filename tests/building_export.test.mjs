import assert from "node:assert/strict";
import test from "node:test";
import { buildingExport } from "../frontend/js/building_export.mjs";

const state = {
  originLat: 41.98, originLon: 21.45,
  cameras: new Map([["view", { filename: "photos/capture.jpg", image_path: "/private/capture.jpg" }]]),
};
const example = {
  id: "osm_42", osm_id: "way/42", tags: { building: "apartments", name: "Скопје" },
  facades: [{ index: 0, texture_url: "/transient", source_camera_ids: ["view"], pieces: [{ v0: 0 }] }],
  facade_elements: [
    { category: "Window", source: "fitted", source_camera_ids: ["view"] },
    { category: "Window", source: "inferred", source_camera_ids: ["old"] },
  ],
};

test("exports traceable geometry and sources without file paths", () => {
  const { filename, data } = buildingExport(state, [example]);
  assert.equal(filename, "way_42.json");
  assert.equal(data.coordinates.origin_lat, state.originLat);
  const [b] = data.buildings;
  assert.equal(b.osm_url, "https://www.openstreetmap.org/way/42");
  assert.deepEqual(b.tags, example.tags);
  assert.deepEqual(b.facades[0].pieces, example.facades[0].pieces);
  assert.deepEqual(b.descriptors.elements_by_source, { fitted: 1, inferred: 1 });
  assert.equal(b.descriptors.elements_by_category.Window, 2);
  assert.deepEqual(b.source_views, [{ id: "old", filename: null }, { id: "view", filename: "capture.jpg" }]);
  assert.doesNotMatch(JSON.stringify(data), /private|transient|photos\//);
  assert.equal(example.facades[0].texture_url, "/transient");
});

test("keeps all requested buildings and never invents OSM references", () => {
  const { data } = buildingExport(state, [example, { id: "demo" }]);
  assert.deepEqual(data.buildings.map(b => b.id), ["osm_42", "demo"]);
  assert.equal(data.buildings[1].osm_url, null);
  assert.throws(() => buildingExport(state, []));
});
