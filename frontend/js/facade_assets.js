/** Build the catalog's low-poly mesh recipes with Three.js primitives. */
function colorNumber(rgb) {
  return ((Number(rgb?.[0] ?? 190) & 255) << 16) | ((Number(rgb?.[1] ?? 185) & 255) << 8) | (Number(rgb?.[2] ?? 176) & 255);
}

function tint(rgb, amount) {
  return rgb.map((v) => Math.round(v + (255 - v) * amount));
}

export function createFacadeAssetMesh(THREE, asset, placement, buildingId) {
  const root = new THREE.Group();
  root.userData.buildingId = buildingId;
  root.userData.elementId = placement.id;
  const sx = Math.max(0.05, Number(placement.width) || asset.width) / asset.width;
  const sy = Math.max(0.05, Number(placement.height) || asset.height) / asset.height;
  const sz = Math.max(0.03, Number(placement.depth) || asset.depth) / asset.depth;
  const base = placement.color_rgb || [190, 185, 176];
  const slots = {
    body: colorNumber(base),
    roof: colorNumber(tint(base, 0.10)),
    trim: colorNumber(tint(base, 0.32)),
    glass: 0x31536b,
    metal: 0x454d55,
  };

  for (const part of asset.parts || []) {
    let geometry;
    if (part.kind === "cylinder") {
      geometry = new THREE.CylinderGeometry(
        Number(part.radius) * Math.max(sx, sz),
        Number(part.radius) * Math.max(sx, sz),
        Number(part.height) * sy,
        Math.max(5, Number(part.radial_segments) || 6),
      );
    } else {
      geometry = new THREE.BoxGeometry(
        Number(part.size[0]) * sx,
        Number(part.size[1]) * sy,
        Number(part.size[2]) * sz,
      );
    }
    const material = new THREE.MeshStandardMaterial({
      color: slots[part.slot] ?? slots.body,
      roughness: part.slot === "glass" ? 0.34 : 0.78,
      metalness: part.slot === "metal" ? 0.55 : 0.04,
    });
    const mesh = new THREE.Mesh(geometry, material);
    mesh.position.set(
      Number(part.position[0]) * sx,
      Number(part.position[1]) * sy,
      Number(part.position[2]) * sz,
    );
    mesh.userData.buildingId = buildingId;
    mesh.userData.elementId = placement.id;
    root.add(mesh);
  }
  return root;
}

export function rgbToHex(rgb) {
  return `#${(colorNumber(rgb) >>> 0).toString(16).padStart(6, "0")}`;
}
