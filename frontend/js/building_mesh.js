// Geometry shared by the interactive viewer and module workers (no DOM or import map).
import * as THREE from "../vendor/three.module.js";
import { createFacadeAssetMesh } from "./facade_assets.mjs";

const PRISM_COLOR = 0x64748b;

export class BuildingMeshBuilder {
  _createBuildingMesh(b, includeShell = true) {
    const group = new THREE.Group();
    group.userData.buildingId = b.id;
    const isSelected = this.state.selectedBuildingIds.has(b.id);
    const showFit = this.buildingView === "fitted";
    if (showFit && Object.keys(b.fitted_axes || {}).length) {
      b = { ...b, facades: b.facades.filter(f => b.fitted_axes[f.index])
        .map(f => ({ ...f, ...b.fitted_axes[f.index] })) };
    }
    const footprint = showFit && b.fitted_footprint_local?.length ? b.fitted_footprint_local : b.footprint_local;
    const height = Math.max(2.0, Number(showFit ? b.height : b.osm_height) || 12.0);
    const regionArea = Number(this.state.meta?.region_width_m) * Number(this.state.meta?.region_height_m);
    if ((this.state.meta?.large_region_lod || regionArea > 2_000_000) && footprint?.length >= 3) {
      return this._createOverviewBuildingMesh(b, footprint, height, isSelected);
    }
    const spans = showFit ? (b.facades || []).flatMap(f => f.roof_spans || []) : [];
    const h = Math.min(height, ...spans.map(s => Math.min(s.left_m, s.right_m) - 0.4));

    if (includeShell) for (const facade of b.facades || []) {
      group.add(this._createFacadeWall(b.id, facade, h, showFit));
      if (showFit && facade.roof_spans?.length && facade.depth_donor_face == null) {
        const rear = b.facades.find(f => f.depth_donor_face === facade.index && f.roof_spans?.length);
        group.add(this._createRoofWings(b.id, facade, h, rear, b.facades));
      }
    }

    // 2. Roof polygon cap
    if (includeShell && footprint?.length >= 3) {
      const shape = new THREE.Shape();
      footprint.forEach((p, idx) => {
        // Shape is in XY; rotateX(-PI/2) maps (x, y) -> (x, 0, -y) which matches ENU (X, Z) -> Three (X, -Z)!
        if (idx === 0) shape.moveTo(p[0], p[1]);
        else shape.lineTo(p[0], p[1]);
      });
      shape.closePath();

      const roofGeo = new THREE.ShapeGeometry(shape);
      roofGeo.rotateX(-Math.PI / 2);
      const roofMat = new THREE.MeshStandardMaterial({
        color: showFit && b.status === "reconstructed" ? 0x475569 : PRISM_COLOR,
        roughness: 0.88,
        metalness: 0.05,
        wireframe: this.showWireframe,
        side: THREE.DoubleSide,
      });
      const roofMesh = new THREE.Mesh(roofGeo, roofMat);
      roofMesh.position.y = h + 0.02;
      roofMesh.userData.buildingId = b.id;
      group.add(roofMesh);

      // 3. Crisp architectural roofline + vertical corner edges
      const edgePts = [];
      const fp = footprint;
      for (let i = 0; i < fp.length; i++) {
        const a = fp[i];
        const c = fp[(i + 1) % fp.length];
        // Roof edge
        edgePts.push(a[0], h + 0.05, -a[1], c[0], h + 0.05, -c[1]);
        // Vertical corner edge
        edgePts.push(a[0], 0.02, -a[1], a[0], h + 0.05, -a[1]);
      }
      const lineGeo = new THREE.BufferGeometry();
      lineGeo.setAttribute("position", new THREE.Float32BufferAttribute(edgePts, 3));
      const lineMat = new THREE.LineBasicMaterial({
        color: isSelected ? 0x7dd3fc : 0x0f172a,
        transparent: true,
        opacity: isSelected ? 1.0 : 0.55,
      });
      group.add(new THREE.LineSegments(lineGeo, lineMat));
    }

    if (!showFit) return group;

    for (const placement of b.facade_elements || []) {
      if (placement.source === "inferred" && !this.showInferred) continue;
      const facade = (b.facades || []).find((item) => item.index === placement.facade_index);
      const element = placement.outline_uv?.length >= 3 && facade
        ? this._createObservedElement(placement, facade, h, b.id)
        : placement.rectangular
          ? this._createRectangle(placement, b.id)
          : createFacadeAssetMesh(THREE, placement, b.id);
      if (placement.mount === "roof") {
        const fp = b.footprint_local?.length >= 3 ? b.footprint_local : (footprint || []);
        if (fp.length < 3) continue;
        const primary = (b.facades || []).reduce(
          (best, f) => (!best || (f.length || 0) > (best.length || 0) ? f : best),
          null,
        );
        const dx = primary ? primary.p1[0] - primary.p0[0] : 1;
        const dz = primary ? primary.p1[1] - primary.p0[1] : 0;
        const flen = Math.max(0.01, Math.hypot(dx, dz));
        const axU = [dx / flen, dz / flen];
        const axV = [-axU[1], axU[0]];
        const us = fp.map((p) => p[0] * axU[0] + p[1] * axU[1]);
        const vs = fp.map((p) => p[0] * axV[0] + p[1] * axV[1]);
        const uMin = Math.min(...us), uMax = Math.max(...us);
        const vMin = Math.min(...vs), vMax = Math.max(...vs);
        const pu = uMin + (placement.u ?? 0.5) * (uMax - uMin);
        const pv = vMin + (placement.v ?? 0.5) * (vMax - vMin);
        const rx = pu * axU[0] + pv * axV[0];
        const rz = pu * axU[1] + pv * axV[1];
        const lift = Number(placement.surface_offset_m) || 0;
        const roofH = Math.max(0.05, Number(placement.height) || 0.5);
        element.position.set(rx, h + lift + roofH * 0.5, -rz);
        const tangent = new THREE.Vector3(axU[0], 0, -axU[1]);
        const up = new THREE.Vector3(0, 1, 0);
        const normal = new THREE.Vector3(axV[0], 0, -axV[1]);
        element.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(tangent, up, normal));
      } else {
        const fac = (b.facades || []).find((item) => item.index === placement.facade_index);
        if (!fac) continue;
        const dx = fac.p1[0] - fac.p0[0];
        const dz = fac.p1[1] - fac.p0[1];
        const length = Math.max(0.01, Math.hypot(dx, dz));
        const tangent = new THREE.Vector3(dx / length, 0, -dz / length);
        const normal = new THREE.Vector3(fac.normal[0], 0, -fac.normal[1]);
        const up = new THREE.Vector3(0, 1, 0);
        const wx = fac.p0[0] + dx * placement.u;
        const wz = fac.p0[1] + dz * placement.u;
        const y = (fac.roof_spans?.length || fac.cross_roof_camera ? height : h) * placement.v;
        const piece = fac.pieces?.find((part) =>
          placement.u >= part.u0 && placement.u <= part.u1 &&
          placement.v >= part.v0 && placement.v <= part.v1);
        const offset = placement.surface_offset_m != null
          ? placement.surface_offset_m + 0.008 : (piece?.offset_m || 0) + 0.035;
        element.position.set(wx + normal.x * offset, y, -wz + normal.z * offset);
        element.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(tangent, up, normal));
      }
      group.add(element);
    }

    return group;
  }

  _createOverviewBuildingMesh(building, footprint, height, isSelected) {
    const group = new THREE.Group();
    group.userData.buildingId = building.id;
    const shape = new THREE.Shape();
    footprint.forEach(([x, z], index) => {
      if (index === 0) shape.moveTo(x, z);
      else shape.lineTo(x, z);
    });
    shape.closePath();
    const geometry = new THREE.ExtrudeGeometry(shape, { depth: height, bevelEnabled: false });
    geometry.rotateX(-Math.PI / 2);
    const mesh = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({
      color: isSelected ? 0x7dd3fc : PRISM_COLOR,
      roughness: 0.9,
      wireframe: this.showWireframe,
    }));
    mesh.position.y = 0.02;
    mesh.userData.buildingId = building.id;
    group.add(mesh);
    return group;
  }

  _createRoofWings(buildingId, facade, deck, rear, faces) {
    // Mirrored eaves share one continuous slab even on a tapered footprint.
    // An unpaired eave still terminates on the flat inner roof.
    const vertices = [], colors = [];
    const point = (u, y, d, opposite = false) => {
      const { p0, p1, normal } = opposite ? rear : facade;
      const t = opposite ? 1 - u : u;
      return [
        p0[0] + (p1[0] - p0[0]) * t + normal[0] * d, y,
        -(p0[1] + (p1[1] - p0[1]) * t + normal[1] * d),
      ];
    };
    const tint = new THREE.Color();
    const section = facade.cross_roof;
    const corner = facade.cross_roof_corner;
    const ends = faces.filter(f => f !== facade && f.cross_roof_camera);
    const roofTop = (a,b,c,d,slab,fascia) => {
      const saved = tint.clone();
      if (slab) tint.setHex(fascia ? (fascia[0]<<16)|(fascia[1]<<8)|fascia[2] : 0x59606a);
      quad(a,b,c,d,1.12);
      tint.copy(saved);
    };
    const quad = (a, b, c, d, shade) => {
      for (const v of [a, b, c, a, c, d]) {
        vertices.push(...v);
        colors.push(tint.r * shade, tint.g * shade, tint.b * shade);
      }
    };
    for (const s of facade.roof_spans) {
      const { u0, u1, left_m: l, right_m: r, offset_m: depth, color_rgb: rgb } = s;
      const block = (front, back, y0, y1, top0, top1, far = false) => {
        const join = rear && back == null;
        if (join && section?.length) {
          // Sweep the measured short-side profile from eave to eave.
          // Keep the bottom of the supporting walls at the common deck.
          const slab = y0 !== deck;
          const sample = (u, y, t) => {
            const start = point(u, y, front), end = point(u, y, front, true);
            const p = start.map((x, i) => x + (end[i] - x) * t);
            if (corner) {
              const [atEnd, split, x, z] = corner;
              const weight = (atEnd ? u : 1 - u) * Math.min(t / split, (1-t)/(1-split));
              const first = point(atEnd, y, 0), last = point(atEnd, y, 0, true);
              p[0] += weight * (x - first[0] - split * (last[0] - first[0]));
              p[2] += weight * (-z - first[2] - split * (last[2] - first[2]));
            }
            return p;
          };
          let previous;
          for (const [t, rise] of section) {
            const a = sample(u0, y0+(slab ? rise : 0), t), b = sample(u1, y1+(slab ? rise : 0), t);
            const c = sample(u1, top1+rise, t), d = sample(u0, top0+rise, t);
            if (t === 0 || t === 1) quad(a,b,c,d,1);
            if (previous) {
              const [e,f,g,j] = previous;
              roofTop(d,c,g,j,back == null && y0 !== deck, s.fascia_rgb); quad(a,b,f,e,.56);
              const edge = (u, p, q, r, s) => {
                if (!slab && (u === 0 || u === 1)) {
                  const ref = u === 0 ? facade.p0 : facade.p1;
                  const distance = f => Math.min(...[f.p0,f.p1].map(v => Math.hypot(v[0]-ref[0],v[1]-ref[1])));
                  const side = ends.find(f => distance(f) < facade.length * .35);
                  if (!side) return quad(p,q,r,s,.72);
                  const dx = side.p1[0]-side.p0[0], dz = side.p1[1]-side.p0[1];
                  const v = (((p[0]+q[0])/2-side.p0[0])*dx + (-(p[2]+q[2])/2-side.p0[1])*dz) / (dx*dx+dz*dz);
                  const rgb = side.pieces.find(k => k.v1 === 1 && k.u0<=v && v<=k.u1)?.color_rgb;
                  if (rgb) {
                    const saved = tint.clone();
                    tint.setHex((rgb[0]<<16)|(rgb[1]<<8)|rgb[2]);
                    quad(p,q,r,s,1);
                    tint.copy(saved);
                    return;
                  }
                }
                quad(p,q,r,s,.72);
              };
              edge(u0,a,e,j,d); edge(u1,b,f,g,c);
            }
            previous = [a,b,c,d];
          }
          return;
        }
        const depthAtBack = back ?? (join ? front : -4.5);
        const a = point(u0, y0, front, far), b = point(u1, y1, front, far);
        const c = point(u1, top1, front, far), d = point(u0, top0, front, far);
        const e = point(u0, y0, depthAtBack, far || join), f = point(u1, y1, depthAtBack, far || join);
        const g = point(u1, top1, depthAtBack, far || join), j = point(u0, top0, depthAtBack, far || join);
        quad(a,b,c,d,1); quad(e,f,g,j,join ? 1 : .8);
        quad(a,e,j,d,.72); quad(b,f,g,c,.72);
        roofTop(d,c,g,j,back == null && y0 !== deck, s.fascia_rgb); quad(a,b,f,e,.56);
      };
      tint.setHex((rgb[0] << 16) | (rgb[1] << 8) | rgb[2]);
      if (s.overhang_m) {
        block(depth+s.overhang_m, depth, s.soffit_m, s.soffit_m, l-.32, r-.32);
        if (rear) block(depth+s.overhang_m, depth, s.soffit_m, s.soffit_m, l-.32, r-.32, true);
        const base = facade.main_color_rgb;
        tint.setHex((base[0] << 16) | (base[1] << 8) | base[2]);
      }
      block(depth, null, deck, deck, l-.32, r-.32);
      const fascia = s.fascia_rgb;
      tint.setHex(fascia ? (fascia[0]<<16)|(fascia[1]<<8)|fascia[2] : 0x59606a);
      block(s.canopy_m, null, l-.32, r-.32, l, r);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(vertices, 3));
    geo.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
    const mesh = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({
      vertexColors: true, side: THREE.DoubleSide, wireframe: this.showWireframe, toneMapped: false,
    }));
    mesh.userData.buildingId = buildingId;
    return mesh;
  }

  _createFacadeWall(buildingId, facade, height, showFit) {
    const dx = facade.p1[0] - facade.p0[0];
    const dz = facade.p1[1] - facade.p0[1];
    const pieces = showFit && facade.pieces?.length ? facade.pieces : [{
      u0: 0, u1: 1, v0: 0, v1: 1, offset_m: 0, color_rgb: showFit ? facade.main_color_rgb : null,
    }];

    const grid = new Map(pieces.map((piece) => [`${piece.u0},${piece.v0}`, piece]));
    const vertices = [], colors = [];
    const vertex = (u, v, offset) => [
      facade.p0[0] + dx * u + facade.normal[0] * offset, v * height,
      -(facade.p0[1] + dz * u + facade.normal[1] * offset),
    ];
    const vertexColor = new THREE.Color();
    const addQuad = (corners, shade = 1) => {
      for (const index of [0, 1, 2, 0, 2, 3]) {
        const [u, v, depth] = corners[index];
        vertices.push(...vertex(u, v, depth));
        colors.push(vertexColor.r * shade, vertexColor.g * shade, vertexColor.b * shade);
      }
    };
    for (const piece of pieces) {
      const { u0, v0, u1, v1, offset_m: depth, color_rgb: rgb } = piece;
      vertexColor.setHex(rgb ? (rgb[0] << 16) | (rgb[1] << 8) | rgb[2] : PRISM_COLOR);
      addQuad([[u0, v0, depth], [u1, v0, depth], [u1, v1, depth], [u0, v1, depth]]);
      // Close displacements at neighboring panels and the original facade outline.
      const closeEdge = (u, v, endU, endV, neighborDepth) => {
        if (depth !== neighborDepth) {
          addQuad([[u, v, depth], [endU, endV, depth],
            [endU, endV, neighborDepth], [u, v, neighborDepth]], u === endU ? 0.79 : 0.88);
        }
      };
      const next = grid.get(`${u1},${v0}`);
      // Inset wings already meet the neighboring wall at their intersection.
      if (next || !showFit || !facade.joined_corners) {
        closeEdge(u1, v0, u1, v1, next?.offset_m || 0);
      }
      if (v1 !== 1 || !facade.joined_corners) {
        closeEdge(u0, v1, u1, v1, grid.get(`${u0},${v1}`)?.offset_m || 0);
      }
      if (u0 === 0 && !facade.joined_corners) closeEdge(u0, v0, u0, v1, 0);
      if (v0 === 0 && !facade.joined_corners) closeEdge(u0, v0, u1, v0, 0);
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(vertices, 3));
    geometry.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
    geometry.computeVertexNormals();
    const options = { vertexColors: true, side: THREE.DoubleSide, wireframe: this.showWireframe };
    const material = showFit && facade.pieces?.length
      ? new THREE.MeshBasicMaterial({ ...options, toneMapped: false })
      : new THREE.MeshStandardMaterial({ ...options, roughness: 0.8 });
    const wall = new THREE.Mesh(geometry, material);
    wall.userData.buildingId = buildingId;
    return wall;
  }

  _createRectangle(placement, buildingId) {
    const [r, g, b] = placement.color_rgb;
    const material = new THREE.MeshBasicMaterial({ color: (r << 16) | (g << 8) | b, toneMapped: false });
    const geometry = new THREE.BoxGeometry(placement.width, placement.height, placement.depth);
    if (placement.mount !== "roof") {
      geometry.translate(0, 0, placement.depth / 2);
    }
    const mesh = new THREE.Mesh(geometry, material);
    mesh.userData.buildingId = buildingId;
    mesh.userData.elementId = placement.id;
    return mesh;
  }

  _createObservedElement(placement, facade, height, buildingId) {
    const points = placement.outline_uv.map(([u, v]) =>
      new THREE.Vector2((u - placement.u) * facade.length, (v - placement.v) * height));
    const outline = new THREE.Shape(points);
    const geometry = new THREE.ExtrudeGeometry(outline, { depth: placement.depth, bevelEnabled: false });
    const [r, g, b] = placement.color_rgb;
    const color = (r << 16) | (g << 8) | b;
    const front = new THREE.MeshBasicMaterial({ color, toneMapped: false });
    const sides = new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(0.7), toneMapped: false });
    const mesh = new THREE.Mesh(geometry, [front, sides]);
    mesh.userData.buildingId = buildingId;
    mesh.userData.elementId = placement.id;
    if (placement.trim_color_rgb && points.length === 4) {
      const [red, green, blue] = placement.trim_color_rgb;
      const center = points.reduce((sum, p) => sum.add(p), new THREE.Vector2()).multiplyScalar(0.25);
      const insetX = Math.min(0.30, 0.10 / placement.width);
      const insetY = Math.min(0.30, 0.10 / placement.height);
      const hole = points.map((p) => new THREE.Vector2(
        p.x + (center.x - p.x) * insetX, p.y + (center.y - p.y) * insetY));
      const frame = new THREE.Shape(points);
      frame.holes.push(new THREE.Path(hole.reverse()));
      const trim = new THREE.Mesh(new THREE.ShapeGeometry(frame), new THREE.MeshBasicMaterial({
        color: (red << 16) | (green << 8) | blue, toneMapped: false, side: THREE.DoubleSide,
      }));
      trim.position.z = placement.depth + 0.009;
      mesh.add(trim);
    }
    return mesh;
  }
}
