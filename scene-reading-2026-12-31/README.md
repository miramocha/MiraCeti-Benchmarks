# Single-image scene reading: MoGe-2 and GeoCalib

## Question

Are single-image geometry models accurate and fast enough for CetiSpace navigation, before a CetiSense scene-reading layer is built? This is [MiraCeti #305](https://github.com/miramocha/MiraCeti/issues/305), under epic [#304](https://github.com/miramocha/MiraCeti/issues/304).

The candidates are MoGe-2 ViT-S, ViT-B, and ViT-L, plus GeoCalib for field of view and gravity. Planes are fit to the MoGe point map with RANSAC.

## Setup

- **Date:** 2026-12-31.
- **Machine:** Windows PC, NVIDIA GeForce RTX 4070 (12 GB), CUDA torch 2.14.1+cu130. Start of the first run: 5330 MiB used, 6681 MiB free of 12282 MiB.
- **Models:** `microsoft/moge-2-vits-normal`, `microsoft/moge-2-vitb-normal`, `microsoft/moge-2-vitl-normal`. MoGe is pinned to `925b8ed` (moge 2.0.0). GeoCalib from `https://github.com/cvg/GeoCalib.git`.
- **Looks:** CetiSpace `look()` pictures, 640×480 JPEG quality 0.85, vertical FOV 80°. The eye pose is the VRM head bone. Three.js looks down −Z. MoGe is OpenCV.
- **Harness:** `bench/scene-reading` on MiraCeti branch `spike/305-scene-reading`. That code is not on MiraCeti `main` yet. Capture used a worktree CetiSpace profile on 56883/56884, with `scene_folder` pointed at the same places folder as the live room. The live Hub stack stayed on 56783/56784.
- **AMD Linux PC:** Framework Desktop, Ubuntu, AMD Ryzen AI Max+ 395, AMD Radeon 8060S. 2027-01-01. CPU torch 2.14.1+cpu, then ROCm torch 2.14.1+rocm7.2, HIP 7.2.53211. `rocminfo`, `rocm-smi`, and `/opt/rocm` were not installed. Torch still saw the GPU.

MoGe-2 weights are CC BY-NC-SA 4.0. Photo and scan credits are in [CREDITS.md](CREDITS.md).

## Photos

The scored indoor set is 23 CetiSpace looks of four splat places: Vienna Bedroom, Milano Apartment, Back to the Future Cafe, and Company Restaurant. Each look folder has `frame.jpg` and the recorded eye camera.

![Bedroom desk look](photos/indoor/bedroom-desk-ahead/frame.jpg)
![Cafe entrance look](photos/indoor/cafe-entrance-ahead/frame.jpg)
![Apartment living room look](photos/indoor/apartment-living-room-ahead/frame.jpg)
![Restaurant kitchen look](photos/indoor/restaurant-kitchen-ahead/frame.jpg)

Depth ground truth on those looks is a CetiStage splat raycast from the recorded eye: optical-axis meters where the scan is half solid. Almost every pixel hits. `apartment-window-ahead` hits 84% because some rays leave through the opening. `layout.glb` on a splat place is a collision box, not furniture.

![Bedroom desk splat depth](overlays/depth/bedroom-bed-ahead-splat-depth.jpg)

Lake Brienz has four splat looks. That place layout is a coarse box, so those frames were scored for FOV and timing only.

The room and hall looks are a mesh test. The room draws a simple mesh. The hall draws its layout mesh plus an outdoor sky. Those pictures are not a scanned room.

Two Wikimedia living-room photos and one lake look were checked by eye. They have no depth ground truth.

`photos/walk-maps/` holds the 10 cm walk maps CetiSpace already uses on the splat places. Depth arrays stay out of this pack.

## Method

Each MoGe arm ran FP16 and FP32, resolution levels 0, 5, and 9, and three FOV inputs: MoGe's own estimate, the recorded eye FOV, and GeoCalib. Latency includes plane fitting. Peak VRAM is the process peak on the card.

Occupancy unprojects a look onto that place's walk map and marks cells with a hit in the walk band, y in 0.2–1.5 m. Scores use the cells a splat ray hit. One look is scored alone. Then every look from one place is fused with OR. Splat-ray occupancy is the ceiling: the walk map fills 10 cm opacity blocks, and a look only hits surfaces.

Overlay colors: gray is walk-map solid, dark is observed free, green is a hit, red is a miss, blue is extra solid.

Localhost HTTP timed GeoCalib and MoGe-2 ViT-S FP16 level 9 with known FOV, JPEG body, three frames. Extra time is HTTP p50 minus in-process p50.

## Results

### Indoor splat looks

MoGe-2 FP16, known FOV, level 9, 23 looks:

| Model | Depth median | Depth p90 | Floor | p50 |
| --- | --- | --- | --- | --- |
| ViT-S | 0.29 m | 1.03 m | 6.2° | 0.20 s |
| ViT-B | 0.25 m | 0.87 m | 2.6° | 0.19 s |
| ViT-L | 0.23 m | 0.77 m | 2.8° | 0.24 s |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/depth-dark.svg">
  <img alt="Median depth error on 23 splat looks: ViT-S 0.29 m, ViT-B 0.25 m, ViT-L 0.23 m" src="charts/depth-light.svg" width="680">
</picture>

ViT-S level 5 known FOV is 0.30 m / 1.04 m. ViT-S estimated FOV is 0.39 m / 1.09 m. On these scans the larger models beat ViT-S on depth.

ViT-S FP16 level 9 known FOV, per-frame median: apartment 0.02–0.19 m, bedroom desk 0.04 m, bedroom window 0.51 m, cafe 0.25–0.46 m, restaurant treadmill 0.70 m, restaurant entrance p90 2.20 m.

GeoCalib mean FOV error 10.4°. Gravity against camera down is 0.9°. Close-ups still fail FOV: bedroom window 25°, magazine shelf 30°, treadmill 28°, dining-table wall 24°.

FP16 and FP32 depth errors matched within a few millimeters. Peak MoGe VRAM: ViT-S 1146 MiB, ViT-B 1421 MiB, ViT-L 2291 MiB. GeoCalib peak 376 MiB.

Full indoor rows are in [`scores/indoor-gt-summary.json`](scores/indoor-gt-summary.json) and [`scores/indoor-gt-rows.jsonl`](scores/indoor-gt-rows.jsonl).

### Occupancy

| Source | One look IoU | Fused place IoU | Fused recall |
| --- | --- | --- | --- |
| Splat rays | 0.60 | 0.62 | 0.73 |
| ViT-S | 0.30 | 0.36 | 0.54 |
| ViT-L | 0.31 | 0.37 | 0.54 |

Fused place IoU:

| Place | Splat rays | ViT-S | ViT-L |
| --- | --- | --- | --- |
| Apartment | 0.76 | 0.46 | 0.50 |
| Bedroom | 0.61 | 0.19 | 0.18 |
| Cafe | 0.54 | 0.42 | 0.44 |
| Restaurant | 0.56 | 0.36 | 0.38 |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/occupancy-dark.svg">
  <img alt="Fused occupancy IoU by place. Apartment splat 76% ViT-S 46%. Bedroom splat 61% ViT-S 19%. Cafe splat 54% ViT-S 42%. Restaurant splat 56% ViT-S 36%." src="charts/occupancy-light.svg" width="680">
</picture>

Cafe fusion, splat rays then ViT-S:

![Cafe fused splat occupancy](overlays/cafe-fused-splat-occupancy.png)
![Cafe fused ViT-S occupancy](overlays/cafe-fused-vits-occupancy.png)

Bedroom ViT-S fusion paints extra solid cells on the free floor:

![Bedroom fused ViT-S occupancy](overlays/bedroom-fused-vits-occupancy.png)

Per-look overlays are in [`overlays/`](overlays/). Scores are in [`scores/indoor-occupancy.json`](scores/indoor-occupancy.json).

### Lake looks

Four splat pictures, recorded 80° FOV.

GeoCalib vertical FOV: plaza 71.2°, railing 83.1°, waterfront 65.1°, waterfront look-at-spot 74.9°. Mean error about 8°.

MoGe-2 FP16 level 9 estimated FOV, mean error: ViT-S 8.3°, ViT-B 8.8°, ViT-L 10.4°. p50 stayed under 0.25 s.

### HTTP

| Model | Local p50 | HTTP p50 | Extra p50 | Extra p95 |
| --- | --- | --- | --- | --- |
| GeoCalib | 0.226 s | 0.235 s | 0.021 s | 0.040 s |
| MoGe-2 ViT-S FP16 level 9, known FOV | 0.083 s | 0.091 s | 0.011 s | 0.012 s |

A CetiModel `/v1/geometry` hop of this size stays inside a 1 s look budget on this card.

### Mesh test and layout renders

Ten room and hall looks, layout raycast ground truth. GeoCalib FOV error 17.2°, gravity 15.8°. Close wall frames drive that mean. MoGe-2 ViT-S FP16 level 9 known FOV: depth median 0.30 m, p90 0.73 m. ViT-L on those meshes scored 1.89 m median. That ranking does not carry over to the splat rooms.

Layout renders are flat-shaded meshes, not CetiSpace looks. GeoCalib FOV on them is poor (37° mean error). Known FOV is the useful arm there.

### Framework Desktop

Same 23 indoor looks. The harness ran on CPU first, then on the Radeon 8060S with `--device cuda`. ROCm reports as CUDA. The earlier CPU `summary.json` was overwritten by a later GPU pass, so the CPU table below is from that CPU run. CPU occupancy was stopped and has no score.

CPU, torch 2.14.1+cpu, FP32, known FOV, level 9:

| Model | Depth median | Depth p90 | Floor | p50 | p95 |
| --- | --- | --- | --- | --- | --- |
| ViT-S | 0.289 m | 1.031 m | 6.39° | 1.86 s | 2.00 s |
| ViT-B | 0.250 m | 0.874 m | 3.69° | 2.19 s | 2.40 s |
| ViT-L | 0.227 m | 0.773 m | 2.60° | 3.56 s | 3.74 s |

CPU GeoCalib: FOV error 10.36°, gravity 0.89°, p50 0.32 s, p95 0.37 s. Estimated FOV p50: ViT-S 1.89 s, ViT-B 2.17 s, ViT-L 3.60 s. Peak VRAM is empty on CPU.

ROCm, torch 2.14.1+rocm7.2, FP16, known FOV, level 9:

| Model | Depth median | Depth p90 | Floor | p50 | p95 | Peak VRAM |
| --- | --- | --- | --- | --- | --- | --- |
| ViT-S | 0.289 m | 1.031 m | 6.80° | 0.140 s | 0.145 s | 1000 MiB |
| ViT-B | 0.250 m | 0.874 m | 5.07° | 0.174 s | 0.182 s | 1276 MiB |
| ViT-L | 0.227 m | 0.773 m | 2.84° | 0.406 s | 0.445 s | 2147 MiB |

ROCm GeoCalib: FOV error 10.36°, gravity 0.86°, p50 0.117 s, p95 0.135 s, peak 399 MiB. Estimated FOV p50: ViT-S 0.142 s, ViT-B 0.173 s, ViT-L 0.403 s.

ROCm occupancy place IoU: splat 0.619, ViT-S 0.360, ViT-L 0.374.

| Place | Splat rays | ViT-S | ViT-L |
| --- | --- | --- | --- |
| Apartment | 0.756 | 0.464 | 0.495 |
| Bedroom | 0.614 | 0.187 | 0.185 |
| Cafe | 0.543 | 0.425 | 0.438 |
| Restaurant | 0.564 | 0.364 | 0.379 |

Depth on both Framework arms matches the 4070 within a few millimeters. ROCm occupancy place IoU matches the 4070: splat 0.62, ViT-S 0.36, ViT-L 0.37. CPU p50 is 1.86 s, 2.19 s, and 3.56 s. ROCm p50 is 0.140 s, 0.174 s, and 0.406 s, against 0.20 s, 0.19 s, and 0.24 s on the 4070. ViT-B floor error is 5.07° on ROCm and 2.6° on the 4070.

GPU scores are in [`scores/framework-indoor-gt-rocm-summary.json`](scores/framework-indoor-gt-rocm-summary.json) and [`scores/framework-indoor-occupancy-rocm.json`](scores/framework-indoor-occupancy-rocm.json).

### Eye check

- Lake Brienz look: ViT-S, ViT-B, and ViT-L all separate the near railing, the plaza, the water, and the far mountains. Sky is masked. GeoCalib vertical FOV 73.3°, gravity within 1° of camera down.
- Germany living room: sofa in front, doorway behind, shelves on the left wall. ViT-S and ViT-B agree. GeoCalib vertical FOV 35.7°.
- New Orleans living room: table and sofa near, fireplace mid, bright doorway far. ViT-B and ViT-L agree. GeoCalib vertical FOV 49.2°.
- Layout room: depth follows the near wall and the opening. GeoCalib vertical FOV 9.4° on that frame.

## Recommendation

On this RTX 4070, the cheap default is **MoGe-2 ViT-S, FP16, resolution level 9, known CetiSpace eye FOV**, plus RANSAC plane fit. On the 23 splat looks that default scored median depth 0.29 m and p90 1.03 m. ViT-L is the more accurate splat model: 0.23 m / 0.77 m, at 0.24 s and more VRAM. Use ViT-L when the picture is a scanned room and the extra 40 ms is fine.

Use the recorded eye FOV. MoGe estimated FOV and GeoCalib FOV are fallbacks for pictures that have no camera FOV. GeoCalib gravity is usable on these indoor splat looks (0.9°).

Occupancy from pictures is a local overlay. Fused ViT-S IoU is 0.36, against a splat-ray ceiling of 0.62. CetiSpace walking stays on the scan walk map.

All of these fit beside the 5.3 GiB already on the 4070. Localhost HTTP adds about 11 ms for ViT-S and 21 ms for GeoCalib.

This run does not add a CetiSense scene-reading endpoint. Serving the GPU model on CetiModel is a later step. The Framework Desktop rerun matches the 4070 depth and occupancy. On that machine, ROCm ViT-S and ViT-B are faster than the 4070 p50, and ViT-L is slower.
