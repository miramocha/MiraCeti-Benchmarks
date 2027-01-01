# Single-image scene reading: MoGe-2 and GeoCalib

## Question

Are MoGe-2 and GeoCalib accurate and fast enough, from one picture, to give a rough local map of a scene? The scored set is 23 CetiSpace looks of four splat rooms, run on an RTX 4070 and on a Framework Desktop.

## Setup

- **Date:** 2026-12-31 on the RTX 4070. Framework Desktop rerun on 2027-01-01.
- **Issue:** MiraCeti #305 (private repo).
- **RTX 4070:** Windows PC, NVIDIA GeForce RTX 4070 (12 GB), CUDA torch 2.14.1+cu130. Start of the first run: 5330 MiB used, 6681 MiB free of 12282 MiB.
- **Framework Desktop:** Ubuntu, AMD Ryzen AI Max+ 395, AMD Radeon 8060S. CPU torch 2.14.1+cpu, then ROCm torch 2.14.1+rocm7.2, HIP 7.2.53211, `--device cuda`. `rocminfo`, `rocm-smi`, and `/opt/rocm` were not installed. Torch still saw the GPU.
- **Models:** `microsoft/moge-2-vits-normal`, `microsoft/moge-2-vitb-normal`, `microsoft/moge-2-vitl-normal`. MoGe is pinned to `925b8ed` (moge 2.0.0). GeoCalib from `https://github.com/cvg/GeoCalib.git`. MoGe-2 weights are CC BY-NC-SA 4.0.
- **Looks:** CetiSpace `look()` pictures, 640×480 JPEG quality 0.85, vertical FOV 80°. The eye pose is the VRM head bone. Three.js looks down −Z. MoGe is OpenCV. The scored indoor set is 23 looks of four splat places: Vienna Bedroom, Milano Apartment, Back to the Future Cafe, and Company Restaurant. Each look folder has `frame.jpg` and the recorded eye camera. Photo and scan credits are in [CREDITS.md](CREDITS.md).
- **Other frames:** four Lake Brienz splat looks, scored for FOV and timing only, because that place layout is a coarse box. Ten room and hall mesh-test looks. Seven layout renders. Two Wikimedia living-room photos and one lake look, checked by eye, with no depth ground truth.
- **Harness:** `bench/scene-reading` on MiraCeti branch `spike/305-scene-reading`. That code is not on MiraCeti `main` yet. Capture used a worktree CetiSpace profile on 56883/56884, with `scene_folder` pointed at the same places folder as the live room. The live Hub stack stayed on 56783/56784.
- **Settings:** each MoGe arm ran FP16 and FP32, resolution levels 0, 5, and 9, and three FOV inputs: estimated, known, and GeoCalib. CPU runs skip FP16.

Depth ground truth is a CetiStage splat raycast from the recorded eye, in optical-axis meters, where the scan is half solid. Almost every pixel hits. `apartment-window-ahead` hits 84% because some rays leave through the opening. `layout.glb` on a splat place is a collision box, not furniture.

![Bedroom bed splat depth](overlays/depth/bedroom-bed-ahead-splat-depth.jpg)

`photos/walk-maps/` holds the 10 cm walk maps CetiSpace already uses on the splat places. Depth arrays stay out of this pack.

## Method

Indoor latency includes plane fitting. Peak VRAM is the process peak on the card. Lower depth, angle, and latency values are better. Higher occupancy IoU and recall are better. Bold marks the best MoGe value in that column.

- **Known FOV.** MoGe receives the horizontal FOV converted from the recorded eye vertical FOV.
- **Estimated FOV.** MoGe uses its own FOV estimate. The harness passes no horizontal FOV.
- **GeoCalib FOV.** MoGe receives the horizontal FOV GeoCalib predicted for that look.
- **Optical-axis depth.** Distance along the camera look direction: hit distance times the cosine to the optical axis. This is not ray length.
- **Half solid.** The splat ray multiplies remaining visibility by `(1 - opacity)`. The hit is recorded when remaining visibility drops below 0.5.
- **Per-look median depth error.** Median absolute error, in optical-axis meters, over scored pixels of that look.
- **Per-look p90 depth error.** 90th percentile of those pixel errors.
- **Mean of per-look median / p90.** Mean of the 23 per-look values. The summary field `depth_median_m` stores that mean.
- **Median across looks.** Median of the 23 per-look median depth errors.
- **MoGe point map.** The metric 3D points MoGe returns for the look, in OpenCV camera space.
- **RANSAC plane fit.** Up to 6 planes on the point map, 200 iterations, 3 cm inlier band, at least 50 points. Seed 0.
- **Floor angle error.** For MoGe, the angle between the true floor normal and the fitted plane closest to it. A match worse than 45° is a miss, and the look is left out of the mean. For GeoCalib, the angle between predicted gravity and camera-down.
- **Wall angle error.** For each of the four axis-aligned wall normals, the angle to the closest fitted plane, dropped when that angle is worse than 45°. The look score is the median of the walls that matched.
- **Resolution levels 0 / 5 / 9.** MoGe `resolution_level`. Level 0 uses the low end of the model's token range, level 9 the high end, and level 5 the point halfway between them. The harness default range is 1200 to 3600 tokens, so those levels are 1200, 2533, and 3600 tokens.
- **Occupancy IoU.** Intersection over union of walk-map solid cells and predicted occupied cells, only on cells the look or the fused looks saw. The observed mask comes from ground-truth splat depth for every source. Occupied means a hit in the walk band y 0.2–1.5 m.
- **Fused recall.** After OR-ing every look of a place, the share of observed walk-map solid cells that were predicted occupied.
- **Fused place IoU.** Unweighted mean of the four place IoUs.
- **Splat-ray ceiling.** Occupancy from the ground-truth splat hits. A look sees surfaces, and the walk map fills 10 cm blocks, so this ceiling sits below 1.

The occupancy run scores splat rays from ground-truth depth, then MoGe-2 ViT-S and ViT-L at level 9, FP16, with the recorded eye FOV. One look is scored alone. Then every look from one place is fused with OR.

The HTTP test sends requests to CetiModel `POST /v1/geometry` on the 23 indoor looks, MoGe-2 ViT-S FP16 level 9, known FOV, on the Framework Desktop with ROCm. Warm p50 and p95, n=23. The latency script calls the geometry child directly rather than the 56779 front door. It opens a new connection per request, decodes the image before starting the timer, and excludes request encoding from the HTTP timer. Each arm runs once over each of the 23 looks. Plane fit uses the spike RANSAC settings and runs on the client in both paths.

## Results

### RTX 4070

FP16, known FOV, level 9, 23 indoor splat looks.

| Model | Depth error, mean of per-look median (m) | Depth error, median across looks (m) | Depth error, mean of per-look p90 (m) | Floor angle error (deg) | Floor n | Wall angle error (deg) | Wall n | p50 latency (s) | Peak VRAM (MiB) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `microsoft/moge-2-vits-normal` | 0.289 | 0.249 | 1.032 | 6.15 | 21 | 6.34 | 21 | 0.195 | **1146** |
| `microsoft/moge-2-vitb-normal` | 0.250 | 0.219 | 0.873 | **2.61** | 21 | **4.88** | 22 | **0.185** | 1421 |
| `microsoft/moge-2-vitl-normal` | **0.227** | **0.202** | **0.773** | 2.75 | 21 | 6.00 | 23 | 0.235 | 2291 |

On this card ViT-B is closer on depth than ViT-S (0.250 m against 0.289 m) and a few milliseconds faster (0.185 s against 0.195 s). ViT-S uses less VRAM. GeoCalib peak VRAM is 376 MiB.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/depth-dark.svg">
  <img alt="Mean of per-look median depth error on 23 splat looks: ViT-S 0.289 m, ViT-B 0.250 m, ViT-L 0.227 m" src="charts/depth-light.svg" width="680">
</picture>

ViT-S FP16 level 5 known FOV: mean of per-look median depth error 0.300 m, mean of per-look p90 1.044 m. ViT-S FP16 level 9 with MoGe's own FOV estimate: 0.392 m / 1.094 m. On these scans the larger models beat ViT-S on depth.

ViT-S FP16 level 9 known FOV, per-look median depth error: apartment 0.021–0.191 m, bedroom desk 0.042 m, bedroom window 0.509 m, cafe 0.247–0.465 m, restaurant treadmill 0.705 m, restaurant entrance p90 2.200 m.

GeoCalib mean FOV error 10.43°. Gravity against camera-down is 0.90°. Close-ups still miss FOV: bedroom window 25.11°, magazine shelf 29.98°, treadmill 27.17°, dining-table wall 23.99°.

FP16 and FP32 depth errors matched within a few millimeters.

Full indoor rows are in [`scores/indoor-gt-summary.json`](scores/indoor-gt-summary.json) and [`scores/indoor-gt-rows.jsonl`](scores/indoor-gt-rows.jsonl).

### Framework Desktop ROCm

Same 23 looks. ROCm FP16, known FOV, level 9. The pack has the ROCm summary, not the per-look ROCm rows, so the median-across-looks column is absent here.

| Model | Depth error, mean of per-look median (m) | Depth error, mean of per-look p90 (m) | Floor angle error (deg) | Floor n | Wall angle error (deg) | p50 latency (s) | p95 latency (s) | Peak VRAM (MiB) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `microsoft/moge-2-vits-normal` | 0.289 | 1.031 | 6.80 | 22 | 6.30 | **0.140** | **0.145** | **1000** |
| `microsoft/moge-2-vitb-normal` | 0.250 | 0.874 | 5.07 | 22 | 6.51 | 0.174 | 0.182 | 1276 |
| `microsoft/moge-2-vitl-normal` | **0.227** | **0.773** | **2.84** | 22 | **5.70** | 0.406 | 0.445 | 2147 |

ROCm floor n is 22: only `bedroom-window-ahead` has a null floor fit. Wall n is not stored in the ROCm summary.

CPU p50 latency for ViT-S was about 1.86 s in an earlier Framework run. A later GPU pass overwrote that run's `summary.json`, the per-look CPU rows are gone, and CPU occupancy never wrote a score file. That CPU figure is not backed by `scores/`, and it is over the 1 s look budget.

Depth on the ROCm arm matches the 4070 within a few millimeters. ROCm ViT-S and ViT-B p50 are below the 4070 p50. ROCm ViT-L p50 is 0.406 s.

GPU scores: [`scores/framework-indoor-gt-rocm-summary.json`](scores/framework-indoor-gt-rocm-summary.json), [`scores/framework-indoor-occupancy-rocm.json`](scores/framework-indoor-occupancy-rocm.json).

### Occupancy

RTX 4070. One-look IoU is the mean of 23 looks. Fused place IoU is the unweighted mean of the four place IoUs.

| Source | One look IoU | Fused place IoU | Fused recall |
| --- | --- | --- | --- |
| Splat rays | 0.600 | 0.619 | 0.731 |
| ViT-S | 0.303 | 0.360 | 0.541 |
| ViT-L | 0.308 | **0.374** | 0.536 |

Fused place IoU by place, next to those means:

| Place | Splat rays | ViT-S | ViT-L |
| --- | --- | --- | --- |
| Apartment | 0.756 | 0.464 | 0.495 |
| Bedroom | 0.614 | 0.187 | 0.185 |
| Cafe | 0.543 | 0.425 | 0.438 |
| Restaurant | 0.564 | 0.364 | 0.379 |

ViT-S fused IoU runs from 0.187 on the bedroom to 0.464 on the apartment. ViT-L runs from 0.185 to 0.495.

ROCm occupancy place IoU: splat 0.619, ViT-S 0.360, ViT-L 0.374. Fused recall: splat 0.731, ViT-S 0.541, ViT-L 0.536.

| Place | Splat rays | ViT-S | ViT-L |
| --- | --- | --- | --- |
| Apartment | 0.756 | 0.464 | 0.495 |
| Bedroom | 0.614 | 0.187 | 0.185 |
| Cafe | 0.543 | 0.425 | 0.438 |
| Restaurant | 0.564 | 0.364 | 0.379 |

Scores: [`scores/indoor-occupancy.json`](scores/indoor-occupancy.json), [`scores/framework-indoor-occupancy-rocm.json`](scores/framework-indoor-occupancy-rocm.json).

### Looks, side by side

Each strip is the look photo, splat-ray occupancy, ViT-S occupancy, and ViT-L occupancy. IoU is the 4070 one-look score.

Apartment living room:

![Apartment living room: look, splat occupancy, ViT-S occupancy, ViT-L occupancy](overlays/side-by-side/apartment-living-room-ahead.jpg)

Bedroom desk:

![Bedroom desk: look, splat occupancy, ViT-S occupancy, ViT-L occupancy](overlays/side-by-side/bedroom-desk-ahead.jpg)

Cafe entrance:

![Cafe entrance: look, splat occupancy, ViT-S occupancy, ViT-L occupancy](overlays/side-by-side/cafe-entrance-ahead.jpg)

Restaurant kitchen:

![Restaurant kitchen: look, splat occupancy, ViT-S occupancy, ViT-L occupancy](overlays/side-by-side/restaurant-kitchen-ahead.jpg)

Bedroom window: close glass, splat IoU 0.254, ViT-S IoU 0.000.

![Bedroom window failure: look, splat occupancy, ViT-S occupancy, ViT-L occupancy](overlays/side-by-side/bedroom-window-ahead.jpg)

Restaurant treadmill: close-up, ViT-S per-look median depth error 0.705 m, ViT-S occupancy IoU 0.081.

![Restaurant treadmill failure: look, splat occupancy, ViT-S occupancy, ViT-L occupancy](overlays/side-by-side/restaurant-treadmill-ahead.jpg)

Overlay colors: gray is walk-map solid; dark is observed free; green is a hit (observed, solid, predicted occupied); red is a miss (observed, solid, predicted free); blue is extra (observed, free, predicted occupied). Unseen cells stay gray if solid, otherwise the dark background.

The same four columns from files already in this folder:

| Look | Photo | Splat occupancy | ViT-S occupancy | ViT-L occupancy |
| --- | --- | --- | --- | --- |
| Apartment living room | ![](photos/indoor/apartment-living-room-ahead/frame.jpg) | ![](overlays/apartment-living-room-ahead-splat-occupancy.png) | ![](overlays/apartment-living-room-ahead-vits-occupancy.png) | ![](overlays/apartment-living-room-ahead-vitl-occupancy.png) |
| Bedroom window | ![](photos/indoor/bedroom-window-ahead/frame.jpg) | ![](overlays/bedroom-window-ahead-splat-occupancy.png) | ![](overlays/bedroom-window-ahead-vits-occupancy.png) | ![](overlays/bedroom-window-ahead-vitl-occupancy.png) |

Per-look overlays are in [`overlays/`](overlays/). Fused cafe maps:

![Cafe fused splat occupancy](overlays/cafe-fused-splat-occupancy.png)
![Cafe fused ViT-S occupancy](overlays/cafe-fused-vits-occupancy.png)

Bedroom ViT-S fusion paints extra solid cells on the free floor:

![Bedroom fused ViT-S occupancy](overlays/bedroom-fused-vits-occupancy.png)

### Lake looks

Four splat pictures, recorded 80° FOV.

GeoCalib vertical FOV: plaza 71.2°, railing 83.1°, waterfront 65.1°, waterfront look-at-spot 74.9°. Mean error about 8°.

MoGe-2 FP16 level 9 estimated FOV, mean error: ViT-S 8.3°, ViT-B 8.8°, ViT-L 10.4°. p50 stayed under 0.25 s.

### HTTP

Framework Desktop, ROCm, torch 2.14.1+rocm7.2. The first cold request takes 3.705 s, with 2.044 s of that in model load.

| Path | Plane fit | p50 (s) | p95 (s) |
| --- | --- | --- | --- |
| In-process | no | 0.225 | 0.242 |
| In-process | yes | 0.395 | 0.581 |
| HTTP | no | 0.403 | 0.440 |
| HTTP | yes | 0.614 | 0.960 |

On ROCm, warm p50 and p95 for both paths are under 1 s. With the spike plane fit, HTTP p95 is 0.960 s. Peak torch VRAM is 278 MiB allocated and 1234 MiB reserved. Scores: [`scores/framework-cetimodel-geometry-rocm.json`](scores/framework-cetimodel-geometry-rocm.json).

### Mesh test and layout renders

Ten room and hall looks, layout raycast ground truth. GeoCalib FOV error 17.20°, gravity 15.83°. Close wall frames drive that mean. MoGe-2 ViT-S FP16 level 9 known FOV: mean of per-look median depth error 0.303 m, mean of per-look p90 0.731 m. ViT-L on those meshes scored 1.893 m. That ranking does not carry over to the splat rooms.

Layout renders are flat-shaded meshes, not CetiSpace looks. GeoCalib FOV on them is poor (37.40° mean error). Known FOV is the useful arm there.

### Eye check

- Lake Brienz look: ViT-S, ViT-B, and ViT-L all separate the near railing, the plaza, the water, and the far mountains. Sky is masked. GeoCalib vertical FOV 73.3°, gravity within 1° of camera down.
- Germany living room: sofa in front, doorway behind, shelves on the left wall. ViT-S and ViT-B agree. GeoCalib vertical FOV 35.7°.
- New Orleans living room: table and sofa near, fireplace mid, bright doorway far. ViT-B and ViT-L agree. GeoCalib vertical FOV 49.2°.
- Layout room: depth follows the near wall and the opening. GeoCalib vertical FOV 9.4° on that frame.

## Reading

- **ViT-L is the most accurate splat model.** On the 23 looks it scores 0.227 m mean of per-look median depth error and 0.773 m mean of per-look p90, at 0.235 s and 2291 MiB on the 4070.
- **The default on the RTX 4070 is MoGe-2 ViT-S, FP16, level 9, known FOV.** That arm scores 0.289 m at 0.195 s and 1146 MiB. ViT-B on this card is closer on depth (0.250 m) and a few milliseconds faster (0.185 s), at 1421 MiB. ViT-S uses less VRAM.
- **The default on the Framework Desktop with ROCm is the same ViT-S arm.** It scores 0.289 m at 0.140 s and 1000 MiB. ViT-B is 0.250 m at 0.174 s. ViT-L is 0.227 m at 0.406 s.
- **CetiModel `/v1/geometry` on that ROCm box stays inside a 1 s look budget at warm p50 and p95.** HTTP p50 is 0.403 s without plane fit and 0.614 s with the spike plane fit, n=23.
- **On ROCm, HTTP p50 is about 179 ms above in-process without plane fit and about 219 ms above with plane fit.** Without plane fit, HTTP p50 is 403.4 ms against 224.8 ms in-process. With plane fit, HTTP p50 is 613.6 ms against 395.1 ms in-process. These gaps are differences between percentiles. The HTTP timer starts after the client has decoded the image, and it excludes request encoding. It includes sending the request, server-side decode, geometry, compressing and sending the depth result, and decoding that response. Plane fit runs on the client in both paths. The earlier ~11 ms figure comes from 3 Lake Brienz frames in the old harness and does not describe this endpoint.
- **Framework CPU is not recommended.** The earlier ViT-S CPU p50 of about 1.86 s is over the 1 s look budget, and that score file is gone.
- **Use ViT-L when about 40 ms extra is fine** and the picture is a scanned room.
- **Use the recorded eye FOV.** Estimated FOV and GeoCalib FOV are fallbacks for pictures that have no camera FOV.
- **Walking stays on the scan walk map.** A look sees only some surfaces. Fusing a few looks still leaves a partial map. Bedroom fusion paints extra solid cells on free floor. The occupancy picture is useful as a local view of what was seen. Fused ViT-S IoU is 0.360, against a splat-ray ceiling of 0.619.

## Limits

- 23 looks from four splat places. Means hide place spread.
- Depth columns that say mean of per-look median are means of the 23 per-look medians.
- Occupancy IoU uses observed cells, not the full walk map.
- HTTP timing is CetiModel `/v1/geometry` on the 23 indoor looks, on the Framework Desktop with ROCm.
- The RTX 4070 run of this endpoint is pending a rerun.
- The earlier n=3 Lake Brienz measurement in `scores/http.json` uses the previous harness and is superseded by these results.
- Framework CPU latency is not backed by a file in `scores/`. The CPU score file was overwritten.
- ROCm per-look rows are not in `scores/`, so the median across looks is reported for the 4070 only.
- The ROCm summary has no wall n.
- Mesh and layout pictures are not scanned rooms. ViT-L depth on those meshes is much worse than on the splat looks.
