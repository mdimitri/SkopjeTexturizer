/** Shared low-poly recipes used by the viewer and the JPEG atlas renderer. */
const box = (parts, x, y, z, w, h, d, slot = "body", rotation = [0, 0, 0]) => {
  parts.push({ kind: "box", position: [x, y, z], size: [w, h, d], slot, rotation });
};
const cylinder = (parts, x, y, z, radius, height, slot = "metal", radial = 6, rotation = [0, 0, 0]) => {
  parts.push({ kind: "cylinder", position: [x, y, z], radius, height, radial_segments: radial, slot, rotation });
};

export function buildAssetParts(asset) {
  const w = Math.max(0.08, Number(asset.width) || 1);
  const h = Math.max(0.08, Number(asset.height) || 1);
  const d = Math.max(0.06, Number(asset.depth) || 0.2);
  const v = Math.max(1, Number(asset.variant) || 1);
  const style = v - 1;
  const label = String(asset.category || "").toLowerCase();
  const p = [];

  if (asset.family === "window") {
    const t = Math.max(0.025, w * (0.038 + (style % 4) * 0.006));
    box(p, 0, -h / 2 + t / 2, 0, w, t, d, "trim");
    box(p, 0, h / 2 - t / 2, 0, w, t, d, "trim");
    box(p, -w / 2 + t / 2, 0, 0, t, h, d, "trim");
    box(p, w / 2 - t / 2, 0, 0, t, h, d, "trim");
    box(p, 0, 0, -d * 0.22, w - 2 * t, h - 2 * t, d * 0.38, "glass");
    box(p, 0, -h / 2 - t * 0.8, d * 0.12, w + t * 1.4, t * 1.1, d * 1.25, "body");
    if (label.includes("bay") || label.includes("bow") || label.includes("oriel") || label.includes("corner")) {
      box(p, -w * 0.44, 0, d * 0.22, w * 0.12, h * 0.94, d * 0.78, "trim", [0, -0.52, 0]);
      box(p, w * 0.44, 0, d * 0.22, w * 0.12, h * 0.94, d * 0.78, "trim", [0, 0.52, 0]);
      box(p, 0, h * 0.48, d * 0.22, w * 1.12, t, d * 0.82, "body");
    }
    const cols = 1 + style % 4;
    const rows = 1 + Math.floor(style / 3) % 3;
    for (let i = 1; i < cols; i++) box(p, -w / 2 + (w * i) / cols, 0, d * 0.28, t * 0.45, h - 2 * t, t * 0.36, "trim");
    for (let i = 1; i < rows; i++) box(p, 0, -h / 2 + (h * i) / rows, d * 0.28, w - 2 * t, t * 0.45, t * 0.36, "trim");
    if (label.includes("arch") || label.includes("rose") || label.includes("oculus")) {
      cylinder(p, 0, h * 0.22, d * 0.20, Math.min(w, h) * 0.31, t * 0.9, "trim", 8);
    }
    if (label.includes("shutter") || label.includes("louver") || label.includes("jalousie")) {
      for (let i = 0; i < 5; i++) box(p, 0, -h * 0.32 + i * h * 0.16, d * 0.34, w * 0.66, t * 0.5, t * 0.5, "body", [-0.12, 0, 0]);
    }
  } else if (asset.family === "door") {
    const t = Math.max(0.035, w * 0.065);
    box(p, -w / 2 + t / 2, 0, 0, t, h, d, "trim");
    box(p, w / 2 - t / 2, 0, 0, t, h, d, "trim");
    box(p, 0, h / 2 - t / 2, 0, w, t, d, "trim");
    box(p, 0, 0, -d * 0.20, w - 2 * t, h - t, d * 0.46, "body");
    box(p, 0, -h * 0.02, d * 0.10, w * 0.50, h * 0.31, d * 0.045, "trim");
    box(p, 0, -h * 0.34, d * 0.10, w * 0.50, h * 0.23, d * 0.045, "trim");
    cylinder(p, w * 0.28, -h * 0.04, d * 0.30, Math.max(0.02, w * 0.028), w * 0.04, "metal", 6, [Math.PI / 2, 0, 0]);
    if (label.includes("arch")) cylinder(p, 0, h * 0.45, 0, w * 0.48, t * 1.1, "trim", 8, [0, 0, Math.PI / 2]);
  } else if (asset.family === "projection") {
    const is_room = /veranda|porch|portico|loggia|pergola|sunroom|colonnade|arcade/.test(label);
    box(p, 0, -h * 0.38, d * 0.22, w, h * 0.14, d, "body");
    const railY = is_room ? -h * 0.05 : h * 0.20;
    box(p, 0, railY + h * 0.23, d * 0.78, w, h * 0.055, d * 0.08, "metal");
    box(p, -w * 0.48, railY, d * 0.46, w * 0.045, h * 0.50, d * 0.62, "metal");
    box(p, w * 0.48, railY, d * 0.46, w * 0.045, h * 0.50, d * 0.62, "metal");
    const posts = 3 + style % 6;
    for (let i = 0; i < posts; i++) {
      const x = -w * 0.44 + (i * w * 0.88) / Math.max(1, posts - 1);
      box(p, x, railY, d * 0.78, w * 0.025, h * 0.44, d * 0.045, "metal");
    }
    if (is_room) {
      box(p, 0, h * 0.40, d * 0.32, w * 1.05, h * 0.10, d * 1.1, "roof");
      const columns = label.includes("colonnade") || label.includes("portico") ? 4 : 2;
      for (let i = 0; i < columns; i++) {
        const x = -w * 0.42 + i * (w * 0.84) / Math.max(1, columns - 1);
        cylinder(p, x, 0, d * 0.68, w * 0.035, h * 0.78, "trim", 6);
      }
    }
    if (label.includes("stair") || label.includes("escape")) {
      for (let i = 0; i < 6; i++) box(p, -w * 0.38 + i * w * 0.12, -h * 0.32 + i * h * 0.10, d * 0.82, w * 0.18, h * 0.045, d * 0.38, "metal");
    }
    if (label.includes("spiral")) cylinder(p, 0, 0, d * 0.8, w * 0.045, h, "metal", 6);
  } else if (asset.family === "shade") {
    const louver = /louver|brise|fin|sunscreen|screen|shutter|lattice/.test(label);
    if (louver) {
      const n = 4 + style % 7;
      for (let i = 0; i < n; i++) {
        const x = -w * 0.46 + i * w * 0.92 / Math.max(1, n - 1);
        box(p, x, 0, d * 0.28, w * 0.045, h, d * 0.34, i % 2 ? "body" : "trim", [0, 0, (style % 3 - 1) * 0.12]);
      }
      box(p, 0, h * 0.48, d * 0.24, w * 1.08, h * 0.055, d * 0.10, "metal");
      box(p, 0, -h * 0.48, d * 0.24, w * 1.08, h * 0.055, d * 0.10, "metal");
    } else {
      box(p, 0, h * 0.24, d * 0.25, w, h * 0.12, d * 0.74, "body", [-0.12 - (style % 4) * 0.06, 0, 0]);
      box(p, 0, -h * 0.24, d * 0.58, w, h * 0.48, d * 0.12, "trim");
      const stripes = 3 + style % 6;
      for (let i = 0; i < stripes; i++) box(p, -w * 0.44 + i * w * 0.88 / Math.max(1, stripes - 1), -h * 0.24, d * 0.65, w * 0.035, h * 0.48, d * 0.05, "body");
      for (const x of [-w * 0.42, w * 0.42]) box(p, x, -h * 0.24, d * 0.20, w * 0.035, h * 0.58, d * 0.035, "metal");
    }
  } else if (asset.family === "roofline") {
    if (/gutter|scupper|conductor/.test(label)) {
      box(p, 0, h * 0.12, d * 0.12, w, h * 0.18, d * 0.60, "metal");
      if (/downspout/.test(label)) cylinder(p, w * 0.39, -h * 0.24, d * 0.28, w * 0.045, h * 0.92, "metal", 6);
      if (/conductor/.test(label)) box(p, 0, -h * 0.25, d * 0.20, w * 0.42, h * 0.40, d * 0.30, "trim");
    } else if (/ridge|crest|finial|dormer|gable|roof tile|standing-seam/.test(label)) {
      box(p, 0, -h * 0.22, 0, w, h * 0.36, d, "roof");
      const ribs = 3 + style % 7;
      for (let i = 0; i < ribs; i++) {
        const x = -w * 0.46 + i * w * 0.92 / Math.max(1, ribs - 1);
        box(p, x, h * 0.02, 0, w * 0.035, h * 0.45, d * 0.82, "trim");
      }
      box(p, 0, h * 0.25, 0, w * 1.04, h * 0.08, d * 0.18, "body");
      if (/finial|crest/.test(label)) cylinder(p, 0, h * 0.43, 0, Math.min(w, h) * 0.12, h * 0.32, "trim", 6);
    } else {
      box(p, 0, h * 0.28, 0, w, h * 0.28, d, "body");
      box(p, 0, h * 0.02, 0, w * 0.88, h * 0.18, d * 0.82, "trim");
      const blocks = 4 + style % 6;
      for (let i = 0; i < blocks; i++) box(p, -w * 0.42 + i * w * 0.84 / Math.max(1, blocks - 1), -h * 0.27, 0, w * 0.035, h * 0.72, d * 0.62, "body");
    }
  } else if (asset.family === "trim") {
    const vertical = /pilaster|column|pier|quoin|corner|baluster/.test(label);
    if (vertical) {
      box(p, 0, 0, 0, w * 0.52, h * 0.82, d, "body");
      box(p, 0, h * 0.43, d * 0.08, w * 0.82, h * 0.10, d * 1.22, "trim");
      box(p, 0, -h * 0.43, d * 0.08, w * 0.82, h * 0.10, d * 1.22, "trim");
      if (/column|pilaster/.test(label)) {
        const flutes = 3 + style % 6;
        for (let i = 0; i < flutes; i++) cylinder(p, -w * 0.20 + i * w * 0.40 / Math.max(1, flutes - 1), 0, d * 0.52, w * 0.025, h * 0.76, "trim", 6);
      }
    } else if (/bracket|corbel|console/.test(label)) {
      box(p, 0, h * 0.31, 0, w, h * 0.18, d, "trim");
      const n = 2 + style % 6;
      for (let i = 0; i < n; i++) {
        const x = -w * 0.42 + i * w * 0.84 / Math.max(1, n - 1);
        box(p, x, -h * 0.12, d * 0.08, w * 0.12, h * 0.48, d * 0.34, "body");
      }
    } else {
      box(p, 0, 0, 0, w, h * 0.50, d, "body");
      box(p, 0, h * 0.34, d * 0.12, w * 1.08, h * 0.13, d * 1.22, "trim");
      box(p, 0, -h * 0.34, d * 0.12, w * 1.05, h * 0.11, d * 1.18, "trim");
      const panels = 2 + style % 5;
      for (let i = 0; i < panels; i++) box(p, -w * 0.42 + i * w * 0.84 / Math.max(1, panels - 1), 0, d * 0.55, w * 0.026, h * 0.42, d * 0.03, "trim");
    }
    if (/arch|archivolt|voussoir|pediment|keystone/.test(label)) {
      cylinder(p, 0, h * 0.18, d * 0.2, Math.min(w, h) * 0.38, w * 0.06, "trim", 8);
    }
  } else {
    if (/antenna|aerial|lightning rod/.test(label)) {
      cylinder(p, 0, 0, 0, w * 0.045, h, "metal", 6);
      for (let i = 0; i < 3 + style % 5; i++) box(p, 0, -h * 0.34 + i * h * 0.18, 0, w * (0.38 + (i % 2) * 0.16), h * 0.025, h * 0.025, "metal");
    } else if (/dish/.test(label)) {
      cylinder(p, 0, h * 0.12, d * 0.24, w * 0.42, h * 0.20, "body", 8, [0.3, 0, 0]);
      cylinder(p, 0, -h * 0.28, 0, w * 0.04, h * 0.5, "metal", 6);
    } else if (/lantern|sconce|floodlight/.test(label)) {
      box(p, 0, 0, 0, w * 0.52, h * 0.55, d * 0.55, "glass");
      box(p, 0, h * 0.32, 0, w * 0.72, h * 0.12, d * 0.72, "metal");
      box(p, 0, -h * 0.32, 0, w * 0.72, h * 0.12, d * 0.72, "metal");
      cylinder(p, 0, h * 0.05, -d * 0.44, w * 0.035, d * 0.75, "metal", 6, [Math.PI / 2, 0, 0]);
    } else if (/flower box|planter/.test(label)) {
      box(p, 0, -h * 0.15, 0, w, h * 0.42, d, "body");
      for (let i = 0; i < 5; i++) cylinder(p, -w * 0.38 + i * w * 0.19, h * 0.25 + (i % 2) * h * 0.08, 0, w * 0.08, h * 0.42, "roof", 5);
    } else if (/trellis|espalier/.test(label)) {
      const n = 3 + style % 6;
      for (let i = 0; i < n; i++) {
        box(p, -w * 0.46 + i * w * 0.92 / Math.max(1, n - 1), 0, 0, w * 0.035, h, d * 0.10, "metal");
        box(p, 0, -h * 0.45 + i * h * 0.90 / Math.max(1, n - 1), 0, w, h * 0.035, d * 0.10, "metal");
      }
    } else {
      box(p, 0, 0, 0, w * 0.88, h * 0.76, d * 0.68, "body");
      box(p, 0, 0, d * 0.37, w * 0.66, h * 0.45, d * 0.08, "trim");
      if (/grille|vent|screen/.test(label)) {
        const bars = 3 + style % 6;
        for (let i = 0; i < bars; i++) box(p, -w * 0.28 + i * w * 0.56 / Math.max(1, bars - 1), 0, d * 0.44, w * 0.025, h * 0.6, d * 0.035, "metal");
      }
      if (/camera|meter|cabinet|intercom|mail|plaque|sign|button/.test(label)) cylinder(p, w * 0.25, -h * 0.22, d * 0.44, w * 0.035, h * 0.06, "metal", 6);
    }
  }
  return p;
}

function colorNumber(rgb) {
  return ((Number(rgb?.[0] ?? 190) & 255) << 16) | ((Number(rgb?.[1] ?? 185) & 255) << 8) | (Number(rgb?.[2] ?? 176) & 255);
}
function tint(rgb, amount) { return rgb.map((v) => Math.round(v + (255 - v) * amount)); }

export function createFacadeAssetMesh(THREE, placement, buildingId) {
  const root = new THREE.Group();
  root.userData.buildingId = buildingId;
  root.userData.elementId = placement.id;
  const slots = {
    body: colorNumber(placement.color_rgb || [190, 185, 176]),
    roof: colorNumber(tint(placement.color_rgb || [190, 185, 176], 0.10)),
    trim: colorNumber(tint(placement.color_rgb || [190, 185, 176], 0.32)),
    glass: 0x31536b,
    metal: 0x454d55,
  };
  const asset = { ...placement, width: placement.width, height: placement.height, depth: placement.depth };
  for (const part of buildAssetParts(asset)) {
    let geometry;
    if (part.kind === "cylinder") {
      geometry = new THREE.CylinderGeometry(part.radius, part.radius, part.height, part.radial_segments);
    } else {
      geometry = new THREE.BoxGeometry(...part.size);
    }
    const material = new THREE.MeshStandardMaterial({
      color: slots[part.slot] ?? slots.body,
      roughness: part.slot === "glass" ? 0.34 : 0.78,
      metalness: part.slot === "metal" ? 0.55 : 0.04,
    });
    const mesh = new THREE.Mesh(geometry, material);
    mesh.position.set(...part.position);
    mesh.rotation.set(...(part.rotation || [0, 0, 0]));
    mesh.userData.buildingId = buildingId;
    mesh.userData.elementId = placement.id;
    root.add(mesh);
  }
  return root;
}

export function rgbToHex(rgb) {
  return `#${(colorNumber(rgb) >>> 0).toString(16).padStart(6, "0")}`;
}
