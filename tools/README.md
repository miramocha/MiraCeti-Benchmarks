# Tools

## Charts

`make_charts.py` draws every README chart as plain SVG, with no dependencies beyond Python 3.10. Each chart's numbers are copied from that experiment's results table, so change both together. Then run it from the repo root:

```bash
python tools/make_charts.py
```

Each chart is written twice, `<name>-light.svg` and `<name>-dark.svg`, into the experiment's `charts/` directory. A README shows the right one for the viewer's GitHub theme:

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/<name>-dark.svg">
  <img alt="<title and every value>" src="charts/<name>-light.svg" width="680">
</picture>
```

Keep the results table next to the chart. The images are static, so the table is how a reader gets exact values.

Rules the charts follow:

- Horizontal bars, at most 20 px thick (16 px when grouped), square at the baseline with a 4 px rounded end.
- A legend for two or more series, none for one. The value sits at the bar tip in text ink, never in the series color.
- Rates drawn from counts get a 95% Wilson interval whisker. Counts that were read by hand get none, and the chart says so.
- Two series colors only. Blue is the first series and orange the second, in both themes.

The two-color palette passes every check of the palette validator in both modes:

| Mode | Colors | Worst CVD ΔE | Worst normal-vision ΔE | Contrast vs surface |
| --- | --- | --- | --- | --- |
| Light (surface `#fcfcfb`) | `#2a78d6`, `#eb6834` | 24.7 | 33.6 | ≥ 3:1 |
| Dark (surface `#1a1a19`) | `#3987e5`, `#d95926` | 26.8 | 31.8 | ≥ 3:1 |

Diagrams such as pipelines are written in Mermaid inside the README, which GitHub renders directly.

## Photo stage

`photo-stage/` renders the companion's VRM in a plain room from one fixed camera, for the [self-in-photo](../self-in-photo-2026-12-02/README.md) and [describe-photo](../describe-photo-2026-12-02/README.md) benches. The camera and room stay fixed. A render varies by her pose, the other people beside her, numbered pins or floor shapes, and an optional back-wall image. The page works out the ground truth from the same positions it renders.

The VRMs are not in the repo. `serve.py` serves them from local paths and saves renders to `--out`. `--other` is optional and can be given up to four times: other people, for photos where she has to tell herself apart from someone else. The first two stand beside her, the next two in a back row. `--poses` names a folder of `.vrma` files; `--her-pose` and one `--other-pose` per `--other` (in order) pick a file stem each, and the first frame is held. Without a pose, a person stands with arms down. It needs Python 3.10+ only; the page loads three.js 0.180.0, three-vrm 3.5.5 and three-vrm-animation 3.5.5 (the CetiLens versions) from jsDelivr.

```bash
python tools/photo-stage/serve.py --vrm <her .vrm> [--other <.vrm> ...] [--poses <folder> [--her-pose <name>] [--other-pose <name> ...]] [--background <image>] --out <folder>
```

Open `http://127.0.0.1:8765/`:

- `?pose=camera`, `away`, `image-left` or `image-right` shows one pose, with its ground truth under the image. **Save this view** writes it to `--out`.
- `?view=no-her` shows the room without her.
- With one `--other`: `?view=two-people` shows her facing the camera with that person on her right.
- With two: `?view=three-people` adds the second person on her left. `?view=three-people-away` is the same with her back to the camera.
- With three or more: `?view=crowd` shows her with all of them.
- `?view=others-only` shows the other people without her.
- `?herpose=<name>` overrides her pose for that page.
- `?pins=0` hides the pins; saved files get a `-nopins` suffix.
- `?objects=1` swaps the pins for six colored shapes on the floor (cube, pyramid, sphere, cylinder, cone, torus); saved files get an `-objects` suffix, and the JSON adds each shape's x and side of her.
- `--background` puts a JPEG or PNG on the back wall; `?bg=0` hides it for that page.
- `?sheet=1` saves `sheet-front`, `sheet-back`, `sheet-side-a` and `sheet-side-b`: her alone on white, closer in, at turns the photo poses don't use.
- `?auto=1` renders and saves every view the given VRMs allow, each PNG with its JSON (`no-her.png` has none).

Renders are 1280 × 720, the size CetiLens sends. The pins are yellow 1, brown 8, orange 0 and purple 11. The labels read the same mirrored, and the colors stay clear of the red, green and blue jackets on the test avatars. Pin 1 is yellow, so the twotone capsule arm needs other colors. Facing the camera, pin 1 is on her left, 8 on her right, 0 in front and 11 behind.

The pin colors changed after the describe-photo bench was rendered. Its `photos/stage-shots/` renders and their JSON use blue 1 and green 8; the current `stage.js` uses yellow 1 and brown 8. Those photos were not re-rendered.

Each JSON file lists, per pin, the side of her it is on (`her_side`, the larger of its sideways and forward distances), the image half it is in, its x in pixels and its distance from her. `her` maps left, right, front and behind to a pin. `others` lists each other person shown by VRM file name, with the side of her they stand on and their image half.
