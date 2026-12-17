# Space Shuttle Discovery (Blender)

A full-scale (`1 BU = 1 m`, Z-up) Blender model of the Space Shuttle orbiter Discovery (OV-103), with its crew cabin, payload bay, robot arm and engines, plus the external tank and boosters for the launch phases. An eight-phase animation follows Discovery from its 1983 rollout to its last landing in 2011.

![Space Shuttle](./renders/hero.jpg)

## Where the shape comes from

The outline is measured from the Historic American Engineering Record's drawings of orbiter Discovery (HAER TX-116-A: starboard elevation, top and bottom plans, forward and aft elevations, crew cabin and payload bay sheets) and the launch stack (HAER TX-116, sheet 3). These are US government works, copied on Wikimedia Commons. The measured numbers live in [`scripts/shapes.py`](./scripts/shapes.py), so they can be checked or corrected in one place. The model has no NASA insignia, flags or lettering on it.

## Files

| Path | Purpose |
| :--- | :--- |
| [`space_shuttle.blend`](./space_shuttle.blend) | The model, materials and animation |
| [`timeline.json`](./timeline.json) | Phases, visibility schedule, camera views, photos and the web page's text. Read by both Blender and the web page |
| [`scripts/shapes.py`](./scripts/shapes.py) | Dimensions measured from the HAER drawings |
| [`scripts/build_model.py`](./scripts/build_model.py) | Builds every object from `shapes.py` and saves the `.blend` |
| [`scripts/animate.py`](./scripts/animate.py) | Keys the eight phases (rollout, stacking, first launch, return to flight, orbit, Hubble, space station, last landing) |
| [`scripts/texture.py`](./scripts/texture.py) | Bakes the heat-shield textures (tile grids, blanket quilting, elevon and rudder panel lines, tile-to-tile shading, weathering) and the runway asphalt into `textures/` |
| [`scripts/render.py`](./scripts/render.py) | Renders the phase stills, card and hero image with Cycles |
| [`scripts/export_web.py`](./scripts/export_web.py) | Exports the model and its motion to `web/model.glb` |
| [`photos/`](./photos/) | NASA photos for each phase, with [credits](./photos/CREDITS.md) |
| [`exhibit.md`](./exhibit.md) | The exhibit page: specs, parts for the Inside view, hotspots, facts and story |

Axes: +X is toward the nose, +Y toward the left (port) wing, Z is up. Object names start with what they are (`Cabin_`, `PayloadBay_`, `Doors_`, `Arm_`, `SSME_`, `OMS_`, `Gear_`, ...); props that only appear in the timeline start with `Prop_`, and the runway with `Env_`.

## Rebuild

From `models/space-shuttle/`, in this order. On macOS, `blender` is `/Applications/Blender.app/Contents/MacOS/Blender`. The scripts also run with the `bpy` Python module (`pip install bpy`) in place of `blender -b -P`.

```sh
blender -b --python-exit-code 1 -P scripts/build_model.py
blender -b --python-exit-code 1 -P scripts/animate.py
blender -b --python-exit-code 1 -P scripts/texture.py           # about 3 minutes on 4 CPU cores
blender -b --python-exit-code 1 -P scripts/render.py            # add -- --scale 50 --samples 16 for a quick look
blender -b --python-exit-code 1 -P scripts/export_web.py
```

## Interactive web exhibit

The site shows this model at [/models/space-shuttle/](https://blueplanet-ai.github.io/blueprint-museum/models/space-shuttle/), with Explore, Inside and Timeline modes. To preview it, run `npm install` and `npm run dev` from the repository root.
