# SkopjeTexturizer

Interactive, non-blocking 3D/2D web studio for reconstructing and painting 3D OpenStreetMap (OSM) building facades from Street View captures.

## Key Capabilities

1. **Street-View Manifest Ingestion (`manifest.csv`)**
   - Defaults to `D:\SkopjeTexturizer\points_skopje_height_10k` on Windows (or pass `--data-dir` / enter path in the UI).
   - Auto-detects common CSV column names (`filename`/`image_path`, `lat`/`latitude`, `lon`/`longitude`, `yaw`/`heading`, `pitch`, `roll`, `fov`, `camera_height`).
   - Includes a built-in **Skopje Demo Dataset** generator so you can test the full pipeline end-to-end immediately.

2. **Automatic OSM Building Download**
   - Downloads OSM building footprints in the padded bounding box of your captured street-view images via the Overpass API (with mirror fallback & local JSON cache).
   - Projects WGS84 coordinates into a local metric tangent plane `(East X, Up Y, North Z)` and computes line-of-sight visibility links between cameras and buildings.

3. **Ultralytics YOLO26 Building Segmentation**
   - Integrates **YOLO26 Semantic Segmentation** (`yolo26s-sem.pt`, `yolo26n-sem.pt`, `yolo26m-sem.pt` pretrained on Cityscapes 19 classes) to strictly isolate `building` & `wall` pixels while masking out `vegetation`, `sky`, `road`, `sidewalk`, `car`, `person`, and `pole`.
   - Also supports `yolo26s-seg.pt` (COCO instance segmentation) and an automatic OpenCV sky/vegetation heuristic fallback if weights are unavailable offline.

4. **Multi-View Height Matching & Camera Pose/FOV Calibration**
   - Estimates each building's true height from the segmented roofline across all observing street-view cameras.
   - Optimizes per-camera corrections (`dx, dz, d_yaw, d_pitch, d_fov`) using Powell optimization to maximize IoU & edge alignment between projected 3D OSM prisms and the YOLO26 building mask.
   - Provides interactive fine-tuning sliders in the Inspector with live 2D wireframe projection updates.

5. **3D Facade Reconstruction & Pluggable Texture Modeling**
   - Projects unoccluded, YOLO26-masked street-view pixels onto each OSM building facade wall using viewing-angle & proximity-weighted multi-view blending, producing per-facade textures and a combined UV atlas.
   - Exposes a clean [`FacadeTextureModel`](backend/facade_reconstructor.py) hook for plugging in future procedural/neural facade texture modeling algorithms.

6. **Non-Blocking Studio UI**
   - **3D Viewer (Three.js)**: Scroll (zoom), Pan, Rotate/Orbit, Click & Shift+Click Select/Deselect, Iso/Top/Street camera presets, textured OSM prisms, camera frustums, sightlines.
   - **2D Viewer (HTML5 Canvas)**: Scroll-zoom & pan, YOLO26 mask overlay with opacity slider, live 3D OSM wireframe overlay, and Facade Texture Atlas tab.
   - **Controls**: Proceed (Start/Resume), Pause, Stop, Save, Restore, Clear, Undo (`Ctrl+Z`), Redo (`Ctrl+Y`), and live WebSocket progress bars per stage.

## Quick Start

```bash
pip install -r requirements.txt
python run.py --data-dir "D:\SkopjeTexturizer\points_skopje_height_10k"
```

Then open `http://localhost:8000` in your browser.

## Small-Region Workflow

1. Click **Choose Region**, draw a rectangle over a small part of Skopje, then confirm the OSM download. The region is limited to 2 km in each dimension.
2. Click **Capture & Load** and confirm the requested view count. The planner requests up to three facade views per building, aimed from just outside each building's longest OSM edges.
3. SkopjeTexturizer opens the SkopjeImagery Chrome workflow, writes the images and `manifest.csv` locally, and adds each successful image to this workspace as soon as it is captured.
4. Use the footer controls to pause/resume, stop, or clear active work. **Clear** can also delete SkopjeTexturizer's region capture files on disk. After capture, use **Proceed** to run segmentation, calibration, and facade reconstruction.

The capture planner and browser workflow are integrated into this codebase and follow the batch and camera-aiming logic from [SkopjeImagery](https://github.com/mdimitri/SkopjeImagery). Plans are written under `cache/capture_plans/`; captured files go under `captures/`. Install `requirements.txt` and have Google Chrome installed. The first run may show a Chrome consent or sign-in prompt.
