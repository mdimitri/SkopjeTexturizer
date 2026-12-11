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
  const shapeCode = Math.abs(Number(asset.shape_code) || 0);
  const style = v - 1 + shapeCode;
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
    // The opening mechanism determines the major frame divisions. Variant
    // numbers only change details within that recognizable construction.
    const cols = /paired casement/.test(label) ? 2
      : /horizontal sliding/.test(label) ? 2
      : /folding window/.test(label) ? 3 + v % 3
      : /casement/.test(label) ? 2
      : /tilt-turn/.test(label) ? 1
      : /ribbon|clerestory/.test(label) ? 3 + v % 4
      : /fixed-light|single-hung|double-hung|awning window|hopper window|pivot window|vertical sliding/.test(label) ? 1
      : 1 + style % 4;
    const rows = /single-hung|double-hung|vertical sliding/.test(label) ? 2
      : /fixed-light|casement|tilt-turn|awning window|hopper window|pivot window|horizontal sliding/.test(label) ? 1
      : 1 + Math.floor(style / 3) % 3;
    for (let i = 1; i < cols; i++) box(p, -w / 2 + (w * i) / cols, 0, d * 0.28, t * 0.45, h - 2 * t, t * 0.36, "trim");
    for (let i = 1; i < rows; i++) box(p, 0, -h / 2 + (h * i) / rows, d * 0.28, w - 2 * t, t * 0.45, t * 0.36, "trim");
    if (label === "rectangular fixed-light window") {
      // Fixed glazing can have decorative muntins; none of these imply an
      // operable sash. Each variant has a different visible division pattern.
      const verticalBars = (v - 1) % 5;
      const horizontalBars = Math.floor((v - 1) / 5);
      for (let i = 1; i <= verticalBars; i++) {
        const x = -w / 2 + w * i / (verticalBars + 1);
        box(p, x, 0, d * 0.27, t * 0.36, h - 2 * t, t * 0.36, "trim");
      }
      if (horizontalBars) box(p, 0, 0, d * 0.27, w - 2 * t, t * 0.36, t * 0.36, "trim");
    }
    if (/^(single|double)-hung sash window$/.test(label)) {
      // Two framed sashes overlap at the meeting rail. The fixed upper sash
      // of a single-hung window has no lift; both sashes of a double-hung
      // window have a lift. Muntin arrangements identify the ten variants.
      const sashW = w - 2.4 * t;
      const sashH = (h - 2.8 * t) / 2;
      const bar = t * 0.42;
      for (const sign of [-1, 1]) {
        const cy = sign * sashH * 0.52;
        const z = sign < 0 ? d * 0.29 : d * 0.14;
        for (const x of [-sashW / 2, sashW / 2]) box(p, x, cy, z, bar, sashH, bar, "trim");
        for (const y of [-sashH / 2, sashH / 2]) box(p, 0, cy + y, z, sashW, bar, bar, "trim");
        const bars = (v - 1) % 5;
        for (let i = 1; i <= bars; i++) {
          const x = -sashW / 2 + i * sashW / (bars + 1);
          box(p, x, cy, z + bar * 0.5, bar * 0.45, sashH - bar, bar * 0.35, "trim");
        }
        if (v > 5) box(p, 0, cy, z + bar * 0.5, sashW - bar, bar * 0.45, bar * 0.35, "trim");
        if (sign < 0 || label.startsWith("double")) {
          box(p, 0, cy - sign * sashH * 0.38, z + bar, w * 0.12, bar * 0.45, bar * 0.7, "metal");
        }
      }
    }
    if (label === "casement window") {
      // Two side-hinged leaves, each with its own frame and handle.
      // Five vertical muntin patterns, repeated with a horizontal transom,
      // provide ten distinct configurations without changing the window type.
      const leafW = (w - 3 * t) / 2;
      const leafH = h - 2.8 * t;
      const bar = t * 0.42;
      for (const sign of [-1, 1]) {
        const cx = sign * (leafW / 2 + t * 0.25);
        const z = d * 0.31;
        for (const x of [-leafW / 2, leafW / 2]) box(p, cx + x, 0, z, bar, leafH, bar, "trim");
        for (const y of [-leafH / 2, leafH / 2]) box(p, cx, y, z, leafW, bar, bar, "trim");
        for (let i = 1; i <= (v - 1) % 5; i++) {
          const x = -leafW / 2 + i * leafW / (((v - 1) % 5) + 1);
          box(p, cx + x, 0, z + bar * 0.4, bar * 0.38, leafH - bar, bar * 0.4, "trim");
        }
        if (v > 5) box(p, cx, 0, z + bar * 0.4, leafW - bar, bar * 0.38, bar * 0.4, "trim");
        box(p, cx - sign * leafW * 0.37, 0, z + bar, bar * 0.6, leafH * 0.10, bar * 0.6, "metal");
        for (const y of [-leafH * 0.32, leafH * 0.32]) {
          box(p, cx + sign * leafW * 0.48, y, z + bar * 0.6, bar * 0.65, leafH * 0.06, bar * 0.65, "metal");
        }
      }
    }
    if (/^(tilt-turn|awning|hopper|pivot) window$/.test(label)) {
      const leafW = w - 2.8 * t;
      const leafH = h - 2.8 * t;
      const bar = t * 0.48;
      const z = d * 0.31;
      for (const x of [-leafW / 2, leafW / 2]) box(p, x, 0, z, bar, leafH, bar, "trim");
      for (const y of [-leafH / 2, leafH / 2]) box(p, 0, y, z, leafW, bar, bar, "trim");
      const verticalBars = (v - 1) % 5;
      for (let i = 1; i <= verticalBars; i++) {
        const x = -leafW / 2 + i * leafW / (verticalBars + 1);
        box(p, x, 0, z + bar * 0.4, bar * 0.4, leafH - bar, bar * 0.4, "trim");
      }
      if (v > 5) box(p, 0, 0, z + bar * 0.4, leafW - bar, bar * 0.4, bar * 0.4, "trim");
      if (label === "tilt-turn window") {
        box(p, leafW * 0.42, 0, z + bar, bar * 0.6, leafH * 0.13, bar * 0.6, "metal");
        for (const y of [-leafH * 0.33, leafH * 0.33]) box(p, -leafW * 0.48, y, z, bar * 0.7, leafH * 0.07, bar * 0.7, "metal");
        box(p, 0, -leafH * 0.48, z, leafW * 0.12, bar * 0.7, bar * 0.7, "metal");
      } else if (label === "pivot window") {
        for (const x of [-leafW * 0.49, leafW * 0.49]) box(p, x, 0, z, bar * 0.9, leafH * 0.10, bar, "metal");
      } else {
        const hingeY = (label === "awning window" ? 1 : -1) * leafH * 0.48;
        for (const x of [-leafW * 0.33, leafW * 0.33]) box(p, x, hingeY, z, leafW * 0.10, bar * 0.8, bar * 0.8, "metal");
        box(p, 0, -hingeY * 0.82, z + bar, leafW * 0.12, bar * 0.6, bar * 0.8, "metal");
      }
    }
    if (label.includes("arch") || label.includes("rose") || label.includes("oculus")) {
      cylinder(p, 0, h * 0.22, d * 0.20, Math.min(w, h) * 0.31, t * 0.9, "trim", 8);
    }
    if (label.includes("shutter") || label.includes("louver") || label.includes("jalousie") || label.includes("lattice")) {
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
    const is_room = /veranda|porch|portico|loggia|pergola|sunroom|colonnade|arcade|gallery|chardak|doksat|bondruk/.test(label);
    const enclosed = /closed|enclosed|glazed|doksat|bondruk|chardaklia|jettied|jetty/.test(label);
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
    if (enclosed) {
      box(p, 0, railY + h * 0.12, d * 0.72, w * 0.86, h * 0.34, d * 0.06, "glass");
      const mullions = 2 + style % 5;
      for (let i = 0; i < mullions; i++) {
        const x = -w * 0.40 + i * w * 0.80 / Math.max(1, mullions - 1);
        box(p, x, railY + h * 0.12, d * 0.77, w * 0.025, h * 0.36, d * 0.045, "trim");
      }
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
  } else if (asset.family === "panel") {
    const ribCount = 3 + style % 8;
    box(p, 0, 0, -d * 0.20, w, h, d * 0.62, "body");
    box(p, 0, h * 0.47, d * 0.15, w, h * 0.055, d * 0.18, "trim");
    box(p, 0, -h * 0.47, d * 0.15, w, h * 0.055, d * 0.18, "trim");
    if (/tile|mosaic|brick|stone|ceramic/.test(label)) {
      const columns = 2 + style % 5;
      const rows = 2 + Math.floor(style / 3) % 4;
      for (let i = 1; i < columns; i++) box(p, -w / 2 + w * i / columns, 0, d * 0.17, w * 0.018, h * 0.90, d * 0.035, "trim");
      for (let i = 1; i < rows; i++) box(p, 0, -h / 2 + h * i / rows, d * 0.17, w * 0.96, h * 0.018, d * 0.035, "trim");
    } else if (/perforated|screen|slot|relief|pattern|hexagonal|triangular/.test(label)) {
      for (let i = 0; i < ribCount; i++) {
        const x = -w * 0.43 + i * w * 0.86 / Math.max(1, ribCount - 1);
        box(p, x, 0, d * 0.22, w * 0.052, h * 0.80, d * 0.20, i % 2 ? "trim" : "roof");
      }
      const crossbars = 2 + style % 4;
      for (let i = 0; i < crossbars; i++) {
        const y = -h * 0.36 + i * h * 0.72 / Math.max(1, crossbars - 1);
        box(p, 0, y, d * 0.32, w * 0.92, h * 0.045, d * 0.14, "trim");
      }
    } else if (/ribbed|fluted|vertical|horizontal|board-marked/.test(label)) {
      for (let i = 0; i < ribCount; i++) {
        const horizontal = /horizontal/.test(label) || (!/vertical/.test(label) && style % 2 === 1);
        if (horizontal) {
          const y = -h * 0.42 + i * h * 0.84 / Math.max(1, ribCount - 1);
          box(p, 0, y, d * 0.20, w * 0.92, h * 0.045, d * 0.20, "trim");
        } else {
          const x = -w * 0.42 + i * w * 0.84 / Math.max(1, ribCount - 1);
          box(p, x, 0, d * 0.20, w * 0.045, h * 0.92, d * 0.20, "trim");
        }
      }
    } else {
      const bays = 2 + style % 4;
      for (let i = 1; i < bays; i++) box(p, -w / 2 + w * i / bays, 0, d * 0.18, w * 0.024, h * 0.90, d * 0.08, "trim");
      if (/aggregate|terrazzo|bush-hammered/.test(label)) {
        for (let i = 0; i < 3 + style % 5; i++) {
          const x = -w * 0.35 + (i % 3) * w * 0.35;
          const y = -h * 0.32 + Math.floor(i / 3) * h * 0.32;
          box(p, x, y, d * 0.21, w * 0.08, h * 0.08, d * 0.08, "roof");
        }
      }
    }
  } else if (asset.family === "relief") {
    const negative = /recess|reveal|niche|pocket|divot|dent|dimple|pit|indent|void|cut.?out|perforat|slot|notch|cavity|groove|negative|folded-in/.test(label);
    if (negative) {
      const innerW = w * (0.62 + (style % 5) * 0.045);
      const innerH = h * (0.62 + (Math.floor(style / 2) % 5) * 0.045);
      const reveal = Math.max(0.035, Math.min(w, h) * (0.06 + (style % 4) * 0.018));
      const backZ = d * 0.10;
      const faceZ = d * 0.34;
      const textureField = /divot|dent|dimple|pit|pockmark|stippled|indentation grid/.test(label);
      if (textureField) {
        box(p, 0, 0, backZ, w * 0.96, h * 0.94, d * 0.24, "body");
      } else {
        box(p, 0, 0, backZ, innerW, innerH, d * 0.06, "void");
        box(p, 0, innerH / 2 + reveal / 2, faceZ, innerW + reveal * 2, reveal, d * 0.56, "trim");
        box(p, 0, -innerH / 2 - reveal / 2, faceZ, innerW + reveal * 2, reveal, d * 0.56, "trim");
        box(p, -innerW / 2 - reveal / 2, 0, faceZ, reveal, innerH, d * 0.56, "trim");
        box(p, innerW / 2 + reveal / 2, 0, faceZ, reveal, innerH, d * 0.56, "trim");
      }

      if (textureField) {
        const cols = 2 + style % 5;
        const rows = 2 + Math.floor(style / 3) % 4;
        for (let row = 0; row < rows; row++) {
          for (let col = 0; col < cols; col++) {
            const x = -w * 0.38 + col * w * 0.76 / Math.max(1, cols - 1);
            const y = -h * 0.34 + row * h * 0.68 / Math.max(1, rows - 1);
            const pitW = w * (0.06 + ((col + row + style) % 3) * 0.025);
            const pitH = h * (0.06 + ((row * 2 + style) % 3) * 0.025);
            box(p, x, y, d * 0.24, pitW, pitH, d * 0.035, "void");
            box(p, x, y + pitH * 0.52, d * 0.27, pitW * 1.08, pitH * 0.12, d * 0.025, "trim");
          }
        }
      } else if (/perforat|slot|cut.?out|void|screen/.test(label)) {
        const cols = 2 + style % 6;
        const rows = /vertical/.test(label) ? 1 + style % 3 : 2 + Math.floor(style / 4) % 4;
        for (let row = 0; row < rows; row++) {
          for (let col = 0; col < cols; col++) {
            const x = -innerW * 0.38 + col * innerW * 0.76 / Math.max(1, cols - 1);
            const y = -innerH * 0.34 + row * innerH * 0.68 / Math.max(1, rows - 1);
            const holeW = /slot/.test(label) ? innerW * 0.10 : innerW * 0.07;
            const holeH = /horizontal/.test(label) ? innerH * 0.09 : innerH * 0.07;
            box(p, x, y, d * 0.39, holeW, holeH, d * 0.035, "void");
          }
        }
      }

      if (/chamfer|bevel|splayed|angled|fold|facet|wedge/.test(label)) {
        const angle = 0.12 + (style % 5) * 0.07;
        box(p, -innerW * 0.40, 0, faceZ + d * 0.07, reveal * 0.75, innerH * 0.92, d * 0.18, "body", [0, 0, -angle]);
        box(p, innerW * 0.40, 0, faceZ + d * 0.07, reveal * 0.75, innerH * 0.92, d * 0.18, "body", [0, 0, angle]);
      }
      if (/round|circular|rosette/.test(label)) {
        cylinder(p, 0, 0, faceZ + d * 0.08, Math.min(innerW, innerH) * 0.34, d * 0.08, "void", 8, [Math.PI / 2, 0, 0]);
      }
    } else {
      box(p, 0, 0, 0, w * 0.90, h * 0.90, d * 0.25, "body");
      const reliefs = 3 + style % 8;
      for (let i = 0; i < reliefs; i++) {
        const x = -w * 0.40 + i * w * 0.80 / Math.max(1, reliefs - 1);
        const raised = d * (0.16 + (i % 3) * 0.05);
        if (/horizontal|course|band/.test(label)) {
          const y = -h * 0.38 + i * h * 0.76 / Math.max(1, reliefs - 1);
          box(p, 0, y, raised, w * 0.94, h * 0.035, raised, "trim");
        } else {
          box(p, x, 0, raised, w * 0.035, h * 0.90, raised, "trim");
        }
      }
      if (/rosette|round|circular/.test(label)) {
        cylinder(p, 0, 0, d * 0.36, Math.min(w, h) * 0.24, d * 0.12, "trim", 8, [Math.PI / 2, 0, 0]);
      }
    }
  } else if (asset.family === "mass") {
    if (/frame|portal|megaframe|exoskeleton|truss|pilotis|open-cell/.test(label)) {
      const postW = w * (0.09 + (style % 4) * 0.025);
      box(p, -w * 0.39, 0, d * 0.22, postW, h, d * 0.62, "body");
      box(p, w * 0.39, 0, d * 0.22, postW, h, d * 0.62, "body");
      box(p, 0, h * 0.42, d * 0.22, w, h * 0.16, d * 0.70, "body");
      if (style % 2 === 0) box(p, 0, -h * 0.42, d * 0.22, w, h * 0.16, d * 0.70, "trim");
      if (/truss|exoskeleton/.test(label)) {
        const braces = 2 + style % 5;
        for (let i = 0; i < braces; i++) {
          const x = -w * 0.35 + i * w * 0.70 / Math.max(1, braces - 1);
          box(p, x, 0, d * 0.60, w * 0.035, h * 0.84, d * 0.09, "trim", [0, 0, i % 2 ? 0.52 : -0.52]);
        }
      }
    } else if (/rib|fin|flut|corrugat|blade|megacolumn|column|pier|buttress/.test(label) && !/radial|shell|lotus|petal|fan|dome|parabolic|conoid|trumpet|tubular|pipe|wing|scallop|curved/.test(label)) {
      const ribs = 3 + style % 8;
      box(p, 0, 0, -d * 0.05, w * 0.86, h * 0.92, d * 0.22, "body");
      for (let i = 0; i < ribs; i++) {
        const horizontal = /horizontal|ribbon/.test(label) || (!/vertical/.test(label) && style % 2 === 1);
        if (horizontal) {
          const y = -h * 0.40 + i * h * 0.80 / Math.max(1, ribs - 1);
          box(p, 0, y, d * 0.28, w * 1.02, h * 0.055, d * (0.45 + (i % 3) * 0.10), "trim");
        } else {
          const x = -w * 0.40 + i * w * 0.80 / Math.max(1, ribs - 1);
          box(p, x, 0, d * 0.28, w * 0.06, h * 1.02, d * (0.44 + (i % 3) * 0.11), "trim");
        }
      }
    } else if (/radial|shell|lotus|petal|fan|dome|parabolic|conoid|trumpet|tubular|pipe|wing|scallop|curved/.test(label)) {
      const blades = 4 + style % 7;
      const radius = Math.min(w, h) * (0.24 + (style % 4) * 0.045);
      cylinder(p, 0, -h * 0.18, d * 0.08, radius * 0.70, d * 0.34, "body", 8, [Math.PI / 2, 0, 0]);
      for (let i = 0; i < blades; i++) {
        const angle = -0.95 + i * 1.90 / Math.max(1, blades - 1);
        const x = Math.sin(angle) * w * 0.36;
        const y = Math.cos(angle) * h * 0.23 + h * 0.04;
        box(p, x, y, d * 0.28, w * 0.19, h * 0.62, d * (0.24 + (i % 3) * 0.07), "body", [0, 0, -angle * 0.55]);
      }
    } else if (/cantilever|oversail|overhang|shelf|projecting|floating|jetty|jettied/.test(label)) {
      box(p, 0, h * 0.30, d * 0.28, w, h * 0.24, d, "body");
      box(p, 0, -h * 0.16, d * 0.05, w * 0.76, h * 0.16, d * 0.40, "trim");
      const supports = 2 + style % 5;
      for (let i = 0; i < supports; i++) {
        const x = -w * 0.40 + i * w * 0.80 / Math.max(1, supports - 1);
        box(p, x, -h * 0.05, d * 0.30, w * 0.045, h * 0.62, d * 0.28, "metal", [0, 0, i % 2 ? -0.22 : 0.22]);
      }
    } else if (/extrusion|volume|box|block|bay|module|offset/.test(label)) {
      box(p, 0, 0, -d * 0.08, w * 0.78, h * 0.78, d * 0.28, "body");
      const modules = 1 + style % 4;
      for (let i = 0; i < modules; i++) {
        const x = (i % 2 ? 1 : -1) * w * (0.16 + (Math.floor(i / 2) % 2) * 0.14);
        const y = (i % 3 - 1) * h * 0.16;
        const scale = 0.30 + ((style + i) % 4) * 0.06;
        box(p, x, y, d * (0.20 + i * 0.04), w * scale, h * scale, d * (0.38 + (i % 3) * 0.12), "trim");
      }
    } else {
      const slabs = 2 + style % 5;
      box(p, 0, 0, 0, w * 0.74, h * 0.74, d * 0.42, "body");
      for (let i = 0; i < slabs; i++) {
        const x = -w * 0.34 + i * w * 0.68 / Math.max(1, slabs - 1);
        const layer = (i % 3) * d * 0.20;
        box(p, x, (i % 2 ? 1 : -1) * h * 0.12, d * 0.24 + layer, w * (0.25 + (i % 2) * 0.07), h * (0.30 + (i % 3) * 0.05), d * (0.52 + layer), "trim", [0, 0, (i % 2 ? 1 : -1) * (0.08 + (style % 4) * 0.07)]);
      }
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
    void: 0x202830,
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
