# Single-image scene reading: MoGe-2 and GeoCalib

On the RTX 4070, MoGe-2 ViT-S FP16 level 9 with the recorded CetiSpace eye FOV reads the 23 splat looks at a mean per-look median depth error of 0.29 m and a mean per-look p90 of 1.03 m, at 0.20 s p50 including plane fit. ViT-L is closer on those scans (0.23 m / 0.77 m) at 0.24 s. Picture occupancy stays a local overlay: fused ViT-S IoU is 0.36 against a splat-ray ceiling of 0.62, so CetiSpace walking stays on the scan walk map.

This is [MiraCeti #305](https://github.com/miramocha/MiraCeti/issues/305), under epic [#304](https://github.com/miramocha/MiraCeti/issues/304). CetiModel is the planned host for the chosen MoGe-2 weights. CetiSense fits planes, builds the walkable grid, and caches the reading. CetiAct navigates.

## RTX 4070

Windows PC, NVIDIA GeForce RTX 4070 (12 GB), CUDA torch 2.14.1+cu130. MoGe-2 FP16, known FOV, level 9, 23 indoor splat looks. Depth columns are the mean of the 23 per-look medians and p90s in [`scores/indoor-gt-rows.jsonl`](scores/indoor-gt-rows.jsonl). Floor is the mean of looks that have a floor fit (21 looks for ViT-S).

| Model | Depth median | Depth p90 | Floor | p50 | Peak VRAM |
| --- | --- | --- | --- | --- | --- |
| ViT-S | 0.29 m | 1.03 m | 6.2° | 0.20 s | 1146 MiB |
| ViT-B | 0.25 m | 0.87 m | 2.6° | 0.19 s | 1421 MiB |
| ViT-L | 0.23 m | 0.77 m | 2.8° | 0.24 s | 2291 MiB |

On this card ViT-B is a few milliseconds faster than ViT-S and closer on depth. ViT-S uses less VRAM. GeoCalib peak VRAM is 376 MiB. Start of the first run: 5330 MiB used, 6681 MiB free of 12282 MiB.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/depth-dark.svg">
  <img alt="Mean per-look median depth error on 23 splat looks: ViT-S 0.29 m, ViT-B 0.25 m, ViT-L 0.23 m" src="charts/depth-light.svg" width="680">
</picture>

Occupancy unprojects a look onto that place's 10 cm walk map. Scores use cells a splat ray hit. One-look IoU is the mean of 23 looks. Fused place IoU is the mean of the four places.

| Source | One look IoU | Fused place IoU | Fused recall |
| --- | --- | --- | --- |
| Splat rays | 0.60 | 0.62 | 0.73 |
| ViT-S | 0.30 | 0.36 | 0.54 |
| ViT-L | 0.31 | 0.37 | 0.54 |

| Place | Splat rays | ViT-S | ViT-L |
| --- | --- | --- | --- |
| Apartment | 0.76 | 0.46 | 0.50 |
| Bedroom | 0.61 | 0.19 | 0.18 |
| Cafe | 0.54 | 0.42 | 0.44 |
| Restaurant | 0.56 | 0.36 | 0.38 |

## Framework Desktop

Ubuntu, AMD Ryzen AI Max+ 395, AMD Radeon 8060S. Same 23 looks. ROCm torch 2.14.1+rocm7.2, HIP 7.2.53211, `--device cuda`. `rocminfo`, `rocm-smi`, and `/opt/rocm` were not installed. Torch still saw the GPU.

ROCm FP16, known FOV, level 9:

| Model | Depth median | Depth p90 | Floor | p50 | p95 | Peak VRAM |
| --- | --- | --- | --- | --- | --- | --- |
| ViT-S | 0.289 m | 1.031 m | 6.80° | 0.140 s | 0.145 s | 1000 MiB |
| ViT-B | 0.250 m | 0.874 m | 5.07° | 0.174 s | 0.182 s | 1276 MiB |
| ViT-L | 0.227 m | 0.773 m | 2.84° | 0.406 s | 0.445 s | 2147 MiB |

ROCm occupancy place IoU: splat 0.619, ViT-S 0.360, ViT-L 0.374.

| Place | Splat rays | ViT-S | ViT-L |
| --- | --- | --- | --- |
| Apartment | 0.756 | 0.464 | 0.495 |
| Bedroom | 0.614 | 0.187 | 0.185 |
| Cafe | 0.543 | 0.425 | 0.438 |
| Restaurant | 0.564 | 0.364 | 0.379 |

CPU torch 2.14.1+cpu, FP32, known FOV, level 9, as reported in the Framework run notes. The CPU summary file is not in `scores/`. CPU occupancy was stopped and has no score.

| Model | Depth median | Depth p90 | Floor | p50 | p95 |
| --- | --- | --- | --- | --- | --- |
| ViT-S | 0.289 m | 1.031 m | 6.39° | 1.86 s | 2.00 s |
| ViT-B | 0.250 m | 0.874 m | 3.69° | 2.19 s | 2.40 s |
| ViT-L | 0.227 m | 0.773 m | 2.60° | 3.56 s | 3.74 s |

Depth on both Framework arms matches the 4070 within a few millimeters. ROCm ViT-S and ViT-B p50 are below the 4070 p50. ROCm ViT-L p50 is 0.406 s. CPU p50 is above 1.8 s.

GPU scores: [`scores/framework-indoor-gt-rocm-summary.json`](scores/framework-indoor-gt-rocm-summary.json), [`scores/framework-indoor-occupancy-rocm.json`](scores/framework-indoor-occupancy-rocm.json).

## Looks, side by side

Each strip is the look photo, splat-ray occupancy, ViT-S occupancy, and ViT-L occupancy. Overlay colors: gray is walk-map solid, dark is observed free, green is a hit, red is a miss, blue is extra solid. IoU is the 4070 one-look score from [`scores/indoor-occupancy.json`](scores/indoor-occupancy.json).

Apartment living room, a typical indoor look:

![Apartment living room: look, splat occupancy, ViT-S occupancy, ViT-L occupancy](overlays/side-by-side/apartment-living-room-ahead.jpg)

Bedroom desk:

![Bedroom desk: look, splat occupancy, ViT-S occupancy, ViT-L occupancy](overlays/side-by-side/bedroom-desk-ahead.jpg)

Cafe entrance:

![Cafe entrance: look, splat occupancy, ViT-S occupancy, ViT-L occupancy](overlays/side-by-side/cafe-entrance-ahead.jpg)

Restaurant kitchen:

![Restaurant kitchen: look, splat occupancy, ViT-S occupancy, ViT-L occupancy](overlays/side-by-side/restaurant-kitchen-ahead.jpg)

Bedroom window: close glass, splat IoU 0.254, ViT-S IoU 0.000.

![Bedroom window failure: look, splat occupancy, ViT-S occupancy, ViT-L occupancy](overlays/side-by-side/bedroom-window-ahead.jpg)

Restaurant treadmill: close-up, ViT-S depth median 0.70 m, ViT-S occupancy IoU 0.081.

![Restaurant treadmill failure: look, splat occupancy, ViT-S occupancy, ViT-L occupancy](overlays/side-by-side/restaurant-treadmill-ahead.jpg)

The same four columns can be built from files already in this folder, with no extra images:

| Look | Photo | Splat occupancy | ViT-S occupancy | ViT-L occupancy |
| --- | --- | --- | --- | --- |
| Apartment living room | ![](photos/indoor/apartment-living-room-ahead/frame.jpg) | ![](overlays/apartment-living-room-ahead-splat-occupancy.png) | ![](overlays/apartment-living-room-ahead-vits-occupancy.png) | ![](overlays/apartment-living-room-ahead-vitl-occupancy.png) |
| Bedroom window | ![](photos/indoor/bedroom-window-ahead/frame.jpg) | ![](overlays/bedroom-window-ahead-splat-occupancy.png) | ![](overlays/bedroom-window-ahead-vits-occupancy.png) | ![](overlays/bedroom-window-ahead-vitl-occupancy.png) |

GitHub renders that table. The strips above stay easier to scan because the four panels share one width and one caption row.

Per-look overlays are in [`overlays/`](overlays/). Fused cafe maps:

![Cafe fused splat occupancy](overlays/cafe-fused-splat-occupancy.png)
![Cafe fused ViT-S occupancy](overlays/cafe-fused-vits-occupancy.png)

Bedroom ViT-S fusion paints extra solid cells on the free floor:

![Bedroom fused ViT-S occupancy](overlays/bedroom-fused-vits-occupancy.png)

## Setup

- **Date:** 2026-12-31 on the 4070. Framework Desktop rerun on 2027-01-01.
- **Models:** `microsoft/moge-2-vits-normal`, `microsoft/moge-2-vitb-normal`, `microsoft/moge-2-vitl-normal`. MoGe is pinned to `925b8ed` (moge 2.0.0). GeoCalib from `https://github.com/cvg/GeoCalib.git`.
- **Looks:** CetiSpace `look()` pictures, 640×480 JPEG quality 0.85, vertical FOV 80°. The eye pose is the VRM head bone. Three.js looks down −Z. MoGe is OpenCV.
- **Harness:** `bench/scene-reading` on MiraCeti branch `spike/305-scene-reading`. That code is not on MiraCeti `main` yet. Capture used a worktree CetiSpace profile on 56883/56884, with `scene_folder` pointed at the same places folder as the live room. The live Hub stack stayed on 56783/56784.

MoGe-2 weights are CC BY-NC-SA 4.0. Photo and scan credits are in [CREDITS.md](CREDITS.md).

The scored indoor set is 23 CetiSpace looks of four splat places: Vienna Bedroom, Milano Apartment, Back to the Future Cafe, and Company Restaurant. Each look folder has `frame.jpg` and the recorded eye camera.

Depth ground truth on those looks is a CetiStage splat raycast from the recorded eye: optical-axis meters where the scan is half solid. Almost every pixel hits. `apartment-window-ahead` hits 84% because some rays leave through the opening. `layout.glb` on a splat place is a collision box, not furniture.

![Bedroom bed splat depth](overlays/depth/bedroom-bed-ahead-splat-depth.jpg)

Lake Brienz has four splat looks. That place layout is a coarse box, so those frames were scored for FOV and timing only.

The room and hall looks are a mesh test. The room draws a simple mesh. The hall draws its layout mesh plus an outdoor sky. Those pictures are not a scanned room.

Two Wikimedia living-room photos and one lake look were checked by eye. They have no depth ground truth.

`photos/walk-maps/` holds the 10 cm walk maps CetiSpace already uses on the splat places. Depth arrays stay out of this pack.

## Method

Each MoGe arm ran FP16 and FP32, resolution levels 0, 5, and 9, and three FOV inputs: MoGe's own estimate, the recorded eye FOV, and GeoCalib. Latency includes plane fitting. Peak VRAM is the process peak on the card.

Occupancy marks cells with a hit in the walk band, y in 0.2–1.5 m. One look is scored alone. Then every look from one place is fused with OR. Splat-ray occupancy is the ceiling: the walk map fills 10 cm opacity blocks, and a look only hits surfaces.

Localhost HTTP timed GeoCalib and MoGe-2 ViT-S FP16 level 9 with known FOV, JPEG body, three frames. Extra time is the median of per-frame HTTP minus in-process times.

## Other 4070 arms

ViT-S level 5 known FOV is 0.30 m / 1.04 m. ViT-S estimated FOV is 0.39 m / 1.09 m. On these scans the larger models beat ViT-S on depth.

ViT-S FP16 level 9 known FOV, per-frame median: apartment 0.02–0.19 m, bedroom desk 0.04 m, bedroom window 0.51 m, cafe 0.25–0.46 m, restaurant treadmill 0.70 m, restaurant entrance p90 2.20 m.

GeoCalib mean FOV error 10.4°. Gravity against camera down is 0.9°. Close-ups still miss FOV: bedroom window 25°, magazine shelf 30°, treadmill 28°, dining-table wall 24°. Use the recorded eye FOV. MoGe estimated FOV and GeoCalib FOV are fallbacks for pictures that have no camera FOV.

FP16 and FP32 depth errors matched within a few millimeters.

Full indoor rows are in [`scores/indoor-gt-summary.json`](scores/indoor-gt-summary.json) and [`scores/indoor-gt-rows.jsonl`](scores/indoor-gt-rows.jsonl).

### Lake looks

Four splat pictures, recorded 80° FOV.

GeoCalib vertical FOV: plaza 71.2°, railing 83.1°, waterfront 65.1°, waterfront look-at-spot 74.9°. Mean error about 8°.

MoGe-2 FP16 level 9 estimated FOV, mean error: ViT-S 8.3°, ViT-B 8.8°, ViT-L 10.4°. p50 stayed under 0.25 s.

### HTTP

| Model | Local p50 | HTTP p50 | Extra p50 | Extra p95 |
| --- | --- | --- | --- | --- |
| GeoCalib | 0.226 s | 0.235 s | 0.021 s | 0.040 s |
| MoGe-2 ViT-S FP16 level 9, known FOV | 0.083 s | 0.091 s | 0.011 s | 0.012 s |

These rows are [`scores/http.json`](scores/http.json), n=3. Local p50 here is below the indoor ViT-S p50 of 0.20 s, which includes plane fit. A CetiModel `/v1/geometry` hop of this size stays inside a 1 s look budget on this card for the timed call.

### Mesh test and layout renders

Ten room and hall looks, layout raycast ground truth. GeoCalib FOV error 17.2°, gravity 15.8°. Close wall frames drive that mean. MoGe-2 ViT-S FP16 level 9 known FOV: depth median 0.30 m, p90 0.73 m. ViT-L on those meshes scored 1.89 m median. That ranking does not carry over to the splat rooms.

Layout renders are flat-shaded meshes, not CetiSpace looks. GeoCalib FOV on them is poor (37° mean error). Known FOV is the useful arm there.

### Eye check

- Lake Brienz look: ViT-S, ViT-B, and ViT-L all separate the near railing, the plaza, the water, and the far mountains. Sky is masked. GeoCalib vertical FOV 73.3°, gravity within 1° of camera down.
- Germany living room: sofa in front, doorway behind, shelves on the left wall. ViT-S and ViT-B agree. GeoCalib vertical FOV 35.7°.
- New Orleans living room: table and sofa near, fireplace mid, bright doorway far. ViT-B and ViT-L agree. GeoCalib vertical FOV 49.2°.
- Layout room: depth follows the near wall and the opening. GeoCalib vertical FOV 9.4° on that frame.

## Recommendation

On the RTX 4070, load **MoGe-2 ViT-S, FP16, resolution level 9, known CetiSpace eye FOV**, plus RANSAC plane fit, when VRAM beside the 5.3 GiB already on the card is the constraint. That arm scored 0.29 m / 1.03 m at 0.20 s. ViT-B on this card is 0.25 m / 0.87 m at 0.19 s. ViT-L is 0.23 m / 0.77 m at 0.24 s and 2291 MiB. Use ViT-L when the picture is a scanned room and the extra 40 ms is fine.

On the Framework Desktop with ROCm, the same ViT-S arm is 0.289 m at 0.140 s and 1000 MiB. ViT-B is 0.250 m at 0.174 s. ViT-L is 0.227 m at 0.406 s. CPU FP32 ViT-S is 1.86 s, above a 1 s look budget.

Occupancy from pictures is a local overlay. Fused ViT-S IoU is 0.36, against a splat-ray ceiling of 0.62. Bedroom fusion is the weak place (ViT-S 0.19). CetiSpace walking stays on the scan walk map.

This run does not add a CetiSense scene-reading endpoint. Serving the GPU model on CetiModel is a later step.

## Caveats

- 23 looks from four splat places. Means hide place spread.
- Depth “median” in the tables is the mean of per-look medians. See the rows file for each look.
- Occupancy IoU uses cells a splat ray hit, not the full walk map.
- HTTP timing is three localhost frames.
- Framework CPU rows are not backed by a file in `scores/`.
- Mesh and layout pictures are not scanned rooms. ViT-L depth on those meshes is much worse than on the splat looks.
