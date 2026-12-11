/**
 * Interactive 2D Canvas Viewer for Street View images, YOLO26 segmentation overlays,
 * live 3D OSM building prism wireframe projections, and reconstructed Facade Texture Atlases.
 * Supports Scroll-to-Zoom, Drag-to-Pan, and clicking projected buildings to select.
 */
import { api } from "./api.js";

export class Viewer2D {
  constructor(canvas, state, callbacks) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.state = state;
    this.callbacks = callbacks || {};

    this.mode = "street"; // 'street' | 'atlas'
    this.showMask = true;
    this.maskOpacity = 0.55;
    this.showWireframe = true;
    this.showElements = true;
    this.showLabels = true;

    this.zoom = 1.0;
    this.panX = 0;
    this.panY = 0;
    this.isDragging = false;
    this.dragStart = null;

    this.mainImg = null;
    this.overlayImg = null;
    this.atlasImg = null;
    this.projections = [];
    this._projSeq = 0;
    this._imageSeq = 0;
    this._imageCameraId = null;

    this._bindEvents();
    this._resizeObserver = new ResizeObserver(() => this.resize());
    this._resizeObserver.observe(this.canvas.parentElement);
    this.resize();
  }

  resize() {
    const host = this.canvas.parentElement;
    if (!host) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(1, host.clientWidth);
    const h = Math.max(1, host.clientHeight);
    this.canvas.width = Math.round(w * dpr);
    this.canvas.height = Math.round(h * dpr);
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.render();
  }

  setMode(mode) {
    this.mode = mode;
    this.resetView();
    if (mode === "atlas") {
      this.loadAtlasForSelected();
    } else {
      this.loadActiveCamera();
    }
  }

  resetView() {
    this.zoom = 1.0;
    this.panX = 0;
    this.panY = 0;
    this._updateZoomHud();
    this.render();
  }

  _updateZoomHud() {
    const el = document.getElementById("hud-2d-zoom");
    if (el) el.textContent = `${Math.round(this.zoom * 100)}%`;
  }

  _bindEvents() {
    this.canvas.addEventListener("wheel", (ev) => {
      ev.preventDefault();
      const factor = ev.deltaY < 0 ? 1.14 : 1 / 1.14;
      const newZoom = Math.max(0.35, Math.min(12.0, this.zoom * factor));
      const rect = this.canvas.getBoundingClientRect();
      const mx = ev.clientX - rect.left;
      const my = ev.clientY - rect.top;

      // Zoom around cursor
      this.panX = mx - (mx - this.panX) * (newZoom / this.zoom);
      this.panY = my - (my - this.panY) * (newZoom / this.zoom);
      this.zoom = newZoom;
      this._updateZoomHud();
      this.render();
    }, { passive: false });

    this.canvas.addEventListener("pointerdown", (ev) => {
      this.isDragging = true;
      this.dragStart = { x: ev.clientX, y: ev.clientY, px: this.panX, py: this.panY };
      this.canvas.setPointerCapture(ev.pointerId);
    });

    this.canvas.addEventListener("pointermove", (ev) => {
      if (!this.isDragging || !this.dragStart) return;
      this.panX = this.dragStart.px + (ev.clientX - this.dragStart.x);
      this.panY = this.dragStart.py + (ev.clientY - this.dragStart.y);
      this.render();
    });

    this.canvas.addEventListener("pointerup", (ev) => {
      if (!this.isDragging || !this.dragStart) return;
      const moved = Math.hypot(ev.clientX - this.dragStart.x, ev.clientY - this.dragStart.y);
      this.isDragging = false;
      this.dragStart = null;
      if (moved < 5 && this.mode === "street") {
        this._handleClickPick(ev);
      }
    });
  }

  _getImageTransform(img) {
    const cw = this.canvas.clientWidth;
    const ch = this.canvas.clientHeight;
    if (!img || !img.naturalWidth || !img.naturalHeight) {
      return { ox: 0, oy: 0, scale: 1 };
    }
    const baseScale = Math.min(cw / img.naturalWidth, ch / img.naturalHeight) * 0.96;
    const scale = baseScale * this.zoom;
    const ox = (cw - img.naturalWidth * scale) * 0.5 + this.panX;
    const oy = (ch - img.naturalHeight * scale) * 0.5 + this.panY;
    return { ox, oy, scale };
  }

  _handleClickPick(ev) {
    if (!this.mainImg || !this.projections.length) return;
    const rect = this.canvas.getBoundingClientRect();
    const { ox, oy, scale } = this._getImageTransform(this.mainImg);
    const ix = (ev.clientX - rect.left - ox) / scale;
    const iy = (ev.clientY - rect.top - oy) / scale;

    for (const proj of this.projections) {
      for (const fac of proj.facades || []) {
        if (this._pointInPoly(ix, iy, fac.polygon)) {
          if (this.callbacks.onPickBuilding) {
            this.callbacks.onPickBuilding(proj.building_id, ev.shiftKey);
          }
          return;
        }
      }
    }
  }

  _pointInPoly(x, y, poly) {
    if (!poly || poly.length < 3) return false;
    let inside = false;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const xi = poly[i][0], yi = poly[i][1];
      const xj = poly[j][0], yj = poly[j][1];
      const intersect = (yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi + 1e-9) + xi;
      if (intersect) inside = !inside;
    }
    return inside;
  }

  async loadActiveCamera() {
    const cam = this.state.cameras.get(this.state.activeCameraId);
    const seq = ++this._imageSeq;
    if (this._imageCameraId !== cam?.id || !cam?.image_url) {
      this._imageCameraId = cam?.id;
      this._projSeq++;
      this.mainImg = null;
      this.overlayImg = null;
      this.projections = [];
      this.render();
    }
    if (!cam?.image_url) return;

    const v = this.state.textureVersion;
    this._loadImg(`${cam.image_url}?v=${v}`, (img) => {
      if (seq !== this._imageSeq) return;
      this.mainImg = img;
      this.render();
    });

    if (cam.segmented && cam.overlay_url) {
      this._loadImg(`${cam.overlay_url}?v=${v}`, (img) => {
        if (seq !== this._imageSeq) return;
        this.overlayImg = img;
        this.render();
      });
    } else {
      this.overlayImg = null;
    }

    await this.refreshProjection();
  }

  async refreshProjection() {
    const camId = this.state.activeCameraId;
    const seq = ++this._projSeq;
    const cam = this.state.cameras.get(camId);
    if (!cam?.image_url || cam.capture_status === "black") {
      this.projections = [];
      this.render();
      return;
    }
    try {
      const data = await api.getCameraProjection(camId);
      if (seq !== this._projSeq || camId !== this.state.activeCameraId) return;
      this.projections = data.projections || [];
      this.render();
    } catch (_) {
      // Ignore transient cancellation
    }
  }

  loadAtlasForSelected() {
    const b = this.state.getPrimarySelectedBuilding();
    if (!b || !b.atlas_url) {
      this.atlasImg = null;
      this.render();
      return;
    }
    const joint = b.atlas_url.includes("?") ? "&" : "?";
    this._loadImg(`${b.atlas_url}${joint}v=${this.state.textureVersion}`, (img) => {
      this.atlasImg = img;
      this.render();
    });
  }

  _loadImg(src, onLoad) {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => onLoad(img);
    img.onerror = () => onLoad(null);
    img.src = src;
  }

  render() {
    const ctx = this.ctx;
    const cw = this.canvas.clientWidth;
    const ch = this.canvas.clientHeight;
    ctx.clearRect(0, 0, cw, ch);
    ctx.fillStyle = "#0e131b";
    ctx.fillRect(0, 0, cw, ch);

    if (this.mode === "atlas") {
      this._renderAtlas(ctx, cw, ch);
      return;
    }

    if (!this.mainImg) {
      ctx.fillStyle = "#64748b";
      ctx.font = "13px Inter, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("Select a street-view camera to inspect capture & YOLO26 mask", cw / 2, ch / 2);
      return;
    }

    const { ox, oy, scale } = this._getImageTransform(this.mainImg);
    const dw = this.mainImg.naturalWidth * scale;
    const dh = this.mainImg.naturalHeight * scale;

    ctx.drawImage(this.mainImg, ox, oy, dw, dh);

    // YOLO26 segmentation overlay
    if (this.showMask && this.overlayImg) {
      ctx.save();
      ctx.globalAlpha = this.maskOpacity;
      ctx.drawImage(this.overlayImg, ox, oy, dw, dh);
      ctx.restore();
    }

    // 3D OSM Prism Wireframe Projections
    if ((this.showWireframe || this.showElements) && this.projections.length) {
      ctx.save();
      for (const proj of this.projections) {
        const isSel = this.state.selectedBuildingIds.has(proj.building_id);
        const stroke = isSel ? "#fbbf24" : "#38bdf8";
        const fill = isSel ? "rgba(251, 191, 36, 0.14)" : "rgba(56, 189, 248, 0.08)";

        if (this.showWireframe) for (const fac of proj.facades || []) {
          if (!fac.polygon || fac.polygon.length < 3) continue;
          ctx.beginPath();
          fac.polygon.forEach((pt, idx) => {
            const x = ox + pt[0] * scale;
            const y = oy + pt[1] * scale;
            if (idx === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
          });
          ctx.closePath();
          ctx.fillStyle = fill;
          ctx.fill();
          ctx.lineWidth = isSel ? 2.2 : 1.3;
          ctx.strokeStyle = stroke;
          ctx.stroke();
        }

        if (this.showElements) {
          for (const element of proj.elements || []) {
            if (!element.polygon || element.polygon.length < 3) continue;
            ctx.beginPath();
            element.polygon.forEach((pt, idx) => {
              const x = ox + pt[0] * scale;
              const y = oy + pt[1] * scale;
              if (idx === 0) ctx.moveTo(x, y);
              else ctx.lineTo(x, y);
            });
            ctx.closePath();
            ctx.fillStyle = "rgba(244, 114, 182, 0.24)";
            ctx.fill();
            ctx.lineWidth = 1.5;
            ctx.strokeStyle = "#f472b6";
            ctx.setLineDash([3, 2]);
            ctx.stroke();
            ctx.setLineDash([]);
          }
        }

        // Highlight roofline outline
        if (this.showWireframe && proj.roof_polygon && proj.roof_polygon.length >= 2) {
          ctx.beginPath();
          proj.roof_polygon.forEach((pt, idx) => {
            const x = ox + pt[0] * scale;
            const y = oy + pt[1] * scale;
            if (idx === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
          });
          ctx.closePath();
          ctx.strokeStyle = isSel ? "#fde047" : "#7dd3fc";
          ctx.lineWidth = isSel ? 2.4 : 1.4;
          ctx.setLineDash([6, 4]);
          ctx.stroke();
          ctx.setLineDash([]);
        }

        // Building label & height tag
        if (this.showWireframe && this.showLabels && proj.facades && proj.facades.length) {
          const firstPoly = proj.facades[0].polygon;
          const topPt = firstPoly.reduce((a, b) => (b[1] < a[1] ? b : a), firstPoly[0]);
          const lx = ox + topPt[0] * scale;
          const ly = oy + topPt[1] * scale - 8;
          const text = `${proj.name} · ${Number(proj.height).toFixed(1)}m`;
          ctx.font = "600 11px Inter, sans-serif";
          const tw = ctx.measureText(text).width + 10;
          ctx.fillStyle = isSel ? "rgba(217, 119, 6, 0.92)" : "rgba(15, 23, 42, 0.82)";
          ctx.fillRect(lx - 4, ly - 13, tw, 18);
          ctx.fillStyle = "#ffffff";
          ctx.textAlign = "left";
          ctx.fillText(text, lx + 1, ly);
        }
      }
      ctx.restore();
    }
  }

  _renderAtlas(ctx, cw, ch) {
    const b = this.state.getPrimarySelectedBuilding();
    if (!b) {
      ctx.fillStyle = "#94a3b8";
      ctx.font = "13px Inter, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("Select a building in 3D to inspect its reconstructed Facade Texture Atlas", cw / 2, ch / 2);
      return;
    }
    if (!this.atlasImg) {
      ctx.fillStyle = "#94a3b8";
      ctx.font = "13px Inter, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(`Click "Proceed" or "Reconstruct Selected" to bake facades for ${b.name || b.id}`, cw / 2, ch / 2);
      return;
    }
    const { ox, oy, scale } = this._getImageTransform(this.atlasImg);
    ctx.drawImage(
      this.atlasImg,
      ox,
      oy,
      this.atlasImg.naturalWidth * scale,
      this.atlasImg.naturalHeight * scale
    );
  }
}
