# SkopjeTexturizer

Interactive, non-blocking 3D/2D web studio for reconstructing and painting 3D OpenStreetMap (OSM) building facades from Street View captures.

## One-click setup on Windows

Windows 11 x64 is recommended. Setup also runs on Windows 10 x64, where [Playwright browser automation](https://playwright.dev/python/docs/intro#system-requirements) is outside the supported desktop versions. Windows 7, 8 and 8.1 cannot run [current Chrome](https://support.google.com/chrome/a/answer/7100626).

On x64 Windows, put the entire project in a writable folder with several GB free. Double-click [imageCapture.exe](imageCapture.exe) or [libraryExplorer.exe](libraryExplorer.exe). Either app can go first. The matching BAT files run the same setup. Keep the whole folder together.

The first launch needs internet access. Setup reuses compatible software and installs missing Python, Google Chrome, the Microsoft Visual C++ runtime, Python packages and the YOLO building model. Windows may ask for permission. Leave the window open until the app starts. If setup is interrupted, launch again to retry. Both apps share `.venv`. Setup saves unusable environments as `.venv-backup-*`.

The launcher tries to install CUDA-enabled PyTorch on fresh environments when NVIDIA reports CUDA 12.6 or newer. Atlas GPU processing still needs compatible NVIDIA hardware and drivers. Optional cached depth and facade models are separate.

### ZIP installation and updates

Download [the main branch ZIP](https://github.com/mdimitri/SkopjeTexturizer/archive/refs/heads/main.zip) and **Extract All** before running either launcher. Keep the included `.skopje-version.txt` file. No Git installation or GitHub sign-in is needed. Older ZIPs without this updater need a fresh download. Keep your previous folder until you have copied your work across.

Both EXEs and BATs check for updates at launch. **Update and sync** installs the displayed version for both apps. **Use current version**, Escape or closing the prompt skips this launch. Offline checks leave the current version available. Restart any other open app to load the new files.

ZIP installs follow GitHub `main`. Setup checks the downloaded files against the selected commit before applying changes to the launchers, runtime code, requirements, assets, README and bundled building library. It leaves local settings, captures, sessions, exports, work folders and extra files alone. If a replacement conflicts with a local edit, setup stops and identifies the file. Back up or move the edit before retrying. After an interruption, relaunch to recover automatically. Keep `.skopje-pending` until recovery completes.

Git clones continue to follow their configured upstream using Git. Sync only fast-forwards and never pushes, resets or stashes your work.

To rebuild both launchers and icons, run `.venv\Scripts\python.exe tools\build_launchers.py`.

## Building Library on a Windows hybrid-GPU laptop

Library Explorer opens a dedicated Chrome process requesting the high-performance GPU. Check **Graphics preference** for the selected adapter, FPS, draw calls and triangle count. Windows and Chrome ultimately select the device.

The launcher serves the library on 127.0.0.1 port 8175 until the dedicated browser closes. It uses its own profile in `%LOCALAPPDATA%\SkopjeTexturizer\LibraryChrome`. Browser-saved designs and settings are separate from the main studio. The original studio launcher remains available.

Generation and transfer show a spinner. Once geometry arrives, the preview adds shells and detail batches over approximately ten updates. The previous view stays interactive during generation. The progress bar tracks preview assembly, so its steps do not predict server time.

## Key Capabilities

1. **Region-first Skopje workflow**
   - Starts on a zoomable OpenStreetMap view centered on Skopje. Draw a rectangle or load a named rectangle from `work/regions/`.
   - Downloads the selected area's OSM building footprints and integrates the SkopjeImagery Chrome capture workflow, with new images loaded as soon as they are saved.

2. **Automatic OSM Building Download**
   - Downloads OSM building footprints in the padded bounding box of your captured street-view images via the Overpass API (with mirror fallback & local JSON cache).
   - Projects WGS84 coordinates into a local metric tangent plane `(East X, Up Y, North Z)` and computes line-of-sight visibility links between cameras and buildings.

3. **Ultralytics YOLO26 Building Segmentation**
   - Integrates **YOLO26 Semantic Segmentation** (`yolo26s-sem.pt`, `yolo26n-sem.pt`, `yolo26m-sem.pt` pretrained on Cityscapes 19 classes) to strictly isolate `building` & `wall` pixels while masking out `vegetation`, `sky`, `road`, `sidewalk`, `car`, `person`, and `pole`.
   - COCO-instance and OpenCV fallback masks remain available for display, but height, facade color, and element fitting accept only YOLO26 Cityscapes semantic building/wall masks. No other class pixels enter those fits.

4. **Multi-View Height Matching & Camera Pose/FOV Calibration**
   - Refines each OSM height from the building-only roofline across all observing street-view cameras.
   - Optimizes per-camera corrections (`dx, dz, d_yaw, d_pitch, d_fov`) using Powell optimization to maximize IoU & edge alignment between projected 3D OSM prisms and the YOLO26 building mask.
   - Provides interactive fine-tuning sliders in the Inspector with live 2D wireframe and element projection updates.

5. **Facade Color & 3D Element Fitting**
   - Uses one building-mask color vote per observing camera, then assigns the majority color to each facade and detected opening.
   - Fits rectangular window and door shapes to the rectified facade and exposes an 800-category, ex-Yugoslav-focused geometry catalog with 10 low-poly variants per category (8,000 meshes). Other elements can be placed from the inspector catalog.
   - Projects placed elements back into Street View for visual review. Photo texture baking is optional and disabled by default.

6. **Non-Blocking Studio UI**
   - **3D Viewer (Three.js)**: Scroll (zoom), Pan, Rotate/Orbit, Click & Shift+Click Select/Deselect, Iso/Top/Street camera presets, color-matched prisms, low-poly facade elements, camera frustums, sightlines.
   - **2D Viewer (HTML5 Canvas)**: Scroll-zoom & pan, YOLO26 mask overlay with opacity slider, live prism and element projections, and an optional Facade Texture Atlas tab.
   - **Controls**: Proceed (Start/Resume), Pause, Stop, Save, Restore, Clear, Undo (`Ctrl+Z`), Redo (`Ctrl+Y`), and live WebSocket progress bars per stage.

## Quick Start

```bash
pip install -r requirements.txt
python run.py
```

Then open `http://localhost:8000` in your browser. The **Building Library** button in the top bar shows the Skopje building types and parts with a 3D preview.

## Element Mesh Atlas

The researched inventory contains 800 geometry-first exterior facade categories with 10 procedural low-poly variants each (8,000 models). It gives first-class coverage to negative geometry (recesses, pockets, divots, slots, cut-outs, chamfers and perforations), positive geometry (extrusions, ribs, folded forms, frames, shells and cantilevers), plus openings, balconies, facade systems, ornament, services and regional details. The category list and model inventory are in `assets/facade_element_categories.md`, `assets/facade_element_categories.csv`, and `assets/facade_element_inventory.csv`. Research notes and sources are in `assets/facade_element_taxonomy_sources.md`.

Regenerate the JPEG mosaic (with a progressive preview replaced after each mesh) using:

```powershell
.\tools\render_element_atlas.ps1
```

## Small-Region Workflow

1. On a fresh launch, the app opens a zoomable OpenStreetMap view centered on Skopje. Building outlines become clearer as you zoom in; drag to pan and draw a rectangle around your work area.
2. Name and save useful areas. They are stored as JSON boxes under `work/regions/` and can be loaded on the next launch. Areas over 2 km per side need the **Allow large area** override.
3. Confirm **Load OSM Buildings** to fetch the footprints inside the selection. Large regions download in repeatable overlapping tiles and stream available buildings into the workspace. The 3D view renders the nearest 2,000 buildings around the current view center with simplified geometry; panning moves that window across the complete loaded region. Then click **Capture & Load** and confirm the requested view count. The planner requests up to three facade views per building, aimed from just outside each building's longest OSM edges.
   Use **Refresh OSM** to keep the active area and force a fresh OSM download instead of reusing the local tile cache. Set **Building sample probability** to `1.0` to plan cameras for every building or to `0.35` to include about 35% with a repeatable per-plan sample. **Density by footprint area** adds viewpoints for larger OSM footprints. **Capture resolution** defaults to 720p vertical (720 × 1280).
4. SkopjeTexturizer opens the SkopjeImagery Chrome workflow, writes the images and `manifest.csv` locally, and adds each successful image to this workspace as soon as it is captured.
5. Use the footer controls to pause/resume, stop, or clear active work. **Clear** can also delete SkopjeTexturizer's region capture files on disk. After capture, use **Proceed** to run segmentation, calibration, and facade reconstruction.

After running YOLO26 semantic segmentation, choose **Get extra views** to inspect poorly visible facades. The planner combines coverage across enabled photos in the current scope and distance limit. It flags walls with at least 10% in frame but less than 10% covered by verified building pixels. A low score can result from trees, other obstructions, or camera alignment errors.

Set **Extra views per facade** (1–12, default 2) and review the proposed count. **Capture & segment** requests alternate positions, keeps saved images, and runs segmentation again. Street View may snap different positions to the same panorama. Run calibration and reconstruction again to use the new evidence.

The capture planner and browser workflow are integrated into this codebase and follow the batch and camera-aiming logic from [SkopjeImagery](https://github.com/mdimitri/SkopjeImagery). Plans are written under `cache/capture_plans/`; captured files go under `captures/`. Install `requirements.txt` and have Google Chrome installed. The first run may show a Chrome consent or sign-in prompt.
